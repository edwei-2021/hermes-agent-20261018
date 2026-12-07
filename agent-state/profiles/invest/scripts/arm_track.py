#!/usr/bin/env python3
# 武裝盤中追蹤器：把 macro/track_until.txt 寫成「今天 13:35（台北）」→ 當日 9:00 起生效、收盤靜音。
# 由一次性 cron 於工作日 08:30 執行（no_agent，stdout 空＝不推播）。
import datetime, os

HOME = os.path.expanduser("~/.hermes/profiles/invest")
CST = datetime.timezone(datetime.timedelta(hours=8))
now = datetime.datetime.now(CST)
until = now.replace(hour=13, minute=35, second=0, microsecond=0)
with open(os.path.join(HOME, "macro", "track_until.txt"), "w") as f:
    f.write(until.isoformat() + "\n")
# stdout 空，不推播
