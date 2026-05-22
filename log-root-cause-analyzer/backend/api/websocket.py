"""WebSocket 连接管理器。

管理 WebSocket 连接并提供广播功能。
"""

from __future__ import annotations

import logging
from typing import Set

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """WebSocket 连接管理器。"""

    def __init__(self) -> None:
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        """接受新连接。"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info("WebSocket 客户端已连接，当前连接数: %d", len(self.active_connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """断开连接。"""
        self.active_connections.discard(websocket)
        logger.info("WebSocket 客户端已断开，当前连接数: %d", len(self.active_connections))

    async def broadcast(self, message: str) -> None:
        """向所有连接广播消息。

        Args:
            message: 要广播的消息字符串。
        """
        disconnected: Set[WebSocket] = set()
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.debug("WebSocket 发送失败: %s", e)
                disconnected.add(connection)

        for conn in disconnected:
            self.disconnect(conn)

    async def send_to(self, websocket: WebSocket, message: str) -> None:
        """向特定连接发送消息。"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.debug("WebSocket 发送失败: %s", e)
            self.disconnect(websocket)

    def connection_count(self) -> int:
        """获取当前连接数。"""
        return len(self.active_connections)
