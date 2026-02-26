#!/usr/bin/env python3
"""
图表生成器
K线图、雷达图、热力图、趋势图
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from .templates import ChartTemplates

logger = logging.getLogger(__name__)


class ChartGenerator:
    """图表生成器"""

    def __init__(self, config: dict = None):
        self.config = config or {}
        self.output_dir = ChartTemplates.get_output_dir(config)
        ChartTemplates.setup_matplotlib()

    # ================================================================
    # K 线图
    # ================================================================

    def candlestick(
        self,
        data: pd.DataFrame,
        title: str = "K线图",
        indicators: Dict = None,
        filename: str = None,
    ) -> str:
        """生成 K 线图 + 技术指标叠加

        Args:
            data: OHLCV 数据
            title: 标题
            indicators: 指标序列字典（用于叠加绘制）
            filename: 输出文件名

        Returns:
            保存的文件路径
        """
        try:
            import mplfinance as mpf

            if not filename:
                filename = f"kline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = self.output_dir / filename

            # 准备数据
            df = data.copy()
            if not isinstance(df.index, pd.DatetimeIndex):
                df.index = pd.to_datetime(df.index)
            if df.index.tz is not None:
                df.index = df.index.tz_localize(None)

            # 附加指标线
            add_plots = []
            if indicators:
                series_map = indicators.get("_series", indicators)
                # 布林带
                for key, color in [
                    ("boll_upper_series", "blue"),
                    ("boll_middle_series", "orange"),
                    ("boll_lower_series", "blue"),
                ]:
                    s = series_map.get(key)
                    if s is not None and isinstance(s, pd.Series):
                        aligned = s.reindex(df.index)
                        add_plots.append(mpf.make_addplot(aligned, color=color, width=0.7))

                # MACD 柱
                macd_bar = series_map.get("macd_bar_series")
                if macd_bar is not None and isinstance(macd_bar, pd.Series):
                    aligned = macd_bar.reindex(df.index)
                    colors = ["red" if v >= 0 else "green" for v in aligned.fillna(0)]
                    add_plots.append(
                        mpf.make_addplot(aligned, type="bar", panel=2, color=colors, width=0.5)
                    )

            # 绘图
            kwargs = {
                "type": "candle",
                "title": title,
                "volume": True,
                "style": "charles",
                "figsize": (14, 8),
                "savefig": str(filepath),
            }
            if add_plots:
                kwargs["addplot"] = add_plots

            mpf.plot(df, **kwargs)

            logger.info("K线图已保存: %s", filepath)
            return str(filepath)

        except ImportError:
            logger.error("mplfinance 未安装，无法生成 K 线图")
            return ""
        except Exception as e:
            logger.error("生成 K 线图失败: %s", e)
            return ""

    # ================================================================
    # 雷达图（评分卡）
    # ================================================================

    def radar_chart(
        self,
        scores: Dict,
        title: str = "多维度评分",
        filename: str = None,
    ) -> str:
        """生成雷达图

        Args:
            scores: {维度名: 分数(0-100)} 或评分详情字典
            title: 标题
            filename: 输出文件名

        Returns:
            文件路径
        """
        import matplotlib.pyplot as plt

        if not filename:
            filename = f"radar_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = self.output_dir / filename

        # 从评分卡提取维度数据
        if "technical" in scores and isinstance(scores["technical"], dict):
            dims = {}
            tech = scores["technical"].get("details", {})
            for k, v in tech.items():
                label_map = {
                    "rsi": "RSI", "macd": "MACD", "ma_trend": "均线",
                    "boll": "布林带", "kdj": "KDJ",
                }
                label = label_map.get(k, k)
                dims[label] = v / 20 * 100  # 转换为 0-100

            cap = scores["capital"].get("details", {})
            dims["成交量"] = cap.get("volume", 25) / 50 * 100
            dims["资金流向"] = cap.get("fund_flow", 25) / 50 * 100

            sent = scores["sentiment"].get("details", {})
            dims["情绪"] = sent.get("news_sentiment", 50)
        else:
            dims = scores

        if not dims:
            logger.warning("雷达图无数据")
            return ""

        labels = list(dims.keys())
        values = [max(0, min(100, v)) for v in dims.values()]

        # 闭合
        N = len(labels)
        angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
        values_closed = values + [values[0]]
        angles_closed = angles + [angles[0]]

        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"polar": True})

        ax.fill(angles_closed, values_closed, alpha=0.25, color=ChartTemplates.COLORS["blue"])
        ax.plot(angles_closed, values_closed, "o-", linewidth=2, color=ChartTemplates.COLORS["blue"])

        ax.set_xticks(angles)
        ax.set_xticklabels(labels, fontsize=12)
        ax.set_ylim(0, 100)
        ax.set_title(title, fontsize=16, pad=20)

        # 标注数值
        for angle, value, label in zip(angles, values, labels):
            ax.annotate(
                f"{value:.0f}",
                xy=(angle, value),
                xytext=(0, 10),
                textcoords="offset points",
                ha="center",
                fontsize=10,
                fontweight="bold",
            )

        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches="tight")
        plt.close()

        logger.info("雷达图已保存: %s", filepath)
        return str(filepath)

    # ================================================================
    # 板块热力图
    # ================================================================

    def heatmap(
        self,
        results: List[Dict],
        title: str = "ETF 评分热力图",
        filename: str = None,
    ) -> str:
        """生成板块热力图

        Args:
            results: 分析结果列表
            title: 标题

        Returns:
            文件路径
        """
        import matplotlib.pyplot as plt
        from matplotlib.colors import Normalize
        from matplotlib.cm import ScalarMappable

        if not results:
            return ""

        if not filename:
            filename = f"heatmap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = self.output_dir / filename

        names = [r.get("name", r.get("ticker", "")) for r in results]
        changes = [r.get("daily_chg", 0) for r in results]
        risks = [r.get("risk", 50) for r in results]

        fig, axes = plt.subplots(1, 2, figsize=(14, max(6, len(names) * 0.4)))

        # 涨跌幅热力图
        ax1 = axes[0]
        norm1 = Normalize(vmin=min(changes) - 1, vmax=max(changes) + 1)
        cmap1 = plt.cm.RdYlGn
        colors1 = [cmap1(norm1(c)) for c in changes]
        bars1 = ax1.barh(names, changes, color=colors1, edgecolor="white")
        ax1.set_title("日涨跌幅 (%)", fontsize=14)
        ax1.axvline(x=0, color="black", linewidth=0.8)
        for bar, val in zip(bars1, changes):
            ax1.text(
                bar.get_width() + (0.05 if val >= 0 else -0.05),
                bar.get_y() + bar.get_height() / 2,
                f"{val:+.2f}%",
                va="center",
                ha="left" if val >= 0 else "right",
                fontsize=9,
            )

        # 风险评分热力图
        ax2 = axes[1]
        norm2 = Normalize(vmin=0, vmax=100)
        cmap2 = plt.cm.RdYlGn_r
        colors2 = [cmap2(norm2(r)) for r in risks]
        bars2 = ax2.barh(names, risks, color=colors2, edgecolor="white")
        ax2.set_title("风险评分 (0-100)", fontsize=14)
        for bar, val in zip(bars2, risks):
            ax2.text(
                bar.get_width() + 1,
                bar.get_y() + bar.get_height() / 2,
                f"{val}",
                va="center",
                fontsize=9,
            )

        fig.suptitle(title, fontsize=16, y=1.02)
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches="tight")
        plt.close()

        logger.info("热力图已保存: %s", filepath)
        return str(filepath)

    # ================================================================
    # 历史评分趋势
    # ================================================================

    def score_trend(
        self,
        history: List[Dict],
        title: str = "评分趋势",
        filename: str = None,
    ) -> str:
        """历史评分趋势图

        Args:
            history: [{date, total, technical, capital, sentiment}, ...]
        """
        import matplotlib.pyplot as plt

        if not history:
            return ""

        if not filename:
            filename = f"trend_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = self.output_dir / filename

        dates = [h.get("date", "") for h in history]
        totals = [h.get("total", 0) for h in history]
        techs = [h.get("technical", 0) for h in history]
        caps = [h.get("capital", 0) for h in history]
        sents = [h.get("sentiment", 0) for h in history]

        fig, ax = plt.subplots(figsize=(12, 6))

        ax.plot(dates, totals, "o-", label="综合评分", linewidth=2, color=ChartTemplates.COLORS["blue"])
        ax.plot(dates, techs, "s--", label="技术面", linewidth=1, color=ChartTemplates.COLORS["green"])
        ax.plot(dates, caps, "^--", label="资金面", linewidth=1, color=ChartTemplates.COLORS["orange"])
        ax.plot(dates, sents, "d--", label="情绪面", linewidth=1, color=ChartTemplates.COLORS["purple"])

        ax.axhline(y=60, color="green", linestyle=":", alpha=0.5, label="推荐线(60)")
        ax.axhline(y=40, color="red", linestyle=":", alpha=0.5, label="警戒线(40)")

        ax.set_title(title, fontsize=16)
        ax.set_ylabel("评分", fontsize=12)
        ax.set_ylim(0, 100)
        ax.legend(loc="upper left")

        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches="tight")
        plt.close()

        logger.info("趋势图已保存: %s", filepath)
        return str(filepath)
