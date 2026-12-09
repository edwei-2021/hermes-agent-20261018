#!/usr/bin/env python3
# 1206A wrapper：實際腳本在 invest profile（hist/state 正典在 invest/macro），
# 此 shim 只轉傳 stdout（空＝不推播），讓 default gateway 原生投遞 TG crypto 群。
import subprocess, sys
r = subprocess.run([sys.executable, "/home/kevin/.hermes/profiles/invest/scripts/crypto_report.py"],
                   capture_output=True, text=True)
sys.stdout.write(r.stdout)
