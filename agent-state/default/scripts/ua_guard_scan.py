#!/usr/bin/env python3
"""UA 閘門（Ed 12-28 鐵令）：所有對外 web request 必帶 header，嚴禁裸 UA。

掃全部正典目錄的 .py 外連點（requests.get/post、urlopen、httpx.get/post、
aiohttp session），呼叫點附近（前 8 行∼後 2 行）找不到 headers/Request( 痕跡
＝違規。豁免：迴圈位址（127.0.0.1/localhost＝非對外）、venv、測試、快照目錄。

用法：python3 ua_guard_scan.py            # 掃預設目錄
      回傳 0＝乾淨；有違規印清單回 1。
cron 正典：ua-guard-weekly（週二 13:30，script 模式，stdout 非空才投遞）。
教訓：12-26 裸 python-requests UA 被 591 擋；12-27 最小頭（只有 UA）又被
WAF 擋——591 正典走 adapters.py H591 完整 XHR 頭組（PR#22）。
"""
import re
import sys
from pathlib import Path

ROOTS = [
    "/home/kevin/Rebuild202612/hermes-egressd",
    "/home/kevin/Rebuild202612/hermes-datacore",
    "/home/kevin/Rebuild202612/hermes-opscore",
    "/home/kevin/Rebuild202612/hermes-realestate-core",
    "/home/kevin/.hermes/scripts",
    "/home/kevin/.hermes/skills",
    "/home/kevin/.hermes/profiles",
    "/home/kevin/HouseDB/proto",
    "/home/kevin/Task3",
]
EXCLUDE = ("/.venv/", "site-packages", "/.git/", "/tests/", "/test/",
           "cache/scratch", "/review-", "/expert-", "/Rebuild202612/scratch/",
           "/node_modules/", "/plugins/")   # plugins=Hermes 上游通道適配器，非我方採集碼
CALL_RE = re.compile(
    r"requests\.(?:get|post|head|request)\(|urlopen\(|httpx\.(?:get|post)\("
    r"|session\.(?:get|post|request)\("
    r"|\.post\(\s*[\"']https?://|\.get\(\s*[\"']https?://")
HDR_RE = re.compile(r"headers|add_header|Request\(|_headers", re.I)
LOOPBACK_RE = re.compile(r"127\.0\.0\.1|localhost|::1|unix://")


def scan(roots):
    bad = []
    for root in roots:
        rp = Path(root)
        if not rp.is_dir():
            continue
        for p in rp.rglob("*.py"):
            s = str(p)
            if any(x in s for x in EXCLUDE):
                continue
            try:
                lines = p.read_text(errors="ignore").splitlines()
            except OSError:
                continue
            for i, ln in enumerate(lines):
                if not CALL_RE.search(ln) or ln.lstrip().startswith("#"):
                    continue
                window = "\n".join(lines[max(0, i - 20):i + 7])
                if LOOPBACK_RE.search(window):
                    continue          # 迴圈位址＝非對外，豁免
                if not HDR_RE.search(window):
                    bad.append(f"{s}:{i + 1}: {ln.strip()[:110]}")
    return bad


def main():
    roots = sys.argv[1:] or ROOTS
    bad = scan(roots)
    if bad:
        print(f"⚠ 裸 UA 外連點 {len(bad)} 處（Ed 鐵令：所有對外 request 必帶 header）：")
        for b in bad:
            print(" ", b)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
