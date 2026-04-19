import pandas as pd

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import utils
from com.sun.shensuan.stock.config import logger


async def run():
    logger.log("转换 << 基础数据 >>")
    df = pd.read_csv(utils.get_base_file_path())

    # 从原始 df 中提取所需数据
    code_series = df['代码']  # 提取代码 Series
    base_df = pd.DataFrame()
    base_df['代码'] = code_series.str[2:]  # 取代码后几位 (例如 SH600000 -> 000000)
    base_df['名称'] = df['名称']  # 直接复制名称列
    base_df['交易所'] = code_series.str[:2]  # 取代码前两位 (例如 SH600000 -> SH)

    base_df['代码'] = base_df['代码'].astype(str)

    base1_df = pd.DataFrame({
        '代码': ['689009'],
        '名称': ['九号公司'],
        '交易所': ['sh']
    })
    # 合并df
    all_df = pd.concat([base_df, base1_df], ignore_index=True)

    all_df = all_df[all_df['交易所'].isin(config.get('data.stock.base.exchange'))]    # 排除北交所
    all_df = all_df.sort_values(by='代码', ascending=True)

    logger.log(all_df.head())
    # 保存到本地 CSV 文件，同时去掉行索引和列标题
    file_path = utils.get_feature_base_file_path()
    all_df.to_csv(file_path, encoding='utf-8', header=False, index=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题
    logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, all_df.shape))