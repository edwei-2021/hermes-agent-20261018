#!/usr/bin/env python3
"""pack_dist.py — 591relay 發布打包＋發布閘（v25 起常備）
用法: python3 pack_dist.py vNN
流程: mobile/ → dist/591relay-vNN.zip（591relay/ 前綴、*.sh=0755）
閘1: 遮罩層 b"***" bytes 計數（含憑證樣式檔被改寫即死閘）
閘2: 解包 grep 斷言（push_drop.sh 必含 v25 修正標記）
sha 表與 DELIVERY-LOG 由呼叫者在打包後另行更新（順序鐵則＝先 zip 後寫表）。
"""
import io

import sys
import zipfile
from pathlib import Path

BASE = Path.home() / "Task1222A"
SRC = BASE / "scripts" / "mobile"
DIST = BASE / "dist"

FILES = ["phone_591_sale.py", "run.sh", "install.sh", "push_drop.sh",
         "scheduler.py", "git_common.sh", "check.sh", "setup.sh",
         "README.txt", "README-termux.md"]

# 遮罩層會命中含憑證樣式的檔並把值改寫成 ***（12-29 教訓）——交付檔內只要出現
# 任何 "***"，就代表磁碟檔已被改寫過，禁止發版（用 b"***" 直接計數，不靠推測）。


def main(ver: str) -> int:
    missing = [f for f in FILES if not (SRC / f).exists()]
    if missing:
        print(f"FAIL 缺檔: {missing}")
        return 1

    # 閘1：遮罩計數
    bad = []
    for f in FILES:
        data = (SRC / f).read_bytes()
        if b"***" in data:
            bad.append(f)
    if bad:
        print(f"FAIL 遮罩閘：這些交付檔含 *** （被遮罩層改寫過）: {bad}")
        return 1

    out = DIST / f"591relay-{ver}.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            p = SRC / f
            zi = zipfile.ZipInfo(f"591relay/{f}")
            zi.external_attr = (0o755 if f.endswith(".sh") else 0o644) << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, p.read_bytes())
    out.write_bytes(buf.getvalue())

    # 閘2：解包斷言（以 zip 內容為準，非源檔）
    with zipfile.ZipFile(out) as z:
        push = z.read("591relay/push_drop.sh").decode()
        names = z.namelist()
    checks = {
        "v25 rebase 修正": "GGIT $GG pull --rebase origin main" in push,
        "v25 push 送達驗證": "push 未送達" in push,
        "v25 pathspec 修正": "[ -e usage ]" in push,
        "無舊式 || true 吞錯": "pull --rebase -q origin main 2>/dev/null || true" not in push,
        "10 檔齊全": sorted(names) == sorted(f"591relay/{f}" for f in FILES),
    }
    for k, ok in checks.items():
        print(("✓ " if ok else "✗ ") + k)
        if not ok:
            print(f"FAIL 斷言: {k}")
            return 1
    import hashlib
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"OK {out} sha12={sha[:12]} size={out.stat().st_size}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "v25"))
