"""
系统配置管理
"""
from dataclasses import dataclass

from pydantic import BaseModel

from com.sun.shensuan.config import config

# LLM 模型配置
@dataclass
class DeepSeekConfig:
    api_key: str = config.get('llm.deepseek.api_key')
    base_url: str = config.get('llm.deepseek.base_url')
    model: str = config.get('llm.deepseek.model')
    max_tokens: int = config.get('llm.deepseek.max_tokens')
    temperature: float = config.get('llm.deepseek.temperature')


# 数据源配置
@dataclass
class DataSourceConfig:
    """数据源配置"""

    # 新闻数据源
    news_sources: list = None
    # 财报数据源
    financial_sources: list = None
    # 市场情绪数据源
    sentiment_sources: list = None

    api_keys: list = None

    def __post_init__(self):
        # 新闻数据源
        news_sources = config.get('data_sources.news_sources')
        # 财报数据源
        financial_sources = config.get('data_sources.financial_sources')
        # 市场情绪数据源
        sentiment_sources = config.get('data_sources.sentiment_sources')

        api_keys: list = config.get('data_sources.api_keys')


# 交易配置
class TradingConfig:
    # 初始资金
    amount: float = config.get('trading.initial_capital')
    # 单标的最大仓位比例
    max_position_ratio: float = config.get('trading.max_position_ratio')
    # 最大回撤控制
    max_drawdown: float = config.get('trading.max_drawdown')
    # 交易佣金
    commission_rate: float = config.get('trading.commission_rate')
    # 滑点 TODO


# 聚宽量化平台设置
@dataclass
class JoinQuantConfig:
    username: str = str(config.get('quant.joinquant.username'))
    password: str = config.get('quant.joinquant.password')


# 全局配置类
class Config:
    deepseek = DeepSeekConfig()
    data_sources = DataSourceConfig()
    trading = TradingConfig()
    jq = JoinQuantConfig()
    port = config.get('env.port')

configs = Config()