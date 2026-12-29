# 用 DEBUG log 找出信義瀏覽器軌被誰、因何中止
import logging, sys
logging.basicConfig(level=logging.DEBUG, stream=sys.stderr,
                    format="%(name)s %(levelname)s %(message)s")
for n in ("playwright", "asyncio"):
    logging.getLogger(n).setLevel(logging.WARNING)
sys.path.insert(0, "/home/kevin/Rebuild202612/hermes-realestate-core")
sys.argv = ["diagnose_render.py", "--url",
            "https://www.sinyi.com.tw/buy/house/S5000279-00001",
            "--selector", "a", "--out", "/home/kevin/TaskTNN591/diag-sinyi-dbg"]
exec(open("/home/kevin/Rebuild202612/hermes-realestate-core/scripts/diagnose_render.py").read())
