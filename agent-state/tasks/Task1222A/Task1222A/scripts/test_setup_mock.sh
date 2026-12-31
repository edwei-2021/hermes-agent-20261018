#!/usr/bin/env bash
# test_setup_mock.sh — 以「最終 zip 本身」跑 setup.sh --mock 全鏈（發布閘③）
# 用法: bash test_setup_mock.sh ~/Task1222A/dist/591relay-vNN.zip
# 驗法（v13 離線測法常備化）：HOME＝tempdir＋PATH 樁檔（pkg/unzip）＋install.sh 換 stub；
# 斷言＝sha 閘判語、前綴解壓上移、舊目錄 mv 保留、收尾指令含絕對路徑。
set -uo pipefail
ZIP="${1:?用法: test_setup_mock.sh <zip絕對路徑>}"
REAL_HOME="$HOME"
ZIP="$(cd "$(dirname "$ZIP")" && pwd)/$(basename "$ZIP")"
[ -f "$ZIP" ] || { echo "FAIL: zip 不存在"; exit 1; }
VER="$(basename "$ZIP" .zip)"; VER=${VER#591relay-}
T="$(mktemp -d "${TMPDIR:-/tmp}/mocksetup.XXXX")"; trap 'rm -rf "$T"' EXIT
fail(){ echo "FAIL: $1"; exit 1; }

# 假 HOME＋TG 下載目錄；測資 zip＝最終 zip 換掉 install.sh 為 stub（不碰源檔）
PH="$T/home"; DL="$PH/storage/shared/Download/Telegram"; mkdir -p "$DL" "$PH/.phone591/state"
python3 - "$ZIP" "$DL/591relay-$VER.zip" <<'PY'
import sys, zipfile, shutil
src, dst = sys.argv[1], sys.argv[2]
zin = zipfile.ZipFile(src)
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if it.filename.endswith("/install.sh"):
            data = b"#!/usr/bin/env bash\necho '[stub install.sh] OK'\n"
        zi = zipfile.ZipInfo(it.filename); zi.external_attr = it.external_attr
        zout.writestr(zi, data)
PY

# 樁檔：pkg 直接成功；unzip 用 python 實作 -l（含 pattern 匹配）與 -oq
mkdir -p "$T/bin"
printf '#!/usr/bin/env bash\necho "stub pkg $*"\n' > "$T/bin/pkg"; chmod +x "$T/bin/pkg"
cat > "$T/bin/unzip" <<'EOF'
#!/usr/bin/env python3
import sys, fnmatch, zipfile
a = sys.argv[1:]
opts = [x for x in a if x.startswith("-")]
pos = [x for x in a if not x.startswith("-")]
z = zipfile.ZipFile(pos[0])
if "-l" in "".join(opts):
    pats = pos[1:]
    names = z.namelist()
    if not pats:
        print("\n".join(names)); sys.exit(0)
    hit = [n for n in names if any(fnmatch.fnmatch(n, p) for p in pats)]
    if not hit: sys.exit(1)
    print("\n".join(hit)); sys.exit(0)
z.extractall()
EOF
chmod +x "$T/bin/unzip"

export HOME="$PH" PATH="$T/bin:$PATH"
OUT1="$(bash "$REAL_HOME/Task1222A/scripts/mobile/setup.sh" --mock "$DL/591relay-$VER.zip" 2>&1)" || fail "首輪非零：$OUT1"
# 測資 zip 的 install.sh 換過 stub → sha 必不等正典 → 正確分支＝警示非原件
echo "$OUT1" | grep -q "不是交付的原始檔" || fail "sha 閘沒警示測資非原件：$OUT1"
echo "$OUT1" | grep -q "安裝完成（$VER）" || fail "收尾沒到 v25：$OUT1"
D="$DL/591relay"
[ -f "$D/run.sh" ] && [ -f "$D/push_drop.sh" ] || fail "前綴解壓沒上移一層"
grep -q "GGIT \$GG pull --rebase" "$D/push_drop.sh" || fail "裝出來的 push_drop.sh 不是 v25"
echo "$OUT1" | grep -q "cd ~/storage/shared/Download/Telegram/591relay" || fail "收尾缺絕對路徑指令"

# 二輪＝原地升級：舊目錄必 mv 成 .bak-*，不可 rm
OUT2="$(bash "$REAL_HOME/Task1222A/scripts/mobile/setup.sh" --mock "$DL/591relay-$VER.zip" 2>&1)" || fail "二輪非零：$OUT2"
ls -d "$DL"/591relay.bak-* >/dev/null 2>&1 || fail "舊版沒被 mv 保留"
[ -f "$D/push_drop.sh" ] || fail "二輪後新檔不在位"
echo "PASS setup.sh --mock 全鏈（$ZIP）"
