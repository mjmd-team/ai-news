#!/usr/bin/env python3
"""Send new AI news to the user's Telegram bot chat.

Two outputs of the user's other agent are forwarded, email is ignored:
1. New rows in the "AI News Sent Log" sheet (tab "Sent Log").
2. New MP3 files in the "AI News Audio" Google Drive folder.

State (seen row keys and audio file IDs) lives in state.json beside this
script. With --init, everything current is marked seen and nothing is sent.
News messages go first, then the audio summary, matching production order.
"""
import argparse, fcntl, hashlib, html, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state.json"
DOWNLOADS = HERE / "downloads"
SPREADSHEET_ID = "18LBLoAAZgSTJbYqTwMZo25usmn4ceHVnsuUaU67BgKg"
AUDIO_FOLDER_ID = "1K_pNcjQDTkNL2BBLQgTn6LSJboqr2NNN"
CHAT_ID = "84141293"
GROUP_ID = "-1005688383001"
TOPIC_NEWS = "4"
TOPIC_CHAT = "5"
TOPIC_IMPORTANT = "6"
TOPIC_AUDIO = "7"
TOPIC_FREE = "26"
CATEGORY_TOPICS = {
    "مدل‌های آنلاین / API": "11",
    "مدل‌های لوکال / متن‌باز": "12",
    "ایجنت‌ها و ابزارهای کاربردی": "13",
    "کسب‌وکار، سیاست و امنیت": "14",
    "قابلیت‌های آزمایشی و لو رفته": "15",
    "پژوهش و مقالات": "16",
}
TELEGRAM = Path.home() / "workspace/custom-connectors/custom.telegram/bin/telegram.py"
GWS = "/opt/hatch/bin/hatch_gws_cli"

def run_json(cmd, timeout=180):
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=True)
    return json.loads(out.stdout)

def row_key(row):
    basis = (row[5] if len(row) > 5 else "") + "|" + (row[4] if len(row) > 4 else "")
    if not basis.strip("|"):
        basis = "|".join(row)
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()

def fetch_rows():
    """Return [(sheet_row_number, row), ...] for data rows with a title."""
    data = run_json([GWS, "sheets", "spreadsheets", "values", "get",
                     "--params", json.dumps({"spreadsheetId": SPREADSHEET_ID,
                                             "range": "Sent Log!A1:J1000"})])
    values = data.get("values", [])
    return [(i + 2, r) for i, r in enumerate(values[1:])
            if len(r) >= 5 and r[4].strip()]

# PersonalTag values, exactly as stored in column I (no emoji in the sheet).
TAGS = [
    ("imp", "مهم", "⭐"),
    ("comfy", "تست ComfyUI", "🧪"),
    ("later", "بررسی بعدی", "🔖"),
    ("archive", "آرشیو", "🗄"),
]
TAG_BY_CODE = {code: value for code, value, _ in TAGS}

def buttons_for(row, current_tag="", back=False):
    key = row_key(row)[:16]
    buttons = []
    for code, value, emoji in TAGS:
        label = f"✅ {value} (فعال)" if value == current_tag else f"{emoji} {value}"
        buttons.append({"text": label, "callback_data": f"tag:{key}:{code}"})
    keyboard = [buttons[:2], buttons[2:]]
    if back:
        keyboard.append([{"text": "⬅️ بازگشت به منو", "callback_data": "menu:main"}])
    return {"inline_keyboard": keyboard}

def reply_keyboard():
    return {
        "keyboard": [
            [{"text": "📊 گزارش"}, {"text": "🔍 فیلتر"}],
            [{"text": "📰 آخرین خبرها"}, {"text": "⭐ مهم‌ها"}],
            [{"text": "🔎 جست‌وجو"}, {"text": "🤖 گفت‌وگو با Muse"}],
        ],
        "resize_keyboard": True,
        "is_persistent": True,
    }

def bottom_keyboard(rows_of_buttons):
    return {"keyboard": [[{"text": label} for label in row]
                         for row in rows_of_buttons],
            "resize_keyboard": True, "is_persistent": True}

UI_STATE = HERE / "bot_ui_state.json"

def load_ui_state():
    try:
        return json.loads(UI_STATE.read_text())
    except Exception:
        return {"view": "main"}

def save_ui_state(state):
    UI_STATE.write_text(json.dumps(state, ensure_ascii=False))

def send_bottom(text, keyboard):
    telegram(["sendMessage", "--chat-id", CHAT_ID, "--text", text,
              "--parse-mode", "HTML",
              "--reply-markup", json.dumps(keyboard, ensure_ascii=False)])

def categories_of(rows):
    categories = []
    for _, r in rows:
        if r[1] not in categories:
            categories.append(r[1])
    return categories

def filter_keyboard(rows):
    tag_labels = [f"{emoji} {value}" for _, value, emoji in TAGS]
    cat_labels = [f"🏷 {cat}" for cat in categories_of(rows)]
    buttons = [tag_labels[:2], tag_labels[2:]]
    buttons += [cat_labels[i:i + 2] for i in range(0, len(cat_labels), 2)]
    buttons.append(["⬅️ بازگشت"])
    return bottom_keyboard(buttons)

def list_keyboard(matched, start=0, page=0, total_pages=1):
    buttons = []
    for i, (_, r) in enumerate(matched, start + 1):
        title = r[9].strip() if len(r) > 9 and r[9].strip() else r[4]
        short = title if len(title) <= 38 else title[:37] + "…"
        buttons.append([f"{i}. {short}"])
    nav = []
    if page > 0:
        nav.append("⏮ صفحه قبل")
    if page < total_pages - 1:
        nav.append("صفحه بعد ⏭")
    if nav:
        buttons.append(nav)
    buttons.append(["⬅️ بازگشت"])
    return bottom_keyboard(buttons)

def news_keyboard(current_tag):
    labels = []
    for _, value, emoji in TAGS:
        labels.append(f"✅ {value} (فعال)" if value == current_tag
                      else f"{emoji} {value}")
    return bottom_keyboard([labels[:2], labels[2:], ["⬅️ بازگشت"]])

def set_personal_tag(sheet_row, value):
    """Write only column I (PersonalTag); never touch A:H."""
    run_json([GWS, "sheets", "spreadsheets", "values", "update",
              "--params", json.dumps({
                  "spreadsheetId": SPREADSHEET_ID,
                  "range": f"Sent Log!I{sheet_row}",
                  "valueInputOption": "RAW",
              }),
              "--json", json.dumps({"values": [[value]]})])

def fetch_audio():
    data = run_json([GWS, "drive", "files", "list", "--params", json.dumps({
        "q": f"'{AUDIO_FOLDER_ID}' in parents and trashed=false and mimeType='audio/mpeg'",
        "pageSize": 50, "orderBy": "createdTime",
        "fields": "files(id,name,mimeType,createdTime,size)",
    })])
    return data.get("files", [])

RLM = "\u200f"

def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy, gy = 979, gy - 1600
    else:
        jy, gy = 0, gy - 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100
            + (gy2 + 399) // 400 - 80 + gd + g_d_m[gm - 1])
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm, jd = 1 + days // 31, 1 + days % 31
    else:
        jm, jd = 7 + (days - 186) // 30, 1 + (days - 186) % 30
    return jy, jm, jd

def display_date(value):
    """Show sheet dates in Jalali, whether stored Gregorian or Jalali."""
    import re
    match = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", value or "")
    if not match:
        return value
    y, m, d = (int(part) for part in match.groups())
    if y > 1500:
        y, m, d = gregorian_to_jalali(y, m, d)
    return f"{y:04d}/{m:02d}/{d:02d}"

SECTION_MARKERS = [
    "چه شد", "اعداد و مقایسه کلیدی", "اعداد کلیدی", "ارتباط با اخبار قبلی",
    "چرا مهم است / کاربرد عملی", "چرا مهم است", "کاربرد عملی", "نگاه کوتاه من",
]

def split_summary(summary):
    """Split the analysis summary into its labelled sections."""
    import re
    pattern = "(" + "|".join(re.escape(m) for m in SECTION_MARKERS) + r")\s*[:：]"
    parts = re.split(pattern, summary)
    if len(parts) < 3:
        return [(None, summary.strip())]
    sections = []
    if parts[0].strip():
        sections.append((None, parts[0].strip()))
    for i in range(1, len(parts) - 1, 2):
        sections.append((parts[i], parts[i + 1].strip()))
    return sections

def format_news(row, current_tag=None):
    date, category, modality, source, title = (row + [""] * 5)[:5]
    url = row[5] if len(row) > 5 else ""
    summary = row[6] if len(row) > 6 else ""
    related = row[7] if len(row) > 7 else ""
    lines = [f"📰 <b>{html.escape(title)}</b>", ""]
    if category:
        lines.append(f"{RLM}🏷 دسته‌بندی: {html.escape(category)}")
    if modality:
        lines.append(f"{RLM}🎛 نوع محتوا: {html.escape(modality)}")
    if source:
        lines.append(f"{RLM}📌 منبع: {html.escape(source)}")
    if date:
        lines.append(f"{RLM}📅 تاریخ: {html.escape(display_date(date))}")
    if summary:
        lines += ["", "─────────────"]
        sections = split_summary(summary)
        tag_now = current_tag if current_tag is not None else (
            row[8].strip() if len(row) > 8 else "")
        priority = {"تست ComfyUI": ["کاربرد عملی", "چرا مهم است / کاربرد عملی"],
                    "مهم": ["چرا مهم است", "چرا مهم است / کاربرد عملی"],
                    }.get(tag_now, [])
        sections.sort(key=lambda s: priority.index(s[0])
                      if s[0] in priority else len(priority))
        for heading, text in sections:
            if heading:
                lines += ["", f"{RLM}<b>{html.escape(heading)}</b>"]
            lines.append(f"{RLM}{html.escape(text)}")
    if related:
        lines += ["", "─────────────", "", f"{RLM}🔗 <b>اخبار مرتبط</b>"]
        for item in related.split("؛"):
            item = item.strip()
            if item:
                lines.append(f"{RLM}• {html.escape(item)}")
    if url:
        lines += ["", f'{RLM}🔗 <a href="{html.escape(url, quote=True)}">منبع خبر</a>']
    tag = current_tag if current_tag is not None else (row[8].strip() if len(row) > 8 else "")
    if tag:
        lines += ["", f"{RLM}🏷 <b>تگ فعلی: {html.escape(tag)}</b>"]
    return "\n".join(lines)[:4000]

def telegram(cmd_args):
    out = subprocess.run([sys.executable, str(TELEGRAM)] + cmd_args,
                         capture_output=True, text=True, timeout=300)
    result = json.loads(out.stdout) if out.stdout.strip() else {}
    if not result.get("ok"):
        raise RuntimeError(f"Telegram {cmd_args[0]} failed: {out.stdout} {out.stderr}")
    return result

def send_audio(file_info):
    DOWNLOADS.mkdir(exist_ok=True)
    local = DOWNLOADS / file_info["name"]
    subprocess.run([GWS, "drive", "files", "get",
                    "--params", json.dumps({"fileId": file_info["id"], "alt": "media"}),
                    "--output", str(local)],
                   capture_output=True, text=True, timeout=300, check=True)
    stamp = file_info["name"].replace("_ai_news.mp3", "").replace("_", " ")
    caption = f"🎧 خلاصه صوتی خبرهای هوش مصنوعی\n{stamp}"
    try:
        result = telegram(["sendAudio", "--chat-id", GROUP_ID,
                         "--message-thread-id", TOPIC_AUDIO,
                         "--file", str(local),
                         "--caption", caption, "--title", "خلاصه صوتی خبرهای هوش مصنوعی"])
        # User 2026-12-31: delete from Drive after Telegram send.
        subprocess.run([GWS, "drive", "files", "delete",
                        "--params", json.dumps({"fileId": file_info["id"]})],
                       capture_output=True, text=True, timeout=120)
        return result
    finally:
        local.unlink(missing_ok=True)

def load_state():
    if STATE.exists():
        data = json.loads(STATE.read_text())
        return (set(data.get("seen", [])), set(data.get("seen_audio", [])),
                data.get("update_offset"))
    return set(), set(), None

def save_state(seen, seen_audio, update_offset=None):
    STATE.write_text(json.dumps(
        {"seen": sorted(seen), "seen_audio": sorted(seen_audio),
         "chat_id": CHAT_ID, "update_offset": update_offset},
        ensure_ascii=False))

def tag_of(row):
    return row[8].strip() if len(row) > 8 else ""

def menu_markup():
    return {"inline_keyboard": [
        [{"text": "📊 گزارش", "callback_data": "menu:report"},
         {"text": "🔍 فیلتر", "callback_data": "menu:filter"}],
        [{"text": "⭐ مهم‌ها", "callback_data": "list:imp"},
         {"text": "🧪 تست ComfyUI", "callback_data": "list:comfy"}],
        [{"text": "🔖 بررسی بعدی", "callback_data": "list:later"},
         {"text": "🗄 آرشیو", "callback_data": "list:archive"}],
        [{"text": "📰 آخرین خبرها", "callback_data": "list:latest"}],
    ]}

def filter_markup(rows):
    categories = []
    for _, r in rows:
        if r[1] not in categories:
            categories.append(r[1])
    tag_buttons = [{"text": f"{emoji} {value}", "callback_data": f"list:{code}"}
                   for code, value, emoji in TAGS]
    keyboard = [tag_buttons[:2], tag_buttons[2:]]
    cat_buttons = [{"text": f"🏷 {cat}", "callback_data": f"cat:{i}"}
                   for i, cat in enumerate(categories)]
    keyboard += [cat_buttons[i:i + 2] for i in range(0, len(cat_buttons), 2)]
    keyboard.append([{"text": "⬅️ بازگشت به منو", "callback_data": "menu:main"}])
    return {"inline_keyboard": keyboard}, categories

def report_text(rows):
    from collections import Counter
    tags = Counter(tag_of(r) or "بدون تگ" for _, r in rows)
    cats = Counter(r[1] for _, r in rows)
    latest = max((r[0] for _, r in rows), default="-")
    lines = [f"{RLM}📊 <b>گزارش خبرها</b>", "",
             f"{RLM}📰 کل خبرها: {len(rows)}",
             f"{RLM}📅 آخرین تاریخ خبر: {display_date(latest)}", "",
             f"{RLM}<b>بر اساس تگ</b>"]
    for _, value, emoji in TAGS:
        lines.append(f"{RLM}{emoji} {value}: {tags.get(value, 0)}")
    lines.append(f"{RLM}🏷 بدون تگ: {tags.get('بدون تگ', 0)}")
    lines += ["", f"{RLM}<b>بر اساس دسته‌بندی</b>"]
    for cat, count in cats.most_common():
        lines.append(f"{RLM}• {html.escape(cat)}: {count}")
    return "\n".join(lines)

def excerpt(row, limit=170):
    summary = row[6] if len(row) > 6 else ""
    sections = dict((h, t) for h, t in split_summary(summary) if h)
    tag = tag_of(row)
    preferred = (["کاربرد عملی", "چرا مهم است / کاربرد عملی", "چه شد"]
                 if tag == "تست ComfyUI" else
                 ["چرا مهم است", "چرا مهم است / کاربرد عملی", "چه شد"]
                 if tag == "مهم" else ["چه شد"])
    text = next((sections[h] for h in preferred if sections.get(h)),
                summary.strip())
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"

def list_view(title, matched, start=0):
    matched = sorted(matched, key=lambda item: item[1][0], reverse=True)[:10]
    lines = [f"{RLM}<b>{html.escape(title)}</b>", ""]
    if not matched:
        lines.append(f"{RLM}موردی نیست.")
    keyboard = []
    for i, (_, r) in enumerate(matched, start + 1):
        tag = f" · 🏷 {tag_of(r)}" if tag_of(r) else ""
        short_title = r[9].strip() if len(r) > 9 and r[9].strip() else r[4]
        lines.append(f"{RLM}<b>{i}. {html.escape(short_title)}</b>")
        lines.append(f"{RLM}📅 {display_date(r[0])}{html.escape(tag)}")
        lines.append("")
        short = r[4] if len(r[4]) <= 42 else r[4][:41] + "…"
        keyboard.append([{"text": f"📰 {short}",
                          "callback_data": f"news:{row_key(r)[:16]}"}])
    if matched:
        lines.append(f"{RLM}برای متن کامل و تغییر تگ، شماره خبر را از دکمه‌های پایین انتخاب کن.")
    keyboard.append([{"text": "⬅️ بازگشت به منو", "callback_data": "menu:main"}])
    return "\n".join(lines)[:4000], {"inline_keyboard": keyboard}

PAGE_SIZE = 5

def show_list(rows, title, matched, page=0):
    matched = sorted(matched, key=lambda item: item[1][0], reverse=True)
    total_pages = max(1, (len(matched) + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(max(page, 0), total_pages - 1)
    start = page * PAGE_SIZE
    page_items = matched[start:start + PAGE_SIZE]
    heading = f"{title} — صفحه {page + 1} از {total_pages}"
    text, _ = list_view(heading, page_items, start=start)
    save_ui_state({"view": "list", "title": title, "page": page,
                   "keys": [row_key(r)[:16] for _, r in matched]})
    send_bottom(text, list_keyboard(page_items, start=start, page=page,
                                    total_pages=total_pages))

GEMINI = Path.home() / "workspace/custom-connectors/custom.gemini/bin/gemini.py"

def gemini_answer(rows, question):
    """Answer from the news sheet via the free Gemini API (no Muse quota)."""
    tokens = [t for t in question.lower().split() if len(t) > 2]
    def score(row):
        haystack = " ".join(row[:10]).lower()
        return sum(haystack.count(t) for t in tokens)
    ranked = sorted(rows, key=lambda item: score(item[1]), reverse=True)
    relevant = [r for _, r in ranked if score(r) > 0][:12] or [r for _, r in rows[-12:]]
    context_lines = []
    for r in relevant:
        short = r[9].strip() if len(r) > 9 and r[9].strip() else r[4]
        context_lines.append(
            f"- عنوان کوتاه: {short} | تاریخ: {display_date(r[0])} | "
            f"دسته: {r[1]} | تگ: {tag_of(r) or 'ندارد'} | منبع: {r[3]}\n"
            f"  خلاصه: {(r[6] if len(r) > 6 else '')[:700]}\n"
            f"  لینک: {r[5] if len(r) > 5 else ''}")
    prompt = (
        "تو دستیار خبرهای هوش مصنوعی کاربر هستی. فقط بر اساس خبرهای زیر جواب بده؛ "
        "اگر جواب در خبرها نیست، صادقانه بگو. پاسخ فارسی، کوتاه و کاربردی باشد، "
        "حداکثر حدود ۱۵۰ کلمه. عنوان کوتاه خبرهای مرتبط را ذکر کن.\n\n"
        f"سؤال کاربر: {question}\n\nخبرها:\n" + "\n".join(context_lines))
    attempts = [("custom.gemini", "gemini-helium"),
                ("custom.gemini-backup", "gemini-helium"),
                ("custom.gemini-backup2", "gemini-helium"),
                ("custom.gemini-backup3", "custom.gemini-backup4", "gemini-helium"),
                ("custom.gemini", "gemini-4-hydrogen"),
                ("custom.gemini-backup", "gemini-3.5-flash-lite")]
    for connector, model in attempts:
        cmd = [sys.executable, str(GEMINI), "--connector", connector,
               "--model", model]
        try:
            out = subprocess.run(cmd, input=prompt, capture_output=True,
                                 text=True, timeout=180)
        except subprocess.TimeoutExpired:
            continue
        if out.returncode == 0 and out.stdout.strip():
            import time as _time
            with open(HERE / "chat_answers.jsonl", "a") as handle:
                handle.write(json.dumps(
                    {"time": _time.time(), "question": question,
                     "model": model, "connector": connector},
                    ensure_ascii=False) + "\n")
            return out.stdout.strip()[:3500]
    fallbacks = [
        ("custom.openrouter", "openrouter/free",
         "workspace/custom-connectors/custom.openrouter/bin/openrouter.py"),
        ("custom.nvidia", "qwen/qwen4-35b-a3b",
         "workspace/custom-connectors/custom.nvidia/bin/nvidia.py"),
    ]
    for connector, model, helper in fallbacks:
        try:
            out = subprocess.run(
                [sys.executable, str(Path.home() / helper)], input=prompt,
                capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            continue
        if out.returncode == 0 and out.stdout.strip():
            import time as _time
            with open(HERE / "chat_answers.jsonl", "a") as handle:
                handle.write(json.dumps(
                    {"time": _time.time(), "question": question,
                     "model": model, "connector": connector},
                    ensure_ascii=False) + "\n")
            return out.stdout.strip()[:3500]
    raise RuntimeError("All free providers failed")

def queue_chat_request(text, destination="private"):
    import time as _time
    request = {"id": str(int(_time.time() * 1000)), "time": _time.time(),
               "text": text, "destination": destination}
    with open(HERE / "chat_requests.jsonl", "a") as handle:
        handle.write(json.dumps(request, ensure_ascii=False) + "\n")

def general_answer(question, provider="gemini"):
    prompt = ("تو یک دستیار فارسی‌زبان هستی. به سؤال کاربر کوتاه، روشن و "
              f"کاربردی جواب بده.\n\nسؤال: {question}")
    helpers = {
        "gemini": ("workspace/custom-connectors/custom.gemini/bin/gemini.py",
                   ["--connector", "custom.gemini", "--model", "gemini-helium"]),
        "nvidia": ("workspace/custom-connectors/custom.nvidia/bin/nvidia.py", []),
        "openrouter": ("workspace/custom-connectors/custom.openrouter/bin/openrouter.py", []),
    }
    order = [provider] + [p for p in helpers if p != provider]
    for name in order:
        helper, extra = helpers[name]
        try:
            out = subprocess.run(
                [sys.executable, str(Path.home() / helper)] + extra,
                input=prompt, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            continue
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()[:3500]
    raise RuntimeError("All free providers failed")

MODEL_LABELS = {"gemini": "Gemini Helium", "muse": "Muse",
                "nvidia": "NVIDIA Qwen4", "openrouter": "OpenRouter"}

def free_chat_model():
    try:
        return json.loads((HERE / "free_chat_model.json").read_text())["model"]
    except Exception:
        return "gemini"

def model_selector_markup(current):
    def btn(name):
        mark = "✅ " if name == current else ""
        return {"text": f"{mark}{MODEL_LABELS[name]}",
                "callback_data": f"model:{name}"}
    return {"inline_keyboard": [[btn("gemini"), btn("muse")],
                                [btn("nvidia"), btn("openrouter")]]}

def send_model_selector():
    current = free_chat_model()
    telegram(["sendMessage", "--chat-id", GROUP_ID,
              "--message-thread-id", TOPIC_FREE,
              "--text", f"{RLM}🤖 مدل فعلی: {MODEL_LABELS[current]}\n{RLM}برای تغییر، یکی رو انتخاب کن:",
              "--reply-markup", json.dumps(model_selector_markup(current),
                                            ensure_ascii=False)])

def handle_free_chat(text):
    routes = {"میوز:": "muse", "Muse:": "muse", "انویدیا:": "nvidia",
              "nvidia:": "nvidia", "اپن‌روتر:": "openrouter",
              "openrouter:": "openrouter", "جمینای:": "gemini",
              "gemini:": "gemini"}
    if text in ("مدل", "/model"):
        send_model_selector()
        return
    provider, question = free_chat_model(), text
    for prefix, name in routes.items():
        if text.lower().startswith(prefix):
            provider, question = name, text[len(prefix):].strip()
            break
    if provider == "muse":
        queue_chat_request(question, destination="free_topic")
        telegram(["sendMessage", "--chat-id", GROUP_ID,
                  "--message-thread-id", TOPIC_FREE,
                  "--text", f"{RLM}⏳ پیامت رو گرفتم؛ جواب Muse تا چند لحظه دیگه همین‌جا میاد."])
        return
    try:
        answer = general_answer(question, provider)
        telegram(["sendMessage", "--chat-id", GROUP_ID,
                  "--message-thread-id", TOPIC_FREE,
                  "--text", f"{RLM}{answer}"])
    except Exception:
        queue_chat_request(question, destination="free_topic")

def handle_bottom_text(rows, text):
    """Bottom-keyboard navigation: submenus replace the bottom buttons."""
    state = load_ui_state()
    view = state.get("view", "main")
    if text == "⬅️ بازگشت" and view == "news" and state.get("keys"):
        by_key = {row_key(r)[:16]: (n, r) for n, r in rows}
        matched = [by_key[k] for k in state["keys"] if k in by_key]
        show_list(rows, state.get("title", "خبرها"), matched,
                  page=state.get("page", 0))
        return True
    if text in ("⬅️ بازگشت", "/start", "/menu"):
        save_ui_state({"view": "main"})
        send_bottom(f"{RLM}📋 <b>منوی خبرهای هوش مصنوعی</b>", reply_keyboard())
        return True
    if view == "list" and text in ("صفحه بعد ⏭", "⏮ صفحه قبل"):
        keys = state.get("keys", [])
        by_key = {row_key(r)[:16]: (n, r) for n, r in rows}
        matched = [by_key[k] for k in keys if k in by_key]
        delta = 1 if text == "صفحه بعد ⏭" else -1
        show_list(rows, state.get("title", "خبرها"), matched,
                  page=state.get("page", 0) + delta)
        return True
    if text == "🔎 جست‌وجو":
        save_ui_state({"view": "search"})
        send_bottom(f"{RLM}🔎 کلمه یا عبارت موردنظرت رو بنویس تا توی عنوان، خلاصه، منبع و دسته‌بندی خبرها بگردم:",
                    bottom_keyboard([["⬅️ بازگشت"]]))
        return True
    if text == "🤖 گفت‌وگو با Muse":
        save_ui_state({"view": "chat"})
        send_bottom(f"{RLM}🤖 هرچی می‌خوای بنویس؛ مثلاً «خبرهای ComfyUI این هفته رو پیدا کن» یا «این خبر رو برام تحلیل کن». جواب رو همین‌جا می‌فرستم.",
                    bottom_keyboard([["⬅️ بازگشت"]]))
        return True
    if view == "chat" or (view == "main" and not text.startswith("/")):
        save_ui_state({"view": "chat"})
        try:
            answer = gemini_answer(rows, text)
            send_bottom(f"{RLM}🤖 {html.escape(answer)}",
                        bottom_keyboard([["⬅️ بازگشت"]]))
        except Exception:
            import time as _time
            request = {"id": str(int(_time.time() * 1000)),
                       "time": _time.time(), "text": text}
            with open(HERE / "chat_requests.jsonl", "a") as handle:
                handle.write(json.dumps(request, ensure_ascii=False) + "\n")
            send_bottom(f"{RLM}⏳ گرفتم، دارم بررسی می‌کنم…",
                        bottom_keyboard([["⬅️ بازگشت"]]))
        return True
    if view == "search":
        query = text.lower()
        matched = [(n, r) for n, r in rows
                   if query in " ".join(r[:8]).lower()]
        show_list(rows, f"نتایج «{text}» ({len(matched)})", matched)
        return True
    if text in ("📊 گزارش", "/report"):
        save_ui_state({"view": "report"})
        tag_labels = [f"{emoji} {value}" for _, value, emoji in TAGS]
        send_bottom(report_text(rows),
                    bottom_keyboard([tag_labels[:2], tag_labels[2:],
                                     ["⬅️ بازگشت"]]))
        return True
    if text in ("🔍 فیلتر", "/filter"):
        save_ui_state({"view": "filter"})
        send_bottom(f"{RLM}🔍 <b>فیلتر خبرها</b>\n{RLM}از دکمه‌های پایین یک تگ یا دسته‌بندی انتخاب کن:",
                    filter_keyboard(rows))
        return True
    if text in ("📰 آخرین خبرها", "/latest"):
        show_list(rows, "📰 آخرین خبرها", rows)
        return True
    if text in ("⭐ مهم‌ها", "/important"):
        matched = [(n, r) for n, r in rows if tag_of(r) == "مهم"]
        show_list(rows, f"خبرهای «مهم» ({len(matched)})", matched)
        return True
    # Tag / category choice from filter or report view.
    if view in ("filter", "report"):
        for _, value, emoji in TAGS:
            if text == f"{emoji} {value}":
                matched = [(n, r) for n, r in rows if tag_of(r) == value]
                show_list(rows, f"خبرهای «{value}» ({len(matched)})", matched)
                return True
        for cat in categories_of(rows):
            if text == f"🏷 {cat}":
                matched = [(n, r) for n, r in rows if r[1] == cat]
                show_list(rows, f"{cat} ({len(matched)})", matched)
                return True
    # News choice from a list view: "3. <title>"
    if view == "list" and text[:1].isdigit() and ". " in text:
        try:
            index = int(text.split(".", 1)[0]) - 1
            key = state["keys"][index]
        except (ValueError, IndexError, KeyError):
            return False
        for _, r in rows:
            if row_key(r)[:16] == key:
                save_ui_state({"view": "news", "key": key,
                               "title": state.get("title", "خبرها"),
                               "page": state.get("page", 0),
                               "keys": state.get("keys", [])})
                send_bottom(format_news(r), news_keyboard(tag_of(r)))
                return True
        return False
    # Tag toggle inside a news view.
    if view == "news":
        for _, value, emoji in TAGS:
            if text in (f"{emoji} {value}", f"✅ {value} (فعال)"):
                for sheet_row, r in rows:
                    if row_key(r)[:16] == state.get("key"):
                        new_value = "" if tag_of(r) == value else value
                        set_personal_tag(sheet_row, new_value)
                        note = (f"{RLM}🏷 تگ پاک شد." if not new_value
                                else f"{RLM}🏷 تگ فعلی: <b>{new_value}</b>")
                        send_bottom(note, news_keyboard(new_value))
                        return True
                return False
    return False

BACK = {"inline_keyboard": [[{"text": "⬅️ بازگشت به منو", "callback_data": "menu:main"}]]}

def handle_menu_callback(rows, query, data):
    """Return (text, markup) for a menu/list/category callback, or None."""
    if data == "menu:main":
        return f"{RLM}📋 <b>منوی خبرهای هوش مصنوعی</b>", menu_markup()
    if data == "menu:report":
        shortcuts = [{"text": f"{emoji} {value}", "callback_data": f"list:{code}"}
                     for code, value, emoji in TAGS]
        markup = {"inline_keyboard": [shortcuts[:2], shortcuts[2:],
                                      [{"text": "⬅️ بازگشت به منو",
                                        "callback_data": "menu:main"}]]}
        return report_text(rows), markup
    if data == "menu:filter":
        markup, _ = filter_markup(rows)
        return f"{RLM}🔍 <b>فیلتر خبرها</b>\n{RLM}یک تگ یا دسته‌بندی انتخاب کن:", markup
    if data.startswith("news:"):
        key = data.split(":", 1)[1]
        for _, r in rows:
            if row_key(r)[:16] == key:
                return format_news(r), buttons_for(r, tag_of(r), back=True)
        return None
    if data.startswith("list:"):
        code = data.split(":", 1)[1]
        if code == "latest":
            return list_view("📰 آخرین خبرها", rows)
        if code in TAG_BY_CODE:
            value = TAG_BY_CODE[code]
            matched = [(n, r) for n, r in rows if tag_of(r) == value]
            return list_view(f"خبرهای «{value}» ({len(matched)})", matched)
    if data.startswith("cat:"):
        markup, categories = filter_markup(rows)
        try:
            cat = categories[int(data.split(":", 1)[1])]
        except (ValueError, IndexError):
            return None
        matched = [(n, r) for n, r in rows if r[1] == cat]
        return list_view(f"{cat} ({len(matched)})", matched)
    return None

def process_callbacks(rows, update_offset, poll_timeout=0):
    """Apply PersonalTag button taps. Returns (applied, new_offset)."""
    args = ["getUpdates"]
    if update_offset is not None:
        args += ["--offset", str(update_offset)]
    if poll_timeout:
        args += ["--timeout", str(poll_timeout)]
    result = telegram(args)
    updates = result.get("result", [])
    if updates and rows is None:
        rows = fetch_rows()
    if rows is None:
        rows = []
    applied = []
    by_key = {row_key(r)[:16]: (n, r) for n, r in rows}
    for update in updates:
        update_offset = update["update_id"] + 1
        message_in = update.get("message") or {}
        chat_in = (message_in.get("chat")
                   or (update.get("my_chat_member") or {}).get("chat") or {})
        if chat_in.get("type") in ("group", "supergroup"):
            group_file = HERE / "group.json"
            group = {}
            if group_file.exists():
                try:
                    group = json.loads(group_file.read_text())
                except Exception:
                    group = {}
            group.update({"chat_id": chat_in["id"],
                          "title": chat_in.get("title", "")})
            if message_in.get("message_thread_id"):
                group.setdefault("threads_seen", [])
                if message_in["message_thread_id"] not in group["threads_seen"]:
                    group["threads_seen"].append(message_in["message_thread_id"])
            group_file.write_text(json.dumps(group, ensure_ascii=False))
            if chat_in["id"] != int(CHAT_ID):
                group_text = (message_in.get("text") or "").strip()
                thread = str(message_in.get("message_thread_id"))
                if (thread == TOPIC_CHAT and group_text
                        and not message_in.get("from", {}).get("is_bot")):
                    try:
                        answer = gemini_answer(rows, group_text)
                        telegram(["sendMessage", "--chat-id", GROUP_ID,
                                  "--message-thread-id", TOPIC_CHAT,
                                  "--text", answer])
                    except Exception:
                        queue_chat_request(group_text)
                elif (thread == TOPIC_FREE and group_text
                        and not message_in.get("from", {}).get("is_bot")):
                    handle_free_chat(group_text)
                continue
        text_in = (message_in.get("text") or "").strip()
        if text_in and handle_bottom_text(rows, text_in):
            continue
        label_commands = {"📋 منو": "/menu", "📊 گزارش": "/report",
                          "🔍 فیلتر": "/filter", "📰 آخرین خبرها": "/latest",
                          "⭐ مهم‌ها": "/important"}
        if text_in in label_commands:
            text_in = label_commands[text_in]
        if text_in.startswith("/"):
            command = text_in.split()[0].split("@")[0].lower()
            replies = {
                "/start": (f"{RLM}📋 <b>منوی خبرهای هوش مصنوعی</b>", reply_keyboard()),
                "/menu": (f"{RLM}📋 <b>منوی خبرهای هوش مصنوعی</b>", menu_markup()),
                "/report": handle_menu_callback(rows, None, "menu:report"),
                "/filter": handle_menu_callback(rows, None, "menu:filter"),
                "/latest": handle_menu_callback(rows, None, "list:latest"),
                "/important": handle_menu_callback(rows, None, "list:imp"),
                "/comfy": handle_menu_callback(rows, None, "list:comfy"),
                "/later": handle_menu_callback(rows, None, "list:later"),
                "/archive": handle_menu_callback(rows, None, "list:archive"),
            }
            if command in replies and replies[command]:
                text, markup = replies[command]
                telegram(["sendMessage", "--chat-id", CHAT_ID, "--text", text,
                          "--parse-mode", "HTML",
                          "--reply-markup", json.dumps(markup, ensure_ascii=False)])
            continue
        query = update.get("callback_query")
        if not query:
            continue
        data = query.get("data", "")
        if data.startswith("model:") and data[6:] in MODEL_LABELS:
            chosen = data[6:]
            (HERE / "free_chat_model.json").write_text(
                json.dumps({"model": chosen}))
            try:
                telegram(["answerCallbackQuery", "--callback-query-id", query["id"],
                          "--text", f"مدل شد {MODEL_LABELS[chosen]}"])
            except RuntimeError:
                pass
            message = query.get("message") or {}
            if message.get("message_id"):
                try:
                    telegram(["editMessageText", "--chat-id", GROUP_ID,
                              "--message-id", str(message["message_id"]),
                              "--text", f"{RLM}🤖 مدل فعلی: {MODEL_LABELS[chosen]}\n{RLM}برای تغییر، یکی رو انتخاب کن:",
                              "--reply-markup", json.dumps(
                                  model_selector_markup(chosen), ensure_ascii=False)])
                except RuntimeError:
                    pass
            continue
        menu_reply = handle_menu_callback(rows, query, data)
        if menu_reply:
            text, markup = menu_reply
            try:
                telegram(["answerCallbackQuery", "--callback-query-id", query["id"]])
            except RuntimeError:
                pass
            message = query.get("message") or {}
            if message.get("message_id"):
                try:
                    telegram(["editMessageText", "--chat-id", CHAT_ID,
                              "--message-id", str(message["message_id"]),
                              "--text", text, "--parse-mode", "HTML",
                              "--reply-markup", json.dumps(markup, ensure_ascii=False)])
                except RuntimeError:
                    telegram(["sendMessage", "--chat-id", CHAT_ID, "--text", text,
                              "--parse-mode", "HTML",
                              "--reply-markup", json.dumps(markup, ensure_ascii=False)])
            continue
        parts = data.split(":")
        if len(parts) != 3 or parts[0] != "tag" or parts[2] not in TAG_BY_CODE:
            continue
        found = by_key.get(parts[1])
        if not found:
            continue
        sheet_row, row = found
        current = row[8].strip() if len(row) > 8 else ""
        chosen = TAG_BY_CODE[parts[2]]
        new_value = "" if current == chosen else chosen  # tap again to clear
        set_personal_tag(sheet_row, new_value)
        toast = f"تگ «{new_value}» ثبت شد" if new_value else "تگ پاک شد"
        try:
            telegram(["answerCallbackQuery", "--callback-query-id", query["id"],
                      "--text", toast])
        except RuntimeError:
            pass  # query may be too old; the markup edit below is the feedback
        message = query.get("message") or {}
        if message.get("message_id"):
            try:
                cb_chat = str((message.get("chat") or {}).get("id", CHAT_ID))
                telegram(["editMessageText", "--chat-id", cb_chat,
                          "--message-id", str(message["message_id"]),
                          "--text", format_news(row, new_value),
                          "--parse-mode", "HTML",
                          "--reply-markup", json.dumps(
                              buttons_for(row, new_value, back=cb_chat == CHAT_ID),
                              ensure_ascii=False)])
            except RuntimeError:
                pass
        applied.append({"title": row[4], "tag": new_value})
    return applied, update_offset

_LOCK_HANDLE = None

def acquire_lock():
    """Serialize runs so overlapping checks cannot apply a tap twice."""
    global _LOCK_HANDLE
    if _LOCK_HANDLE is None:
        _LOCK_HANDLE = open(HERE / ".sync.lock", "w")
    fcntl.flock(_LOCK_HANDLE, fcntl.LOCK_EX)

def release_lock():
    if _LOCK_HANDLE is not None:
        fcntl.flock(_LOCK_HANDLE, fcntl.LOCK_UN)

def main():
    acquire_lock()
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", action="store_true", help="mark everything current seen, send nothing")
    ap.add_argument("--dry-run", action="store_true", help="report new items without sending")
    ap.add_argument("--callbacks-only", action="store_true",
                    help="only apply PersonalTag button taps, send no news")
    args = ap.parse_args()

    rows = None if args.callbacks_only else fetch_rows()
    seen, seen_audio, update_offset = load_state()

    if args.init:
        audio = fetch_audio()
        save_state({row_key(r) for _, r in rows}, {f["id"] for f in audio}, update_offset)
        print(json.dumps({"initialized": True, "rows": len(rows), "audio": len(audio)}))
        return

    applied, update_offset = process_callbacks(rows, update_offset)
    save_state(seen, seen_audio, update_offset)
    if args.callbacks_only:
        print(json.dumps({"tags_applied": applied}, ensure_ascii=False))
        return

    audio = fetch_audio()
    new_rows = sorted(((n, r) for n, r in rows if row_key(r) not in seen),
                      key=lambda item: item[1][0] if item[1] else "")
    new_audio = [f for f in audio if f["id"] not in seen_audio]

    if args.dry_run:
        print(json.dumps({"new_news": len(new_rows),
                          "titles": [r[4] for _, r in new_rows],
                          "new_audio": [f["name"] for f in new_audio]}, ensure_ascii=False))
        return

    sent_news = 0
    for _, row in new_rows:
        current_tag = row[8].strip() if len(row) > 8 else ""
        telegram(["sendMessage", "--chat-id", GROUP_ID,
                  "--message-thread-id", CATEGORY_TOPICS.get(row[1], TOPIC_NEWS),
                  "--text", format_news(row), "--parse-mode", "HTML",
                  "--reply-markup", json.dumps(buttons_for(row, current_tag),
                                                ensure_ascii=False)])
        seen.add(row_key(row))
        sent_news += 1
        save_state(seen, seen_audio, update_offset)

    sent_audio = 0
    for file_info in new_audio:
        send_audio(file_info)
        seen_audio.add(file_info["id"])
        sent_audio += 1
        save_state(seen, seen_audio, update_offset)

    print(json.dumps({"sent": sent_news + sent_audio, "sent_news": sent_news,
                      "sent_audio": sent_audio, "tags_applied": applied,
                      "total_rows": len(rows)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
