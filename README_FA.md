# ARFAN TTS API

سرویس مستقل تبدیل متن به گفتار با FastAPI و Edge-TTS؛ خروجی MP3 می‌دهد و برای استفاده از پروژه‌های دیگر API Key دارد.

## 1) اجرای محلی در ویندوز

PowerShell را در پوشه پروژه باز کن:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:API_KEY = "یک-کلید-طولانی-و-تصادفی"
uvicorn main:app --host 0.0.0.0 --port 3000
```

مستندات API:
`http://localhost:3000/docs`

## 2) دیپلوی روی Reverhost

این پوشه را در یک ریپازیتوری GitHub جدید قرار بده و آن را به عنوان پروژه/اپ جدید در Reverhost متصل کن. اگر اپ را از قبل ساخته‌ای، دستورات زیر را در همین پوشه اجرا کن:

```powershell
npx ezhst build dockerfile set -f Dockerfile
```

قبل از deploy، در بخش Environment اپ در Reverhost این متغیر را بساز:

- `API_KEY` = یک مقدار تصادفی و محرمانه (حداقل 32 کاراکتر)
- `MAX_TEXT_LENGTH` = `3000`
- `CORS_ORIGINS` = `*` (برای شروع؛ در محیط واقعی بهتر است دامنه‌های خودت را وارد کنی)

برای ساخت کلید تصادفی در PowerShell:

```powershell
$bytes = New-Object byte[] 48
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
[Convert]::ToBase64String($bytes)
```

خروجی دستور را به عنوان مقدار `API_KEY` در Reverhost ذخیره کن. کلید را داخل کد یا GitHub قرار نده.

بعد از تنظیم متغیرها:

```powershell
npx ezhst deploy
```

Reverhost باید پورت `3000` را به سرویس وصل کند. آدرس اپ را از داشبورد بردار.

## 3) تست API

```powershell
$headers = @{ Authorization = "Bearer YOUR_API_KEY" }
$body = @{
  text = "سلام! این یک تست تبدیل متن به صدا است."
  voice = "fa-IR-DilaraNeural"
  format = "mp3"
} | ConvertTo-Json

Invoke-WebRequest `
  -Uri "https://YOUR-APP.reverhost.com/v1/audio/speech" `
  -Method Post `
  -Headers $headers `
  -ContentType "application/json" `
  -Body $body `
  -OutFile ".\speech.mp3"
```

## 4) استفاده در JavaScript / Node.js

```js
const response = await fetch("https://YOUR-APP.reverhost.com/v1/audio/speech", {
  method: "POST",
  headers: {
    "Authorization": `Bearer ${process.env.ARFAN_TTS_API_KEY}`,
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    text: "سلام، این صدا از API ساخته شده است.",
    voice: "fa-IR-DilaraNeural",
    format: "mp3"
  })
});

if (!response.ok) throw new Error(await response.text());

const audio = Buffer.from(await response.arrayBuffer());
require("node:fs").writeFileSync("speech.mp3", audio);
```

## 5) استفاده در PHP / Laravel

```php
$response = Http::withToken(config('services.arfan_tts.key'))
    ->accept('audio/mpeg')
    ->post('https://YOUR-APP.reverhost.com/v1/audio/speech', [
        'text' => 'سلام، این یک تست است.',
        'voice' => 'fa-IR-DilaraNeural',
        'format' => 'mp3',
    ]);

if ($response->successful()) {
    Storage::disk('local')->put('speech.mp3', $response->body());
}
```

در Laravel کلید را در `.env` نگه دار و از طریق `config/services.php` بخوان.

## Endpoints

- `GET /` وضعیت سرویس
- `GET /health` سلامت سرویس (بدون احراز هویت)
- `GET /v1/voices` فهرست صداها (نیازمند API Key)
- `POST /v1/audio/speech` تولید فایل MP3 (نیازمند API Key)

## نکات مهم

- صدای پیش‌فرض: `fa-IR-DilaraNeural`. برای صدای دیگر، نام دقیق را از `/v1/voices` بگیر.
- مقادیر `rate` و `volume` مثل `+10%` یا `-10%` و `pitch` مثل `+0Hz` هستند.
- این پروژه فایل صوتی را روی دیسک دائمی ذخیره نمی‌کند؛ فایل موقت پس از ارسال پاسخ پاک می‌شود.
- Edge-TTS به سرویس آنلاین مایکروسافت متصل می‌شود؛ به اینترنت خروجی نیاز دارد و دسترس‌پذیری/محدودیت‌های سرویس بیرونی تحت کنترل این پروژه نیست.
- برای جلوگیری از سوءاستفاده، کلید را محرمانه نگه دار و بعداً محدودیت نرخ درخواست و لاگ مصرف را اضافه کن.


## احراز هویت در Swagger

در نسخه 1.0.1 احراز هویت با `HTTPBearer` تعریف شده است؛ بنابراین Swagger بالای صفحه یک دکمه **Authorize** نشان می‌دهد. روی آن کلیک کن و فقط خود API Key را وارد کن؛ `Bearer` را ننویس، Swagger آن را خودکار اضافه می‌کند. این مجوز برای تمام endpointهایی که نیاز به کلید دارند اعمال می‌شود.
