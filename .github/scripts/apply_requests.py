"""Moves merged files from requests/ into feeds.json."""
import glob, json, os
from datetime import datetime, timezone
from urllib.parse import urlparse


def key(url):
    """Same feed despite www, a trailing slash or capitals in the domain."""
    u = urlparse(url.strip())
    return (u.hostname or "").removeprefix("www.") + u.path.rstrip("/") + (f"?{u.query}" if u.query else "")


def apply(registry, request, now):
    feeds = registry["feeds"]
    if request["action"] == "status":
        for f in feeds:
            if f["id"] == request["feed_id"]:
                f["status"] = request["status"]
        return
    entry = request["entry"]
    entry["submission"]["approved_at"] = now
    for i, f in enumerate(feeds):
        if key(f["feed_url"]) == key(entry["feed_url"]):  # listed before: update it and keep its id
            entry["id"] = f["id"]
            feeds[i] = entry
            return
    base, n = entry["id"], 2
    while any(f["id"] == entry["id"] for f in feeds):
        entry["id"], n = f"{base}-{n}", n + 1
    feeds.append(entry)


def main():
    files = sorted(glob.glob("requests/*.json"))
    if not files:
        return
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open("feeds.json", encoding="utf-8") as f:
        registry = json.load(f)
    for path in files:
        with open(path, encoding="utf-8") as f:
            apply(registry, json.load(f), now)
    registry["updated_at"] = now
    with open("feeds.json", "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2, ensure_ascii=False)
        f.write("\n")
    for path in files:
        os.remove(path)


if __name__ == "__main__":
    main()
