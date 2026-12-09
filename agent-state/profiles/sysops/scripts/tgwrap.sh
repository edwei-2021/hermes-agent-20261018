#!/bin/bash
# tgwrap.sh — 衛星 profile 投递正解（11-23，TG token 去重後）：
# cron 改 deliver=local；本包裝器執行同目錄-watch腳本，stdout 有內容才經 default bot 的
# `hermes send` 發 TG（憑證固定在 default home，衛星 profile 不持任何 TG token）。
# 用法: tgwrap.sh <script.py|script.sh> <TG目標>
d="$(cd "$(dirname "$0")" && pwd)"
export HERMES_HOME=/home/kevin/.hermes
script="$d/$1"; target="${2:-telegram:6492216968}"  # 12-09 修：sysops 預設投 TG Home DM（舊預設誤為房地產群）
case "$script" in *.py) runner=(python3 "$script");; *) runner=("$script");; esac
out=$("${runner[@]}" 2>/tmp/tgwrap_err.$$); rc=$?
[ -s /tmp/tgwrap_err.$$ ] && cat /tmp/tgwrap_err.$$ >&2
rm -f /tmp/tgwrap_err.$$
sent=no
if [ -n "$out" ]; then
  if printf '%s' "$out" | hermes send -t "$target" >/dev/null; then sent=yes; else sent=FAILED; fi
fi
echo "[tgwrap] $(basename "$script") rc=$rc stdout_bytes=${#out} sent=$sent"
[ $rc -eq 0 ] || exit $rc
