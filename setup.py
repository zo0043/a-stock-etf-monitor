#!/usr/bin/env python3
from setuptools import setup, find_packages

setup(
    name="a-stock-etf-monitor",
    version="2.0.0",
    description="A股 ETF 投资监控系统",
    author="zero",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[
        "akshare>=1.10.0",
        "yfinance>=0.2.0",
        "pandas>=1.5.0",
        "numpy>=1.20.0",
        "matplotlib>=3.5.0",
        "mplfinance>=0.12.9",
        "backtesting>=0.3.3",
    ],
    extras_require={
        "bot": ["python-telegram-bot>=20.0"],
        "dev": ["pytest>=7.0.0"],
    },
    entry_points={
        "console_scripts": [
            "etf-monitor=monitor:main",
        ],
    },
)
