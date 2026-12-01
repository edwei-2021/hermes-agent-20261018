#!/usr/bin/env python3
# asr_daemon.py — Breeze ASR 25 常駐服務（消除每次轉錄的 python import + 模型載入開銷）
# Socket: ~/.hermes/run/breeze-asr.sock  協議: 一行 JSON {"input":"...","output":"..."} -> {"ok":true,"text":"..."}
import json, os, socket, threading, time

SOCK = os.path.expanduser("~/.hermes/run/breeze-asr.sock")
MODEL = os.environ.get("BREEZE_ASR_MODEL", os.path.expanduser("~/models/breeze-asr-25-ct2"))
LANG = os.environ.get("BREEZE_ASR_LANG", "zh")
PROMPT = os.environ.get("BREEZE_ASR_PROMPT", "以下是繁體中文對白，可能夾雜英文詞彙。")
BEAM = int(os.environ.get("BREEZE_ASR_BEAM", "1"))

from faster_whisper import WhisperModel
t0 = time.time()
model = WhisperModel(MODEL, device="cpu", compute_type="int8")
print(f"model loaded in {time.time()-t0:.1f}s from {MODEL}", flush=True)

lock = threading.Lock()  # 序列化：避免併發轉錄互搶核心

def handle(conn):
    try:
        conn.settimeout(600)
        data = b""
        while not data.endswith(b"\n"):
            chunk = conn.recv(4096)
            if not chunk:
                break
            data += chunk
        req = json.loads(data.decode())
        t0 = time.time()
        with lock:
            segs, info = model.transcribe(req["input"], language=(LANG or None),
                                          beam_size=BEAM, vad_filter=True,
                                          initial_prompt=PROMPT or None)
            text = "".join(s.text for s in segs).strip()
        if req.get("output"):
            with open(req["output"], "w", encoding="utf-8") as f:
                f.write(text)
        resp = {"ok": True, "text": text, "secs": round(time.time()-t0, 1)}
    except Exception as e:
        resp = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    try:
        conn.sendall((json.dumps(resp, ensure_ascii=False) + "\n").encode())
    finally:
        conn.close()

os.makedirs(os.path.dirname(SOCK), exist_ok=True)
if os.path.exists(SOCK):
    os.unlink(SOCK)
srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
srv.bind(SOCK)
os.chmod(SOCK, 0o600)
srv.listen(8)
print(f"listening {SOCK}", flush=True)
while True:
    conn, _ = srv.accept()
    threading.Thread(target=handle, args=(conn,), daemon=True).start()
