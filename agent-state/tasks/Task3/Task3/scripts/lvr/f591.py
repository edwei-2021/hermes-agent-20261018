#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 591 抓取共用：curl SSR → node 解 NUXT → 回 list of raw card dicts
import subprocess, json, os, time, re
NODE='/home/kevin/.hermes/tools/node-26.7.0-linux-x64/bin/node'
EVAL='/home/kevin/.hermes/cache/scratch/nuxt_eval.js'
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36'
import urllib.parse
def fetch_json(url, tries=3):
    for a in range(tries):
        try:
            h=subprocess.run(['curl','-sL','-m','30','-A',UA,url],capture_output=True,text=True,timeout=40).stdout
            if 'window.__NUXT__' not in h:
                time.sleep(2+a*3); continue
            with open('/home/kevin/.hermes/cache/scratch/_page.html','w') as f: f.write(h)
            r=subprocess.run([NODE,EVAL,'/home/kevin/.hermes/cache/scratch/_page.html'],capture_output=True,text=True,timeout=60)
            if r.returncode==0 and r.stdout:
                return json.loads(r.stdout)
        except Exception: pass
        time.sleep(2+a*3)
    return None
def walk_cards(d, out, key='houseid'):
    stack=[d]
    while stack:
        o=stack.pop()
        if isinstance(o,dict):
            if key in o and ('title' in o or 'total' in o): out.append(o)
            stack.extend(o.values())
        elif isinstance(o,list): stack.extend(o)
