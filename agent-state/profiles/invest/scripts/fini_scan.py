#!/usr/bin/env python3
# cron launcher: runs the real scanner in the fini-scan skill dir (single source of truth)
import runpy, sys
P = "/home/kevin/.hermes/profiles/invest/skills/finance/fini-scan/fini_scan.py"
sys.argv[0] = P
runpy.run_path(P, run_name="__main__")
