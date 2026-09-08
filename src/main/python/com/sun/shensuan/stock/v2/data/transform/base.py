import pandas as pd

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import utils, consts
from com.sun.shensuan.stock.config import logger


async def run():
    logger.log("转换 << 基础数据 >>")

    # 1. 读取并过滤基础数据
    df = pd.read_csv(utils.get_base_file_path(consts.VERSION), dtype={'代码': str})
    base_df = df[df['交易所'].isin(config.get('data.stock.base.exchange'))]    # 排除北交所
    base_df = base_df.sort_values(by='代码', ascending=True)

    logger.log(base_df.head())
    # 保存到本地 CSV 文件，同时去掉行索引和列标题
    file_path = utils.get_feature_base_file_path(consts.VERSION)
    base_df.to_csv(file_path, encoding='utf-8', header=False, index=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题
    logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, base_df.shape))