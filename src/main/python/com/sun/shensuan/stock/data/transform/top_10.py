import os

import pandas as pd

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import consts
from com.sun.shensuan.stock.config import logger


async def run():
    tag = "十大股东"
    logger.log("获取 << {} >>".format(tag))
    file = consts.CSV_FILE_NAME_TOP_10
    df = pd.read_csv(os.path.join(config.get('data.raw'), file))
    print(df.head())