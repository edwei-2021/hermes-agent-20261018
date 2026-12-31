# 寄信信譽診斷（IP 黑名單 / SPF / DMARC）

批量發送前或大量退信（尤其 550 5.7.1）時的標準診斷流程。收件端 SMTP 250 只代表接受、不代表送達；退信通知會延遲數小時。

## 1. 查寄送 IP 的 DNSBL 狀態（不需 dig/nslookup）
無 dig 環境用 Python 直接查 DNSBL zone（getaddrinfo 會回 zone 的 A 記錄；未列或 NXDOMAIN 即 gaierror）：
```python
import socket
rev='.'.join(ip.split('.')[::-1])
for zone in ['sbl.spamhaus.org','xbl.spamhaus.org','pbl.spamhaus.org',
             'zen.spamhaus.org','bl.spamcop.net','b.barracudacentral.org','dnsbl.sorbs.net']:
    try: print(zone, socket.getaddrinfo(f'{rev}.{zone}',1)[0][4][0])
    except socket.gaierror: print(zone,'未列')
```
Zen 回碼判讀：`127.0.0.2`=CSS、`127.0.0.3`=SBL（垃圾來源）、`127.0.0.4`=XBL（含 Abuse@DSL 動態池）、`127.0.0.5..7`=PBL 各級。Microsoft O365 拦的就是 Zen（SBL+XBL+PBL）→ 被列即對 O365 託管域全數硬退。

## 2. 查域名認證（無 dig 用 DoH）
```bash
curl -s "https://dns.google/resolve?name=<domain>&type=TXT"          # SPF
curl -s "https://dns.google/resolve?name=_dmarc.<domain>&type=TXT"   # DMARC
curl -s "https://dns.google/resolve?name=<domain>&type=MX"
```
SPF 應含寄件 IP（`ip4=`），DMARC 至少 p=quarantine；DKIM 要查 `<selector>._domainkey.<domain>`（selector 得問主機管理者）。

## 3. 除名路徑（由主機管理者執行，agent 只報方法不代辦）
- 明細：https://check.spamhaus.org/query/ip/<IP> — 有 SBL 條目且可自助時，頁面上有 Request Removal 表單；表單會要求說明已停止的行為與改善措施，先改善再提，否則秒復列。
- XBL(Abuse@DSL)：https://www.abuseat.org/lookup.cgi — 動態分類那筆通常只收 ISP 的除名申請，或改固定 IP。
- SBL/CSS 在寄件行為改善後會自動過期（數天內），不必死等表單。

## 陷阱
- **rDNS 是 ISP 寬頻池格式（如 `*-ip.hinet.net`）不等於動態 IP** —— 用戶可能買的就是該池的固定 IP；下結論前問用戶/管理者，別把「動態 IP」寫成診斷事實。
- 黑名單未除之前繼續從同一 IP 群發 = 累積復列證據；大批量前先過這個檢查再放行。
- 根治方向（給管理者的選項）：出件改走有信譽的 SMTP relay（relayhost+認證）、或搬到有乾淨 IP＋正確 PTR 的主機；黑名單問題不是內容或 SPF 能救的。
