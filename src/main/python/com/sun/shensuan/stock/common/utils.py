import os

from tensorboard import default

from com.sun.shensuan.config import config
from com.sun.shensuan.stock.common import consts


def get_base_file_path(v=None) -> str:
    base_file_name = consts.CSV_FILE_NAME_BASE
    if v is None:
        return os.path.join(config.get('data.raw'), base_file_name)
    else:
        return os.path.join(config.get(f'data.{v}.raw'), base_file_name)


def get_feature_base_file_path(v=None) -> str:
    base_file_name = consts.CSV_FILE_NAME_BASE
    if v is None:
        return os.path.join(config.get('data.feature'), base_file_name)
    else:
        return os.path.join(config.get(f'data.{v}.feature'), base_file_name)