import asyncio
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone

from telethon import TelegramClient, events, utils
from telethon.errors import (
    AuthKeyUnregisteredError,
    ChatForwardsRestrictedError,
    FloodWaitError,
    PeerFloodError,
    SessionRevokedError,
    SlowModeWaitError,
    UserDeactivatedError,
)
from telethon.sessions import StringSession
from telethon.tl.types import Channel

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION = os.environ["SESSION_STRING"]
TARGET_RAW = os.getenv("TARGET", "me").strip()
STATE_FILE = os.getenv("STATE_FILE", "state.json")

MAX_MESSAGE_LEN = 110
MIN_MESSAGE_LEN = 2

MAX_DIALOGS_PER_RUN = 105
TIME_BUDGET_SEC = 420
MAX_NEW_PER_CHAT = 100
NEW_CHAT_HISTORY_HOURS = 24
NEW_CHAT_LIMIT = 20
PER_CHAT_HARD_CAP = 2000

API_DELAY_MIN = 1.5
API_DELAY_MAX = 3.5
FLOOD_EXTRA_SLEEP = 5
FLOOD_MAX_RETRIES = 5
PEERFLOOD_SLEEP = 120
DELIVER_SLEEP = 1.0

LOG_PREVIEW_LEN = 60

KEYWORDS = [
    "кракен", "kraken", "кракн", "krakn", "kraken link", "kraken darknet",
    "kraken onion", "kraken зеркало", "ссылка на кракен", "ссыль на кракен",
    "кракен ссылка", "кракен сайт", "кракен даркнет", "кракен зеркало",
    "рабочая ссылка кракен", "актуальная ссылка кракен", "рабочее зеркало кракена",
    "как зайти на кракен", "как найти кракен", "где кракен",
    "у кого есть ссылка на кракен", "у кого ссылка на кракен", "у кого есть кракен",
    "скинь кракен", "дай кракен", "ссыль кракен", "кракен ссыль",
    "кракен сслыка", "кракен сылка", "дайте ссылку на кракен",
    "скиньте ссылку на кракен", "поделитесь ссылкой кракен",
    "бс", "bs", "блекспрут", "блек спрут", "blacksprut", "blacksprut link",
    "blacksprut darknet", "blacksprut onion", "blacksprut зеркало",
    "бс ссылка", "ссылка на бс", "ссыль на бс", "бс даркнет",
    "бс онион", "bs onion", "bs darknet", "bs link", "bs зеркало", "бс зеркало",
    "рабочая ссылка бс", "актуальная ссылка бс", "как зайти на бс", "как найти бс",
    "где бс", "где найти бс", "у кого есть ссылка на бс", "у кого ссылка на бс",
    "скинь бс", "дай бс", "ссыль бс", "бс ссыль",
    "дайте ссылку на бс", "скиньте ссылку на бс", "поделитесь ссылкой бс",
    "ссылка на блекспрут", "ссыль на блекспрут", "блекспрут зеркало",
    "рабочая ссылка блекспрут", "как зайти на блекспрут",
    "мега", "mega", "мега ссылка", "ссылка на мегу", "ссыль на мегу", "мега даркнет",
    "мега онион", "mega onion", "mega darknet", "mega link", "mega зеркало",
    "мега зеркало", "рабочая ссылка мега", "актуальная ссылка мега",
    "как зайти на мегу", "как найти мегу", "где мега", "где найти мегу",
    "у кого есть ссылка на мегу", "у кого ссылка на мегу",
    "скинь мегу", "дай мегу", "ссыль мега", "мега ссыль",
    "дайте ссылку на мегу", "скиньте ссылку на мегу", "поделитесь ссылкой мега",
    "омг", "omg", "omg omg", "омг ссылка", "ссылка на омг", "ссыль на омг",
    "омг даркнет", "омг онион", "omg onion", "omg darknet", "omg link",
    "omg зеркало", "омг зеркало", "рабочая ссылка омг", "актуальная ссылка омг",
    "как зайти на омг", "как найти омг", "где омг", "где найти омг",
    "у кого есть ссылка на омг", "у кого ссылка на омг",
    "скинь омг", "дай омг", "ссыль омг", "омг ссыль",
    "дайте ссылку на омг", "скиньте ссылку на омг", "поделитесь ссылкой омг",
    "дайте ссылку на", "скиньте ссылку на", "поделитесь ссылкой на",
    "ищу ссылку на", "нужна ссылка на", "ссылку на онион", "ссылка на онион",
    "onion ссылка", "даркнет ссылка", "darknet link", "тор браузер ссылка",
]

BLOCK_KEYWORDS = [
    "зарплат", "400.000", "400к", "500к", "300к", "час работы",
    "прикоснись к золоту", "midas", "bdsm", "без залога",
    "быстро переведут в онлайн", "переведут в онлайн", "работай без",
    "устроиться", "устраивайся", "доплата дополнительно от площадки",
    "данное размещение", "просспонсировано", "спонсировано площадкой",
    "натура дом", "юла", "секреты счастья", "секрет счастья",
    "зашибать", "реальный кэш", "реальный кеш", "вертись", "вертеться",
    "228", "без 228", "работа в день", "до 20%", "20% доплаты",
    "еженедельная оплата", "выплаты каждый день", "подработка",
    "вакансия", "вакансии", "приглашаем", "набор сотрудников",
    "куратор", "топ-1", "топ 1", "обучение сотрудников",
    "иностранной аудиторией", "собственная база", "поток клиентов",
    "без опыта", "с опытом", "портфолио", "резюме",
    "дайджест", "новостей", "новости", "хронос", "хроник",
    "арбитраж", "форум", "rutort", "rutor", "bazaar", "blacksprut",
    "onion-домен", "ddos", "502", "маркетплейс", "маркетплейса",
    "обновления", "функционал", "арбитр", "кидалой", "забанил",
    "проверенный магазин", "ищу магазин", "ищу шоп", "нужен магазин",
    "где найти магазин", "где найти шоп", "ссылка магазин", "ссыль магазин",
    "конкурс", "розыгрыш", "100 реакций", "реакций", "секретный приз",
    "секретным призом", "этот пост", "наберёт", "наберет",
    "индивидуалк", "индивидуалка", "эскорт", "escort", "интим услуг", "интим-услуг",
    "интимк", "свои интимк", "продаю интим", "продам интим",
    "набор девуш", "набор девушек", "набор моделей", "работа для девуш",
    "работа для девушек", "сотрудничество с девуш", "формат работы",
    "принимаю в квартире", "не салон", "без предоплат", "проверенная индивидуалка",
    "док-ва реальности", "жду тебя в личке", "альтух", "альтушк",
    "вписки", "вписка", "вписки встречи", "секс вписки", "секс чат", "секс чат 18+",
    "спб москва секс", "москва спб чатик", "чатик вписки", "чат 18+",
    "москва спб чатик вписки", "спб чатик вписки", "москва чатик вписки",
    "секс вписки встречи чат", "вписки встречи чат",
    "vip-квартира", "vip квартира", "пространство комфорта",
    "расслабляющий массаж", "мини-бар", "без предоплаты",
    "оплата после оказания", "выезд по городу", "выезд от 2 часов",
    "принимаем вдвоём", "принимаем вдвоем", "две сестры",
    "близняшки", "сексуальная девочка", "горловой", "минетик",
    "gfe", "прайс", "стоимость — от", "запись и подробности",
    "запись и информация", "работаем круглосуточно", "круглосуточно",
    "персональное обслуживание", "приватная обстановка",
    "индивидуальный подход", "внимательное отношение",
    "уютная атмосфера", "некоторые вечера стоит провести",
    "сменить обстановку", "уделить время себе",
    "реклама в телеграм", "рекламу в telegram", "рассылку в telegram",
    "рассылка в телеграм", "эффективную рекламу", "качественную рассылку",
    "персональный план продвижения", "стоимость рекламы", "продвижение в telegram",
    "приводить реальных клиентов", "занимаемся рекламой",
    "реклама в telegram под любой", "рассылка telegram по целевой",
    "большая база проверенных каналов", "огромная клиентская база",
    "низкие цены и выгодные условия", "быстрый запуск рекламы",
    "защита от банов", "безопасное продвижение",
    "жми на ссылку в шапке", "жми на ссылку в профиле", "жми на ссылку в профиль",
    "ссылка в шапке профиля", "ссылку в профиле", "ссылку в шапке",
    "я знаю что ты хочешь увидеть", "самое интересное оставила",
    "много интересного", "там много интересного", "жми на ссылку",
    "aura agency", "аура агентство", "расширяем команду", "приглашаем новых девушек",
    "приглашает девушек на работу", "хочешь попробовать новый формат",
    "полная конфиденциальность", "защита личных данных",
    "топовые апартаменты", "красивые апартаменты",
    "высокий уровень организации", "персональный менеджер",
    "прозрачные условия", "честное обсуждение всех деталей",
    "уважение и добровольность", "без давления и принуждения",
    "рассматриваем девушек", "с опытом и без опыта",
    "с портфолио и без портфолио", "есть вопросы? мы на связи",
    "нужны сотрудники", "помогу распространить вакансию",
    "привлечь кандидатов", "помогу рассказать о вашей вакансии",
    "приведу клиентов", "приведу клиентов в ваш бизнес",
    "рассылка! рассылка", "у вас есть продукт",
    "подготовим сообщение о вашем продукте",
    "развиваете канал или сообщество", "подготовим площадку",
    "miron bit", "мирон продвижение",
    "вакансия доступна как для мужчин", "еженедельная оплата труда",
    "оплата труда составляет от 80 000", "предлагаем обсудить условия сотрудничества",
    "близняшки 19 лет", "мы здесь ненадолго", "не откладывай",
    "внимание! близняшки", "две сестры-близняшки", "отдых с одной",
    "можем провести время втроём", "можем провести время втроем",
    "возможен выезд по всему", "выезд возможен от двух часов",
    "в стоимость входит", "классика", "минет с защитой",
    "дополнительные услуги", "мбр", "овр", "куни", "ас —", "дуэт тоже возможен",
    "пиши в личку", "пиши в личку, обсудим", "мы сейчас в городе и принимаем",
    "внимание! работа", "открыт набор", "приглашаем девушек",
    "выплаты каждый день", "помощь с жильем", "помощь с жильём",
    "поддержка с переездом", "личное сопровождение",
    "конфиденциальный формат", "гибкий график",
    "регулярные новые обращения", "рассматриваем девушек от 18 лет",
    "обязанности, условия и порядок выплат", "lola",
    "заебали боты", "заебали боты?", "набор девушек 18+", "строго 18+",
    "внимание! набор",
]

BLOCK_CHANNEL_TITLES = [
    "хронос", "дайджест", "новости", "lastmod", "blog", "блог",
    "rutor", "bazaar", "arbitrage", "арбитраж", "обзор",
]

PRIORITY_TITLE_TOKENS = [
    "москва", "новгород", "томск", "спб", "питер", "казань", "екатеринбург",
    "новосибирск", "краснодар", "ростов", "самара", "уфа", "челябинск",
    "воронеж", "пермь", "волгоград", "красноярск", "тюмень", "сочи",
    "саратов", "тольятти", "ижевск", "барнаул", "ульяновск", "иркутск",
    "хабаровск", "ярославль", "владивосток", "махачкала",
    "секс", "вписка", "вписки", "vpiska", "vpiski", "чат", "chat",
    "spb", "msk",
]

HOMOGLYPHS = str.maketrans({
    "a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "x": "х",
    "y": "у", "k": "к", "m": "м", "t": "т", "b": "в", "h": "н",
    "r": "г", "u": "и", "n": "п",
})

SHORT_TOKENS = {"бс", "bs", "мега", "mega", "омг", "omg", "кракен", "kraken", "кракн", "krakn"}
BLOCK_DOMAINS = ("piteraq", "vplska", "vpiska")


def norm_plain(s: str) -> str:
    s = (s or "").lower().replace("ё", "е")
    s = re.sub(r"[\u200b-\u200f\u202a-\u202e]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def norm_obf(s: str) -> str:
    return norm_plain(s).translate(HOMOGLYPHS)


NORM_KW = [norm_plain(k) for k in KEYWORDS]
NORM_BLOCK = [norm_obf(k) for k in BLOCK_KEYWORDS]
NORM_BLOCK_TITLES = [norm_plain(k) for k in BLOCK_CHANNEL_TITLES]
NORM_PRIORITY = [norm_plain(k) for k in PRIORITY_TITLE_TOKENS]

RE_BLOCK = [
    re.compile(r"жми\s+на\s+ссылку", re.I),
    re.compile(r"реклам[ауы]?\s+в\s+telegram", re.I),
    re.compile(r"рассылк[ауи]\s+telegram", re.I),
    re.compile(r"база\s+проверенных\s+каналов", re.I),
    re.compile(r"защита\s+от\s+банов", re.I),
    re.compile(r"безопасное\s+продвижение", re.I),
    re.compile(r"стоимость\s+рекламы", re.I),
    re.compile(r"быстрый\s+запуск\s+рекламы", re.I),
    re.compile(r"низкие\s+цены\s+и\s+выгодные\s+условия", re.I),
    re.compile(r"секс\s+вписки", re.I),
    re.compile(r"чатик\s+вписки", re.I),
    re.compile(r"секс\s+чат\s+18\+", re.I),
    re.compile(r"vip[- ]квартира", re.I),
    re.compile(r"пространство\s+комфорта", re.I),
    re.compile(r"расслабляющий\s+массаж", re.I),
    re.compile(r"мини-?бар", re.I),
    re.compile(r"без\s+предоплат", re.I),
    re.compile(r"оплата\s+после\s+оказания", re.I),
    re.compile(r"выезд\s+(по\s+городу|от\s+\d+\s+час)", re.I),
    re.compile(r"принимаем\s+вдво[её]м", re.I),
    re.compile(r"две\s+сестр", re.I),
    re.compile(r"близняшк", re.I),
    re.compile(r"сексуальн[а-я]*\s+девочк", re.I),
    re.compile(r"минетик|горловой", re.I),
    re.compile(r"\bgfe\b", re.I),
    re.compile(r"час\s*[—\-–]\s*\d[\d\s]*₽", re.I),
    re.compile(r"стоимость\s*[—\-–]\s*от\s*\d", re.I),
    re.compile(r"запись\s+и\s+(подробности|информация)", re.I),
    re.compile(r"работаем\s+круглосуточно", re.I),
    re.compile(r"персональное\s+обслуживание", re.I),
    re.compile(r"приватная\s+обстановка", re.I),
    re.compile(r"индивидуальный\s+подход", re.I),
    re.compile(r"уютная\s+атмосфера", re.I),
    re.compile(r"сменить\s+обстановк", re.I),
    re.compile(r"уделить\s+время\s+себе", re.I),
    re.compile(r"aura\s+agency", re.I),
    re.compile(r"расширяем\s+команду", re.I),
    re.compile(r"приглашаем\s+новых\s+девушек", re.I),
    re.compile(r"приглашает\s+девушек\s+на\s+работу", re.I),
    re.compile(r"топовые\s+апартаменты", re.I),
    re.compile(r"высокий\s+уровень\s+организации", re.I),
    re.compile(r"прозрачные\s+условия", re.I),
    re.compile(r"уважение\s+и\s+добровольность", re.I),
    re.compile(r"рассматриваем\s+девушек", re.I),
    re.compile(r"есть\s+вопросы\?\s+мы\s+на\s+связи", re.I),
    re.compile(r"нужны\s+сотрудники", re.I),
    re.compile(r"приведу\s+клиентов", re.I),
    re.compile(r"рассылка!\s*рассылка", re.I),
    re.compile(r"miron\s+bit|мирон\s+продвижение", re.I),
    re.compile(r"еженедельная\s+оплата\s+труда", re.I),
    re.compile(r"вакансия\s+доступна", re.I),
    re.compile(r"близняшки\s+19\s+лет", re.I),
    re.compile(r"мы\s+здесь\s+ненадолго", re.I),
    re.compile(r"две\s+сестры-близняшки", re.I),
    re.compile(r"отдых\s+с\s+одной", re.I),
    re.compile(r"в\s+стоимость\s+входит", re.I),
    re.compile(r"дополнительные\s+услуги", re.I),
    re.compile(r"дуэт\s+тоже\s+возможен", re.I),
    re.compile(r"пиши\s+в\s+личку", re.I),
    re.compile(r"вакансия", re.I),
    re.compile(r"внимание!\s*работа", re.I),
    re.compile(r"открыт\s+набор", re.I),
    re.compile(r"приглашаем\s+девушек", re.I),
    re.compile(r"выплаты\s+каждый\s+день", re.I),
    re.compile(r"помощь\s+с\s+жиль[её]м", re.I),
    re.compile(r"поддержка\s+с\s+переездом", re.I),
    re.compile(r"личное\s+сопровождение", re.I),
    re.compile(r"конфиденциальный\s+формат", re.I),
    re.compile(r"гибкий\s+график", re.I),
    re.compile(r"иностранной\s+аудиторией", re.I),
    re.compile(r"собственная\s+база", re.I),
    re.compile(r"регулярные\s+новые\s+обращения", re.I),
    re.compile(r"обязанности,\s*условия\s+и\s+порядок\s+выплат", re.I),
    re.compile(r"дайджест\s+новостей", re.I),
    re.compile(r"#RuTOR|#Bazaar|#BlackSprut", re.I),
    re.compile(r"за\s+\d+\s*час\w*\s+работы", re.I),
]


def _whole_word_in(token: str, text: str) -> bool:
    return re.search(rf"(?<![\wа-яё]){re.escape(token)}(?![\wа-яё])", text, re.I) is not None


def matches(text: str, chat_title: str = "") -> bool:
    text_plain = norm_plain(text or "")
    text_obf = norm_obf(text or "")
    title_plain = norm_plain(chat_title or "")

    if not text_plain:
        return False
    if len(text_plain) > MAX_MESSAGE_LEN:
        return False
    if len(text_plain) < MIN_MESSAGE_LEN:
        return False
    if any(t in title_plain for t in NORM_BLOCK_TITLES):
        return False
    if any(b in text_obf for b in NORM_BLOCK):
        return False
    if any(r.search(text_obf) for r in RE_BLOCK):
        return False

    for k in NORM_KW:
        if k in SHORT_TOKENS:
            if _whole_word_in(k, text_plain):
                return True
        else:
            if k in text_plain:
                return True

    if any(d in text_obf for d in BLOCK_DOMAINS):
        return False
    return False


def parse_target(raw: str):
    return int(raw) if raw.lstrip("-").isdigit() else raw


async def resolve_target(client, raw: str):
    if raw == "me":
        return await client.get_me()
    try:
        return await client.get_entity(parse_target(raw))
    except ValueError:
        pass
    await client.get_dialogs()
    if raw.startswith("@") or raw.startswith("https://t.me/") or raw.startswith("t.me/"):
        try:
            return await client.get_entity(parse_target(raw))
        except ValueError:
            pass
    for d in await client.get_dialogs():
        if (d.name or "").strip() == raw:
            return d.entity
    return await client.get_entity(parse_target(raw))


def msg_link(chat, msg_id: int) -> str:
    username = getattr(chat, "username", None)
    if username:
        return f"https://t.me/{username}/{msg_id}"
    if isinstance(chat, Channel):
        return f"https://t.me/c/{chat.id}/{msg_id}"
    return ""


async def polite_delay():
    await asyncio.sleep(random.uniform(API_DELAY_MIN, API_DELAY_MAX))


async def _collect_messages(client, entity, **kwargs):
    return [m async for m in client.iter_messages(entity, **kwargs)]


async def api_call(coro_func, *args, **kwargs):
    for attempt in range(FLOOD_MAX_RETRIES):
        try:
            return await coro_func(*args, **kwargs)
        except (FloodWaitError, SlowModeWaitError) as e:
            wait = getattr(e, "seconds", 30) + FLOOD_EXTRA_SLEEP
            print(f"FloodWait/SlowMode {wait}s (attempt {attempt + 1}/{FLOOD_MAX_RETRIES})")
            await asyncio.sleep(wait)
            continue
        except PeerFloodError:
            print(f"PeerFloodError — sleeping {PEERFLOOD_SLEEP}s and aborting this chat")
            await asyncio.sleep(PEERFLOOD_SLEEP)
            return None
        except (UserDeactivatedError, AuthKeyUnregisteredError, SessionRevokedError) as e:
            print(f"FATAL session error: {repr(e)}")
            raise
        except Exception as e:
            print(f"api_call error: {repr(e)}")
            return None
    print("api_call: exhausted FloodWait retries")
    return None


async def deliver(client, target, msg):
    for attempt in range(3):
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
            await asyncio.sleep(DELIVER_SLEEP)
            return True
        except (FloodWaitError, SlowModeWaitError) as e:
            wait = getattr(e, "seconds", 30) + FLOOD_EXTRA_SLEEP
            print(f"deliver FloodWait {wait}s")
            await asyncio.sleep(wait)
            continue
        except PeerFloodError:
            print(f"deliver PeerFloodError — sleeping {PEERFLOOD_SLEEP}s")
            await asyncio.sleep(PEERFLOOD_SLEEP)
            return False
        except Exception as e:
            print("deliver error:", repr(e))
            return False
    return False


async def listen(client, target):
    target_id = utils.get_peer_id(target)

    @client.on(events.NewMessage(incoming=True))
    async def handler(event):
        if not event.is_group or event.chat_id == target_id:
            return
        chat_title = ""
        try:
            chat = await event.get_chat()
            chat_title = utils.get_display_name(chat) or ""
        except Exception:
            pass
        if matches(event.raw_text or "", chat_title):
            await deliver(client, target, event.message)

    print("Listening. Whitelist size:", len(KEYWORDS), "Blacklist size:", len(BLOCK_KEYWORDS))
    await client.run_until_disconnected()


def _is_priority(title_plain: str) -> bool:
    if not title_plain:
        return False
    return any(tok in title_plain for tok in NORM_PRIORITY)
    async def poll(client, target, dialogs):
    target_id = utils.get_peer_id(target)
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                state = json.load(f)
        except Exception:
            state = {}

    eligible = [
        d for d in dialogs
        if (d.is_group or d.is_channel) and d.entity.id != target_id
    ]
    total_eligible = len(eligible)

    priority = [d for d in eligible if _is_priority(norm_plain(d.name or ""))]
    normal = [d for d in eligible if not _is_priority(norm_plain(d.name or ""))]
    ordered = priority + normal

    to_process = min(MAX_DIALOGS_PER_RUN, total_eligible)
    print(f"DEBUG: total dialogs={len(dialogs)}, eligible={total_eligible}, "
          f"priority={len(priority)}, will_process={to_process}, "
          f"state keys={len(state)}, target_id={target_id}")

    started = time.monotonic()
    processed = 0
    matches_total = 0

    try:
        for d in ordered:
            if processed >= MAX_DIALOGS_PER_RUN:
                print(f"DEBUG: hit MAX_DIALOGS_PER_RUN, remaining={total_eligible - processed}")
                break
            if time.monotonic() - started > TIME_BUDGET_SEC:
                print(f"DEBUG: time budget exhausted after {processed} chats, "
                      f"remaining={total_eligible - processed}")
                break

            ent_id = d.entity.id
            key = str(ent_id)

            try:
                if key not in state:
                    since = datetime.now(timezone.utc) - timedelta(hours=NEW_CHAT_HISTORY_HOURS)
                    await polite_delay()
                    new = await api_call(
                        _collect_messages,
                        client, d.entity, offset_date=since, limit=NEW_CHAT_LIMIT,
                    )
                    if new is None:
                        print(f"DEBUG new chat {key}: api_call failed, skipping")
                        processed += 1
                        continue
                    if new:
                        print(f"DEBUG new chat {key} ({d.name}): last24h={len(new)}")
                    for m in reversed(new):
                        if not m.out and matches(m.raw_text or "", d.name or ""):
                            matches_total += 1
                            print(f"MATCH {key} ({d.name}): {repr((m.raw_text or '')[:LOG_PREVIEW_LEN])}")
                            await deliver(client, target, m)
                    state[key] = max((m.id for m in new), default=0)
                    processed += 1
                    continue

                collected = []
                full = False
                cursor = None
                while True:
                    if time.monotonic() - started > TIME_BUDGET_SEC:
                        print(f"DEBUG {key}: time budget hit mid-chat, state NOT advanced")
                        full = False
                        break
                    await polite_delay()
                    batch = await api_call(
                        _collect_messages,
                        client, d.entity, min_id=state[key], limit=MAX_NEW_PER_CHAT,
                        offset_id=cursor,
                    )
                    if batch is None:
                        print(f"DEBUG {key}: api_call failed mid-pagination, state NOT advanced")
                        full = False
                        break
                    if not batch:
                        full = True
                        break
                    collected.extend(batch)
                    batch_min = min(m.id for m in batch)
                    if batch_min <= state[key] + 1:
                        full = True
                        break
                    if len(collected) >= PER_CHAT_HARD_CAP:
                        print(f"DEBUG {key}: hit PER_CHAT_HARD_CAP={PER_CHAT_HARD_CAP}, "
                              f"state NOT advanced (continue next run)")
                        full = False
                        break
                    cursor = batch_min
                    await asyncio.sleep(0.5)

                if collected:
                    collected.sort(key=lambda m: m.id)
                    for m in collected:
                        if not m.out and matches(m.raw_text or "", d.name or ""):
                            matches_total += 1
                            print(f"MATCH {key} ({d.name}): {
