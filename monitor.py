import subprocess

# Мёртвые/DMCA репы удалены из списка (не мониторим то, что не обновится):
# trustno1-coder/VIctory-NVIDIA (→ Darner на Codeberg), advantyx/VIctyx,
# ProjectLeonidaL/leonida, ThatRecompDev/five-star-recomp
REPOS = [
    # Основной путь пользователя: Darner (Codeberg) — ex-VIctory-NVIDIA
    "readmet3xt-lab/foxhound",
    # Живые VIctory-форки
    "ToLIManl/VIctory-Hydra",
    "DoubleGhosty/cool_fox",
    "ReTerryDavis/ReVIctory",
    "lobomfz/VIctory-xmem",
    "Kemerd/Broadside-RT",
    "Keel62155/VIctoryUnified",
    "vix0e0e/VIctory-LITE",
    "caiocpl/victory-low-end",
    "MRSEEO/VIctory-Intel-Arc",
    "Dxhiio/VIctory-Belobug-AMD",
    "kalinizer/victory-polaris",
    "skornuta/victory-stas",
    "uiliannn/VitoriaBr2.0",
    "Slaktarn700/SlaktarnVI",
    "ka1qux/BRVIctory-ka1qux",
    "Spaghetih/victory-sley-fork",
    #Leonida / others
    "ProjectLeonida/mandy",
    "IAmNotSiob/leonida-ce",
    # compatibility layers / recomp
    "xcl-dev/xcl",
    "R0Y00/Xbox2Windows",
    "Frollir/americas-recomp",
    "Freminet/ScarlettX",
    "pablogonz12/Scarlight",
    "OpenCommunityEdition/OpenScarlett",
    "SebSilent/vilkan",
    "XaviFortes/VIctory-RDNA",
    # обратно под наблюдением (могут вернуться)
    "kylepelham/El1xr",
    "pragyaangaur/VIctory-macOS",
]

# (platform, repo) — github по умолчанию
REPOS_M = [("codeberg", "TrustNo1-Coder/Darner")] + [("github", r) for r in REPOS]

for platform, repo in REPOS_M:
    url = (f"https://codeberg.org/{repo}.git" if platform == "codeberg"
           else f"https://github.com/{repo}.git")
    try:
        p = subprocess.run(["git", "ls-remote", "--tags", url],
                           capture_output=True, text=True, timeout=60)
        if p.returncode != 0 and ("timed out" in p.stderr or not p.stderr):
            # повтор на сетевом сбое — чтобы не всплывали ложные изменения
            p = subprocess.run(["git", "ls-remote", "--tags", url],
                               capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            err = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else str(p.returncode)
            print(f"{repo}: ERROR {err}")
            continue
        tags = sorted({ln.split("refs/tags/")[-1] for ln in p.stdout.splitlines()
                       if "refs/tags/" in ln and not ln.endswith("^{}")})
        if tags:
            print(f"{repo}: {len(tags)} tags, latest: {', '.join(tags[-5:])}")
        else:
            print(f"{repo}: no tags")
    except Exception as e:
        print(f"{repo}: ERROR {e}")

# --- Новости портов (заголовки интересных сборок/апдейтов) ---
import urllib.request, re
NEWS = [
    ("gta6pc.buzz", "https://gta6pc.buzz/blog/topic/release-news/"),
]
try:
    for name, url in NEWS:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace")
        titles = re.findall(r"<h[23][^>]*>(.*?)</h[23]>", html, re.S)[:12]
        clean = [re.sub(r"<[^>]+>", "", t).strip() for t in titles]
        clean = [c for c in clean if c]
        print(f"NEWS {name}: " + " | ".join(clean[:10]))
except Exception as e:
    print(f"NEWS: ERROR {e}")
