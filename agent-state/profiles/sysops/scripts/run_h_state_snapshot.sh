#!/bin/bash
# h_state_snapshot 經 tgwrap 投 TG Home（sysops 不持 TG token）
d="$(cd "$(dirname "$0")" && pwd)"
bash "$d/tgwrap.sh" h_state_snapshot.sh telegram:-1004465846558
