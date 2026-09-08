# cache.py
import os
import json
import logging

from com.sun.shensuan.common import utils

logger = logging.getLogger(__name__)


class FileCache:
    """基于本地文件的缓存"""

    def __init__(self, cache_dir="cache"):
        self.cache_dir = cache_dir
        os.makedirs(self.cache_dir, exist_ok=True)

    def _path(self, key: str) -> str:
        return os.path.join(utils.get_data_path(), self.cache_dir, f"{key}.json")

    def get(self, key: str):
        path = self._path(key)

        if not os.path.exists(path):
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"读取缓存失败 key={key}, error={e}")
            return None

    def set(self, key: str, value):
        path = self._path(key)

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(value, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"写入缓存失败 key={key}, error={e}")

    def delete(self, key: str):
        path = self._path(key)

        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception as e:
                logger.error(f"删除缓存失败 key={key}, error={e}")