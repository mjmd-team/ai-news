# منابع و قوانین کیفیت خبر (Primary-Source-First)

این سند قوانین انتخاب، رتبه‌بندی و پالایش منابع برای ربات **AI News Digest Bot** را مستند می‌کند.

## ۱. قانون سخت‌گیرانه منبع اول (Primary-Source-First)

- **منابع ردیف ۱ (Tier 1 — اولویت اول):**
  - ریلیزها و Changelogهای رسمی GitHub
  - وبلاگ‌های رسمی آزمایشگاه‌ها و شرکت‌های هوش مصنوعی
  - مقالات رسمی arXiv
  - کارت‌های مدل (Model Cards) در Hugging Face
  - مستندات و Changelogهای رسمی ابزارها
- **ممنوعیت بازنویس‌های کم‌اعتبار:** هرگز به وب‌سایت‌های SEO/بازنویس یا تجمیع‌کننده‌های بی‌اعتبار مانند موارد زیر استناد نکنید، به‌ویژه وقتی منبع اصلی وجود دارد:
  - `emergent.sh`
  - `explainx.ai`
  - `artrealmai.com`
  - وبلاگ‌های تصادفی خلاصه‌نویسی در X/Twitter
  - همیشه لینک را به ریلیز، مخزن، مقاله یا اطلاعیه اصلی برگردانید.
- **منابع ردیف ۲ (Tier 2 — زمینه، بنچمارک و تحلیل):**
  - TechCrunch
  - The Verge
  - Ars Technica
  - MIT Technology Review
  - Wired
  - VentureBeat
  - The Register
  - IEEE Spectrum
  - The Decoder
  - MarkTechPost
  - TestingCatalog
- **شایعات و نشت‌های تاییدنشده:** هر خبر از شبکه‌های اجتماعی، X یا تست‌های پنهان (Stealth Leaks) باید به‌صورت صریح به عنوان «تأییدنشده» (unverified) برچسب‌گذاری شود.

## ۲. اکوسیستم ComfyUI و ابزارهای لوکال (اولویت اول موضوعی)

### مخازن هسته و Changelogهای رسمی
- `github.com/comfyanonymous/ComfyUI`
- `github.com/Comfy-Org/ComfyUI_frontend`
- `ComfyUI-Manager`
- `ComfyUI-GGUF`
- `ComfyUI-KJNodes`
- `ComfyUI-VideoHelperSuite`
- `docs.comfy.org/changelog`
- `blog.comfy.org`
- اطلاعیه‌های مرتبط در Reddit: `r/StableDiffusion` و `r/comfyui`
- ریلیزهای مهم اکوسیستم Civitai / ComfyUI

### سازندگان و کوانتایزرهای برتر در Hugging Face
- `Comfy-Org`
- `Kijai`
- `city96`
- `unsloth`
- `bartowski`
- `QuantStack`

### استک‌های اجرای لوکال و آموزش (Inference & Training)
- `llama.cpp`
- `vLLM`
- `SGLang`
- `Ollama`
- `TensorRT-LLM`
- `Diffusers`
- `ai-toolkit`
- `OneTrainer`

**محورهای اولویت‌دار:** نسخه‌های جدید ComfyUI، پشتیبانی بومی (Native) از مدل‌های جدید (تصویر، ویدیو، صوت، سه‌بعدی، Flux، Wan، Qwen-Image، SD و غیره)، نودهای سفارشی مهم، دستاوردهای Workflow، بهینه‌سازی‌های کوانتیزاسیون/VRAM/سرعت، و مدل‌های متن‌باز قابل اجرا روی ComfyUI.

## ۳. آزمایشگاه‌ها و منابع رسمی هسته AI
- OpenAI News
- Google DeepMind Blog
- Anthropic Research
- Meta (Muse / Llama)
- Mistral
- xAI / SpaceXSI / Grok
- Alibaba / Qwen / Wan
- DeepSeek
- Moonshot / Kimi
- Cohere
- Hugging Face Blog
- NVIDIA
- Microsoft
- Apple
- ElevenLabs
- Perplexity
- Thinking Machines

## ۴. آزمایشگاه‌های گسترش‌یافته ویدیو، تصویر و صوت لوکال
- Black Forest Labs (Flux)
- Stability AI
- Runway
- MiniMax (Hailuo / H3)
- Tencent Hunyuan
- Lightricks (LTX-Video)
- Kling
- Pika
- Vidu
- Luma
- ByteDance / Seed / Seedance
- Zhipu / GLM
- StepFun
- Fish Audio
- Kokoro
- Chatterbox
- Suno

## ۵. خبرنامه‌های معتبر و وبلاگ‌های فنی شناخته‌شده
- Simon Willison's Weblog
- SemiAnalysis
- Epoch AI
- Interconnects (Nathan Lambert)
- LMSYS Blog
- Latent Space
- The Batch (DeepLearning.AI)
- Import AI
- AlphaSignal
- AI Weekly (`aiweekly.co`)
- TLDR AI
- Ben's Bites
- The Rundown AI

## ۶. پژوهش، مقالات، بنچمارک‌ها و هاب‌های متن‌باز
- arXiv (`cs.AI`, `cs.LG`, `cs.CV`, `cs.CL`)
- Hugging Face Daily Papers
- Papers With Code
- Artificial Analysis
- LMArena
- `r/LocalLLaMA`
- Hacker News
- GitHub Trending (AI/ML)
