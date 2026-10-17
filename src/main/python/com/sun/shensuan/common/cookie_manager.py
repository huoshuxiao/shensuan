# cookie_manager.py
import os
import time
from telnetlib import EC
from typing import Dict, Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait

from com.sun.shensuan.common.cache import FileCache
from com.sun.shensuan.stock.config.logger import logger

URL = {
    'https://xueqiu.com/snowman/S/SZ000001/detail#/SDGD': 'xueqiu',
    'https://vip.stock.finance.sina.com.cn/mkt/': 'sina',
    'https://data.eastmoney.com/zjlx/detail.html': 'eastmoney',
    'https://quote.eastmoney.com/concept/sh603777.html?from=classic': 'eastmoney',
    'https://gu.qq.com/sz003006/gp': 'qq'
}


class CookieManager:
    """Cookie 管理：缓存 + 获取 + 失效重试"""

    def __init__(
        self,
        url: str,
        cookie_key: str= 'xq_a_token',
        ttl_seconds: int = 3600,
        browser: str = 'firefox',
        debug: bool = False
    ):

        self.url = url
        self.cookie_key = cookie_key

        self.cache = FileCache(cache_dir="cache")
        self.cache_file = URL[url]
        self.ttl_seconds = ttl_seconds

        # self.cookies: Dict[str, dict] = {}  # {domain: {'cookie': str, 'timestamp': datetime}}
        self.browser = browser.lower()
        self._fetching = False
        self.debug = debug

    def get(self, force_refresh: bool = False):
        """
        获取 Cookie，优先使用缓存
        """
        if not force_refresh:
            cached = self.cache.get(self.cache_file)

            if cached and self._is_valid(cached):
                logger.info(f"命中缓存: {self.cache_file}")
                return cached["value"]
        #
        logger.info(f"缓存未命中或已失效，重新获取: {self.cache_file}")

        # 获取完整Cookie集合
        value = self._fetch_complete_cookies(self.url)

        if not value:
            raise Exception(f"获取 Cookie 失败: {self.cache_file}")

        self.cache.set(
            self.cache_file,
            {
                "value": value,
                "created_at": time.time()
            }
        )

        return value

    def invalidate(self):
        """
        标记 Cookie 失效，下次调用 get() 会重新获取
        """
        logger.warning(f"清除失效缓存: {self.cache_file}")
        self.cache.delete(self.cache_file)


    def _is_valid(self, cached: dict) -> bool:
        created_at = cached.get("created_at", 0)
        return time.time() - created_at < self.ttl_seconds


    def _create_driver(self):
        """创建浏览器驱动"""
        try:
            if self.browser in ['chrome', 'chromium', 'edge']:
                from selenium.webdriver.chrome.options import Options as ChromeOptions
                from selenium.webdriver.chrome.service import Service as ChromeService

                options = ChromeOptions()
                options.add_argument('--headless=new')
                options.add_argument('--disable-gpu')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--disable-blink-features=AutomationControlled')
                options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
                options.add_experimental_option("excludeSwitches", ["enable-automation"])
                options.add_experimental_option('useAutomationExtension', False)

                driver_path = self._find_chromedriver()
                if not driver_path:
                    print("❌ 未找到 ChromeDriver")
                    return None

                service = ChromeService(executable_path=driver_path)
                driver = webdriver.Chrome(service=service, options=options)

                driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                    'source': '''
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        });
                        Object.defineProperty(navigator, 'languages', {
                            get: () => ['zh-CN', 'zh', 'en-US', 'en']
                        });
                        Object.defineProperty(navigator, 'plugins', {
                            get: () => [1, 2, 3, 4, 5]
                        });
                    '''
                })
                return driver

            elif self.browser == 'firefox':
                from selenium.webdriver.firefox.options import Options as FirefoxOptions
                from selenium.webdriver.firefox.service import Service as FirefoxService

                options = FirefoxOptions()
                options.add_argument('--headless')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--no-sandbox')

                options.set_preference('dom.webdriver.enabled', False)
                options.set_preference('useAutomationExtension', False)
                options.set_preference('dom.webnotifications.enabled', False)
                options.set_preference('general.useragent.override',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0')

                driver_path = '/usr/bin/geckodriver'
                if not os.path.exists(driver_path):
                    print(f"❌ 未找到 GeckoDriver: {driver_path}")
                    return None

                service = FirefoxService(executable_path=driver_path)
                firefox_path = '/usr/bin/firefox'
                if os.path.exists(firefox_path):
                    options.binary_location = firefox_path

                driver = webdriver.Firefox(service=service, options=options)

                driver.execute_script('''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                    Object.defineProperty(navigator, 'languages', {
                        get: () => ['zh-CN', 'zh', 'en-US', 'en']
                    });
                ''')
                return driver

            else:
                print(f"❌ 不支持的浏览器: {self.browser}")
                return None

        except Exception as e:
            print(f"❌ 创建驱动失败: {type(e).__name__}: {e}")
            return None


    @staticmethod
    def _find_chromedriver() -> Optional[str]:
        possible_paths = [
            # '/usr/bin/chromedriver',
            # '/usr/local/bin/chromedriver',
            '/snap/bin/chromium',
            '/snap/bin/chromium.chromedriver',
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
        return None


    def _fetch_complete_cookies(self, url: str) -> Optional[str]:
        """获取完整Cookie集合（访问多个页面）"""
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import WebDriverException, TimeoutException

            print(f"🌐 开始获取完整Cookie集合...")
            print(f"🔧 浏览器: {self.browser}")

            self._fetching = True
            driver = None

            try:
                # 创建浏览器驱动
                driver = self._create_driver()
                if driver is None:
                    return None

                cookies = {}
                site = URL[url]
                if site == 'xueqiu':
                    cookies = self._get_xueqiu(driver, url)
                elif site == 'eastmoney':
                    cookies = self._get_eastmoney_zjlx(driver, url)
                else:
                    cookies = self._get_xueqiu(driver, url)

                # 即使超时，也尝试获取 Cookie
                cookie = cookies[self.cookie_key]
                if cookie:
                    print(f"{self.cookie_key}: {cookie}")
                    return cookie
                else:
                    print("未获取到 xq_a_token")
                    return None


            except Exception as e:
                print(f"❌ 获取失败: {type(e).__name__}: {e}")
                if self.debug:
                    import traceback
                    traceback.print_exc()
                return None
            finally:
                try:
                    if driver:
                        driver.quit()
                except:
                    pass
                self._fetching = False

        except ImportError as e:
            print(f"❌ 缺少依赖: {e}")
            return None
        except Exception as e:
            print(f"❌ 初始化失败: {type(e).__name__}: {e}")
            return None


    def _get_xueqiu(self, driver, url):

        driver.set_page_load_timeout(15)  # 页面加载最多等 15 秒

        try:
            driver.get(url)
        except Exception:
            print("页面加载超时，但 Cookie 可能已经生成了")

        """合并Cookie到字典"""
        cookies = {}
        self._merge_cookies(driver, cookies)
        driver.quit()

        return cookies

    def _get_eastmoney_zjlx(self, driver, url):

        all_cookies = {}

        # 步骤1: 访问首页
        print(f"\n📋 步骤1: 访问东方财富首页")
        driver.get("https://www.eastmoney.com/")
        time.sleep(2)
        self._close_special_popups(driver)
        self._merge_cookies(driver, all_cookies)

        # 步骤2: 访问行情中心
        print(f"\n📋 步骤2: 访问行情中心")
        driver.get("https://quote.eastmoney.com/center/gridlist.html")
        time.sleep(2)
        self._close_special_popups(driver)
        self._merge_cookies(driver, all_cookies)

        # 步骤3: 访问资金流向页面（目标页面）
        print(f"\n📋 步骤3: 访问资金流向页面")
        driver.get(url)
        time.sleep(2)
        self._close_special_popups(driver)

        # 等待数据表格加载
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".dataview .table_wrapper-table"))
            )
        except:
            pass

        self._merge_cookies(driver, all_cookies)

        # 步骤4: 模拟用户交互
        print(f"\n📋 步骤4: 模拟用户浏览行为")

        # 滚动页面
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight / 2);")
        time.sleep(2)
        self._merge_cookies(driver, all_cookies)

        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)
        self._merge_cookies(driver, all_cookies)

        # 再次滚动到底部
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        self._merge_cookies(driver, all_cookies)

        # # 模拟点击某个股票（触发EMFUND9生成）
        # try:
        #     # 点击表格中的第一个股票
        #     first_stock = WebDriverWait(driver, 5).until(
        #         EC.element_to_be_clickable((By.CSS_SELECTOR, ".table_wrapper-table tbody tr:first-child td:nth-child(2) a"))
        #     )
        #     driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", first_stock)
        #     time.sleep(1)
        #     first_stock.click()
        #     time.sleep(4)
        #     self._merge_cookies(driver, all_cookies)
        #
        #     # 切换回原窗口
        #     if len(driver.window_handles) > 1:
        #         driver.switch_to.window(driver.window_handles[0])
        # except:
        #     if self.debug:
        #         print("  [DEBUG] 无法点击股票，继续执行")

        # 步骤5: 最终等待
        print(f"\n📋 步骤5: 最终等待（确保所有Cookie生成）")
        time.sleep(3)
        self._merge_cookies(driver, all_cookies)

        # 关闭弹窗
        self._close_special_popups(driver)

        # 获取最终Cookie
        final_cookies = driver.get_cookies()
        self._merge_cookies(driver, all_cookies)

        # 构建Cookie字符串
        cookie_str = '; '.join([f"{c['name']}={c['value']}" for c in final_cookies])

        print(f"\n✅ 共获取到 {len(all_cookies)} 个唯一Cookie")
        if self.debug:
            print(f"\n📋 Cookie 详细列表:")
            for name in sorted(all_cookies.keys()):
                print(f"  - {name}: {all_cookies[name][:50]}...")

        # # 检查关键Cookie是否存在
        # key_cookies = ['EMFUND9', 'st_nvi', 'st_sn', 'wsc_checkuser_ok', 'qRecords']
        # missing = [c for c in key_cookies if c not in all_cookies]
        #
        # if missing:
        #     print(f"⚠️  缺失关键Cookie: {', '.join(missing)}")
        # else:
        #     print(f"✅ 所有关键Cookie都已获取")
        return cookie_str


    def _close_special_popups(self, driver):
        """关闭特殊结构的弹窗"""
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        try:
            # 使用JavaScript直接隐藏弹窗
            driver.execute_script("""
                // 隐藏特定结构的弹窗
                var target = document.querySelector('body > div:nth-child(27) > img:nth-child(1)');
                if(target) {
                    target.style.display = 'none';
                    console.log('隐藏了特殊弹窗');
                }

                // 隐藏其他可能的广告
                var ads = document.querySelectorAll('div[style*="z-index:9999"], div[style*="position:absolute"]');
                for(var i = 0; i < ads.length; i++) {
                    if(ads[i].offsetWidth > 100 && ads[i].offsetHeight > 100) {
                        ads[i].style.display = 'none';
                    }
                }
            """)

            # 尝试点击关闭按钮
            close_selectors = [
                (By.CSS_SELECTOR, ".close-btn"),
                (By.CSS_SELECTOR, ".close"),
                (By.CSS_SELECTOR, ".popup-close"),
                (By.XPATH, "//button[contains(text(), '关闭') or contains(text(), '×')]"),
            ]

            for selector_type, selector_value in close_selectors:
                try:
                    element = WebDriverWait(driver, 1).until(
                        EC.element_to_be_clickable((selector_type, selector_value))
                    )
                    if element.is_displayed() and element.is_enabled():
                        element.click()
                        time.sleep(0.5)
                        break
                except:
                    continue

        except Exception as e:
            if self.debug:
                print(f"  [DEBUG] ⚠ 关闭弹窗时出错: {type(e).__name__}")


    @staticmethod
    def _merge_cookies(driver, cookie_dict: Dict[str, str]):
        """合并Cookie到字典"""
        cookies = driver.get_cookies()
        if len(cookies) == 0:
            cookie_dict['dummy'] = 'dummy'
            return cookie_dict

        for cookie in cookies:
            cookie_dict[cookie['name']] = cookie['value']
        return cookie_dict