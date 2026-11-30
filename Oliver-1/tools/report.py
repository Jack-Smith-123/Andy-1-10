"""OLIVER-REPORT-CLI v1: тот же отчёт, что кнопка в ДАННЫХ.
Запуск: ./venv/bin/python tools/report.py [--quiet] [--quick]
  --quiet  не печатать тело, только итог и путь
  --quick  не запускать реплей и разбор сессии (быстро)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import report


def main():
    args = sys.argv[1:]
    txt = report.build(quick="--quick" in args)
    path = report.save(txt)
    if "--quiet" not in args:
        print(txt)
    print("отчёт: %d символов, %d строк" % (len(txt), txt.count("\n")))
    print("файл:  %s" % path)
    print("копия: %s" % os.path.join(report.ROOT, "logs", "report", "last.txt"))


if __name__ == "__main__":
    main()
