# AI news to Telegram

## Source: the other agent and the sheet

- The "AI News Sent Log" Google spreadsheet (ID `18LBLoAAZgSTJbYqTwMZo25usmn4ceHVnsuUaU67BgKg`, from the link the user shared on 2026-12-25) is updated by another agent of the user's that has no Telegram access.
- That agent has three active daily programs set as time ranges, not exact hours: overnight (night to early morning), daytime (during the day), and evening (evening to night).
- Each run that finds new items produces three outputs: (1) a Persian RTL card-style Gmail summary in 6 standard categories (ComfyUI prioritized) with Modality tag, four-part analysis, a short personal take, source links, and the audio attached; (2) new rows in the sheet; (3) a short Persian MP3 audio summary (about 2–3 minutes) in the Google Drive folder "AI News Audio", named `YYYY-MM-DD_HHMM_ai_news.mp3`; files older than 20 days are deleted by an Apps Script trigger.
- Sheet tab "Sent Log": automated runs append new rows to columns A–H (Date, Category, Modality, Source, Title, URL, Summary, Related) and fill column J (ShortTitle, a 5–10 word Persian short title, also the email headline); column I (PersonalTag) is never touched by automation and is left for the user's manual tagging. The user reported on 2026-12-25 that all 140 then-existing items got short titles (J2:J141) without changing columns A–I, and Muse reported verifying that.
- The six news categories map to Telegram topics: آنلاین (online/API models), لوکال (local/open-source), ایجنت‌ها (agents and tools), کسب‌وکار (business/policy/security), آزمایشی (experimental/leaked), پژوهش (research/papers).

## PersonalTag rules (column I)

- Boundary: Muse must never rewrite or delete columns A–H. Change PersonalTag only when the user asks, to exactly one of the four plain-text values below (no emoji) or empty. Each item holds at most one value; clicking the same tag button again clears it, and clicking a different one deactivates the previous.
  - «مهم» — high priority; keep prominent in follow-ups, comparisons, and later references.
  - «تست ComfyUI» — user wants to practically test the model/node/feature in ComfyUI; focus on install guide, compatibility, VRAM requirements, and workflow.
  - «بررسی بعدی» — not for reading/testing now, saved for later follow-up.
  - «آرشیو» — reviewed/finished, historical reference only; do not suggest again as an open task.

## Delivery and scheduling

- Muse checks for new items three times daily (Asia/Tehran), about 10:00 (overnight output), 17:30 (daytime), and 23:00 (evening); items arriving after a check are picked up at the next one, without duplicates. Sync script and seen-state: `~/workspace/telegram-ai-news/sync_news.py`.
- Baseline set 2026-12-25: the then-existing 140 news items were marked seen, so only newly added items are sent.
- Each news item is one separate Telegram message with the four tag buttons under it (⭐ مهم، 🧪 تست ComfyUI، 🔖 بررسی بعدی، 🗄 آرشیو); the active tag shows as «✅ … (فعال)» plus a «🏷 تگ فعلی: …» line. Message format the user accepted: separate labeled Persian lines for category, modality, source, and date, headed analysis sections, bulleted related news (the first sample mixed RTL/LTR and was too cramped). Dates display in Jalali in lists, full text, and reports regardless of the sheet's date format; the user said they told the other agent to convert sheet dates to Jalali.

## Telegram group and bot

- Delivery goes to the user's Telegram group «خبرهای هوش مصنوعی» (chat ID -1005688383001; the user made HodHod @hodprobot an admin and enabled topics, and Muse reported creating the topics on 2026-12-25). Topic thread IDs: خبرها 4 (fallback for unknown category), گفت‌وگو 5 (news questions/answers), مهم‌ها 6 (still empty as of 2026-12-25), صوتی 7 (audio summaries), آنلاین 11, لوکال 12, ایجنت‌ها 13, کسب‌وکار 14, آزمایشی 15, پژوهش 16, plus چت آزاد for general chat with selectable models. Keep topic names short and readable; the user found long names cluttered and illegible.
- The bot menu, report, filter, and search live in the private HodHod chat. Report shows total count and counts per tag and per category; filter works by the four tags and six categories with shortcuts (مهم‌ها، تست ComfyUI، بررسی بعدی، آرشیو، latest); commands /menu, /report, /filter exist, and /start restores the bottom keyboard if it disappears.
- Navigation preference: nested bottom buttons as the main navigation — each selection replaces the previous bottom buttons with the next level (main menu → filter tags/categories → news list → that item's tag buttons), with a back button at each stage; delivered news messages keep their own inline tag buttons. The user rejected a single pinned in-chat panel and duplicate bottom + in-chat menus.
- News lists are minimal (short title, date, tag), paginated five newest-first per page, with keyword search across title, summary, source, and category, returning to the same list page after viewing an item — designed to stay practical at ~200 items per category.
- The bot listens live and responds instantly (the user rejected even 1-minute polling); it is a lightweight script that uses no model quota while listening, with a lightweight liveness guard that only calls Muse if the bot is down. Telegram messages to Muse are queue-checked every 5 seconds (the minimum; the user asked for as fast as possible when it costs no quota); only Muse's actual answering uses quota.
- The bot credential is stored through the secure Telegram connection; its value is not recorded here.

## Chat sections and free-model fallback

- گفت‌وگو topic (and the private chat's 🤖 گفت‌وگو با Muse button; free text in the main menu also counts): the user asks for news to be found in the collection or a news item analyzed; relevant news from the sheet is supplied to the answering model, and which model answered is logged.
- چت آزاد topic: general conversation on any topic. Plain messages go to Gemini Helium by default; prefixes میوز: / انویدیا: / اپن‌روتر: route to those models; model-selection buttons (Gemini Helium, Muse, NVIDIA, OpenRouter) set a persistent default until changed; writing «مدل» brings the selection back.
- Fallback chain, as Muse reported on 2026-12-25: four Gemini keys (primary, Gemini Backup, Gemini Backup2, Gemini Backup3 — all connected via secure storage, values not recorded, and tested; whether they have separate quotas was not confirmed), then OpenRouter via the `openrouter/free` router (its free-model list changes often), then NVIDIA using Qwen4 35B (Nemotron Ultra was unavailable on the user's account), and Muse only if all of those fail. Gemini Helium is the main model (newest free tier; the user wants the newest, smartest free model), then Hydrogen, then Flash-Lite; Helium's exact free cap is not publicly stated and shows per project in AI Studio. Groq was tried first as an extra backup but its console returned "Access denied. Please check your network settings.", so it is not connected.
