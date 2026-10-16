from com.sun.shensuan.stock.v2.data.client import ak_client as ak

async def get():
    # 后复权 股票多因子/选股策略回测
    await ak.get_daily('hfq')
    # 不复权 日内交易策略
    # await ak.get_daily()
