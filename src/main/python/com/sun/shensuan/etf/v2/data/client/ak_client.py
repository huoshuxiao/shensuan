import akshare as ak
import pandas as pd

from com.sun.shensuan.etf.common import utils, consts
from com.sun.shensuan.etf.config import logger


def get_base() -> None:
    tag = "<< 基础数据-场内ETF列表 >>"
    logger.log(f"获取 {tag}")
    """获取4个数据源都有的ETF基金交集（以代码为条件合并，无重名列）"""

    # 数据源1: 新浪财经 (代码带 sz/sh 前缀)
    df_sina = ak.fund_etf_category_sina(symbol="ETF基金")

    # 数据源2: 东方财富-ETF基金实时行情
    df_em_daily = ak.fund_etf_fund_daily_em()

    # 数据源3: 东方财富-场内交易基金排行榜
    df_em_rank = ak.fund_exchange_rank_em()

    # 数据源4: 同花顺-ETF实时行情
    df_ths = ak.fund_etf_spot_ths()

    # ==================== 2. 统一代码格式 & 重命名核心列 ====================

    # 新浪: 去除 sz/sh 前缀，保留 代码、名称、最新价、涨跌幅、成交量、成交额
    df_sina['代码'] = df_sina['代码'].str.replace(r'^(sz|sh|SZ|SH)', '', regex=True)
    df_sina = df_sina[['代码', '最新价','涨跌额','涨跌幅','买入','卖出','昨收','今开','最高','最低','成交量','成交额']].copy()

    # 东财daily: 基金代码->代码, 基金简称->东财简称
    df_em_daily = df_em_daily.rename(columns={'基金代码': '代码'})
    df_em_daily = df_em_daily[['代码', '折价率']].copy()

    # 东财rank: 基金代码->代码, 基金简称->东财排行简称
    df_em_rank = df_em_rank.rename(columns={'基金代码': '代码'})
    df_em_rank = df_em_rank[['代码', '类型','日期','单位净值','累计净值','近1周','近1月','近3月','近6月','近1年','近2年','近3年','今年来','成立来','成立日期']].copy()

    # 同花顺: 基金代码->代码, 基金名称->同花顺名称
    # 注意：fund_etf_spot_ths 实际返回列名为 基金代码/基金名称
    df_ths = df_ths.rename(columns={'基金代码': '代码', '基金名称': '名称'})
    df_ths = df_ths[['代码', '名称', '增长值','增长率','赎回状态','申购状态','基金类型']].copy()

    # ==================== 3. 提取各数据源的代码集合 ====================
    codes_sina = set(df_sina['代码'].dropna().unique())
    codes_em_daily = set(df_em_daily['代码'].dropna().unique())
    codes_em_rank = set(df_em_rank['代码'].dropna().unique())
    codes_ths = set(df_ths['代码'].dropna().unique())

    logger.logger.info(f"新浪财经 ETF 数量: {len(codes_sina)}")
    logger.logger.info(f"东财ETF实时 数量: {len(codes_em_daily)}")
    logger.logger.info(f"东财场内排行 数量: {len(codes_em_rank)}")
    logger.logger.info(f"同花顺ETF    数量: {len(codes_ths)}")

    # ==================== 4. 求4个集合的交集 ====================
    common_codes = codes_sina & codes_em_daily & codes_em_rank & codes_ths
    logger.logger.info(f"\n✅ 4个数据源交集 ETF 数量: {len(common_codes)}")

    if not common_codes:
        logger.logger.error("⚠️ 未找到交集数据，请检查各数据源是否正常返回")

    # ==================== 5. 以代码为条件左连接合并（无重名列）====================

    # 以新浪为基准，过滤出交集
    result = df_ths[df_ths['代码'].isin(common_codes)].copy()

    # 依次左连接其他数据源，on='代码' 不会产生重名列
    result = result.merge(df_em_daily, on='代码', how='left', suffixes=('', '_东财'))
    result = result.merge(df_em_rank, on='代码', how='left')
    result = result.merge(df_sina, on='代码', how='left')

    # 按代码排序
    result = result.sort_values(by='代码').reset_index(drop=True)

    logger.logger.info(f"\n合并后字段: {result.columns.tolist()}")
    logger.logger.info(f"前5条交集数据:\n{result.head()}")

    # 设置 '代码' 为索引
    result.set_index('代码', inplace=True, drop=True)
    # 保存到本地 CSV 文件
    file_path = utils.get_base_file_path(consts.VERSION)
    result.to_csv(file_path, encoding='utf-8')  # encoding='utf-8' 来避免 BOM 带来的潜在问题
    logger.logger.info("数据已保存到 {} 数量 {}".format(file_path, result.shape))

