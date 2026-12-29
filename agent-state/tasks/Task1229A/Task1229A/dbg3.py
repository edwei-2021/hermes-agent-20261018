import zipfile, csv, io, collections, json
with zipfile.ZipFile("/mnt/d/h-data/lvr-cache/season/115S3.zip") as zf:
    raw = zf.read("d_lvr_land_a.csv").decode("utf-8-sig", "replace")
    rd = csv.DictReader(io.StringIO(raw))
    print("cols:", rd.fieldnames)
    c = collections.Counter(); n = 0; sample = None
    for row in rd:
        n += 1
        c[row.get("建物型態")] += 1
        if row.get("建物型態") == "公寓(5樓含以下無電梯)" and sample is None:
            sample = row
    print("rows:", n, "公寓:", c.get("公寓(5樓含以下無電梯)"))
    print("top:", c.most_common(6))
    if sample:
        print("sample:", {k: sample[k] for k in ("編號", "土地位置建物門牌", "交易年月日", "建物移轉總面積平方公尺", "土地建物現價", "移轉層次", "總樓層數") if k in sample})
