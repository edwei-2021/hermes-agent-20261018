#!/bin/bash
# hermes_home_sync 經 tgwrap 投 TG Home（sysops 不持 TG token）
d="$(cd "$(dirname "$0")" && pwd)"
bash "$d/tgwrap.sh" hermes_home_sync.sh telegram:-1004465846558
