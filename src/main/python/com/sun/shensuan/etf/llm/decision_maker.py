"""
DeepSeek AI决策器
参考nof1.ai的提示词设计
"""
import asyncio
import json
from typing import Dict, List

from openai import OpenAI

from com.sun.shensuan.config.settings import Config
from com.sun.shensuan.etf.config.logger import logger


# LLM决策器
class LLMDecisionMaker:
    """LLM决策器"""

    def __init__(self, config: Config):
        self.config = config
        self.client = OpenAI(
            api_key=config.deepseek.api_key,
            base_url=config.deepseek.base_url
        )

        # 决策模板
        self.decision_template = self.__create_decision_template__()

    # TODO 提示词ETF是否适用
    # 创建决策提示词模板
    def __create_decision_template__(self) -> str:
        """创建决策提示词模板"""

        template = """
你是一个专业的量化交易AI助手。请基于以下市场信息进行分析并做出交易决策。

# 投资目标
- 初始资金： {initial_capital} 元
- 风险偏好： 中等
- 投资标的： ETF基金
- 单标的最大仓位： {max_position_ratio * 100}%

# 当前市场状况
{market_summary}

# 新闻面分析
{news_analysis}

# 基本面分析
{financial_analysis}

# 情绪面分析
{sentiment_analysis}

# 当前持仓
{portfolio_status}

# 决策要求
请基于多维分析给出具体的交易决策，包括：
1. 技术面权重 (0-1)
2. 基本面权重 (0-1) 
3. 情绪面权重 (0-1)
4. 资金流权重 (0-1)
5. 具体交易指令

# 输出格式
请严格按照以下JSON格式输出：

{{
    "analysis": {{
        "technical_weight": 0.0,
        "fundamental_weight": 0.0,
        "sentiment_weight": 0.0,
        "liquidity_weight": 0.0,
        "reasoning": "详细的分析推理过程..."
    }},
    "decisions": [
        {{
            "symbol": "ETF代码",
            "action": "buy/sell/hold",
            "quantity": 数量,
            "price": 价格,
            "confidence": 置信度(0-1),
            "reason": "具体理由"
        }}
    ],
    "risk_assessment": {{
        "market_risk": "高/中/低",
        "recommended_position": "建议总体仓位比例",
        "stop_loss_level": "止损位"
    }}
}}

请确保所有数值都在合理范围内，并充分考虑风险控制。
        """

        return template


    # 基于数据做出交易决策
    async def make_decision(self, data: Dict) -> List[Dict]:
        """基于数据做出交易决策"""
        try:
            # 准备提示词
            prompt = self.__prepare_prompt__(data)

            # 调用DeepSeek API
            response = await self.__call_deepseek__(prompt)

            # 解析响应
            decisions = self.__parse_response__(response)

            logger.info(f"AI决策完成: {len(decisions)} 个决策")
            return decisions

        except Exception as e:
            logger.error(f"AI决策错误: {e}")
            return []


    # 准备提示词
    def __prepare_prompt__(self, data: Dict) -> str:
        """准备提示词"""
        # 市场数据总结
        market_summary = self.__summarize_market_data__(data['market_data'])

        # 新闻分析
        news_analysis = self.__analyze_news__(data['news_data'])

        # 基本面分析
        financial_analysis = self.__analyze_financials__(data['financial_data'])

        # 情绪面分析
        sentiment_analysis = self.__analyze_sentiment__(data['sentiment_data'])

        # 持仓状态
        portfolio_status = self.__format_portfolio_status__(data['portfolio_data'])

        return self.decision_template.format(
            initial_capital=self.config.trading.initial_capital,
            max_position_ratio=self.config.trading.max_position_ratio,
            market_summary=market_summary,
            news_analysis=news_analysis,
            financial_analysis=financial_analysis,
            sentiment_analysis=sentiment_analysis,
            portfolio_status=portfolio_status
        )

    # 市场数据总结
    def __summarize_market_data__(self, market_data: Dict) -> str:
        """总结市场数据"""
        summary = "当前市场数据:\n"
        for symbol, data in market_data.items():
            summary += f"- {symbol}: 价格 {data.get('close', 'N/A')}, 成交量 {data.get('volume', 'N/A')}\n"
        return summary

    # 情绪面分析
    def __analyze_sentiment__(self, sentiment_data: Dict) -> str:
        """分析情绪面数据"""
        analysis = "市场情绪指标:\n"
        for key, value in sentiment_data.items():
            analysis += f"- {key}: {value}\n"
        return analysis

    # 持仓状态
    def __format_portfolio_status__(self, portfolio_data: Dict) -> str:
        """格式化持仓状态"""
        status = f"当前净值: {portfolio_data['portfolio_value']:.2f}\n"
        status += f"现金: {portfolio_data['cash']:.2f}\n"
        status += f"持仓:\n"

        for symbol, quantity in portfolio_data['positions'].items():
            status += f"- {symbol}: {quantity} 股\n"

        return status

    # 新闻分析
    def __analyze_news__(self, news_data: List[Dict]) -> str:
        """分析新闻数据"""
        if not news_data:
            return "暂无重要新闻"

        analysis = "重要新闻分析:\n"
        for news in news_data[:5]:  # 取最新5条
            analysis += f"- {news['title']} (情绪: {news.get('sentiment', 'neutral')})\n"
        return analysis

    # 基本面分析
    def __analyze_financials__(self, financial_data: List[Dict]) -> str:
        """分析基本面数据"""
        if not financial_data:
            return "暂无最新财报数据"

        analysis = "财报和公告:\n"
        for data in financial_data[:5]:  # 取最新5条
            analysis += f"- {data['symbol']}: {data['title']}\n"
        return analysis


    # 调用DeepSeek API
    async def __call_deepseek__(self, prompt: str) -> str:
        """调用DeepSeek API"""
        try:
            response = self.client.chat.completions.create(
                model=self.config.deepseek.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的量化交易分析师。"},
                    {"role": "user", "content": prompt},
                ],
                # stream=False,     # 设置为 true 来使用流式输出
                max_tokens=self.config.deepseek.max_tokens,
                temperature=self.config.deepseek.temperature
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"DeepSeek API调用错误: {e}")
            raise


    # 解析响应
    def __parse_response__(self, response: str) -> List[Dict]:
        """解析AI响应"""
        try:
            # 提取JSON部分
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            json_str = response[start_idx:end_idx]

            data = json.loads(json_str)

            decisions = data.get('decisions', [])

            # 记录分析过程
            logger.info(f"AI分析: {data.get('analysis', {}).get('reasoning', '')}")

            return decisions

        except json.JSONDecodeError as e:
            logger.error(f"解析AI响应JSON错误: {e}")
            return []