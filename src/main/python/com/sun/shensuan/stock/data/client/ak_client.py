import asyncio
import os
import warnings

import akshare as ak
import pandas as pd
import requests
import urllib3
from requests.exceptions import ConnectionError, ConnectTimeout, ReadTimeout
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, RetryError

from com.sun.shensuan.common import utils as c_utils
# 导入 Cookie 管理模块
# from com.sun.shensuan.common._cookie_manager import cookie_manager
from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import consts, utils
from com.sun.shensuan.stock.config import logger


# 忽略所有 FutureWarning
# warnings.simplefilter(action='ignore', category=FutureWarning)

# ==================== 配置 ====================
DEFAULT_TIMEOUT = 60 * 5  # 设置全局默认超时为 10 秒
TARGET_URL = {
    'sina': 'https://vip.stock.finance.sina.com.cn/mkt/',
    # 'eastmoney': 'https://data.eastmoney.com/zjlx/detail.html',
    'eastmoney': 'https://quote.eastmoney.com/concept/sh603777.html?from=classic',
}

# 标志位：防止在获取 Cookie 时触发猴子补丁
_fetching_cookie = False
#
# def _get_headers(url):
#
#     headers = {
#         'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
#         'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9',
#         'Accept-Language': 'zh-CN,zh;q=0.9',
#     }
#
#     # 目前只有eastmoney请求需要Cookie，待扩展 TODO
#     if str(url).__contains__('eastmoney'):
#         if config.get('data.cookies.em'):
#             headers['Cookie'] = config.get('data.cookies.em')
#         else:
#             """获取请求头（包含 Cookie）"""
#             cookie = 'st_nvi=UK5NL2L0fLjzTZw4YRQzQ3cd3; qgqp_b_id=35e29ac6db845d8371046f8bd97684e0; nid18=08b0f387ccf09fc5c047a63b72e03e05; nid18_create_time=1781099554523; gviem=oAXpbS3SzHWNNxaY7GAKDd083; gviem_create_time=1781099554523; EMFUND0=null; EMFUND1=null; EMFUND2=null; EMFUND3=null; EMFUND4=null; EMFUND5=null; EMFUND6=null; EMFUND7=null; EMFUND8=null; EMFUND9=07-12 11:50:07@#$%u94F6%u534E%u76DB%u5B89%u516D%u4E2A%u6708%u6301%u6709%u6DF7%u5408C@%23%24025994; st_si=97268815708053; st_sn=5; st_psi=20260803231514342-113200354966-6184613511; st_asi=20260803231514342-113200354966-6184613511-web.xgnhqdy.zx.ggzx-qh-2; st_pvi=45995062722837; st_sp=2025-12-02%2021%3A55%3A28; st_inirUrl=https%3A%2F%2Fquote.eastmoney.com%2Fcenter%2Fgridlist.html'
#             #cookie_manager.get(TARGET_URL['eastmoney'])
#             if cookie:
#                 headers['Cookie'] = cookie
#         headers['Referer'] = TARGET_URL['eastmoney']
#
#     return headers
#
# # ==================== 猴子补丁 ====================
#
# # 1. 保存原始的 requests 函数引用
# _original_request = requests.request
# _original_get = requests.get
# _original_post = requests.post
#
# # 2. 定义一个带默认超时的包装函数
# def patched_request(method, url, **kwargs):
#     """带默认超时和 Cookie 的 request 包装函数"""
#     global _fetching_cookie
#
#     # 如果正在获取 Cookie，使用原始函数
#     if _fetching_cookie:
#         return _original_request(method, url, **kwargs)
#
#     # 如果调用者没有显式传入 timeout，则使用默认值
#     kwargs.setdefault('timeout', DEFAULT_TIMEOUT)
#
#     # 合并请求头，确保用户自定义的 headers 不被覆盖
#     headers = kwargs.get('headers', {})
#     # 先应用默认 headers
#     merged_headers = _get_headers(url).copy()
#     # 再用用户传入的 headers 覆盖
#     merged_headers.update(headers)
#     kwargs['headers'] = merged_headers
#
#     # 3. 调用原始的 requests.request
#     return _original_request(method, url, **kwargs)
#
# # 定义一个带默认超时的 get 包装函数
# def patched_get(url, **kwargs):
#     """带默认超时和 Cookie 的 get 包装函数"""
#     global _fetching_cookie
#
#     # 如果正在获取 Cookie，使用原始函数
#     if _fetching_cookie:
#         return _original_get(url, **kwargs)
#
#     kwargs.setdefault('timeout', DEFAULT_TIMEOUT)
#
#     # 合并请求头，确保用户自定义的 headers 不被覆盖
#     headers = kwargs.get('headers', {})
#     # 先应用默认 headers
#     merged_headers = _get_headers(url).copy()
#     # 再用用户传入的 headers 覆盖
#     merged_headers.update(headers)
#     kwargs['headers'] = merged_headers
#
#     # 调用原始的 requests.get
#     return _original_get(url, **kwargs)
#
# # 定义一个带默认超时的 post 包装函数
# def patched_post(url, **kwargs):
#     """带默认超时和 Cookie 的 post 包装函数"""
#     global _fetching_cookie
#
#     # 如果正在获取 Cookie，使用原始函数
#     if _fetching_cookie:
#         return _original_post(url, **kwargs)
#
#     kwargs.setdefault('timeout', DEFAULT_TIMEOUT)
#
#     # 合并请求头，确保用户自定义的 headers 不被覆盖
#     headers = kwargs.get('headers', {})
#     # 先应用默认 headers
#     merged_headers = _get_headers(url).copy()
#     # 再用用户传入的 headers 覆盖
#     merged_headers.update(headers)
#     kwargs['headers'] = merged_headers
#
#     # 调用原始的 requests.post
#     return _original_post(url, **kwargs)
#
# # 4. 应用猴子补丁
# requests.request = patched_request
# requests.get = patched_get
# requests.post = patched_post
#
#
# # 定义需要重试的网络异常元组
# RETRYABLE_NETWORK_ERRORS = (
#     ConnectionError,
#     ConnectTimeout,
#     ReadTimeout,
#     urllib3.exceptions.ConnectTimeoutError,
#     urllib3.exceptions.ReadTimeoutError,
#     urllib3.exceptions.PoolError,
#     urllib3.exceptions.ProtocolError,
#     # RemoteDisconnected,
#     # 可以在这里添加更多需要重试的网络错误
# )
#
# @retry(
#     # 停止条件：最多重试5次
#     stop=stop_after_attempt(5),
#     # 等待策略：指数退避，min=5: 等待时间的最小值为 5 秒。max=30: 等待时间的最大值为 30 秒。
#     wait=wait_exponential(multiplier=1, min=5, max=3600),
#     # 重试条件：只对指定的网络异常进行重试
#     retry=retry_if_exception_type(RETRYABLE_NETWORK_ERRORS),
#     # reraise=True  # 如果达到重试上限，抛出最后一次失败的原始异常
#     # reraise=False  # 默认就是 False。如果达到重试上限，会抛出 RetryError
# )
def __execute__(func, **kwargs):
    """
    一个通用的重试执行函数。
    它接受一个函数和其参数，然后执行该函数，并由 tenacity 处理重试逻辑。
    """
    logger.logger.info(f"    尝试调用 {func.__name__} {kwargs}")
    return func(**kwargs)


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
    logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, df.shape))


async def get_money_flow():
    _df = pd.read_csv(utils.get_base_file_path())
    base1_df = pd.DataFrame({
        '代码': ['sh689009'],
        '名称': ['九号公司'],
        # '交易所': ['sh']
    })
    # 合并df
    df = pd.concat([_df, base1_df], ignore_index=True)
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

        # 缩小数据量 除外
        exchange = config.get('data.stock.money_flow.exchange')
        if len(exchange) == 2:
            if market_prefix not in exchange:
                continue
        else:
            if (market_prefix not in exchange
                    or int(stock_code_numeric) < int(config.get('data.stock.money_flow.code'))):
                continue

        try:
            logger.log(f"正在处理: {full_code} - {name}")
            # 获取该股票的资金流向数据
            # df = ak.stock_individual_fund_flow(stock=stock_code_numeric, market=market_prefix)
            df = __execute__(ak.stock_individual_fund_flow, stock=stock_code_numeric, market=market_prefix)
            # await asyncio.to_thread(func, ...) 会将这个同步函数 func 提交到一个线程池中执行，同时释放当前的 asyncio 事件循环，
            # 允许其他协程运行。当线程池中的任务完成后，await 会获取其结果。
            # df = await asyncio.to_thread(__execute__, ak.stock_individual_fund_flow, stock=stock_code_numeric, market=market_prefix)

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

        except RetryError as e:
            # tenacity 在达到重试上限后会抛出 RetryError
            # e.last_attempt.exception() 是最后一次重试失败时的原始异常 (e.g., ConnectionError)
            original_error = e.last_attempt.exception()
            logger.logger.error(f"[异步任务] 资金流数据获取失败，重试 {e.last_attempt.attempt_number} 次后仍失败: {type(original_error).__name__}: {original_error}")
            break

        except Exception as e:
            print(f"[异步任务] 获取个股资金流时发生未预期的错误: {type(e).__name__}: {e}")
            logger.logger.error(f"获取 {full_code} 的资金流向数据时出错: {e}")
            break

    if all_fund_flows:
        # 将所有股票的资金流数据合并
        final_df = pd.concat(all_fund_flows, ignore_index=False)  # ignore_index=False 保留原有的 multi-index 或 series index
        logger.logger.info(f"\n所有数据处理完成，合并后的 DataFrame 形状: {final_df.shape}")
        # 保存到本地 CSV 文件
        file_path = os.path.join(config.get('data.raw'), consts.CSV_FILE_NAME_FLOW)
        final_df.to_csv(file_path, encoding='utf-8',header=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题
        logger.logger.info("数据已保存到 {}".format(file_path))
    else:
        logger.logger.warning("\n未能获取到任何资金流向数据。")


# 反爬虫 TODO
# 性能慢于雪球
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

    for full_code, name in code_name_map.items():

        # 从完整代码中分离出市场前缀和纯数字代码
        market_prefix = full_code[:2].lower()  # 'sh', 'sz', 'bj'
        stock_code_numeric = str(full_code[2:])  # '600000', '000001', '920000'

        # 缩小数据量
        if market_prefix not in config.get('data.stock.base.exchange'):
            continue
        # if int(stock_code_numeric) < int(config.get('data.stock.money_flow.code')):
        #     continue

        try:

            logger.log(f"正在处理: {full_code} - {name}")
            # 主要股东
            # await asyncio.to_thread(func, ...) 会将这个同步函数 func 提交到一个线程池中执行，同时释放当前的 asyncio 事件循环，
            # 允许其他协程运行。当线程池中的任务完成后，await 会获取其结果。
            df = await asyncio.to_thread(__execute__, ak.stock_main_stock_holder, stock=full_code)
            top_10_df = df.head(10)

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
        logger.logger.info(f"\n所有数据处理完成，合并后的 DataFrame 形状: {final_df.shape}")
        # 保存到本地 CSV 文件
        file_path = os.path.join(config.get('data.raw'), file)
        final_df.to_csv(file_path, encoding='utf-8', header=True, index=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题
        logger.logger.info("数据已保存到 {}".format(file_path))
    else:
        logger.logger.warning(f"\n未能获取到任何 {tag} 数据。")

