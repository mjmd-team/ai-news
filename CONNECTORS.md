# رابط‌های اتصال (جایگزین‌های لازم در محیط جدید)

کد فعلی برای سرویس‌های بیرونی از helperهای محیط Muse استفاده
می‌کند. در محیط جدید هر کدام با فراخوانی مستقیم API جایگزین شود؛
امضای تابع‌ها را نگه دارید. هیچ کلیدی در این مخزن نیست.

## ۱. تلگرام

- تابع `telegram(cmd_args)` در `sync_news.py` یک helper را با
  آرگومان‌های شبیه CLI صدا می‌زند: نام متد Bot API و پرچم‌هایی
  مثل `--chat-id`، `--message-thread-id`، `--text`،
  `--parse-mode HTML`، `--reply-markup <json>`، `--audio <file>`.
- نکته حیاتی: توکن بات باید خام و بدون percent-encoding در مسیر
  `https://api.telegram.org/bot<token>/<method>` قرار گیرد؛
  انکودکردنش در راه‌اندازی اول 404 داد.
- جایگزین: همان متدها با توکن `@hodprobot` از BotFather.

## ۲. گوگل شیت و درایو

- تابع‌های خواندن با CLI داخلی الگوی
  `sheets spreadsheets values get --params {spreadsheetId, range}`
  و نوشتن ستون I با `values update` روی بازه `Sent Log!I<row>`
  انجام می‌شود؛ فهرست و دانلود صوت با `drive files list/get`.
- جایگزین: Google Sheets API و Drive API با OAuth یا service
  account روی حساب مالک؛ فقط لایه فراخوانی عوض شود.
- شناسه‌ها: شیت `18LBLoAAZgSTJbYqTwMZo25usmn4ceHVnsuUaU67BgKg`،
  پوشه صوت `1K_pNcjQDTkNL2BBLQgTn6LSJboqr2NNN`.

## ۳. مدل‌های رایگان چت

- هر ارائه‌دهنده با یک helper و پرامپت از stdin صدا زده می‌شود و
  پاسخ از stdout می‌آید: چهار اتصال Gemini
  (`custom.gemini` تا `custom.gemini-backup3`)، OpenRouter
  (`custom.openrouter`، مدل `openrouter/free`) و NVIDIA
  (`custom.nvidia`، مدل `qwen/qwen4-35b-a3b`).
- جایگزین: API مستقیم هر سه با کلیدهای مالک، همان ترتیب fallback
  در HANDOVER بخش ۷. نام‌های `gemini-helium` و `gemini-4-hydrogen`
  نام داخلی محیط فعلی‌اند؛ معادلشان جدیدترین Flash رایگان و مدل
  بعدی همان خانواده است.

## ۴. زمان‌بندی و نگه‌داری

- چک خبر سه بار در روز حدود ۱۰:۰۰، ۱۷:۳۰، ۲۳:۰۰ تهران: اجرای
  `sync_news.py` بدون آرگومان. با `--init` فقط خط مبنا گرفته
  می‌شود و چیزی ارسال نمی‌شود.
- پروسه دائمی `bot_daemon.py` برای دکمه‌ها و چت؛ روی سرور با
  systemd و Restart=always. در نسخه فعلی رشته‌های قم‌خبر هم داخل
  همین پروسه‌اند؛ در بازسازی مستقل حذف شوند.
- نگهبان ۶۰ ثانیه‌ای زنده بودن پروسه و صف چت ۵ ثانیه‌ای؛ معادل
  سروری: systemd watchdog و خواندن صف داخل خود پروسه.
