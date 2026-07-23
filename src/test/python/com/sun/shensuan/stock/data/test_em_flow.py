import asyncio
import akshare as ak
import pandas as pd
import pytest
import requests
from requests.exceptions import ConnectionError
from http.client import RemoteDisconnected
import urllib3.exceptions
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import time
import random

# 定义需要重试的网络异常
RETRYABLE_NETWORK_ERRORS = (
    ConnectionError,
    urllib3.exceptions.ConnectTimeoutError,
    urllib3.exceptions.ReadTimeoutError,
    urllib3.exceptions.PoolError,
    urllib3.exceptions.ProtocolError,
    RemoteDisconnected,
    requests.exceptions.ConnectionError,
)


def random_delay(min_seconds=3, max_seconds=8):
    """添加随机延时，避免模式化请求"""
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)


# 如果您有东方财富网的Cookie，可以这样设置
def get_headers_with_cookie():
    """
    从东方财富网登录后，获取您的Cookie
    1. 登录东方财富网
    2. 按F12打开开发者工具
    3. 刷新页面，在Network标签中找到任意请求
    4. 复制Request Headers中的Cookie值
    """
    cookie_value = "st_nvi=UK5NL2L0fLjzTZw4YRQzQ3cd3; qgqp_b_id=35e29ac6db845d8371046f8bd97684e0; nid18=08b0f387ccf09fc5c047a63b72e03e05; nid18_create_time=1772460109139; gviem=7nex4H6bTiD8B7BtrOOnf2895; gviem_create_time=1772460109139; EMFUND0=null; EMFUND1=null; EMFUND2=null; EMFUND3=null; EMFUND4=null; EMFUND5=null; EMFUND6=null; EMFUND7=null; EMFUND8=null; websitepoptg_api_time=1778860851432; EMFUND9=05-16 00:40:56@#$%u56FD%u503AETF%u56FD%u6CF0@%23%24511010; st_si=61501433630889; st_sn=2; st_psi=2026051622182760-113300300813-3577989814; st_asi=delete; fullscreengg=1; fullscreengg2=1; st_pvi=45995062722837; st_sp=2025-12-02%2021%3A55%3A28; st_inirUrl=https%3A%2F%2Fquote.eastmoney.com%2Fcenter%2Fgridlist.html; wsc_checkuser_ok=1"  # 替换为实际的Cookie

    return {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Cookie': cookie_value,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Connection': 'keep-alive',
    }


@retry(
    stop=stop_after_attempt(10),
    wait=wait_exponential(multiplier=2, min=8, max=60),
    retry=retry_if_exception_type(RETRYABLE_NETWORK_ERRORS),
    reraise=True
)
def get_stock_fund_flow_with_retry(code: str, market: str = "sh"):
    """带重试和延时的股票资金流获取函数"""
    try:
        # 每次请求前添加随机延时
        random_delay(3, 8)

        # 使用自定义headers（包含Cookie）
        headers = get_headers_with_cookie()

        # 临时替换akshare的默认headers
        import akshare.stock.stock_fund_em as fund_module
        original_get = requests.get

        def patched_get(url, **kwargs):
            kwargs['headers'] = headers
            return original_get(url, **kwargs)

        requests.get = patched_get
        result = ak.stock_individual_fund_flow(stock=code, market=market)
        requests.get = original_get  # 恢复原函数

        # 请求成功后也添加延时
        random_delay(2, 5)

        return result
    except Exception as e:
        print(f"请求失败: {type(e).__name__}: {e}")
        raise


@pytest.mark.asyncio
async def test_flow_001():
    code = '689009'
    name = '九号公司'

    try:
        print("正在获取资金流数据...")
        df = await asyncio.to_thread(get_stock_fund_flow_with_retry, code, "sh")

        if df is not None and not df.empty:
            print(f"✓ 成功获取 {name} ({code}) 的资金流数据")
            print(df.head())
            return df
        else:
            print(f"✗ 获取 {name} ({code}) 的资金流数据失败或数据为空")
            return None

    except Exception as e:
        print(f"✗ 获取数据失败: {type(e).__name__}: {e}")
        return None


if __name__ == "__main__":
    result = asyncio.run(test_flow_001())