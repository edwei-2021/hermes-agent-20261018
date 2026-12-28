#!/usr/bin/env bash
# runlog.sh — Hermes 執行賬：每次任務/掃描/報告的起止都記一筆，可追溯「誰、何時、做了什麼」
# 用法: runlog.sh <任務名> <start|end|note> [備註/產出檔]
# 記錄檔: ~/.hermes/data/runlog.jsonl
LOG=~/.hermes/data/runlog.jsonl
mkdir -p ~/.hermes/data
task="${1:?usage: runlog.sh task phase [note]}"
phase="${2:?usage: runlog.sh task phase [note]}"
note="${3:-}"
session="${HERMES_SESSION_KEY:-${BH_AGENT_SESSION_ID:-manual}}"
ts=$(date -Iseconds)
python3 - "$LOG" "$ts" "$task" "$phase" "$note" "$session" "$$" <<'EOF'
import json, sys
log, ts, task, phase, note, session, pid = sys.argv[1:8]
with open(log, 'a') as f:
    f.write(json.dumps({'ts': ts, 'task': task, 'phase': phase,
                        'note': note, 'by': session, 'pid': int(pid)}, ensure_ascii=False) + '\n')
EOF
echo "logged: $task $phase"
