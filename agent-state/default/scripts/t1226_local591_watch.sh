#!/usr/bin/env bash
# 12-26 本機 591 解標 watchdog 的 cron 入口（正體 t1226_local591_watch.py）
exec "$HOME/Rebuild202612/hermes-egressd/.venv/bin/python" \
     "$HOME/.hermes/scripts/t1226_local591_watch.py"
