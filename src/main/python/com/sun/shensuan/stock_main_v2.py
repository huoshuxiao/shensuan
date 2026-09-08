import asyncio
import warnings

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.v2.data import base


# 忽略所有 FutureWarning
warnings.simplefilter(action='ignore', category=FutureWarning)


async def main():

    # 基础数据
    if config.get('data.stock.run.base'):
        # 获取 基础数据
        # await base.get()
        # 获取 个股信息
        asyncio.create_task(base.transform())


if __name__ == '__main__':
    asyncio.run(main())