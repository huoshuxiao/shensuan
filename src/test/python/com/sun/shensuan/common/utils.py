import os

from selenium import webdriver


def test_xueqiu_token_001():
    url='https://xueqiu.com/snowman/S/SZ000001/detail#/SDGD'

    driver = _create_driver()
    driver.set_page_load_timeout(15)  # 页面加载最多等 15 秒

    try:
        driver.get(url)
    except Exception:
        print("页面加载超时，但 Cookie 可能已经生成了")

    # 即使超时，也尝试获取 Cookie
    cookie = driver.get_cookie('xq_a_token')
    if cookie:
        print(f"xq_a_token: {cookie['value']}")
    else:
        print("未获取到 xq_a_token")

    driver.quit()

def _create_driver():
    """创建浏览器驱动"""
    try:
        # if self.browser in ['chrome', 'chromium', 'edge']:
        #     from selenium.webdriver.chrome.options import Options as ChromeOptions
        #     from selenium.webdriver.chrome.service import Service as ChromeService
        #
        #     options = ChromeOptions()
        #     options.add_argument('--headless=new')
        #     options.add_argument('--disable-gpu')
        #     options.add_argument('--no-sandbox')
        #     options.add_argument('--disable-dev-shm-usage')
        #     options.add_argument('--window-size=1920,1080')
        #     options.add_argument('--disable-blink-features=AutomationControlled')
        #     options.add_argument(
        #         '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')
        #     options.add_experimental_option("excludeSwitches", ["enable-automation"])
        #     options.add_experimental_option('useAutomationExtension', False)
        #
        #     driver_path = self._find_chromedriver()
        #     if not driver_path:
        #         print("❌ 未找到 ChromeDriver")
        #         return None
        #
        #     service = ChromeService(executable_path=driver_path)
        #     driver = webdriver.Chrome(service=service, options=options)
        #
        #     driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
        #         'source': '''
        #              Object.defineProperty(navigator, 'webdriver', {
        #                  get: () => undefined
        #              });
        #              Object.defineProperty(navigator, 'languages', {
        #                  get: () => ['zh-CN', 'zh', 'en-US', 'en']
        #              });
        #              Object.defineProperty(navigator, 'plugins', {
        #                  get: () => [1, 2, 3, 4, 5]
        #              });
        #          '''
        #     })
        #     return driver

        # elif self.browser == 'firefox':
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

        # else:
        #     print(f"❌ 不支持的浏览器: {self.browser}")
        #     return None

    except Exception as e:
        print(f"❌ 创建驱动失败: {type(e).__name__}: {e}")
        return None
