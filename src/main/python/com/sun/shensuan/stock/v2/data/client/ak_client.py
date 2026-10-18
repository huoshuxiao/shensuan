import asyncio
import datetime
import os
import random
import shutil
from typing import Any

import akshare as ak
import pandas as pd

from com.sun.shensuan.common import utils as c_utils
from com.sun.shensuan.common.concurrency_utils import TaskRunner
from com.sun.shensuan.common.consts import FORMAT_DATE
from com.sun.shensuan.common.cookie_manager import CookieManager
from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import utils, consts
from com.sun.shensuan.stock.config import logger


# 基础数据
def get_base():
    tag = "<< 基础数据-股票列表 >>"
    logger.log(f"获取 {tag}")
    """
    获取 股票列表-A股 沪深京三个交易所，并合并到主数据框中。
    """
    # ak.stock_info_sz_name_code() 获取深圳列表
    sz_list = ak.stock_info_sz_name_code(symbol="A股列表")  # 获取深圳A股列表
    sz_list['交易所'] = 'sz'  # 添加交易所列
    # 板块/A股代码/A股简称/A股上市日期/A股总股本/A股流通股本/所属行业
    sz_list.rename(columns={'A股代码': '代码'}, inplace=True)  # 重命名以匹配主表
    sz_list.rename(columns={'A股简称': '名称'}, inplace=True)  # 重命名以匹配主表
    # sz_list.rename(columns={'A股上市日期': '上市日期'}, inplace=True)  # 重命名以匹配主表

    # ak.stock_info_sh_name_code() 获取上海列表
    sh_list = ak.stock_info_sh_name_code(symbol="主板A股")  # 获取上海主板A股列表
    sh_list['交易所'] = 'sh'  # 添加交易所列
    # sh_list['板块'] = '主板'  # 添加板块
    # 证券代码/证券简称/公司全称/上市日期
    sh_list.rename(columns={'证券代码': '代码'}, inplace=True)  # 重命名以匹配主表
    sh_list.rename(columns={'证券简称': '名称'}, inplace=True)  # 重命名以匹配主表

    sh_list2 = ak.stock_info_sh_name_code(symbol="科创板")  # 获取上海科创板A股列表
    sh_list2['交易所'] = 'sh'  # 添加交易所列
    # sh_list2['板块'] = '科创板'  # 添加板块
    # 证券代码/证券简称/公司全称/上市日期
    sh_list2.rename(columns={'证券代码': '代码'}, inplace=True)  # 重命名以匹配主表
    sh_list2.rename(columns={'证券简称': '名称'}, inplace=True)  # 重命名以匹配主表

    # ak.stock_info_bj_name_code() 获取北证列表
    bj_list = ak.stock_info_bj_name_code()  # 获取北证列表
    bj_list['交易所'] = 'bj'  # 添加交易所列
    # 证券代码/证券简称/总股本/流通股本/上市日期/所属行业/地区/报告日期
    bj_list.rename(columns={'证券代码': '代码'}, inplace=True)  # 重命名以匹配主表
    bj_list.rename(columns={'证券简称': '名称'}, inplace=True)  # 重命名以匹配主表

    # 将交易所信息合并到主数据框
    base_df = pd.concat([bj_list, sz_list, sh_list, sh_list2], ignore_index=True).reindex(columns=config.get('data.stock.columns.base'))
    # 注意：如果主数据框的 '代码' 列类型与 base_df 的 '代码' 列类型不同（如一个是 int，一个是 str），需要先统一
    base_df['代码'] = base_df['代码'].astype(str)
    # 设置 '代码' 为索引
    base_df.set_index('代码', inplace=True, drop=True)

    # 保存到本地 CSV 文件
    file_path = utils.get_base_file_path(consts.VERSION)
    base_df.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
    logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, base_df.shape))


# 基础数据-个股信息
# token = ''
# 40m -> 5m
async def get_base_info():
    tag = "<< 基础数据-个股信息 >>"
    logger.log(f"获取 {tag}")

    # 1. 读取并过滤基础数据
    base_df = pd.read_csv(utils.get_base_file_path(consts.VERSION), dtype={'代码': str})
    # base_df = df[df['交易所'].isin(config.get('data.stock.base.exchange'))]    # 排除北交所
    # base_df = base_df.sort_values(by='代码', ascending=True)

    # global token
    url='https://xueqiu.com/snowman/S/SZ000001/detail#/SDGD'
    token = __get_cookie__(url)

    # 2. 将 DataFrame 转换为字典列表，方便并发模块传参
    tasks = base_df[config.get('data.stock.columns.base')].to_dict('records')

    # 3. 调用通用并发模块（全量执行，设置并发数为 15）
    base_info = await TaskRunner.run(
        tasks=tasks,
        func=__get_base_info__,
        max_workers=5 * 15,    # 异步模式下可以稍微调高并发数
        task_name=tag,
        keyword={'token': token}
    )

    # base_infos = []
    # # 逻辑处理
    # # 方式 B：使用 itertuples 遍历（适合需要在循环中做复杂逻辑处理）
    # for row in base_df[['代码', '名称', '交易所']].itertuples(index=False):
    #     code = row[0]
    #     name = row[1]
    #     exchange = upper(row[2])
    #
    #     try:
    #         logger.log(f"{tag} 正在处理: {exchange}{code} - {name}")
    #         # 获取个股基本信息 雪球财经-个股-公司概况-公司简介
    #         base_info_df = ak.stock_individual_basic_info_xq(symbol=f"{exchange}{code}", token=token)
    #         # 2. 将返回的 item-value 格式转换为更易操作的字典
    #         info_dict = dict(zip(base_info_df['item'], base_info_df['value']))
    #
    #         # 3. 提取目标字段
    #         classi_name = info_dict.get('classi_name', '未获取到')  # 所有制性质名称
    #         provincial_name = info_dict.get('provincial_name', '未获取到')  # 所属省份
    #         affiliate_industry = info_dict.get('affiliate_industry', {})  # 行业信息(通常为字典)
    #         industry_name = affiliate_industry.get('ind_name', '未获取到') if isinstance(affiliate_industry, dict) else '未获取到'
    #
    #         # 处理上市日期（原始数据通常为毫秒级时间戳，需转换为 YYYY-MM-DD 格式）
    #         listed_date_ts = info_dict.get('listed_date')
    #         if listed_date_ts:
    #             try:
    #                 # 将毫秒时间戳转换为日期格式
    #                 listed_date = pd.to_datetime(listed_date_ts, unit='ms').strftime('%Y-%m-%d')
    #             except Exception:
    #                 listed_date = '日期格式转换失败'
    #         else:
    #             listed_date = '未获取到'
    #
    #         # 5. 【核心优化】直接构建单行字典，而不是修改原始的 item-value DataFrame
    #         # 这样避免了冗余数据，且后续 pd.concat 时结构最清晰
    #         base_info = {
    #             '代码': code,
    #             '名称': name,
    #             '交易所': exchange,
    #             '所有制性质名称': classi_name,
    #             '所属省份': provincial_name,
    #             '行业': industry_name,
    #             '上市日期': listed_date
    #         }
    #         base_infos.append(base_info)
    #         # *** 重要：添加延迟以避免过于频繁的请求 ***
    #         # c_utils.sleep()
    #
    #     except Exception as e:
    #         logger.logger.error(f"获取 {tag} {code} 数据时出错: {e}")
    #         break

    if base_info:
        df = pd.DataFrame(base_info).sort_values(by='代码', ascending=True)
        # 设置 '代码' 为索引
        df.set_index('代码', inplace=True, drop=True)
        logger.logger.info(f"\n所有数据处理完成，合并后的 DataFrame 形状: {df.shape}")
        # 保存到本地 CSV 文件
        file_path = os.path.join(config.get(f'data.{consts.VERSION}.raw'), consts.CSV_FILE_NAME_BASE_INFO)
        df.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
        logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, df.shape))
    else:
        logger.logger.warning(tag)


async def __get_base_info__(task, keyword) -> dict[str, Any]:
    tag = "<< 基础数据-个股信息>>"
    """
    单只股票的数据获取逻辑（供并发模块调用）
    """
    code, name, exchange, token = task['代码'], task['名称'], task['交易所'].upper(), keyword['token']

    base_info = {}

    try:
        logger.log(f"{tag} 正在处理: {exchange}{code} - {name}")

        # # 非阻塞休眠 异步环境下的防反爬休眠（不会阻塞其他协程）
        # await asyncio.sleep(random.uniform(0.5, 1.5))

        # 获取个股基本信息 雪球财经-个股-公司概况-公司简介
        # base_info_df = ak.stock_individual_basic_info_xq(symbol=f"{exchange}{code}", token=token)
        # 将同步的 AKShare 接口放入线程池执行，避免阻塞事件循环
        base_info_df = await asyncio.to_thread(ak.stock_individual_basic_info_xq, symbol=f"{exchange}{code}", token=token)
        if base_info_df is None or base_info_df.empty:
            return base_info

        # 2. 将返回的 item-value 格式转换为更易操作的字典
        info_dict = dict(zip(base_info_df['item'], base_info_df['value']))

        # 3. 提取目标字段
        classi_name = info_dict.get('classi_name', '未获取到')  # 所有制性质名称
        provincial_name = info_dict.get('provincial_name', '未获取到')  # 所属省份
        affiliate_industry = info_dict.get('affiliate_industry', {})  # 行业信息(通常为字典)
        industry_name = affiliate_industry.get('ind_name', '未获取到') if isinstance(affiliate_industry, dict) else '未获取到'

        # 处理上市日期（原始数据通常为毫秒级时间戳，需转换为 YYYY-MM-DD 格式）
        listed_date_ts = info_dict.get('listed_date')
        if listed_date_ts:
            try:
                # 将毫秒时间戳转换为日期格式
                listed_date = pd.to_datetime(listed_date_ts, unit='ms').strftime('%Y-%m-%d')
            except Exception:
                listed_date = '日期格式转换失败'
        else:
            listed_date = '未获取到'

        # 5. 【核心优化】直接构建单行字典，而不是修改原始的 item-value DataFrame
        # 这样避免了冗余数据，且后续 pd.concat 时结构最清晰
        base_info = {
            '代码': code,
            '名称': name,
            '交易所': exchange,
            '所有制性质名称': classi_name,
            '所属省份': provincial_name,
            '行业': industry_name,
            '上市日期': listed_date
        }
    except Exception as e:
        logger.logger.error(f"获取 {tag} {code} 数据时出错: {e}")

    # # *** 重要：添加延迟以避免过于频繁的请求 ***
    # c_utils.sleep()
    return base_info


def __get_cookie__(url, cookie_key: str= 'xq_a_token'):
    cookie_manager = CookieManager(url, cookie_key=cookie_key)
    return cookie_manager.get()


# 历史行情数据 日线 (max_workers=5 * 6)
#   全量 7H
#   日更 50M
# :param adjust: choice of {"qfq": "前复权", "hfq": "后复权", "": "不复权"}
async def get_daily(adjust=''):
    tag = "<< 基础数据-历史行情 >>"
    logger.log(f"获取 {tag}")

    # 1. 读取并过滤基础数据
    file_path = os.path.join(config.get(f'data.{consts.VERSION}.raw'), consts.CSV_FILE_NAME_BASE_INFO)
    df = pd.read_csv(file_path, dtype={'代码': str})
    base_df = df[df['交易所'].str.lower().isin(config.get('data.stock.base.exchange'))]    # 排除北交所，数据结构与沪深不一致

    # 全量、增量(日更)
    is_update = False   # 日更Flag
    dat_path = os.path.join(c_utils.get_data_path(), consts.VERSION, consts.TXT_FILE_NAME_DAY)
    day = c_utils.get_last_line(dat_path)
    # 日更 日期
    if day is not None:
        base_df['上市日期'] = datetime.date.fromisoformat(day) + datetime.timedelta(days=1)
        base_df['上市日期'] = base_df['上市日期'].astype(str)  # 变成 "YYYY-MM-DD"
        is_update = True

    # 2. 将 DataFrame 转换为字典列表，方便并发模块传参
    tasks = base_df[config.get('data.stock.columns.daily')].to_dict('records')

    # url='https://gu.qq.com/sz003006/gp'
    # __get_cookie__(url, "dummy")

    # 3. 调用通用并发模块（全量执行，设置并发数为 5）
    daily_df = await TaskRunner.run(
        tasks=tasks,
        func=__get_daily__,
        max_workers=5 * 6,    # 异步模式下可以稍微调高并发数
        task_name=tag,
        keyword={'adjust': adjust}
    )
    if daily_df:
        df = pd.concat(daily_df).sort_values(by=['code','date'], ascending=True)
        logger.logger.info(f"\n所有更新的数据处理完成，合并后的 DataFrame 形状: {df.shape}")
        # 保存到本地 CSV 文件
        file_path = os.path.join(config.get(f'data.{consts.VERSION}.raw'), consts.CSV_FILE_NAME_DAILY)
        # 日更
        if is_update:
            # 备份文件
            shutil.copy(file_path, f"{file_path}_{day}")
            # 更新文件 增量(日更) 日线
            df_exist = pd.read_csv(file_path, dtype={'code': str})
            final_df = pd.concat([df_exist, df], ignore_index=True).sort_values(by=['code','date'], ascending=True)
            # 设置 '代码' 为索引
            final_df.set_index(keys=['code','date'], inplace=True, drop=True)
            # 增量(日更) 日线
            final_df.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
            logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, final_df.shape))
            # 更新文件 回写日期
            with open(dat_path, "w") as fh:
                fh.write(c_utils.today().isoformat() + "\n")
        else:
            # 设置 '代码' 为索引
            df.set_index(keys=['code','date'], inplace=True, drop=True)
            # 全量
            df.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
            logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, df.shape))
    else:
        logger.logger.warning(tag)


# 历史行情数据 日线
async def __get_daily__(task, keyword) -> pd.DataFrame:
    tag = "<< 历史行情-腾讯>>"
    """
    单只股票的数据获取逻辑（供并发模块调用）
    """
    code, name, exchange, listed_date, adjust = task['代码'], task['名称'], task['交易所'].upper(), task['上市日期'], keyword['adjust']
    logger.log(f"{tag} 正在处理: {exchange}{code} - {name}")

    try:
        # 非阻塞休眠 异步环境下的防反爬休眠（不会阻塞其他协程）
        # await asyncio.sleep(random.uniform(1.2, 2.5))

        # try:
        #     tag = "<< 1-1 历史行情数据-东财>>"
        #     logger.log(f"{tag} 正在处理: {exchange}{code} - {name}")
        #     # 将同步的 AKShare 接口放入线程池执行，避免阻塞事件循环
        #     # 历史行情数据-东财
        #     stock_zh_a_hist_df = await asyncio.to_thread(ak.stock_zh_a_hist, symbol=f"{code}", period="daily",
        #                                                  start_date="19900101", end_date='20991231', adjust=adjust)
        #     stock_zh_a_hist_df.rename(columns={'股票代码': 'code'}, inplace=True)  # 重命名以匹配主表
        # except Exception:
        start_date = datetime.date.fromisoformat(listed_date).strftime(FORMAT_DATE)
        # 将同步的 AKShare 接口放入线程池执行，避免阻塞事件循环
        # 历史行情数据-腾讯 stock_zh_a_hist_tx
        stock_zh_a_hist_df = await asyncio.to_thread(ak.stock_zh_a_hist_tx, symbol=f"{code}",
                                                   start_date=start_date, end_date='20991231', adjust=adjust, timeout=60*5)
        if stock_zh_a_hist_df is None or stock_zh_a_hist_df.empty:
            return pd.DataFrame()

        # 在最左侧插入一列 symbol，值为 "000001"
        stock_zh_a_hist_df.insert(0, "code", code)
        return stock_zh_a_hist_df
    except Exception as e:
        logger.logger.error(f"获取 {tag} {code} 数据时出错: {e}")
        return pd.DataFrame()
