import os

import akshare as ak
import pandas as pd
import urllib3
from requests import ConnectTimeout
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from com.sun.shensuan.common import utils as c_utils
from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import consts, utils
from com.sun.shensuan.stock.config import logger


def get_base():
    logger.log("获取 << 基础数据 >>")
    df = ak.stock_zh_a_spot()
    """
    根据股票代码添加交易场所列。
    """
    # 假设 '代码' 是实际的列名
    code_column_name = '代码'  # 请根据实际返回的列名修改
    if code_column_name in df.columns:
        # 将 '代码' 列设为索引
        df.set_index(code_column_name, inplace=True)

        # 从新的索引（即原来的代码）中提取交易所信息
        # df.index.str 可以对索引进行字符串操作
        df['exchange'] = df.index.str[:2].str.upper()

    # 保存到本地 CSV 文件
    file_path = utils.get_base_file_path()
    df.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
    logger.log("数据已保存到 {} 数量 {}".format(file_path, df.size))


# 效率原因：
#     数据对象：SH601000
async def get_money_flow():
    df = pd.read_csv(utils.get_base_file_path())
    logger.log("获取 个股资金流")
    """
    为资金流向 DataFrame 添加代码、名称列，并将代码设为索引。
    """
    # 从实时行情中提取代码和名称，构建一个映射表
    code_name_map = dict(zip(df['代码'], df['名称']))
    all_fund_flows = []

    # logger.log(f"共获取到 {len(code_name_map)} 只股票，开始获取资金流向数据...")
    for full_code, name in code_name_map.items():
        # 从完整代码中分离出市场前缀和纯数字代码
        market_prefix = full_code[:2].lower()  # 'sh', 'sz', 'bj'
        stock_code_numeric = str(full_code[2:])  # '600000', '000001', '920000'

        # 缩小数据量
        if (market_prefix not in config.get('data.stock.money_flow.exchange')
                or int(stock_code_numeric) < int(config.get('data.stock.money_flow.code'))):
            continue

        try:
            logger.log(f"正在处理: {full_code} - {name}")
            # 获取该股票的资金流向数据
            df = await __get_money_flow__(stock_code_numeric, market_prefix)

            # 添加 '代码' 和 '名称' 列
            df['代码'] = stock_code_numeric
            df['名称'] = name

            # 重新排列列
            df = df.reindex(columns=config.get('data.stock.columns.money_flow'))
            # 设置 '代码' 为索引
            df.set_index('代码', inplace=True, drop=True)

            logger.log(df.tail())
            all_fund_flows.append(df)

            # *** 重要：添加延迟以避免过于频繁的请求 ***
            c_utils.sleep()

        except Exception as e:
            logger.logger.error(f"获取 {full_code} 的资金流向数据时出错: {e}")
            break

    if all_fund_flows:
        # 将所有股票的资金流数据合并
        final_df = pd.concat(all_fund_flows, ignore_index=False)  # ignore_index=False 保留原有的 multi-index 或 series index
        logger.log(f"\n所有数据处理完成，合并后的 DataFrame 形状: {final_df.shape}")
        # 保存到本地 CSV 文件
        file_path = os.path.join(config.get('data.raw'), consts.CSV_FILE_NAME_FLOW)
        final_df.to_csv(file_path, encoding='utf-8',header=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题
        logger.log("数据已保存到 {}".format(file_path))
    else:
        logger.logger.warning("\n未能获取到任何资金流向数据。")

# 定义需要重试的网络异常元组
RETRYABLE_NETWORK_ERRORS = (
    ConnectionError,
    ConnectTimeout,
    urllib3.exceptions.ConnectTimeoutError,
    urllib3.exceptions.NewConnectionError,
    # RemoteDisconnected,
    # 可以在这里添加更多需要重试的网络错误
)
@retry(
    # 停止条件：最多重试3次
    stop=stop_after_attempt(5),
    # 等待策略：指数退避，初始等待2秒
    wait=wait_exponential(multiplier=1, min=5, max=30),
    # 重试条件：只对指定的网络异常进行重试
    retry=retry_if_exception_type(RETRYABLE_NETWORK_ERRORS),
    reraise=True  # 如果达到重试上限，将引发 RetryError
)
async def __get_money_flow__(code, market):
    logger.log(f"正在处理: {code}")
    return ak.stock_individual_fund_flow(stock=code, market=market)


# 效率慢于雪球 6H
async def get_top_10():
    tag = "十大股东"
    logger.log("获取 << {} >>".format(tag))
    file = consts.CSV_FILE_NAME_TOP_10
    df = pd.read_csv(utils.get_base_file_path())
    """
    为十大股东向 DataFrame 添加代码、名称列，并将代码设为索引。
    """
    # 从实时行情中提取代码和名称，构建一个映射表
    code_name_map = dict(zip(df['代码'], df['名称']))
    all_fund_flows = []

    # is_run = False
    for full_code, name in code_name_map.items():
        #
        # if full_code == 'sh600563':
        #     is_run = True
        # if not is_run:
        #     continue

        # 从完整代码中分离出市场前缀和纯数字代码
        # market_prefix = full_code[:2].lower()  # 'sh', 'sz', 'bj'
        stock_code_numeric = str(full_code[2:])  # '600000', '000001', '920000'
        try:
            logger.log(f"正在处理: {full_code} - {name}")
            # 主要股东
            top_10_df = ak.stock_main_stock_holder(stock=full_code).head(10)

            # 添加 '代码' 和 '名称' 列
            top_10_df.insert(0, '名称', name)
            top_10_df.insert(0, '代码', stock_code_numeric)

            logger.log(top_10_df.tail())
            all_fund_flows.append(top_10_df)

            # # *** 重要：添加延迟以避免过于频繁的请求 ***
            c_utils.sleep()
        except Exception as e:
            logger.logger.error(f"获取 {full_code} 的 {tag} 数据时出错: {e}")
            break

    if all_fund_flows:
        # 将所有股票的资金流数据合并
        final_df = pd.concat(all_fund_flows, ignore_index=False)  # ignore_index=False 保留原有的 multi-index 或 series index
        logger.log(f"\n所有数据处理完成，合并后的 DataFrame 形状: {final_df.shape}")
        # 保存到本地 CSV 文件
        file_path = os.path.join(config.get('data.raw'), file)
        final_df.to_csv(file_path, encoding='utf-8', header=True, index=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题
        logger.log("数据已保存到 {}".format(file_path))
    else:
        logger.logger.warning(f"\n未能获取到任何 {tag} 数据。")

