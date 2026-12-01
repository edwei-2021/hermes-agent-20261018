# ~/.hermes/profiles/scanner/scripts/sinyi_daily.py
# scanner 委外排程：信義房屋池每日增量更新（no_agent script job，零 LLM token）
# 城市清單 = ~/Task3/data/sinyi/cities.txt；實際掃描 = ~/Task3/scripts/sinyi/run_city.sh（detached，可跑數小時）
import os
import subprocess

CITIES = os.path.expanduser('~/Task3/data/sinyi/cities.txt')
RUNNER = os.path.expanduser('~/Task3/scripts/sinyi/run_city.sh')
LOG = os.path.expanduser('~/Task3/data/sinyi/run_cron.log')
LOCK = '/tmp/sinyi_scan.lock'

cities = [c.strip() for c in open(CITIES, encoding='utf-8') if c.strip()]
if not cities:
    print('SINYI_CRON FAIL: cities.txt 空白')
    raise SystemExit(1)

if os.path.isdir(LOCK):
    # 上一輪還沒跑完（增量制，晚點自然接上），不重疊啟動
    print('SINYI_CRON skip：前一輪信義掃描仍在進行，本轮不重複啟動')
    raise SystemExit(0)

log = open(LOG, 'a', encoding='utf-8')
log.write(f'\n===== cron launch =====\n')
subprocess.Popen(
    ['bash', RUNNER, *cities],
    stdout=log, stderr=log,
    stdin=subprocess.DEVNULL, start_new_session=True,
)
print(f'SINYI_CRON launched：{" ".join(cities)}（sale+rent 增量，完成後自動寫 pool_registry，日誌 {LOG}）')
