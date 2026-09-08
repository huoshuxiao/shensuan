from com.sun.shensuan.stock.v2.data.client import ak_client as ak

async def get():
    ak.get_base()

async def get_base_info():
    await ak.get_base_info()