import asyncio
import json
import os
import sys

from telethon import TelegramClient, events, utils
from telethon.errors import ChatForwardsRestrictedError, FloodWaitError
from telethon.sessions import StringSession
from telethon.tl.types import Channel

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION = os.environ["SESSION_STRING"]
TARGET_RAW = os.getenv("TARGET", "me").strip()
STATE_FILE = os.getenv("STATE_FILE", "state.json")
KEYWORDS = [
    k.strip()
    for k in os.getenv(
        "KEYWORDS", "есть ссылка,дайте ссылку,у кого есть ссылка,магазин"
    ).split(",")
    if k.strip()
]


def norm(s: str) -> str:
    return (s or "").lower().replace("ё", "е")


NORM_KW = [norm(k) for k in KEYWORDS]


def matches(text: str) -> bool:
    t = norm(text)
    return any(k in t for k in NORM_KW)


def parse_target(raw: str):
    return int(raw) if raw.lstrip("-").isdigit() else raw


async def resolve_target(client, dialogs, raw: str):
    if raw == "me" or raw.startswith("@") or raw.lstrip("-").isdigit():
        return await client.get_entity(parse_target(raw))
    for d in dialogs:
        if d.name == raw:
            return d.entity
    sys.exit(f"Чат с названием «{raw}» не найден среди ваших диалогов")


def msg_link(chat, msg_id: int) -> str:
    username = getattr(chat, "username", None)
    if username:
        return f"https://t.me/{username}/{msg_id}"
    if isinstance(chat, Channel):
        return f"https://t.me/c/{chat.id}/{msg_id}"
    return ""


async def deliver(client, target, msg):
    for attempt in range(2):
        try:
            try:
                await client.forward_messages(target, msg)
            except ChatForwardsRestrictedError:
                chat = await msg.get_chat()
                sender = await msg.get_sender()
                who = utils.get_display_name(sender) if sender else "?"
                title = utils.get_display_name(chat)
                text = f"📌 {title} — {who}\n\n{msg.text}\n\n{msg_link(chat, msg.id)}"
                await client.send_message(target, text.strip())
            return
        except FloodWaitError as e:
            await asyncio.sleep(e.seconds + 1)
        except Exception as e:
            print("deliver error:", repr(e))
            return


async def listen(client, target):
    target_id = utils.get_peer_id(target)

    @client.on(events.NewMessage(incoming=True))
    async def handler(event):
        if not event.is_group or event.chat_id == target_id:
            return
        if matches(event.raw_text):
            await deliver(client, target, event.message)

    print("Слушаю группы. Ключевые слова:", KEYWORDS)
    await client.run_until_disconnected()


async def poll(client, target, dialogs):
    target_id = utils.get_peer_id(target)
    state = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)

    for d in dialogs:
        if not d.is_group or d.id == target_id:
            continue
        key = str(d.id)
        if key not in state:
            state[key] = d.message.id if d.message else 0
            continue
        new = [m async for m in client.iter_messages(d.entity, min_id=state[key], limit=300)]
        for m in reversed(new):
            if not m.out and matches(m.raw_text):
                await deliver(client, target, m)
                await asyncio.sleep(1)
        if new:
            state[key] = max(m.id for m in new)

    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "listen"
    client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
    await client.connect()
    if not await client.is_user_authorized():
        sys.exit("SESSION_STRING недействителен — создайте заново")
    try:
        dialogs = await client.get_dialogs()
        target = await resolve_target(client, dialogs, TARGET_RAW)
        if mode == "poll":
            await poll(client, target, dialogs)
        else:
            await listen(client, target)
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
