"""
聚宽API
"""
import os
from datetime import datetime

import jqdatasdk as jq
import pandas as pd

from com.sun.shensuan.config import config
from com.sun.shensuan.config.settings import Config

class JoinQuantClient:

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            # 加载配置
            _config = Config()
            jq.auth(_config.jq.username, _config.jq.password)
            print(r'JQManager: 已完成 jq.auth() {} ', jq.get_account_info())
        return cls._instance


    # 下载场内基金列表
    def get_etf_list(self):
        """下载场内基金列表"""

        # 获取所有 场内基金列表
        etf_list = jq.get_all_securities(types=['fund'])

        # 获取当前日期
        today = pd.Timestamp(datetime.today())

        # 仅保留未退市的 场内基金：end_date >= 今天
        etf_active = etf_list[(etf_list['end_date'] >= today)].copy()

        # 【关键步骤】将索引（基金代码）变成一列
        # reset_index() 会将当前的索引变成一列，默认列名是 'index'
        etf_active = etf_active.reset_index()

        # 重命名列名（可选，使字段更清晰）
        etf_active.rename(columns={
            'index': '代码',  #  'index' 列，就是基金代码
            'display_name': '名称',
            'name': '简称',
            'start_date': '上市日期',
            'end_date': '退市日期',
            'type': '类型'    # type # 类型 etf(ETF基金)，fja（分级A），fjb（分级B）,fjm(分级母基金），lof(场内交易开发基金），mmf(场内交易货币基金）
        }, inplace=True)

        # 保存到本地 CSV 文件
        file = os.path.join(config.get('data.raw'), 'etf_base.csv')
        etf_active.to_csv(file, index=False, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

        print("场内基金 列表已保存到 etf_list.csv")


    # 下载股票列表
    def get_stock_list(self):
        """下载股票列表"""

        # 获取所有 STOCK 基金列表
        stock_list = jq.get_all_securities(types=['stock'])

        # 获取当前日期
        today = pd.Timestamp(datetime.today())
        # 仅保留未退市的 STOCK：end_date >= 今天
        etf_active = stock_list[stock_list['end_date'] >= today].copy()

        # 【关键步骤】将索引（基金代码）变成一列
        # reset_index() 会将当前的索引变成一列，默认列名是 'index'
        etf_active = etf_active.reset_index()
        # 重命名列名（可选，使字段更清晰）
        etf_active.rename(columns={
            'index': '代码',  #  'index' 列，就是基金代码
            'display_name': '名称',
            'name': '简称',
            'start_date': '上市日期',
            'end_date': '退市日期',
            'type': '类型'
        }, inplace=True)

        # 保存到本地 CSV 文件
        file = os.path.join(config.get('data.raw'), 'stock_base.csv')
        etf_active.to_csv(file, index=False, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

        print("STOCK 列表已保存到 stock_base.csv")
