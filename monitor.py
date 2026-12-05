#!/usr/bin/env python3
"""GTA6 PC ports monitor v2: structured JSON out (changed repos + release notes + news with links)."""
import subprocess, json, os, re, urllib.request

STATE = os.environ.get("MONITOR_STATE", "state/state.json")

# Живые репы (дек 2026). Мёртвые (foxhound, cool_fox, mandy, xcl, Xbox2Windows,
# VIctory-RDNA, VIctory-NVIDIA, Codeberg-Darner) не опрашиваются.
REPOS = [
    ("github", "tyr0nsur/Darner"),
    ("github", "gamingwithhomie/larp"),
    ("github", "ToLIManl/VIctory-Hydra"),
    ("github", "lobomfz/VIctory-xmem"),
    ("github", "ReTerryDavis/ReVIctory"),
    ("github", "Keel62155/VIctoryUnified"),
    ("github", "pablogonz12/Scarlight"),
    ("github", "Kemerd/Broadside-RT"),
    ("github", "kalinizer/victory-polaris"),
    ("github", "skornuta/victory-stas"),
    ("github", "IAmNotSiob/leonida-ce"),
]
# Официальный CNF/larp репо скрыт; релизы зеркалятся на git.gtahub.st
EXTRA = [("gtahub", "recklessfish/CNF-Larp")]

def gtahub_latest(repo):
    import html as _html
    req = urllib.request.Request(f"https://git.gtahub.st/{repo}/releases",
                                 headers={"User-Agent": "Mozilla/5.0"})
    txt = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace")
    tags = sorted(set(re.findall(r"releases/tag/(v2026\.[0-9.\-A-Za-z]+)", txt)))
    return tags[-1] if tags else None

def latest_tag(platform, repo):
    if platform == "gtahub":
        try:
            return gtahub_latest(repo), None
        except Exception:
            return None, None
    url = f"https://github.com/{repo}.git"
    p = subprocess.run(["git", "ls-remote", "--tags", url],
                       capture_output=True, text=True, timeout=90)
    if p.returncode != 0:
        return None, None
    tags = sorted({ln.split("refs/tags/")[-1] for ln in p.stdout.splitlines()
                   if "refs/tags/" in ln and not ln.endswith("^{}")})
    return (tags[-1] if tags else None), None

def release_notes(platform, repo, tag):
    # последняя заметка релиза: GitHub API / зеркальная страница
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
                f"https://git.gtahub.st/{repo}/releases/tag/{tag}",
                headers={"User-Agent": "Mozilla/5.0"})
            txt = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace")
            txt = re.sub(r"<script.*?</script>", "", txt, flags=re.S)
            txt = re.sub(r"<[^>]+>", " ", txt)
            txt = re.sub(r"\s+", " ", txt)
            return txt[:1200], f"https://git.gtahub.st/{repo}/releases/tag/{tag}"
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

for platform, repo in REPOS + EXTRA:
    tag, _ = latest_tag(platform, repo)
    current[f"{platform}:{repo}"] = tag
    old = old_state.get(f"{platform}:{repo}")
    if tag and old and tag != old:
        notes, url = release_notes(platform, repo, tag)
        changed.append({"repo": repo, "platform": platform, "old": old, "new": tag, "notes": notes, "url": url})
    elif tag and not old:
        # первая встреча: не новость, просто фиксируем в state
        pass

result = {"changed": changed, "current": current, "news": fetch_news()}
json.dump(result, open(STATE, "w", encoding="utf-8"), ensure_ascii=False)
json.dump({"changed": changed, "news": result["news"]}, open(RESULT_OUT := os.environ.get("MONITOR_RESULT", "state/result.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(json.dumps({"changed_count": len(changed), "news_count": len(result["news"])}, ensure_ascii=False))
