"""日志模板挖掘器。

整合预处理、聚类和存储的高层接口。
支持离线批量处理和实时在线处理两种模式。
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .levenshtein_cluster import LevenshteinCluster, LogTemplate
from .log_preprocessor import LogPreprocessor

logger = logging.getLogger(__name__)


class LogTemplateMiner:
    """日志模板挖掘器。

    整合日志预处理和增量聚类，输出日志模板。
    """

    def __init__(
        self,
        similarity_threshold: float = 0.85,
        max_templates: int = 10000,
        min_cluster_size: int = 3,
        preprocess_config: Optional[dict] = None,
    ) -> None:
        """初始化模板挖掘器。

        Args:
            similarity_threshold: 相似度阈值。
            max_templates: 最大模板数量。
            min_cluster_size: 最小簇大小。
            preprocess_config: 预处理配置字典。
        """
        pp_config = preprocess_config or {}
        self.preprocessor: LogPreprocessor = LogPreprocessor(
            lowercase=pp_config.get("lowercase", True),
            remove_numbers=pp_config.get("remove_numbers", True),
            remove_special_chars=pp_config.get("remove_special_chars", False),
            replace_uuids=pp_config.get("replace_uuids", True),
            replace_ips=pp_config.get("replace_ips", True),
        )
        self.cluster: LevenshteinCluster = LevenshteinCluster(
            threshold=similarity_threshold,
            max_templates=max_templates,
            min_cluster_size=min_cluster_size,
        )

    def process_log(
        self,
        log_line: str,
        service: Optional[str] = None,
    ) -> Tuple[Optional[LogTemplate], bool]:
        """处理单条日志。

        Args:
            log_line: 原始日志行。
            service: 服务名。

        Returns:
            ``(template, is_new)`` 元组。
        """
        if not service:
            service = self.preprocessor.extract_service_from_log(log_line)

        processed = self.preprocessor.process(log_line)
        if not processed:
            return None, False

        template, is_new = self.cluster.add_log(processed, service=service)

        http_status = self.preprocessor.extract_http_status(log_line)
        trace_id = self.preprocessor.extract_trace_id(log_line)

        if template:
            template.examples.append(log_line)
            if len(template.examples) > 5:
                template.examples = template.examples[-5:]

        return template, is_new

    def process_batch(
        self,
        log_lines: List[str],
        service: Optional[str] = None,
    ) -> Dict[str, int]:
        """批量处理日志。

        Args:
            log_lines: 原始日志行列表。
            service: 服务名。

        Returns:
            统计信息字典。
        """
        total = len(log_lines)
        new_templates = 0
        matched = 0

        for line in log_lines:
            template, is_new = self.process_log(line, service=service)
            if template:
                if is_new:
                    new_templates += 1
                else:
                    matched += 1

        stats = {
            "total_logs": total,
            "matched": matched,
            "new_templates": new_templates,
            "total_templates": len(self.cluster.templates),
            "significant_templates": len(self.cluster.get_significant_templates()),
        }
        logger.info("批量处理完成: %s", stats)
        return stats

    def process_file(
        self,
        file_path: str,
        service: Optional[str] = None,
        chunk_size: int = 10000,
    ) -> Dict[str, int]:
        """从文件处理日志。

        Args:
            file_path: 日志文件路径。
            service: 服务名。
            chunk_size: 每批处理的行数。

        Returns:
            统计信息字典。
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")

        total_lines = 0
        total_new = 0
        total_matched = 0

        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            batch: List[str] = []
            for line in f:
                batch.append(line.rstrip('\n'))
                if len(batch) >= chunk_size:
                    stats = self.process_batch(batch, service=service)
                    total_lines += stats["total_logs"]
                    total_new += stats["new_templates"]
                    total_matched += stats["matched"]
                    batch = []

            if batch:
                stats = self.process_batch(batch, service=service)
                total_lines += stats["total_logs"]
                total_new += stats["new_templates"]
                total_matched += stats["matched"]

        return {
            "total_logs": total_lines,
            "matched": total_matched,
            "new_templates": total_new,
            "total_templates": len(self.cluster.templates),
            "significant_templates": len(self.cluster.get_significant_templates()),
        }

    def get_templates(self) -> List[LogTemplate]:
        """获取所有模板。"""
        return self.cluster.templates

    def get_significant_templates(self) -> List[LogTemplate]:
        """获取显著模板。"""
        return self.cluster.get_significant_templates()

    def get_stats(self) -> dict:
        """获取整体统计信息。"""
        return self.cluster.get_template_stats()

    def export_templates(self) -> List[dict]:
        """导出模板为字典列表，用于存储。"""
        return [
            {
                "template": t.template,
                "count": t.count,
                "service": t.service,
                "examples": t.examples[-3:] if t.examples else [],
            }
            for t in self.get_significant_templates()
        ]
