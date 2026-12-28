#!/bin/bash
# cron 入口（thin wrapper）：新軌每日蒐集 P7 第二批。正體在
# ~/Rebuild202612/hermes-realestate-core/scripts/cron_daily.sh（L0 領證控速）。
exec bash "$HOME/Rebuild202612/hermes-realestate-core/scripts/cron_daily.sh"
