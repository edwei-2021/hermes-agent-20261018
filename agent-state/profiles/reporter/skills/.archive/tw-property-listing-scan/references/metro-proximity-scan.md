# Metro/landmark proximity scan on 591 listings (e.g. 頂加四樓公寓 ≤800m 捷運)

Recipe for any task of the shape: 591 正常銷售 × floor/type/keyword filter × straight-line distance ≤ N m to transit stations or landmarks.

## Pipeline order (proven)
1. **Scan list tier**: BFF `sale/list` with price bands (e.g. 0-600/600-1200/.../2400-3000 萬) → jsonl of all Taipei listings. Keep `houseid,title,floor,shape_name,price,section_name`.
2. **Floor pre-filter on list string**: list `floor` looks like `4樓/共4樓` or `頂層加蓋/共4F`. Use a broad regex (`^(.+?)/(?:共)?(\d+)F` family) to keep candidates whose TOTAL floors match the target; strict `^(\d+)F/(\d+)F$` alone loses `共4F`/頂層 variants. Final floor truth comes from the detail tier.
3. **Detail tier**: `https://bff-house.591.com.tw/v1/web/sale/detail?id=<houseid>`.
   - Authoritative floor: `ware.floor` / `ware.allfloor`.
   - Seller description text = top-level **`remark`** (HTML-stripped), NOT `description` (that is metadata boilerplate). Keyword-hunt (頂加/鼎加/鼎佳/頂佳/頂家/頂層加蓋/加蓋) over title + remark; record the original wording snippet, and split strong (頂加-family) vs weak (bare 加蓋) hits — flag weak ones for human review instead of dropping them.
4. **Distance tier**: Haversine object coords → station coords, threshold filter. Object coords = 591 detail-page lat/lng pin.
5. **Dedupe physical units by (lat,lng) rounded to ~5dp + price + 權狀坪**, NOT by address string — 591 addresses often stop at 巷 level and over-merge different units on the same lane. Keep the min-distance listing as representative, count `n_list` duplicates.
6. Output: PDF (reportlab MSJH, see pdf skill pitfalls) + Leaflet HTML + KML; copy to `~/HousePurchase/`.

## Station coordinate sourcing
- **Canonical station file first: `~/CommonTasks/mrt/mrt_stations.csv`（北捷站 WGS84，OSM 驗證過；重建法見 `references/mrt-station-distance-map.md`）. Never rebuild a station list per task from scratch** — copy it and adjust a per-task `scope` flag (e.g. include 貓空纜車, exclude 機場捷運/文湖線 per user's answer). Building an ad-hoc wiki/Nominatim list duplicates verified data, drops stations the canonical file has, and silently changes distance results between tasks.
- Only if a station that must exist is missing from the canonical file: zh.wikipedia `generator=categorymembers` on per-line station categories (`Category:淡水信義線車站` etc.) with `prop=coordinates`, gaps via Nominatim (`捷運X站 台北市`) — then append the verified station back into the canonical CSV, not just the task dir. Overpass is WAF-blocked from this host; don't spend cycles there.
- **Verify existence/opening status of every station that actually becomes a nearest-station hit** with web_search before trusting or excluding it. Both directions bite: newly opened stations exist that model knowledge predates, and under-construction/planned stations sit in the same wiki categories and must be excluded.
- Airport MRT / non-metro lines (文湖、環線、貓空纜車): confirm scope with the user once, then record the decision in the filter script comment.
- Name traps: entries ending 車 (台北車站), duplicate 站/車站 records — dedupe by name after normalizing.

## Geo audit (catches 591 pin drift)
Audit each result's pin against the data.taipei door pool lane centroids (`/mnt/d/h-data/geo/tpe_door_202611.csv`, columns include `街路段` NOT `道路段`; centroid by (鄉鎮市區代碼, 街路段, 巷); TM2 EPSG:3826 → WGS84 via pyproj). If geocoded address differs from the 591 pin by >1200 m, replace with the lane centroid and mark the entry (`geo_method`) — never silently ship a drifted pin, and never fall back to district centroids.

## Reporting
Per-entry fields: 591 掛牌代碼 (permanent id, no sequential numbering), address incl. 巷, 權狀坪, 總價/每坪, 樓層/總樓層, quoted original keyword wording, nearest station + straight-line metres (+ second-nearest if ≤2 km), 591 link. Group by nearest station. Note 違建 risk rather than filtering on it — the user decides. No-markdown txt only where that task family demands it; PDF+map for proximity scans.
