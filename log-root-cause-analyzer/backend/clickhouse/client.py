"""ClickHouse 客户端封装。"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import clickhouse_connect

logger = logging.getLogger(__name__)


class ClickHouseClient:
    """ClickHouse 客户端封装。

    提供日志模板、服务调用拓扑等数据的存储与查询能力。
    """

    def __init__(
        self,
        host: str = "localhost",
        port: int = 9000,
        username: str = "default",
        password: str = "",
        database: str = "log_analyzer",
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.database = database
        self._client = None

    def connect(self) -> None:
        """建立连接。"""
        try:
            self._client = clickhouse_connect.get_client(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                database=self.database,
            )
            logger.info("已连接到 ClickHouse: %s:%d", self.host, self.port)
        except Exception as e:
            logger.error("ClickHouse 连接失败: %s", e)
            raise

    def disconnect(self) -> None:
        """断开连接。"""
        if self._client:
            self._client.close()
            self._client = None
            logger.info("已断开 ClickHouse 连接")

    @property
    def client(self):
        """获取底层客户端（懒加载）。"""
        if self._client is None:
            self.connect()
        return self._client

    def insert_log_template(
        self,
        template: str,
        count: int,
        service: Optional[str] = None,
        examples: Optional[List[str]] = None,
    ) -> None:
        """插入日志模板。"""
        query = """
            INSERT INTO log_templates (template, count, service, examples, updated_at)
            VALUES (%s, %s, %s, %s, now())
        """
        self.client.command(
            query,
            [template, count, service or "", examples or []]
        )

    def batch_insert_templates(self, templates: List[Dict[str, Any]]) -> None:
        """批量插入日志模板。"""
        if not templates:
            return
        data = [
            (
                t["template"],
                t["count"],
                t.get("service", ""),
                t.get("examples", []),
            )
            for t in templates
        ]
        query = """
            INSERT INTO log_templates (template, count, service, examples, updated_at)
            VALUES (%s, %s, %s, %s, now())
        """
        for row in data:
            self.client.command(query, list(row))

        logger.info("批量插入 %d 条日志模板", len(data))

    def insert_service_call(
        self,
        source_service: str,
        target_service: str,
        http_method: str,
        http_status: int,
        latency_ms: float,
        trace_id: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> None:
        """插入服务调用记录。"""
        query = """
            INSERT INTO service_calls (
                source_service, target_service, http_method,
                http_status, latency_ms, trace_id, timestamp
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.client.command(
            query,
            [
                source_service, target_service, http_method,
                http_status, latency_ms, trace_id or "", timestamp or ""
            ]
        )

    def get_service_call_topology(
        self,
        time_range: Optional[tuple[str, str]] = None,
    ) -> List[Dict[str, Any]]:
        """获取服务调用拓扑数据。

        Returns:
            服务调用列表，包含 source、target、count、error_count。
        """
        query = """
            SELECT
                source_service,
                target_service,
                count() as total_calls,
                countIf(http_status >= 500) as error_calls,
                avg(latency_ms) as avg_latency
            FROM service_calls
        """
        params: list = []

        if time_range:
            query += " WHERE timestamp >= %s AND timestamp <= %s"
            params.extend(time_range)

        query += " GROUP BY source_service, target_service"

        result = self.client.query(query, params or None)
        topology: List[Dict[str, Any]] = []
        for row in result.result_rows:
            topology.append({
                "source": row[0],
                "target": row[1],
                "total_calls": row[2],
                "error_calls": row[3],
                "avg_latency": float(row[4]) if row[4] else 0.0,
            })

        return topology

    def get_error_trend(
        self,
        service: Optional[str] = None,
        time_range: Optional[tuple[str, str]] = None,
        granularity: str = "minute",
    ) -> List[Dict[str, Any]]:
        """获取错误趋势数据。

        Args:
            service: 服务名过滤。
            time_range: 时间范围 (start, end)。
            granularity: 时间粒度 (minute/hour/day)。

        Returns:
            错误趋势数据点列表。
        """
        query = f"""
            SELECT
                toStartOf{granularity.capitalize()}(timestamp) as time_bucket,
                source_service,
                count() as total_calls,
                countIf(http_status >= 500) as error_calls
            FROM service_calls
        """
        params: list = []
        conditions: list[str] = []

        if service:
            conditions.append("source_service = %s")
            params.append(service)
        if time_range:
            conditions.append("timestamp >= %s AND timestamp <= %s")
            params.extend(time_range)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += f" GROUP BY time_bucket, source_service ORDER BY time_bucket"

        result = self.client.query(query, params or None)
        trend: List[Dict[str, Any]] = []
        for row in result.result_rows:
            trend.append({
                "time": str(row[0]),
                "service": row[1],
                "total_calls": row[2],
                "error_calls": row[3],
            })

        return trend

    def get_log_templates(
        self,
        service: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """获取日志模板列表。"""
        query = "SELECT template, count, service, examples, updated_at FROM log_templates"
        params: list = []

        if service:
            query += " WHERE service = %s"
            params.append(service)

        query += " ORDER BY count DESC LIMIT %s"
        params.append(limit)

        result = self.client.query(query, params)
        templates: List[Dict[str, Any]] = []
        for row in result.result_rows:
            templates.append({
                "template": row[0],
                "count": row[1],
                "service": row[2],
                "examples": row[3] if row[3] else [],
                "updated_at": str(row[4]),
            })

        return templates
