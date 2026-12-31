#!/usr/bin/env bash
# v25 上行通道離線實測：non-fast-forward 場景必須自動 rebase 後 push 成功
# （12-29/12-30 兩輪 push 全斷的回歸測）。本機 git 跑，不碰網路。
set -euo pipefail
SRC="$HOME/Task1222A/scripts/mobile"
T="$(mktemp -d "${TMPDIR:-/tmp}/v25push.XXXX")"
trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL: $1"; exit 1; }

# 1) origin＝本地 bare；B＝本機側（下 cmd commit 抢 tip）；A＝手機側
git init -q --bare "$T/origin.git"
git -C "$T/origin.git" symbolic-ref HEAD refs/heads/main
git clone -q "$T/origin.git" "$T/B" 2>/dev/null
git clone -q "$T/origin.git" "$T/A" 2>/dev/null
for w in A B; do git -C "$T/$w" -c user.name=t -c user.email=t@l commit -q --allow-empty -m init; git -C "$T/$w" push -q origin HEAD:main; done

# 2) B 先推一個 cmd commit（重現本機 cmd push 搶先）
mkdir -p "$T/B/cmd"; echo "mode=run" > "$T/B/cmd/cmd.txt"
git -C "$T/B" add cmd && git -C "$T/B" -c user.name=t -c user.email=t@l commit -q -m "cmd: run"
git -C "$T/B" push -q origin HEAD:main

# 3) A＝手機環境：HOME 假、token 檔、D 目錄带 git_common.sh
export HOME="$T/home"; mkdir -p "$HOME/.phone591/state" "$T/D/out"
echo dummytoken > "$HOME/.phone591/git_token"; chmod 600 "$HOME/.phone591/git_token"
cp "$SRC/push_drop.sh" "$SRC/git_common.sh" "$T/D/"
mv "$T/A" "$HOME/.phone591/drop"
# 手機本轮交件檔＋髒 status（重現 push 前工作區已髒）
echo zzz > "$T/D/out/payload.jsonl.gz"
echo "$T/D/out/payload.jsonl.gz" > "$T/D/out/last_gz.txt"
mkdir -p "$HOME/.phone591/drop/status"
echo '{"stale":1}' > "$HOME/.phone591/drop/status/status.json"
echo '{"pages":1}' >> "$HOME/.phone591/state/usage.jsonl"
mkdir -p "$HOME/.phone591/drop/usage"   # 真機常态：usage 目錄已存在（status 心跳髒檔）
echo '{"stale":1}' > "$HOME/.phone591/drop/usage/usage-phone-a.jsonl"

# 4) 跑 push_drop.sh（GGIT 對本地 origin 無憑證也通）
OUT="$(cd "$T/D" && PHONE591_STATE="$HOME/.phone591/state" PHONE591_DEVICE=phone-a bash push_drop.sh 2>&1)" || fail "push_drop 非零退出：$OUT"
echo "$OUT" | grep -q "上行完成" || fail "沒宣稱上行完成：$OUT"

# 5) 遠端驗證：交件檔＋髒檔場景都上了
git clone -q "$T/origin.git" "$T/C" 2>/dev/null
ls "$T/C"/drop/payload.jsonl.gz >/dev/null 2>&1 || fail "遠端沒有交件檔"
git -C "$T/C" log --oneline | grep -q "cmd: run" || fail "cmd commit 被弄丟（rebase 沒保留 remote）"

# 6) 冪等：再跑一次＝不炸，且远端 HEAD＝本地（status 心跳本輪有新 ts 屬設計內）
OUT2="$(cd "$T/D" && PHONE591_STATE="$HOME/.phone591/state" PHONE591_DEVICE=phone-a bash push_drop.sh 2>&1)" || fail "冪等輪非零：$OUT2"
echo "$OUT2" | grep -qE "無新檔|上行完成" || fail "冪等輪訊息不對：$OUT2"

# 7) 新裝首輪變體：usage 目錄不存在＋遠端又被搶先 → 仍要成功（pathspec 潛藏坑回歸）
echo zzz2 > "$T/D/out/payload2.jsonl.gz"
echo "$T/D/out/payload2.jsonl.gz" > "$T/D/out/last_gz.txt"
rm -rf "$HOME/.phone591/drop/usage"
git -C "$T/B" pull --rebase -q origin main
git -C "$T/B" -c user.name=t -c user.email=t@l commit -q --allow-empty -m "cmd: 又搶先"
git -C "$T/B" push -q origin HEAD:main
OUT3="$(cd "$T/D" && PHONE591_STATE="$HOME/.phone591/state" PHONE591_DEVICE=phone-a bash push_drop.sh 2>&1)" || fail "無usage輪非零：$OUT3"
echo "$OUT3" | grep -q "上行完成" || fail "無usage輪沒完成：$OUT3"
git -C "$T/B" fetch -q origin && git -C "$T/B" show origin/main:drop/payload2.jsonl.gz >/dev/null || fail "payload2 沒上傳"
echo PASS "v25 push non-ff 自動 rebase＋補送＋冪等＋無usage變體 全過"
