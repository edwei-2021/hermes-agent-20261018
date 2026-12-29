#!/bin/bash
# cron 進場薄殼：cron 只准叫 ~/.hermes/scripts/ 下的檔名；正典在 sysops profile。
exec bash /home/kevin/.hermes/profiles/sysops/scripts/run_cross_egress_watch.sh
