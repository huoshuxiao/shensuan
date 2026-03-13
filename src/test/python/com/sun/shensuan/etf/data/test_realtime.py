"""
实时数据源实现
支持多种实时数据源：WebSocket、HTTP长轮询、券商API
"""
import asyncio
import json
import time
# import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
import aiohttp
import websockets
from abc import ABC, abstractmethod

from com.sun.shensuan.etf.config.logger import logger


# logger = logging.getLogger(__name__)


@dataclass
class RealTimeQuote:
    """实时行情数据"""
    symbol: str
    price: float
    volume: int
    timestamp: datetime
    bid_price: float = 0.0
    ask_price: float = 0.0
    bid_volume: int = 0
    ask_volume: int = 0
    high: float = 0.0
    low: float = 0.0
    open: float = 0.0
    pre_close: float = 0.0
    change: float = 0.0
    change_percent: float = 0.0
    turnover: float = 0.0
    source: str = ""

# abstract class
class RealTimeDataSource(ABC):
    """实时数据源抽象基类"""

    def __init__(self, name: str, config: Dict):
        self.name = name
        self.config = config
        self.is_connected = False
        self.subscribers: Dict[str, List[Callable]] = {}  # symbol -> callback list
        self.last_quotes: Dict[str, RealTimeQuote] = {}
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 10
        self.reconnect_delay = 5

    @abstractmethod
    async def connect(self):
        """连接数据源"""
        pass

    @abstractmethod
    async def disconnect(self):
        """断开连接"""
        pass

    @abstractmethod
    async def subscribe(self, symbols: List[str]):
        """订阅行情"""
        pass

    @abstractmethod
    async def unsubscribe(self, symbols: List[str]):
        """取消订阅"""
        pass

    def add_subscriber(self, symbol: str, callback: Callable[[RealTimeQuote], None]):
        """添加订阅者"""
        if symbol not in self.subscribers:
            self.subscribers[symbol] = []
        self.subscribers[symbol].append(callback)

    def remove_subscriber(self, symbol: str, callback: Callable):
        """移除订阅者"""
        if symbol in self.subscribers and callback in self.subscribers[symbol]:
            self.subscribers[symbol].remove(callback)

    async def _notify_subscribers(self, quote: RealTimeQuote):
        """通知所有订阅者"""
        if quote.symbol in self.subscribers:
            for callback in self.subscribers[quote.symbol]:
                try:
                    await callback(quote)
                except Exception as e:
                    logger.error(f"通知订阅者失败: {e}")


class EastMoneyWebSocketSource(RealTimeDataSource):
    """东方财富WebSocket实时数据源"""

    def __init__(self, config: Dict):
        super().__init__("eastmoney_ws", config)
        self.ws = None
        self.ping_task = None
        self.ws_url = "wss://push2.eastmoney.com/websocket"
        self.heartbeat_interval = 30  # 心跳间隔秒数

    async def connect(self):
        """连接WebSocket服务器"""
        try:
            logger.info(f"连接东方财富WebSocket: {self.ws_url}")

            # WebSocket连接
            self.ws = await websockets.connect(
                self.ws_url,
                ping_interval=20,
                ping_timeout=10,
                close_timeout=5
            )

            # 发送连接请求
            connect_msg = {
                "Action": "Query",
                "Param": {
                    "Platform": "PC",
                    "Version": "1.0",
                    "ReqParam": json.dumps({"UserId": "", "Type": 1})
                }
            }

            await self.ws.send(json.dumps(connect_msg))

            # 启动心跳任务
            self.ping_task = asyncio.create_task(self._heartbeat())

            # 启动消息接收任务
            asyncio.create_task(self._receive_messages())

            self.is_connected = True
            self.reconnect_attempts = 0
            logger.info("东方财富WebSocket连接成功")

        except Exception as e:
            logger.error(f"连接东方财富WebSocket失败: {e}")
            await self._handle_reconnect()

    async def disconnect(self):
        """断开连接"""
        if self.ping_task:
            self.ping_task.cancel()

        if self.ws:
            await self.ws.close()

        self.is_connected = False
        logger.info("东方财富WebSocket已断开")

    async def subscribe(self, symbols: List[str]):
        """订阅行情"""
        if not self.is_connected:
            logger.warning("WebSocket未连接，无法订阅")
            return

        try:
            # 东方财富的订阅格式
            for symbol in symbols:
                if symbol.startswith('5'):  # 上证ETF
                    market = "1"
                elif symbol.startswith('1'):  # 深证ETF
                    market = "0"
                else:
                    continue

                subscribe_msg = {
                    "Action": "Subscribe",
                    "Param": {
                        "Platform": "PC",
                        "Version": "1.0",
                        "ReqParam": json.dumps({
                            "UserId": "",
                            "DataType": 1,
                            "Market": market,
                            "StockCode": symbol,
                            "StockType": 8  # ETF类型
                        })
                    }
                }

                await self.ws.send(json.dumps(subscribe_msg))
                logger.info(f"订阅 {symbol} 成功")

        except Exception as e:
            logger.error(f"订阅失败: {e}")

    async def unsubscribe(self, symbols: List[str]):
        """取消订阅"""
        if not self.is_connected:
            return

        try:
            for symbol in symbols:
                unsubscribe_msg = {
                    "Action": "Unsubscribe",
                    "Param": {
                        "Platform": "PC",
                        "Version": "1.0",
                        "ReqParam": json.dumps({
                            "UserId": "",
                            "DataType": 1,
                            "StockCode": symbol
                        })
                    }
                }

                await self.ws.send(json.dumps(unsubscribe_msg))

        except Exception as e:
            logger.error(f"取消订阅失败: {e}")

    async def _receive_messages(self):
        """接收WebSocket消息"""
        try:
            async for message in self.ws:
                await self._process_message(message)

        except websockets.exceptions.ConnectionClosed:
            logger.warning("WebSocket连接已关闭")
            self.is_connected = False
            await self._handle_reconnect()
        except Exception as e:
            logger.error(f"接收消息异常: {e}")
            await self._handle_reconnect()

    async def _process_message(self, message: str):
        """处理接收到的消息"""
        try:
            data = json.loads(message)

            # 处理行情数据
            if data.get("DataType") == 1:  # 实时行情
                quote_data = data.get("Data", {})
                if quote_data:
                    await self._parse_quote_data(quote_data)

            # 处理心跳响应
            elif data.get("Action") == "Pong":
                logger.debug("收到心跳响应")

        except json.JSONDecodeError:
            logger.warning(f"无法解析消息: {message}")
        except Exception as e:
            logger.error(f"处理消息异常: {e}")

    async def _parse_quote_data(self, quote_data: Dict):
        """解析行情数据"""
        try:
            symbol = quote_data.get("StockCode")
            if not symbol:
                return

            # 解析价格数据
            price = float(quote_data.get("Price", 0))
            volume = int(quote_data.get("Volume", 0))

            quote = RealTimeQuote(
                symbol=symbol,
                price=price,
                volume=volume,
                timestamp=datetime.now(),
                bid_price=float(quote_data.get("BidPrice", 0)),
                ask_price=float(quote_data.get("AskPrice", 0)),
                bid_volume=int(quote_data.get("BidVolume", 0)),
                ask_volume=int(quote_data.get("AskVolume", 0)),
                high=float(quote_data.get("High", 0)),
                low=float(quote_data.get("Low", 0)),
                open=float(quote_data.get("Open", 0)),
                pre_close=float(quote_data.get("PreClose", 0)),
                change=float(quote_data.get("Change", 0)),
                change_percent=float(quote_data.get("ChangePercent", 0)),
                turnover=float(quote_data.get("Turnover", 0)),
                source=self.name
            )

            # 更新最新报价
            self.last_quotes[symbol] = quote

            # 通知订阅者
            await self._notify_subscribers(quote)

            # 记录日志
            logger.debug(f"实时行情: {symbol} {price:.3f} 成交量: {volume}")

        except Exception as e:
            logger.error(f"解析行情数据异常: {e}")

    async def _heartbeat(self):
        """发送心跳"""
        try:
            while self.is_connected:
                await asyncio.sleep(self.heartbeat_interval)

                if self.is_connected and self.ws:
                    heartbeat_msg = {
                        "Action": "Ping",
                        "Param": {
                            "Platform": "PC",
                            "Version": "1.0",
                            "ReqParam": "{}"
                        }
                    }

                    await self.ws.send(json.dumps(heartbeat_msg))

        except asyncio.CancelledError:
            logger.info("心跳任务已取消")
        except Exception as e:
            logger.error(f"发送心跳失败: {e}")

    async def _handle_reconnect(self):
        """处理重连"""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            logger.error("达到最大重连次数，停止重连")
            return

        self.reconnect_attempts += 1
        delay = self.reconnect_delay * (2 ** (self.reconnect_attempts - 1))  # 指数退避

        logger.info(f"{delay}秒后尝试重连 (第{self.reconnect_attempts}次)...")
        await asyncio.sleep(delay)

        try:
            await self.connect()
        except Exception as e:
            logger.error(f"重连失败: {e}")


# class TushareHTTPRealTimeSource(RealTimeDataSource):
#     """Tushare HTTP实时数据源"""
#
#     def __init__(self, config: Dict):
#         super().__init__("tushare_http", config)
#         self.session = None
#         self.base_url = "http://api.tushare.pro"
#         self.token = config.get("tushare_token", "")
#         self.polling_tasks = {}
#
#     async def connect(self):
#         """连接Tushare API"""
#         self.session = aiohttp.ClientSession(
#             timeout=aiohttp.ClientTimeout(total=10)
#         )
#         self.is_connected = True
#         logger.info("Tushare HTTP连接已建立")
#
#     async def disconnect(self):
#         """断开连接"""
#         if self.session:
#             await self.session.close()
#
#         # 停止所有轮询任务
#         for task in self.polling_tasks.values():
#             task.cancel()
#         self.polling_tasks.clear()
#
#         self.is_connected = False
#         logger.info("Tushare HTTP连接已断开")
#
#     async def subscribe(self, symbols: List[str]):
#         """订阅行情（HTTP轮询）"""
#         for symbol in symbols:
#             if symbol not in self.polling_tasks:
#                 # 为每个标的创建独立的轮询任务
#                 task = asyncio.create_task(self._poll_symbol(symbol))
#                 self.polling_tasks[symbol] = task
#                 logger.info(f"开始轮询 {symbol}")
#
#     async def unsubscribe(self, symbols: List[str]):
#         """取消订阅"""
#         for symbol in symbols:
#             if symbol in self.polling_tasks:
#                 self.polling_tasks[symbol].cancel()
#                 del self.polling_tasks[symbol]
#                 logger.info(f"停止轮询 {symbol}")
#
#     async def _poll_symbol(self, symbol: str):
#         """轮询单个标的"""
#         polling_interval = 3  # 3秒轮询一次
#
#         while True:
#             try:
#                 if not self.is_connected:
#                     await asyncio.sleep(polling_interval)
#                     continue
#
#                 # 获取实时行情
#                 quote = await self._fetch_real_time_quote(symbol)
#                 if quote:
#                     self.last_quotes[symbol] = quote
#                     await self._notify_subscribers(quote)
#
#                 await asyncio.sleep(polling_interval)
#
#             except asyncio.CancelledError:
#                 logger.info(f"轮询任务 {symbol} 已取消")
#                 break
#             except Exception as e:
#                 logger.error(f"轮询 {symbol} 异常: {e}")
#                 await asyncio.sleep(polling_interval * 2)  # 异常时加倍间隔
#
#     async def _fetch_real_time_quote(self, symbol: str) -> Optional[RealTimeQuote]:
#         """获取实时行情"""
#         try:
#             # Tushare API调用
#             params = {
#                 "api_name": "realtime_quote",
#                 "token": self.token,
#                 "params": {
#                     "ts_code": self._format_symbol(symbol),
#                     "fields": "ts_code,open,high,low,price,pre_close,change,pct_chg,vol,amount"
#                 }
#             }
#
#             async with self.session.post(self.base_url, json=params) as response:
#                 if response.status == 200:
#                     data = await response.json()
#
#                     if data.get("code") == 0:
#                         items = data.get("data", {}).get("items", [])
#                         if items:
#                             item = items[0]
#
#                             quote = RealTimeQuote(
#                                 symbol=symbol,
#                                 price=float(item[4]),  # price
#                                 volume=int(item[8]),  # vol
#                                 timestamp=datetime.now(),
#                                 high=float(item[2]),  # high
#                                 low=float(item[3]),  # low
#                                 open=float(item[1]),  # open
#                                 pre_close=float(item[5]),  # pre_close
#                                 change=float(item[6]),  # change
#                                 change_percent=float(item[7]),  # pct_chg
#                                 turnover=float(item[9]),  # amount
#                                 source=self.name
#                             )
#
#                             return quote
#
#             return None
#
#         except Exception as e:
#             logger.error(f"获取 {symbol} 行情失败: {e}")
#             return None
#
#     def _format_symbol(self, symbol: str) -> str:
#         """格式化代码为Tushare格式"""
#         if symbol.startswith('5'):  # 上证
#             return f"{symbol}.SH"
#         elif symbol.startswith('1'):  # 深证
#             return f"{symbol}.SZ"
#         else:
#             return f"{symbol}.SH"


# class BrokerRealTimeSource(RealTimeDataSource):
#     """券商实时数据源（模拟）"""
#
#     def __init__(self, config: Dict, broker_type: str = "ctp"):
#         super().__init__(f"broker_{broker_type}", config)
#         self.broker_type = broker_type
#         self.quote_handlers = {}
#         self.order_handlers = {}
#
#         # 不同券商的配置
#         self.broker_configs = {
#             "ctp": {
#                 "md_address": "tcp://180.168.146.187:10131",
#                 "td_address": "tcp://180.168.146.187:10130",
#                 "broker_id": "9999",
#                 "user_id": "",
#                 "password": "",
#                 "auth_code": "",
#                 "app_id": ""
#             },
#             "xtp": {
#                 "server_ip": "120.27.164.69",
#                 "server_port": 6002,
#                 "user_id": "",
#                 "password": "",
#                 "client_id": 1
#             }
#         }
#
#     async def connect(self):
#         """连接券商API"""
#         try:
#             logger.info(f"连接{self.broker_type.upper()}券商API...")
#
#             # 这里根据券商类型调用相应的API
#             if self.broker_type == "ctp":
#                 await self._connect_ctp()
#             elif self.broker_type == "xtp":
#                 await self._connect_xtp()
#             else:
#                 logger.error(f"不支持的券商类型: {self.broker_type}")
#                 return
#
#             self.is_connected = True
#             logger.info(f"{self.broker_type.upper()}券商连接成功")
#
#         except Exception as e:
#             logger.error(f"连接券商API失败: {e}")
#             self.is_connected = False
#
#     async def disconnect(self):
#         """断开连接"""
#         self.is_connected = False
#         logger.info(f"{self.broker_type.upper()}券商已断开")
#
#     async def subscribe(self, symbols: List[str]):
#         """订阅行情"""
#         if not self.is_connected:
#             logger.warning("券商未连接，无法订阅")
#             return
#
#         logger.info(f"订阅{self.broker_type.upper()}行情: {symbols}")
#
#         # 模拟订阅成功
#         for symbol in symbols:
#             # 启动模拟行情推送
#             task = asyncio.create_task(self._simulate_quote_stream(symbol))
#             self.quote_handlers[symbol] = task
#
#     async def unsubscribe(self, symbols: List[str]):
#         """取消订阅"""
#         for symbol in symbols:
#             if symbol in self.quote_handlers:
#                 self.quote_handlers[symbol].cancel()
#                 del self.quote_handlers[symbol]
#
#     async def _connect_ctp(self):
#         """连接CTP接口"""
#         # CTP接口通常使用C++，这里用Python模拟
#         # 实际项目中应该使用pyctp或vnpy等封装
#         logger.info("模拟连接CTP接口...")
#         await asyncio.sleep(1)
#
#     async def _connect_xtp(self):
#         """连接XTP接口"""
#         logger.info("模拟连接XTP接口...")
#         await asyncio.sleep(1)
#
#     async def _simulate_quote_stream(self, symbol: str):
#         """模拟行情推送"""
#         try:
#             base_price = 3.5  # 基础价格
#             volatility = 0.01  # 波动率
#
#             while True:
#                 if not self.is_connected:
#                     break
#
#                 # 生成随机价格波动
#                 import random
#                 price_change = (random.random() - 0.5) * 2 * volatility
#                 volume = random.randint(1000, 10000)
#
#                 quote = RealTimeQuote(
#                     symbol=symbol,
#                     price=base_price + price_change,
#                     volume=volume,
#                     timestamp=datetime.now(),
#                     bid_price=base_price + price_change - 0.001,
#                     ask_price=base_price + price_change + 0.001,
#                     bid_volume=random.randint(500, 5000),
#                     ask_volume=random.randint(500, 5000),
#                     high=base_price + 0.02,
#                     low=base_price - 0.02,
#                     open=base_price,
#                     pre_close=base_price,
#                     change=price_change,
#                     change_percent=(price_change / base_price) * 100,
#                     turnover=volume * (base_price + price_change),
#                     source=self.name
#                 )
#
#                 self.last_quotes[symbol] = quote
#                 await self._notify_subscribers(quote)
#
#                 # 每500毫秒推送一次
#                 await asyncio.sleep(0.5)
#
#         except asyncio.CancelledError:
#             logger.info(f"模拟行情推送 {symbol} 已停止")
#         except Exception as e:
#             logger.error(f"模拟行情推送异常: {e}")


class RealTimeDataManager:
    """实时数据管理器 - 统一管理所有实时数据源"""

    def __init__(self, config: Dict):
        self.config = config
        self.data_sources: Dict[str, RealTimeDataSource] = {}
        self.active_source: Optional[RealTimeDataSource] = None
        self.quote_cache: Dict[str, RealTimeQuote] = {}
        self.quote_history: Dict[str, List[RealTimeQuote]] = {}
        self.max_history_size = 1000
        self.subscribers: Dict[str, List[Callable]] = {}

        # 初始化数据源
        self._init_data_sources()

    def _init_data_sources(self):
        """初始化数据源"""
        # 根据配置创建数据源
        source_configs = self.config.get("real_time_sources", {})

        for source_name, source_config in source_configs.items():
            if source_name == "eastmoney_websocket":
                source = EastMoneyWebSocketSource(source_config)
            # elif source_name == "tushare_http":
            #     source = TushareHTTPRealTimeSource(source_config)
            # elif source_name.startswith("broker_"):
            #     broker_type = source_name.split("_")[1]
            #     source = BrokerRealTimeSource(source_config, broker_type)
            else:
                logger.warning(f"未知的实时数据源: {source_name}")
                continue

            self.data_sources[source_name] = source
            logger.info(f"初始化实时数据源: {source_name}")

    async def start(self, preferred_source: str = None):
        """启动实时数据管理器"""
        try:
            # 按优先级尝试连接数据源
            source_order = [
                "broker_ctp",  # 券商API优先级最高
                "broker_xtp",
                "eastmoney_websocket",  # WebSocket次之
                "tushare_http"  # HTTP轮询最后
            ]

            if preferred_source and preferred_source in self.data_sources:
                source_order.insert(0, preferred_source)

            for source_name in source_order:
                if source_name in self.data_sources:
                    source = self.data_sources[source_name]
                    logger.info(f"尝试连接数据源: {source_name}")

                    try:
                        await source.connect()
                        if source.is_connected:
                            self.active_source = source
                            logger.info(f"激活数据源: {source_name}")
                            break
                        else:
                            logger.warning(f"数据源 {source_name} 连接失败")
                    except Exception as e:
                        logger.error(f"连接数据源 {source_name} 异常: {e}")

            if not self.active_source:
                logger.error("所有实时数据源连接失败")
                return False

            # 订阅默认ETF
            default_symbols = ['510300', '510500', '159915']
            await self.subscribe(default_symbols)

            logger.info("实时数据管理器启动成功")
            return True

        except Exception as e:
            logger.error(f"启动实时数据管理器失败: {e}")
            return False

    async def stop(self):
        """停止实时数据管理器"""
        if self.active_source:
            await self.active_source.disconnect()
            self.active_source = None

        # 停止所有数据源
        for source in self.data_sources.values():
            try:
                await source.disconnect()
            except Exception as e:
                logger.error(f"停止数据源失败: {e}")

        logger.info("实时数据管理器已停止")

    async def subscribe(self, symbols: List[str]):
        """订阅实时行情"""
        if not self.active_source:
            logger.warning("无活动的数据源，无法订阅")
            return

        try:
            await self.active_source.subscribe(symbols)

            # 为每个标的添加默认的存储回调
            for symbol in symbols:
                self.active_source.add_subscriber(
                    symbol,
                    self._handle_quote_update
                )

            logger.info(f"订阅实时行情: {symbols}")

        except Exception as e:
            logger.error(f"订阅失败: {e}")

    async def unsubscribe(self, symbols: List[str]):
        """取消订阅"""
        if self.active_source:
            await self.active_source.unsubscribe(symbols)
            logger.info(f"取消订阅: {symbols}")

    def add_quote_callback(self, symbol: str, callback: Callable[[RealTimeQuote], None]):
        """添加行情回调"""
        if symbol not in self.subscribers:
            self.subscribers[symbol] = []
        self.subscribers[symbol].append(callback)

        # 如果有缓存的最新报价，立即通知
        if symbol in self.quote_cache:
            asyncio.create_task(callback(self.quote_cache[symbol]))

    def remove_quote_callback(self, symbol: str, callback: Callable):
        """移除行情回调"""
        if symbol in self.subscribers and callback in self.subscribers[symbol]:
            self.subscribers[symbol].remove(callback)

    async def _handle_quote_update(self, quote: RealTimeQuote):
        """处理行情更新"""
        try:
            # 更新缓存
            self.quote_cache[quote.symbol] = quote

            # 更新历史记录
            if quote.symbol not in self.quote_history:
                self.quote_history[quote.symbol] = []

            self.quote_history[quote.symbol].append(quote)

            # 限制历史记录大小
            if len(self.quote_history[quote.symbol]) > self.max_history_size:
                self.quote_history[quote.symbol] = self.quote_history[quote.symbol][-self.max_history_size:]

            # 通知订阅者
            if quote.symbol in self.subscribers:
                for callback in self.subscribers[quote.symbol]:
                    try:
                        await callback(quote)
                    except Exception as e:
                        logger.error(f"通知回调失败: {e}")

            # 记录重要价格变动
            if len(self.quote_history[quote.symbol]) > 1:
                prev_quote = self.quote_history[quote.symbol][-2]
                change_percent = abs((quote.price - prev_quote.price) / prev_quote.price * 100)

                if change_percent > 1.0:  # 价格变动超过1%
                    logger.info(
                        f"显著价格变动: {quote.symbol} {prev_quote.price:.3f} -> {quote.price:.3f} ({change_percent:.2f}%)")

        except Exception as e:
            logger.error(f"处理行情更新异常: {e}")

    async def get_current_quote(self, symbol: str) -> Optional[RealTimeQuote]:
        """获取当前行情"""
        return self.quote_cache.get(symbol)

    def get_quote_history(self, symbol: str, limit: int = 100) -> List[RealTimeQuote]:
        """获取历史行情"""
        if symbol in self.quote_history:
            return self.quote_history[symbol][-limit:]
        return []

    async def switch_source(self, source_name: str) -> bool:
        """切换数据源"""
        if source_name not in self.data_sources:
            logger.error(f"数据源不存在: {source_name}")
            return False

        # 断开当前连接
        if self.active_source:
            await self.active_source.disconnect()

        # 连接新数据源
        new_source = self.data_sources[source_name]
        await new_source.connect()

        if new_source.is_connected:
            self.active_source = new_source

            # 重新订阅
            if self.quote_cache:
                symbols = list(self.quote_cache.keys())
                await self.subscribe(symbols)

            logger.info(f"已切换到数据源: {source_name}")
            return True

        return False

    def get_source_status(self) -> Dict:
        """获取数据源状态"""
        status = {}

        for name, source in self.data_sources.items():
            status[name] = {
                "connected": source.is_connected,
                "last_quotes_count": len(source.last_quotes),
                "reconnect_attempts": getattr(source, 'reconnect_attempts', 0),
                "subscribers_count": sum(len(callbacks) for callbacks in source.subscribers.values())
            }

        return status


# 使用示例
async def example_usage():
    """使用示例"""
    config = {
        "real_time_sources": {
            "eastmoney_websocket": {
                "heartbeat_interval": 30
            },
            # "tushare_http": {
            #     "tushare_token": "your_token_here",
            #     "polling_interval": 3
            # },
            # "broker_ctp": {
            #     "md_address": "tcp://180.168.146.187:10131",
            #     "broker_id": "9999"
            # }
        }
    }

    # 创建管理器
    manager = RealTimeDataManager(config)

    # 定义回调函数
    async def quote_callback(quote: RealTimeQuote):
        print(f"收到行情: {quote.symbol} 价格: {quote.price} 时间: {quote.timestamp}")

    # 添加回调
    manager.add_quote_callback("159103", quote_callback)

    # 启动管理器
    if await manager.start("eastmoney_websocket"):
        # 订阅ETF
        await manager.subscribe(["159103", "161226"])

        # 运行一段时间
        await asyncio.sleep(30)

        # 获取状态
        status = manager.get_source_status()
        print(f"数据源状态: {status}")

        # 停止
        await manager.stop()


def test_001():
    asyncio.run(example_usage())