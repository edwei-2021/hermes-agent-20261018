#!/bin/bash
# cron 入口（wd_* 慣例）：新軌 runner → tgwrap（stdout 有內容才投 TG 房地產群）。
d="$(cd "$(dirname "$0")" && pwd)"
exec "$d/tgwrap.sh" t1114d_new.sh telegram:-1004465846558
