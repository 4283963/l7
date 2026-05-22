"""日志预处理模块。

对原始日志文本的标准化处理，包括：
- ANSI 颜色代码剥离（防止带色日志被误聚类）
- 小写转换
- 数字/UUID/IP 地址等变量替换为通配符
- 特殊字符清理
- 分词与标准化
"""

from __future__ import annotations

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

ANSI_ESCAPE_PATTERN = re.compile(r'\x1b\[[0-9;]*[a-zA-Z]')
ANSI_OSC_PATTERN = re.compile(r'\x1b\]8;.*?\x1b\\')
UUID_PATTERN = re.compile(
    r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.IGNORECASE)
IP_PATTERN = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
NUM_PATTERN = re.compile(r'\b\d+\b')
HEX_PATTERN = re.compile(r'\b0x[0-9a-fA-F]+\b')
TIMESTAMP_PATTERN = re.compile(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?')
SPECIAL_CHARS_PATTERN = re.compile(r'[^\w\s.,;:!?\-\[\]{}()<>]')


class LogPreprocessor:
    """日志预处理器。

    将原始日志文本转换为适合聚类的标准化形式。
    """

    def __init__(
        self,
        lowercase: bool = True,
        remove_numbers: bool = True,
        remove_special_chars: bool = False,
        replace_uuids: bool = True,
        replace_ips: bool = True,
    ) -> None:
        self.lowercase = lowercase
        self.remove_numbers = remove_numbers
        self.remove_special_chars = remove_special_chars
        self.replace_uuids = replace_uuids
        self.replace_ips = replace_ips

    def process(self, text: str) -> str:
        """预处理单条日志文本。

        Args:
            text: 原始日志文本。

        Returns:
            标准化后的日志文本。
        """
        if not text or not text.strip():
            return ""

        result = text.strip()

        result = ANSI_ESCAPE_PATTERN.sub('', result)
        result = ANSI_OSC_PATTERN.sub('', result)

        if self.replace_uuids:
            result = UUID_PATTERN.sub('<UUID>', result)

        if self.replace_ips:
            result = IP_PATTERN.sub('<IP>', result)

        result = TIMESTAMP_PATTERN.sub('<TIMESTAMP>', result)

        result = HEX_PATTERN.sub('<HEX>', result)

        if self.remove_numbers:
            result = NUM_PATTERN.sub('<NUM>', result)

        if self.lowercase:
            result = result.lower()

        if self.remove_special_chars:
            result = SPECIAL_CHARS_PATTERN.sub(' ', result)
            result = re.sub(r'\s+', ' ', result)

        return result.strip()

    def process_batch(self, texts: list[str]) -> list[str]:
        """批量预处理日志文本。

        Args:
            texts: 原始日志文本列表。

        Returns:
            标准化后的日志文本列表。
        """
        return [self.process(t) for t in texts if t and t.strip()]

    @staticmethod
    def extract_service_from_log(log_line: str) -> Optional[str]:
        """从日志行中提取服务名（如果有）。

        尝试匹配常见的日志格式：
        - [service-name] ...
        - service=service-name ...
        """
        patterns = [
            r'\[([a-zA-Z][a-zA-Z0-9_-]*)\]',
            r'service[=:]\s*([a-zA-Z][a-zA-Z0-9_-]*)',
            r'^([a-zA-Z][a-zA-Z0-9_-]*)\s',
        ]
        for pattern in patterns:
            match = re.search(pattern, log_line)
            if match:
                return match.group(1)
        return None

    @staticmethod
    def extract_trace_id(log_line: str) -> Optional[str]:
        """从日志行中提取 Trace ID（如果有）。"""
        patterns = [
            r'trace[=:]\s*([0-9a-fA-F-]+)',
            r'trace_id[=:]\s*([0-9a-fA-F-]+)',
            r'\[trace:([0-9a-fA-F-]+)\]',
        ]
        for pattern in patterns:
            match = re.search(pattern, log_line)
            if match:
                return match.group(1)
        return None

    @staticmethod
    def extract_http_status(log_line: str) -> Optional[int]:
        """从日志行中提取 HTTP 状态码（如果有）。"""
        pattern = r'\b([1-5]\d{2})\b'
        match = re.search(pattern, log_line)
        if match:
            return int(match.group(1))
        return None
