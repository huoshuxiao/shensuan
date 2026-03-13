"""
数据下载
"""

from com.sun.shensuan.config import config
from com.sun.shensuan.etf.data.client.jq_client import JoinQuantClient


class Download:

    def __init__(self):
        pass


    # 基础数据
    def base(self):

        __run_flg__ = config.get('data.etf.base.run')
        if __run_flg__:
            self.__etf_list__()

        __run_flg__ = config.get('data.stock.base.run')
        if __run_flg__:
            self.__stock_list__()

        self.__fund_list__()


    def __etf_list__(self):
        # ak.get_etf_list()

        jq = JoinQuantClient()
        jq.get_etf_list()


    def __stock_list__(self):
        jq = JoinQuantClient()
        jq.get_stock_list()


    def __fund_list__(self):
        pass