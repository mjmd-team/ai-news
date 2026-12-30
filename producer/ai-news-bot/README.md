# ربات خبرنامه و آرشیو هوش مصنوعی (AI News Digest Bot) — نسخه پشتیبان کامل

این پوشه (`ai-news-bot/`) شامل تمام فایل‌ها، کدها، پرامپت‌ها، مستندات و پشتیبان کامل آرشیو است تا در صورت از دست دادن دسترسی به Gemini یا Google Workspace، کل سیستم **AI News Digest Bot** دقیقاً از صفر بازسازی شود.

> **نکته امنیتی:** هیچ کلید API، رمز عبور، توکن OAuth یا اطلاعات احراز هویت در این مخزن وجود ندارد. تمام فایل‌ها قبل از بسته‌بندی اسکن امنیتی شده‌اند.

## ساختار پوشه‌ها

- `README.md` — این راهنمای کامل بازیابی و بازسازی به زبان فارسی
- `apps_script/Code.gs` — کد بک‌اند وب‌اپ Google Apps Script (استخراج‌شده از سند مرجع)
- `apps_script/index.html` — کد فرانت‌اند وب‌اپ Google Apps Script
- `data/sent_log_backup.csv` — پشتیبان کامل آرشیو اخبار در فرمت CSV (`UTF-8`)
- `data/sent_log_backup.json` — پشتیبان کامل آرشیو اخبار در فرمت JSON (`UTF-8`)
- `docs/SOURCES.md` — قوانین Primary-Source-First و فهرست کامل منابع ردیف ۱ و ۲، اکوسیستم ComfyUI و منابع ممنوعه
- `docs/CATEGORIES_AND_STYLE.md` — ۶ دسته‌بندی دقیق فارسی + کدهای رنگ، برچسب‌های Modality، ساختار ۴ بخشی خلاصه + «نگاه کوتاه من»، قواعد تاریخ شمسی/ISO، بریف صوتی `Puck` و مشخصات ایمیل RTL HTML
- `prompts/overnight_digest.md` — پرامپت کامل و دقیق زمان‌بندی شبانه (`OVERNIGHT`)
- `prompts/daytime_digest.md` — پرامپت کامل و دقیق زمان‌بندی روزانه (`DAYTIME`)
- `prompts/evening_digest.md` — پرامپت کامل و دقیق زمان‌بندی عصرگاهی (`EVENING`)
- `.gitignore` — جلوگیری از کامیت فایل‌های محرمانه و موقت

## معماری و شناسه‌های مرجع سیستم فعلی

| جزء سیستم | مشخصات و شناسه |
| :--- | :--- |
| **گوگل شیت آرشیو و حذف تکراری** | عنوان: `AI News Sent Log` — تب: `Sent Log` — ID: `18LBLoAAZgSTJbYqTwMZo25usmn4ceHVnsuUaU67BgKg` |
| **پوشه فایل‌های صوتی در Drive** | عنوان: `AI News Audio` — ID: `1K_pNcjQDTkNL2BBLQgTn6LSJboqr2NNN` |
| **سند مرجع کد وب‌اپ (Docs)** | عنوان: `AI News Web App — Google Apps Script Code` — ID: `1Pa7eYWIbxD91y_RE7jlVrkoe_gf1n_jWTIsJ02z_r3E` |
| **لینک استقرار وب‌اپ (Web App URL)** | `https://script.google.com/macros/s/AKfycbzNLQErfyJEZpp_Z2PpNFOipO3u3vYqEUDoTSpq5XIG6Ocp1fCJ1anzmJ1LAwVSZoex5A/exec` |
| **دکمه‌های برچسب شخصی (`PersonalTag`)** | `مهم`، `تست ComfyUI`، `بررسی بعدی`، `آرشیو` |
| **صدای بریف صوتی** | `Puck` (فارسی `fa-IR`، لحن شاداب و محاوره‌ای، مدت ~۲–۳ دقیقه) |
| **منطقه زمانی عملیات و نام‌گذاری فایل صوتی** | `America/Chicago` (تاریخ‌های نمایشی به کاربر: شمسی / Jalali) |
| **تعداد ردیف‌های پشتیبان‌گیری‌شده** | **۲۰۸ خبر** (بازه `2026-06-27` تا `2026-12-30`، به همراه ۱ ردیف هدر) |

## ساختار ستون‌های شیت `Sent Log` (`A:J`)

1. `A` — **`Date`**: تاریخ میلادی **ISO `YYYY-MM-DD`** (برای مرتب‌سازی و خوانش صحیح کد وب‌اپ)
2. `B` — **`Category`**: یکی از ۶ دسته‌بندی دقیق فارسی
3. `C` — **`Modality`**: برچسب کوتاه نوع کاربرد/مدالیتی
4. `D` — **`Source`**: نام منبع اصلی (اولویت با Tier 1)
5. `E` — **`Title`**: تیتر اصلی انگلیسی
6. `F` — **`URL`**: لینک منبع اصلی
7. `G` — **`Summary`**: خلاصه تحلیلی (بخش‌های ۱، ۲ و ۴)
8. `H` — **`Related`**: ارجاع کوتاه به خبر قبلی + تاریخ شمسی + نوع ارتباط (یا `موضوع مستقل جدید`)
9. `I` — **`PersonalTag`**: برچسب شخصی کاربر (ربات هرگز این ستون را پر یا بازنویسی نمی‌کند)
10. `J` — **`ShortTitle`**: تیتر کوتاه فارسی (۵ تا ۱۰ کلمه)

## سه زمان‌بندی فعال روزانه (`America/Chicago`)

| نوبت | فایل پرامپت | شناسه زمان‌بندی قبلی | وضعیت |
| :--- | :--- | :--- | :--- |
| شبانه (`Daily, overnight`) | `prompts/overnight_digest.md` | `e6b858ed-a4cb-4c92-a313-246b7af60076` | فعال |
| روزانه (`Daily, daytime`) | `prompts/daytime_digest.md` | `9491c461-8e2b-48a3-ba07-54637bcd951c` | فعال |
| عصرگاهی (`Daily, evening`) | `prompts/evening_digest.md` | `fa7fafd6-72cf-4724-a8f9-5702fa758be5` | فعال |

## راهنمای گام‌به‌گام بازسازی کامل از صفر

### گام ۱: بازیابی Google Sheet
1. یک Google Sheet جدید بسازید و نام تب اول آن را دقیقاً `Sent Log` بگذارید.
2. فایل `data/sent_log_backup.csv` را ایمپورت کنید (File > Import > Upload) تا هر ۱۰ ستون `A:J` و کل آرشیو ۲۰۸ ردیف بازیابی شود.
3. شناسه (`Spreadsheet ID`) جدید را از URL شیت کپی کنید.

### گام ۲: ایجاد پوشه صوتی Google Drive
1. در Google Drive پوشه‌ای به نام `AI News Audio` بسازید.
2. شناسه پوشه (`Folder ID`) جدید را از انتهای URL پوشه کپی کنید.

### گام ۳: راه‌اندازی وب‌اپ Google Apps Script
1. داخل شیت جدید، از منوی بالا مسیر `Extensions > Apps Script` را باز کنید.
2. محتوای پیش‌فرض `Code.gs` را پاک کرده و کل محتوای `apps_script/Code.gs` را داخل آن بچسبانید.
3. مقادیر `SHEET_ID` و `AUDIO_FOLDER_ID` در ابتدای `Code.gs` را با شناسه‌های جدید جایگزین کنید (اگر شیت/پوشه جدید ساخته‌اید).
4. روی `+` کنار `Files` بزنید، گزینه `HTML` را انتخاب کنید، نام فایل را دقیقاً `index` (بدون `.html`) بگذارید و کل محتوای `apps_script/index.html` را داخل آن بچسبانید.
5. پروژه را ذخیره کنید (`Ctrl+S`)، سپس `Deploy > New deployment > Web app` را بزنید:
   - `Execute as`: `Me`
   - `Who has access`: `Only myself`
6. دسترسی‌ها را تأیید کنید (`Authorize access`) و URL وب‌اپ جدید را بوکمارک کنید.

### گام ۴: راه‌اندازی مجدد زمان‌بندی‌ها (در Gemini یا هر پلتفرم ایجنتی دیگر)
1. ۳ زمان‌بندی روزانه در منطقه زمانی `America/Chicago` بسازید (`OVERNIGHT`, `DAYTIME`, `EVENING`).
2. متن دقیق هر فایل `prompts/*.md` را قرار دهید و در صورت تغییر شناسه‌های شیت یا پوشه Drive، فقط همان IDها و URLها را به‌روزرسانی کنید.
3. مطمئن شوید صدای TTS روی `Puck` (فارسی `fa-IR`) و قوانین `docs/SOURCES.md` و `docs/CATEGORIES_AND_STYLE.md` فعال باشند.

## نحوه پوش کردن به GitHub (`mjmd-team/qhomkhabar`)

چون محیط اجرایی دسترسی احراز هویت به GitHub ندارد، فایل `ai_news_bot_qhomkhabar_backup.zip` در Google Drive آپلود شده است. برای قرار دادن آن داخل مخزن:

1. مخزن را روی سیستم خودتان کلون کنید (اگر از قبل دارید، `git pull` بزنید).
2. فایل ZIP را باز کنید و پوشه `ai-news-bot/` را داخل ریشه مخزن قرار دهید (اگر مخزن کاملاً خالی است، می‌توانید محتوای داخل `ai-news-bot/` را مستقیماً در ریشه مخزن بگذارید؛ اما اگر فایل‌های اخبار قم در آن وجود دارد، حتماً داخل `ai-news-bot/` نگه دارید تا هیچ فایلی بازنویسی نشود).
3. سپس با `git add ai-news-bot`, `git commit -m "Add AI News Digest Bot disaster recovery backup"` و `git push` تغییرات را ارسال کنید.
