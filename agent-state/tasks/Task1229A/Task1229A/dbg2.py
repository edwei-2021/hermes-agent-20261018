import zipfile, csv, io, collections, json
z = "/mnt/d/h-data/lvr-cache/season/115S3.zip"
with zipfile.ZipFile(z) as zf:
    names = zf.namelist()
    pref = collections.Counter(n.split("_")[0] for n in names)
    print("prefixes:", dict(pref))
    build = [n for n in names if "land" in n][:30]
    print("land-ish:", build[:30])
    # find Tainan: any csv whose first data row district looks Tainan (東區/善化區/新營區)
    for n in names:
        if not n.endswith(".csv"):
            continue
        raw = zf.read(n).decode("utf-8-sig", "replace")
        first = raw.split("\n", 2)[1] if "\n" in raw else ""
        for town in ("善化區", "新營區", "麻豆區", "佳里區", "白河區"):
            if town in first or town in raw[:20000]:
                print("CANDIDATE TAINAN:", n, "town", town)
                break
    # count 建物型態 in a Tainan candidate
