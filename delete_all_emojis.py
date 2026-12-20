# ============================================================
# [Quick Setup]
# - DISCORD_BOT_TOKEN : Discord Bot Token (env var or interactive prompt)
# - DISCORD_GUILD_ID  : Target Discord Server ID (env var or interactive prompt)
# ============================================================

import os
import time

import requests

GUILD_ID = os.getenv("DISCORD_GUILD_ID", "").strip() or input("Enter your Discord Server ID (DISCORD_GUILD_ID): ").strip()

MAX_RETRIES = 5
REQUEST_TIMEOUT = 30
DELAY_BETWEEN_DELETES = 1.0


def get_token() -> str:
    token = os.getenv("DISCORD_BOT_TOKEN")
    if token:
        return token.strip()
    print("لم يتم العثور على DISCORD_BOT_TOKEN كمتغير بيئة.")
    token = input("الصق توكن البوت هنا واضغط Enter: ").strip()
    return token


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

    headers = {"Authorization": f"Bot {TOKEN}"}
    list_url = f"https://discord.com/api/v10/guilds/{GUILD_ID}/emojis"

    print("⏳ جاري جلب قائمة الإيموجيات الحالية...")
    r = request_with_retry("GET", list_url, headers=headers)

    if r is None or r.status_code != 200:
        status = r.status_code if r is not None else "لا يوجد رد"
        print(f"❌ فشل جلب القائمة (HTTP: {status})")
        if r is not None:
            print(r.text)
        input("اضغط Enter للخروج...")
        return

    emojis = r.json()
    print(f"✅ وجدنا {len(emojis)} إيموجي بالسيرفر")

    if not emojis:
        print("لا توجد إيموجيات لحذفها.")
        input("اضغط Enter للخروج...")
        return

    # تأكيد قبل الحذف - عملية لا يمكن التراجع عنها
    print("\n⚠️ تحذير: هذا سيحذف جميع الإيموجيات من السيرفر ولا يمكن التراجع!")
    confirm = input(f"اكتب 'حذف' للتأكيد وحذف كل الـ {len(emojis)} إيموجي: ").strip()
    if confirm != "حذف":
        print("تم الإلغاء. لم يتم حذف أي شيء.")
        input("اضغط Enter للخروج...")
        return

    deleted = []
    failed = []

    for i, emoji in enumerate(emojis, 1):
        emoji_id = emoji.get("id")
        name = emoji.get("name") or emoji_id
        delete_url = f"https://discord.com/api/v10/guilds/{GUILD_ID}/emojis/{emoji_id}"

        resp = request_with_retry("DELETE", delete_url, headers=headers)

        if resp is not None and resp.status_code == 204:
            print(f"[{i}/{len(emojis)}] ✅ حُذف: {name}")
            deleted.append(name)
        else:
            status = resp.status_code if resp is not None else "لا يوجد رد"
            text = resp.text if resp is not None else ""
            print(f"[{i}/{len(emojis)}] ❌ فشل حذف {name} (HTTP: {status}) {text[:150]}")
            failed.append(name)

        time.sleep(DELAY_BETWEEN_DELETES)

    print()
    print(f"🎉 تم حذف {len(deleted)} من {len(emojis)}")
    if failed:
        print(f"⚠️ فشل حذف {len(failed)}: {', '.join(failed)}")

    input("اضغط Enter للخروج...")


if __name__ == "__main__":
    main()
