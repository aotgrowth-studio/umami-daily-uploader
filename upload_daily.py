"""Upload the next queued Umami Daily short to YouTube as public.

Queue lives in queue.json: a list of objects, newest day first, each one:
  {"file": "videos/0001-bao-dumplings.mp4",
   "title": "...", "description": "...", "tags": ["...", "..."]}

State lives in posted.json: the list of queue entries already published, oldest first.
The workflow commits both files back after each run so the queue drains exactly once.

Secrets come from env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Nothing secret is printed.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

QUEUE = "queue.json"
POSTED = "posted.json"
PRIVACY = os.environ.get("PRIVACY", "public")

for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"):
    if not os.environ.get(k):
        print("missing secret", k, "- skipping upload")
        sys.exit(0)


def post(url, data, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method="POST")
    try:
        return urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read()[:400].decode("utf8", "replace"))
        raise


def token():
    body = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    return json.load(post("https://oauth2.googleapis.com/token", body))["access_token"]


def load(path, default):
    if not os.path.exists(path):
        return default
    with open(path) as fh:
        return json.load(fh)


queue = load(QUEUE, [])
if not queue:
    print("queue is empty, nothing to post today")
    sys.exit(0)

item = queue[0]
path = item["file"]
if not os.path.exists(path):
    print("missing video file:", path)
    sys.exit(1)

tok = token()
size = os.path.getsize(path)
body = {
    "snippet": {
        "title": item["title"][:100],
        "description": item["description"],
        "tags": item.get("tags", []),
        "categoryId": item.get("categoryId", "26"),
    },
    "status": {
        "privacyStatus": PRIVACY,
        "selfDeclaredMadeForKids": False,
        # Declares synthetic / altered media, the same thing as the "AI use" switch in Studio.
        "containsSyntheticMedia": True,
    },
}
init = post(
    "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
    json.dumps(body).encode(),
    {
        "Authorization": "Bearer " + tok,
        "Content-Type": "application/json; charset=UTF-8",
        "X-Upload-Content-Length": str(size),
        "X-Upload-Content-Type": "video/mp4",
    },
)
with open(path, "rb") as fh:
    data = fh.read()
req = urllib.request.Request(init.headers["Location"], data=data, headers={"Content-Type": "video/mp4"}, method="PUT")
res = json.load(urllib.request.urlopen(req, timeout=900))
print("uploaded", item["title"], "->", "https://www.youtube.com/shorts/" + res["id"], "status", res["status"]["privacyStatus"])

posted = load(POSTED, [])
posted.append({
    "title": item["title"],
    "video_id": res["id"],
    "uploaded_at": res["snippet"]["publishedAt"] if "publishedAt" in res.get("snippet", {}) else "",
})
with open(POSTED, "w") as fh:
    json.dump(posted, fh, indent=1)
queue.pop(0)
with open(QUEUE, "w") as fh:
    json.dump(queue, fh, indent=1)
print("queue left:", len(queue))
