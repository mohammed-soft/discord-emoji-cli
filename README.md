# Discord Emoji CLI

مجموعة أدوات سطر أوامر بلغة **Python** لأتمتة النسخ الاحتياطي، الحذف الجماعي، والرفع الجماعي لإيموجيات سيرفر **Discord** عبر Discord REST API مع معالجة ذكية لحدود المعدل (Rate-Limit Retry) وحفظ التقدم.

---

## السكربتات المتضمنة

| السكربت | الوظيفة |
| :--- | :--- |
| `dump_emojis.py` | تحميل جميع إيموجيات السيرفر المخصصة وحفظها في مجلد محلي وأرشيف `.zip`. |
| `upload_emojis.py` | رفع الإيموجيات من مجلد `discord_emojis_recolored/` إلى السيرفر مع حفظ التقدم في `upload_progress.json` للاستكمال التلقائي عند الانقطاع. |
| `delete_all_emojis.py` | حذف جميع إيموجيات السيرفر دفعة واحدة مع احترام حدود Discord (`429 Retry-After`). |

---

## المتطلبات

- **Python 3.9+**
- بوت Discord مضاف للسيرفر بصلاحية **Manage Expressions / Manage Emojis and Stickers**

---

## طريقة الاستخدام والتشغيل

### 1. تثبيت المتطلبات
```bash
pip install -r requirements.txt
```

### 2. تعيين متغيرات البيئة (أو إدخالها تفاعلياً عند التشغيل)

في **PowerShell (Windows):**
```powershell
$env:DISCORD_BOT_TOKEN="your_bot_token_here"
$env:DISCORD_GUILD_ID="your_server_id_here"
```

في **Linux / macOS:**
```bash
export DISCORD_BOT_TOKEN="your_bot_token_here"
export DISCORD_GUILD_ID="your_server_id_here"
```

### 3. تشغيل الأداة المطلوبة

- **سحب جميع الإيموجيات كنسخة احتياطية:**
  ```bash
  python dump_emojis.py
  ```
- **رفع إيموجيات جديدة أو معاد تلوينها** (ضع الصور داخل مجلد `discord_emojis_recolored/`):
  ```bash
  python upload_emojis.py
  ```
- **حذف جميع إيموجيات السيرفر (استخدم بحذر):**
  ```bash
  python delete_all_emojis.py
  ```

---

## تنبيه الخصوصية والأمان

- لا تكتب `DISCORD_BOT_TOKEN` أو `DISCORD_GUILD_ID` داخل الكود مباشرة.
- جميع مجلدات الإيموجيات والأرشيفات و`upload_progress.json` مستبعدة تلقائياً عبر `.gitignore`.
