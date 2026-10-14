
import akshare as ak

from com.sun.shensuan.index.common import utils, consts
from com.sun.shensuan.index.config import logger


def get_base():
    tag = "<< 基础数据-指数数据 >>"
    logger.log(f"获取 {tag}")
    """
    获取 A股股票指数 实时行情数据-新浪
    """
    stock_zh_index_spot_em_df = ak.stock_zh_index_spot_em(symbol="上证系列指数")
    print(stock_zh_index_spot_em_df)