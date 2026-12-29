import os, sys, re
from pathlib import Path
_ROOT = Path("/home/kevin/Rebuild202612/hermes-realestate-core")
os.environ.setdefault("HERMES_EGRESSD_REPO", str(_ROOT.parent / "hermes-egressd"))
for _p in (_ROOT, _ROOT.parent / "hermes-datacore", _ROOT.parent / "hermes-egressd"):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from realestate import adapters
from realestate.scan_jobs import ParserEgress, SystemClock, guarded

port = ParserEgress(socket_path="/run/user/1000/hermes-egressd/egressd.sock",
                    version="probe-1228", clock=SystemClock())
url = "https://rent.591.com.tw/list?regionid=15&sectionid=0&limit=80"
r = guarded(port, url, trace_id="probe-tnnrent-1228", purpose="tnnrent-probe")
body = r if isinstance(r, (bytes, str)) else getattr(r, "body", None) or getattr(r, "text", "")
status = getattr(r, "status", None)
print("type", type(r).__name__, "status", status, "len", len(body or ""))
m = re.findall(r"totalCount[\"']?\s*[:=]\s*(\d+)", body or "")
print("totalCount", m[:2])
