"""ClickHouse 表结构定义。"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .client import ClickHouseClient

logger = logging.getLogger(__name__)

LOG_TEMPLATES_TABLE = """
CREATE TABLE IF NOT EXISTS log_templates (
    id UUID DEFAULT generateUUIDv4(),
    template String,
    count UInt64,
    service String,
    examples Array(String),
    updated_at DateTime DEFAULT now()
)
ENGINE = MergeTree()
ORDER BY (service, id)
"""

SERVICE_CALLS_TABLE = """
CREATE TABLE IF NOT EXISTS service_calls (
    id UUID DEFAULT generateUUIDv4(),
    source_service String,
    target_service String,
    http_method String,
    http_status UInt16,
    latency_ms Float64,
    trace_id String,
    timestamp DateTime DEFAULT now()
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(timestamp)
ORDER BY (source_service, target_service, timestamp)
"""

SERVICE_CALLS_INDEX = """
CREATE INDEX IF NOT EXISTS idx_http_status
ON service_calls (http_status) TYPE minmax
GRANULARITY 1
"""


def create_tables(client: ClickHouseClient) -> None:
    """创建所需的表结构。

    Args:
        client: ClickHouse 客户端实例。
    """
    queries = [
        LOG_TEMPLATES_TABLE,
        SERVICE_CALLS_TABLE,
        SERVICE_CALLS_INDEX,
    ]

    for query in queries:
        try:
            client.client.command(query)
            logger.info("表结构创建/验证成功")
        except Exception as e:
            logger.error("表结构创建失败: %s", e)
            raise
