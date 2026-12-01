#!/usr/bin/env bash
# asr_breeze.sh — Hermes STT command provider 入口
# 優先打常駐 daemon（免冷啟）；daemon 不在→冷載入 fallback
IN="$1"
OUT="$2"
SOCK="$HOME/.hermes/run/breeze-asr.sock"
PY="/home/kevin/.hermes/envs/asr/bin/python"

if [ -S "$SOCK" ]; then
  "$PY" - "$IN" "$OUT" "$SOCK" <<'EOF'
import json, socket, sys
inp, out, sock = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else ""), sys.argv[3]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.settimeout(600)
s.connect(sock)
s.sendall(json.dumps({"input": inp, "output": out}).encode() + b"\n")
buf = b""
while not buf.endswith(b"\n"):
    c = s.recv(65536)
    if not c:
        break
    buf += c
r = json.loads(buf.decode())
if not r.get("ok"):
    sys.exit(f"daemon: {r.get('error')}")
EOF
  RC=$?
  [ $RC -eq 0 ] && exit 0
  echo "daemon path failed (rc=$RC), falling back to cold load" >&2
fi

exec "$PY" /home/kevin/.hermes/scripts/asr_breeze.py "$@"
