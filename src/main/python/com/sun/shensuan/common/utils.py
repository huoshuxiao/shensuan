import csv
import datetime
import os
import random
import time
from pathlib import Path

import pandas
import pandas as pd

from com.sun.shensuan.common import consts


def __root__():
    """获取项目根目录"""
    return Path(__file__).resolve().parents[7]  # 调整数字以匹配你的目录层级


def __get_config_path__():
    return __root__() / consts.CONFIG_PATH


def get_data_path():
    return __root__() / consts.DATA_PATH


def get_log_path():
    return __get_config_path__() / consts.LOG_FILE_PATH


def get_app_path():
    return __get_config_path__() / consts.APP_FILE_PATH


def read_csv(file_path):
    file = r'{}.csv'.format(file_path)
    return pandas.read_csv(file)


def write_csv(file_path, fields, body):
    # name of csv file
    file = r'{}.csv'.format(file_path)

    with open(file, 'w', encoding="utf-8", newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fields)
        writer.writeheader()
        writer.writerows(body)


def append_csv(file_path, body):
    # name of csv file
    file = r'{}.csv'.format(file_path)

    with open(file, 'a', encoding="utf-8", newline='') as csvfile:
        writer = csv.writer(csvfile)
        # 写入新数据行
        writer.writerow(body)


def write_excel(file_path, sheet_name, df):
    file = r'{}.xlsx'.format(file_path)
    if not os.path.exists(file):
        df.to_excel(file, header=False, index=False, sheet_name=sheet_name)

    with pd.ExcelWriter(file, mode='a', if_sheet_exists='replace', engine='openpyxl') as writer:
        df.to_excel(writer, header=False, index=False, sheet_name=sheet_name)


def remove_excel(file_path):
    file = r'{}.xlsx'.format(file_path)
    if os.path.exists(file):
        os.remove(file)

# 取 txt 最后一行。大文件（推荐，内存友好）
def get_last_line(file_path, encoding="utf-8") -> str | None:
    if not os.path.isfile(file_path):
        return None

    last_line = ""
    with open(file_path, "r", encoding=encoding) as f:
        for line in f:
            last_line = line
    return last_line.strip()

# 2026-03-06
def today():
    return datetime.date.today()

# 20260306
def today_8():
    return datetime.date.today().strftime(consts.FORMAT_DATE)


def year():
    return today().year


def is_work_day(target_day):
    _year = target_day.year
    _month = target_day.month
    _day = target_day.day
    date = datetime.date(_year, _month, _day)

    if date.weekday() == 5 or date.weekday() == 6:
        return False
    return True


def randoms(scope, count) -> list[int]:
    return random.sample(range(1, scope + 1), count)


# return string randoms
def randoms_s(scope, count) -> list[str]:
    r = randoms(scope, count)
    result = []
    for i in r:
        if i < 10:
            result.append(str(i).zfill(2))
        else:
            result.append(str(i))

    return result


def sleep():
    time.sleep(random.uniform(1.0, 3.0) / 2)


# def execute(func, **kwargs):
#     """
#     一个通用的重试执行函数。
#     它接受一个函数和其参数，然后执行该函数，并由 tenacity 处理重试逻辑。
#     """
#     return func(**kwargs)

# def sleep(random_count):
#     time.sleep(random.uniform(3.0, 8.0))
#     # random_count = random_count + 1
#     # if random_count == 50:
#     #     time.sleep(random.uniform(10.0, 20.0))
#     #     random_count = 0
#     return random_count