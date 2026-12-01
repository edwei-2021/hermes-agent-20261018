#!/usr/bin/env python3
# asr_breeze.py — Breeze ASR 25（whisper-large-v2 台灣語境特化）本地轉錄 CLI
# 用法: asr_breeze.py <音檔> [輸出檔]      （無輸出檔→stdout）
# Hermes 掛點: stt.providers.breeze-asr (type: command)
import sys, os
IN = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else None
MODEL = os.environ.get("BREEZE_ASR_MODEL", os.path.expanduser("~/models/breeze-asr-25-ct2"))
LANG = os.environ.get("BREEZE_ASR_LANG", "zh")            # zh|""(auto)
PROMPT = os.environ.get("BREEZE_ASR_PROMPT", "以下是繁體中文對白，可能夾雜英文詞彙。")

from faster_whisper import WhisperModel
m = WhisperModel(MODEL, device="cpu", compute_type="int8")
segs, info = m.transcribe(IN, language=(LANG or None), beam_size=int(os.environ.get("BREEZE_ASR_BEAM", "1")), vad_filter=True,
                          initial_prompt=PROMPT or None)
text = "".join(s.text for s in segs).strip()
if OUT:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
else:
    print(text)
