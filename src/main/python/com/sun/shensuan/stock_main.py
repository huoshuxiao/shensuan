import asyncio

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.data.extract import money_flow, base, top_10
from com.sun.shensuan.stock.data.transform import base as t_base, top_10 as t_top_10


async def main():

    # 基础数据
    if config.get('data.stock.run.base'):
        # 获取 基础数据
        await base.run()
        # 转换 基础数据
        asyncio.create_task(t_base.run())

    # 个股资金流
    if config.get('data.stock.run.money_flow'):
        # 获取 个股资金流
        asyncio.create_task(money_flow.run())

    # 十大股东
    if config.get('data.stock.run.top_10'):
        # 获取 十大股东
        await asyncio.create_task(top_10.run())
        # 转换 十大股东
        asyncio.create_task(t_top_10.run())


if __name__ == '__main__':
    asyncio.run(main())