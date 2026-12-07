#!/bin/bash
# h_backup_reminder 經 tgwrap 投 TG Home（sysops 不持 TG token）
d="$(cd "$(dirname "$0")" && pwd)"
bash "$d/tgwrap.sh" h_backup_reminder.sh telegram:-1004465846558
