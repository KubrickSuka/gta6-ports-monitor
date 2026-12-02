#!/usr/bin/env python3
"""GTA6 PC ports monitor v2: structured JSON out (changed repos + release notes + news with links)."""
import subprocess, json, os, re, urllib.request

STATE = os.environ.get("MONITOR_STATE", "state/state.json")

REPOS = [
    ("codeberg", "TrustNo1-Coder/Darner"),
    ("github", "readmet3xt-lab/foxhound"),
    ("github", "ToLIManl/VIctory-Hydra"),
    ("github", "lobomfz/VIctory-xmem"),
    ("github", "ReTerryDavis/ReVIctory"),
    ("github", "DoubleGhosty/cool_fox"),
    ("github", "kylepelham/El1xr"),
    ("github", "ProjectLeonida/mandy"),
    ("github", "IAmNotSiob/leonida-ce"),
    ("github", "XaviFortes/VIctory-RDNA"),
    ("github", "caiocpl/victory-low-end"),
    ("github", "vix0e0e/VIctory-LITE"),
    ("github", "R0Y00/Xbox2Windows"),
    ("github", "xcl-dev/xcl"),
    ("github", "Freminet/ScarlettX"),
    ("github", "pragyaangaur/VIctory-macOS"),
]

def latest_tag(platform, repo):
    url = (f"https://codeberg.org/{repo}.git" if platform == "codeberg"
           else f"https://github.com/{repo}.git")
    p = subprocess.run(["git", "ls-remote", "--tags", url],
                       capture_output=True, text=True, timeout=90)
    if p.returncode != 0:
        return None, None
    tags = sorted({ln.split("refs/tags/")[-1] for ln in p.stdout.splitlines()
                   if "refs/tags/" in ln and not ln.endswith("^{}")})
    return (tags[-1] if tags else None), None

def release_notes(platform, repo, tag):
    # последняя заметка релиза: GitHub API / Codeberg API
    try:
        if platform == "github":
            req = urllib.request.Request(
                f"https://api.github.com/repos/{repo}/releases",
                headers={"User-Agent": "monitor"})
            data = json.loads(urllib.request.urlopen(req, timeout=30).read())
            if data:
                body = (data[0].get("body") or "").strip()
                url = data[0].get("html_url") or ""
                return (body[:1200] + ("…" if len(body) > 1200 else "")) if body else None, url
        else:
            req = urllib.request.Request(
                f"https://codeberg.org/api/v1/repos/{repo}/releases?limit=1",
                headers={"User-Agent": "monitor"})
            data = json.loads(urllib.request.urlopen(req, timeout=30).read())
            if data:
                body = (data[0].get("body") or "").strip()
                return (body[:1200] + ("…" if len(body) > 1200 else "")) if body else None, None
    except Exception:
        pass
    return None, None

def fetch_news():
    out = []
    try:
        req = urllib.request.Request("https://gta6pc.buzz/blog/topic/release-news/",
                                     headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace")
        # заголовки со ссылками
        for m in re.finditer(r'<h[23][^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S):
            out.append({"title": re.sub(r"<[^>]+>", "", m.group(2)).strip(), "url": m.group(1)})
        if not out:
            for m in re.findall(r'<h[23][^>]*>(.*?)</h[23]>', html, re.S)[:12]:
                title = re.sub(r"<[^>]+>", "", m).strip()
                if title:
                    out.append({"title": title, "url": None})
        # ссылки на статьи
        links = re.findall(r'href="(https://gta6pc\.buzz/blog/[^"]+)"', html)
        seen = set()
        links = [l for l in links if not (l in seen or seen.add(l))]
        for i, item in enumerate(out):
            if i < len(links) and links[i] not in ("https://gta6pc.buzz/blog/topic/release-news/",):
                item["url"] = links[i]
    except Exception as e:
        out.append({"title": f"NEWS ERROR {e}", "url": None})
    return out

changed, current = [], {}
old_state = {}
if os.path.exists(STATE):
    try: old_state = json.load(open(STATE, encoding="utf-8"))
    except Exception: pass

for platform, repo in REPOS:
    tag, _ = latest_tag(platform, repo)
    current[f"{platform}:{repo}"] = tag
    old = old_state.get(f"{platform}:{repo}")
    if tag and old and tag != old:
        notes, url = release_notes(platform, repo, tag)
        changed.append({"repo": repo, "platform": platform, "old": old, "new": tag, "notes": notes, "url": url})
    elif tag and not old:
        changed.append({"repo": repo, "platform": platform, "old": None, "new": tag, "notes": None, "url": None,
                        "first_seen": True})

result = {"changed": changed, "current": current, "news": fetch_news()}
json.dump(result, open(STATE, "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"changed": changed, "news": result["news"]}, open(RESULT_OUT := os.environ.get("MONITOR_RESULT", "state/result.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(json.dumps({"changed_count": len(changed), "news_count": len(result["news"])}, ensure_ascii=False))
