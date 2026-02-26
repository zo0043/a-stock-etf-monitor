#!/usr/bin/env python3
"""
数据获取层
统一封装 yfinance / akshare 数据接口，支持缓存和降级
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class DataFetcher:
    """统一数据获取接口"""

    def __init__(self, config: dict):
        self.config = config
        self._cache: Dict[str, Tuple[datetime, pd.DataFrame]] = {}
        self._cache_ttl = config.get("cache_ttl_minutes", 5)

    # ------------------------------------------------------------------
    # 行情数据
    # ------------------------------------------------------------------

    def get_etf_history(
        self,
        ticker: str,
        period: str = "6mo",
        interval: str = "1d",
    ) -> Optional[pd.DataFrame]:
        """获取 ETF 历史行情

        Args:
            ticker: Yahoo Finance 格式代码，如 510300.SS
            period: 时间跨度，如 3mo / 6mo / 1y
            interval: K 线周期，如 1d / 1wk

        Returns:
            包含 Open/High/Low/Close/Volume 列的 DataFrame
        """
        cache_key = f"hist_{ticker}_{period}_{interval}"
        cached = self._get_cache(cache_key)
        if cached is not None:
            return cached

        try:
            import yfinance as yf

            etf = yf.Ticker(ticker)
            hist = etf.history(period=period, interval=interval)
            if hist.empty:
                logger.warning("yfinance 返回空数据: %s", ticker)
                return None

            # 统一列名
            hist = self._normalize_columns(hist)
            self._set_cache(cache_key, hist)
            return hist
        except Exception as e:
            logger.error("获取行情失败 %s: %s", ticker, e)
            return None

    def get_etf_history_by_date(
        self,
        ticker: str,
        start: str,
        end: str,
        interval: str = "1d",
    ) -> Optional[pd.DataFrame]:
        """按日期范围获取行情

        Args:
            ticker: Yahoo Finance 格式代码
            start: 起始日期 YYYY-MM-DD
            end: 结束日期 YYYY-MM-DD
            interval: K线周期
        """
        cache_key = f"hist_{ticker}_{start}_{end}_{interval}"
        cached = self._get_cache(cache_key)
        if cached is not None:
            return cached

        try:
            import yfinance as yf

            etf = yf.Ticker(ticker)
            hist = etf.history(start=start, end=end, interval=interval)
            if hist.empty:
                logger.warning("yfinance 返回空数据: %s (%s~%s)", ticker, start, end)
                return None
            hist = self._normalize_columns(hist)
            self._set_cache(cache_key, hist)
            return hist
        except Exception as e:
            logger.error("按日期获取行情失败 %s: %s", ticker, e)
            return None

    # ------------------------------------------------------------------
    # 板块数据
    # ------------------------------------------------------------------

    def get_sector_data(self) -> Dict:
        """获取板块行情数据（行业 + 概念 + 指数）"""
        result: Dict = {"industries": pd.DataFrame(), "concepts": pd.DataFrame(), "indices": {}}

        try:
            import akshare as ak

            # 行业板块
            try:
                industries = ak.stock_board_industry_name_em()
                industries = industries.rename(columns={
                    "板块名称": "name",
                    "涨跌幅": "change_pct",
                    "领涨股票": "leading_stock",
                })
                industries = industries.sort_values("change_pct", ascending=False)
                result["industries"] = industries
            except Exception as e:
                logger.warning("获取行业板块失败: %s", e)

            # 概念板块
            try:
                concepts = ak.stock_board_concept_name_em()
                concepts = concepts.rename(columns={
                    "板块名称": "name",
                    "涨跌幅": "change_pct",
                })
                concepts = concepts.sort_values("change_pct", ascending=False)
                result["concepts"] = concepts
            except Exception as e:
                logger.warning("获取概念板块失败: %s", e)

            # 市场指数
            try:
                idx_df = ak.stock_zh_index_spot_em()
                for code, name in [("000001", "上证"), ("399001", "深证"), ("399006", "创业板")]:
                    matched = idx_df[idx_df["代码"] == code]
                    if len(matched) > 0:
                        row = matched.iloc[0]
                        result["indices"][name] = {
                            "price": float(row["最新价"]),
                            "change_pct": float(row["涨跌幅"]),
                        }
            except Exception as e:
                logger.warning("获取指数数据失败: %s", e)

        except ImportError:
            logger.error("akshare 未安装，板块数据不可用")

        return result

    def get_etf_realtime(self, ticker: str) -> Optional[Dict]:
        """获取 ETF 实时价格"""
        try:
            import yfinance as yf

            etf = yf.Ticker(ticker)
            info = etf.fast_info
            return {
                "price": getattr(info, "last_price", None),
                "previous_close": getattr(info, "previous_close", None),
                "market_cap": getattr(info, "market_cap", None),
            }
        except Exception as e:
            logger.error("获取实时数据失败 %s: %s", ticker, e)
            return None

    # ------------------------------------------------------------------
    # 资金流向
    # ------------------------------------------------------------------

    def get_fund_flow(self, symbol: str) -> Optional[Dict]:
        """获取 ETF/板块资金流向

        Args:
            symbol: 6位代码（不含后缀），如 510300
        """
        try:
            import akshare as ak

            df = ak.fund_etf_fund_daily_em()
            matched = df[df["基金代码"] == symbol]
            if matched.empty:
                return None
            row = matched.iloc[0]
            return {
                "net_inflow": float(row.get("净流入", 0)),
                "buy_amount": float(row.get("买入额", 0)),
                "sell_amount": float(row.get("卖出额", 0)),
            }
        except Exception as e:
            logger.debug("资金流向获取失败 %s: %s", symbol, e)
            return None

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
        """统一 DataFrame 列名为标准格式"""
        rename_map = {}
        for col in df.columns:
            lower = col.lower()
            if lower == "open":
                rename_map[col] = "Open"
            elif lower == "high":
                rename_map[col] = "High"
            elif lower == "low":
                rename_map[col] = "Low"
            elif lower == "close":
                rename_map[col] = "Close"
            elif lower == "volume":
                rename_map[col] = "Volume"
        if rename_map:
            df = df.rename(columns=rename_map)
        return df

    def _get_cache(self, key: str) -> Optional[pd.DataFrame]:
        """读取缓存"""
        if key in self._cache:
            ts, data = self._cache[key]
            if (datetime.now() - ts).total_seconds() < self._cache_ttl * 60:
                return data
            del self._cache[key]
        return None

    def _set_cache(self, key: str, data: pd.DataFrame) -> None:
        """写入缓存"""
        self._cache[key] = (datetime.now(), data)

    @staticmethod
    def ticker_to_code(ticker: str) -> str:
        """510300.SS → 510300"""
        return ticker.split(".")[0]

    @staticmethod
    def code_to_ticker(code: str) -> str:
        """510300 → 510300.SS（自动判断交易所）"""
        code = code.strip()
        if "." in code:
            return code
        if code.startswith("5") or code.startswith("6"):
            return f"{code}.SS"
        elif code.startswith("1") or code.startswith("0") or code.startswith("3"):
            return f"{code}.SZ"
        return f"{code}.SS"
