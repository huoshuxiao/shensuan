"""
数据过滤
"""

import os

import pandas as pd

from com.sun.shensuan.config import config


class Filter:

    def __init__(self):
        self.filter_etf_base()


    # 过滤基础数据
    def filter_etf_base(self):
        __run_flg__ = config.get('data.etf.filter.run')
        if __run_flg__ is None:
            return

        __filter_year__ = config.get('data.etf.filter.year')
        __etf_type__ = config.get('data.etf.filter.type')
        __base_etf_list__ = os.path.join(config.get('data.raw'), 'etf_list.csv')

        df = pd.read_csv(__base_etf_list__)

        # 上市日期 2020年前上市的
        cutoff_date = pd.Timestamp(year=__filter_year__, month=1, day=1)

        # 【关键修改】将 'start_date' 列转换为 datetime 类型
        df['上市日期'] = pd.to_datetime(df['上市日期'], errors='coerce')

        # 筛选成立日期在 2020-01-01 之前的基金
        filter_df = df[(df['上市日期'] < cutoff_date) & (df['类型'].isin(__etf_type__))]

        # 重置索引
        filter_df.reset_index(drop=True, inplace=True)

        # 保存到本地 CSV 文件
        file = os.path.join(config.get('data.filter'), 'etf_list.csv')
        filter_df.to_csv(file, index=False, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

        print(r'{} 年前 场内基金 列表已保存到 etf_list.csv'.format(__filter_year__))