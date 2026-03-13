from com.sun.shensuan.stock.data.client import ak_client as ak


async def run():
    await ak.get_money_flow()