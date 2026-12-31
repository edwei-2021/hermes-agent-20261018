#!/usr/bin/env python3
# Watch twsac INBOX for new replies / bounce notices; print alert only when something new arrives.
import re, subprocess, pathlib

SEEN = pathlib.Path('/home/kevin/Contacts/staging/reply_seen.txt')

def run(*args):
    return subprocess.run(['himalaya'] + list(args), capture_output=True, text=True, timeout=120).stdout

out = run('envelope', 'list', '-a', 'twsac', '-m', 'INBOX', '--page-size', '100')
msgs = {}
for line in out.splitlines():
    m = re.match(r'^\s*(\d+)\s+\*?\s*\(?[0-9]*\)?\s+(\S+)\s+(.*)$', line)
    if m:
        msgs[int(m.group(1))] = m.group(3).strip()

seen = set()
if SEEN.exists():
    seen = {int(x) for x in SEEN.read_text().split() if x.isdigit()}

new = sorted(set(msgs) - seen)
if not new:
    raise SystemExit(0)

lines = []
for i in new:
    rest = msgs[i]
    body = run('message', 'read', str(i), '-a', 'twsac', '-m', 'INBOX')
    is_daemon = ('Mail Delivery' in rest or 'MAILER-DAEMON' in body[:400] or 'Undelivered' in rest)
    if is_daemon:
        rcpts = re.findall(r'<([^>]+)>:\s*host', body)
        reason = re.search(r'said:\s*([0-9][0-9 .]+)', body)
        lines.append('⚠️ 退信通知（INBOX %d）：收件人 %s，代碼 %s' % (
            i, ', '.join(rcpts) or '(詳見原文)', (reason.group(1).strip() if reason else '不明')))
    else:
        lines.append('📬 收到新来信（INBOX %d）：%s' % (i, rest[:90]))

if lines:
    print('【TwSAC 信箱提醒】\n' + '\n'.join(lines) + '\n（H 只監視回報，未經 Ed 指示不回覆任何郵件）')

SEEN.write_text('\n'.join(str(x) for x in sorted(seen | set(msgs))) + '\n')
