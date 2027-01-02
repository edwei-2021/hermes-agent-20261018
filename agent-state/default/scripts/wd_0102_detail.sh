#!/usr/bin/env bash
# 看門狗 0102（正典＝本檔，Task0101A 側為 symlink；01-02 教訓：雙檔雙源＝假警報＋告警路線斷）
# 範圍：591 詳情＋信義詳情雙腿。事件制（同因30分抑制）：
#   佇列(pk對pk單一標準)｜循環死→重啟（鎖/凍結例外）｜daily_budget→重撥排程｜
#   20分鐘無進展→探站→重撥｜固定IP出口＝殺循環｜雙腿齊→自動收工鏈 finish_0102.sh。
# 進度速報 2h 一次。夜間靜音（Ed 關機窗 02:00–10:00 → 靜音到 10:00）。
set -u
export PATH=/home/kevin/.local/bin:/usr/local/bin:/usr/bin:/bin
T=~/Task0101A
LOG=$T/watchdog_0102.log
ST=$T/.wd0102_state
HOME_ID=6492216968
mkdir -p "$T"; touch "$LOG"
say(){ echo "[$(date '+%m-%d %H:%M')] $*" >> "$LOG"; printf '%s' "0102看門狗：$*" | HERMES_HOME=/home/kevin/.hermes timeout 30 hermes send -t "telegram:$HOME_ID" >>"$LOG" 2>&1; }
NOW=$(date +%s)
fire(){ local key="$1"; shift
  local kt; kt=$(cat "$ST.$key" 2>/dev/null || echo 0)
  if (( NOW - kt > 1800 )); then echo "$NOW" > "$ST.$key"; say "$*"; fi
}
# 0) hermes 護欄＋關機靜音窗 23:30–10:00（夜間開機重連屬正常，不報不重啟）
command -v hermes >/dev/null || { echo "no hermes"; exit 1; }
HHMM=$(date +%H%M)
if [ "$HHMM" -ge 2330 ] || [ "$HHMM" -lt 1000 ]; then exit 0; fi
RSTATE="$HOME/.hermes/data/floatip1_redial_state"
locked(){ [ "$(sed -n '3p' "$RSTATE" 2>/dev/null | tr -d '[:space:]')" = "LOCK" ]; }
# Ed 01-02 重撥權限（最終版逐字契約）：「你自己要撥就要等10分鐘；我叫你撥就馬上撥；
# 自行重撥抽到同IP→等你說可以再直接撥」。實作：
#  - 自行觸發（額度/被擋）→ want_redial 先掛 10±3 分隨機窗（dial_at），到點才撥；
#  - 抽到同 IP→once.sh 上鎖：鎖中不再自行排撥、循環不重啟，只等你；
#  - 你說可以→我手動 REDIAL_ED_APPROVED_SAMEIP=1 立即撥（不經此等待路徑）。
want_redial(){ local reason="$1" DA OUT RC P
  if locked; then return 0; fi
  if [ ! -s "$ST.dial_at" ]; then
    P=$((600 + RANDOM % 361 - 180)); echo $((NOW + P)) > "$ST.dial_at"
    fire quota "需重撥（$reason）→ 先等 $(( (P+59)/60 )) 分鐘再撥（自行重撥必等 10±3 分，降同IP機率）"
    return 0
  fi
  DA=$(cat "$ST.dial_at" 2>/dev/null || echo 0)
  if [ "$NOW" -lt "$DA" ]; then return 0; fi
  rm -f "$ST.dial_at"
  OUT=$(REDIAL_ED_OK=1 timeout 120 bash ~/.hermes/scripts/redial_floatip1_once.sh "$reason" 2>&1); RC=$?
  if [ "$RC" -eq 5 ]; then
    echo "$NOW" > "$ST.stopuse"; pkill -f "detail_loop.sh" 2>/dev/null; pkill -f "sinyi_detail_loop.sh" 2>/dev/null
    fire ip "⚠ 重撥回同 IP→已上鎖，自行重撥全停等 Ed 裁；抓取凍結（鎖未解前不準重啟）"
  elif [ "$RC" -ne 0 ]; then
    fire quota "重撥 rc=$RC: $(printf '%s' "$OUT" | tail -1)"
  else
    fire ip "重撥完成: $(printf '%s' "$OUT" | tail -1)"
    echo 0 > "$ST.progtime"
  fi
}
# 1) 雙腿佇列（pk 對 pk 單一標準——01-02 假缺口教訓：嚴禁 URL/pk 混比）
read -r Q SQ <<< "$(python3 - <<'EOF'
import json, csv, math
from pathlib import Path
T=Path.home()/'Task0101A'
done=set()
try:
    for l in open(T/'details.jsonl',encoding='utf-8'):
        try: done.add(str(json.loads(l).get('pk') or ''))
        except: pass
except FileNotFoundError: pass
q=0
try:
    with open(T/'fetch_urls.csv',encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            if str(r['pk']) not in done: q+=1
except FileNotFoundError: q=-1
sdone=set()
try:
    for _f in T.glob('sinyi_details*.jsonl'):
        for l in open(_f,encoding='utf-8'):
            try: sdone.add(str(json.loads(l).get('pk') or ''))
            except: pass
except FileNotFoundError: pass
CLAT,CLON=22.998963,120.217171
def hav(a,b,x,y):
    p=math.pi/180
    return 2*6371000*math.asin(math.sqrt(math.sin((x-a)*p/2)**2+math.cos(a*p)*math.cos(x*p)*math.sin((y-b)*p/2)**2))
sq=0
try:
    for l in open(T/'sinyi_list.jsonl',encoding='utf-8'):
        r=json.loads(l)
        hn=str(r.get('houseNo') or '')
        if not hn or hn in sdone or not r.get('latitude'): continue
        if hav(CLAT,CLON,float(r['latitude']),float(r['longitude']))<=2000: sq+=1
except FileNotFoundError: sq=-1
print(q, sq)
EOF
)"
echo "[$(date '+%m-%d %H:%M')] queue591=$Q queueSY=$SQ loop591=$(pgrep -c -f detail_loop.sh) loopSY=$(pgrep -c -f sinyi_detail_loop.sh)" >> "$LOG"
# 1.5) 出口硬閘（01-02 事故＋Ed 糾正版）：判定走【黑名單】——FloatIP 撥到的 IP 只要
#      ≠ 已知固定出口 220.135.85.69，就是 FloatIP1 合法值，任何段都放行，禁按前綴瞎擋。
#      只有出口==固定IP 本身＝FloatIP 斷線退回 LAN → 殺循環等撥回。
FIXED_IPS="220.135.85.69"
CUR_IP=$(timeout 15 curl -s -m 12 \
  -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" \
  -H "Accept: application/json" "https://api.ipify.org" 2>/dev/null || echo -)
if [ -n "$CUR_IP" ] && [ "$CUR_IP" != "-" ] && echo " $FIXED_IPS " | grep -q " $CUR_IP "; then
  pkill -f detail_loop.sh 2>/dev/null; pkill -f sinyi_detail_loop.sh 2>/dev/null
  fire egress "⚠ 出口=$CUR_IP＝固定IP（FloatIP1 斷線退回LAN）——抓取循環已殺、暫停補抓，FloatIP1 撥回後自動續。請查 FloatIP1/rasdial"
  echo "[$(date '+%m-%d %H:%M')] egress-guard: ip=$CUR_IP==FIXED loops killed" >> "$LOG"
  exit 0
fi
# 2) 雙腿齊 → 自動收工鏈（冪等可重跑），完成即交付＋通知
if [ "${Q:-1}" -eq 0 ] && [ "${SQ:-1}" -eq 0 ]; then
  if [ ! -f "$ST.finish" ]; then
    echo 1 > "$ST.finish"
    OUT=$(bash "$T/finish_0102.sh" 2>&1 | tail -4); RC=$?
    if [ $RC -eq 0 ]; then say "雙腿詳情全齊，收工鏈完成：$OUT"; else rm -f "$ST.finish"; fire finish_fail "收工鏈失敗：$OUT"; fi
  fi
  exit 0
fi
[ -f "$ST.finish" ] && rm -f "$ST.finish"   # 佇列又出現 → 重置完成態
# 3) 循環死了→重啟（各自腿；例外：同IP重撥凍結窗/鎖內不拉起——舊IP繼續撞站＝事故，Ed 01-02）
STOP=0; [ -f "$ST.stopuse" ] && STOP=$(cat "$ST.stopuse" 2>/dev/null || echo 0)
restart_leg(){ local pat="$1" loop="$2" lg="$3" q="$4"
  [ "${q:-0}" -le 0 ] && return 0
  pgrep -f "$loop" >/dev/null && return 0
  if locked; then echo "[$(date '+%m-%d %H:%M')] 同IP鎖生效→$loop 維持凍結，等 Ed 解鎖" >> "$LOG"; return 0; fi
  if [ $(( NOW - STOP )) -lt 600 ]; then echo "[$(date '+%m-%d %H:%M')] stopuse 生效，不重啟 $loop" >> "$LOG"; return 0; fi
  nohup bash "$T/$loop" >> "$T/loop_restart.log" 2>&1 &
  fire "loop${lg}" "$loop 曾死，已重啟（queue=$q）"
}
restart_leg detail_loop.sh detail_loop.sh 591 "$Q"
restart_leg sinyi_detail_loop.sh sinyi_detail_loop.sh SY "$SQ"
# 3.5) 額度拒發快速路（雙腿日誌任一見 deny → 進重撥排程；自行撥先等 10±3 分窗；鎖中靜默等 Ed）
if { [ "${Q:-0}" -gt 0 ] || [ "${SQ:-0}" -gt 0 ]; } && tail -300 "$T/fetch_day3.log" "$T/fetch_sinyi_detail.log" 2>/dev/null | grep -q "daily_budget"; then
  want_redial "0102額度拒發開新帳"
fi
# 3.6) 封鎖快速路（雙腿日誌近尾見 403/429 → 殺循環＋報，Ed 指示；不自行硬撞）
if tail -200 "$T/fetch_day3.log" "$T/fetch_sinyi_detail.log" 2>/dev/null | grep -qE "HTTP 40[39]|status=429"; then
  pkill -f detail_loop.sh 2>/dev/null; pkill -f sinyi_detail_loop.sh 2>/dev/null
  fire blocked "⚠ 日誌現 403/429（疑似封鎖）→ 循環已停，等 Ed 指示"
fi
# 3.7) 空殼自動回落（01-02 加速試值配對閘，Ed「加速」＋12-28 教訓配對）：
#      今日信義成功樣本≥40 且 短頁(<60k=空殼候選)占比>10% → 桶參復位 7/6/4＋重載＋報（一次性）
SIN_N=$(grep "$(date '+%m-%d')" "$T/fetch_sinyi_detail.log" 2>/dev/null | grep -c "ok len=" || echo 0)
SIN_S=$(grep "$(date '+%m-%d')" "$T/fetch_sinyi_detail.log" 2>/dev/null | grep -oE "ok len=[0-9]+" | awk -F= '$2<60000' | wc -l)
if [ "${SIN_N:-0}" -ge 40 ] && [ $(( SIN_S * 10 )) -gt "$SIN_N" ] && [ ! -f "$ST.shell_rb" ]; then
  echo 1 > "$ST.shell_rb"
  python3 - <<'PYEOF'
import re
from pathlib import Path
p = Path.home()/"Rebuild202612/hermes-egressd/policy/buckets.yaml"
s = p.read_text(encoding="utf-8")
i = s.index("  bsinyi:")
m = re.search(r"\n  \S[^:\n]*:", s[i+10:])
blk = s[i:i+10+m.start() if m else len(s)]
new = (blk.replace("rate_per_min: 10", "rate_per_min: 7")
          .replace("concurrency: 3", "concurrency: 2")
          .replace("min_gap_s: 5", "min_gap_s: 6")
          .replace("gap_jitter_s: 3", "gap_jitter_s: 4"))
p.write_text(s.replace(blk, new), encoding="utf-8")
PYEOF
  systemctl --user restart hermes-egressd
  fire shell "⚠ 信義空殼率 $SIN_S/$SIN_N＞10% → 桶參已自動回落 7/min（加速試值中止，改回穩定速）"
fi
# 4) 無進展偵測（快照式：20 分鐘【雙檔行數和】不變＝卡死→探站→重撥/報）
C1=$(( $(wc -l < "$T/details.jsonl" 2>/dev/null || echo 0) + $(wc -l < "$T/sinyi_details.jsonl" 2>/dev/null || echo 0) ))
PC=$(cat "$ST.progcount" 2>/dev/null || echo -1); PT=$(cat "$ST.progtime" 2>/dev/null || echo 0)
if [ "$C1" != "$PC" ]; then echo "$C1" > "$ST.progcount"; echo "$NOW" > "$ST.progtime"; else
  if (( NOW - PT > 1200 )) && [ $(( ${Q:-0} + ${SQ:-0} )) -gt 0 ]; then
    CODE=$(timeout 20 curl -s -o /dev/null -w "%{http_code}" -m 18 \
      -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" \
      -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" \
      -H "Accept-Language: zh-TW,zh;q=0.9" https://sale.591.com.tw/ || echo ERR)
    CSY=$(timeout 20 curl -s -o /dev/null -w "%{http_code}" -m 18 \
      -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36" \
      -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" \
      -H "Accept-Language: zh-TW,zh;q=0.9" https://www.sinyi.com.tw/ || echo ERR)
    if [ "$CODE" != "200" ] || [ "$CSY" != "200" ]; then
      echo "$NOW" > "$ST.stopuse"
      pkill -f detail_loop.sh 2>/dev/null; pkill -f sinyi_detail_loop.sh 2>/dev/null
      fire ip "⚠ 591=$CODE 信義=$CSY 疑似被擋→循環已停，進重撥排程（自行撥先等 10±3 分）"
      want_redial "0102疑似被擋591=$CODE 信義=$CSY"
    else
      want_redial "0102額度到線重撥開新帳"
    fi
    echo 0 > "$ST.progtime"
  fi
fi
# 5) 進度速報（2h 一次，雙腿）
LP=$(cat "$ST.lastprog" 2>/dev/null || echo 0)
if (( NOW - LP > 7200 )); then
  echo "$NOW" > "$ST.lastprog"
  say "詳情進度：591 剩 $Q ／ 信義 剩 $SQ，循環健康"
fi
exit 0
