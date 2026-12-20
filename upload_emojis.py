# ============================================================
# [إعداد سريع | Quick Setup]
# - DISCORD_BOT_TOKEN : توكن بوت Discord (متغير بيئة أو إدخال تفاعلي)
# - DISCORD_GUILD_ID  : معرّف السيرفر المراد رفع الإيموجيات إليه
# - EMOJI_FOLDER      : المجلد الذي يحتوي ملفات الإيموجي الجاهزة للرفع
# ============================================================

import base64
import json
import os
import re
import time
from pathlib import Path

import requests

GUILD_ID = os.getenv("DISCORD_GUILD_ID", "").strip() or input("أدخل معرّف السيرفر (DISCORD_GUILD_ID): ").strip()
EMOJI_FOLDER = Path("discord_emojis_recolored")
PROGRESS_FILE = Path("upload_progress.json")

MAX_RETRIES = 5
REQUEST_TIMEOUT = 30
DELAY_BETWEEN_UPLOADS = 1.0  # ديسكورد صارم بحدود إنشاء الإيموجي، خليه ثانية كاملة


def load_progress() -> set:
    """يقرأ أسماء الملفات المرفوعة مسبقاً حتى نتخطاها عند إعادة التشغيل."""
    if PROGRESS_FILE.exists():
        try:
            data = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
            return set(data.get("uploaded_files", []))
        except Exception:
            return set()
    return set()


def save_progress(uploaded_files: set):
    """يحفظ التقدم بعد كل عملية رفع ناجحة، حتى لو توقف السكربت فجأة."""
    try:
        PROGRESS_FILE.write_text(
            json.dumps({"uploaded_files": sorted(uploaded_files)}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception as e:
        print(f"  ⚠️ تعذر حفظ ملف التقدم: {e}")


def get_token() -> str:
    token = os.getenv("DISCORD_BOT_TOKEN")
    if token:
        return token.strip()
    print("لم يتم العثور على DISCORD_BOT_TOKEN كمتغير بيئة.")
    token = input("الصق توكن البوت هنا واضغط Enter: ").strip()
    return token


def extract_name_and_ext(filename: str):
    """
    يتوقع اسم الملف بصيغة: name_id.ext (زي ما يحفظه سكربت التحميل)
    يرجع (name, ext)
    """
    stem = Path(filename).stem
    ext = Path(filename).suffix.lstrip(".").lower()
    # يشيل الـ _<id> من آخر الاسم إذا موجود
    match = re.match(r"^(.*)_(\d+)$", stem)
    name = match.group(1) if match else stem
    return name, ext


def clean_emoji_name(name: str) -> str:
    """أسماء الإيموجي بديسكورد: أحرف/أرقام/شرطة سفلية فقط، بين 2-32 حرف."""
    name = re.sub(r"[^\w]", "_", name)
    name = name.strip("_") or "emoji"
    if len(name) < 2:
        name = name + "_e"
    return name[:32]


def request_with_retry(method, url, **kwargs):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
        except requests.exceptions.RequestException as e:
            print(f"  ⚠️ خطأ شبكة (محاولة {attempt}/{MAX_RETRIES}): {e}")
            time.sleep(2 * attempt)
            continue

        if resp.status_code == 429:
            try:
                retry_after = resp.json().get("retry_after", 3)
            except Exception:
                retry_after = 3
            print(f"  ⏳ تم تجاوز الحد المسموح، الانتظار {retry_after:.1f} ثانية...")
            time.sleep(retry_after + 0.5)
            continue

        return resp

    return None


def main():
    TOKEN = get_token()
    print("TOKEN:", "موجود ✅" if TOKEN else "غير موجود ❌")
    if not TOKEN:
        input("اضغط Enter للخروج...")
        return

    if not EMOJI_FOLDER.exists():
        print(f"❌ المجلد '{EMOJI_FOLDER}' غير موجود. لازم يكون فيه ملفات الإيموجي المراد رفعها.")
        input("اضغط Enter للخروج...")
        return

    files = sorted(
        [f for f in EMOJI_FOLDER.iterdir() if f.suffix.lower() in (".png", ".gif", ".jpg", ".jpeg")]
    )

    if not files:
        print(f"❌ لا توجد صور داخل '{EMOJI_FOLDER}'.")
        input("اضغط Enter للخروج...")
        return

    print(f"📂 وجدنا {len(files)} ملف بالمجلد")

    already_done = load_progress()
    if already_done:
        remaining = [f for f in files if f.name not in already_done]
        skipped_count = len(files) - len(remaining)
        print(f"↩️ وجدنا تقدم سابق: {skipped_count} ملف مرفوع مسبقاً، سيتم تخطيهم")
        files = remaining

    if not files:
        print("✅ كل الملفات مرفوعة مسبقاً حسب سجل التقدم. لا شيء لعمله.")
        print(f"   (لو تبي تبدأ من الصفر، احذف الملف: {PROGRESS_FILE})")
        input("اضغط Enter للخروج...")
        return

    headers = {
        "Authorization": f"Bot {TOKEN}",
        "Content-Type": "application/json",
    }
    url = f"https://discord.com/api/v10/guilds/{GUILD_ID}/emojis"

    uploaded = []
    failed = []
    used_names = set()

    for i, path in enumerate(files, 1):
        try:
            raw_name, ext = extract_name_and_ext(path.name)
            name = clean_emoji_name(raw_name)

            # تجنب تكرار الاسم بنفس الجلسة
            original_name = name
            suffix = 1
            while name in used_names:
                name = f"{original_name[:29]}_{suffix}"
                suffix += 1
            used_names.add(name)

            size_kb = path.stat().st_size / 1024
            if size_kb > 256:
                print(f"[{i}/{len(files)}] ❌ {path.name} حجمه {size_kb:.0f}KB (الحد الأقصى 256KB) - تم التخطي")
                failed.append(path.name)
                continue

            mime = "image/gif" if ext == "gif" else "image/png" if ext == "png" else "image/jpeg"
            image_bytes = path.read_bytes()
            b64 = base64.b64encode(image_bytes).decode("utf-8")
            data_uri = f"data:{mime};base64,{b64}"

            payload = {"name": name, "image": data_uri}

            resp = request_with_retry("POST", url, headers=headers, json=payload)

            if resp is not None and resp.status_code in (200, 201):
                print(f"[{i}/{len(files)}] ✅ تم رفع: {name}")
                uploaded.append(name)
                already_done.add(path.name)
                save_progress(already_done)
            elif resp is not None and resp.status_code == 400 and "maximum" in resp.text.lower():
                # وصلنا للحد الأقصى لعدد الإيموجيات بالسيرفر - نوقف بدون ما نعتبره خطأ متكرر لكل ملف
                print(f"[{i}/{len(files)}] ⛔ السيرفر وصل الحد الأقصى لعدد الإيموجيات. توقف الرفع هنا.")
                print("   احذف بعض الإيموجيات القديمة أو ارفع Boost للسيرفر، ثم شغّل السكربت مرة أخرى (سيتخطى المرفوع مسبقاً).")
                break
            else:
                status = resp.status_code if resp is not None else "لا يوجد رد"
                text = resp.text if resp is not None else ""
                print(f"[{i}/{len(files)}] ❌ فشل رفع {name} (HTTP: {status}) {text[:150]}")
                failed.append(path.name)

            time.sleep(DELAY_BETWEEN_UPLOADS)

        except KeyboardInterrupt:
            print("\n⏸️ تم إيقاف السكربت يدوياً. التقدم محفوظ، شغّله مرة ثانية للمتابعة من نفس النقطة.")
            input("اضغط Enter للخروج...")
            return
        except Exception as e:
            # أي خطأ غير متوقع بملف واحد ما يوقف باقي العملية
            print(f"[{i}/{len(files)}] ❌ خطأ غير متوقع مع {path.name}: {e}")
            failed.append(path.name)
            continue

    print()
    print(f"🎉 تم رفع {len(uploaded)} من {len(files)}")
    if failed:
        print(f"⚠️ فشل رفع {len(failed)}: {', '.join(failed)}")
    print(f"📝 التقدم محفوظ بملف: {PROGRESS_FILE}")

    input("اضغط Enter للخروج...")


if __name__ == "__main__":
    main()