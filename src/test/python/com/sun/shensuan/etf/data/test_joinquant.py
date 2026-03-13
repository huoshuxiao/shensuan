# 导入聚宽API（仅限在聚宽平台内运行）
import os
from datetime import datetime

import jqdatasdk as jq
import pandas as pd


def initialize():
    jq.auth('13998532831','1111aaaA!@#JQ')
    print(jq.get_account_info())

def test_001():
    initialize()
    # 获取所有 ETF 基金列表
    etf_list = jq.get_all_securities(types=['fund'])

    # 获取当前日期
    today = pd.Timestamp(datetime.today())
    # 正确的筛选方式
    valid_types = ['etf', 'lof', 'reits', 'mmf']

    # 仅保留未退市的 ETF：end_date >= 今天
    etf_active = etf_list[(etf_list['end_date'] >= today) & (etf_list['type'].isin(valid_types))].copy()

    # 重命名列名（可选，使字段更清晰）
    etf_active.rename(columns={
        'display_name': '名称',
        'name': '简称',
        'start_date': '上市日期',
        'end_date': '退市日期',
        'type': '类型'    # type # 类型 etf(ETF基金)，fja（分级A），fjb（分级B）,fjm(分级母基金），lof(场内交易开发基金），mmf(场内交易货币基金）
    }, inplace=True)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'etf_list.csv')
    etf_active.to_csv(file, encoding='utf_8_sig')  # utf_8_sig 支持 Excel 正确显示中文

    print("ETF 列表已保存到 etf_list.csv")

def test_002():
    initialize()
    # 获取所有 STOCK 基金列表
    stock_list = jq.get_all_securities(types=['stock'])
    # print(stock_list)

    # 获取当前日期
    today = pd.Timestamp(datetime.today())
    # 仅保留未退市的 STOCK：end_date >= 今天
    etf_active = stock_list[stock_list['end_date'] >= today].copy()

    # 重命名列名（可选，使字段更清晰）
    etf_active.rename(columns={
        'display_name': '名称',
        'name': '简称',
        'start_date': '上市日期',
        'end_date': '退市日期',
        'type': '类型'
    }, inplace=True)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'stock_list.csv')
    etf_active.to_csv(file, encoding='utf_8_sig')  # utf_8_sig 支持 Excel 正确显示中文

    print("STOCK 列表已保存到 stock_list.csv")

# 试用版 不支持 实时行情
def test_003():
    initialize()
    # 基金累计/单位净值
    price = jq.get_extras(['unit_net_value'],
                  ['159103.XSHE,', '161226.XSHE', '511650.XSHG', '180606.XSHE'],
                  start_date='2025-12-09', end_date='2025-12-09',
                  df=True)

    print(r'单位净值 :: {}', price)