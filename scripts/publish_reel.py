#!/usr/bin/env python3
"""Publish the next unpublished reel from reels/reels.json to Instagram.

reels.json: [{"n": 1, "file": "reel01.mp4", "caption": "..."}, ...]
Env: IG_TOKEN, IG_USER_ID, MEDIA_BASE_URL, ONLY (optional reel number).
Keeps reels/published.txt so each reel goes out once.
"""
import json, os, sys, time, urllib.parse, urllib.request

API = "https://graph.facebook.com/v27.0"  # Instagram API with Unified Login
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ["IG_TOKEN"]
UID = os.environ["IG_USER_ID"]
BASE = os.environ["MEDIA_BASE_URL"].rstrip("/")
LOG = os.path.join(ROOT, "reels", "published.txt")

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    req = urllib.request.Request(url + "?" + data.decode()) if method == "GET" else urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error on {path}: {e.code} {e.read().decode()[:500]}")

def main():
    reels = json.load(open(os.path.join(ROOT, "reels", "reels.json"), encoding="utf-8"))
    done = set()
    if os.path.exists(LOG):
        done = {int(x) for x in open(LOG).read().split() if x.strip()}
    only = os.environ.get("ONLY", "").strip()
    todo = [r for r in reels if (int(only) == r["n"] if only else r["n"] not in done)]
    if not todo:
        print("Nothing left to publish."); return
    r = todo[0]
    print(f"Publishing reel #{r['n']}: {r['file']}")
    c = call("POST", f"{UID}/media", media_type="REELS", share_to_feed="true",
             video_url=f"{BASE}/reels/{urllib.parse.quote(r['file'])}", caption=r.get("caption", ""),
             thumb_offset=str(r.get("thumb_offset_ms", 2000)))  # cover = frame at 2s (first frame is black)
    for _ in range(40):  # up to ~20 min of video processing
        st = call("GET", c["id"], fields="status_code,status")
        print("status:", st)
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit(f"reel container failed: {st}")
        time.sleep(30)
    else:
        sys.exit("reel not processed in time")
    if os.environ.get("DRY_RUN", "").strip().lower() in ("1", "true", "yes"):
        print("DRY RUN: Instagram processed the video fine; not publishing."); return
    res = call("POST", f"{UID}/media_publish", creation_id=c["id"])
    print("Published media id", res.get("id"))
    with open(LOG, "a") as f:
        f.write(f"{r['n']}\n")

if __name__ == "__main__":
    main()
