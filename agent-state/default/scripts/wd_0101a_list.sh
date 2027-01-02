#!/bin/bash
# cron 入口（script-only watchdog）：轉calls watchdog profile 的 0101A 列表腿看門狗
exec /home/kevin/.hermes/profiles/watchdog/scripts/wd_0101a_list.sh
