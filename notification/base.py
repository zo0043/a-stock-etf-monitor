#!/usr/bin/env python3
"""
通知基类
"""

import logging
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)


class NotificationBase(ABC):
    """通知推送基类"""

    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def send(self, title: str, body: str, **kwargs) -> bool:
        """发送通知

        Args:
            title: 标题
            body: 内容

        Returns:
            是否发送成功
        """
        ...

    def send_alert(self, etf_name: str, alert_type: str, message: str) -> bool:
        """发送预警通知"""
        icon = "🔴" if alert_type == "risk" else "✨"
        title = f"{icon} {etf_name} {alert_type}"
        return self.send(title, message)
