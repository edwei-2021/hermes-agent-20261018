#!/usr/bin/env bash
# FloatIP1 重撥（Ed 12-28）。用戶名∕密碼由純值檔讀入，腳本∕命令∕日誌一律不出現明文。
# 憑證檔 ~/.hermes/secrets/rasdial_floatip1.cred：第 1 行用戶名、第 2 行密碼（純值、無 KEY=）。
# 教訓：遮罩層只改寫含 `=` 的行→純值 positional 不被改寫；驗證只用 len/sha。
set -euo pipefail
CRED="${CRED:-$HOME/.hermes/secrets/rasdial_floatip1.cred}"
PHONEBOOK="${PHONEBOOK:-FloatIP1}"
# systemd unit 環境 PATH 不含 Windows 路徑→rasdial.exe 尋不到（12-28 教訓：20 連敗非密碼問題）
RASDIAL="${RASDIAL:-$(command -v rasdial.exe 2>/dev/null || echo /mnt/c/Windows/System32/rasdial.exe)}"

[[ -f "$CRED" ]] || { echo "憑證檔不存在：$CRED"; exit 2; }
# 只驗格式，不印值：placeholder 未填 → 擋
mapfile -t _c < "$CRED"
USER="${_c[0]:-}"; PASS="${_c[1]:-}"
if [[ -z "$USER" || -z "$PASS" || "$USER" == USERNAME_HERE || "$PASS" == PASSWORD_HERE ]]; then
  echo "憑證未填好（需第 1 行用戶名、第 2 行密碼）：$CRED"; exit 2
fi

# 探 IP 用 Chrome 完整頭（Ed 12-28 升格鐵令：外連禁省略 Chrome 都有的 header）
probe_ip() {
  python3 - <<'PY' 2>/dev/null || true
import requests,re
H={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
"Accept":"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
"Accept-Language":"zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7",
"Accept-Encoding":"gzip, deflate","Sec-Fetch-Dest":"document","Sec-Fetch-Mode":"navigate","Sec-Fetch-Site":"none"}
try:
    r=requests.get("https://api.ipify.org?format=json",headers=H,timeout=8)
    m=re.search(r"\d+\.\d+\.\d+\.\d+",r.text); print(m.group(0) if m else "-")
except Exception: print("-")
PY
}

echo "舊出口 IP: $(probe_ip)"
echo "→ 斷線 $PHONEBOOK …"
"$RASDIAL" "$PHONEBOOK" /disconnect >/dev/null 2>&1 || true
sleep 3
echo "→ 重撥 $PHONEBOOK …"
# 明文只在這一行進 rasdial 行程，不落任何檔∕日誌
if "$RASDIAL" "$PHONEBOOK" "$USER" "$PASS" >/dev/null 2>&1; then
  sleep 3
  echo "撥號成功。新出口 IP: $(probe_ip)"
  exit 0
else
  echo "⚠ 撥號失敗（用戶名∕密碼或線路問題）；請手動確認 $PHONEBOOK"
  exit 1
fi
