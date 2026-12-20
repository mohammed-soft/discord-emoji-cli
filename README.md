# Discord Emoji CLI

A lightweight **Python** CLI toolkit for backing up, bulk-deleting, and bulk-uploading custom **Discord** server emojis via the Discord REST API, featuring automatic `429 Retry-After` rate-limit handling and resumeable upload progress.

---

## Included Scripts

| Script | Description |
| :--- | :--- |
| `dump_emojis.py` | Downloads all custom emojis from a Discord server and packages them into a local folder and `.zip` archive. |
| `upload_emojis.py` | Bulk-uploads emojis from `discord_emojis_recolored/` to a server, saving progress in `upload_progress.json` so interrupted runs can resume safely. |
| `delete_all_emojis.py` | Bulk-deletes all custom emojis from a server with rate-limit retry handling. |

---

## Requirements

- **Python 3.9+**
- A Discord Bot added to your server with the **Manage Expressions / Manage Emojis and Stickers** permission

---

## Installation & Usage

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables (or enter them interactively when prompted)

**PowerShell (Windows):**
```powershell
$env:DISCORD_BOT_TOKEN="your_bot_token_here"
$env:DISCORD_GUILD_ID="your_server_id_here"
```

**Linux / macOS:**
```bash
export DISCORD_BOT_TOKEN="your_bot_token_here"
export DISCORD_GUILD_ID="your_server_id_here"
```

### 3. Run the Desired Tool

- **Backup all server emojis:**
  ```bash
  python dump_emojis.py
  ```
- **Bulk-upload emojis** (place image files inside `discord_emojis_recolored/`):
  ```bash
  python upload_emojis.py
  ```
- **Delete all server emojis (use with caution):**
  ```bash
  python delete_all_emojis.py
  ```

---

## Privacy & Security

- Never hardcode `DISCORD_BOT_TOKEN` or `DISCORD_GUILD_ID` inside the scripts.
- All downloaded emoji folders, `.zip` archives, `.env`, and `upload_progress.json` are excluded via `.gitignore`.
