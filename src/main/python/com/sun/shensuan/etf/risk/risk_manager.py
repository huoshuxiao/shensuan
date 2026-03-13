"""
风险管理系统
"""
from dataclasses import dataclass
from typing import List, Dict

from com.sun.shensuan.config.settings import Config
from com.sun.shensuan.etf.config.logger import logger


# 风险状态
@dataclass
class RiskStatus:
    """风险状态"""

    is_acceptable: bool # 是否可接受
    risk_level: str     # LOW, MEDIUM, HIGH
    message: str
    suggestions: List[str]

# 风险管理器
class RiskManager:
    """风险管理器"""

    def __init__(self, config: Config):
        self.config = config
        # 投资组合历史
        self.portfolio_history = []
        # 最大回撤
        self.max_drawdown = 0.0

    # 启动风险监控
    def start(self):
        """启动风险监控"""
        logger.info("风险监控已启动")

    # 停止风险监控
    def stop(self):
        """停止风险监控"""
        logger.info("风险监控已停止")

    # 检查整体风险状态
    def check_risk(self, trading_state) -> RiskStatus:
        """检查整体风险状态"""
        
        issues = []

        # 检查回撤
        if trading_state.drawdown > self.config.trading.max_drawdown:
            issues.append(f"回撤超过限制： {trading_state.drawdown: .2%} > {self.config.trading.max_drawdown: .2%}")

        # 检查仓位集中度
        position_risk = self.__check_position_concentration__(trading_state.positions, trading_state.portfolio_value)
        if position_risk:
            issues.append(position_risk)

        # 检查流动性风险 TODO delete
        liquidity_risk = self.__check_liquidity_risk__(trading_state.cash, trading_state.portfolio_value)
        if liquidity_risk:
            issues.append(liquidity_risk)

        if issues:
            return RiskStatus(
                is_acceptable=False,
                risk_level="高",
                message=";".join(issues),
                suggestions=["减仓，增加现金比例"] # TODO
            )
        else:
            return RiskStatus(
                is_acceptable=True,
                risk_level="低",
                message="风险可控",
                suggestions=[]
            )

    # 检查仓位集中度
    def __check_position_concentration__(self, positions: Dict, portfolio_value: float) -> str:
        """检查仓位集中度风险"""

        if not positions:
            return ""

        # 最大持仓市值
        max_position_value = 0
        # 最大持仓代码
        max_position_symbol = ""
        for symbol, quantity in positions.items():
            # TODO 这里需要实时价格，简化处理
            position_value = quantity * 1.0 # TODO 应该使用实时价格
            if position_value > max_position_value:
                max_position_value = position_value
                max_position_symbol = symbol

        concentration_ratio = max_position_value / portfolio_value
        if concentration_ratio > self.config.trading.max_position_ratio:
            return f"仓位集中度风险： {max_position_symbol} 占比 {concentration_ratio: .2%}"

        return ""

    # 检查流动性风险
    def __check_liquidity_risk__(self, cash: float, portfolio_value: float) -> str:
        """检查流动性风险"""

        # 现金比例
        cash_ratio = cash / portfolio_value
        # 现金比例低于10%
        if cash_ratio < 0.1:
            return f"流动性风险： 现金比例过低（{cash_ratio: .2%}）"
        return ""

    # 检查订单风险
    def check_order_risk(self, order: Dict, trading_state) -> bool:
        """检查订单风险"""

        symbol = order['symbol']
        quantity = order['quantity']
        price = order['price']
        action = order['action']

        # 计算订单价值
        order_value = quantity * price

        # 检查单标仓位限制
        if 'buy' == action:
            current_position_value = trading_state.positions.get(symbol, 0) * price
            new_position_value = current_position_value + order_value

            if new_position_value > trading_state.portfolio_value * self.config.trading.max_position_ratio:
                logger.warning(f"超出单标仓位限制： {symbol}")
                return False

        # 检查资金充足性
        if 'buy' == action and order_value > trading_state.cash:
            logger.warning("资金不足")
            return False

        # 检查持仓充足性
        if 'sell' == action and quantity > trading_state.positions.get(symbol, 0):
            logger.warning("持仓不足")
            return False

        return True