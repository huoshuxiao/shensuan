import logging.config

import yaml

from com.sun.shensuan.common import utils, consts
from com.sun.shensuan.config import config as app_config
from com.sun.shensuan.index.common import consts as index_consts

# 加载 YAML 配置文件
with open(utils.get_log_path(), 'r') as file:
    config = yaml.safe_load(file)

if app_config.get('debug'):
    config['loggers'][consts.APP_ID]['level'] = 'DEBUG'

# 配置 logging 模块
logging.config.dictConfig(config)

# 创建日志记录器
logger = logging.getLogger('{}.{}'.format(consts.APP_ID, index_consts.APP_ID))
# logger = logging.getLogger(consts.APP_ID)

def log(message: str):
    if app_config.get('debug'):
        logger.debug(message)
    else:
        logger.info(message)