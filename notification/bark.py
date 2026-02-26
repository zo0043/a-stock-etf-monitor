#!/usr/bin/env python3
"""
Bark 推送通知
"""

import json
import logging
import os
import urllib.parse
import urllib.request
from typing import Optional

from .base import NotificationBase

logger = logging.getLogger(__name__)


class BarkNotifier(NotificationBase):
    """Bark 推送通知"""

    BASE_URL = "https://api.day.app"

    def __init__(self, config: dict):
        super().__init__(config)
        self.bark_key = config.get("bark_key") or os.environ.get("BARK_KEY", "")
        self.group = config.get("bark_group", "A股ETF")

    def send(self, title: str, body: str, **kwargs) -> bool:
        """通过 Bark 发送推送

        Args:
            title: 标题
            body: 内容
            **kwargs: 额外参数 (group, url, icon 等)

        Returns:
            是否成功
        """
        if not self.bark_key:
            logger.warning("Bark key 未配置")
            return False

        try:
            group = kwargs.get("group", self.group)
            title_enc = urllib.parse.quote(title)
            body_enc = urllib.parse.quote(body)
            group_enc = urllib.parse.quote(group)

            url = f"{self.BASE_URL}/{self.bark_key}/{title_enc}/{body_enc}?group={group_enc}"

            # 附加参数
            if kwargs.get("url"):
                url += f"&url={urllib.parse.quote(kwargs['url'])}"
            if kwargs.get("icon"):
                url += f"&icon={urllib.parse.quote(kwargs['icon'])}"

            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                success = data.get("code") == 200
                if success:
                    logger.info("Bark 推送成功: %s", title)
                else:
                    logger.warning("Bark 推送失败: %s", data)
                return success

        except Exception as e:
            logger.error("Bark 推送异常: %s", e)
            return False
