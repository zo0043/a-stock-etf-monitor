#!/usr/bin/env python3
"""
新闻爬虫
从东方财富 / 新浪财经 / akshare 获取财经新闻
"""

import logging
import re
import urllib.request
import urllib.parse
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class NewsCrawler:
    """财经新闻爬虫"""

    # 东方财富新闻 API
    EASTMONEY_NEWS_URL = "https://search-api-web.eastmoney.com/search/jsonp"

    # 用户代理
    USER_AGENT = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}

    def fetch_news(
        self,
        keyword: str,
        count: int = 20,
        source: str = "auto",
    ) -> List[Dict]:
        """获取关键词相关新闻

        Args:
            keyword: 搜索关键词
            count: 获取条数
            source: 来源 (eastmoney / akshare / auto)

        Returns:
            新闻列表，每条: {title, content, source, url, time}
        """
        news: List[Dict] = []

        if source in ("auto", "akshare"):
            news.extend(self._fetch_akshare(keyword, count))

        if len(news) < count and source in ("auto", "eastmoney"):
            remaining = count - len(news)
            news.extend(self._fetch_eastmoney(keyword, remaining))

        return news[:count]

    def fetch_etf_news(
        self,
        etf_name: str,
        sector_keywords: List[str] = None,
        count: int = 20,
    ) -> List[Dict]:
        """获取 ETF 相关新闻

        Args:
            etf_name: ETF 名称（如 '半导体'）
            sector_keywords: 板块关联关键词列表
            count: 总条数上限
        """
        all_news: List[Dict] = []
        seen_titles = set()

        # 用 ETF 名称搜索
        for item in self.fetch_news(etf_name, count=count):
            if item["title"] not in seen_titles:
                all_news.append(item)
                seen_titles.add(item["title"])

        # 用关联关键词补充
        if sector_keywords and len(all_news) < count:
            for kw in sector_keywords[:3]:
                if len(all_news) >= count:
                    break
                for item in self.fetch_news(kw, count=5):
                    if item["title"] not in seen_titles:
                        all_news.append(item)
                        seen_titles.add(item["title"])

        return all_news[:count]

    # ------------------------------------------------------------------
    # 数据源实现
    # ------------------------------------------------------------------

    def _fetch_akshare(self, keyword: str, count: int) -> List[Dict]:
        """通过 akshare 获取新闻"""
        try:
            import akshare as ak

            # 尝试 CCTV 财经新闻
            try:
                df = ak.news_cctv(date=datetime.now().strftime("%Y%m%d"))
                if df is not None and not df.empty:
                    results = []
                    for _, row in df.iterrows():
                        title = str(row.get("title", ""))
                        content = str(row.get("content", ""))
                        if keyword in title or keyword in content:
                            results.append({
                                "title": title,
                                "content": content[:500],
                                "source": "CCTV",
                                "url": "",
                                "time": str(row.get("date", "")),
                            })
                            if len(results) >= count:
                                break
                    if results:
                        return results
            except Exception as e:
                logger.debug("akshare CCTV 新闻获取失败: %s", e)

            # 尝试东方财富快讯
            try:
                df = ak.stock_info_global_em()
                if df is not None and not df.empty:
                    results = []
                    for _, row in df.iterrows():
                        title = str(row.get("标题", row.get("title", "")))
                        content = str(row.get("内容", row.get("content", "")))
                        if keyword in title or keyword in content:
                            results.append({
                                "title": title,
                                "content": content[:500],
                                "source": "东方财富",
                                "url": "",
                                "time": str(row.get("发布时间", row.get("datetime", ""))),
                            })
                            if len(results) >= count:
                                break
                    return results
            except Exception as e:
                logger.debug("akshare 东方财富快讯获取失败: %s", e)

        except ImportError:
            logger.warning("akshare 未安装")
        except Exception as e:
            logger.warning("akshare 新闻获取失败: %s", e)

        return []

    def _fetch_eastmoney(self, keyword: str, count: int) -> List[Dict]:
        """通过东方财富搜索 API 获取新闻"""
        try:
            params = {
                "cb": "jQuery_callback",
                "param": json.dumps({
                    "uid": "",
                    "keyword": keyword,
                    "type": ["cmsArticleWebOld"],
                    "client": "web",
                    "clientType": "web",
                    "clientVersion": "curr",
                    "param": {
                        "cmsArticleWebOld": {
                            "searchScope": "default",
                            "sort": "default",
                            "pageIndex": 1,
                            "pageSize": count,
                            "preTag": "",
                            "postTag": "",
                        }
                    }
                }),
            }

            url = f"{self.EASTMONEY_NEWS_URL}?{urllib.parse.urlencode(params)}"
            req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT})

            with urllib.request.urlopen(req, timeout=10) as resp:
                text = resp.read().decode("utf-8")
                # 解析 JSONP
                json_str = re.search(r"jQuery_callback\((.*)\)", text)
                if not json_str:
                    return []
                data = json.loads(json_str.group(1))

            results = []
            articles = (
                data.get("result", {})
                .get("cmsArticleWebOld", {})
                .get("list", [])
            )
            for art in articles:
                title = art.get("title", "").replace("<em>", "").replace("</em>", "")
                content = art.get("content", "")[:500]
                results.append({
                    "title": title,
                    "content": content,
                    "source": "东方财富",
                    "url": art.get("url", ""),
                    "time": art.get("date", ""),
                })

            return results
        except Exception as e:
            logger.warning("东方财富新闻搜索失败: %s", e)
            return []
