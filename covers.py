"""Rebuilds the record list in index.html from Discogs, with cover links."""
import json, os, re, sys, time, urllib.request

USER = "Lulu98"
TOKEN = os.environ.get("DISCOGS_TOKEN") or sys.exit("Missing DISCOGS_TOKEN secret")
API = f"https://api.discogs.com/users/{USER}/collection"

def get(url):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Discogs token={TOKEN}",
        "User-Agent": "MyRecordCollectionApp/1.0"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    time.sleep(1.1)  # stay under the rate limit
    return data

def format_of(info):
    f = (info.get("formats") or [{}])[0]
    for short in ("LP", "EP", '7"', '12"'):
        if short in f.get("descriptions", []):
            return short
    return f.get("name", "")

def sort_key(r):
    return re.sub(r"^(The|A)\s+", "", r["artist"], flags=re.I).upper()

folders = {f["id"]: f["name"] for f in get(f"{API}/folders")["folders"]}
records, page, pages = [], 1, 1
while page <= pages:
    data = get(f"{API}/folders/0/releases?per_page=100&page={page}")
    pages = data["pagination"]["pages"]
    for item in data["releases"]:
        info = item["basic_information"]
        records.append({
            "artist": re.sub(r"\s*\(\d+\)$", "", info["artists"][0]["name"]),
            "title": info["title"],
            "format": format_of(info),
            "year": str(info.get("year") or ""),
            "folder": folders.get(item.get("folder_id"), "Uncategorized"),
            "cover": info.get("cover_image") or ""})
    page += 1

if not records:
    sys.exit("Discogs returned no records; index.html left unchanged")
records.sort(key=sort_key)
for num, r in enumerate(records, 1):
    r["num"] = num

with open("index.html", encoding="utf-8") as f:
    html = f.read()
line = "const DATA = " + json.dumps(records, ensure_ascii=False).replace("</", "<\\/") + ";"
html, found = re.subn(r"^const DATA = .*$", lambda m: line, html, count=1, flags=re.M)
if not found:
    sys.exit("Could not find the record list in index.html")
with open("index.html", "w", encoding="utf-8") as f:
    f.write(html)
print(len(records), "records,", sum(bool(r["cover"]) for r in records), "with covers")
