#!/bin/bash
# strata_usage_watch 經 tgwrap 投 TG Home（sysops 不持 TG token）
d="$(cd "$(dirname "$0")" && pwd)"
bash "$d/tgwrap.sh" strata_usage_watch.sh telegram:-1004465846558
