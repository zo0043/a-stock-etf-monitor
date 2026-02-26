#!/usr/bin/env python3
"""
新闻情绪关键词库
利好 / 利空关键词及权重，支持自定义扩展
"""

from typing import Dict, List, Tuple


class KeywordLibrary:
    """关键词库管理"""

    # 利好关键词: (关键词, 权重 1-10)
    POSITIVE_KEYWORDS: List[Tuple[str, int]] = [
        # 政策
        ("利好", 8),
        ("政策支持", 9),
        ("减税", 7),
        ("降准", 8),
        ("降息", 8),
        ("刺激经济", 7),
        ("扩大内需", 6),
        ("财政支持", 7),
        ("产业政策", 6),
        ("扶持", 6),
        ("补贴", 6),
        ("税收优惠", 7),
        ("改革", 5),
        ("战略", 5),
        ("规划", 5),
        ("新基建", 7),
        # 市场
        ("大涨", 9),
        ("涨停", 9),
        ("暴涨", 9),
        ("强势", 7),
        ("反弹", 6),
        ("突破", 7),
        ("新高", 8),
        ("牛市", 8),
        ("底部", 6),
        ("抄底", 5),
        ("放量上涨", 8),
        ("资金流入", 7),
        ("北向资金", 6),
        ("增持", 7),
        ("回购", 7),
        # 行业
        ("业绩超预期", 9),
        ("盈利增长", 8),
        ("订单增长", 7),
        ("需求旺盛", 7),
        ("供不应求", 7),
        ("景气度", 6),
        ("高增长", 7),
        ("创新高", 7),
        ("技术突破", 7),
        ("国产替代", 7),
        ("自主可控", 6),
        # 宏观
        ("经济复苏", 7),
        ("PMI上升", 6),
        ("消费回暖", 6),
        ("出口增长", 6),
        ("就业改善", 5),
    ]

    # 利空关键词: (关键词, 权重 1-10)
    NEGATIVE_KEYWORDS: List[Tuple[str, int]] = [
        # 政策
        ("利空", 8),
        ("监管", 6),
        ("处罚", 7),
        ("限制", 6),
        ("收紧", 7),
        ("加息", 7),
        ("调控", 6),
        ("制裁", 8),
        ("反垄断", 7),
        ("整顿", 6),
        ("约谈", 6),
        # 市场
        ("大跌", 9),
        ("暴跌", 10),
        ("跌停", 9),
        ("崩盘", 10),
        ("恐慌", 8),
        ("抛售", 8),
        ("熊市", 8),
        ("破位", 7),
        ("新低", 7),
        ("放量下跌", 8),
        ("资金流出", 7),
        ("减持", 7),
        ("清仓", 7),
        ("割肉", 5),
        ("套牢", 5),
        # 风险
        ("风险", 5),
        ("爆雷", 9),
        ("违约", 8),
        ("退市", 9),
        ("亏损", 7),
        ("下滑", 6),
        ("下降", 5),
        ("萎缩", 6),
        ("低迷", 6),
        ("疲软", 5),
        ("业绩不及预期", 8),
        ("盈利下降", 7),
        ("产能过剩", 6),
        ("库存积压", 6),
        # 宏观
        ("通胀", 5),
        ("滞胀", 7),
        ("衰退", 8),
        ("PMI下降", 6),
        ("贸易战", 7),
        ("地缘冲突", 6),
        ("疫情", 5),
        ("黑天鹅", 8),
    ]

    # 行业关联关键词（ETF→关键词）
    SECTOR_KEYWORDS: Dict[str, List[str]] = {
        "半导体": ["芯片", "半导体", "集成电路", "晶圆", "封测", "光刻", "EDA", "GPU", "AI芯片", "存储"],
        "医药": ["医药", "医疗", "生物", "创新药", "疫苗", "中药", "医保", "器械", "CRO", "CXO"],
        "军工": ["军工", "国防", "航天", "航空", "导弹", "军备", "装备", "舰船", "战斗机"],
        "光伏": ["光伏", "太阳能", "新能源", "硅料", "硅片", "组件", "逆变器", "储能", "碳中和"],
        "证券": ["证券", "券商", "牛市", "成交量", "两融", "IPO", "注册制", "资本市场"],
        "银行": ["银行", "信贷", "存款", "贷款", "利率", "净息差", "不良率", "LPR"],
        "黄金": ["黄金", "金价", "避险", "通胀", "美元", "贵金属", "央行购金"],
        "农业": ["农业", "粮食", "种子", "化肥", "猪肉", "养殖", "转基因", "农产品"],
        "沪深300": ["A股", "大盘", "蓝筹", "权重股", "沪深", "指数"],
        "创业板": ["创业板", "成长股", "科技股", "小盘", "创新"],
        "科创50": ["科创板", "硬科技", "AI", "人工智能", "机器人", "量子", "科技"],
    }

    def __init__(self, custom_positive: List[Tuple[str, int]] = None,
                 custom_negative: List[Tuple[str, int]] = None):
        """初始化关键词库

        Args:
            custom_positive: 自定义利好关键词
            custom_negative: 自定义利空关键词
        """
        self.positive = list(self.POSITIVE_KEYWORDS)
        self.negative = list(self.NEGATIVE_KEYWORDS)
        self.sector_kw = dict(self.SECTOR_KEYWORDS)

        if custom_positive:
            self.positive.extend(custom_positive)
        if custom_negative:
            self.negative.extend(custom_negative)

    def get_positive_dict(self) -> Dict[str, int]:
        """返回利好关键词字典"""
        return {kw: w for kw, w in self.positive}

    def get_negative_dict(self) -> Dict[str, int]:
        """返回利空关键词字典"""
        return {kw: w for kw, w in self.negative}

    def get_sector_keywords(self, sector_name: str) -> List[str]:
        """获取板块相关关键词"""
        return self.sector_kw.get(sector_name, [])

    def add_positive(self, keyword: str, weight: int = 5) -> None:
        """添加利好关键词"""
        self.positive.append((keyword, weight))

    def add_negative(self, keyword: str, weight: int = 5) -> None:
        """添加利空关键词"""
        self.negative.append((keyword, weight))
