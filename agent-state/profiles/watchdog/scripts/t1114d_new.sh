#!/bin/bash
# 1114D 新軌（P7 第一批，12-21）：L0-L6 組裝 runner（core reg/tasks/t1114d.yaml）。
# 需 egressd venv（requests）；tgwrap 的 .py 直跑 python3 不適用，故用本 .sh 指定直譯器。
exec /home/kevin/Rebuild202612/hermes-egressd/.venv/bin/python /home/kevin/.hermes/scripts/t1114d_runner.py
