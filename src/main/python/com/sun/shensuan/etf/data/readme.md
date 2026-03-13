# 数据

## 实时行情

## tushare
> https://tushare.pro/document/1?doc_id=290

#### 付费 - 表（二）：独立权限接口 

| 类型      |	包含数据| 	历史起始 	捐助（元/年）        | 	频次      |
|---------|------|-----------------------|----------|
| ETF实时日线 |	开盘后当日ETF实时日线成交情况 |	每天9点半开始 |	200/月，支付时备注“ETF实时” |	每分钟50次，每次可以提取全市场 |
| 股票实时日线  |	开盘后当日实时日线成交情况 	|每天9点半开始 	|200/月，支付时备注“股票实时” 	| 每分钟50次，每次可以提取全市场 |


## ☑ akshare
> https://akshare.akfamily.xyz/data/fund/fund_public.html#etf

#### ETF基金实时行情
| 来源   |	接口 | 备注           |
|------|------|--------------|
| 东财   |	fund_etf_spot_em | ETF/LOF/REIT |
| 同花顺  |	fund_etf_spot_ths | 不支持实时数据      |
| 新浪   |	fund_etf_category_sina |   ETF/LOF    |
> 全量返回，不支持指定code

#### ETF基金分时行情-分钟
| 来源   |	接口 |
|------|------|
| 东财   |	fund_etf_hist_min_em |


## 聚宽 - joinquant
> 'query_count_limit': 1000000,  
> 'license': 1,  
> 'expire_time': '2026-03-03 00:00:00',  
> 'date_range_start': '2024-08-31 00:00:00',  
> 'date_range_end': '2025-09-07 00:00:00' 
> 试用版 不支持
> https://www.joinquant.com/help/api/help#fund:%E5%9F%BA%E9%87%91%E7%B4%AF%E8%AE%A1%E5%8D%95%E4%BD%8D%E5%87%80%E5%80%BC
> 
> unit_net_value: 基金单位净值 


## 掘金量化 - myquant
> 付费
https://www.myquant.cn/docs2/sdk/python/API%E4%BB%8B%E7%BB%8D/%E5%9F%BA%E9%87%91%E5%A2%9E%E5%80%BC%E6%95%B0%E6%8D%AE%E5%87%BD%E6%95%B0%EF%BC%88%E4%BB%98%E8%B4%B9%EF%BC%89.html#fnd-get-net-value-%E6%9F%A5%E8%AF%A2%E5%9F%BA%E9%87%91%E5%87%80%E5%80%BC%E6%95%B0%E6%8D%AE
