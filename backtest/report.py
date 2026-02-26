#!/usr/bin/env python3
"""
回测报告生成
格式化输出回测结果
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class BacktestReport:
    """回测报告生成器"""

    @staticmethod
    def format_summary(summary: Dict, strategy_name: str = "", etf_name: str = "") -> str:
        """格式化单策略回测摘要

        Args:
            summary: BacktestEngine.run() 返回的 summary
            strategy_name: 策略名称
            etf_name: ETF 名称

        Returns:
            格式化的报告字符串
        """
        lines = []
        header = "📊 回测报告"
        if etf_name:
            header += f" - {etf_name}"
        if strategy_name:
            header += f" ({strategy_name}策略)"
        lines.append(header)
        lines.append("=" * 50)

        if "error" in summary:
            lines.append(f"❌ 回测失败: {summary['error']}")
            return "\n".join(lines)

        lines.append(f"📅 回测区间: {summary.get('start', 'N/A')} ~ {summary.get('end', 'N/A')}")
        lines.append(f"📆 持续天数: {summary.get('duration_days', 'N/A')}")
        lines.append("")

        # 收益
        ret = summary.get("return_pct", 0)
        ann_ret = summary.get("annual_return_pct", 0)
        bh_ret = summary.get("buy_hold_return_pct", 0)
        icon = "📈" if ret > 0 else "📉"
        lines.append(f"{icon} 策略收益: {ret:+.2f}%")
        lines.append(f"📊 年化收益: {ann_ret:+.2f}%")
        lines.append(f"📋 买入持有: {bh_ret:+.2f}%")
        lines.append(f"💰 最终资金: ¥{summary.get('final_equity', 0):,.0f}")
        lines.append("")

        # 风险
        mdd = summary.get("max_drawdown_pct", 0)
        sharpe = summary.get("sharpe_ratio", 0)
        lines.append(f"📉 最大回撤: {mdd:.2f}%")
        lines.append(f"📏 夏普比率: {sharpe:.2f}")
        lines.append(f"💎 盈利因子: {summary.get('profit_factor', 0):.2f}")
        lines.append("")

        # 交易
        trades = summary.get("total_trades", 0)
        win_rate = summary.get("win_rate_pct", 0)
        avg_trade = summary.get("avg_trade_pct", 0)
        lines.append(f"🔄 总交易次数: {trades}")
        lines.append(f"✅ 胜率: {win_rate:.1f}%")
        lines.append(f"📊 平均每笔: {avg_trade:+.2f}%")
        lines.append("")

        # 评价
        lines.append("=" * 50)
        grade = BacktestReport._evaluate(summary)
        lines.append(f"📝 评价: {grade}")

        return "\n".join(lines)

    @staticmethod
    def format_comparison(results: Dict[str, Dict], etf_name: str = "") -> str:
        """格式化多策略对比报告"""
        lines = []
        header = "📊 策略对比报告"
        if etf_name:
            header += f" - {etf_name}"
        lines.append(header)
        lines.append("=" * 60)

        valid = {k: v for k, v in results.items() if "summary" in v and "error" not in v.get("summary", {})}

        if not valid:
            lines.append("❌ 无有效回测结果")
            return "\n".join(lines)

        # 表头
        lines.append(f"{'策略':<12} {'收益%':>8} {'年化%':>8} {'回撤%':>8} {'夏普':>6} {'胜率%':>6} {'交易':>4}")
        lines.append("-" * 60)

        for name, result in valid.items():
            s = result["summary"]
            lines.append(
                f"{name:<12} {s.get('return_pct', 0):>+8.2f} "
                f"{s.get('annual_return_pct', 0):>+8.2f} "
                f"{s.get('max_drawdown_pct', 0):>8.2f} "
                f"{s.get('sharpe_ratio', 0):>6.2f} "
                f"{s.get('win_rate_pct', 0):>6.1f} "
                f"{s.get('total_trades', 0):>4d}"
            )

        lines.append("-" * 60)

        # 最佳策略
        best = max(valid.items(), key=lambda x: x[1]["summary"].get("sharpe_ratio", -999))
        lines.append(f"\n🏆 最佳策略(夏普): {best[0]}")

        best_ret = max(valid.items(), key=lambda x: x[1]["summary"].get("return_pct", -999))
        lines.append(f"💰 最高收益: {best_ret[0]} ({best_ret[1]['summary'].get('return_pct', 0):+.2f}%)")

        return "\n".join(lines)

    @staticmethod
    def _evaluate(summary: Dict) -> str:
        """根据回测结果给出评价"""
        ret = summary.get("return_pct", 0)
        sharpe = summary.get("sharpe_ratio", 0)
        mdd = summary.get("max_drawdown_pct", 0)
        win_rate = summary.get("win_rate_pct", 0)

        if sharpe > 1.5 and ret > 20 and win_rate > 50:
            return "⭐⭐⭐ 优秀策略，高收益低风险"
        elif sharpe > 1.0 and ret > 0:
            return "⭐⭐ 良好策略，风险收益比合理"
        elif ret > 0:
            return "⭐ 一般策略，有盈利但需优化"
        elif ret > -10:
            return "⚠️ 策略效果不佳，建议调整参数"
        else:
            return "❌ 策略亏损严重，不建议使用"
