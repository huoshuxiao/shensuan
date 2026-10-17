import os
import random
import warnings

import akshare as ak
import pandas as pd
import pytest

from com.sun.shensuan import stock_main
from com.sun.shensuan.common import utils
from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import consts
from com.sun.shensuan.stock.data.extract import top_10, money_flow


# 忽略所有 FutureWarning
warnings.simplefilter(action='ignore', category=FutureWarning)


def test_base():
    test_base_001()
    test_base_002()
    test_base_003()

def test_base_001():
    # 股票列表-A股 沪深京三个交易所
    base = ak.stock_info_a_code_name()
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_base_list.csv')
    base.to_csv(file, encoding='utf-8', index=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题


def test_base_002():

    """
    获取 股票列表-A股 沪深京三个交易所，并合并到主数据框中。
    """
    # 数据格式不一致，合并后列乱。

    # ak.stock_info_sz_name_code() 获取深圳列表
    sz_list = ak.stock_info_sz_name_code(symbol="A股列表")  # 获取深圳A股列表
    sz_list['exchange'] = 'SZ'  # 添加交易所列
    # 板块/A股代码/A股简称/A股上市日期/A股总股本/A股流通股本/所属行业
    sz_list.rename(columns={'A股代码': '代码'}, inplace=True)  # 重命名以匹配主表
    sz_list.rename(columns={'A股简称': '名称'}, inplace=True)  # 重命名以匹配主表
    sz_list.rename(columns={'A股上市日期': '上市日期'}, inplace=True)  # 重命名以匹配主表
    # sz_list["代码"] = sz_list["代码"].astype(str).str.zfill(6)

    # ak.stock_info_sh_name_code() 获取上海列表
    sh_list = ak.stock_info_sh_name_code(symbol="主板A股")  # 获取上海主板A股列表
    sh_list['exchange'] = 'SH'  # 添加交易所列
    sh_list['板块'] = '主板'  # 添加板块
    # 证券代码/证券简称/公司全称/上市日期
    sh_list.rename(columns={'证券代码': '代码'}, inplace=True)  # 重命名以匹配主表
    sh_list.rename(columns={'证券简称': '名称'}, inplace=True)  # 重命名以匹配主表

    sh_list2 = ak.stock_info_sh_name_code(symbol="科创板")  # 获取上海科创板A股列表
    sh_list2['exchange'] = 'SH'  # 添加交易所列
    sh_list2['板块'] = '科创板'  # 添加板块
    # 证券代码/证券简称/公司全称/上市日期
    sh_list2.rename(columns={'证券代码': '代码'}, inplace=True)  # 重命名以匹配主表
    sh_list2.rename(columns={'证券简称': '名称'}, inplace=True)  # 重命名以匹配主表

    # ak.stock_info_bj_name_code() 获取北证列表
    bj_list = ak.stock_info_bj_name_code()  # 获取北证列表
    bj_list['exchange'] = 'BJ'  # 添加交易所列
    # 证券代码/证券简称/总股本/流通股本/上市日期/所属行业/地区/报告日期
    bj_list.rename(columns={'证券代码': '代码'}, inplace=True)  # 重命名以匹配主表
    bj_list.rename(columns={'证券简称': '名称'}, inplace=True)  # 重命名以匹配主表

    # 合并上海和深圳列表
    exchange_df = pd.concat([bj_list, sz_list, sh_list, sh_list2], ignore_index=True)

    # 将交易所信息合并到主数据框
    # 注意：如果主数据框的 '代码' 列类型与 exchange_df 的 '代码' 列类型不同（如一个是 int，一个是 str），需要先统一
    exchange_df['代码'] = exchange_df['代码'].astype(str)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_base_list2.csv')
    exchange_df.to_csv(file, encoding='utf-8', index=False)  # encoding='utf-8' 来避免 BOM 带来的潜在问题


def test_base_003():
    # 实时行情数据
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

    # def get_exchange(stock_code):
    #     match = re.match(r'^(sh|sz|bj)', str(stock_code), re.IGNORECASE)
    #     if match:
    #         return match.group(1).upper()
    #     else:
    #         return 'UNKNOWN'
    #
    # df['exchange'] = df['代码'].apply(get_exchange)  # 假设 ak.stock_zh_a_spot() 的代码列名为 '代码'

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_base_list3.csv')
    df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题


# 信息少
@pytest.mark.asyncio
async def test_base_info_001():
    stock_individual_info_em_df = ak.stock_individual_info_em(symbol="000001")
    print(stock_individual_info_em_df)

    stock_individual_info_em_df = ak.stock_individual_info_em(symbol="300001")
    print(stock_individual_info_em_df)

    stock_individual_info_em_df = ak.stock_individual_info_em(symbol="600000")
    print(stock_individual_info_em_df)

    stock_individual_info_em_df = ak.stock_individual_info_em(symbol="688001")
    print(stock_individual_info_em_df)

    stock_individual_info_em_df = ak.stock_individual_info_em(symbol="689009")
    print(stock_individual_info_em_df)

    stock_individual_info_em_df = ak.stock_individual_info_em(symbol="920992")
    print(stock_individual_info_em_df)


# 不支持北交所
@pytest.mark.asyncio
async def test_base_info_002():

    stock_individual_info_em_df = ak.stock_individual_basic_info_xq(symbol="SZ000001",token='213b638b8767b408cb9b4c3a1be125f8381af6e5')
    print(stock_individual_info_em_df)

    # stock_individual_info_em_df = ak.stock_individual_basic_info_xq(symbol="SZ300001")
    # print(stock_individual_info_em_df)
    #
    # stock_individual_info_em_df = ak.stock_individual_basic_info_xq(symbol="SH600000")
    # print(stock_individual_info_em_df)
    #
    # stock_individual_info_em_df = ak.stock_individual_basic_info_xq(symbol="SH688001")
    # print(stock_individual_info_em_df)
    #
    # stock_individual_info_em_df = ak.stock_individual_basic_info_xq(symbol="SH689009")
    # print(stock_individual_info_em_df)

    # 不支持北交所
    # stock_individual_info_em_df = ak.stock_individual_basic_info_xq(symbol="BJ920992")
    # print(stock_individual_info_em_df)


def test_flow_001():
    # try:
    code = '689009'
    name = '九号公司'
    df = ak.stock_individual_fund_flow(stock=code, market="sh")

    df['代码'] = code
    df['名称'] = name
    #
    # columns = [
    #     "代码", # 新增列
    #     "名称", # 新增列
    #     "日期",
    #     "主力净流入-净额",
    #     "小单净流入-净额",
    #     "中单净流入-净额",
    #     "大单净流入-净额",
    #     "超大单净流入-净额",
    #     "主力净流入-净占比",
    #     "小单净流入-净占比",
    #     "中单净流入-净占比",
    #     "大单净流入-净占比",
    #     "超大单净流入-净占比",
    #     "收盘价",
    #     "涨跌幅",
    #     "-",
    #     "-",
    # ]
    #
    # 重新排列列
    df = df.reindex(columns=config.get('data.stock.columns.money_flow'),fill_value=0.00)
    # 设置 '代码' 为索引
    df.set_index('代码', inplace=True, drop=True)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_money_flow_list1.csv')
    df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
    # except Exception as e:
    #     logger.logger.error(f"获取 600094 的资金流向数据时出错: {e}")
    print(df)
    print(f"共获取到 1 只股票，开始获取资金流向数据...")


@pytest.mark.asyncio
async def test_flow_002():
    await money_flow.run()


def test_top_10_001():
    # 数据要素少，放弃 TODO
    # # today = str(utils.today_8())
    # df = ak.stock_gdfx_top_10_em(symbol="sh688686",date="20250930")
    # # print(today)
    # # print(stock_gdfx_top_10_em_df)
    # # 保存到本地 CSV 文件
    # file = os.path.join(os.path.dirname(__file__), 'stock_top_10_1.csv')
    # df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

    # 主要股东
    stock_main_stock_holder_df = ak.stock_main_stock_holder(stock="920000").head(10)
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_top_10_2.csv')
    stock_main_stock_holder_df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题


@pytest.mark.asyncio
async def test_top_10_002():
    await top_10.run()


def test_top_10_003():
    tag = "十大股东"
    print("获取 {}".format(tag))


def test_yaml_001():
    print(config.get('data.stock.columns.money_flow'))


@pytest.mark.asyncio
async def test_main_001():
    await stock_main.main()


# 历史行情数据-东财 拦截
def test_daily_001():
    stock_zh_a_hist_df = ak.stock_zh_a_hist(symbol="000001", period="daily", start_date="19900101", end_date='19901231',
                                            adjust="hfq")
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_dailay_em_000001_hfq.csv')
    stock_zh_a_hist_df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

    random.uniform(1.5, 3.0)
    stock_zh_a_hist_df2 = ak.stock_zh_a_hist(symbol="000001", period="daily", start_date="19900101", end_date='19901231',
                                            adjust="")
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_dailay_em_000001.csv')
    stock_zh_a_hist_df2.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

# # 历史行情数据-新浪 新浪财经数据源对后复权（hfq）的支持存在先天缺陷
# def test_daily_002():
#     stock_zh_a_hist_df = ak.stock_zh_a_daily(symbol="sz000001", start_date="19900101", end_date='20991231', adjust="hfq")
#     # 保存到本地 CSV 文件
#     file = os.path.join(os.path.dirname(__file__), 'stock_dailay_sina_000001_hfq.csv')
#     stock_zh_a_hist_df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
#
#     stock_zh_a_hist_df2 = ak.stock_zh_a_daily(symbol="sz000001", start_date="19900101", end_date='20991231', adjust="")
#     # 保存到本地 CSV 文件
#     file = os.path.join(os.path.dirname(__file__), 'stock_dailay_sina_000001.csv')
#     stock_zh_a_hist_df2.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

# 历史行情数据-腾讯
def test_daily_003():
    stock_zh_a_hist_df = ak.stock_zh_a_hist_tx(symbol="SZ000001", start_date="19900101", end_date='20261016', adjust="hfq")
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_dailay_tx_000001_hfq.csv')
    stock_zh_a_hist_df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

    # stock_zh_a_hist_df2 = ak.stock_zh_a_hist_tx(symbol="SZ000001", start_date="19900101", end_date='20991231', adjust="")
    # # 保存到本地 CSV 文件
    # file = os.path.join(os.path.dirname(__file__), 'stock_dailay_tx_000001.csv')
    # stock_zh_a_hist_df2.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

# 补跑数据
def test_daily_003_001():

    code = 'sh689009'
    date = '19900101'
    print(f"code: {code}, date: {date}")
    daily_df = ak.stock_zh_a_hist_tx(symbol=code, start_date=date, end_date='20991231', adjust="hfq", timeout=60*5)
    print(daily_df)

    # 在最左侧插入一列 symbol，值为 "000001"
    daily_df.insert(0, "code", code)
    # 设置 '代码' 为索引
    daily_df.set_index(keys=['code','date'], inplace=True, drop=True)
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), f"stock_dailay_tx_{code}_hfq.csv")
    daily_df.to_csv(file, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题

# 补跑数据
def test_daily_003_002():
    file_path = os.path.join(config.get(f'data.{consts.VERSION}.raw'), consts.CSV_FILE_NAME_DAILY)
    df = pd.read_csv(file_path, dtype={'code': str})

    file1 = os.path.join(os.path.dirname(__file__), "stock_dailay_tx_sh689009_hfq.csv")
    df_1 = pd.read_csv(file1, dtype={'code': str})
    file2 = os.path.join(os.path.dirname(__file__), "stock_dailay_tx_sz302132_hfq.csv")
    df_2 = pd.read_csv(file2, dtype={'code': str})

    final_df = pd.concat([df, df_1, df_2], ignore_index=True).sort_values(by=['code','date'], ascending=True)
    # 注意：如果主数据框的 '代码' 列类型与 base_df 的 '代码' 列类型不同（如一个是 int，一个是 str），需要先统一
    final_df['代码'] = final_df['code'].astype(str)
    # 设置 '代码' 为索引
    final_df.set_index(keys=['code', 'date'], inplace=True, drop=True)
    # 保存到本地 CSV 文件
    file_path = os.path.join(config.get(f'data.{consts.VERSION}.raw'), f"{consts.CSV_FILE_NAME_DAILY}_{utils.today_8()}")
    final_df.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题