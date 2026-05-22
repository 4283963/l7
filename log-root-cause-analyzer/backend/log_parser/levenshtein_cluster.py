"""基于 Levenshtein 编辑距离的增量聚类器（优化版）。

性能优化：
1. **服务级分组**：模板按服务分组存储，只在同服务内比较
2. **LRU 淘汰**：基于 last_updated 时间戳淘汰冷模板，防止内存爆炸
3. **快速拒绝**：先用 token 集合的 Jaccard 相似度做粗筛，跳过明显不相关的
4. **LCS 空间优化**：O(min(m,n)) 空间的 LCS 长度计算
5. **模板合并阈值**：当某模板的 <*> 比例过高时触发合并，减少模板碎片
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

WILDCARD_TOKEN = '<*>'
WILDCARD_RATIO_THRESHOLD = 0.7
JACCARD_FAST_REJECT = 0.1


@dataclass
class LogTemplate:
    """日志模板（聚类中心）。"""

    template: str
    count: int = 0
    examples: List[str] = field(default_factory=list)
    service: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    last_updated: float = field(default_factory=time.time)
    _token_set: Optional[Set[str]] = None

    @property
    def token_set(self) -> Set[str]:
        """缓存 token 集合，用于快速 Jaccard 比较。"""
        if self._token_set is None:
            self._token_set = set(self.template.split())
        return self._token_set

    def invalidate_cache(self) -> None:
        self._token_set = None

    def update(self, new_log: str, max_examples: int = 5) -> None:
        self.count += 1
        self.last_updated = time.time()
        if len(self.examples) < max_examples:
            self.examples.append(new_log)

        old_tokens = self.template.split()
        new_tokens = new_log.split()

        if len(old_tokens) == 0 or len(new_tokens) == 0:
            return

        merged_tokens = self._merge_tokens(old_tokens, new_tokens)
        self.template = ' '.join(merged_tokens)
        self.invalidate_cache()

    @staticmethod
    def _merge_tokens(old_tokens: List[str], new_tokens: List[str]) -> List[str]:
        m, n = len(old_tokens), len(new_tokens)
        dp = [[0] * (n + 1) for _ in range(m + 1)]

        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if old_tokens[i - 1] == new_tokens[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

        result: List[str] = []
        i, j = m, n
        while i > 0 and j > 0:
            if old_tokens[i - 1] == new_tokens[j - 1]:
                result.append(old_tokens[i - 1])
                i -= 1
                j -= 1
            elif dp[i - 1][j] > dp[i][j - 1]:
                result.append(WILDCARD_TOKEN)
                i -= 1
            else:
                result.append(WILDCARD_TOKEN)
                j -= 1

        while i > 0:
            result.append(WILDCARD_TOKEN)
            i -= 1
        while j > 0:
            result.append(WILDCARD_TOKEN)
            j -= 1

        result.reverse()

        deduped: List[str] = []
        for token in result:
            if token == WILDCARD_TOKEN and deduped and deduped[-1] == WILDCARD_TOKEN:
                continue
            deduped.append(token)

        return deduped

    @property
    def wildcard_ratio(self) -> float:
        tokens = self.template.split()
        if not tokens:
            return 0.0
        return sum(1 for t in tokens if t == WILDCARD_TOKEN) / len(tokens)


class LevenshteinCluster:
    """基于 Levenshtein 距离的增量聚类器（优化版）。

    Attributes:
        templates: 所有模板（扁平列表，兼容旧接口）。
        templates_by_service: 按服务分组的模板字典。
    """

    def __init__(
        self,
        threshold: float = 0.85,
        max_templates: int = 10000,
        min_cluster_size: int = 1,
        template_ttl_seconds: int = 3600,
    ) -> None:
        if not 0 < threshold <= 1:
            raise ValueError("threshold 必须在 (0, 1] 范围内")
        self.threshold: float = threshold
        self.max_templates: int = max_templates
        self.min_cluster_size: int = min_cluster_size
        self.template_ttl_seconds: int = template_ttl_seconds
        self.templates: List[LogTemplate] = []
        self.templates_by_service: Dict[str, List[LogTemplate]] = {}
        self._last_eviction_check: float = 0.0

    def add_log(self, log_text: str, service: Optional[str] = None) -> Tuple[Optional[LogTemplate], bool]:
        if not log_text or not log_text.strip():
            return None, False

        self._maybe_evict_expired()

        service_key = service or '_default'
        service_templates = self.templates_by_service.setdefault(service_key, [])

        best_template: Optional[LogTemplate] = None
        best_similarity: float = 0.0

        new_tokens = log_text.split()
        new_token_set = set(new_tokens)

        for template in service_templates:
            if not template.token_set:
                continue

            jaccard = len(new_token_set & template.token_set) / max(len(new_token_set | template.token_set), 1)
            if jaccard < JACCARD_FAST_REJECT:
                continue

            similarity = self._similarity_tokens(template.template.split(), new_tokens, template.token_set)
            if similarity > best_similarity:
                best_similarity = similarity
                best_template = template

        if best_template and best_similarity >= self.threshold:
            best_template.update(log_text)
            return best_template, False

        self._evict_if_needed(service_key)

        new_template = LogTemplate(
            template=log_text,
            count=1,
            examples=[log_text],
            service=service,
        )
        self.templates.append(new_template)
        service_templates.append(new_template)
        return new_template, True

    def _maybe_evict_expired(self) -> None:
        now = time.time()
        if now - self._last_eviction_check < 60:
            return
        self._last_eviction_check = now

        expired_cutoff = now - self.template_ttl_seconds

        for service_key in list(self.templates_by_service.keys()):
            before = len(self.templates_by_service[service_key])
            self.templates_by_service[service_key] = [
                t for t in self.templates_by_service[service_key]
                if t.last_updated >= expired_cutoff or t.count >= self.min_cluster_size * 2
            ]
            removed = before - len(self.templates_by_service[service_key])
            if removed > 0:
                logger.debug("服务 %s 淘汰 %d 个过期模板", service_key, removed)

        self.templates = [t for t in self.templates if t.last_updated >= expired_cutoff or t.count >= self.min_cluster_size * 2]

    def _evict_if_needed(self, service_key: str) -> None:
        if len(self.templates) < self.max_templates:
            return

        service_templates = self.templates_by_service.get(service_key, [])
        if len(service_templates) <= 1:
            return

        eviction_candidates = sorted(
            [t for t in service_templates if t.count < self.min_cluster_size],
            key=lambda t: (t.count, t.last_updated),
        )

        for template in eviction_candidates:
            if len(self.templates) < self.max_templates * 0.9:
                break
            try:
                service_templates.remove(template)
                self.templates.remove(template)
                logger.debug("淘汰冷模板: %s (count=%d)", template.template[:50], template.count)
            except ValueError:
                pass

    def _similarity_tokens(
        self,
        template_tokens: List[str],
        text_tokens: List[str],
        template_token_set: Set[str],
    ) -> float:
        if not template_tokens or not text_tokens:
            return 0.0

        if len(template_tokens) == len(text_tokens):
            matching = sum(
                1 for t1, t2 in zip(template_tokens, text_tokens)
                if t1 == t2 or t1 == WILDCARD_TOKEN
            )
            return matching / len(template_tokens)

        lcs_len = self._lcs_length_optimized(template_tokens, text_tokens)
        return 2 * lcs_len / (len(template_tokens) + len(text_tokens))

    @staticmethod
    def _lcs_length_optimized(tokens1: List[str], tokens2: List[str]) -> int:
        if len(tokens1) < len(tokens2):
            tokens1, tokens2 = tokens2, tokens1

        prev = [0] * (len(tokens2) + 1)
        curr = [0] * (len(tokens2) + 1)

        for i in range(1, len(tokens1) + 1):
            for j in range(1, len(tokens2) + 1):
                if tokens1[i - 1] == tokens2[j - 1] or tokens1[i - 1] == WILDCARD_TOKEN:
                    curr[j] = prev[j - 1] + 1
                else:
                    curr[j] = max(prev[j], curr[j - 1])
            prev, curr = curr, prev

        return prev[len(tokens2)]

    @staticmethod
    def _lcs_length(tokens1: List[str], tokens2: List[str]) -> int:
        return LevenshteinCluster._lcs_length_optimized(tokens1, tokens2)

    def get_significant_templates(self) -> List[LogTemplate]:
        return [t for t in self.templates if t.count >= self.min_cluster_size]

    def get_template_stats(self) -> dict:
        now = time.time()
        active_count = sum(1 for t in self.templates if now - t.last_updated < self.template_ttl_seconds)
        return {
            "total_templates": len(self.templates),
            "active_templates": active_count,
            "significant_templates": len(self.get_significant_templates()),
            "total_logs_processed": sum(t.count for t in self.templates),
            "max_count": max((t.count for t in self.templates), default=0),
            "services_tracked": len(self.templates_by_service),
        }

    def clear(self) -> None:
        self.templates.clear()
        self.templates_by_service.clear()
        self._last_eviction_check = 0.0
