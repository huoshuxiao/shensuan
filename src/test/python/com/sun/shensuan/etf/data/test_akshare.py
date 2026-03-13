import os

import akshare as ak
import pandas as pd


# 1828 新浪 基础
def test_base_001():
    # 获取所有 ETF 基金列表（A股市场）
    etf_list = ak.fund_etf_category_sina(symbol="ETF基金")
    # 获取所有 ETF 基金列表（A股市场）
    lof_list = ak.fund_etf_category_sina(symbol="LOF基金")

    df = pd.concat([etf_list, lof_list], ignore_index=True)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'etf_base_list.csv')
    df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    # print("数据已保存到 {} 数量 {}".format('etf_base_list.csv', df.size))
    print(df)


# # 1421 东财
# def test_base_002():
#     etf_list = ak.fund_etf_fund_daily_em()
#     # 保存到本地 CSV 文件
#     file = os.path.join(os.path.dirname(__file__), 'etf_base_list2.csv')
#     etf_list.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文
#
#     # print("数据已保存到 {} 数量 {}".format('etf_base_list2.csv', etf_list))
#     print(etf_list)


# 1428 东财 收益 成立日期
def test_base_003():
    etf_list = ak.fund_exchange_rank_em()
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'etf_base_list3.csv')
    etf_list.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文
    # print("数据已保存到 {} 数量 {}".format('etf_base_list3.csv', etf_list.size))
    print(etf_list)


# 1484 同花顺 申购状态
def test_base_004():
    # 获取所有 ETF 基金列表（A股市场）
    etf_list = ak.fund_etf_spot_ths()
    # # 获取所有 ETF 基金列表（A股市场）
    # lof_list = ak.fund_etf_category_sina(symbol="LOF基金")

    # df = pd.concat([etf_list, lof_list], ignore_index=True)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'etf_base_list4.csv')
    etf_list.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    # print("数据已保存到 {} 数量 {}".format('etf_base_list.csv', df.size))
    print(etf_list)

