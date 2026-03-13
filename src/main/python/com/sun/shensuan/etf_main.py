"""
量化交易系统主入口
集成DeepSeek AI决策的ETF实盘交易系统
"""
import asyncio

from com.sun.shensuan.config.settings import Config
from com.sun.shensuan.etf.config.logger import logger
from com.sun.shensuan.etf.core.engine import TradingEngine


async def main():
    """主运行函数"""
    try:
        # 加载配置
        config = Config()

        # TODO init data
        # symbol
        # token

        # 初始化交易引擎
        engine = TradingEngine(config)

        # 启动引擎
        await engine.start()

        logger.info("量化交易系统启动成功")

        # 保持运行
        while True:
            await asyncio.sleep(1)

    except KeyboardInterrupt:
        logger.info("收到停止信号，正在关闭系统...")
    except Exception as e:
        logger.error(f"系统运行错误: {e}")
    finally:
        if 'engine' in locals():
            await engine.stop()

if __name__ == '__main__':
    asyncio.run(main())