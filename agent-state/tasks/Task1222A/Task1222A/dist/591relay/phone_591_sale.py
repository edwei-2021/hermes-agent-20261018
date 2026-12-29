#!/usr/bin/env python3
"""591 手機端擷取器（Termux，純 stdlib）。

目的（Ed 12-22 定案）：591 標記的是家用 IP（單日 495 頁→16:16 被標），
手機 4G/5G 是另一支出口 IP ⇒ 手機端以**同一套 b591 紅線**自治理，分流出售掛
列表頁，產出 gz 檔經 Telegram bot 交件回本機入庫。

紅線常數（推導見 HANDOFF-SPEC.md，正典=hermes-egressd/policy/buckets.yaml b591）：
  DAILY_CAP   250   單 IP 日額天花板（12-22 實證 495→被標、~200/日無事）
  DAILY_TARGET 220  每日目標（≥200 門檻＋30 重試餘裕）
  節奏 pace_sleep：白天(08–20) 35～50s/頁、夜間 20～25s，每 10 頁歇 1～2 分（類人）
熔斷（403/401/429/封鎖特徵）：6h→12h→24h→48h 到頂後停手等人工。

v10（Ed 12-25 令「優先台南」）：蒐集範圍由 repo cmd 驅動——
  city=<code>        城市碼（預設 tp）；城市↔regionid 對應一律先探測驗證，禁硬編
  regionid=<n>       H 讀完探測結果後回填 → 寫入 state/citymap.json 生效
  cityname=<中文名>  回填城市顯示名
  sections=<id:名,>  回填區 id↔區名表（探測產物）
  firstd=<id,id>     優先區掃描順序（先掃這些區再全市）
  sectionprobe=1     回填 rid 後做「區 id 探測」（1..39 單頁）
  reset=1            清該城 citydone 旗標
mode=probe：城市探測（regionid 1..12 各 1 頁），產物 out/probe-*.json 隨上行送 H。

交件格式：591sale-<device>-<UTC YYYYMMDDTHHMMSSZ>.jsonl.gz
  第 1 行＝批次 metadata（kind=batch-meta）
  其後每行＝一筆掛牌列（欄位與 core adapters.rows_sale_591 逐字一致）
"""
from __future__ import annotations

import gzip
import json
import multiprocessing as mp
import os
import signal
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# ── 政策常數（勿放寬；改常數要回 SPEC 改推導）───────────────────────────
DAILY_CAP = 250
DAILY_TARGET = int(os.environ.get("PHONE591_TARGET", "220"))  # 冒煙測試可覆寫小值
# 節拍見 pace_sleep()：白天類人放慢、夜間快；硬性截止見 _get_hard()
BREAKER_STEPS_H = (6, 12, 24, 48)   # 到頂後不再自動，等人工
PAGE_WINDOW = 30               # 591 BFF 每頁窗口（正典同 core）
URL = "https://bff-house.591.com.tw/v1/web/sale/list"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "application/json",
           "Referer": "https://sale.591.com.tw/"}

DEVICE = os.environ.get("PHONE591_DEVICE", "phone-a")
HOME = Path.home()
# v11：state 搬到安裝目錄外（~/.phone591/state）——rm -rf 重裝不再洗掉日額計數
STATE_DIR = Path(os.environ.get("PHONE591_STATE", HOME / ".phone591" / "state"))
OUT_DIR = Path(os.environ.get("PHONE591_OUT", HOME / "591relay"))
USAGE_FILE = STATE_DIR / "usage.jsonl"   # 逐頁帳本（repo 正典的本機母本）
STATUS_FILE = OUT_DIR.parent / "STATUS.txt"  # 手機螢幕狀態（bashrc 橫幅讀它）
TOKEN_FILE = Path(os.environ.get("PHONE591_TOKEN_FILE", str(HOME / ".phone591" / "bot_token")))
TG_CHAT = os.environ.get("PHONE591_TG_CHAT", "-1004465846558")

# 城市（v10）：只認實測回填過的對應；未驗證＝不動手（禁凭記憶硬填 regionid）
CITY_CODE = os.environ.get("PHONE591_CITY", "tp")

PROP_FORM = {"公寓": "apartment", "華廈": "mansion", "电梯大楼": "building",
             "電梯大樓": "building", "透天": "townhouse", "土地": "land",
             "車位": "parking", "倉庫": "storage", "店鋪": "shop"}


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def now_h() -> float:
    return time.time()


def load_state() -> dict:
    p = STATE_DIR / "state.json"
    try:
        st = json.loads(p.read_text())
    except Exception:
        st = {}
    today = datetime.now().strftime("%Y-%m-%d")
    if st.get("date") != today:
        st.update({"date": today, "pages": 0})   # 日額隔日重置（熔斷狀態不重置）
    st.setdefault("pages", 0)
    st.setdefault("breaker_until", 0)
    st.setdefault("breaker_level", 0)
    st.setdefault("breaker_trip_ip", "")
    # v11：用量帳本為真相——state 比帳本小（被重裝歸零）時以帳本為準，防超額
    truth = usage_pages_today()
    if truth > int(st.get("pages", 0) or 0):
        st["pages"] = truth
    return st


def save_state(st: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    (STATE_DIR / "state.json").write_text(json.dumps(st, ensure_ascii=False))


def trip_breaker(st: dict, why: str, origin: str = "591") -> None:
    st["breaker_level"] = min(st.get("breaker_level", 0) + 1, len(BREAKER_STEPS_H))
    h = BREAKER_STEPS_H[st["breaker_level"] - 1]
    st["breaker_until"] = now_h() + h * 3600
    st["breaker_trip_ip"] = egress_ip()   # v20：記下被擋當時的出口IP，到期不换IP不放行
    save_state(st)
    log(f"【{origin}擋的】熔斷 L{st['breaker_level']}：{why} → 停 {h}h（至 {datetime.fromtimestamp(st['breaker_until']).isoformat(timespec='minutes')}；其間自家擋下所有請求，591零接触）")


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%m-%d %H:%M:%S')}] {msg}", flush=True)


# ── 用量帳本與螢幕回報（v11，Ed 12-25 令）─────────────────────────────
MODE_TAG = os.environ.get("PHONE591_MODE_TAG", "scan")


def log_usage() -> None:
    """每翻一頁記一行（日期時間＋模式）；日額真相以本帳本為準，重裝洗不掉。"""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with USAGE_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"),
                             "date": datetime.now().strftime("%Y-%m-%d"),
                             "mode": MODE_TAG}) + "\n")


def usage_pages_today() -> int:
    """帳本裡今天的頁數（真相計數，state 只是快取）。"""
    today = datetime.now().strftime("%Y-%m-%d")
    n = 0
    try:
        for l in USAGE_FILE.read_text(encoding="utf-8").split("\n"):
            try:
                if json.loads(l, strict=False).get("date") == today:
                    n += 1
            except Exception:
                continue
    except FileNotFoundError:
        pass
    return n


SCOPE = ["（尚未設定任務範圍）"]
EVENTS: list[str] = []


def report(msg: str) -> None:
    """手機螢幕＋STATUS.txt＋（有裝 Termux:API 才）系統通知。"""
    log(msg)
    EVENTS.append(f"{datetime.now().strftime('%m-%d %H:%M')} {msg}")
    del EVENTS[:-10]
    try:
        STATUS_FILE.write_text(
            f"任務範圍：{SCOPE[0]}\n"
            f"今日用量：{usage_pages_today()}/{DAILY_CAP} 頁\n"
            + "\n".join(EVENTS) + "\n", encoding="utf-8")
    except Exception:
        pass
    import shutil
    import subprocess
    if shutil.which("termux-notification"):
        try:
            subprocess.run(["termux-notification", "--title", "591 relay",
                            "--content", msg], timeout=5)
        except Exception:
            pass


HARD_DEADLINE_S = 40           # 單次請求硬性截止：到點殺掉子行程（timeout 會被慢速位元組重置，不可靠）


def _raw_get(url: str, hdrs: dict | None = None) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers=hdrs or HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, (e.read() if e.fp else b"")


def _get_hard(url: str, hdrs: dict | None = None,
              deadline: float = HARD_DEADLINE_S):
    """子行程抓取＋硬性截止：對「連得上但拖死不回」型無回應免疫。回 (code, body) 或 'STALL'。
    Pipe 直寫（無 feeder 執行緒），子行程送完即可安全 terminate；子行程內異常＝立即 STALL。"""
    ctx = mp.get_context("fork")
    rd, wr = ctx.Pipe(duplex=False)

    def _child():
        try:
            wr.send(_raw_get(url, hdrs))
        except Exception as e:
            try:
                wr.send(("ERR", type(e).__name__))
            except Exception:
                pass

    p = ctx.Process(target=_child, daemon=True)
    p.start()
    wr.close()
    try:
        if rd.poll(deadline):
            try:
                res = rd.recv()
            except (EOFError, OSError):
                return "STALL"
            if isinstance(res, tuple) and res and res[0] == "ERR":
                log(f"抓取失敗：{res[1]}（視同無回應重試）")
                return "STALL"
            return res
        return "STALL"
    finally:
        p.terminate()
        p.join(2)
        rd.close()


def http_get(params: dict) -> tuple[int, bytes]:
    url = f"{URL}?{urllib.parse.urlencode(params)}"
    for attempt in range(1, 4):
        res = _get_hard(url)
        if res != "STALL":
            return res
        log(f"網路第 {attempt}/3 次逾時（硬性截止 {HARD_DEADLINE_S}s）"
            + ("，10 秒後重試" if attempt < 3 else ""))
        if attempt < 3:
            time.sleep(10)
    raise NetStall(f"網路無回應（3 次試畢，各逾時 {HARD_DEADLINE_S}s）")


def pace_sleep(page_no: int) -> None:
    """類人節奏：白天(08–20) 35～50 秒/頁、夜間 20～25 秒；每滿 10 頁歇 1～2 分鐘。"""
    h = datetime.now().hour
    base, jit = (35.0, 15.0) if 8 <= h < 20 else (20.0, 5.0)
    r = os.urandom(1)[0] / 255.0
    t = base + jit * r
    if page_no and page_no % 10 == 0:
        extra = 60 + 60 * (os.urandom(1)[0] / 255.0)
        log(f"已連續 {page_no} 頁，休息 {int(extra)} 秒")
        t += extra
    time.sleep(t)


def trip_rows(data: dict) -> list[dict]:
    d = data.get("data") if isinstance(data, dict) else None
    if not isinstance(d, dict) or "house_list" not in d or "total" not in d:
        raise ValueError("missing house_list/total")
    return d["house_list"], int(d["total"])


def conv_row(t: dict, city_name: str) -> dict | None:
    """欄位與 core adapters.rows_sale_591 逐字一致（交件契約，勿單邊改）。"""
    if t.get("type") != "2":
        return None
    hid = t.get("houseid")
    if hid is None or hid == "":
        return None
    return {"pk": str(hid), "tx_kind": "sale",
            "photo": str(t.get("photo_url") or "").split("!")[0],
            "prop_form": PROP_FORM.get(t.get("build_purpose", ""), "house"),
            "title": t.get("title"), "price": _num(t.get("price")),
            "unit_price": _num(t.get("unitprice")),
            "town": f"{t.get('region_name', '')}{t.get('section_name', '')}",
            "street": t.get("street_name"), "address": t.get("address"),
            "ping": _num(t.get("area")), "floor": t.get("floor"),
            "houseage": _num(t.get("houseage")),
            "community_name": t.get("community_name"),
            "posttime": t.get("posttime"),
            "url": f"https://sale.591.com.tw/home/house/detail/2/{hid}.html",
            "city": city_name}


def today_rows_path() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUT_DIR / f"rows-{datetime.now().strftime('%Y%m%d')}.jsonl"


# ── 城市對應（v10）─────────────────────────────────────────────────────
def load_citymap() -> dict:
    """回傳（並必要時落地）citymap；cmd 回填鍵在此生效。"""
    p = STATE_DIR / "citymap.json"
    try:
        cm = json.loads(p.read_text())
    except Exception:
        cm = {}
    cm.setdefault("tp", {"regionid": 1, "city": "台北市", "sections": {}})
    rid = os.environ.get("PHONE591_RID", "").strip()
    if rid.isdigit():
        ent = cm.setdefault(CITY_CODE, {})
        ent["regionid"] = int(rid)
        nm = os.environ.get("PHONE591_CITYNAME", "").strip()
        if nm:
            ent["city"] = nm
        ent.setdefault("city", CITY_CODE)
        ent.setdefault("sections", {})
        sm = os.environ.get("PHONE591_SECMAP", "").strip()
        if sm:
            for pair in sm.split(","):
                if ":" in pair:
                    k, v = pair.split(":", 1)
                    if k.strip():
                        ent["sections"][k.strip()] = v.strip()
        fd = os.environ.get("PHONE591_FIRSTD", "").strip()
        if fd:
            ent["first_districts"] = [x.strip() for x in fd.split(",") if x.strip()]
        if os.environ.get("PHONE591_RESET", "").strip() == "1":
            st = load_state()
            st.pop(f"citydone_{CITY_CODE}", None)
            save_state(st)
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cm, ensure_ascii=False))
        log(f"citymap 更新：{CITY_CODE} → {cm[CITY_CODE]}")
    return cm


def _fetch_page(params: dict) -> tuple[list[dict], int]:
    """單頁抓取（含熔斷/日額記帳）。回傳 (列, total)；熔斷/超限丟 Skipped。"""
    st = load_state()
    if now_h() < st["breaker_until"]:
        raise Skipped(f"⛔【自己人擋的，非591回應】熔斷冷卻中（至 "
                      f"{datetime.fromtimestamp(st['breaker_until']).isoformat(timespec='minutes')}）"
                      f"——591零接触；解除＝換出口IP自動放行，或下 cmd reset_breaker=1")
    tip = st.get("breaker_trip_ip", "")
    if st.get("breaker_level", 0) > 0 and tip and now_h() >= st["breaker_until"] \
            and egress_ip() == tip:
        raise Skipped(f"⛔【自己人擋的，非591回應】熔斷已到期，但出口IP仍是當初被攔那顆（{tip}）"
                      f"——同IP重試只會惡化；換網（飛航10秒/熱點）自動放行，或下 cmd reset_breaker=1")
    if st["pages"] >= DAILY_CAP:
        raise Skipped(f"今日已達日額 {st['pages']}/{DAILY_CAP}")
    code, body = http_get(params)
    st["pages"] += 1
    log_usage()
    save_state(st)
    if code in (401, 403, 409, 429):
        trip_breaker(st, f"HTTP {code}")
        raise Skipped(f"HTTP {code} 熔斷")
    try:
        lst, total = trip_rows(json.loads(body))
    except Exception as e:
        trip_breaker(st, f"回應結構異常：{e}")
        raise Skipped(f"回應結構異常：{e}")
    return lst, total


class Skipped(Exception):
    pass


class NetStall(Skipped):
    """網路層掛死（非 591 拒絕）：已重試 3 次，本輪乾淨收尾不上路。"""


def _scan_seq(params_base: dict, off_key: str, seen: set, fh, city_name: str):
    """從 off_key 續掃到日額/總量收斂。回傳 (新列數, complete, pages_used)。"""
    st = load_state()
    off = st.get(off_key, 0)
    rows_new = 0
    pages_used = 0
    complete = False
    while st["pages"] < DAILY_TARGET:
        params = dict(params_base, firstRow=off, shType="list", sort=1)
        try:
            lst, total = _fetch_page(params)
        except Skipped as e:
            log(f"序列中斷：{e}")
            break
        pages_used += 1
        st = load_state()
        st[off_key] = off + PAGE_WINDOW
        save_state(st)
        for t in lst:
            r = conv_row(t, city_name)
            if r and r["pk"] not in seen:
                seen.add(r["pk"])
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                rows_new += 1
        fh.flush()
        log(f"p{st['pages']} {off_key} off={off} 頁列 {len(lst)}/{total} 新收 {rows_new}")
        if off + PAGE_WINDOW >= total or not lst:
            complete = True
            break
        off += PAGE_WINDOW
        pace_sleep(st["pages"])
    return rows_new, complete, pages_used


def scan() -> dict:
    cm = load_citymap()
    ent = cm.get(CITY_CODE)
    if not ent or "regionid" not in ent:
        log(f"城市碼 {CITY_CODE} 未經回填驗證，不動手（等 mode=probe → H 回填）")
        return {"skipped": "city_unverified"}
    st = load_state()
    if st.get(f"citydone_{CITY_CODE}"):
        log(f"{ent['city']} 本週期已掃完（citydone）。要重掃請下 cmd reset=1")
        return {"skipped": "city_done"}
    day = datetime.now().strftime("%Y%m%d")
    cname = ent.get("city", CITY_CODE)
    rid = ent["regionid"]
    fd0 = ent.get("first_districts", [])
    sec0 = ent.get("sections", {})
    seq0 = "→".join([str(sec0.get(str(d), d)) for d in fd0] + ["全市"]) \
        if fd0 else "全市"
    SCOPE[0] = f"{cname}({CITY_CODE}) rid={rid} 順序：{seq0}"
    report(f"任務範圍：{SCOPE[0]}｜今日已用 {st['pages']}/{DAILY_CAP} 頁")
    path = today_rows_path()
    seen = set()
    if path.exists():
        for l in path.read_text(encoding="utf-8").split("\n"):
            try:
                seen.add(json.loads(l, strict=False)["pk"])
            except Exception:
                pass  # 斷列殘片跳過；交件端癒合後自然去重
    fh = path.open("a", encoding="utf-8")
    total_new = 0
    try:
        # 階段 1：優先區（Ed 12-25：台南東區→北區優先）
        secs = ent.get("sections", {})
        fd = ent.get("first_districts", [])
        if fd and not st.get(f"fdone_{CITY_CODE}"):
            for did in fd:
                st = load_state()
                if st.get(f"fd_{CITY_CODE}_{did}_done"):
                    continue
                want = secs.get(str(did), "")
                params = {"type": 2, "category": 1, "regionid": rid,
                          "sectionid": did}
                report(f"轉換搜尋區域 → {cname}·{want or did}"
                       f"（sectionid={did}）")
                start_byte = path.stat().st_size if path.exists() else 0
                n, comp, used = _scan_seq(params, f"off_{day}_d{CITY_CODE}_{did}",
                                          seen, fh, cname)
                total_new += n
                if comp:
                    st = load_state()
                    st[f"fd_{CITY_CODE}_{did}_done"] = 1
                    save_state(st)
                # 假區警報：只看本區這輪新增的列，回應 section_name 與預期
                # 不符 → 參數錯，停手覆核（用全檔尾會把上一區的列誤計）
                if used and want:
                    mismatch = _town_mismatch(path, want, start_byte)
                    if mismatch > 0.8:
                        log(f"WARN 優先區 {want} 回傳區名不符率 {mismatch:.0%}，"
                            f"sectionid 對應可能有誤，本城停手待覆核")
                        return {"skipped": "district_param_suspect"}
            st = load_state()
            done_all = all(st.get(f"fd_{CITY_CODE}_{d}_done") for d in fd)
            if done_all:
                st[f"fdone_{CITY_CODE}"] = 1
                save_state(st)
                log(f"優先區完成 → 轉全市")
            else:
                return {"phase": "districts", "rows": total_new}
        # 階段 2：全市
        report(f"轉換搜尋區域 → {cname} 全市")
        params = {"type": 2, "category": 1, "regionid": rid}
        n, comp, _ = _scan_seq(params, f"off_{day}_all_{CITY_CODE}",
                               seen, fh, cname)
        total_new += n
        if comp:
            st = load_state()
            st[f"citydone_{CITY_CODE}"] = datetime.now().strftime("%Y-%m-%d")
            save_state(st)
            report(f"{cname} 全市掃完")
    finally:
        fh.close()
    return {"city": CITY_CODE, "rows": total_new,
            "pages": load_state()["pages"],
            "breaker_level": load_state().get("breaker_level", 0)}


def _town_mismatch(path: Path, want: str, start_byte: int = 0) -> float:
    """本輪新增區段（start_byte 起）尾 200 列中 town 不含 want 的比例。"""
    try:
        with path.open(encoding="utf-8") as fh:
            fh.seek(start_byte)
            tail = fh.read().split("\n")[-200:]
    except Exception:
        return 0.0
    bad = tot = 0
    for l in tail:
        try:
            r = json.loads(l, strict=False)
        except Exception:
            continue
        tot += 1
        if want not in str(r.get("town", "")):
            bad += 1
    return bad / tot if tot else 0.0


def probe() -> dict:
    """城市/區探測：只翻第一頁看結構，產物 JSON 隨上行送 H 判讀。"""
    st = load_state()
    if now_h() < st["breaker_until"]:   # v20：探測同受熔斷管制（教訓：探測也是請求）
        report("⛔【自己人擋的，非591回應】熔斷冷卻中——探測同受管制，本輪不碰591")
        return {}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = {"kind": "probe", "device": DEVICE, "ts_utc": ts,
              "pages_budget_left_at_end": 0, "cities": {}, "sections": {}}
    _city = os.environ.get("PHONE591_CITYNAME") or {
        "tn": "台南市", "tc": "台中市"}.get(os.environ.get("PHONE591_CITY", ""), "")
    _r0 = int(os.environ.get("PHONE591_RIDSTART", "1") or 1)
    _r1 = int(os.environ.get("PHONE591_RIDEND", "12") or 12)
    SCOPE[0] = (_city + "區探測 rid=" + os.environ.get("PHONE591_RID", "?")
                if os.environ.get("PHONE591_SECTIONPROBE", "") == "1"
                else _city + f"城市探測 rid {_r0}..{_r1}")
    report(f"任務範圍：{SCOPE[0]}（每格 1 頁）")
    try:
        if os.environ.get("PHONE591_SECTIONPROBE", "") == "1":
            rid = int(os.environ.get("PHONE591_RID", "0"))
            if not rid:
                raise Skipped("sectionprobe 需要 regionid= 先行回填")
            for sid in range(1, 40):
                params = {"type": 2, "category": 1, "regionid": rid,
                          "sectionid": sid, "firstRow": 0,
                          "shType": "list", "sort": 1}
                try:
                    lst, total = _fetch_page(params)
                    stalled_run = 0
                except NetStall:
                    stalled_run += 1
                    result["sections"][str(sid)] = {"stalled": True}
                    if stalled_run >= 3:
                        result["stopped"] = "連續 3 頁無回應（邊緣拖死）——本輪探測退場"
                        break
                    continue
                except Skipped:
                    break
                names = [str(t.get("section_name", "")) for t in lst]
                dom = max(set(names), key=names.count) if names else ""
                mixed = len(set(n for n in names if n))
                result["sections"][str(sid)] = {
                    "dominant": dom, "distinct": mixed, "total": total}
                report(f"[section {sid}] ✓ {dom}（{total} 件，混 {mixed} 區）")
                pace_sleep(sid)
        else:
            stalled_run = 0
            for rid in range(_r0, _r1 + 1):
                params = {"type": 2, "category": 1, "regionid": rid,
                          "firstRow": 0, "shType": "list", "sort": 1}
                try:
                    lst, total = _fetch_page(params)
                    stalled_run = 0
                except NetStall:
                    stalled_run += 1
                    result["cities"][str(rid)] = {"stalled": True}
                    report(f"[rid {rid}] 無回應（拖死），跳過")
                    if stalled_run >= 3:
                        result["stopped"] = "連續 3 頁無回應（邊緣拖死）——本輪探測退場"
                        break
                    continue
                except Skipped:
                    break
                first = lst[0] if lst else {}
                result["cities"][str(rid)] = {
                    "total": total,
                    "sections_sample": sorted({str(t.get("section_name", ""))
                                               for t in lst})[:25],
                    "city_like_fields": {k: v for k, v in first.items()
                                         if "city" in k.lower()},
                    "keys": sorted(first.keys())[:60]}
                report(f"[rid {rid}] ✓ {total} 件｜"
                       + "、".join(result["cities"][str(rid)]["sections_sample"][:4]))
                pace_sleep(rid)
    except Skipped as e:
        result["stopped"] = str(e)
    result["pages_budget_left_at_end"] = DAILY_CAP - load_state()["pages"]
    pfile = OUT_DIR / f"probe-{DEVICE}-{ts}.json"
    pfile.write_text(json.dumps(result, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    report((f"探測中止：{result['stopped']} → {pfile.name}"
            if result.get("stopped") else f"探測完成 → {pfile.name}"))
    return {"probe_file": pfile.name}


def deliver() -> str | None:
    """打包今日批次＋送 TG sendDocument。回傳檔名。"""
    path = today_rows_path()
    if not path.exists() or path.stat().st_size == 0:
        log("今日無資料可交")
        return None
    try:
        token = TOKEN_FILE.read_text().strip()
    except FileNotFoundError:
        log(f"無 bot token（{TOKEN_FILE} 不存在），交件略過（檔留在 {path}）")
        return None
    if not token:
        log("無 bot token，交件略過（檔留在 " + str(path) + "）")
        return None
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = f"591sale-{DEVICE}-{ts}.jsonl.gz"
    out = OUT_DIR / name
    lines = [l for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]
    meta = {"kind": "batch-meta", "device": DEVICE, "ts_utc": ts,
            "source": f"591-sale-{CITY_CODE}-all", "rows": len(lines),
            "pages": load_state()["pages"],
            "egress": "mobile", "schema": "t03-591-row-v1"}
    with gzip.open(out, "wt", encoding="utf-8") as g:
        g.write(json.dumps(meta, ensure_ascii=False) + "\n")
        g.write("\n".join(lines) + "\n")
    # git 上行錨點：TG 成敗與否都留檔路徑（push_drop.sh 讀它）
    (OUT_DIR / "last_gz.txt").write_text(str(out), encoding="utf-8")
    body = out.read_bytes()
    boundary = "----ph591" + ts
    parts = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=chat_id\r\n\r\n"
        f"{TG_CHAT}\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=caption\r\n\r\n"
        f"591 relay {DEVICE}：{len(lines)} 列／{meta['pages']} 頁\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=document; "
        f'filename="{name}"\r\nContent-Type: application/gzip\r\n\r\n'
    ).encode() + body + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendDocument", data=parts,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            resp = json.loads(r.read())
        if resp.get("ok"):
            log(f"交件成功 → TG {TG_CHAT}：{name}（{len(lines)} 列）")
            return name
        log(f"交件失敗：{resp}")
    except Exception as e:
        log(f"交件異常：{e}")
    return None


def htmlprobe() -> None:
    """抓一次網頁（列表頁／區清單資料源），原檔 gz 上行交 H 判讀。只記 1 頁。"""
    url = os.environ.get("PHONE591_HTMLURL", "")
    if not url.startswith("https://"):
        report("htmlprobe 需要 htmlurl=（https）"); return
    st = load_state()
    if now_h() < st["breaker_until"]:
        report("htmlprobe：熔斷中，本輪不動 591"); return
    if st["pages"] >= DAILY_CAP:
        report(f"htmlprobe：今日已達日額 {st['pages']}/{DAILY_CAP}"); return
    SCOPE[0] = "HTML探測 " + url[:60]
    report(f"任務範圍：{SCOPE[0]}")
    hdr = dict(HEADERS)
    hdr["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    res = "STALL"
    for attempt in range(1, 3):
        res = _get_hard(url, hdr)
        if res != "STALL":
            break
        log(f"HTML 網路第 {attempt}/2 次逾時（硬性截止 {HARD_DEADLINE_S}s）")
        if attempt < 2:
            time.sleep(10)
    if res == "STALL":
        report("HTML探測中止：網路無回應（硬性截止逾時）")
        return
    code, body = res
    st = load_state(); st["pages"] += 1; log_usage(); save_state(st)
    if code in (401, 403, 409, 429):
        host = urllib.parse.urlparse(url).netloc
        if "591.com.tw" in host:
            trip_breaker(st, f"HTML {code}")
            report(f"HTML {code} 熔斷"); return
        # v22（12-29 教訓）：第三方站的 403 是該站的牆（例樂屋=CF 擋腳本），
        # 不是 591 擋——不得連坐拉斷 591 熔斷，標示也必寫實際站名。
        log(f"【{host}擋的】HTML {code}——非 591 來源，不拉 591 熔斷，本輪照常收工")
        report(f"HTML {code}（{host} 擋，非591，未熔斷）"); return
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p = OUT_DIR / f"htmlprobe-{DEVICE}-{ts}.txt.gz"
    p.write_bytes(gzip.compress(body))
    (OUT_DIR / f"htmlprobe-{DEVICE}-{ts}.json").write_text(json.dumps(
        {"kind": "htmlprobe", "device": DEVICE, "ts_utc": ts, "url": url,
         "status": code, "bytes": len(body),
         "pages_budget_left_at_end": DAILY_CAP - load_state()["pages"]},
        ensure_ascii=False), encoding="utf-8")
    report(f"HTML探測完成 {code} {len(body)}B → {p.name}")


def egress_ip() -> str:
    """啟動時揭露出口 IP：一眼分辨手機走行動網還是 WiFi（勿與本機同出口）。"""
    try:
        with urllib.request.urlopen("https://api.ipify.org", timeout=6) as r:
            return r.read().decode().strip()
    except Exception:
        return "未知"


def _on_sigint(signum, frame):
    report("手動中斷（^C）——帳本無損，重跑 run.sh 續")
    sys.exit(130)


if __name__ == "__main__":
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    signal.signal(signal.SIGINT, _on_sigint)
    if os.environ.get("PHONE591_RESET_BREAKER", "").strip() == "1":  # v20：Ed 明示解除
        _st = load_state()
        _st.update({"breaker_level": 0, "breaker_until": 0, "breaker_trip_ip": ""})
        save_state(_st)
        log("🔓 保險絲已人工解除（reset_breaker=1，Ed 明示指令）")
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    if mode in ("run", "probe", "htmlprobe"):
        report(f"出口IP：{egress_ip()}")
    if mode == "deliver":
        sys.exit(0 if deliver() else 1)
    if mode == "htmlprobe":
        htmlprobe()
        log("HTML探測輪結束（檔由 push_drop 上行）")
        sys.exit(0)
    if mode == "probe":
        probe()
        log("探測輪結束（不交資料件；probe 檔由 push_drop 上行）")
        sys.exit(0)
    result = scan()
    if not result.get("skipped"):
        deliver()
    log(f"本輪結束：{result}")
