#!/usr/bin/env python3
"""Publish the next unpublished carousel from posts/posts.json to Instagram.

Env: IG_TOKEN (Instagram User access token with instagram_content_publish),
     MEDIA_BASE_URL (public base URL where posts/ is served, e.g. raw.githubusercontent.com/...),
     ONLY (optional post number to publish, for a test).
Keeps posts/published.txt (one post number per line) so each post goes out once.
"""
import json, os, sys, time, urllib.parse, urllib.request

API = "https://graph.facebook.com/v27.0"  # Instagram API with Unified Login
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN = os.environ["IG_TOKEN"]
BASE = os.environ["MEDIA_BASE_URL"].rstrip("/")
LOG = os.path.join(ROOT, "posts", "published.txt")

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error on {path}: {e.code} {e.read().decode()[:500]}")

def wait_ready(cid):
    for _ in range(10):
        st = call("GET", cid, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            sys.exit(f"container {cid} status {st}")
        time.sleep(20)
    sys.exit(f"container {cid} not ready in time")

def main():
    posts = json.load(open(os.path.join(ROOT, "posts", "posts.json"), encoding="utf-8"))
    done = set()
    if os.path.exists(LOG):
        done = {int(x) for x in open(LOG).read().split() if x.strip()}
    only = os.environ.get("ONLY", "").strip()
    todo = [p for p in posts if (int(only) == p["n"] if only else p["n"] not in done)]
    if not todo:
        print("Nothing left to publish."); return
    p = todo[0]
    uid = os.environ.get("IG_USER_ID", "").strip()
    if not uid:
        accts = call("GET", "me/assigned_instagram_accounts").get("data", [])
        if not accts:
            sys.exit("No Instagram account is shared with this token.")
        uid = accts[0]["id"]
    print(f"Publishing #{p['n']} to IG account {uid}: {p['question']}")
    children = []
    for s in p["slides"]:
        c = call("POST", f"{uid}/media", image_url=f"{BASE}/posts/{s}", is_carousel_item="true")
        wait_ready(c["id"]); children.append(c["id"])
    car = call("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(children), caption=p["caption"])
    wait_ready(car["id"])
    res = call("POST", f"{uid}/media_publish", creation_id=car["id"])
    print("Published media id", res.get("id"))
    with open(LOG, "a") as f:
        f.write(f"{p['n']}\n")

if __name__ == "__main__":
    main()
