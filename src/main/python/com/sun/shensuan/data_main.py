from com.sun.shensuan.etf.data.base import Download
from com.sun.shensuan.etf.data.filter import Filter


def main():
    download = Download()
    download.base()

    _filter = Filter()
    # _filter.filter_etf_base()


if __name__ == '__main__':
    main()