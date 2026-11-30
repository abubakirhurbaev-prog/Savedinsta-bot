import glob
import os
import re
import subprocess
import telebot

# 1. Shu yerga @BotFather dan olgan tokeningizni yozing
# (yoki muhit o'zgaruvchisiga BOT_TOKEN qilib bering)
BOT_TOKEN = os.getenv("BOT_TOKEN", "9205735056:AAEZ8gck5pd7b_mEDjWHhxZ9malTWGcLv64")

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

bot = telebot.TeleBot(BOT_TOKEN)

SUPPORTED_PATTERNS = [
    r"instagram\.com/(reel|reels|p|tv)/",
    r"tiktok\.com/",
    r"vm\.tiktok\.com/",
    r"youtube\.com/watch",
    r"youtube\.com/shorts/",
    r"youtu\.be/",
]


def extract_url(text: str):
  match = re.search(r"https?://[^\s]+", text or "", re.IGNORECASE)
  return match.group(0) if match else None


def is_supported(url: str) -> bool:
  return any(re.search(pat, url, re.IGNORECASE) for pat in SUPPORTED_PATTERNS)


def download_video(url: str, output_template: str):
  cmd = [
      "yt-dlp",
      "-f",
      "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
      "--merge-output-format",
      "mp4",
      "--no-playlist",
      "-o",
      output_template,
      url,
  ]
  subprocess.run(cmd, check=True, timeout=120)


@bot.message_handler(commands=["start"])
def start_handler(message):
  bot.send_message(
      message.chat.id,
      "Assalomu alaykum!\n\nMenga *Instagram*, *TikTok* yoki *YouTube* video"
      " havolasini yuboring — men videoni saqlab, sizga tashlab beraman.",
      parse_mode="Markdown",
  )


@bot.message_handler(func=lambda m: bool(m.text) and not m.text.startswith("/"))
def link_handler(message):
  chat_id = message.chat.id
  url = extract_url(message.text)

  if not url:
    bot.send_message(chat_id, "Iltimos, video havolasini yuboring.")
    return

  if not is_supported(url):
    bot.send_message(
        chat_id, "Faqat Instagram, TikTok va YouTube havolalari qabul qilinadi."
    )
    return

  wait_msg = bot.send_message(chat_id, "⏳ Video yuklanmoqda...")
  prefix = f"vid_{chat_id}_{message.message_id}"
  output_template = os.path.join(DOWNLOAD_DIR, f"{prefix}.%(ext)s")

  try:
    download_video(url, output_template)
    matched_files = glob.glob(os.path.join(DOWNLOAD_DIR, f"{prefix}.*"))
    mp4_files = [f for f in matched_files if f.endswith(".mp4")]
    video_file = (
        mp4_files[0] if mp4_files else (matched_files[0] if matched_files else None)
    )

    if not video_file or not os.path.exists(video_file):
      raise FileNotFoundError("Yuklangan video topilmadi")

    with open(video_file, "rb") as vid:
      bot.send_video(chat_id, vid, caption="✅ Video saqlandi!")

    for f in matched_files:
      try:
        os.remove(f)
      except OSError:
        pass

    try:
      bot.delete_message(chat_id, wait_msg.message_id)
    except Exception:
      pass
  except Exception as e:
    print("Xato:", e)
    bot.edit_message_text(
        "❌ Videoni yuklab bo'lmadi. Havola yopiq bo'lishi yoki tizimda"
        " yt-dlp / ffmpeg o'rnatilmagan bo'lishi mumkin.",
        chat_id=chat_id,
        message_id=wait_msg.message_id,
    )


if __name__ == "__main__":
  print("Bot ishga tushdi...")
  bot.infinity_polling(skip_pending=True)
