#!/usr/bin/env python3
"""
回测引擎
封装 backtesting.py 的 Backtest 类，提供简洁 API
"""

import logging
from typing import Dict, Optional, Type

import pandas as pd
from backtesting import Backtest, Strategy

from .strategies import get_strategy, STRATEGY_REGISTRY

logger = logging.getLogger(__name__)


class BacktestEngine:
    """回测引擎

    示例::

        engine = BacktestEngine()
        result = engine.run(df, strategy="rsi")
        print(result["summary"])
    """

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}

    def run(
        self,
        data: pd.DataFrame,
        strategy: str = "rsi",
        cash: float = 100000,
        commission: float = 0.001,
        exclusive_orders: bool = True,
        **strategy_params,
    ) -> Dict:
        """执行回测

        Args:
            data: OHLCV 数据 (需要 Open/High/Low/Close/Volume 列)
            strategy: 策略名 (rsi/macd/bollinger/combo)
            cash: 初始资金
            commission: 手续费率
            exclusive_orders: 是否互斥订单
            **strategy_params: 策略参数覆盖

        Returns:
            回测结果字典
        """
        strategy_cls = get_strategy(strategy)

        # 确保数据列名正确
        data = self._prepare_data(data)

        bt = Backtest(
            data,
            strategy_cls,
            cash=cash,
            commission=commission,
            exclusive_orders=exclusive_orders,
        )

        stats = bt.run(**strategy_params)

        return {
            "stats": stats,
            "summary": self._extract_summary(stats),
            "bt": bt,
        }

    def run_all_strategies(
        self,
        data: pd.DataFrame,
        cash: float = 100000,
        commission: float = 0.001,
    ) -> Dict[str, Dict]:
        """对同一份数据运行所有策略并比较

        Returns:
            {策略名: 回测结果}
        """
        results = {}
        for name in STRATEGY_REGISTRY:
            try:
                result = self.run(data, strategy=name, cash=cash, commission=commission)
                results[name] = result
                logger.info("策略 %s 完成: 收益 %.2f%%", name, result["summary"]["return_pct"])
            except Exception as e:
                logger.error("策略 %s 回测失败: %s", name, e)
                results[name] = {"error": str(e)}
        return results

    def optimize(
        self,
        data: pd.DataFrame,
        strategy: str = "rsi",
        cash: float = 100000,
        commission: float = 0.001,
        maximize: str = "Sharpe Ratio",
        **param_ranges,
    ) -> Dict:
        """参数优化

        Args:
            param_ranges: 参数范围，如 rsi_lower=range(20,40,5)

        Returns:
            最优参数和结果
        """
        strategy_cls = get_strategy(strategy)
        data = self._prepare_data(data)

        bt = Backtest(
            data,
            strategy_cls,
            cash=cash,
            commission=commission,
            exclusive_orders=True,
        )

        try:
            stats = bt.optimize(maximize=maximize, **param_ranges)
            return {
                "stats": stats,
                "summary": self._extract_summary(stats),
                "bt": bt,
            }
        except Exception as e:
            logger.error("优化失败: %s", e)
            return {"error": str(e)}

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------

    @staticmethod
    def _prepare_data(data: pd.DataFrame) -> pd.DataFrame:
        """准备回测数据，确保列名和索引格式正确"""
        df = data.copy()

        # 统一列名
        col_map = {}
        for c in df.columns:
            cl = c.lower()
            if cl == "open":
                col_map[c] = "Open"
            elif cl == "high":
                col_map[c] = "High"
            elif cl == "low":
                col_map[c] = "Low"
            elif cl == "close":
                col_map[c] = "Close"
            elif cl == "volume":
                col_map[c] = "Volume"
        df = df.rename(columns=col_map)

        # 确保必要列存在
        for col in ["Open", "High", "Low", "Close"]:
            if col not in df.columns:
                raise ValueError(f"数据缺少 {col} 列")

        if "Volume" not in df.columns:
            df["Volume"] = 0

        # 确保索引是 DatetimeIndex
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)

        # 去除时区
        if df.index.tz is not None:
            df.index = df.index.tz_localize(None)

        # 去除 NaN
        df = df.dropna(subset=["Open", "High", "Low", "Close"])

        return df

    @staticmethod
    def _extract_summary(stats) -> Dict:
        """提取回测关键指标"""
        try:
            return {
                "return_pct": round(float(stats.get("Return [%]", 0)), 2),
                "annual_return_pct": round(float(stats.get("Return (Ann.) [%]", 0)), 2),
                "sharpe_ratio": round(float(stats.get("Sharpe Ratio", 0)), 2),
                "max_drawdown_pct": round(float(stats.get("Max. Drawdown [%]", 0)), 2),
                "win_rate_pct": round(float(stats.get("Win Rate [%]", 0)), 2),
                "total_trades": int(stats.get("# Trades", 0)),
                "buy_hold_return_pct": round(float(stats.get("Buy & Hold Return [%]", 0)), 2),
                "avg_trade_pct": round(float(stats.get("Avg. Trade [%]", 0)), 2),
                "profit_factor": round(float(stats.get("Profit Factor", 0)), 2),
                "duration_days": str(stats.get("Duration", "")),
                "start": str(stats.get("Start", "")),
                "end": str(stats.get("End", "")),
                "final_equity": round(float(stats.get("Equity Final [$]", 0)), 2),
            }
        except Exception as e:
            logger.error("提取回测摘要失败: %s", e)
            return {}
