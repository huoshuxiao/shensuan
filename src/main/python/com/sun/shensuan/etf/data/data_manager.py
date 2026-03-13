"""
数据管理器 - 负责获取和处理各种市场数据
使用真实数据源API，支持多数据源配置
 - 雪球数据源API
 - 东方财富数据源API
"""

import asyncio
import hashlib
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict

import aiohttp

from com.sun.shensuan.config.settings import Config
from com.sun.shensuan.etf.config.logger import logger


# 新闻数据
@dataclass
class NewsItem:
    """新闻数据"""
    title: str          # 标题
    content: str        # 内容
    source: str         # 数据来源
    sentiment: str      # positive, negative, neutral
    symbols: List[str]  # 管理的股票/ETF代码
    importance: float   # 重要性评分 0-1
    publish_time: datetime

# 市场情绪数据
@dataclass
class FinancialReport:
    """市场情绪数据"""
    title: str          # 标题
    content: str        # 内容
    symbol: str         # 管理的股票/ETF代码
    report_type: str    # 年报、季报、业绩预告等
    source: str         # 数据来源
    publish_time: datetime

# 市场情绪数据
@dataclass
class MarketSentiment:
    """市场情绪数据"""
    sentiment_score: float  # 情绪得分 -1 到 1
    volatility_index: float # 波动率指数
    bullish_ratio: float    # 看涨比例
    attention_index: float  # 关注度指数
    source: str             # 数据来源
    timestamp: datetime

# 数据源管理抽象类
class DataSource(ABC):
    """数据源管理抽象类"""

    def __init__(self, name: str, config: Config):
        self.name = name
        self.config = config
        self.session = None
        self.last_request_time = 0
        self.request_interval = 5.0 # 请求间隔秒数 TODO 可配置

    # 确保会话存在
    async def ensure_session(self):
        """确保会话存在"""
        if self.session is None:
            self.session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10))

    # 速率限制
    async def rate_limit(self):
        """速率限制"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        if elapsed < self.request_interval:
            await asyncio.sleep(self.request_interval - elapsed)
        self.last_request_time = time.time()

    # 获取新闻数据
    @abstractmethod
    async def get_news(self, symbols: List[str] = None) -> List[NewsItem]:
        """获取新闻数据"""
        pass

    # 获取财报数据
    @abstractmethod
    async def get_financial_reports(self, symbols: List[str] = None) -> List[FinancialReport]:
        """获取财报数据"""
        pass

    # 获取市场情绪数据
    @abstractmethod
    async def get_market_sentiment(self) -> MarketSentiment:
        """获取市场情绪数据"""
        pass

# 雪球数据源
class XueQiuDataSource(DataSource):
    """雪球数据源"""

    def __init__(self, config: Config):
        super().__init__("xueqiu", config)
        self.base_url = "https://xueqiu.com"
        self.api_url = "https://xueqiu.com/query/v1"
        self.token = config.data_sources.api_keys.get('xueqiu', '')

    # 获取新闻数据
    async def get_news(self, symbols: List[str] = None) -> List[NewsItem]:
        """从雪球获取新闻数据"""
        await self.ensure_session()
        await self.rate_limit()

        try:
            news_items = []

            # 雪球热门新闻
            hot_news_url = f"{self.api_url}/statuses/hot/list.json"
            params = {
                "count": 20,
                "type": "news"
            }
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Cookie": f"xq_a_token={self.token}" if self.token else ""
            }
            async with self.session.get(hot_news_url, params=params, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    items = data.get("list", [])

                    for item in items:
                        news_item = NewsItem(
                            source="xueqiu",
                            title=item.get("title", ""),
                            content=item.get("text", ""),
                            publish_time=datetime.fromtimestamp(item.get("created_at", 0) / 1000),
                            sentiment=self.__analyze_sentiment__(item.get("text", "")),
                            symbols=self.__extract_symbols__(item),
                            importance=self.__calculate_importance__(item)
                        )
                        news_items.append(news_item)

            logger.info(f"雪球数据源获取到 {len(news_items)} 条新闻")
            return news_items

        except Exception as e:
            logger.error(f"雪球获取新闻数据获取失败： {e}")
            return []

    # TODO 优化
    # 分析文本情感
    def __analyze_sentiment__(self, text: str) -> str:
        """分析文本情感"""

        text = text.lower()
        positive_words = ['涨', '上涨', '利好', '看好', '突破', '买入', '推荐', '增长', '盈利']
        negative_words = ['跌', '下跌', '利空', '看空', '跌破', '卖出', '风险', '亏损', '下降']

        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    # TODO 优化
    # 从新闻中提取代码
    def __extract_symbols__(self, item: Dict) -> List[str]:
        """从新闻中提取代码"""

        symbols = []
        text = f"{item.get('title', '')} {item.get('text', '')}"

        # 简单的ETF代码匹配
        etf_codes = ['510300', '510500', '510050', '159915', '159919']
        for code in etf_codes:
            if code in text:
                symbols.append(code)

        return symbols

    # TODO 优化
    # 计算新闻重要性 打分
    def __calculate_importance__(self, item: Dict) -> float:
        """计算新闻重要性 打分"""

        importance = 0.5  # 基础重要性

        # 根据评论数、转发数调整重要性
        comments_count = item.get("comments_count", 0)
        reposts_count = item.get("reposts_count", 0)

        if comments_count > 100:
            importance += 0.3
        elif comments_count > 50:
            importance += 0.2
        elif comments_count > 10:
            importance += 0.1

        if reposts_count > 100:
            importance += 0.2

        return min(importance, 1.0)

    # 获取财报数据
    async def get_financial_reports(self, symbols: List[str] = None) -> List[FinancialReport]:
        """从雪球获取财报数据"""
        await self.ensure_session()

        try:
            reports = []

            if symbols:
                for symbol in symbols[:5]:
                    await self.rate_limit()

                    # 雪球个股公告
                    announce_url = f"{self.api_url}/stock/announcement/list.json"
                    params = {
                        "symbol": symbol,
                        "count": 10
                    }
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Cookie": f"xq_a_token={self.token}" if self.token else ""
                    }

                    async with self.session.get(announce_url, params=params, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            items = data.get("list", [])

                            for item in items:
                                report = FinancialReport(
                                    source="xueqiu",
                                    symbol=symbol,
                                    title=item.get("title",""),
                                    content=item.get("content",""),
                                    publish_time=datetime.fromtimestamp(item.get("created_at",0) / 1000),
                                    report_type=self.__classify_report_type(item.get("title","")),
                                )
                                reports.append(report)

            logger.info(f"雪球数据源获取到 {len(reports)} 条财报数据")
            return reports

        except Exception as e:
            logger.error(f"雪球获取财报数据获取失败： {e}")
            return []

    # 分类报告类型
    def __classify_report_type(self, title: str) -> str:
        """分类报告类型"""

        title = title.lower()
        if '年报' in title:
            return 'annual_report'
        elif '季报' in title or '一季度' in title or '二季度' in title or '三季度' in title or '四季度' in title:
            return 'quarterly_report'
        elif '业绩预告' in title or '业绩快报' in title:
            return 'earnings_forecast'
        elif '分红' in title or '派息' in title:
            return 'dividend'
        else:
            return 'other'

    # 获取市场情绪数据
    async def get_market_sentiment(self) -> MarketSentiment:
        """从雪球获取市场情绪数据"""
        await self.ensure_session()
        await self.rate_limit()

        sentiment = MarketSentiment(
            source="xueqiu",
            sentiment_score=0,
            volatility_index=0,
            bullish_ratio=0.5,
            attention_index=0,
            timestamp=datetime.now()
        )

        try:
            # 雪球获取市场情绪接口
            sentiment_url = f"{self.api_url}/stock/market/sentiment.json"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Cookie": f"xq_a_token={self.token}" if self.token else ""
            }
            async with self.session.get(sentiment_url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    sentiment = MarketSentiment(
                        source="xueqiu",
                        sentiment_score=data.get("sentiment_score", 0),
                        volatility_index=data.get("volatility_index", 0),
                        bullish_ratio=data.get("bullish_ratio", 0),
                        attention_index=data.get("attention_index", 0),
                        timestamp=datetime.now()
                    )
            return sentiment

        except Exception as e:
            logger.error(f"雪球获取市场情绪数据获取失败： {e}")
            return sentiment

# 东方财富数据源
class EastMoneyDataSource(DataSource):
    """东方财富数据源"""

    def __init__(self, config: Config):
        super().__init__("eastmoney", config)
        self.base_url = "https://api.finance.eastmoney.com"
        self.token = config.data_sources.api_keys.get('eastmoney', '')

    # 获取新闻数据
    async def get_news(self, symbols: List[str] = None) -> List[NewsItem]:
        """从东方财富获取新闻数据"""
        await self.ensure_session()
        await self.rate_limit()

        try:
            news_items = []

            # 东方财富财经新闻
            news_url = f"{self.base_url}/news/news"
            params = {
                "page": 1,
                "pageSize": 20,
                "type": "finance"
            }
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://finance.eastmoney.com/"
            }
            async with self.session.get(news_url, params=params, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    items = data.get("data", [])

                    for item in items:
                        news_item = NewsItem(
                            source="eastmoney",
                            title=item.get("title", ""),
                            content=item.get("digest", ""),
                            publish_time=datetime.strptime(item.get("ptime", ""), "%Y-%m-%d %H:%M:%S"),
                            sentiment=self.__analyze_sentiment__(item.get("title", "")),
                            symbols=self.__extract_symbols__(item),
                            importance=self.__calculate_importance__(item)
                        )
                        news_items.append(news_item)

            logger.info(f"东方财富数据源获取到 {len(news_items)} 条新闻")
            return news_items

        except Exception as e:
            logger.error(f"东方财富新闻数据获取失败: {e}")
            return []

    # 获取财报数据
    async def get_financial_reports(self, symbols: List[str] = None) -> List[FinancialReport]:
        """从东方财富获取财报数据"""
        await self.ensure_session()

        try:
            reports = []

            if symbols:
                for symbol in symbols[:5]:
                    await self.rate_limit()

                    # 东方财富公告接口
                    announce_url = f"{self.base_url}/api/gg/api/gg"
                    params = {
                        "secid": f"1.{symbol}" if symbol.startswith('6') else f"0.{symbol}",
                        "page": 1,
                        "pageSize": 10
                    }
                    headers = {
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                        "Referer": "https://data.eastmoney.com/"
                    }
                    async with self.session.get(announce_url, params=params, headers=headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            announcements = data.get("data", [])

                            for ann in announcements:
                                report = FinancialReport(
                                    source="eastmoney",
                                    symbol=symbol,
                                    title=ann.get("title", ""),
                                    content=ann.get("content", ""),
                                    publish_time=datetime.strptime(ann.get("publish_time", ""), "%Y-%m-%d %H:%M:%S"),
                                    report_type=self.__classify_report_type__(ann.get("title", ""))
                                )
                                reports.append(report)

            logger.info(f"东方财富数据源获取到 {len(reports)} 条财报数据")
            return reports

        except Exception as e:
            logger.error(f"东方财富财报数据获取失败: {e}")
            return []

    # 获取市场情绪数据
    async def get_market_sentiment(self) -> MarketSentiment:
        """从东方财富获取市场情绪数据"""
        await self.ensure_session()
        await self.rate_limit()

        sentiment = MarketSentiment(
            sentiment_score=0,
            volatility_index=0,
            bullish_ratio=0.5,
            attention_index=0,
            source="eastmoney",
            timestamp=datetime.now()
        )

        try:
            # 东方财富市场情绪指标
            sentiment_url = f"{self.base_url}/api/market/sentiment"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://quote.eastmoney.com/"
            }
            async with self.session.get(sentiment_url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()

                    sentiment = MarketSentiment(
                        sentiment_score=data.get("sentiment", 0),
                        volatility_index=data.get("volatility", 0),
                        bullish_ratio=data.get("bullish_ratio", 0.5),
                        attention_index=data.get("attention_index", 0),
                        source="eastmoney",
                        timestamp=datetime.now()
                    )

            return sentiment

        except Exception as e:
            logger.error(f"东方财富情绪数据获取失败: {e}")
            return sentiment

    # 分析文本情感
    def __analyze_sentiment__(self, text: str) -> str:
        """分析文本情感（东方财富专用）"""

        text = text.lower()
        positive_words = ['大涨', '飙升', '利好', '看好', '突破', '买入', '推荐', '增长']
        negative_words = ['大跌', '暴跌', '利空', '看空', '跌破', '卖出', '风险', '下滑']

        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    # 从新闻中提取代码
    def __extract_symbols__(self, item: Dict) -> List[str]:
        """从新闻中提取股票代码"""

        symbols = []
        text = f"{item.get('title', '')} {item.get('digest', '')}"

        # ETF代码匹配
        etf_codes = ['510300', '510500', '510050', '159915', '159919']
        for code in etf_codes:
            if code in text:
                symbols.append(code)

        return symbols

    # 计算新闻重要性 打分
    def __calculate_importance__(self, item: Dict) -> float:
        """计算新闻重要性"""

        importance = 0.5

        # 东方财富新闻重要性计算
        if item.get("is_headline", False):
            importance += 0.3
        if item.get("is_hot", False):
            importance += 0.2

        return min(importance, 1.0)

    # 分类报告类型
    def __classify_report_type__(self, title: str) -> str:
        """分类报告类型"""

        title = title.lower()
        if '年报' in title:
            return 'annual_report'
        elif '季报' in title or '一季度' in title or '二季度' in title or '三季度' in title or '四季度' in title:
            return 'quarterly_report'
        elif '业绩预告' in title or '业绩快报' in title:
            return 'earnings_forecast'
        elif '分红' in title or '派息' in title:
            return 'dividend'
        else:
            return 'other'

# 数据管理器
class DataManager:
    """数据管理器 - 统一管理所有数据源"""

    def __init__(self, config: Config):
        self.config = config
        self.data_sources: Dict[str, DataSource] = {}
        self.cache = {}
        self.cache_ttl = 300  # 缓存5分钟 TODO 可配置
        self.session = None

        # 初始化数据源
        self.__init_data_sources__()

    # 初始化数据源
    def __init_data_sources__(self):
        """初始化数据源"""

        source_configs = {
            'xueqiu': XueQiuDataSource,
            'eastmoney': EastMoneyDataSource,
            # 'sse': SSEDataSource,
            # 可以继续添加其他数据源
        }

        for source_name in self.config.data_sources.news_sources:
            if source_name in source_configs:
                self.data_sources[source_name] = source_configs[source_name](self.config)

        for source_name in self.config.data_sources.financial_sources:
            if source_name in source_configs and source_name not in self.data_sources:
                self.data_sources[source_name] = source_configs[source_name](self.config)

        for source_name in self.config.data_sources.sentiment_sources:
            if source_name in source_configs and source_name not in self.data_sources:
                self.data_sources[source_name] = source_configs[source_name](self.config)

        logger.info(f"初始化数据源: {list(self.data_sources.keys())}")

    # 动态添加数据源
    def add_data_source(self, source_name: str, source_class):
        """动态添加数据源"""

        if source_name not in self.data_sources:
            self.data_sources[source_name] = source_class(self.config)
            logger.info(f"添加新数据源: {source_name}")

    # 移除数据源
    def remove_data_source(self, source_name: str):
        """移除数据源"""

        if source_name in self.data_sources:
            del self.data_sources[source_name]
            logger.info(f"移除数据源: {source_name}")

    # 获取数据源状态
    def get_data_source_status(self) -> Dict[str, str]:
        """获取数据源状态"""

        status = {}
        for name, source in self.data_sources.items():
            status[name] = "在线" if source.session else "离线"

        return status

    # 启动数据管理器
    async def start(self):
        """启动数据管理器"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30)
        )
        logger.info("数据管理器启动完成")

    # 停止数据管理器
    async def stop(self):
        """停止数据管理器"""
        # 关闭所有数据源的会话
        for source in self.data_sources.values():
            if source.session:
                await source.session.close()

        if self.session:
            await self.session.close()

        logger.info("数据管理器已停止")

    # 获取新闻数据
    async def get_news_data(self, symbols: List[str] = None) -> List[NewsItem]:
        """获取新闻数据（多数据源聚合）"""

        cache_key = self.__get_cache_key__("news", symbols=symbols)
        cached_data = self.__get_from_cache__(cache_key)
        if cached_data:
            return cached_data

        all_news = []

        # 从所有新闻数据源获取数据
        news_tasks = []
        for source_name, source in self.data_sources.items():
            if source_name in self.config.data_sources.news_sources:
                news_tasks.append(source.get_news(symbols))

        if news_tasks:
            results = await asyncio.gather(*news_tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, list):
                    all_news.extend(result)

        # 去重和排序
        unique_news = self.__deduplicate_news__(all_news)
        sorted_news = sorted(unique_news, key=lambda x: x.publish_time, reverse=True)

        # 缓存结果
        self.__set_to_cache__(cache_key, sorted_news)

        logger.info(f"聚合获取到 {len(sorted_news)} 条新闻")
        return sorted_news

    # 生成缓存键
    def __get_cache_key__(self, data_type: str, **kwargs) -> str:
        """生成缓存键"""

        key_str = f"{data_type}_{json.dumps(kwargs, sort_keys=True)}"
        return hashlib.md5(key_str.encode()).hexdigest()

    # 从缓存获取数据
    def __get_from_cache__(self, cache_key: str):
        """从缓存获取数据"""

        if cache_key in self.cache:
            data, timestamp = self.cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                return data
            else:
                del self.cache[cache_key]

        return None

    # 设置缓存数据
    def __set_to_cache__(self, cache_key: str, data):
        """设置缓存数据"""

        self.cache[cache_key] = (data, time.time())

    # 新闻去重
    def __deduplicate_news__(self, new_list: List[NewsItem]) -> List[NewsItem]:
        """新闻去重"""

        seen_titles = set()
        unique_news = []

        for news in new_list:
            # 简单的标题去重 TODO
            title_key = news.title[:50] # 取前50个字符作为去重键
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_news.append(news)

        return unique_news

    # 获取财报数据
    async def get_financial_data(self, symbols: List[str] = None) -> List[FinancialReport]:
        """获取财报数据（多数据源聚合）"""

        cache_key = self.__get_cache_key__("financial", symbols=symbols)
        cached_data = self.__get_from_cache__(cache_key)
        if cached_data:
            return cached_data

        all_reports = []

        # 从所有新闻数据源获取数据
        report_tasks = []
        for source_name, source in self.data_sources.items():
            if source_name in self.config.data_sources.financial_sources:
                report_tasks.append(source.get_financial_reports(symbols))

        if report_tasks:
            results = await asyncio.gather(*report_tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, list):
                    all_reports.extend(result)

        # 去重和排序
        unique_reports = self.__deduplicate_reports__(all_reports)
        sorted_reports = sorted(unique_reports, key=lambda x: x.publish_time, reverse=True)

        # 缓存结果
        self.__set_to_cache__(cache_key, sorted_reports)

        logger.info(f"聚合获取到 {len(sorted_reports)} 条财报数据")
        return sorted_reports

    # 财报去重
    def __deduplicate_reports__(self, reports: List[FinancialReport]) -> List[FinancialReport]:
        """财报去重"""

        seen_keys = set()
        unique_reports = []

        for report in reports:
            # 标题和财报时间 去重
            key = f"{report.symbol}_{report.title}_{report.publish_time.date()}"
            if key not in seen_keys:
                seen_keys.add(key)
                unique_reports.append(report)

        return unique_reports

    # 获取市场情绪数据（多数据源）
    async def get_sentiment_data(self) -> Dict[str, MarketSentiment]:
        """获取市场情绪数据（多数据源）"""

        cache_key = self.__get_cache_key__("sentiment")
        cached_data = self.__get_from_cache__(cache_key)
        if cached_data:
            return cached_data

        sentiment_data = {}

        # 从所有情绪数据源获取数据
        sentiment_tasks = []
        for source_name, source in self.data_sources.items():
            if source_name in self.config.data_sources.sentiment_sources:
                sentiment_tasks.append(source.get_market_sentiment())

        if sentiment_tasks:
            results = await asyncio.gather(*sentiment_tasks, return_exceptions=True)

            for i, result in enumerate(results):
                source_name = list(self.data_sources.keys())[i]
                if isinstance(result, MarketSentiment):
                    sentiment_data[source_name] = result

        # 计算综合情绪指标
        if sentiment_data:
            composite_sentiment = self.__calculate_composite_sentiment__(sentiment_data)
            sentiment_data['composite'] = composite_sentiment

        # 缓存结果
        self.__set_to_cache__(cache_key, sentiment_data)

        logger.info(f"获取到 {len(sentiment_data)} 个情绪数据源")
        return sentiment_data

    # TODO
    # 计算综合情绪指标
    def __calculate_composite_sentiment__(self, sentiment_data: Dict[str, MarketSentiment]) -> MarketSentiment:
        """计算综合情绪指标"""

        # 默认数据
        if not sentiment_data:
            return MarketSentiment(
                sentiment_score=0,
                volatility_index=0,
                bullish_ratio=0.5,
                attention_index=0,
                source="composite",
                timestamp=datetime.now()
            )

        total_sentiment = 0
        total_volatility = 0
        total_bullish = 0
        total_attention = 0
        count = len(sentiment_data)

        # 累进 求和
        for sentiment in sentiment_data.values():
            total_sentiment += sentiment.sentiment_score
            total_volatility += sentiment.volatility_index
            total_bullish += sentiment.bullish_ratio
            total_attention += sentiment.attention_index

        # 平均值
        return MarketSentiment(
            sentiment_score=total_sentiment / count,
            volatility_index=total_volatility / count,
            bullish_ratio=total_bullish / count,
            attention_index=total_attention / count,
            source="composite",
            timestamp=datetime.now()
        )