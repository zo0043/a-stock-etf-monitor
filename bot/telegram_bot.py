#!/usr/bin/env python3
"""
Telegram Bot
支持命令交互和定时推送
"""

import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


class ETFTelegramBot:
    """ETF 监控 Telegram Bot

    命令:
        /scan       - 扫描所有 ETF
        /report     - 完整报告
        /analyze <code> - 分析单个 ETF
        /backtest <code> [strategy] - 回测
        /portfolio  - 投资组合建议
        /subscribe  - 订阅定时推送
        /help       - 帮助
    """

    def __init__(self, config: dict, token: Optional[str] = None):
        self.config = config
        self.token = token or os.environ.get("TELEGRAM_BOT_TOKEN") or config.get("telegram_bot_token")
        if not self.token:
            logger.warning("未配置 TELEGRAM_BOT_TOKEN")

        self._subscribers: set = set()

    def run(self) -> None:
        """启动 Bot（阻塞运行）"""
        if not self.token:
            logger.error("无法启动 Bot: 未配置 token")
            print("❌ 请设置 TELEGRAM_BOT_TOKEN 环境变量或在 config.json 中配置")
            return

        try:
            from telegram.ext import (
                ApplicationBuilder,
                CommandHandler,
                CallbackQueryHandler,
            )
        except ImportError:
            logger.error("python-telegram-bot 未安装")
            print("❌ 请安装: pip install python-telegram-bot")
            return

        from .handlers import CommandHandlers
        handlers = CommandHandlers(self.config)

        app = ApplicationBuilder().token(self.token).build()

        # 注册命令
        app.add_handler(CommandHandler("start", self._cmd_start))
        app.add_handler(CommandHandler("help", self._cmd_help))
        app.add_handler(CommandHandler("scan", self._make_handler(handlers.handle_scan)))
        app.add_handler(CommandHandler("report", self._make_handler(handlers.handle_report)))
        app.add_handler(CommandHandler("analyze", self._make_analyze_handler(handlers)))
        app.add_handler(CommandHandler("backtest", self._make_backtest_handler(handlers)))
        app.add_handler(CommandHandler("portfolio", self._make_handler(handlers.handle_portfolio)))
        app.add_handler(CommandHandler("subscribe", self._cmd_subscribe))

        print("🤖 Telegram Bot 已启动，等待命令...")
        app.run_polling()

    # ------------------------------------------------------------------
    # 命令处理
    # ------------------------------------------------------------------

    @staticmethod
    async def _cmd_start(update, context) -> None:
        await update.message.reply_text(
            "👋 A股 ETF 监控 Bot\n\n"
            "可用命令:\n"
            "/scan - 扫描所有 ETF\n"
            "/report - 完整报告\n"
            "/analyze <代码> - 分析 ETF\n"
            "/backtest <代码> [策略] - 回测\n"
            "/portfolio - 投资组合\n"
            "/subscribe - 订阅推送\n"
            "/help - 帮助"
        )

    @staticmethod
    async def _cmd_help(update, context) -> None:
        help_text = (
            "📊 *A股 ETF 监控 Bot*\n\n"
            "*命令列表:*\n"
            "/scan - 扫描所有 ETF 的技术指标\n"
            "/report - 生成完整市场报告\n"
            "/analyze 510300 - 分析指定 ETF\n"
            "/backtest 510300 rsi - 回测指定策略\n"
            "  策略: rsi, macd, bollinger, combo\n"
            "/portfolio - 投资组合建议\n"
            "/subscribe - 订阅每日推送\n\n"
            "*风险提示:*\n"
            "🟢 低风险 | 🟡 中等风险 | 🔴 高风险\n"
            "本工具仅供参考，投资需自行判断。"
        )
        await update.message.reply_text(help_text, parse_mode="Markdown")

    async def _cmd_subscribe(self, update, context) -> None:
        chat_id = update.effective_chat.id
        if chat_id in self._subscribers:
            self._subscribers.discard(chat_id)
            await update.message.reply_text("❌ 已取消订阅")
        else:
            self._subscribers.add(chat_id)
            await update.message.reply_text("✅ 已订阅，每日 9:30 和 15:00 推送")

    @staticmethod
    def _make_handler(func):
        """通用命令包装器"""
        async def handler(update, context):
            await update.message.reply_text("⏳ 正在分析...")
            try:
                result = func()
                text = result.get("text", "无结果")
                parse_mode = result.get("parse_mode")
                # Telegram 消息长度限制
                if len(text) > 4096:
                    for i in range(0, len(text), 4096):
                        await update.message.reply_text(text[i:i + 4096], parse_mode=parse_mode)
                else:
                    await update.message.reply_text(text, parse_mode=parse_mode)
            except Exception as e:
                logger.error("命令处理失败: %s", e)
                await update.message.reply_text(f"❌ 处理失败: {e}")
        return handler

    @staticmethod
    def _make_analyze_handler(handlers):
        """analyze 命令处理器"""
        async def handler(update, context):
            if not context.args:
                await update.message.reply_text("用法: /analyze <ETF代码>\n例如: /analyze 510300")
                return
            code = context.args[0]
            await update.message.reply_text(f"⏳ 正在分析 {code}...")
            try:
                result = handlers.handle_analyze(code)
                await update.message.reply_text(
                    result.get("text", "无结果"),
                    parse_mode=result.get("parse_mode"),
                )
            except Exception as e:
                await update.message.reply_text(f"❌ 分析失败: {e}")
        return handler

    @staticmethod
    def _make_backtest_handler(handlers):
        """backtest 命令处理器"""
        async def handler(update, context):
            if not context.args:
                await update.message.reply_text(
                    "用法: /backtest <ETF代码> [策略]\n"
                    "策略: rsi, macd, bollinger, combo\n"
                    "例如: /backtest 510300 rsi"
                )
                return
            code = context.args[0]
            strategy = context.args[1] if len(context.args) > 1 else "rsi"
            await update.message.reply_text(f"⏳ 正在回测 {code} ({strategy})...")
            try:
                result = handlers.handle_backtest(code, strategy)
                await update.message.reply_text(
                    result.get("text", "无结果"),
                    parse_mode=result.get("parse_mode"),
                )
            except Exception as e:
                await update.message.reply_text(f"❌ 回测失败: {e}")
        return handler
