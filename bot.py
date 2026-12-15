
import os
import re
import time
import asyncio
from collections import defaultdict, deque

from telegram import Update, ChatPermissions
from telegram.ext import (
    Application,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.environ["BOT_TOKEN"]

recent_messages = defaultdict(lambda: deque(maxlen=5))
user_warnings = defaultdict(int)

LINK_PATTERN = re.compile(
    r"(https?://|www\.|t\.me/|telegram\.me/|"
    r"@\w+|[\w.-]+\.(com|net|org|io|xyz|bd)\b)",
    re.IGNORECASE
)

PROMO_PATTERN = re.compile(
    r"(আমার বায়োতে|আমার bio তে|bio link|"
    r"লিংক আছে|লিংক দেখুন)",
    re.IGNORECASE
)


async def moderate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat

    if not message or not user or chat.type == "private":
        return

    try:
        member = await chat.get_member(user.id)

        if member.status in ("administrator", "creator"):
            return

        text = message.text or message.caption or ""
        if not text:
            return

        now = time.time()
        key = (chat.id, user.id)
        history = recent_messages[key]

        duplicate = text in history
        spam_link = bool(LINK_PATTERN.search(text))
        promotion = bool(PROMO_PATTERN.search(text))

        if duplicate or spam_link or promotion:
            await message.delete()

            user_warnings[key] += 1
            count = user_warnings[key]

            duration = (
                600 if count == 1
                else 3600 if count == 2
                else 86400
            )

            await chat.restrict_member(
                user.id,
                permissions=ChatPermissions(
                    can_send_messages=False
                ),
                until_date=int(now + duration),
            )

            return

        history.append(text)

    except Exception as error:
        print("Moderation error:", error)


async def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.StatusUpdate.ALL,
            moderate
        )
    )

    print("Group Guardian Bot Started!")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
