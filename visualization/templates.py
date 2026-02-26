#!/usr/bin/env python3
"""
图表模板
定义颜色方案、字体、布局等通用配置
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# 默认输出目录
DEFAULT_OUTPUT_DIR = Path(__file__).parent.parent / "output"


class ChartTemplates:
    """图表样式模板"""

    # 颜色方案
    COLORS = {
        "red": "#E74C3C",
        "green": "#27AE60",
        "blue": "#3498DB",
        "orange": "#F39C12",
        "purple": "#9B59B6",
        "gray": "#95A5A6",
        "dark": "#2C3E50",
        "light_bg": "#F8F9FA",
        "grid": "#E0E0E0",
    }

    # 评分等级颜色
    GRADE_COLORS = {
        "A+": "#27AE60",
        "A": "#2ECC71",
        "B+": "#3498DB",
        "B": "#F39C12",
        "C+": "#E67E22",
        "C": "#E74C3C",
        "D": "#C0392B",
    }

    # 板块颜色
    SECTOR_COLORS = {
        "宽基": "#3498DB",
        "行业": "#E74C3C",
        "商品": "#F39C12",
    }

    # 热力图配色
    HEATMAP_CMAP = "RdYlGn"

    # 雷达图维度
    RADAR_DIMENSIONS = ["RSI", "MACD", "均线", "布林带", "KDJ", "成交量"]

    @classmethod
    def setup_matplotlib(cls) -> None:
        """配置 matplotlib 中文支持和样式"""
        import matplotlib
        matplotlib.use("Agg")  # 非交互模式

        import matplotlib.pyplot as plt

        # 中文字体
        plt.rcParams["font.sans-serif"] = [
            "Arial Unicode MS",  # macOS
            "SimHei",            # Windows
            "WenQuanYi Micro Hei",  # Linux
            "DejaVu Sans",
        ]
        plt.rcParams["axes.unicode_minus"] = False
        plt.rcParams["figure.dpi"] = 150
        plt.rcParams["figure.facecolor"] = "white"
        plt.rcParams["axes.facecolor"] = cls.COLORS["light_bg"]
        plt.rcParams["axes.grid"] = True
        plt.rcParams["grid.alpha"] = 0.3

    @classmethod
    def get_output_dir(cls, config: dict = None) -> Path:
        """获取输出目录"""
        if config and config.get("output_dir"):
            p = Path(config["output_dir"])
        else:
            p = DEFAULT_OUTPUT_DIR
        p.mkdir(parents=True, exist_ok=True)
        return p
