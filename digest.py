#!/usr/bin/env python3
"""digest.py: превращает result.json в человеко-понятную русскую сводку через LLM, шлёт в Telegram."""
import json, os, sys, urllib.request, urllib.parse

state_dir = os.environ.get("MONITOR_STATE_DIR", "state")
result = json.load(open(f"{state_dir}/result.json", encoding="utf-8"))
if os.environ.get("FORCE_NOTIFY") == "1" and not result.get("changed"):
    result["changed"] = [{"repo": "ТЕСТ ДОСТАВКИ", "platform": "-", "old": "-", "new": "-",
                          "notes": "Проверка канала мониторинга: если ты это видишь — GitHub Actions монитор доставляет сводки.", "url": None}]
elif not result.get("changed") and not any(n.get("title") for n in result.get("news", [])):
    print("nothing to report"); sys.exit(0)

CONFIG = ("Конфигурация пользователя: ПК i5-10400F (6 ядер, 12 потоков), RTX 3050 8 ГБ VRAM, 16 ГБ ОЗУ, "
          "Windows 11. Играет в неофициальный PC-порт GTA 6: основной раннер larp (CNF, installed в "
          "X:\\GTA.6.Recomp-InsaneRamZes\\larp, v2026.12.05, Series S 720p, DLSS, кап 30 fps), запасной — "
          "darner v2026.12.04.01. Память — главное узкое место (8 ГБ VRAM + 16 ГБ ОЗУ, RAM забивается). "
          "Эксперименты с настройками свёрнуты; менять что-то советуй только при реальной выгоде. "
          "Мёртвые/удалённые репы (DMCA) не упоминай.")

SYSTEM = (f"Ты — ассистент, который пишет компактные новости-сводки в Telegram для пользователя. {CONFIG}\n"
          "Правила: 1) Пиши по-русски, простым понятным языком, без канцелярита. "
          "2) Каждое изменение сборки объясни: что нового, почему это может быть важно ИМЕННО для его конфигурации "
          "(низкий VRAM, низкая RAM, NVIDIA 30-серия — DLSS доступен, FSR фреймген доступен; AMD-специфичное помечай как неприменимое). "
          "3) Новости переведи на русский, приложи ссылку в конце каждой. "
          "4) Если релизная заметка техническая — вытащи суть человеческим языком. "
          "5) Формат Telegram HTML (<b>, <i>, <code>), ссылки как <a href='...'>текст</a>. "
          "6) Компактно: без воды, максимум 2500 символов. "
          "7) Если в данных ничего интересного для этой конфигурации — так и скажи кратко.")

payload = json.dumps({"changed": result.get("changed"), "news": result.get("news")}, ensure_ascii=False)

key = open(os.path.expanduser(os.environ.get("OR_KEY_FILE", "~/.gta6mon_or_key"))).read().strip()
body = json.dumps({
    "model": os.environ.get("OR_MODEL", "z-ai/glm-5.3-flash"),
    "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "Данные мониторинга (JSON):\n" + payload[:15000]},
    ],
}).encode()
req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=body,
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
resp = json.loads(urllib.request.urlopen(req, timeout=120).read())
text = resp["choices"][0]["message"]["content"]

tgid = open(os.path.expanduser(os.environ.get("TG_CHAT_FILE", "~/.gta6mon_tgchat"))).read().strip()
tgkey = open(os.path.expanduser(os.environ.get("TG_KEY_FILE", "~/.gta6mon_tgkey"))).read().strip()
data = urllib.parse.urlencode({"chat_id": tgid, "text": text, "parse_mode": "HTML",
                               "disable_web_page_preview": "true"}).encode()
resp_tg = urllib.request.urlopen(f"https://api.telegram.org/bot{tgkey}/sendMessage", data=data, timeout=30)
tg = json.loads(resp_tg.read().decode())
print("digest sent, chars:", len(text))
print("TG DELIVERY:", json.dumps({"ok": tg.get("ok"), "chat": (tg.get("result") or {}).get("chat"),
                                   "msg_id": (tg.get("result") or {}).get("message_id")}, ensure_ascii=False))
print("TG CHAT_ID_LEN:", len(tgid), "TG KEY_PREFIX:", tgkey[:8])
