#!/usr/bin/env bash
# scanloop 輪完成摘要 → TG Home
exec hermes send -t telegram "掃描循環通知

$1" 
