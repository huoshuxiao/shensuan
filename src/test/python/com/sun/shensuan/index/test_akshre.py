import os

import akshare as ak

def test_base_em():
    stock_zh_index_spot_em_df1 = ak.stock_zh_index_spot_em(symbol="沪深重要指数")
    print(stock_zh_index_spot_em_df1)

    stock_zh_index_spot_em_df2 = ak.stock_zh_index_spot_em(symbol="上证系列指数")
    print(stock_zh_index_spot_em_df2)

    stock_zh_index_spot_em_df3 = ak.stock_zh_index_spot_em(symbol="深证系列指数")
    print(stock_zh_index_spot_em_df3)

    stock_zh_index_spot_em_df4 = ak.stock_zh_index_spot_em(symbol="指数成份")
    print(stock_zh_index_spot_em_df4)

    stock_zh_index_spot_em_df5 = ak.stock_zh_index_spot_em(symbol="中证系列指数")
    print(stock_zh_index_spot_em_df5)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_base_list1_sina.csv')
    stock_zh_index_spot_em_df1.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    file = os.path.join(os.path.dirname(__file__), 'index_base_list2_sina.csv')
    stock_zh_index_spot_em_df2.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    file = os.path.join(os.path.dirname(__file__), 'index_base_list3_sina.csv')
    stock_zh_index_spot_em_df3.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    file = os.path.join(os.path.dirname(__file__), 'index_base_list4_sina.csv')
    stock_zh_index_spot_em_df4.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    file = os.path.join(os.path.dirname(__file__), 'index_base_list5_sina.csv')
    stock_zh_index_spot_em_df5.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文


def test_base_sina():
    stock_zh_index_spot_sina_df = ak.stock_zh_index_spot_sina()
    print(stock_zh_index_spot_sina_df)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_base_list1_sina.csv')
    stock_zh_index_spot_sina_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文


def test_base():
    # 超时 TODO
    # test_base_em()
    test_base_sina()

    index_stock_info_df = ak.index_stock_info()
    print(index_stock_info_df)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_base_info.csv')
    index_stock_info_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

def test_history():
    stock_zh_index_daily_df = ak.stock_zh_index_daily(symbol="sz399006")    # 创业板指
    print(stock_zh_index_daily_df)

    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_history_sz399006_sina.csv')
    stock_zh_index_daily_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文


def test_history_sina_us():
    # 标普500指数(.INX)
    stock_zh_index_spot_sina_df = ak.index_us_stock_sina(symbol=".INX")
    print(stock_zh_index_spot_sina_df)
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_history_标普500指数(.INX)_sina.csv')
    stock_zh_index_spot_sina_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    # 纳斯达克综合指数(.IXIC)
    stock_zh_index_spot_sina_df = ak.index_us_stock_sina(symbol=".IXIC")
    print(stock_zh_index_spot_sina_df)
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_history_纳斯达克综合指数(.IXIC)_sina.csv')
    stock_zh_index_spot_sina_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    # 纳斯达克100指数(.NDX)
    stock_zh_index_spot_sina_df = ak.index_us_stock_sina(symbol=".NDX")
    print(stock_zh_index_spot_sina_df)
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_history_纳斯达克100指数(.NDX)_sina.csv')
    stock_zh_index_spot_sina_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文

    # 道琼斯工业平均指数(.DJI)
    stock_zh_index_spot_sina_df = ak.index_us_stock_sina(symbol=".DJI")
    print(stock_zh_index_spot_sina_df)
    # 保存到本地 CSV 文件
    file = os.path.join(os.path.dirname(__file__), 'index_history_道琼斯工业平均指数(.DJI)_sina.csv')
    stock_zh_index_spot_sina_df.to_csv(file, encoding='utf_8')  # utf_8_sig 支持 Excel 正确显示中文