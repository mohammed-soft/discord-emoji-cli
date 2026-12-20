# ============================================================
# [Quick Setup]
# - DISCORD_BOT_TOKEN : Discord Bot Token (env var or interactive prompt)
# - DISCORD_GUILD_ID  : Target Discord Server ID (env var or interactive prompt)
# ============================================================

import os
import re
import time
import zipfile
from pathlib import Path

import requests

GUILD_ID = os.getenv("DISCORD_GUILD_ID", "").strip() or input("Enter your Discord Server ID (DISCORD_GUILD_ID): ").strip()

MAX_RETRIES = 5
REQUEST_TIMEOUT = 30
DELAY_BETWEEN_DOWNLOADS = 0.3


def safe_filename(name: str) -> str:
    return re.sub(r"[^\w\-]", "_", name)


def request_with_retry(method, url, **kwargs):
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
        except requests.exceptions.RequestException as e:
            print(f"  ⚠️ خطأ شبكة (محاولة {attempt}/{MAX_RETRIES}): {e}")
            time.sleep(2 * attempt)
            continue

        if resp.status_code == 429:
            retry_after = resp.json().get("retry_after", 2)
            print(f"  ⏳ تم تجاوز الحد المسموح، الانتظار {retry_after:.1f} ثانية...")
            time.sleep(retry_after + 0.5)
            continue

        return resp

    return None


def get_token() -> str:
    # يجرب أولاً متغير البيئة، وإذا ما لقاه يسأل المستخدم مباشرة
    token = os.getenv("DISCORD_BOT_TOKEN")
    if token:
        return token.strip()
    print("لم يتم العثور على DISCORD_BOT_TOKEN كمتغير بيئة.")
    token = input("الصق توكن البوت هنا واضغط Enter: ").strip()
    return token


def main():
    TOKEN = get_token()
    print("TOKEN:", "موجود ✅" if TOKEN else "غير موجود ❌")
    if not TOKEN:
        input("اضغط Enter للخروج...")
        return

    headers = {"Authorization": f"Bot {TOKEN}"}
    url = f"https://discord.com/api/v10/guilds/{GUILD_ID}/emojis"

    print("⏳ جاري جلب الإيموجيات...")
    r = request_with_retry("GET", url, headers=headers)

    if r is None:
        print("❌ فشل الاتصال بالسيرفر بعد عدة محاولات.")
        input("اضغط Enter للخروج...")
        return

    print("HTTP:", r.status_code)

    if r.status_code == 401:
        print("❌ التوكن غير صالح (Unauthorized). تأكد منه وحاول مرة أخرى.")
        input("اضغط Enter للخروج...")
        return

    if r.status_code == 403:
        print("❌ ليس لدى البوت صلاحية الوصول لهذا السيرفر (Forbidden).")
        input("اضغط Enter للخروج...")
        return

    if r.status_code == 404:
        print("❌ لم يتم العثور على السيرفر. تأكد من GUILD_ID.")
        input("اضغط Enter للخروج...")
        return

    if r.status_code != 200:
        print(r.text)
        input("اضغط Enter للخروج...")
        return

    emojis = r.json()
    print(f"✅ وجدنا {len(emojis)} إيموجي")

    if not emojis:
        print("لا توجد إيموجيات لتحميلها.")
        input("اضغط Enter للخروج...")
        return

    folder = Path("discord_emojis")
    folder.mkdir(exist_ok=True)

    downloaded = []
    failed = []
    used_names = set()

    for i, emoji in enumerate(emojis, 1):
        emoji_id = emoji.get("id")
        raw_name = emoji.get("name") or f"emoji_{i}"
        name = safe_filename(raw_name)
        ext = "gif" if emoji.get("animated") else "png"

        base_filename = f"{name}_{emoji_id}.{ext}"
        filename = base_filename
        suffix = 1
        while filename in used_names:
            filename = f"{name}_{emoji_id}_{suffix}.{ext}"
            suffix += 1
        used_names.add(filename)

        image_url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}?size=128"
        img = request_with_retry("GET", image_url)

        if img is not None and img.status_code == 200:
            path = folder / filename
            path.write_bytes(img.content)
            downloaded.append(path)
            print(f"[{i}/{len(emojis)}] ✅ {filename}")
        else:
            status = img.status_code if img is not None else "لا يوجد رد"
            print(f"[{i}/{len(emojis)}] ❌ {raw_name} (HTTP: {status})")
            failed.append(raw_name)

        time.sleep(DELAY_BETWEEN_DOWNLOADS)

    if downloaded:
        zip_path = Path("discord_emojis.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for path in downloaded:
                z.write(path, path.name)
        print()
        print(f"🎉 تم تحميل {len(downloaded)} من {len(emojis)}")
        print(f"📦 {zip_path.resolve()}")
    else:
        print("\n❌ لم يتم تحميل أي إيموجي.")

    if failed:
        print(f"\n⚠️ فشل تحميل {len(failed)}: {', '.join(failed)}")

    input("اضغط Enter للخروج...")


if __name__ == "__main__":
    main()
