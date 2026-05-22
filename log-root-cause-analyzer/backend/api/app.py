"""FastAPI 应用工厂。

提供 REST API 端点和 WebSocket 实时推送。
"""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ..clickhouse.client import ClickHouseClient
from ..clickhouse.schema import create_tables
from ..log_parser.template_miner import LogTemplateMiner
from .websocket import WebSocketManager

logger = logging.getLogger(__name__)


class LogLineRequest(BaseModel):
    """单条日志请求模型。"""
    log_line: str = Field(..., description="原始日志行")
    service: Optional[str] = Field(None, description="服务名（可选）")


class BatchLogRequest(BaseModel):
    """批量日志请求模型。"""
    logs: List[str] = Field(..., description="日志行列表")
    service: Optional[str] = Field(None, description="服务名（可选）")


class ServiceCallRequest(BaseModel):
    """服务调用记录请求模型。"""
    source_service: str
    target_service: str
    http_method: str = "GET"
    http_status: int = 200
    latency_ms: float = 0.0
    trace_id: Optional[str] = None


class ScenarioRequest(BaseModel):
    """分析场景请求。"""
    fault_service: str
    description: Optional[str] = None


def load_config(config_path: str = "config.yaml") -> dict:
    """加载配置文件。"""
    path = Path(config_path)
    if not path.exists():
        logger.warning("配置文件不存在: %s，使用默认配置", path)
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def create_app(config: Optional[dict] = None) -> FastAPI:
    """创建 FastAPI 应用。

    Args:
        config: 配置字典，若为 None 则从 config.yaml 加载。

    Returns:
        FastAPI 应用实例。
    """
    if config is None:
        config = load_config()

    ch_config = config.get("clickhouse", {})
    lp_config = config.get("log_parser", {})

    ch_client = ClickHouseClient(
        host=ch_config.get("host", "localhost"),
        port=ch_config.get("port", 9000),
        username=ch_config.get("username", "default"),
        password=ch_config.get("password", ""),
        database=ch_config.get("database", "log_analyzer"),
    )

    try:
        create_tables(ch_client)
    except Exception as e:
        logger.warning("ClickHouse 表创建失败（离线模式可忽略）: %s", e)

    template_miner = LogTemplateMiner(
        similarity_threshold=lp_config.get("similarity_threshold", 0.85),
        max_templates=lp_config.get("max_templates", 10000),
        min_cluster_size=lp_config.get("min_cluster_size", 3),
        preprocess_config=lp_config.get("preprocessing", {}),
    )

    ws_manager = WebSocketManager()

    app = FastAPI(
        title="Log Root Cause Analyzer",
        description="微服务日志根因分析系统 API",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.ch_client = ch_client
    app.state.template_miner = template_miner
    app.state.ws_manager = ws_manager
    app.state.config = config

    @app.get("/api/health")
    async def health_check() -> dict:
        """健康检查。"""
        return {
            "status": "healthy",
            "templates_count": len(template_miner.get_templates()),
            "ws_connections": ws_manager.connection_count(),
        }

    @app.post("/api/logs/ingest")
    async def ingest_log(request: LogLineRequest) -> dict:
        """接收单条日志进行分析。"""
        template, is_new = template_miner.process_log(
            request.log_line, service=request.service
        )
        result = {
            "matched": template is not None,
            "is_new_template": is_new,
            "template": template.template if template else None,
            "template_count": template.count if template else 0,
            "service": request.service,
        }

        if template:
            try:
                ch_client.insert_log_template(
                    template.template,
                    template.count,
                    template.service,
                    template.examples[-3:],
                )
            except Exception as e:
                logger.debug("ClickHouse 写入失败（离线模式）: %s", e)

        await ws_manager.broadcast(json.dumps({
            "type": "new_log",
            "data": result,
        }))

        return result

    @app.post("/api/logs/batch")
    async def ingest_batch_logs(request: BatchLogRequest) -> dict:
        """批量接收日志。"""
        stats = template_miner.process_batch(request.logs, service=request.service)

        try:
            templates = template_miner.export_templates()
            ch_client.batch_insert_templates(templates[-100:])
        except Exception as e:
            logger.debug("批量写入 ClickHouse 失败（离线模式）: %s", e)

        await ws_manager.broadcast(json.dumps({
            "type": "batch_stats",
            "data": stats,
        }))

        return stats

    @app.post("/api/service-calls")
    async def record_service_call(request: ServiceCallRequest) -> dict:
        """记录服务调用。"""
        try:
            ch_client.insert_service_call(
                source_service=request.source_service,
                target_service=request.target_service,
                http_method=request.http_method,
                http_status=request.http_status,
                latency_ms=request.latency_ms,
                trace_id=request.trace_id,
            )
        except Exception as e:
            logger.debug("服务调用写入失败: %s", e)

        if request.http_status >= 500:
            await ws_manager.broadcast(json.dumps({
                "type": "error_call",
                "data": {
                    "source": request.source_service,
                    "target": request.target_service,
                    "status": request.http_status,
                    "latency": request.latency_ms,
                    "trace_id": request.trace_id,
                },
            }))

        return {"status": "recorded"}

    @app.get("/api/topology")
    async def get_topology(time_range: Optional[str] = None) -> dict:
        """获取服务调用拓扑。"""
        try:
            topology = ch_client.get_service_call_topology(
                time_range=tuple(time_range.split(",")) if time_range else None
            )
        except Exception as e:
            logger.debug("获取拓扑失败: %s", e)
            topology = []

        services = set()
        nodes = []
        edges = []

        for call in topology:
            services.add(call["source"])
            services.add(call["target"])
            edges.append({
                "source": call["source"],
                "target": call["target"],
                "total_calls": call["total_calls"],
                "error_calls": call["error_calls"],
                "avg_latency": call["avg_latency"],
                "has_errors": call["error_calls"] > 0,
            })

        for svc in services:
            nodes.append({
                "id": svc,
                "name": svc,
            })

        return {"nodes": nodes, "edges": edges}

    @app.get("/api/error-trend")
    async def get_error_trend(
        service: Optional[str] = None,
        time_range: Optional[str] = None,
        granularity: str = "minute",
    ) -> dict:
        """获取错误趋势。"""
        try:
            trend = ch_client.get_error_trend(
                service=service,
                time_range=tuple(time_range.split(",")) if time_range else None,
                granularity=granularity,
            )
        except Exception as e:
            logger.debug("获取错误趋势失败: %s", e)
            trend = []

        return {"trend": trend}

    @app.get("/api/templates")
    async def get_templates(
        service: Optional[str] = None,
        limit: int = 100,
    ) -> dict:
        """获取日志模板。"""
        try:
            templates = ch_client.get_log_templates(service=service, limit=limit)
        except Exception as e:
            logger.debug("获取模板失败: %s", e)
            templates = template_miner.export_templates()

        return {"templates": templates}

    @app.get("/api/stats")
    async def get_stats() -> dict:
        """获取系统统计信息。"""
        return {
            "template_stats": template_miner.get_stats(),
            "ws_connections": ws_manager.connection_count(),
        }

    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        """WebSocket 端点，用于实时推送。"""
        await ws_manager.connect(websocket)
        try:
            while True:
                data = await websocket.receive_text()
                logger.debug("收到 WebSocket 消息: %s", data)
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)

    return app
