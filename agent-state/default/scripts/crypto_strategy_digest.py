#!/usr/bin/env python3
# cron script shim：以 python 執行正典日報（原為 bash 誤存 .py，12-13 起編譯失敗，H 修復）
import os
import sys

os.execv("/usr/bin/python3",
         ["/usr/bin/python3", "/home/kevin/CryptoResearch/strategy/daily_digest.py"] + sys.argv[1:])
