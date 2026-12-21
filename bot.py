import asyncio, json, os, random, re, sys, time
from datetime import datetime, timedelta, timezone
from telethon import TelegramClient, events, utils
from telethon.errors import ChatForwardsRestrictedError, FloodWaitError, PeerFloodError, SlowModeWaitError
from telethon.sessions import StringSession
from telethon.tl.types import Channel

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION = os.environ["SESSION_STRING"]
TARGET_RAW = os.getenv("TARGET", "me").strip()
STATE_FILE = os.getenv("STATE_FILE", "state.json")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
NOTIFY_CHAT_RAW = os.getenv("NOTIFY_CHAT", "").strip()
NOTIFY_CHAT = int(NOTIFY_CHAT_RAW) if NOTIFY_CHAT_RAW.lstrip("-").isdigit() else None

MAX_LEN, MIN_LEN = 220, 2
MAX_DIALOGS = 105
TIME_BUDGET = 900
MAX_NEW = 100
NEW_CHAT_HOURS = 24
NEW_CHAT_LIMIT = 20
PER_CHAT_HARD_CAP = 12000
FLOOD_THRESHOLD = 12000
FLOOD_SKIP_CYCLES = 0
API_DELAY = (1.0, 2.5)
FLOOD_EXTRA = 5
FLOOD_RETRIES = 5
PEERFLOOD_SLEEP = 120
DELIVER_SLEEP = 1.0
LOG_PREVIEW = 60
KEYWORDS = [
    # --- KRAKEN ---
    "кракен", "кракена", "кракену", "кракеном", "кракене", "kraken", "кракн", "krakn",
    "kraken link", "kraken darknet", "kraken onion", "kraken зеркало",
    "kraken mirror", "kraken site", "kraken v3", "kraken official",
    "ссылка на кракен", "ссыль на кракен", "ссылка на кракена", "ссыль на кракена",
    "кракен ссылка", "кракен сайт", "кракен даркнет", "кракен зеркало",
    "рабочая ссылка кракен", "актуальная ссылка кракен", "рабочее зеркало кракена",
    "как зайти на кракен", "как найти кракен", "где кракен", "где найти кракен",
    "у кого есть ссылка на кракен", "у кого ссылка на кракен", "у кого есть кракен",
    "скинь кракен", "скинь кракена", "дай кракен", "дай кракена",
    "дайте кракен", "дайте кракена", "кинь кракен", "кинь кракена",
    "киньте кракен", "киньте кракена", "накинь кракен", "накиньте кракен",
    "накидайте кракен", "ссыль кракен", "кракен ссыль",
    "скинь плиз кракен", "скинь пж кракен", "дай пж кракен", "дайте пж кракен",
    "подскажите кракен", "подскажи кракен", "подскажите где кракен",
    "может кто скинуть кракен", "может кто дать кракен", "может кто знает кракен",
    "в лс кракен", "в личку кракен", "в лс ссылку кракен", "в личку ссылку кракен",
    "закинь кракен", "залейте кракен", "поделись кракеном", "поделись ссылкой кракен",
    "кракен не работает", "кракен не пашет", "кракен сдох", "кракен заблокировали",
    "ссылка кракен не работает", "ссылка кракен сдохла", "старая ссылка кракен",
    "что с кракеном", "кракен работает ли", "кракен еще работает", "кракен жив",
    "onion kraken", "kraken v3 onion", "v3 onion кракен",
    "кракен сслыка", "кракен сылка", "кракен сыллка", "кркен", "кракeн",
    "кркн", "krkn", "крак", "krak", "кrакен", "кpaкен",
    "дайте ссылку на кракен", "скиньте ссылку на кракен", "поделитесь ссылкой кракен",
    "вход кракен", "вход на кракен", "авторизация кракен", "регистрация кракен",

    # --- BLACKSPRUT / БС ---
    "бс", "bs", "блекспрут", "блекспрута", "блекспруту", "блекспрутом", "блек спрут",
    "blacksprut", "blacksprut link", "blacksprut darknet", "blacksprut onion",
    "blacksprut зеркало", "blacksprut mirror", "blacksprut site", "blacksprut official",
    "бс ссылка", "ссылка на бс", "ссыль на бс", "бс даркнет",
    "бс онион", "bs onion", "bs darknet", "bs link", "bs зеркало", "бс зеркало",
    "рабочая ссылка бс", "актуальная ссылка бс", "как зайти на бс", "как найти бс",
    "где бс", "где найти бс", "у кого есть ссылка на бс", "у кого ссылка на бс",
    "скинь бс", "дай бс", "дайте бс", "кинь бс", "киньте бс",
    "накинь бс", "накиньте бс", "ссыль бс", "бс ссыль",
    "скинь пж бс", "дай пж бс", "дайте пж бс",
    "подскажите бс", "подскажи бс", "может кто скинуть бс",
    "в лс бс", "в личку бс", "в лс ссылку бс", "в личку ссылку бс",
    "бс не работает", "бс сдох", "ссылка бс не работает", "бс заблокировали",
    "что с бс", "бс работает ли", "бс еще работает", "бс жив",
    "дайте ссылку на бс", "скиньте ссылку на бс", "поделитесь ссылкой бс",
    "ссылка на блекспрут", "ссыль на блекспрут", "блекспрут зеркало",
    "рабочая ссылка блекспрут", "как зайти на блекспрут",
    "блекспрут не работает", "блекспрут сдох",
    "дайте блекспрут", "скинь блекспрут", "дай блекспрут", "кинь блекспрут",
    "вход блекспрут", "вход на блекспрут", "регистрация блекспрут",

    # --- MEGA / МЕГА ---
    "мега", "мегу", "мегой", "меге", "mega",
    "мега ссылка", "ссылка на мегу", "ссыль на мегу", "мега даркнет",
    "мега онион", "mega onion", "mega darknet", "mega link", "mega зеркало",
    "mega mirror", "mega site", "mega official",
    "мега зеркало", "рабочая ссылка мега", "актуальная ссылка мега",
    "как зайти на мегу", "как найти мегу", "где мега", "где найти мегу",
    "у кого есть ссылка на мегу", "у кого ссылка на мегу",
    "скинь мегу", "дай мегу", "дайте мегу", "кинь мегу", "киньте мегу",
    "накинь мегу", "накидайте мегу", "накиньте мегу",
    "мегу дайте", "мегу скиньте", "мегу плиз", "мегу пж",
    "скинь пж мегу", "дай пж мегу", "дайте пж мегу",
    "подскажите мегу", "подскажи мегу", "может кто скинуть мегу",
    "в лс мегу", "в личку мегу", "в лс ссылку мегу", "в личку ссылку мегу",
    "мега не работает", "мега сдох", "ссылка мега не работает", "мегу заблокировали",
    "что с мегой", "мега работает ли", "мега еще работает", "мега жив",
    "дайте ссылку на мегу", "скиньте ссылку на мегу", "поделитесь ссылкой мега",
    "поделись мегой", "закинь мегу", "залейте мегу",
    "вход мега", "вход на мегу", "регистрация мега",

    # --- OMG / ОМГ ---
    "омг", "омгу", "омге", "omg", "omg omg",
    "омг ссылка", "ссылка на омг", "ссыль на омг",
    "омг даркнет", "омг онион", "omg onion", "omg darknet", "omg link",
    "omg зеркало", "омг зеркало", "omg mirror", "omg site", "omg official",
    "рабочая ссылка омг", "актуальная ссылка омг",
    "как зайти на омг", "как найти омг", "где омг", "где найти омг",
    "у кого есть ссылка на омг", "у кого ссылка на омг",
    "скинь омг", "дай омг", "дайте омг", "кинь омг", "киньте омг",
    "накинь омг", "накиньте омг", "омг дайте", "омг скиньте",
    "ссыль омг", "омг ссыль",
    "скинь пж омг", "дай пж омг", "дайте пж омг",
    "подскажите омг", "подскажи омг", "может кто скинуть омг",
    "в лс омг", "в личку омг", "в лс ссылку омг", "в личку ссылку омг",
    "омг не работает", "омг сдох", "ссылка омг не работает",
    "что с омг", "омг работает ли", "омг еще работает", "омг жив",
    "дайте ссылку на омг", "скиньте ссылку на омг", "поделитесь ссылкой омг",
    "дайте омгу", "скинь омгу",
    "вход омг", "вход на омг", "регистрация омг",

    # --- ЗМ / ЗЕЛЕНЫЙ МИР ---
    "зм", "zm", "зеленый мир", "зелёный мир", "зеленого мира", "зелёного мира",
    "зеленому миру", "зеленым миром",
    "зеленыймир", "зелёныймир",
    "zeleny mir", "zeleniy mir", "zelenyi mir", "green world",
    "зм ссылка", "ссылка на зм", "ссыль на зм", "зм даркнет",
    "зм онион", "zm onion", "zm darknet", "zm link", "zm зеркало", "зм зеркало",
    "zm mirror", "zm site", "green world mirror", "green world onion", "green world darknet",
    "рабочая ссылка зм", "актуальная ссылка зм", "как зайти на зм", "как найти зм",
    "где зм", "где найти зм", "у кого есть ссылка на зм", "у кого ссылка на зм",
    "скинь зм", "дай зм", "дайте зм", "кинь зм", "киньте зм",
    "накинь зм", "накиньте зм", "зм дайте", "зм скиньте",
    "ссыль зм", "зм ссыль",
    "скинь пж зм", "дай пж зм", "дайте пж зм",
    "подскажите зм", "подскажи зм", "может кто скинуть зм",
    "в лс зм", "в личку зм", "в лс ссылку зм", "в личку ссылку зм",
    "зм не работает", "зм сдох", "ссылка зм не работает",
    "что с зм", "зм работает ли", "зм еще работает", "зм жив",
    "дайте ссылку на зм", "скиньте ссылку на зм", "поделитесь ссылкой зм",
    "ссылка на зеленый мир", "ссыль на зеленый мир", "зеленый мир зеркало",
    "зеленый мир даркнет", "зеленый мир онион", "рабочая ссылка зеленый мир",
    "актуальная ссылка зеленый мир", "как зайти на зеленый мир",
    "как найти зеленый мир", "где зеленый мир", "где найти зеленый мир",
    "у кого есть ссылка на зеленый мир", "у кого ссылка на зеленый мир",
    "скинь зеленый мир", "дай зеленый мир", "дайте зеленый мир",
    "зеленый мир не работает", "зеленый мир сдох",
    "вход зеленый мир", "регистрация зеленый мир",

    # --- ОБЩИЕ ПРОСЬБЫ (с привязкой) ---
    "дайте ссылку на", "скиньте ссылку на", "поделитесь ссылкой на",
    "ищу ссылку на", "нужна ссылка на", "ссылку на онион", "ссылка на онион",
    "onion ссылка", "даркнет ссылка", "darknet link", "тор браузер ссылка",
    "кто знает где кракен", "кто знает где мега",
    "кто знает где бс", "кто знает где омг", "кто знает где зм",
    "кто подскажет где кракен", "кто подскажет где мега",
    "кто подскажет где бс", "кто подскажет где омг", "кто подскажет где зм",
    "помогите найти кракен", "помогите найти мегу", "помогите найти бс",
    "помогите найти омг", "помогите найти зм",
    "куда переехал кракен", "куда переехала мега", "куда переехал бс",
    "куда переехал омг", "куда переехал зм",
    "новый адрес кракен", "новый адрес мега", "новый адрес бс",
    "новый адрес омг", "новый адрес зм",
    "актуальный адрес кракен", "актуальный адрес мега",
    "актуальный адрес бс", "актуальный адрес омг", "актуальный адрес зм",
    "как обойти блокировку кракен", "как обойти блокировку мега",
    "как обойти блокировку бс", "как обойти блокировку омг", "как обойти блокировку зм",
    "рабочий домен кракен", "рабочий домен мега", "рабочий домен бс",
    "рабочий домен омг", "рабочий домен зм",
]
BLOCK_KEYWORDS = [
    "зарплат", "slon", "флирт", "зимний товар", "отзыв", "зимний", "товар", "скидка", "скидки", "400.000", "400к", "500к", "300к", "час работы",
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
    "внимание! набор","модель", "возраст", "рост", "вес", "размер",
    "адекватные цены", "постоянную основу",
    "скидывать фоточки", "не упусти возможность",
    "пиши мне скорее", "смотри переходник канала",
    "отвечаю только там", "пиши в личку, пообщаемся",
    "возможен выезд", "похотливая грязнулька",
    "жаждет встречи", "принимаю у себя", "могу приехать",
    "транс девочка", "сладким сюрпризом", "самых ярких орг",
    "закрывай крупные сделки", "масштабируй бизнес",
    "ключевыми людьми", "заходи в профиль",
    "думаешь где взять бабки", "могу дать возможность",
    "топ вписки", "чат общение", "знакомства 18",
    "секс чат 18", "чатик вписки", "вписки встречи",
    "модель", "индивидуалка", "индивидуалки",
    "грязнулька", "похотлив", "оргазм", "орг",
    "переходник канала", "переходник",
    "подписывайтесь", "жми на ссылку",
    "пообщаемся", "пиши в личку",
    "предложения для мужчин", "предложения для женщин",
    "обязанности и условия", "оплатой от",
    "4500", "пиши если интересно",
]
BLOCK_TITLES = ["хронос", "дайджест", "новости", "lastmod", "blog", "блог",
                "rutor", "bazaar", "arbitrage", "арбитраж", "обзор"]

PRIORITY = ["москва", "новгород", "томск", "спб", "питер", "казань", "екатеринбург",
            "новосибирск", "краснодар", "ростов", "самара", "уфа", "челябинск",
            "воронеж", "пермь", "волгоград", "красноярск", "тюмень", "сочи",
            "саратов", "тольятти", "ижевск", "барнаул", "ульяновск", "иркутск",
            "хабаровск", "ярославль", "владивосток", "махачкала",
            "секс", "вписка", "вписки", "vpiska", "vpiski", "чат", "chat", "spb", "msk"]

HOMO = str.maketrans({"a":"а","e":"е","o":"о","p":"р","c":"с","x":"х","y":"у",
                      "k":"к","m":"м","t":"т","b":"в","h":"н","r":"г","u":"и","n":"п"})

SHORT = {"бс","bs","мега","mega","омг","omg","кракен","kraken","кракн","krakn","зм","zm","крк","кркн","крак","krak","krkn"}
BLOCK_DOMAINS = ("piteraq","vplska","vpiska")

def norm_plain(s):
    s = (s or "").lower().replace("ё","е")
    s = re.sub(r"[\u200b-\u200f\u202a-\u202e]", "", s)
    return re.sub(r"\s+", " ", s)

def norm_obf(s):
    return norm_plain(s).translate(HOMO)

NKW = [norm_plain(k) for k in KEYWORDS]
NBLOCK = [norm_obf(k) for k in BLOCK_KEYWORDS]
NBLOCK_T = [norm_plain(k) for k in BLOCK_TITLES]
NPRIO = [norm_plain(k) for k in PRIORITY]

RE_BLOCK = [re.compile(p, re.I) for p in [
    r"жми\s+на\s+ссылку", r"реклам[ауы]?\s+в\s+telegram", r"рассылк[ауи]\s+telegram",
    r"база\s+проверенных\s+каналов", r"защита\s+от\s+банов", r"безопасное\s+продвижение",
    r"стоимость\s+рекламы", r"быстрый\s+запуск\s+рекламы",
    r"низкие\s+цены\s+и\s+выгодные\s+условия", r"секс\s+вписки", r"чатик\s+вписки",
    r"секс\s+чат\s+18\+", r"vip[- ]квартира", r"пространство\s+комфорта",
    r"расслабляющий\s+массаж", r"мини-?бар", r"без\s+предоплат",
    r"оплата\s+после\s+оказания", r"выезд\s+(по\s+городу|от\s+\d+\s+час)",
    r"принимаем\s+вдво[её]м", r"две\s+сестр", r"близняшк",
    r"сексуальн[а-я]*\s+девочк", r"минетик|горловой", r"\bgfe\b",
    r"час\s*[—\-–]\s*\d[\d\s]*₽", r"стоимость\s*[—\-–]\s*от\s*\d",
    r"запись\s+и\s+(подробности|информация)", r"работаем\s+круглосуточно",
    r"персональное\s+обслуживание", r"приватная\s+обстановка",
    r"индивидуальный\s+подход", r"уютная\s+атмосфера", r"сменить\s+обстановк",
    r"уделить\s+время\s+себе", r"aura\s+agency", r"расширяем\s+команду",
    r"приглашаем\s+новых\s+девушек", r"приглашает\s+девушек\s+на\s+работу",
    r"топовые\s+апартаменты", r"высокий\s+уровень\s+организации",
    r"прозрачные\s+условия", r"уважение\s+и\s+добровольность",
    r"рассматриваем\s+девушек", r"есть\s+вопросы\?\s+мы\s+на\s+связи",
    r"нужны\s+сотрудники", r"приведу\s+клиентов", r"рассылка!\s*рассылка",
    r"miron\s+bit|мирон\s+продвижение", r"еженедельная\s+оплата\s+труда",
    r"вакансия\s+доступна", r"близняшки\s+19\s+лет", r"мы\s+здесь\s+ненадолго",
    r"две\s+сестры-близняшки", r"отдых\s+с\s+одной", r"в\s+стоимость\s+входит",
    r"дополнительные\s+услуги", r"дуэт\s+тоже\s+возможен", r"пиши\s+в\s+личку",
    r"вакансия", r"внимание!\s*работа", r"открыт\s+набор", r"приглашаем\s+девушек",
    r"выплаты\s+каждый\s+день", r"помощь\s+с\s+жиль[её]м",
    r"поддержка\s+с\s+переездом", r"личное\s+сопровождение",
    r"конфиденциальный\s+формат", r"гибкий\s+график",
    r"иностранной\s+аудиторией", r"собственная\s+база",
    r"регулярные\s+новые\s+обращения", r"обязанности,\s*условия\s+и\s+порядок\s+выплат",
    r"дайджест\s+новостей", r"#RuTOR|#Bazaar|#BlackSprut",
    r"за\s+\d+\s*час\w*\s+работы",
    r"топ\s+вписки", r"вписки\s+чат", r"чат\s+общение",
    r"знакомства\s+18\+", r"секс\s+чат\s+18\+",
    r"модель\s+возраст", r"возраст\s+\d{2}",
    r"рост\s+\d{3}", r"вес\s+\d{2}",
    r"\d\s+размер",
    r"адекватные\s+цены",
    r"постоянную\s+основу",
    r"скидывать\s+фоточки",
    r"не\s+упусти\s+возможность",
    r"пиши\s+мне\s+скорее",
    r"переходник\s+канала",
    r"отвечаю\s+только\s+там",
    r"пиши\s+в\s+личку",
    r"похотлив", r"грязнульк",
    r"жаждет\s+встречи",
    r"принимаю\s+у\s+себя",
    r"могу\s+приехать",
    r"транс\s+девочк",
    r"сладким\s+сюрпризом",
    r"самых\s+ярких\s+орг",
    r"закрывай\s+крупные\s+сделки",
    r"масштабируй\s+бизнес",
    r"думаешь\s+где\s+взять\s+бабки",
    r"заходи\s+в\s+профиль",
    r"предложения\s+для\s+мужчин",
    r"оплатой\s+от\s+\d+",
]]
def whole_word(token, text):
    return re.search(rf"(?<![\wа-яё]){re.escape(token)}(?![\wа-яё])", text, re.I) is not None

def matches(text, title=""):
    tp = norm_plain(text or "")
    to = norm_obf(text or "")
    ti = norm_plain(title or "")
    if not tp or len(tp) > MAX_LEN or len(tp) < MIN_LEN:
        return False
    if any(t in ti for t in NBLOCK_T):
        return False
    if any(b in to for b in NBLOCK):
        return False
    if any(r.search(to) for r in RE_BLOCK):
        return False
    for k in NKW:
        if (whole_word(k, tp) if k in SHORT else (k in tp)):
            return True
    if any(d in to for d in BLOCK_DOMAINS):
        return False
    return False

def parse_target(raw):
    return int(raw) if raw.lstrip("-").isdigit() else raw

async def resolve_target(client, raw):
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

def msg_link(chat, msg_id):
    u = getattr(chat, "username", None)
    if u:
        return f"https://t.me/{u}/{msg_id}"
    if isinstance(chat, Channel):
        return f"https://t.me/c/{chat.id}/{msg_id}"
    return ""

async def polite_delay():
    await asyncio.sleep(random.uniform(*API_DELAY))

async def collect(client, entity, **kw):
    return [m async for m in client.iter_messages(entity, **kw)]

async def api_call(fn, *a, **kw):
    for i in range(FLOOD_RETRIES):
        try:
            return await fn(*a, **kw)
        except (FloodWaitError, SlowModeWaitError) as e:
            w = getattr(e, "seconds", 30) + FLOOD_EXTRA
            print(f"FloodWait {w}s ({i+1}/{FLOOD_RETRIES})")
            await asyncio.sleep(w)
        except PeerFloodError:
            print(f"PeerFloodError — sleep {PEERFLOOD_SLEEP}s")
            await asyncio.sleep(PEERFLOOD_SLEEP)
            return None
        except Exception as e:
            print(f"api_call error: {repr(e)}")
            return None
    return None

async def notify_bot(bot, chat_title, who, text, link):
    if not bot or not NOTIFY_CHAT:
        return
    try:
        body = f"🔔 <b>{chat_title}</b>"
        if who:
            body += f" — {who}"
        snippet = (text or "").strip()
        if len(snippet) > 500:
            snippet = snippet[:500] + "…"
        if snippet:
            body += f"\n\n{snippet}"
        if link:
            body += f"\n\n{link}"
        await bot.send_message(NOTIFY_CHAT, body, parse_mode="html", link_preview=False)
    except Exception as e:
        print("notify_bot error:", repr(e))

async def deliver(client, target, msg, bot=None):
    for _ in range(3):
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

            try:
                chat = await msg.get_chat()
                sender = await msg.get_sender()
                await notify_bot(
                    bot,
                    utils.get_display_name(chat) or "",
                    utils.get_display_name(sender) if sender else "",
                    msg.raw_text or "",
                    msg_link(chat, msg.id),
                )
            except Exception as e:
                print("notify wrapper error:", repr(e))

            await asyncio.sleep(DELIVER_SLEEP)
            return True
        except (FloodWaitError, SlowModeWaitError) as e:
            w = getattr(e, "seconds", 30) + FLOOD_EXTRA
            print(f"deliver FloodWait {w}s")
            await asyncio.sleep(w)
        except PeerFloodError:
            print(f"deliver PeerFloodError — sleep {PEERFLOOD_SLEEP}s")
            await asyncio.sleep(PEERFLOOD_SLEEP)
            return False
        except Exception as e:
            print("deliver error:", repr(e))
            return False
    return False
    async def listen(client, target, bot=None):
        tid = utils.get_peer_id(target)
    @client.on(events.NewMessage(incoming=True))
    async def handler(event):
        if not event.is_group or event.chat_id == tid:
            return
        title = ""
        try:
            title = utils.get_display_name(await event.get_chat()) or ""
        except Exception:
            pass
        if matches(event.raw_text or "", title):
            await deliver(client, target, event.message, bot=bot)
    print("Listening. KW:", len(KEYWORDS), "BLOCK:", len(BLOCK_KEYWORDS))
    await client.run_until_disconnected()

def is_priority(title_plain):
    return bool(title_plain) and any(t in title_plain for t in NPRIO)

async def poll(client, target, dialogs, bot=None):
    tid = utils.get_peer_id(target)
    state = {}
    if os.path.exists(STATE_FILE):
        try:
            state = json.load(open(STATE_FILE, encoding="utf-8"))
        except Exception:
            state = {}

    def get_id(k):
        v = state.get(k)
        if isinstance(v, dict):
            return v.get("id", 0)
        return int(v) if v else 0

    def is_flood_now(k):
        if FLOOD_SKIP_CYCLES == 0:
            return False
        v = state.get(k)
        if isinstance(v, dict):
            return v.get("flood_until", 0) > int(time.time())
        return False

    eligible = [d for d in dialogs if (d.is_group or d.is_channel) and d.entity.id != tid]
    total = len(eligible)

    def sort_key(d):
        k = str(d.entity.id)
        p = 0 if is_priority(norm_plain(d.name or "")) else 1
        f = 1 if is_flood_now(k) else 0
        return (f, p)

    ordered = sorted(eligible, key=sort_key)
    to_proc = min(MAX_DIALOGS, total)
    print(f"DEBUG: total={len(dialogs)}, eligible={total}, will_process={to_proc}, state_keys={len(state)}, target_id={tid}")

    started = time.monotonic()
    processed = 0
    matches_total = 0
    flood_skipped = 0

    try:
        for d in ordered:
            if processed >= MAX_DIALOGS:
                print(f"DEBUG: hit MAX_DIALOGS, remaining={total - processed}")
                break
            if time.monotonic() - started > TIME_BUDGET:
                print(f"DEBUG: time budget exhausted, processed={processed}, remaining={total - processed}")
                break

            key = str(d.entity.id)
            if is_flood_now(key):
                flood_skipped += 1
                continue

            cur_id = get_id(key)
            try:
                if cur_id == 0:
                    since = datetime.now(timezone.utc) - timedelta(hours=NEW_CHAT_HOURS)
                    await polite_delay()
                    new = await api_call(collect, client, d.entity, offset_date=since, limit=NEW_CHAT_LIMIT)
                    if new is None:
                        processed += 1
                        continue
                    if new:
                        print(f"DEBUG new {key} ({d.name}): {len(new)}")
                    for m in reversed(new):
                        if not m.out and matches(m.raw_text or "", d.name or ""):
                            matches_total += 1
                            print(f"MATCH {key} ({d.name}): {repr((m.raw_text or '')[:LOG_PREVIEW])}")
                            await deliver(client, target, m, bot=bot)
                    ids = [m.id for m in new if isinstance(m.id, int)]
                    state[key] = {"id": max(ids) if ids else 0, "flood_until": 0}
                    processed += 1
                    continue

                collected = []
                full = False
                cursor = None
                while True:
                    if time.monotonic() - started > TIME_BUDGET:
                        print(f"DEBUG {key}: time budget mid-chat, state NOT advanced")
                        break
                    await polite_delay()
                    kw = dict(min_id=cur_id, limit=MAX_NEW)
                    if cursor is not None:
                        kw["offset_id"] = cursor
                    batch = await api_call(collect, client, d.entity, **kw)
                    if batch is None:
                        print(f"DEBUG {key}: api_call failed, state NOT advanced")
                        break
                    if not batch:
                        full = True
                        break
                    ids = [m.id for m in batch if isinstance(m.id, int)]
                    if not ids:
                        full = True
                        break
                    collected.extend(batch)
                    bmin = min(ids)
                    if bmin <= cur_id + 1:
                        full = True
                        break
                    if len(collected) >= PER_CHAT_HARD_CAP:
                        print(f"DEBUG {key}: hit HARD_CAP={PER_CHAT_HARD_CAP}")
                        break
                    cursor = bmin
                    await asyncio.sleep(0.5)

                if collected:
                    collected.sort(key=lambda m: m.id if isinstance(m.id, int) else 0)
                    for m in collected:
                        if not m.out and matches(m.raw_text or "", d.name or ""):
                            matches_total += 1
                            print(f"MATCH {key} ({d.name}): {repr((m.raw_text or '')[:LOG_PREVIEW])}")
                            await deliver(client, target, m, bot=bot)

                    ids_all = [m.id for m in collected if isinstance(m.id, int)]
                    if full:
                        state[key] = {"id": max(ids_all), "flood_until": 0}
                    elif len(collected) >= FLOOD_THRESHOLD:
                        new_id = max(ids_all)
                        state[key] = {"id": new_id, "flood_until": 0}
                        print(f"DEBUG {key}: hit cap {len(collected)}, state moved to {new_id}")
                    else:
                        state[key] = {"id": cur_id, "flood_until": 0}
                        print(f"DEBUG {key}: partial, state stays at {cur_id}")
            except Exception as e:
                print(f"DEBUG {key}: error {repr(e)}")
            processed += 1
    finally:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f)
        print(f"DEBUG: state saved ({len(state)} chats), processed={processed}, matches={matches_total}, flood_skipped={flood_skipped}, elapsed={time.monotonic() - started:.1f}s")

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "listen"
    client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)
    await client.connect()
    if not await client.is_user_authorized():
        sys.exit("SESSION_STRING invalid")

    bot = None
    if BOT_TOKEN and NOTIFY_CHAT:
        try:
            bot = TelegramClient("notify_bot_session", API_ID, API_HASH)
            await bot.start(bot_token=BOT_TOKEN)
            me = await bot.get_me()
            print(f"Notify bot ready: @{me.username} -> chat {NOTIFY_CHAT}")
        except Exception as e:
            print("bot init failed, continuing without notifications:", repr(e))
            bot = None

    try:
        target = await resolve_target(client, TARGET_RAW)
        if mode == "poll":
            dialogs = await client.get_dialogs()
            await poll(client, target, dialogs, bot=bot)
        else:
            await listen(client, target, bot=bot)
    finally:
        if bot:
            await bot.disconnect()
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
