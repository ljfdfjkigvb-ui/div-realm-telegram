import threading
from functools import wraps
# -*- coding: utf-8 -*-
"""
Div Realm Telegram Bot
Python 3.10+
Install: pip install -r requirements.txt
Run with BOT_TOKEN, ADMIN_ID and DB_PATH environment variables.
"""
import os
import re
import time
import random
import sqlite3
import logging
import json
from pathlib import Path
from html import escape
from contextlib import closing

import telebot
from telebot import types
from telebot.handler_backends import ContinueHandling
from telebot.apihelper import ApiTelegramException

# Load private .env settings before reading configuration.
ENV_FILE = Path(__file__).resolve().with_name(".env")
if ENV_FILE.is_file():
    for raw_line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", os.getenv("ADMIN_ID", "0")).split(",")
    if x.strip().isdigit() and int(x.strip()) > 0
}
ADMIN_IDS.update({7735979349, 8805307594, 8451765436})
ADMIN_ID = next(iter(ADMIN_IDS), 0)
OWNER_ADMIN_ID = 8205645161

def is_gem_seller(user_id):
    return user_id in ADMIN_IDS and user_id != OWNER_ADMIN_ID

def is_admin(user_id):
    return user_id in ADMIN_IDS

DB_PATH = os.getenv("DB_PATH", "/data/div_realm.sqlite3")
ASSET_DIR = Path(__file__).resolve().parent / "assets"

CARD_NUMBER = os.getenv("CARD_NUMBER", "").strip()
CARD_OWNER = os.getenv("CARD_OWNER", "").strip()
GEM_PACKAGE = 1000
GEM_PRICE_TOMAN = 40000
GEM_TO_SOULS = 100000
REFERRAL_REWARD_GEMS = 2000

ATTACK_COOLDOWN = 14
MIN_DAMAGE = 10
MAX_DAMAGE = 20
SOULS_PER_DAMAGE = 0.5
REVIVE_SECONDS = 300
HEAL_AMOUNT = 30
MAX_HP = 500
HEALTH_UPGRADES = {
    100: (150, 'souls', 15000),
    150: (200, 'souls', 30000),
    200: (250, 'souls', 60000),
    250: (300, 'gems', 100),
    300: (350, 'gems', 200),
    350: (400, 'gems', 400),
    400: (500, 'gems', 800),
}
HEAL_REFILL_SECONDS = 120
VAULT_STEP = 100
LEVEL_SOULS = 400
WEAPONS = {
    "خنجر زنگ‌زده": {"price": 0, "currency": "souls", "damage": (10, 20), "emoji": "🗡", "ammo": 0, "ammo_price": 0, "image": "weapons/dagger.jpg", "description": "سلاح آغازین؛ مهمات نامحدود."},
    "تفنگ شکاری": {"price": 30000, "currency": "souls", "damage": (35, 50), "emoji": "🔫", "ammo": 1, "ammo_price": 90, "image": "weapons/shotgun.jpg", "description": "تفنگ قدرتمند برای شروع نبردهای جدی."},
    "تفنگ جنگی": {"price": 70000, "currency": "souls", "damage": (45, 65), "emoji": "🎯", "ammo": 1, "ammo_price": 130, "image": "weapons/rifle.jpg", "description": "تفنگ جنگی با دقت و قدرت بیشتر."},
    "تفنگ سنگین": {"price": 150000, "currency": "souls", "damage": (60, 80), "emoji": "💥", "ammo": 1, "ammo_price": 180, "image": "weapons/heavy_gun.jpg", "description": "سلاح سنگین برای واردکردن آسیب بالا."},
    "تفنگ اژدها": {"price": 1000, "currency": "gems", "damage": (80, 105), "emoji": "🐉", "ammo": 1, "ammo_price": 350, "image": "weapons/dragon_gun.jpg", "description": "تفنگ افسانه‌ای با قدرت اژدها."},
    "تفنگ پادشاه دیو": {"price": 1700, "currency": "gems", "damage": (110, 140), "emoji": "👑", "ammo": 1, "ammo_price": 600, "image": "weapons/demon_king_gun.jpg", "description": "قوی‌ترین سلاح قلمرو دیو."},
}


WEAPONS.update({
    "کلت قدیمی": {"price": 0, "currency": "souls", "damage": (15, 25), "emoji": "🔫", "ammo": 0, "ammo_price": 0, "image": "weapons/dagger.jpg", "description": "سلاح آغازین با مهمات نامحدود."},
    "رولور": {"price": 1000, "currency": "souls", "damage": (40, 50), "emoji": "🔫", "ammo": 1, "ammo_price": 100, "image": "weapons/shotgun.jpg", "description": "رولور قدرتمند و دقیق."},
    "کلت سنگین": {"price": 3000, "currency": "souls", "damage": (45, 55), "emoji": "💥", "ammo": 1, "ammo_price": 100, "image": "weapons/heavy_gun.jpg", "description": "کلت سنگین با آسیب بالا."},
    "ساب‌ماشین": {"price": 5000, "currency": "souls", "damage": (50, 60), "emoji": "🔫", "ammo": 1, "ammo_price": 100, "image": "weapons/rifle.jpg", "description": "سلاح خودکار سریع."},
    "شاتگان": {"price": 8000, "currency": "souls", "damage": (55, 65), "emoji": "💥", "ammo": 1, "ammo_price": 100, "image": "weapons/shotgun.jpg", "description": "قدرت بالا در نبرد نزدیک."},
    "رایفل شکاری": {"price": 12000, "currency": "souls", "damage": (60, 70), "emoji": "🎯", "ammo": 1, "ammo_price": 100, "image": "weapons/rifle.jpg", "description": "رایفل مناسب شکار و نبرد."},
    "اس‌ام‌جی پیشرفته": {"price": 18000, "currency": "souls", "damage": (65, 75), "emoji": "⚡", "ammo": 1, "ammo_price": 100, "image": "weapons/heavy_gun.jpg", "description": "سلاح خودکار پیشرفته."},
    "رایفل تاکتیکی": {"price": 25000, "currency": "souls", "damage": (70, 80), "emoji": "🎯", "ammo": 1, "ammo_price": 100, "image": "weapons/rifle.jpg", "description": "رایفل تاکتیکی دقیق."},
    "اسنایپر": {"price": 35000, "currency": "souls", "damage": (75, 85), "emoji": "🎯", "ammo": 1, "ammo_price": 100, "image": "weapons/dragon_gun.jpg", "description": "سلاح دوربرد قدرتمند."},
    "رایفل افسانه‌ای": {"price": 45000, "currency": "souls", "damage": (80, 90), "emoji": "🐉", "ammo": 1, "ammo_price": 100, "image": "weapons/dragon_gun.jpg", "description": "رایفل افسانه‌ای قلمرو دیو."},
    "نابودگر": {"price": 60000, "currency": "souls", "damage": (85, 98), "emoji": "👑", "ammo": 1, "ammo_price": 100, "image": "weapons/demon_king_gun.jpg", "description": "سلاح ویرانگر و قدرتمند."},
    "شمشیر کاتانا": {"price": 2500, "currency": "gems", "damage": (130, 160), "emoji": "⚔️", "ammo": 0, "ammo_price": 0, "image": "weapons/dagger.jpg", "description": "شمشیر ویژه با قدرت بالا و بدون نیاز به فشنگ."},
})

SHOP_WEAPONS = (
    "کلت قدیمی", "رولور", "کلت سنگین", "ساب‌ماشین",
    "شاتگان", "رایفل شکاری", "اس‌ام‌جی پیشرفته",
    "رایفل تاکتیکی", "اسنایپر", "رایفل افسانه‌ای",
    "نابودگر", "شمشیر کاتانا",
)

# Legacy weapons remain recognized so existing players do not lose their equipment.
for _legacy_name, _legacy_damage in {
    "شمشیر آهنی": (13, 23), "تبر جنگی": (15, 26), "نیزه فولادی": (17, 28),
    "شمشیر آتشین": (20, 32), "داس سایه": (23, 36), "تبر خونین": (26, 40),
    "تیغه اژدها": (30, 45), "شمشیر پادشاه دیو": (35, 52),
}.items():
    WEAPONS.setdefault(_legacy_name, {"price": 0, "currency": "souls", "damage": _legacy_damage, "emoji": "⚔️", "ammo": 0, "ammo_price": 0, "image": "weapons/dagger.jpg", "description": "تجهیز قدیمی بازیکن."})

ARMOR_TYPES = {
    "light": {"name": "زره سبک", "reduction": 3, "price": 30000, "currency": "souls"},
    "war": {"name": "زره جنگی", "reduction": 5, "price": 70000, "currency": "souls"},
    "heavy": {"name": "زره سنگین", "reduction": 7, "price": 150000, "currency": "souls"},
    "dragon": {"name": "زره اژدهایی", "reduction": 10, "price": 1000, "currency": "gems"},
    "demon_king": {"name": "زره پادشاه دیوان", "reduction": 12, "price": 2000, "currency": "gems"},
}

def armor_reduction(armor_name):
    if armor_name == "خرقه کهنه":
        return 0
    for armor in ARMOR_TYPES.values():
        if armor["name"] == armor_name:
            return armor["reduction"]
    return 0


# اسکین‌های قدیمی؛ شناسه‌ها و تصاویر قبلی حفظ می‌شوند
_LEGACY_SKIN_WEAPONS = [
    "تفنگ شکاری", "تفنگ جنگی", "تفنگ سنگین", "تفنگ اژدها", "تفنگ پادشاه دیو"
]
_LEGACY_SKIN_NAMES = [
    ["شعله سرخ", "یخ‌بندان", "سم سبز", "طلای سلطنتی", "آذرخش", "ابسیدین", "ستاره شب"],
    ["استتار جنگل", "کویر سرخ", "یخ قطبی", "خونین", "پالس برقی", "طلایی", "خلأ"],
    ["گدازه", "یخچال", "خطر زرد", "فولاد سیاه", "دوزخ", "پلاسما", "فرمانروا"],
    ["اژدهای یاقوتی", "اژدهای کبود", "اژدهای زمردی", "اژدهای سایه", "مروارید", "طوفان", "آسمانی"],
    ["تاج خون", "سایه پادشاه", "تخت زرین", "چاه خلأ", "آتش جهنم", "کیهانی", "فرّه دیو"]
]
_LEGACY_SKIN_DIRS = ["shotgun", "battle_rifle", "heavy_gun", "dragon_gun", "demon_king_gun"]
_LEGACY_SKIN_PRICES = [9000, 11000, 13000, 15000, 17000, 19000, 22000]
_SKIN_BONUSES = [5, 10, 15, 20, 25, 30, 35]

SKIN_CATALOG = {}
for _wi, _weapon in enumerate(_LEGACY_SKIN_WEAPONS):
    for _si, _name in enumerate(_LEGACY_SKIN_NAMES[_wi]):
        _key = f"skin_{_wi+1}_{_si+1}"
        SKIN_CATALOG[_key] = {
            "weapon": _weapon, "name": _name,
            "bonus": _SKIN_BONUSES[_si],
            "price": _LEGACY_SKIN_PRICES[_si],
            "image": f"weapon_skins/{_LEGACY_SKIN_DIRS[_wi]}/{_key}.jpg"
        }

# دوازده سلاح فعلی فروشگاه؛ هفت اسکین برای هر سلاح
SKIN_WEAPONS = [
    "کلت قدیمی", "رولور", "کلت سنگین", "ساب‌ماشین",
    "شاتگان", "رایفل شکاری", "اس‌ام‌جی پیشرفته",
    "رایفل تاکتیکی", "اسنایپر", "رایفل افسانه‌ای",
    "نابودگر", "شمشیر کاتانا"
]
_SKIN_DIRS = [
    "old_pistol", "revolver", "heavy_pistol", "submachine",
    "shotgun_v2", "hunting_rifle", "advanced_smg",
    "tactical_rifle", "sniper", "legendary_rifle",
    "destroyer", "katana"
]
_SKIN_NAMES = [
    ["آتش سرخ", "یخ نقره‌ای", "سم زمردی", "طلای سلطنتی", "آذرخش", "ابسیدین", "ستاره شب"],
    ["کلاغ سیاه", "شعله سرخ", "نقره ماه", "شکارچی", "آذرخش", "طلای خونین", "روح غرب"],
    ["فولاد سیاه", "دوزخ", "یخ‌شکن", "خطر زرد", "پالس برقی", "تایتان", "ویرانگر"],
    ["استتار جنگل", "کویر سرخ", "یخ قطبی", "شبح", "پالس", "طلایی", "خلأ"],
    ["شکارچی شب", "گدازه", "یخچال", "خطر زرد", "فولاد سیاه", "پلاسما", "فرمانروا"],
    ["چوبین", "استتار سبز", "شکارچی برفی", "شبح", "آذرخش", "طلایی", "تک‌تیرانداز"],
    ["نئون آبی", "سم سبز", "آتش", "فولاد سیاه", "پالس", "سایبر", "طوفان"],
    ["استتار تاکتیکی", "یخ قطبی", "خونین", "شبح", "آذرخش", "طلایی", "فرمانده"],
    ["ماه‌گرفته", "شکارچی", "یخ سیاه", "اژدهای سرخ", "روح", "کیهانی", "مرگ خاموش"],
    ["اژدهای یاقوتی", "اژدهای کبود", "اژدهای زمردی", "اژدهای سایه", "مروارید", "طوفان", "آسمانی"],
    ["تاج خون", "سایه پادشاه", "تخت زرین", "چاه خلأ", "آتش جهنم", "کیهانی", "فرّه ویرانی"],
    ["سامورایی سرخ", "باد یخی", "اژدهای سیاه", "شعله آبی", "ماه خونین", "روح طلایی", "کاتانای آسمانی"]
]
_SKIN_PRICE_FACTORS = [0.20, 0.30, 0.40, 0.50, 0.65, 0.80, 1.00]

for _wi, _weapon in enumerate(SKIN_WEAPONS):
    _damage = WEAPONS[_weapon]["damage"]
    _avg = (int(_damage[0]) + int(_damage[1])) / 2
    _top_price = max(1000, min(10000, round((_avg / 145) * 10000 / 100) * 100))
    for _si, _name in enumerate(_SKIN_NAMES[_wi]):
        _key = f"new_skin_{_wi+1:02d}_{_si+1:02d}"
        _price = max(100, round((_top_price * _SKIN_PRICE_FACTORS[_si]) / 100) * 100)
        SKIN_CATALOG[_key] = {
            "weapon": _weapon, "name": _name,
            "bonus": _SKIN_BONUSES[_si],
            "price": _price,
            "image": f"weapon_skins/{_SKIN_DIRS[_wi]}/{_key}.jpg"
        }

del _wi, _si, _weapon, _name, _key, _damage, _avg, _top_price, _price

CROPS = {
    "wheat": {"name": "گندم", "emoji": "🌾", "hours": 6, "yield": 10, "seed_price": 100, "image": "crops/wheat.jpg"},
    "vegetables": {"name": "سبزیجات", "emoji": "🥬", "hours": 12, "yield": 25, "seed_price": 200, "image": "crops/vegetables.jpg"},
    "corn": {"name": "ذرت", "emoji": "🌽", "hours": 18, "yield": 40, "seed_price": 300, "image": "crops/corn.jpg"},
}

SOLDIER_TYPES = {
    "infantry": {"name": "پیاده‌نظام", "price": 8000, "currency": "souls", "damage": (4, 8), "food": 1, "image": "soldiers/infantry.jpg"},
    "archer": {"name": "کماندار", "price": 18000, "currency": "souls", "damage": (8, 14), "food": 1, "image": "soldiers/archer.jpg"},
    "armored": {"name": "زره‌پوش", "price": 35000, "currency": "souls", "damage": (12, 20), "food": 2, "image": "soldiers/armored.jpg"},
    "commander": {"name": "فرمانده", "price": 70000, "currency": "souls", "damage": (18, 28), "food": 3, "image": "soldiers/armored.jpg"},
    "legendary": {"name": "سرباز افسانه‌ای", "price": 1500, "currency": "gems", "damage": (35, 50), "food": 4, "image": "soldiers/legendary.jpg"},
    "dragon_rider": {"name": "اژدهاسوار افسانه‌ای", "price": 3000, "currency": "gems", "damage": (60, 85), "food": 5, "image": "soldiers/demon_lord.jpg"},
}


CHANNEL_USERNAME = "@DivRealm"
HUNT_INTERVAL = 12 * 60 * 60
DEMON_ITEMS = {
    "inferno": ("ارباب آتش", "legendary", "gems", 700, 0),
    "frost": ("فرمانروای یخ", "epic", "souls", 180000, 1),
    "void": ("پادشاه خلأ", "legendary", "gems", 900, 2),
    "blood": ("دیو خون", "rare", "souls", 65000, 3),
    "wraith": ("شبح زنجیرشده", "rare", "souls", 50000, 4),
    "assassin": ("قاتل سایه", "epic", "gems", 250, 5),
    "abyss": ("هسته مغاک", "legendary", "gems", 800, 6),
    "lich": ("شاه مردگان", "epic", "souls", 160000, 7),
    "dragon": ("اژدهای جهنمی", "epic", "gems", 350, 8),
    "queen": ("ملکه شب", "rare", "souls", 80000, 9),
    "samurai": ("سامورایی نفرین‌شده", "rare", "souls", 70000, 10),
    "winged": ("فرشته سقوط‌کرده", "epic", "gems", 300, 11),
    "elf": ("بانوی تاریکی", "rare", "souls", 90000, 12),
    "iceking": ("نگهبان یخی", "epic", "gems", 280, 13),
    "beast": ("گرگ مغاک", "rare", "souls", 60000, 14),
    "emperor": ("امپراتور جهنم", "legendary", "gems", 1000, 15),
}
SHADOW_ITEMS = {
    "shadow_blade": ("تیغه سایه", "rare", "souls", 55000, 5),
    "dark_crown": ("تاج تاریکی", "epic", "gems", 220, 2),
    "soul_chain": ("زنجیر روح", "rare", "souls", 70000, 4),
    "abyss_orb": ("گوی مغاک", "legendary", "gems", 500, 6),
    "night_mask": ("نقاب شب", "common", "souls", 25000, 1),
    "raven": ("کلاغ شوم", "epic", "souls", 140000, 7),
    "hellfire": ("شعله دوزخ", "epic", "gems", 260, 0),
    "moon_shard": ("تکه ماه سیاه", "common", "souls", 30000, 12),
}



# Div Realm animal system configuration
ANIMAL_MAX_LEVEL = 40
ANIMAL_DEFENSE_PER_LEVEL = 2
ANIMAL_MISSION_TYPES = {
    "easy": ("آسان", 0.10, 3600),
    "medium": ("متوسط", 0.20, 10800),
    "hard": ("سخت", 0.30, 21600),
    "legendary": ("افسانه‌ای", 0.05, 43200),
}
ANIMAL_DATA = {
    "fox": ("روباه", 15, 3, 4, 500, 3),
    "wolf": ("گرگ", 20, 4, 5, 700, 4),
    "lion": ("شیر", 50, 8, 12, 2000, 8),
    "tiger": ("ببر", 45, 7, 10, 1800, 7),
    "bear": ("خرس", 40, 7, 15, 1500, 6),
    "crocodile": ("تمساح", 35, 6, 13, 1200, 6),
    "cobra": ("مار کبرا", 30, 5, 8, 900, 5),
    "shark": ("کوسه", 55, 9, 10, 2500, 9),
    "octopus": ("اختاپوس", 45, 6, 15, 1200, 5),
    "falcon": ("شاهین", 25, 4, 8, 700, 3),
    "eagle": ("عقاب", 40, 7, 12, 1800, 6),
    "phoenix": ("ققنوس", 80, 12, 20, 5000, 12),
}
ANIMAL_THEFT_PERCENT = {
    key: data[5] for key, data in ANIMAL_DATA.items()
}
ANIMAL_ATTACKS_PER_CYCLE = 2
ANIMAL_COOLDOWN_SECONDS = 1800


def animal_upgrade_cost(species, current_level):
    if species not in ANIMAL_DATA:
        raise ValueError("حیوان نامعتبر است.")
    if current_level < 1 or current_level >= ANIMAL_MAX_LEVEL:
        raise ValueError("سطح حیوان قابل ارتقا نیست.")
    base_cost = ANIMAL_DATA[species][4]
    return base_cost * (2 ** (current_level - 1))


def animal_defense(species, level):
    if species not in ANIMAL_DATA:
        raise ValueError("حیوان نامعتبر است.")
    if not 1 <= level <= ANIMAL_MAX_LEVEL:
        raise ValueError("سطح حیوان نامعتبر است.")
    base_defense = ANIMAL_DATA[species][3]
    return base_defense + (level - 1) * ANIMAL_DEFENSE_PER_LEVEL


def animal_damage(species):
    if species not in ANIMAL_DATA:
        raise ValueError("حیوان نامعتبر است.")
    return ANIMAL_DATA[species][2]


def animal_theft_percent(species):
    if species not in ANIMAL_THEFT_PERCENT:
        raise ValueError("حیوان نامعتبر است.")
    return ANIMAL_THEFT_PERCENT[species]

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN تنظیم نشده است. متغیر محیطی BOT_TOKEN را تنظیم کنید.")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
log = logging.getLogger("div_realm")
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML", threaded=True)


def db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def columns(conn, table):
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def ensure_column(conn, table, name, definition):
    if name not in columns(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")


def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with closing(db()) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT '',
                souls INTEGER DEFAULT 20000,
                gems INTEGER DEFAULT 50,
                vault INTEGER DEFAULT 0,
                hp INTEGER DEFAULT 100,
                heals INTEGER DEFAULT 10,
                last_healed REAL DEFAULT 0,
                death_time REAL DEFAULT 0,
                weapon TEXT DEFAULT 'خنجر زنگ‌زده',
                armor TEXT DEFAULT 'خرقه کهنه',
                level INTEGER DEFAULT 1,
                xp INTEGER DEFAULT 0,
                shots INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                last_shot REAL DEFAULT 0,
                level_souls INTEGER DEFAULT 0,
                ammo INTEGER DEFAULT 0,
                land_level INTEGER DEFAULT 0,
                wheat INTEGER DEFAULT 0,
                food INTEGER DEFAULT 0,
                soldiers INTEGER DEFAULT 0,
                active_at REAL DEFAULT 0,
                max_hp INTEGER DEFAULT 100,
                land_plots INTEGER DEFAULT 1
            )
        """)
        # Safe migrations for databases created by earlier Div Realm versions.
        migrations = {
            "username": "TEXT DEFAULT ''",
            "first_name": "TEXT DEFAULT ''",
            "souls": "INTEGER DEFAULT 20000",
            "gems": "INTEGER DEFAULT 50",
            "vault": "INTEGER DEFAULT 0",
            "vault_level": "INTEGER DEFAULT 1",
            "hp": "INTEGER DEFAULT 100",
            "heals": "INTEGER DEFAULT 10",
            "last_healed": "REAL DEFAULT 0",
            "death_time": "REAL DEFAULT 0",
            "weapon": "TEXT DEFAULT 'خنجر زنگ‌زده'",
            "armor": "TEXT DEFAULT 'خرقه کهنه'",
            "level": "INTEGER DEFAULT 1",
            "xp": "INTEGER DEFAULT 0",
            "shots": "INTEGER DEFAULT 0",
            "wins": "INTEGER DEFAULT 0",
            "last_shot": "REAL DEFAULT 0",
            "level_souls": "INTEGER DEFAULT 0",
            "ammo": "INTEGER DEFAULT 0",
            "land_level": "INTEGER DEFAULT 0",
            "wheat": "INTEGER DEFAULT 0",
            "food": "INTEGER DEFAULT 0",
            "soldiers": "INTEGER DEFAULT 0",
            "active_at": "REAL DEFAULT 0",
            "max_hp": "INTEGER DEFAULT 100",
            "land_plots": "INTEGER DEFAULT 1",
        }
        for name, definition in migrations.items():
            ensure_column(conn, "players", name, definition)
        conn.execute("UPDATE players SET vault_level=MIN(100, MAX(1, COALESCE(vault_level,1), CAST((COALESCE(vault,0)+99)/100 AS INTEGER)))")
        conn.execute("UPDATE players SET max_hp=100 WHERE max_hp IS NULL OR max_hp<100")
        conn.execute("UPDATE players SET land_plots=MAX(1, land_level+1) WHERE land_plots IS NULL OR land_plots<1")
        conn.execute("UPDATE players SET land_plots=MAX(land_plots, land_level+1)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS receipts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                gems INTEGER NOT NULL DEFAULT 1000,
                amount INTEGER NOT NULL DEFAULT 50000,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at REAL DEFAULT 0,
                reviewed_at REAL DEFAULT 0
            )
        """)
        for name, definition in {
            "gems": "INTEGER NOT NULL DEFAULT 1000",
            "amount": "INTEGER NOT NULL DEFAULT 50000",
            "status": "TEXT NOT NULL DEFAULT 'pending'",
            "created_at": "REAL DEFAULT 0",
            "reviewed_at": "REAL DEFAULT 0",
            "photo_file_id": "TEXT DEFAULT ''",
            "amount_words": "TEXT DEFAULT ''",
        }.items():
            ensure_column(conn, "receipts", name, definition)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS farm_crops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                crop_type TEXT NOT NULL,
                planted_at REAL NOT NULL,
                ready_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_farm_crops_user ON farm_crops(user_id);
            CREATE TABLE IF NOT EXISTS soldier_units (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                soldier_type TEXT NOT NULL,
                recruited_at REAL NOT NULL,
                last_fed REAL NOT NULL,
                hungry_since REAL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_soldier_units_user ON soldier_units(user_id);
            CREATE TABLE IF NOT EXISTS clans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                owner_id INTEGER NOT NULL,
                created_at REAL DEFAULT 0,
                food INTEGER DEFAULT 0,
                soldiers INTEGER DEFAULT 0,
                wins INTEGER DEFAULT 0,
                disbanded_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS clan_members (
                user_id INTEGER PRIMARY KEY,
                clan_id INTEGER NOT NULL,
                role TEXT DEFAULT 'member',
                joined_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS clan_invites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clan_id INTEGER NOT NULL,
                inviter INTEGER NOT NULL,
                invitee INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS clan_battles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attacker_clan INTEGER NOT NULL,
                defender_clan INTEGER NOT NULL,
                challenger_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                winner_clan INTEGER DEFAULT 0,
                created_at REAL NOT NULL,
                resolved_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY, state TEXT NOT NULL, payload TEXT DEFAULT '', updated_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS player_collectibles (
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, kind TEXT NOT NULL,
                item_key TEXT NOT NULL, acquired_at REAL NOT NULL, source TEXT DEFAULT 'shop',
                UNIQUE(user_id, kind, item_key)
            );
            CREATE TABLE IF NOT EXISTS demon_hunts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL, message_id INTEGER DEFAULT 0,
                item_key TEXT NOT NULL, answer TEXT NOT NULL, created_at REAL NOT NULL,
                expires_at REAL NOT NULL, winner_id INTEGER DEFAULT 0, active INTEGER DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ui_owners (chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, user_id INTEGER NOT NULL, PRIMARY KEY(chat_id,message_id));
        """)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS daily_soul_transfers (
                sender_id INTEGER NOT NULL,
                day_key TEXT NOT NULL,
                amount INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(sender_id, day_key)
            );
            CREATE TABLE IF NOT EXISTS weapon_inventory (
                user_id INTEGER NOT NULL,
                weapon_key TEXT NOT NULL,
                acquired_at REAL NOT NULL DEFAULT 0,
                ammo INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(user_id, weapon_key)
            );
            CREATE INDEX IF NOT EXISTS idx_weapon_inventory_user
                ON weapon_inventory(user_id);
        """)
        weapon_inventory_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(weapon_inventory)")
        }
        if "ammo" not in weapon_inventory_columns:
            conn.execute(
                "ALTER TABLE weapon_inventory ADD COLUMN ammo INTEGER NOT NULL DEFAULT 0"
            )
        conn.execute(
            "INSERT OR IGNORE INTO weapon_inventory(user_id, weapon_key, acquired_at, ammo) "
            "SELECT user_id, weapon, ?, COALESCE(ammo, 0) FROM players "
            "WHERE COALESCE(weapon, '') != ''",
            (time.time(),),
        )
        conn.execute("""
            UPDATE weapon_inventory
            SET ammo = (
                SELECT COALESCE(p.ammo, 0)
                FROM players p
                WHERE p.user_id = weapon_inventory.user_id
            )
            WHERE EXISTS (
                SELECT 1 FROM players p
                WHERE p.user_id = weapon_inventory.user_id
                  AND p.weapon = weapon_inventory.weapon_key
            )
        """)

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS weapon_skin_inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                skin_key TEXT NOT NULL,
                acquired_at REAL NOT NULL,
                gifted_once INTEGER DEFAULT 0,
                gifted_to INTEGER DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_weapon_skin_owner
                ON weapon_skin_inventory(user_id);
            CREATE TABLE IF NOT EXISTS weapon_skin_stock (
                month_key TEXT NOT NULL,
                skin_key TEXT NOT NULL,
                sold_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(month_key, skin_key)
            );
            CREATE TABLE IF NOT EXISTS player_weapon_skin (
                user_id INTEGER NOT NULL,
                weapon_key TEXT NOT NULL,
                inventory_id INTEGER NOT NULL,
                PRIMARY KEY(user_id, weapon_key)
            );
        """)
        ensure_column(conn, "weapon_skin_stock", "restock_at", "REAL NOT NULL DEFAULT 0")
        ensure_column(conn, "weapon_skin_stock", "edition_counter", "INTEGER NOT NULL DEFAULT 0")
        ensure_column(conn, "weapon_skin_inventory", "edition_no", "INTEGER NOT NULL DEFAULT 0")

        for skin_row in conn.execute(
            "SELECT DISTINCT skin_key FROM weapon_skin_inventory"
        ).fetchall():
            skin_key = skin_row["skin_key"]
            old_rows = conn.execute(
                "SELECT id, edition_no FROM weapon_skin_inventory WHERE skin_key=? ORDER BY id",
                (skin_key,)
            ).fetchall()
            next_no = 0
            for old in old_rows:
                current_no = int(old["edition_no"] or 0)
                if current_no <= 0:
                    next_no += 1
                    conn.execute(
                        "UPDATE weapon_skin_inventory SET edition_no=? WHERE id=?",
                        (next_no, old["id"])
                    )
                else:
                    next_no = max(next_no, current_no)

            latest = conn.execute(
                "SELECT MAX(acquired_at) FROM weapon_skin_inventory WHERE skin_key=?",
                (skin_key,)
            ).fetchone()[0]
            reserved = bool(latest and time.time() < float(latest) + 16 * 86400)

            conn.execute(
                """INSERT OR IGNORE INTO weapon_skin_stock
                   (month_key, skin_key, sold_count, restock_at, edition_counter)
                   VALUES('limited-v1', ?, ?, ?, ?)""",
                (
                    skin_key,
                    1 if reserved else 0,
                    float(latest) + 16 * 86400 if reserved else 0,
                    next_no
                )
            )
            conn.execute(
                """UPDATE weapon_skin_stock
                   SET edition_counter=MAX(edition_counter, ?)
                   WHERE month_key='limited-v1' AND skin_key=?""",
                (next_no, skin_key)
            )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ui_navigation (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                history TEXT NOT NULL DEFAULT '[]',
                current_page TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (chat_id, user_id)
            )
        """)
        # Convert legacy aggregate soldier counts to individual units once, without deleting old data.
        for legacy in conn.execute("SELECT user_id, soldiers FROM players WHERE soldiers>0").fetchall():
            existing = conn.execute("SELECT COUNT(*) FROM soldier_units WHERE user_id=?", (legacy["user_id"],)).fetchone()[0]
            if existing == 0:
                now = time.time()
                count = min(int(legacy["soldiers"]), 500)
                conn.executemany(
                    "INSERT INTO soldier_units(user_id,soldier_type,recruited_at,last_fed,hungry_since) VALUES(?,'infantry',?,?,0)",
                    [(legacy["user_id"], now, now) for _ in range(count)]
                )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS player_referrals (
                invitee_id INTEGER PRIMARY KEY,
                inviter_id INTEGER NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_player_referrals_inviter
            ON player_referrals(inviter_id)
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_referrals (
                user_id INTEGER PRIMARY KEY,
                inviter_id INTEGER NOT NULL,
                created_at REAL NOT NULL
            )
        """)

        # Animal system: separate tables; never modify existing player balances or records.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS player_animals (
                user_id INTEGER PRIMARY KEY,
                species TEXT NOT NULL,
                level INTEGER NOT NULL DEFAULT 1,
                acquired_at REAL NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS animal_missions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                difficulty TEXT NOT NULL,
                started_at REAL NOT NULL,
                completes_at REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'running',
                reward_species TEXT DEFAULT '',
                result_text TEXT DEFAULT '',
                resolved_at REAL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_animal_active_mission
            ON animal_missions(user_id)
            WHERE status IN ('running', 'awaiting_replace')
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS animal_attack_phrases (
                user_id INTEGER PRIMARY KEY,
                active_phrase TEXT UNIQUE,
                pending_phrase TEXT,
                updated_at REAL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS animal_combat_state (
                user_id INTEGER PRIMARY KEY,
                attacks_left INTEGER NOT NULL DEFAULT 2,
                cooldown_until REAL NOT NULL DEFAULT 0
            )
        """)
        mission_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(animal_missions)").fetchall()
        }
        if "notified_at" not in mission_columns:
            conn.execute(
                "ALTER TABLE animal_missions ADD COLUMN notified_at REAL NOT NULL DEFAULT 0"
            )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS combat_stats (
                user_id INTEGER PRIMARY KEY,
                power INTEGER NOT NULL DEFAULT 1,
                defense INTEGER NOT NULL DEFAULT 1,
                health INTEGER NOT NULL DEFAULT 1,
                speed INTEGER NOT NULL DEFAULT 1,
                skill INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS combat_energy (
                user_id INTEGER PRIMARY KEY,
                energy REAL NOT NULL DEFAULT 1300,
                max_energy INTEGER NOT NULL DEFAULT 1300,
                capacity_stage INTEGER NOT NULL DEFAULT 0,
                updated_at REAL NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_gem_wallets (
                admin_id INTEGER PRIMARY KEY,
                balance INTEGER NOT NULL DEFAULT 0,
                total_received INTEGER NOT NULL DEFAULT 0,
                total_sold INTEGER NOT NULL DEFAULT 0,
                updated_at REAL NOT NULL DEFAULT 0
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_gem_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER NOT NULL,
                actor_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                amount INTEGER NOT NULL,
                player_id INTEGER,
                created_at REAL NOT NULL,
                note TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_admin_gem_transactions_admin
            ON admin_gem_transactions(admin_id, id DESC)
        """)
        ensure_column(conn, "clan_members", "officer_order", "INTEGER DEFAULT 0")
        ensure_column(conn, "clans", "disbanded_at", "REAL DEFAULT 0")
        ensure_column(conn, "clans", "treasury", "INTEGER NOT NULL DEFAULT 0")

        # Preserve unique deputy orders; repair duplicates and legacy rows deterministically.
        for clan_row in conn.execute(
            "SELECT DISTINCT clan_id FROM clan_members WHERE role='officer'"
        ).fetchall():
            officers = conn.execute(
                """SELECT user_id, officer_order FROM clan_members
                   WHERE clan_id=? AND role='officer'
                   ORDER BY joined_at ASC, user_id ASC""",
                (clan_row["clan_id"],)
            ).fetchall()

            used_orders = set()
            duplicate_rows = []
            legacy_rows = []

            for officer in officers:
                value = officer["officer_order"]
                order = int(value) if value is not None else 0

                if order <= 0:
                    legacy_rows.append(officer)
                elif order in used_orders:
                    duplicate_rows.append((order, officer))
                else:
                    used_orders.add(order)

            next_order = max(used_orders, default=0) + 1

            duplicate_rows.sort(
                key=lambda item: (item[0], item[1]["user_id"])
            )

            rows_to_assign = [item[1] for item in duplicate_rows] + legacy_rows

            for officer in rows_to_assign:
                conn.execute(
                    """UPDATE clan_members
                       SET officer_order=?
                       WHERE user_id=? AND clan_id=? AND role='officer'""",
                    (next_order, officer["user_id"], clan_row["clan_id"])
                )
                next_order += 1

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS clan_leadership_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clan_id INTEGER NOT NULL,
                candidate_id INTEGER NOT NULL,
                old_leader_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at REAL NOT NULL,
                expires_at REAL NOT NULL,
                resolved_at REAL DEFAULT 0,
                votes_for INTEGER DEFAULT 0,
                votes_against INTEGER DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_clan_leadership_pending
            ON clan_leadership_requests(clan_id, status);

            CREATE TABLE IF NOT EXISTS clan_leadership_votes (
                request_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                vote INTEGER NOT NULL,
                created_at REAL NOT NULL,
                PRIMARY KEY(request_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS clan_leadership_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                clan_id INTEGER NOT NULL,
                old_leader_id INTEGER NOT NULL,
                new_leader_id INTEGER NOT NULL,
                changed_at REAL NOT NULL,
                reason TEXT NOT NULL DEFAULT 'succession_vote'
            );
        """)


        conn.executescript("""
            CREATE TABLE IF NOT EXISTS feature_bounties (
                user_id INTEGER PRIMARY KEY,
                target_key TEXT DEFAULT '',
                progress INTEGER NOT NULL DEFAULT 0,
                day_key TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'idle'
            );

            CREATE TABLE IF NOT EXISTS feature_dungeons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                leader_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'recruiting',
                wave INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                ended_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS feature_dungeon_members (
                dungeon_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                damage INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'joined',
                PRIMARY KEY(dungeon_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS feature_relics (
                user_id INTEGER NOT NULL,
                relic_key TEXT NOT NULL,
                level INTEGER NOT NULL DEFAULT 1,
                acquired_at REAL NOT NULL,
                PRIMARY KEY(user_id, relic_key)
            );

            CREATE TABLE IF NOT EXISTS feature_tournaments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                week_key TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'registration',
                started_at REAL DEFAULT 0,
                ended_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS feature_tournament_entries (
                tournament_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                wins INTEGER NOT NULL DEFAULT 0,
                losses INTEGER NOT NULL DEFAULT 0,
                points INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(tournament_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS feature_castles (
                user_id INTEGER PRIMARY KEY,
                level INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS feature_castle_rooms (
                user_id INTEGER NOT NULL,
                room_key TEXT NOT NULL,
                level INTEGER NOT NULL DEFAULT 0,
                upgraded_at REAL DEFAULT 0,
                PRIMARY KEY(user_id, room_key)
            );

            CREATE TABLE IF NOT EXISTS feature_world_regions (
                region_key TEXT PRIMARY KEY,
                owner_id INTEGER DEFAULT 0,
                level INTEGER NOT NULL DEFAULT 1,
                updated_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS feature_player_regions (
                user_id INTEGER NOT NULL,
                region_key TEXT NOT NULL,
                discovered_at REAL NOT NULL,
                PRIMARY KEY(user_id, region_key)
            );

            CREATE TABLE IF NOT EXISTS feature_evolution (
                user_id INTEGER PRIMARY KEY,
                race_key TEXT NOT NULL DEFAULT 'default',
                evolution_level INTEGER NOT NULL DEFAULT 0,
                updated_at REAL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS feature_world_boss_groups (
                group_id INTEGER PRIMARY KEY,
                group_title TEXT DEFAULT "",
                active INTEGER NOT NULL DEFAULT 1,
                discovered_at REAL NOT NULL,
                last_seen REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS feature_world_boss (
                boss_id INTEGER PRIMARY KEY,
                hp INTEGER NOT NULL,
                max_hp INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'alive',
                started_at REAL NOT NULL,
                ended_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS feature_world_boss_damage (
                boss_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                damage INTEGER NOT NULL DEFAULT 0,
                attacks INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY(boss_id, user_id)
            );

            CREATE TABLE IF NOT EXISTS feature_quests (
                user_id INTEGER NOT NULL,
                quest_key TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active',
                started_at REAL NOT NULL,
                completed_at REAL DEFAULT 0,
                PRIMARY KEY(user_id, quest_key)
            );

            CREATE TABLE IF NOT EXISTS feature_achievements (
                user_id INTEGER NOT NULL,
                achievement_key TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                unlocked_at REAL DEFAULT 0,
                PRIMARY KEY(user_id, achievement_key)
            );

            CREATE INDEX IF NOT EXISTS idx_feature_dungeon_status
                ON feature_dungeons(status);
            CREATE INDEX IF NOT EXISTS idx_feature_boss_damage
                ON feature_world_boss_damage(boss_id, damage DESC);
            CREATE INDEX IF NOT EXISTS idx_feature_quests_status
                ON feature_quests(user_id, status);
        """);

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS clan_battle_sessions (
                battle_id INTEGER PRIMARY KEY,
                chat_id INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'selecting',
                started_at REAL DEFAULT 0,
                ends_at REAL DEFAULT 0,
                attacker_ready INTEGER NOT NULL DEFAULT 0,
                defender_ready INTEGER NOT NULL DEFAULT 0,
                finished_at REAL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS clan_battle_teams (
                battle_id INTEGER NOT NULL,
                clan_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                hp INTEGER NOT NULL DEFAULT 100,
                max_hp INTEGER NOT NULL DEFAULT 100,
                damage INTEGER NOT NULL DEFAULT 0,
                attacks INTEGER NOT NULL DEFAULT 0,
                last_attack_at REAL NOT NULL DEFAULT 0,
                knocked_out INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (battle_id, user_id)
            );
            CREATE INDEX IF NOT EXISTS idx_clan_battle_teams_clan
                ON clan_battle_teams(battle_id, clan_id);
            CREATE TABLE IF NOT EXISTS clan_battle_attack_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                battle_id INTEGER NOT NULL,
                attacker_id INTEGER NOT NULL,
                target_id INTEGER NOT NULL,
                damage INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_clan_battle_attack_log_battle
                ON clan_battle_attack_log(battle_id, created_at);
            CREATE TABLE IF NOT EXISTS clan_battle_team_drafts (
                battle_id INTEGER NOT NULL,
                clan_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (battle_id, clan_id, user_id)
            );
        """)
        conn.commit()


def nav_save(chat_id, user_id, current_page, push=True):
    with closing(db()) as conn:
        row = conn.execute(
            "SELECT history, current_page FROM ui_navigation WHERE chat_id=? AND user_id=?",
            (chat_id, user_id)
        ).fetchone()

        history = json.loads(row["history"]) if row else []
        previous = row["current_page"] if row else ""

        if push and previous and previous != current_page:
            history.append(previous)
            history = history[-30:]

        conn.execute(
            "INSERT INTO ui_navigation(chat_id,user_id,history,current_page) "
            "VALUES(?,?,?,?) ON CONFLICT(chat_id,user_id) DO UPDATE SET "
            "history=excluded.history,current_page=excluded.current_page",
            (chat_id, user_id, json.dumps(history), current_page)
        )
        conn.commit()


def nav_previous(chat_id, user_id):
    with closing(db()) as conn:
        row = conn.execute(
            "SELECT history FROM ui_navigation WHERE chat_id=? AND user_id=?",
            (chat_id, user_id)
        ).fetchone()

        if not row:
            return ""

        history = json.loads(row["history"])
        if not history:
            return ""

        previous = history.pop()
        conn.execute(
            "UPDATE ui_navigation SET history=?, current_page=? "
            "WHERE chat_id=? AND user_id=?",
            (json.dumps(history), previous, chat_id, user_id)
        )
        conn.commit()
        return previous


def nav_render(chat_id, user, page):
    if not page:
        send_profile(chat_id, user)
        return

    if page == "profile":
        send_profile(chat_id, user)
    elif page == "hub":
        send_shop_hub(chat_id, user.id)
    elif page.startswith("section:"):
        send_section(chat_id, page.split(":", 1)[1], user.id)
    elif page == "skin:menu":
        skin_menu(chat_id, user.id)
    elif page.startswith("skin:gun:"):
        skin_gun_page(chat_id, user.id, int(page.split(":")[2]))
    elif page == "skin:mine":
        skin_mine_page(chat_id, user.id)
    elif page.startswith("skin:detail:"):
        show_skin_detail(chat_id, user.id, page.split(":", 2)[2])
    elif page.startswith("weapon:detail:"):
        show_weapon_detail(chat_id, user.id, page.split(":", 2)[2])
    elif page.startswith("crop:detail:"):
        show_crop_detail(chat_id, user.id, page.split(":", 2)[2])
    elif page.startswith("soldier:detail:"):
        show_soldier_detail(chat_id, user.id, page.split(":", 2)[2])
    elif page == "soldier:manage":
        show_soldier_manage(chat_id, user.id)
    elif page == "land:detail":
        show_land_detail(chat_id, user.id)
    elif page == "food:detail":
        show_food_detail(chat_id, user.id)
    elif page == "animal:home":
        show_animal_home(chat_id, user.id)
    elif page == "animal:missions":
        show_animal_missions(chat_id, user.id)
    elif page == "animal:defense":
        show_animal_defense(chat_id, user.id)
    else:
        send_profile(chat_id, user)



def save_pending_referral(user, payload):
    """Keep a valid referral until the user passes the channel gate."""
    match = re.fullmatch(r"ref_(\d+)", payload or "")
    if not match:
        return

    inviter_id = int(match.group(1))
    if inviter_id == user.id:
        return

    with closing(db()) as conn:
        exists = conn.execute(
            "SELECT 1 FROM players WHERE user_id=?", (user.id,)
        ).fetchone()
        inviter = conn.execute(
            "SELECT 1 FROM players WHERE user_id=?", (inviter_id,)
        ).fetchone()

        if exists or not inviter:
            return

        conn.execute(
            "INSERT OR IGNORE INTO pending_referrals(user_id,inviter_id,created_at) VALUES(?,?,?)",
            (user.id, inviter_id, time.time())
        )
        conn.commit()


def register_new_player_referral(user):
    """Register a genuinely new player and atomically reward their inviter."""
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            "SELECT 1 FROM players WHERE user_id=?", (user.id,)
        ).fetchone()

        if existing:
            conn.execute(
                "DELETE FROM pending_referrals WHERE user_id=?", (user.id,)
            )
            conn.commit()
            get_player(user)
            return

        now = time.time()
        conn.execute("""
            INSERT INTO players (
                user_id, username, first_name, souls, weapon,
                hp, max_hp, land_plots, active_at
            )
            VALUES (?, ?, ?, 20000, 'کلت قدیمی', 100, 100, 1, ?)
        """, (
            user.id,
            user.username or "",
            user.first_name or "بازیکن",
            now
        ))

        pending = conn.execute(
            "SELECT inviter_id FROM pending_referrals WHERE user_id=?",
            (user.id,)
        ).fetchone()

        if pending:
            inviter_id = int(pending["inviter_id"])
            inviter_exists = conn.execute(
                "SELECT 1 FROM players WHERE user_id=?", (inviter_id,)
            ).fetchone()

            if inviter_exists and inviter_id != user.id:
                inserted = conn.execute(
                    "INSERT OR IGNORE INTO player_referrals"
                    "(invitee_id, inviter_id, created_at) VALUES (?, ?, ?)",
                    (user.id, inviter_id, now)
                )

                if inserted.rowcount == 1:
                    conn.execute(
                        "UPDATE players SET gems=gems+? WHERE user_id=?",
                        (REFERRAL_REWARD_GEMS, inviter_id)
                    )

        conn.execute(
            "DELETE FROM pending_referrals WHERE user_id=?", (user.id,)
        )
        conn.commit()

def get_player(user, conn=None, track_activity=True):
    own = conn is None
    conn = conn or db()
    try:
        row = conn.execute(
            "SELECT * FROM players WHERE user_id=?",
            (user.id,)
        ).fetchone()

        if row is None:
            active_at = time.time() if track_activity else 0
            conn.execute(
                """INSERT INTO players
                   (user_id, username, first_name, souls, weapon, hp, max_hp,
                    land_plots, active_at)
                   VALUES (?, ?, ?, 20000, 'کلت قدیمی', 100, 100, 1, ?)""",
                (
                    user.id,
                    user.username or "",
                    user.first_name or "بازیکن",
                    active_at
                )
            )
        else:
            conn.execute(
                """UPDATE players
                   SET username=?, first_name=?,
                       active_at=CASE WHEN ? THEN ? ELSE active_at END
                   WHERE user_id=?""",
                (
                    user.username or "",
                    user.first_name or "بازیکن",
                    1 if track_activity else 0,
                    time.time(),
                    user.id
                )
            )

        conn.commit()
        return conn.execute(
            "SELECT * FROM players WHERE user_id=?",
            (user.id,)
        ).fetchone()
    finally:
        if own:
            conn.close()

def refresh_player(user_id):
    with closing(db()) as conn:
        row = conn.execute("SELECT * FROM players WHERE user_id=?", (user_id,)).fetchone()
        if row is None:
            return None
        now = time.time()
        updates = {}
        if row["death_time"] and now - float(row["death_time"]) >= REVIVE_SECONDS:
            updates["hp"] = int(row["max_hp"] if "max_hp" in row.keys() else 100)
            updates["death_time"] = 0
        if row["heals"] <= 0 and row["last_healed"] and now - float(row["last_healed"]) >= HEAL_REFILL_SECONDS:
            updates["heals"] = 10
            updates["last_healed"] = 0
        if updates:
            sets = ", ".join(f"{key}=?" for key in updates)
            conn.execute(
                f"UPDATE players SET {sets} WHERE user_id=?",
                (*updates.values(), user_id)
            )
            conn.commit()
            row = conn.execute("SELECT * FROM players WHERE user_id=?", (user_id,)).fetchone()
        return row



def main_keyboard(chat_type="private"):
    """In groups keep section buttons out of the profile; use text commands instead."""
    kb = types.InlineKeyboardMarkup(row_width=2)
    if chat_type == "private":
        kb.add(types.InlineKeyboardButton("🎒 انبار", callback_data="menu:inventory"),
               types.InlineKeyboardButton("🏆 رتبه‌بندی", callback_data="menu:leaderboard"))
        kb.add(types.InlineKeyboardButton("📖 راهنما", callback_data="menu:help"),
               types.InlineKeyboardButton("🏦 خزانه", callback_data="menu:vault"))
        kb.add(types.InlineKeyboardButton("💎 خرید جم", callback_data="menu:gems"),
               types.InlineKeyboardButton("⚔️ فروشگاه اسلحه", callback_data="menu:shop"))
        kb.add(types.InlineKeyboardButton("🌾 زمین کشاورزی", callback_data="section:farm"))
        kb.add(types.InlineKeyboardButton("🪖 پادگان", callback_data="section:soldiers"))
        kb.add(types.InlineKeyboardButton("🎨 اسکین اسلحه", callback_data="skin:menu"))
        kb.add(types.InlineKeyboardButton("👹 دیو حیوان من", callback_data="animal:home"))
        kb.add(types.InlineKeyboardButton("🎁 دعوت دوستان", callback_data="menu:invite"))
    else:
        kb.add(types.InlineKeyboardButton("🏆 رتبه‌بندی", callback_data="menu:leaderboard"),
               types.InlineKeyboardButton("📖 راهنما", callback_data="menu:help"))
    return kb


def back_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به منوی اصلی", callback_data="nav:main"))
    return kb


def vault_capacity(row):
    level_capacity = max(1, int(row["level"] or 1)) * 100
    return max(level_capacity, int(row["vault"] or 0))


def vault_caption(row):
    return (
        "🏛️ <b>دیو خزانه</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"موجودی: GP {fmt_num(int(row['vault'] or 0))}/{fmt_num(vault_capacity(row))}"
    )


def vault_keyboard(user_id):
    with closing(db()) as conn:
        row = conn.execute(
            "SELECT souls, vault, level FROM players WHERE user_id=?", (user_id,)
        ).fetchone()

    wallet = int(row["souls"] or 0) if row else 0
    vault = int(row["vault"] or 0) if row else 0
    capacity = max(int(row["level"] or 1) * 100, vault) if row else 0
    deposit_all_amount = min(wallet, max(0, capacity - vault))

    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("واریز", callback_data="vault:deposit"),
        types.InlineKeyboardButton("برداشت", callback_data="vault:withdraw"),
    )
    kb.add(
        types.InlineKeyboardButton(
            f"واریز همه (GP {fmt_num(deposit_all_amount)})",
            callback_data="vault:deposit_all"
        ),
        types.InlineKeyboardButton(
            f"برداشت همه (GP {fmt_num(vault)})",
            callback_data="vault:withdraw_all"
        ),
    )
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به منوی سطح", callback_data="nav:back"
    ))
    return kb

def shop_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for weapon in SHOP_WEAPONS:
        info = WEAPONS[weapon]
        if info["price"]:
            currency = "جم" if info.get("currency") == "gems" else "روح"
            label = f"{info['emoji']} {weapon} — {fmt_num(info['price'])} {currency} | {info['damage'][0]}-{info['damage'][1]}"
            buttons.append(types.InlineKeyboardButton("🔍 " + label, callback_data="weapon:view:" + weapon))
    buttons.append(types.InlineKeyboardButton("🎯 خرید ۲۰ فشنگ", callback_data="ammo:buy:20"))
    buttons.append(types.InlineKeyboardButton("🔙 بازگشت به پروفایل", callback_data="nav:main"))
    for i in range(0, len(buttons), 2):
        kb.row(*buttons[i:i+2])
    return kb


def fmt_num(value):
    number = float(value or 0)
    formatted = f"{number:,.1f}" if number % 1 else f"{int(number):,}"
    return formatted.replace(",", "٬").replace(".0", "")


def add_souls_and_level(conn, user_id, amount):
    amount = int(amount)
    if amount <= 0:
        return 0
    row = conn.execute(
        "SELECT level, level_souls FROM players WHERE user_id=?",
        (user_id,)
    ).fetchone()
    if not row:
        return 0
    total = int(row["level_souls"] or 0) + amount
    gained_levels, remainder = divmod(total, LEVEL_SOULS)
    conn.execute(
        """UPDATE players
           SET souls=COALESCE(souls,0)+?,
               level=COALESCE(level,1)+?,
               level_souls=?
           WHERE user_id=?""",
        (amount, gained_levels, remainder, user_id)
    )
    return gained_levels


def game_header(title, subtitle=None):
    text = (
        f"⚜️ <b>{escape(str(title))}</b> ⚜️\n"
        "━━━━━━━━━━━━━━━━━━━━"
    )
    if subtitle:
        text += f"\n✧ {escape(str(subtitle))}"
    return text + "\n\n"

def safe_name(row):
    # Battle reports show display names only: never usernames or numeric IDs.
    return escape((row["first_name"] or "بازیکن").strip())


def profile_text(row):
    level = int(row["level"])
    progress = float(row["level_souls"] or 0)
    death_time = float(row["death_time"] or 0)

    if int(row["hp"]) <= 0 or death_time:
        seconds_left = max(
            0, REVIVE_SECONDS - int(time.time() - death_time)
        ) if death_time else REVIVE_SECONDS
        minutes_left = (seconds_left + 59) // 60
        life_status = f"🔴 احیا: <b>{minutes_left} دقیقه</b>"
    else:
        life_status = "🟢 زنده و آماده نبرد"

    selected_title = achievement_title_text(int(row["user_id"]))
    name = escape(str(row["first_name"] or "بازیکن").strip())

    return (
        game_header("شناسنامه جنگجوی قلمرو دیو", "پرونده و وضعیت بازیکن")
        + f"👤 نام: <b>{name}</b>"
        + (f"  |  👑 عنوان: <b>{escape(str(selected_title))}</b>"
           if selected_title else "")
        + "\n"
        + f"⭐ سطح: <b>{fmt_num(level)}</b>  |  پیشرفت: <b>{fmt_num(progress)} / {LEVEL_SOULS}</b> روح"
        + f"\n{life_status}"
        + "\n\n⚔️ <b>آمادگی نبرد</b>"
        + f"\n💚 جان: <b>{row['hp']} / {row['max_hp']}</b>  |  🩸 هیل: <b>{row['heals']}</b>"
        + f"\n⚔️ سلاح: <b>{escape(str(row['weapon']))}</b>"
        + f"\n🛡 زره: <b>{escape(str(row['armor']))}</b>  |  🎯 مهمات: <b>{fmt_num(row['ammo'])}</b>"
        + "\n\n💰 <b>دارایی و منابع</b>"
        + f"\n🌾 زمین: <b>{row['land_plots']}</b>  |  گندم: <b>{row['wheat']}</b>"
        + f"\n🍖 غذا: <b>{row['food']}</b>  |  🪖 سرباز: <b>{row['soldiers']}</b>"
        + f"\n👻 روح کیف پول: <b>{fmt_num(int(float(row['souls'] or 0)))}</b>"
        + f"\n🏦 روح خزانه: <b>{fmt_num(row['vault'])}</b>  |  💎 جم: <b>{fmt_num(row['gems'])}</b>"
    )

def send_profile(chat_id, user):
    get_player(user, track_activity=False)
    row = refresh_player(user.id)
    caption = profile_text(row)
    if getattr(_ui_edit_context, "message", None) is not None:
        sent = ui_send_text(chat_id, caption, reply_markup=main_keyboard(bot.get_chat(chat_id).type))
        with closing(db()) as conn:
            conn.execute("INSERT OR REPLACE INTO ui_owners(chat_id,message_id,user_id) VALUES(?,?,?)",(chat_id,sent.message_id,user.id))
            conn.commit()
        return
    # Show the Telegram account avatar when the player has a profile photo.
    try:
        photos = bot.get_user_profile_photos(user.id, limit=1)
        if photos.total_count and photos.photos:
            photo_id = photos.photos[0][-1].file_id
            sent=ui_send_photo(chat_id, photo_id, caption=caption, reply_markup=main_keyboard(bot.get_chat(chat_id).type))
            with closing(db()) as conn:
                conn.execute("INSERT OR REPLACE INTO ui_owners(chat_id,message_id,user_id) VALUES(?,?,?)",(chat_id,sent.message_id,user.id)); conn.commit()
            return
    except ApiTelegramException as exc:
        log.info("Profile photo unavailable for %s: %s", user.id, exc)
    sent=ui_send_text(chat_id, caption, reply_markup=main_keyboard(bot.get_chat(chat_id).type))
    with closing(db()) as conn:
        conn.execute("INSERT OR REPLACE INTO ui_owners(chat_id,message_id,user_id) VALUES(?,?,?)",(chat_id,sent.message_id,user.id)); conn.commit()


def send_menu(chat_id, name="جنگجو"):
    bot.send_message(
        chat_id,
        game_header("قلمرو تاریک دیو", f"خوش آمدی، {name}؛ جنگجوی تازه‌وارد")
        + "از منوی زیر، مسیر ماجراجویی خودت را انتخاب کن.\n"
        "✧ برای مشاهده شناسنامه و دارایی‌هایت بنویس: <code>دیو من</code>",
        reply_markup=main_keyboard(bot.get_chat(chat_id).type)
    )


@bot.message_handler(commands=["start"])
def start(message):
    parts = (message.text or "").split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""
    if message.chat.type == "private":
        save_pending_referral(message.from_user, payload)
        if not channel_member(message.from_user.id):
            send_join_gate(message.chat.id)
            return
        register_new_player_referral(message.from_user)
    send_profile(message.chat.id, message.from_user)


@bot.message_handler(commands=["me", "profile"])
def profile_command(message):
    send_profile(message.chat.id, message.from_user)


@bot.message_handler(commands=["help"])
def help_command(message):
    show_help(message.chat.id)


def show_help(chat_id):
    ui_send_text(
        chat_id,
        game_header("راهنمای قلمرو دیو", "قوانین و راهنمای آغاز بازی")
        + "👹 برای دیدن پروفایل: <code>دیو من</code>\n"
        "🎁 هر حساب فقط در اولین ثبت‌نام ۱۰۰٬۰۰۰ روح هدیه می‌گیرد.\n"
        "⚔️ برای حمله در گروه، روی پیام بازیکن ریپلای کن و بنویس:\n"
        " <code>دیو دیو</code> یا <code>دیو شلیک</code>\n"
        f"⏳ فاصله شلیک موفق: {ATTACK_COOLDOWN} ثانیه\n"
        f"💥 قدرت هر شلیک: {MIN_DAMAGE} تا {MAX_DAMAGE} دمیج\n"
        f"👻 پاداش: هر دمیج {SOULS_PER_DAMAGE} روح\n"
        "🏦 در خزانه می‌توانی ۱۰۰ روح یا همه موجودی را جابه‌جا کنی.\n"
        "⭐ هر ۴۰۰ روح پاداش حمله، یک سطح به تو اضافه می‌کند.\n"
        "⚔️ از فروشگاه با روح‌ها اسلحه‌های قوی‌تر و مهمات بخر.\n"
        "🛒 در گروه: دیو شاپ، دیو انبار، دیو خزانه، دیو زمین، دیو قبیله، دیو سرباز، دیو سلامت.\n"
        "🌱 در زمین گندم (۶ساعت)، سبزیجات (۱۲ساعت) و ذرت (۱۸ساعت) بکار و برداشت کن.\n"
        "🪖 سربازها هر ۱۲ ساعت غذا مصرف می‌کنند؛ ۴۸ ساعت بی‌غذایی باعث فرارشان می‌شود.\n"
        "🏰 ساخت قبیله: دیو قبیله ساخت نام | معاون: ریپلای + دیو معاون | جنگ: ریپلای به عضو رقیب + دیو جنگ قبیله.\n"
        "💚 حداکثر جان را تا ۵۰۰ ارتقا بده؛ مراحل اولیه با روح و مراحل بالاتر با جم.\n"
        "🩸 هیل، ۳۰ جان اضافه می‌کند.\n"
        "💎 بسته خرید: ۱۰۰۰ جم = ۵۰٬۰۰۰ تومان\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "⚠️ شلیک فقط در گروه و با ریپلای کار می‌کند.",
        reply_markup=back_keyboard()
    )


@bot.message_handler(commands=["addgem", "delgem", "addsouls", "delsouls", "player"])
def admin_commands(message):
    actor_id = message.from_user.id
    if not is_admin(actor_id) and actor_id != OWNER_ADMIN_ID:
        return
    parts = message.text.split()
    cmd = parts[0].split("@")[0]
    if cmd in ("/addgem", "/delgem") and actor_id != OWNER_ADMIN_ID:
        bot.reply_to(message, "⛔ فقط مالک اجازه تغییر مستقیم موجودی جم را دارد.")
        return
    if cmd == "/player":
        if len(parts) != 2 or not parts[1].isdigit():
            bot.reply_to(message, "فرمت: <code>/player USER_ID</code>")
            return
        with closing(db()) as conn:
            row = conn.execute("SELECT * FROM players WHERE user_id=?", (int(parts[1]),)).fetchone()
        if not row:
            bot.reply_to(message, "این بازیکن هنوز ثبت نشده است.")
        else:
            bot.reply_to(message, profile_text(row))
        return
    if len(parts) != 3 or not parts[1].lstrip("-").isdigit() or not parts[2].isdigit():
        bot.reply_to(message, f"فرمت: <code>{cmd} USER_ID AMOUNT</code>")
        return
    uid, amount = int(parts[1]), int(parts[2])
    if amount <= 0:
        bot.reply_to(message, "مقدار باید بیشتر از صفر باشد.")
        return
    field = "gems" if "gem" in cmd else "souls"
    sign = 1 if cmd in ("/addgem", "/addsouls") else -1
    with closing(db()) as conn:
        row = conn.execute(f"SELECT {field} FROM players WHERE user_id=?", (uid,)).fetchone()
        if not row:
            bot.reply_to(message, "بازیکن پیدا نشد؛ ابتدا باید /start را برای ربات بزند.")
            return
        if sign < 0 and row[field] < amount:
            bot.reply_to(message, "موجودی بازیکن کافی نیست.")
            return
        conn.execute(f"UPDATE players SET {field}={field}+? WHERE user_id=?", (sign * amount, uid))
        if field == "gems":
            conn.execute(
                """INSERT INTO admin_gem_transactions
                   (admin_id, actor_id, action, amount, player_id, created_at, note)
                   VALUES(?,?,?,?,?,?,?)""",
                (OWNER_ADMIN_ID, actor_id,
                 "manual_add" if sign > 0 else "manual_remove",
                 amount, uid, time.time(), "تغییر مستقیم توسط مالک")
            )
        conn.commit()
        new_value = conn.execute(f"SELECT {field} FROM players WHERE user_id=?", (uid,)).fetchone()[field]
    bot.reply_to(message, f"✅ انجام شد.\nموجودی جدید: <b>{fmt_num(new_value)}</b>")


@bot.message_handler(content_types=["photo"])
def receipt_photo(message):
    with closing(db()) as conn:
        state = conn.execute(
            "SELECT state FROM user_states WHERE user_id=?",
            (message.from_user.id,)
        ).fetchone()
        if not state or state["state"] != "gem_receipt_photo":
            return
        now = time.time()
        cur = conn.execute(
            "INSERT INTO receipts(user_id,gems,amount,status,created_at,photo_file_id) "
            "VALUES(?,0,0,'awaiting_details',?,?)",
            (message.from_user.id, now, message.photo[-1].file_id)
        )
        receipt_id = cur.lastrowid
        conn.execute(
            "UPDATE user_states SET state='gem_receipt_details',payload=?,updated_at=? WHERE user_id=?",
            (str(receipt_id), now, message.from_user.id)
        )
        conn.commit()
    bot.reply_to(
        message,
        f"📸 عکس رسید درخواست <code>#{receipt_id}</code> دریافت شد.\n"
        "لطفاً مبلغ را به عدد و حروف وارد نمایید.\n"
        "نمونه: <code>40000 - چهل هزار تومان</code>"
    )


@bot.callback_query_handler(func=lambda call: True)
def global_callback_access_guard(call):
    # This first-registered guard protects private membership and any menu message
    # whose owner has been recorded. Returning False lets the intended handler run.
    if call.message and call.message.chat.type == "private" and not channel_member(call.from_user.id):
        bot.answer_callback_query(call.id,"ابتدا عضو کانال شو.",show_alert=True)
        send_join_gate(call.message.chat.id)
        return True
    if call.message:
        with closing(db()) as conn:
            owner=conn.execute("SELECT user_id FROM ui_owners WHERE chat_id=? AND message_id=?",(call.message.chat.id,call.message.message_id)).fetchone()
            if owner and int(owner["user_id"])!=call.from_user.id:
                bot.answer_callback_query(call.id,"این منو برای بازیکن دیگری است؛ منوی خودت را با /start باز کن.",show_alert=True)
                return True
            conn.execute(
                "UPDATE players SET active_at=? WHERE user_id=?",
                (time.time(), call.from_user.id)
            )
            conn.commit()
    return ContinueHandling()


@bot.callback_query_handler(func=lambda call: call.data.startswith("receipt_user:"))
def receipt_user_callback(call):
    try:
        _, action, raw_id = call.data.split(":")
        rid = int(raw_id)
    except Exception:
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
        return

    with closing(db()) as conn:
        rec = conn.execute(
            "SELECT * FROM receipts WHERE id=? AND user_id=?",
            (rid, call.from_user.id)
        ).fetchone()
        if not rec or rec["status"] != "awaiting_user_confirmation":
            bot.answer_callback_query(call.id, "این درخواست دیگر فعال نیست.", show_alert=True)
            return

        if action == "cancel":
            conn.execute(
                "UPDATE receipts SET status='cancelled', reviewed_at=? WHERE id=?",
                (time.time(), rid)
            )
            conn.execute(
                "DELETE FROM user_states WHERE user_id=? AND state='gem_receipt_details'",
                (call.from_user.id,)
            )
            conn.commit()
            bot.answer_callback_query(call.id, "ارسال رسید لغو شد.")
            try:
                bot.edit_message_text(
                    f"❌ ارسال رسید شماره #{rid} لغو شد. سابقهٔ درخواست محفوظ ماند.",
                    call.message.chat.id, call.message.message_id
                )
            except ApiTelegramException:
                pass
            return

        if action != "confirm":
            bot.answer_callback_query(call.id, "عملیات نامعتبر است.", show_alert=True)
            return
        if not ADMIN_IDS:
            bot.answer_callback_query(call.id, "شناسه مدیر تنظیم نشده است.", show_alert=True)
            return

        changed = conn.execute(
            "UPDATE receipts SET status='sending_to_admin' "
            "WHERE id=? AND user_id=? AND status='awaiting_user_confirmation'",
            (rid, call.from_user.id)
        ).rowcount
        if not changed:
            bot.answer_callback_query(call.id, "این رسید قبلاً ارسال شده است.", show_alert=True)
            return
        conn.commit()

    caption = (
        "🧾 <b>رسید خرید جم</b>\n"
        f"شماره درخواست: <code>#{rid}</code>\n"
        f"بازیکن: {call.from_user.first_name or 'بازیکن'}\n"
        f"شناسه: <code>{call.from_user.id}</code>\n"
        f"مبلغ به عدد: <b>{fmt_num(int(rec['amount']))} تومان</b>\n"
        f"مبلغ به حروف: <b>{escape(rec['amount_words'] or '—')}</b>\n"
        "برای بررسی، دکمه تأیید یا رد را بزنید. مبلغ واقعی را مدیر تعیین می‌کند."
    )
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("✅ تأیید و واریز جم", callback_data=f"receipt:ok:{rid}"),
        types.InlineKeyboardButton("❌ رد رسید", callback_data=f"receipt:no:{rid}")
    )
    sent_to = 0
    for admin_id in ADMIN_IDS:
        try:
            bot.send_photo(admin_id, rec["photo_file_id"], caption=caption, reply_markup=kb)
            sent_to += 1
        except ApiTelegramException as exc:
            log.exception("Could not forward receipt to admin %s: %s", admin_id, exc)

    with closing(db()) as conn:
        if sent_to:
            conn.execute(
                "UPDATE receipts SET status='pending' WHERE id=? AND status='sending_to_admin'",
                (rid,)
            )
            conn.execute("DELETE FROM user_states WHERE user_id=? AND state='gem_receipt_details'", (call.from_user.id,))
            conn.commit()
        else:
            conn.execute(
                "UPDATE receipts SET status='awaiting_user_confirmation' WHERE id=? AND status='sending_to_admin'",
                (rid,)
            )
            conn.commit()

    if sent_to:
        bot.answer_callback_query(call.id, "رسید برای مدیران ارسال شد.")
        try:
            bot.edit_message_text(
                f"✅ رسید شماره #{rid} برای مدیران ارسال شد. نتیجه پس از بررسی اعلام می‌شود.",
                call.message.chat.id, call.message.message_id
            )
        except ApiTelegramException:
            pass
    else:
        bot.answer_callback_query(call.id, "ارسال به مدیران ناموفق بود؛ دوباره تلاش کن.", show_alert=True)


@bot.callback_query_handler(func=lambda call: call.data.startswith("receipt:"))
def receipt_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "این دکمه فقط برای مدیر است.", show_alert=True); return
    try:
        _, action, raw_id = call.data.split(":"); rid=int(raw_id)
    except Exception:
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True); return
    with closing(db()) as conn:
        rec=conn.execute("SELECT * FROM receipts WHERE id=?",(rid,)).fetchone()
        if not rec or rec["status"]!="pending":
            bot.answer_callback_query(call.id,"این درخواست قبلاً بررسی شده است.",show_alert=True); return
        if action=="ok":
            conn.execute("UPDATE receipts SET status='awaiting_admin_amount' WHERE id=?",(rid,)); conn.commit()
            bot.answer_callback_query(call.id,"مبلغ واقعی را برای ربات بفرست.")
            bot.send_message(call.from_user.id, f"💰 مبلغ واقعی رسید #{rid} را به تومان بفرست.\nفرمت: <code>/confirmreceipt {rid} مبلغ</code>\nمثال: <code>/confirmreceipt {rid} 500000</code>")
            return
        elif action=="no":
            conn.execute("UPDATE receipts SET status='rejected',reviewed_at=? WHERE id=?",(time.time(),rid)); conn.commit()
            try: bot.send_message(rec["user_id"],f"رسید شماره #{rid} توسط مدیر رد شد.")
            except ApiTelegramException: pass
            bot.answer_callback_query(call.id,"رسید رد شد.")
        else:
            bot.answer_callback_query(call.id,"عملیات نامعتبر است.",show_alert=True); return
    try: bot.edit_message_reply_markup(call.message.chat.id,call.message.message_id,reply_markup=None)
    except ApiTelegramException: pass


@bot.callback_query_handler(func=lambda call: call.data.startswith("vault:") or call.data.startswith("convert:"))
def economy_callback(call):
    user = call.from_user
    get_player(user)
    action = call.data.split(":", 1)[1]

    if action == "gems":
        with closing(db()) as conn:
            row = conn.execute(
                "SELECT gems FROM players WHERE user_id=?", (user.id,)
            ).fetchone()
            if not row or int(row["gems"]) <= 0:
                bot.answer_callback_query(call.id, "جم کافی برای تبدیل نداری.", show_alert=True)
                return
            conn.execute(
                "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
                (user.id, "convert_gems", "", time.time())
            )
            conn.commit()
            balance = int(row["gems"])

        bot.answer_callback_query(call.id, "مقدار جم را وارد کن.")
        bot.send_message(
            call.message.chat.id,
            game_header("تبدیل جم به روح", "تبدیل دارایی‌های جادویی")
            + f"💎 موجودی فعلی: <b>{fmt_num(balance)}</b> جم\n"
            + "🔄 نرخ تبدیل: <b>هر ۱ جم = ۱۰۰۰ روح</b>\n"
            + "✍️ مقدار موردنظر را به‌صورت عددی بفرست."
        )
        return

    if action in ("deposit", "withdraw"):
        state = "vault_deposit" if action == "deposit" else "vault_withdraw"
        with closing(db()) as conn:
            conn.execute(
                "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
                (user.id, state, "", time.time())
            )
            conn.commit()

        bot.answer_callback_query(call.id, "مبلغ را وارد کن.")
        bot.send_message(
            call.message.chat.id,
            game_header("خزانهٔ قلمرو دیو", "مدیریت ذخیرهٔ روح")
            + ("📥 مقدار GP برای واریز را به‌صورت عددی بفرست."
               if action == "deposit"
               else "📤 مقدار GP برای برداشت را به‌صورت عددی بفرست.")
        )
        return

    if action not in ("deposit_all", "withdraw_all"):
        bot.answer_callback_query(call.id, "این گزینه دیگر فعال نیست.", show_alert=True)
        return

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT souls, vault, level FROM players WHERE user_id=?", (user.id,)
        ).fetchone()

        if not row:
            conn.rollback()
            bot.answer_callback_query(call.id, "اطلاعات بازیکن پیدا نشد.", show_alert=True)
            return

        wallet = int(row["souls"] or 0)
        vault = int(row["vault"] or 0)

        if action == "deposit_all":
            capacity = max(int(row["level"] or 1) * 100, vault)
            amount = min(wallet, max(0, capacity - vault))
            if amount <= 0:
                conn.rollback()
                bot.answer_callback_query(
                    call.id, "موجودی کیف پول یا ظرفیت خالی خزانه کافی نیست.",
                    show_alert=True
                )
                return

            conn.execute(
                "UPDATE players SET souls=souls-?, vault=vault+? WHERE user_id=?",
                (amount, amount, user.id)
            )
            msg = f"✅ GP {fmt_num(amount)} به خزانه واریز شد."

        else:
            amount = vault
            if amount <= 0:
                conn.rollback()
                bot.answer_callback_query(call.id, "خزانه موجودی ندارد.", show_alert=True)
                return

            conn.execute(
                "UPDATE players SET souls=souls+?, vault=vault-? WHERE user_id=?",
                (amount, amount, user.id)
            )
            msg = f"✅ GP {fmt_num(amount)} از خزانه برداشت شد."

        conn.commit()
        updated = conn.execute(
            "SELECT souls, vault, level FROM players WHERE user_id=?", (user.id,)
        ).fetchone()

    bot.answer_callback_query(call.id, "انجام شد.")
    bot.edit_message_text(
        msg + "\n\n" + vault_caption(updated),
        call.message.chat.id,
        call.message.message_id,
        reply_markup=vault_keyboard(user.id),
        parse_mode="HTML"
    )


# --- In-place Telegram menu navigation ---
_ui_edit_context = threading.local()

def in_place_ui_callback(func):
    @wraps(func)
    def wrapped(call, *args, **kwargs):
        previous = getattr(_ui_edit_context, "message", None)
        _ui_edit_context.message = call.message
        try:
            return func(call, *args, **kwargs)
        finally:
            _ui_edit_context.message = previous
    return wrapped


def _ui_edit_kwargs(kwargs):
    allowed = (
        "parse_mode",
        "entities",
        "disable_web_page_preview",
        "link_preview_options",
    )
    return {key: kwargs[key] for key in allowed if key in kwargs}


def ui_send_text(chat_id, text, *args, **kwargs):
    target = getattr(_ui_edit_context, "message", None)
    if target is None:
        return bot.send_message(chat_id, text, *args, **kwargs)

    markup = kwargs.get("reply_markup")
    edit_kwargs = _ui_edit_kwargs(kwargs)
    message_id = target.message_id

    content_type = getattr(target, "content_type", None)
    has_text = getattr(target, "text", None) is not None
    has_caption = getattr(target, "caption", None) is not None

    # پیام متنی را با متن ویرایش می‌کنیم.
    if content_type == "text" or has_text:
        try:
            bot.edit_message_text(
                text=text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=markup,
                **edit_kwargs
            )
            return target
        except ApiTelegramException as exc:
            error = str(exc).lower()
            if "message is not modified" in error:
                return target
            if "there is no text in the message to edit" not in error:
                raise

    # رسانه‌هایی که امکان ویرایش کپشن دارند.
    editable_media = (
        "photo", "video", "animation", "document", "audio"
    )

    if content_type in editable_media or has_caption:
        try:
            bot.edit_message_caption(
                caption=text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=markup,
                **edit_kwargs
            )
            return target
        except ApiTelegramException as exc:
            error = str(exc).lower()
            if "message is not modified" in error:
                return target
            if not any(term in error for term in (
                "there is no caption",
                "message can't be edited",
                "message cannot be edited",
                "there is no text in the message to edit",
            )):
                raise

    # پیام‌هایی مثل استیکر که ویرایش متنی یا کپشن ندارند.
    return bot.send_message(chat_id, text, *args, **kwargs)


def ui_send_photo(chat_id, photo, *args, **kwargs):
    target = getattr(_ui_edit_context, "message", None)
    if target is None:
        return bot.send_photo(chat_id, photo, *args, **kwargs)

    media = types.InputMediaPhoto(
        media=photo,
        caption=kwargs.get("caption"),
        parse_mode=_ui_edit_kwargs(kwargs).get("parse_mode"),
    )
    try:
        bot.edit_message_media(
            media=media,
            chat_id=chat_id,
            message_id=target.message_id,
            reply_markup=kwargs.get("reply_markup"),
        )
        return target
    except ApiTelegramException as exc:
        error = str(exc).lower()
        if "message is not modified" in error:
            return target
        if not any(term in error for term in (
            "there is no media in the message to edit",
            "message can't be edited",
            "message cannot be edited",
        )):
            raise

    try:
        bot.delete_message(chat_id, target.message_id)
    except Exception:
        pass
    if hasattr(photo, "seek"):
        photo.seek(0)
    return bot.send_photo(chat_id, photo, *args, **kwargs)


# --- End in-place navigation helpers ---

@bot.callback_query_handler(func=lambda call: call.data.startswith("deu:profile:"))
@in_place_ui_callback
def show_replied_player_profile(call):
    try:
        target_id = int(call.data.rsplit(":", 1)[1])
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
        return

    # فقط خواندن اطلاعات موجود؛ هیچ حسابی ساخته یا به‌روزرسانی نمی‌شود.
    with closing(db()) as conn:
        row = conn.execute(
            "SELECT * FROM players WHERE user_id=?",
            (target_id,)
        ).fetchone()

    if row is None:
        bot.answer_callback_query(
            call.id,
            "این کاربر هنوز شناسنامه‌ای در قلمرو ندارد.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id)
    ui_send_text(
        call.message.chat.id,
        profile_text(row),
        parse_mode="HTML",
        reply_markup=None
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("nav:"))
@in_place_ui_callback
def navigation_callback(call):
    chat_id = call.message.chat.id
    user = call.from_user

    if call.data == "nav:back":
        bot.answer_callback_query(call.id)
        previous = nav_previous(chat_id, user.id)
        nav_render(chat_id, user, previous)
        return

    if call.data == "nav:main":
        get_player(user)
        nav_save(chat_id, user.id, "profile", push=False)
        row = refresh_player(user.id)
        bot.answer_callback_query(call.id)
        send_profile(chat_id, user)

@bot.callback_query_handler(func=lambda call: call.data.startswith("shop:"))
def shop_callback(call):
    # Compatibility handler for old shop callback payloads.
    user = call.from_user
    get_player(user)
    weapon = call.data.split(":", 2)[2]
    buy_weapon(call, weapon)


def buy_weapon(call, weapon):
    user = call.from_user
    info = WEAPONS.get(weapon)
    if not info:
        bot.answer_callback_query(call.id, "این سلاح وجود ندارد.", show_alert=True)
        return
    currency = info.get("currency", "souls")
    field = "gems" if currency == "gems" else "souls"
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            f"SELECT {field}, weapon FROM players WHERE user_id=?", (user.id,)
        ).fetchone()
        if not row:
            conn.rollback()
            bot.answer_callback_query(call.id, "ابتدا وارد بازی شو.", show_alert=True)
            return
        owned = conn.execute(
            "SELECT 1 FROM weapon_inventory WHERE user_id=? AND weapon_key=?",
            (user.id, weapon),
        ).fetchone()
        if row["weapon"] == weapon:
            conn.rollback()
            bot.answer_callback_query(call.id, "این سلاح همین الان دستته.", show_alert=True)
            return
        if owned:
            conn.rollback()
            bot.answer_callback_query(
                call.id, "این سلاح را قبلاً خریدی؛ از دیو انبار فعالش کن.", show_alert=True
            )
            return
        if int(row[field]) < int(info["price"]):
            conn.rollback()
            bot.answer_callback_query(
                call.id,
                f"موجودی کافی نداری؛ قیمت {fmt_num(info['price'])} {('جم' if currency == 'gems' else 'روح')} است.",
                show_alert=True,
            )
            return
        now = time.time()
        conn.execute(
            "INSERT OR IGNORE INTO weapon_inventory(user_id, weapon_key, acquired_at, ammo) VALUES(?,?,?,0)",
            (user.id, row["weapon"], now),
        )
        conn.execute(
            "UPDATE weapon_inventory SET ammo=? WHERE user_id=? AND weapon_key=?",
            (int(conn.execute("SELECT ammo FROM players WHERE user_id=?", (user.id,)).fetchone()["ammo"] or 0), user.id, row["weapon"]),
        )
        conn.execute(
            "INSERT OR IGNORE INTO weapon_inventory(user_id, weapon_key, acquired_at, ammo) VALUES(?,?,?,0)",
            (user.id, weapon, now),
        )
        next_ammo = conn.execute(
            "SELECT ammo FROM weapon_inventory WHERE user_id=? AND weapon_key=?",
            (user.id, weapon),
        ).fetchone()["ammo"]
        conn.execute(
            f"UPDATE players SET {field}={field}-?, weapon=?, ammo=? WHERE user_id=?",
            (info["price"], weapon, int(next_ammo or 0), user.id),
        )
        conn.commit()
        balance = int(row[field]) - int(info["price"])
    bot.answer_callback_query(call.id, "⚔️ سلاح جدید خریداری و فعال شد!")
    nav_save(call.message.chat.id, user.id, "section:shop", push=False)
    bot.send_message(
        call.message.chat.id,
        game_header("⚔️ سلاح جدید تجهیز شد", "سلاح قبلی در انبارت محفوظ ماند!")
        + f"🗡️ سلاح فعال: <b>{escape(weapon)}</b>\n"
        + f"💰 موجودی باقی‌مانده: <b>{fmt_num(balance)} {'جم' if currency == 'gems' else 'روح'}</b>\n"
        + "━━━━━━━━━━━━━━━━━━",
        reply_markup=shop_keyboard(),
    )

def begin_purchase_for_user(chat_id, user):
    get_player(user)
    with closing(db()) as conn:
        conn.execute(
            "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
            (user.id, "gem_receipt_photo", "", time.time())
        )
        conn.commit()
    bot.send_message(
        chat_id,
        game_header("خرید جم", "افزایش ذخیرهٔ جادویی جنگجو") +
        "💰 نرخ تبدیل: هر ۱٬۰۰۰ جم = ۴۰٬۰۰۰ تومان\n"
        f"💳 شماره کارت: <code>{CARD_NUMBER}</code>\n👤 به نام: <b>{CARD_OWNER}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "ابتدا مبلغ دلخواه را به شماره کارت بالا واریز کن، سپس عکس رسید پرداخت را همین‌جا بفرست.\n"
        "بعد از ارسال عکس، مبلغ را به عدد و حروف از تو می‌پرسم.\n"
        "⚠️ جم فقط پس از بررسی و تأیید مدیر واریز می‌شود.",
        reply_markup=back_keyboard()
    )


def begin_purchase(message):
    begin_purchase_for_user(message.chat.id, message.from_user)


def send_shop_hub(chat_id, user_id):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🔫 اسلحه‌ها", callback_data="section:shop"),
        types.InlineKeyboardButton("🪖 سربازها", callback_data="section:soldiers")
    )
    kb.add(types.InlineKeyboardButton("🛡 زره‌ها", callback_data="section:armor"))
    kb.add(types.InlineKeyboardButton("💚 ارتقای سلامتی", callback_data="section:health"))
    kb.add(types.InlineKeyboardButton("🌾 زمین و محصولات", callback_data="section:farm"))
    kb.add(
        types.InlineKeyboardButton("🎨 اسکین تفنگ‌ها", callback_data="skin:menu")
    )
    kb.add(
        types.InlineKeyboardButton("🍖 آذوقه سربازها", callback_data="food:view"),
        types.InlineKeyboardButton("🎯 خرید فشنگ", callback_data="ammo:buy:20")
    )
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به صفحه قبل", callback_data="nav:back"))

    sent = ui_send_text(
        chat_id,
        game_header("🛒 فروشگاه جامع قلمرو دیو", "دسته موردنظرت رو انتخاب کن:"),
        reply_markup=kb
    )
    with closing(db()) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ui_owners(chat_id,message_id,user_id) VALUES(?,?,?)",
            (chat_id, sent.message_id, user_id)
        )
        conn.commit()


@bot.callback_query_handler(func=lambda call: call.data.startswith("menu:"))
@in_place_ui_callback
def main_menu_callback(call):
    user = call.from_user
    chat_id = call.message.chat.id
    action = call.data.split(":", 1)[1]
    get_player(user)
    bot.answer_callback_query(call.id)

    if action == "invite":
        username = bot.get_me().username
        invite_link = f"https://t.me/{username}?start=ref_{user.id}"

        with closing(db()) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM player_referrals WHERE inviter_id=?",
                (user.id,)
            ).fetchone()[0]
            leaders = conn.execute(
                "SELECT p.first_name, COUNT(r.invitee_id) AS total "
                "FROM player_referrals r "
                "JOIN players p ON p.user_id=r.inviter_id "
                "GROUP BY r.inviter_id "
                "ORDER BY total DESC, r.inviter_id ASC LIMIT 5"
            ).fetchall()

        lines = [
            game_header("دعوت دوستان", "گسترش قلمرو و دریافت پاداش").rstrip(),
            "━━━━━━━━━━━━━━━━━━━━",
            f"👥 دعوت‌های موفق تو: <b>{count}</b>",
            "",
            "🔗 لینک اختصاصی تو:",
            f"<code>{escape(invite_link)}</code>",
            "",
            "با فرستادن لینک بالا، دوستانت رو به قلمرو دعوت کن!",
            "فقط ثبت‌نام بازیکنان جدید بعد از عضویت در کانال محاسبه می‌شه.",
            "",
            "🏆 <b>برترین دعوت‌کنندگان</b>"
        ]
        if leaders:
            for i, row in enumerate(leaders, 1):
                name = escape(row["first_name"] or "بازیکن")
                lines.append(f"{i}. {name} — {row['total']} دعوت")
        else:
            lines.append("هنوز دعوت موفقی ثبت نشده.")

        lines.extend([
            "",
            f"💎 <b>جایزه هر دعوت موفق: {fmt_num(REFERRAL_REWARD_GEMS)} جم</b>",
            "🎁 با ثبت‌نام هر بازیکن جدید از لینک تو و عضویت در کانال، جایزه خودکار واریز می‌شه.",
            "⚠️ حساب‌های قدیمی و دعوت‌های تکراری شامل جایزه نیستند."
        ])
        ui_send_text(chat_id, "\n".join(lines), reply_markup=back_keyboard())

    elif action == "inventory":
        nav_save(chat_id, user.id, "section:inventory")
        send_section(chat_id, "inventory", user.id)
    elif action == "leaderboard":
        with closing(db()) as conn:
            rows = conn.execute(
                "SELECT first_name, username, user_id, level, xp, wins FROM players "
                "ORDER BY level DESC, xp DESC, wins DESC LIMIT 10"
            ).fetchall()
        lines = [game_header("ده جنگجوی برتر", "تالار افتخار جنگجویان").rstrip()]
        for i, row in enumerate(rows, 1):
            name = escape(row["first_name"] or "بازیکن")
            profile_link = f"tg://user?id={int(row['user_id'])}"
            lines.append(
                f'{i}. <a href="{profile_link}"><b>{name}</b></a> — '
                f'سطح {row["level"]} | پیروزی {row["wins"]}'
            )
        if not rows:
            lines.append("هنوز بازیکنی ثبت نشده است.")
        target = getattr(_ui_edit_context, "message", None)
        if target is not None and (
            getattr(target, "content_type", None) == "photo"
            or getattr(target, "caption", None) is not None
        ):
            try:
                bot.delete_message(chat_id, target.message_id)
            except Exception:
                pass
            _ui_edit_context.message = None
            try:
                ui_send_text(chat_id, "\n".join(lines), reply_markup=back_keyboard())
            finally:
                _ui_edit_context.message = target
        else:
            ui_send_text(chat_id, "\n".join(lines), reply_markup=back_keyboard())
    elif action == "help":
        show_help(chat_id)
    elif action == "vault":
        nav_save(chat_id, user.id, "section:vault")
        send_section(chat_id, "vault", user.id)
    elif action == "gems":
        if call.message.chat.type == "private":
            begin_purchase_for_user(chat_id, user)
        else:
            try:
                bot.send_message(user.id, "💎 برای خرید جم، ادامه مراحل را در گفت‌وگوی خصوصی انجام بده.")
                begin_purchase_for_user(user.id, user)
            except ApiTelegramException:
                bot.send_message(chat_id, "برای خرید جم، ابتدا ربات را در پیوی باز کن و /start بزن.")
    elif action == "shop":
        nav_save(chat_id, user.id, "hub")
        send_shop_hub(chat_id, user.id)



def handle_clanwar_attack(message):
    if message.chat.type not in ("group", "supergroup"):
        return
    if not message.reply_to_message or not message.reply_to_message.from_user:
        bot.reply_to(message, "برای حمله قبیله‌ای باید روی پیام یکی از اعضای قبیله رقیب ریپلای کنی.")
        return

    attacker = message.from_user
    target = message.reply_to_message.from_user
    if attacker.is_bot or target.is_bot or attacker.id == target.id:
        bot.reply_to(message, "هدف حمله معتبر نیست.")
        return

    now = time.time()
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        session = conn.execute(
            """SELECT * FROM clan_battle_sessions
               WHERE chat_id=? AND status='active' AND ends_at>?""",
            (message.chat.id, now)
        ).fetchone()
        if not session:
            conn.rollback()
            bot.reply_to(message, "در این گروه جنگ قبیله‌ای فعالی وجود ندارد.")
            return

        battle_id = int(session["battle_id"])
        a_team = conn.execute(
            "SELECT * FROM clan_battle_teams WHERE battle_id=? AND user_id=?",
            (battle_id, attacker.id)
        ).fetchone()
        t_team = conn.execute(
            "SELECT * FROM clan_battle_teams WHERE battle_id=? AND user_id=?",
            (battle_id, target.id)
        ).fetchone()

        if not a_team or not t_team or int(a_team["clan_id"]) == int(t_team["clan_id"]):
            conn.rollback()
            bot.reply_to(message, "فقط اعضای دو تیم رقیب می‌توانند به یکدیگر حمله کنند.")
            return
        if int(a_team["knocked_out"]) or int(t_team["knocked_out"]):
            conn.rollback()
            bot.reply_to(message, "یکی از این دو بازیکن از نبرد خارج شده است.")
            return

        wait = max(0, 30 - int(now - float(a_team["last_attack_at"] or 0)))
        if wait > 0:
            conn.rollback()
            bot.reply_to(message, f"⏳ برای حمله قبیله‌ای بعدی {wait} ثانیه صبر کن.")
            return
        conn.commit()

    get_player(attacker)
    get_player(target, track_activity=False)
    a = refresh_player(attacker.id)
    t = refresh_player(target.id)

    weapon_stats = WEAPONS.get(a["weapon"], WEAPONS["خنجر زنگ‌زده"])
    weapon_damage = random.randint(*weapon_stats["damage"])
    skin_name = ""
    with closing(db()) as conn:
        active_skin = conn.execute(
            """SELECT i.skin_key, i.edition_no
               FROM player_weapon_skin p
               JOIN weapon_skin_inventory i ON i.id=p.inventory_id
               WHERE p.user_id=? AND p.weapon_key=? AND i.user_id=?""",
            (attacker.id, a["weapon"], attacker.id)
        ).fetchone()
        troop_rows = conn.execute(
            "SELECT soldier_type FROM soldier_units WHERE user_id=?",
            (attacker.id,)
        ).fetchall()

    if active_skin:
        skin_spec = SKIN_CATALOG.get(active_skin["skin_key"])
        if skin_spec and skin_spec["weapon"] == a["weapon"]:
            weapon_damage = int(round(
                weapon_damage * (100 + skin_spec["bonus"]) / 100
            ))
            skin_name = f" · اسکین {escape(skin_spec['name'])}"

    soldier_damage = 0
    for troop in troop_rows:
        troop_spec = SOLDIER_TYPES.get(
            troop["soldier_type"], SOLDIER_TYPES["infantry"]
        )
        soldier_damage += random.randint(*troop_spec["damage"])

    raw_damage = weapon_damage + soldier_damage
    armor_percent = armor_reduction(str(t["armor"] or "خرقه کهنه"))
    damage = max(1, round(raw_damage * (100 - armor_percent) / 100))

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        session = conn.execute(
            """SELECT * FROM clan_battle_sessions
               WHERE battle_id=? AND chat_id=? AND status='active' AND ends_at>?""",
            (battle_id, message.chat.id, time.time())
        ).fetchone()
        a_team = conn.execute(
            "SELECT * FROM clan_battle_teams WHERE battle_id=? AND user_id=?",
            (battle_id, attacker.id)
        ).fetchone()
        t_team = conn.execute(
            "SELECT * FROM clan_battle_teams WHERE battle_id=? AND user_id=?",
            (battle_id, target.id)
        ).fetchone()

        if (not session or not a_team or not t_team
                or int(a_team["knocked_out"]) or int(t_team["knocked_out"])
                or int(a_team["clan_id"]) == int(t_team["clan_id"])):
            conn.rollback()
            bot.reply_to(message, "وضعیت نبرد تغییر کرده؛ دوباره بررسی کن.")
            return

        wait = max(0, 30 - int(time.time() - float(a_team["last_attack_at"] or 0)))
        if wait > 0:
            conn.rollback()
            bot.reply_to(message, f"⏳ برای حمله بعدی {wait} ثانیه صبر کن.")
            return

        new_hp = max(0, int(t_team["hp"]) - damage)
        conn.execute(
            """UPDATE clan_battle_teams
               SET last_attack_at=?, attacks=attacks+1, damage=damage+?
               WHERE battle_id=? AND user_id=?""",
            (time.time(), damage, battle_id, attacker.id)
        )
        conn.execute(
            """UPDATE clan_battle_teams SET hp=?, knocked_out=?
               WHERE battle_id=? AND user_id=?""",
            (new_hp, int(new_hp <= 0), battle_id, target.id)
        )
        conn.execute(
            """INSERT INTO clan_battle_attack_log
               (battle_id,attacker_id,target_id,damage,created_at)
               VALUES(?,?,?,?,?)""",
            (battle_id, attacker.id, target.id, damage, time.time())
        )
        alive = conn.execute(
            """SELECT clan_id, COUNT(*) AS alive
               FROM clan_battle_teams
               WHERE battle_id=? AND knocked_out=0
               GROUP BY clan_id""",
            (battle_id,)
        ).fetchall()
        eliminated = len(alive) < 2 or any(int(row["alive"]) == 0 for row in alive)
        conn.commit()

    bot.reply_to(
        message,
        game_header("گزارش حمله قبیله‌ای", "نبرد ۵ در برابر ۵")
        + f"\n⚔️ مهاجم: <b>{safe_name(a)}</b>"
        + f"\n🎯 هدف: <b>{safe_name(t)}</b>"
        + f"\n🗡️ سلاح: <b>{escape(a['weapon'])}</b>{skin_name}"
        + f"\n💥 دمیج: <b>{fmt_num(damage)}</b>"
        + f"\n❤️ جان مستقل هدف: <b>{new_hp}/100</b>",
        parse_mode="HTML"
    )
    if eliminated:
        finalize_clan_battle(battle_id, early=True)


def handle_attack(message):
    if message.chat.type not in ("group", "supergroup"):
        return
    if not message.reply_to_message or not message.reply_to_message.from_user:
        bot.reply_to(message, "برای شلیک باید روی پیام بازیکن موردنظر ریپلای کنی.")
        return
    attacker = message.from_user
    target = message.reply_to_message.from_user
    if attacker.is_bot or target.is_bot:
        bot.reply_to(message, "ربات‌ها هدف حمله نیستند.")
        return
    if attacker.id == target.id:
        bot.reply_to(message, "نمی‌تونی به خودت شلیک کنی!")
        return
    get_player(attacker)
    get_player(target, track_activity=False)
    a = refresh_player(attacker.id)
    t = refresh_player(target.id)
    now = time.time()
    if a["hp"] <= 0 or a["death_time"]:
        remaining = max(0, REVIVE_SECONDS - int(now - float(a["death_time"] or now)))
        bot.reply_to(message, f"💀 هنوز در دوران مرگ هستی. {remaining} ثانیه تا احیا.")
        return
    if t["hp"] <= 0 or t["death_time"]:
        bot.reply_to(message, "💀 این بازیکن هنوز در دوران احیاست.")
        return
    wait = max(0, int(ATTACK_COOLDOWN - (now - float(a["last_shot"] or 0)) + 0.999))
    if wait > 0:
        bot.reply_to(message, f"⏳ برای شلیک بعدی <b>{wait}</b> ثانیه صبر کن.")
        return
    weapon_stats = WEAPONS.get(a["weapon"], WEAPONS["خنجر زنگ‌زده"])
    if weapon_stats.get("ammo", 0) and int(a["ammo"]) < weapon_stats["ammo"]:
        bot.reply_to(message, "🎯 مهماتت تموم شده! برای خرید فشنگ بنویس: <code>دیو شاپ</code>")
        return
    weapon_damage = random.randint(*weapon_stats["damage"])

    # Apply the equipped skin bonus to weapon damage only.
    skin_report_line = ""
    with closing(db()) as conn:
        active_skin = conn.execute(
            "SELECT i.skin_key, i.edition_no FROM player_weapon_skin p "
            "JOIN weapon_skin_inventory i ON i.id=p.inventory_id "
            "WHERE p.user_id=? AND p.weapon_key=? AND i.user_id=?",
            (attacker.id, a["weapon"], attacker.id)
        ).fetchone()

    if active_skin:
        skin_spec = SKIN_CATALOG.get(active_skin["skin_key"])
        if skin_spec and skin_spec["weapon"] == a["weapon"]:
            weapon_damage = int(round(
                weapon_damage * (100 + skin_spec["bonus"]) / 100
            ))
            skin_edition = int(active_skin["edition_no"] or 0)
            skin_report_line = (
                f"🎨 اسکین فعال: <b>{escape(skin_spec['name'])}</b>\n"
                f"🏷️ نسخه: <b>#{skin_edition}</b> · "
                f"افزایش قدرت: <b>+{skin_spec['bonus']}%</b>\n"
            )

    soldier_damage = 0
    with closing(db()) as conn:
        troop_rows = conn.execute("SELECT soldier_type FROM soldier_units WHERE user_id=?", (attacker.id,)).fetchall()
    for troop in troop_rows:
        troop_spec = SOLDIER_TYPES.get(troop['soldier_type'], SOLDIER_TYPES['infantry'])
        soldier_damage += random.randint(*troop_spec['damage'])
    raw_damage = weapon_damage + soldier_damage
    armor_name = str(t["armor"] or "خرقه کهنه")
    armor_percent = armor_reduction(armor_name)
    damage = max(1, round(raw_damage * (100 - armor_percent) / 100))
    reward = damage * SOULS_PER_DAMAGE
    loot_total = min(max(0, int(t["souls"])), max(0, damage * 5 * max(0, int(t["souls"])) // 10000))
    loot = loot_total * 30 // 100
    burned_loot = loot_total - loot
    new_hp = max(0, int(t["hp"]) - damage)
    death_time = now if new_hp <= 0 else 0
    with closing(db()) as conn:
        conn.execute(
            "UPDATE players SET last_shot=?, shots=shots+1, souls=souls+?, xp=xp+?, level_souls=level_souls+?, ammo=MAX(0, ammo-?) WHERE user_id=?",
            (now, reward + loot, damage, reward + loot, weapon_stats.get("ammo", 0), attacker.id)
        )
        conn.execute(
            "UPDATE players SET hp=?, death_time=?, souls=souls-? WHERE user_id=?",
            (new_hp, death_time, loot_total, target.id)
        )
        if new_hp <= 0:
            conn.execute("UPDATE players SET wins=wins+1 WHERE user_id=?", (attacker.id,))
        # Each 400 souls earned from attack rewards grants one level.
        progress = conn.execute("SELECT level_souls FROM players WHERE user_id=?", (attacker.id,)).fetchone()[0]
        gained_levels = int(progress) // LEVEL_SOULS
        if gained_levels:
            conn.execute("UPDATE players SET level=level+?, level_souls=level_souls-? WHERE user_id=?", (gained_levels, gained_levels * LEVEL_SOULS, attacker.id))
        quest_record_attack(conn, attacker.id, new_hp <= 0, now)
        conn.commit()
    target_max_hp = int(t["max_hp"])
    text = (
        game_header("گزارش نبرد قلمرو دیو", "نتیجه رویارویی")
        + f"👹 مهاجم: <b>{safe_name(a)}</b>\n"
        f"🎯 هدف: <b>{safe_name(t)}</b>\n"
        f"⚔️ سلاح مهاجم: <b>{escape(a['weapon'])}</b>\n"
        f"{skin_report_line}"
        f"💥 دمیج واردشده: <b>{damage}</b>\n"
        f"❤️ جان باقی‌مانده هدف: <b>{new_hp}/{target_max_hp}</b>\n"
        f"👻 مجموع روح به‌دست‌آمده: <b>+{fmt_num(reward + loot)} روح</b>\n"
        "━━━━━━━━━━━━━━━━━━"
    )
    if new_hp <= 0:
        text += "\n💀 هدف شکست خورد و تا ۵ دقیقه دیگر احیا می‌شود."
    if gained_levels:
        text += f"\n\n🎉 تبریک! {gained_levels} سطح ارتقا گرفتی. سطح فعلی: {a['level'] + gained_levels}"
    bot.reply_to(message, text)


def handle_animal_attack(message):
    if message.chat.type not in ("group", "supergroup"):
        return

    if not message.reply_to_message or not message.reply_to_message.from_user:
        bot.reply_to(message, "برای حملهٔ حیوان باید روی پیام بازیکن موردنظر ریپلای کنی.")
        return

    attacker = message.from_user
    target = message.reply_to_message.from_user

    if attacker.is_bot or target.is_bot:
        bot.reply_to(message, "ربات‌ها هدف حملهٔ حیوان نیستند.")
        return
    if attacker.id == target.id:
        bot.reply_to(message, "نمی‌توانی حیوانت را به جان خودت بیندازی!")
        return

    try:
        # Never create accounts during an animal attack.
        with closing(db()) as conn:
            a_exists = conn.execute(
                "SELECT user_id FROM players WHERE user_id=?", (attacker.id,)
            ).fetchone()
            t_exists = conn.execute(
                "SELECT user_id FROM players WHERE user_id=?", (target.id,)
            ).fetchone()

        if not a_exists:
            bot.reply_to(message, "ابتدا باید در قلمرو دیو ثبت‌نام کنی.")
            return
        if not t_exists:
            bot.reply_to(message, "این بازیکن هنوز در قلمرو دیو ثبت‌نام نکرده است.")
            return

        # Apply the game's normal automatic revival rules before combat.
        a = refresh_player(attacker.id)
        t = refresh_player(target.id)

        with closing(db()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            now = time.time()

            a = conn.execute(
                "SELECT * FROM players WHERE user_id=?", (attacker.id,)
            ).fetchone()
            t = conn.execute(
                "SELECT * FROM players WHERE user_id=?", (target.id,)
            ).fetchone()

            if not a or not t:
                conn.rollback()
                bot.reply_to(message, "اطلاعات یکی از بازیکنان پیدا نشد.")
                return

            phrase_row = conn.execute(
                "SELECT active_phrase FROM animal_attack_phrases WHERE user_id=?",
                (attacker.id,)
            ).fetchone()

            if not phrase_row or phrase_row["active_phrase"] != message.text.strip():
                conn.rollback()
                return

            own_animal = conn.execute(
                "SELECT species, level FROM player_animals WHERE user_id=?",
                (attacker.id,)
            ).fetchone()

            if not own_animal or own_animal["species"] not in ANIMAL_DATA:
                conn.rollback()
                bot.reply_to(message, "برای حمله باید حیوان فعال داشته باشی.")
                return

            if a["hp"] <= 0 or a["death_time"]:
                remaining = max(
                    0, REVIVE_SECONDS - int(now - float(a["death_time"] or now))
                )
                conn.rollback()
                bot.reply_to(message, f"💀 هنوز در دوران مرگ هستی؛ {remaining} ثانیه تا احیا.")
                return

            if t["hp"] <= 0 or t["death_time"]:
                conn.rollback()
                bot.reply_to(message, "💀 این بازیکن هنوز در دوران احیاست.")
                return

            defender_animal = conn.execute(
                "SELECT species, level FROM player_animals WHERE user_id=?",
                (target.id,)
            ).fetchone()

            base_damage = animal_damage(own_animal["species"])
            theft_percent = animal_theft_percent(own_animal["species"])
            target_max_hp = int(t["max_hp"])

            animal_defense_percent = 0
            if defender_animal and defender_animal["species"] in ANIMAL_DATA:
                animal_defense_percent = animal_defense(
                    defender_animal["species"], int(defender_animal["level"])
                )

            damage = max(
                1, round(base_damage * (100 - animal_defense_percent) / 100)
            )
            mitigated = base_damage - damage

            wallet = max(0, int(t["souls"]))
            loot = min(wallet, wallet * theft_percent // 100)

            conn.execute(
                "INSERT OR IGNORE INTO animal_combat_state "
                "(user_id, attacks_left, cooldown_until) VALUES (?, 2, 0)",
                (attacker.id,)
            )
            state = conn.execute(
                "SELECT attacks_left, cooldown_until FROM animal_combat_state "
                "WHERE user_id=?",
                (attacker.id,)
            ).fetchone()

            cooldown_until = float(state["cooldown_until"] or 0)
            attacks_left = int(state["attacks_left"])

            if cooldown_until > now:
                remaining = int(cooldown_until - now)
                minutes, seconds = divmod(remaining, 60)
                conn.rollback()
                bot.reply_to(
                    message,
                    f"⏳ حیوانت خسته است؛ {minutes} دقیقه و {seconds} ثانیه تا حملهٔ بعدی."
                )
                return

            if attacks_left <= 0:
                attacks_left = ANIMAL_ATTACKS_PER_CYCLE

            new_hp = max(0, int(t["hp"]) - damage)
            death_time = now if new_hp <= 0 else 0

            updated = conn.execute(
                "UPDATE players SET hp=?, death_time=?, souls=souls-? "
                "WHERE user_id=? AND souls>=?",
                (new_hp, death_time, loot, target.id, loot)
            )
            if updated.rowcount != 1:
                conn.rollback()
                bot.reply_to(message, "نبرد انجام نشد؛ وضعیت کیف پول تغییر کرده است. دوباره تلاش کن.")
                return

            attacks_left -= 1
            next_cooldown = 0
            cooldown_text = ""

            if attacks_left <= 0:
                next_cooldown = now + ANIMAL_COOLDOWN_SECONDS
                cooldown_text = "\n⏳ هر دو حمله مصرف شد؛ حیوانت ۳۰ دقیقه استراحت می‌کند."
            else:
                cooldown_text = f"\n🎯 حملهٔ باقی‌مانده در این نوبت: {attacks_left}"

            conn.execute(
                "UPDATE animal_combat_state SET attacks_left=?, cooldown_until=? "
                "WHERE user_id=?",
                (attacks_left, next_cooldown, attacker.id)
            )
            conn.commit()

        animal_name = ANIMAL_DATA[own_animal["species"]][0]
        report = (
            game_header("نبرد حیوانات قلمرو دیو", "رویارویی همراهان افسانه‌ای")
            + "⚔️ <b>طرفین نبرد</b>\n"
            f"👹 مهاجم: <b>{safe_name(a)}</b>\n"
            f"🐾 حیوان مهاجم: <b>{escape(animal_name)}</b>\n"
            f"🛡 مدافع: <b>{safe_name(t)}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "💥 <b>آسیب و دفاع</b>\n"
            f"🔥 قدرت پایه حیوان: <b>{base_damage}</b>\n"
            f"🛡 دفاع حیوان مدافع: <b>{animal_defense_percent}٪</b>\n"
            f"📉 آسیب مهارشده: <b>{mitigated}</b>\n"
            f"💢 آسیب نهایی: <b>{damage}</b>\n"
            f"💚 جان باقی‌مانده: <b>{new_hp}/{target_max_hp}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "🎁 <b>غنیمت نبرد</b>\n"
            f"💰 سرقت کیف پول: <b>{fmt_num(loot)} روح ({theft_percent}٪)</b>\n"
            "━━━━━━━━━━━━━━━━━━"
            f"{cooldown_text}"
        )

        if new_hp <= 0:
            report += "\n💀 مدافع شکست خورد و وارد دوران احیا شد."

        bot.reply_to(message, report)

    except Exception:
        log.exception("Animal group attack failed")
        bot.reply_to(message, "⚠️ هنگام اجرای حملهٔ حیوان خطایی رخ داد؛ دوباره تلاش کن.")


def show_admin_gem_bank(chat_id, user_id):
    if user_id != OWNER_ADMIN_ID and not is_gem_seller(user_id):
        return

    kb = types.InlineKeyboardMarkup(row_width=2)

    if user_id == OWNER_ADMIN_ID:
        with closing(db()) as conn:
            rows = conn.execute(
                "SELECT admin_id, balance, total_received, total_sold "
                "FROM admin_gem_wallets ORDER BY admin_id"
            ).fetchall()

        lines = [
            game_header("مدیریت بانک جم", "پنل مالک و مدیریت اعتبار فروشندگان").rstrip(),
        ]
        for row in rows:
            if row["admin_id"] == OWNER_ADMIN_ID:
                continue
            lines.append(
                f"🛡 فروشنده <code>{row['admin_id']}</code>\n"
                f"💎 اعتبار: <b>{fmt_num(row['balance'])}</b> | "
                f"فروش کل: <b>{fmt_num(row['total_sold'])}</b>"
            )
        if len(lines) == 2:
            lines.append("هنوز برای فروشنده‌ای اعتباری ثبت نشده است.")
        kb.row(types.InlineKeyboardButton(
            "➕ تخصیص اعتبار", callback_data="gem_bank:credit"
        ))
        kb.row(types.InlineKeyboardButton(
            "📊 گزارش کامل", callback_data="gem_bank:overview"
        ))
        kb.row(types.InlineKeyboardButton(
            "➖ کاهش اعتبار فروشنده", callback_data="gem_bank:debit"
        ))
    else:
        with closing(db()) as conn:
            row = conn.execute(
                "SELECT balance, total_received, total_sold "
                "FROM admin_gem_wallets WHERE admin_id=?",
                (user_id,)
            ).fetchone()

        balance = int(row["balance"]) if row else 0
        received = int(row["total_received"]) if row else 0
        sold = int(row["total_sold"]) if row else 0
        lines = [
            game_header("پنل فروش جم", "مدیریت اعتبار و سوابق فروش").rstrip(),
            f"💰 اعتبار باقی‌مانده: <b>{fmt_num(balance)}</b> جم",
            f"📥 مجموع اعتبار دریافتی: <b>{fmt_num(received)}</b> جم",
            f"📤 مجموع فروش: <b>{fmt_num(sold)}</b> جم",
        ]
        kb.row(types.InlineKeyboardButton(
            "💎 فروش جم به بازیکن", callback_data="gem_bank:sell"
        ))
        kb.row(types.InlineKeyboardButton(
            "📜 سوابق فروش", callback_data="gem_bank:history"
        ))

    bot.send_message(
        chat_id, "\n".join(lines),
        parse_mode="HTML", reply_markup=kb
    )



FEATURE_MENU_DATA = {
    "hunter": ("دیو شکارچی", "🎯 شکارچی جایزه‌بگیر", "هدف‌های روزانه را دنبال کن.", "هدف روزانه را بررسی کن و برای تکمیل آن آماده شو."),
    "tournament": ("دیو تورنمنت", "⚔️ تورنمنت هفتگی PvP", "در رقابت هفتگی با بازیکنان دیگر مبارزه کن.", "برای رتبه‌های برتر رقابت کن."),

    "quests": ("دیو مأموریت", "📜 مأموریت‌های روزانه", "مأموریت‌های روزانه و زنجیره‌ای را انجام بده.", "مأموریت‌ها را تکمیل کن و مراحل زنجیره‌ای را پیش ببر."),
    "achievements": ("دیو دستاورد", "🏆 دستاوردها و عنوان‌ها", "موفقیت‌هایت را ثبت کن و عنوان بگیر.", "دستاوردها را کامل کن و عنوان‌های ویژه به دست بیاور.")
}




def world_boss_current(conn, group_id):
    import time
    now = time.time()

    conn.execute("""CREATE TABLE IF NOT EXISTS feature_world_boss_rooms (
        boss_id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER NOT NULL, boss_type TEXT NOT NULL,
        hp INTEGER NOT NULL, max_hp INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'alive',
        started_at REAL NOT NULL, ended_at REAL DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS feature_world_boss_room_damage (
        boss_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        damage INTEGER NOT NULL DEFAULT 0, attacks INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY(boss_id,user_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS feature_world_boss_payouts (
        boss_id INTEGER PRIMARY KEY, paid_at REAL NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS feature_world_boss_room_cooldowns (
        group_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        last_attack REAL NOT NULL DEFAULT 0,
        PRIMARY KEY(group_id,user_id))""")

    # هر باس پس از ۱۲ ساعت منقضی می‌شود؛ باس‌های قبلی با ظهور باس جدید حذف نمی‌شوند.
    conn.execute(
        """UPDATE feature_world_boss_rooms
           SET status='expired', ended_at=?
           WHERE group_id=? AND status='alive' AND started_at<=?""",
        (now, group_id, now - 12 * 3600)
    )

    b = conn.execute(
        "SELECT * FROM feature_world_boss_rooms WHERE group_id=? ORDER BY boss_id DESC LIMIT 1",
        (group_id,)
    ).fetchone()

    # هر ۸ ساعت یک باس تازه؛ باس قبلی تا مهلت ۱۲ ساعته‌اش باقی می‌ماند.
    if not b or now - float(b["started_at"]) >= 8 * 3600:
        kind, hp = random.choice([
            ("سایه‌خوار", 20000),
            ("فرمانروای دوزخ", 18000),
            ("خدای ویرانی", 15000)
        ])
        conn.execute(
            """INSERT INTO feature_world_boss_rooms
               (group_id,boss_type,hp,max_hp,status,started_at,ended_at)
               VALUES(?,?,?,?, 'alive',?,0)""",
            (group_id, kind, hp, hp, now)
        )

    return conn.execute(
        "SELECT * FROM feature_world_boss_rooms WHERE group_id=? ORDER BY boss_id DESC LIMIT 1",
        (group_id,)
    ).fetchone()

def world_boss_panel_text(group_id,show_rank=True,boss_id=None):
    if group_id is None:
        return "⚠️ باس جهانی فقط در گروه قابل مشاهده است."

    with closing(db()) as conn:
        if boss_id is None:
            b = world_boss_current(conn, group_id)
            conn.commit()
        else:
            b = conn.execute(
                "SELECT * FROM feature_world_boss_rooms WHERE boss_id=? AND group_id=?",
                (boss_id, group_id)
            ).fetchone()
            if not b:
                return "⚠️ اطلاعات این باس پیدا نشد."

        rows = conn.execute(
            """SELECT d.user_id,d.damage,p.first_name,p.username
            FROM feature_world_boss_room_damage d
            LEFT JOIN players p ON p.user_id=d.user_id
            WHERE d.boss_id=?
            ORDER BY d.damage DESC LIMIT 10""",
            (b["boss_id"],)
        ).fetchall()

    hp = max(0, int(b["hp"]))
    total = int(b["max_hp"])
    filled = max(0, min(10, round(10 * hp / max(1, total))))
    bar = "🟥" * filled + "⬛" * (10 - filled)
    percent = round(100 * hp / max(1, total))

    lines = [
        game_header("نبرد باس جهانی", "نبرد اختصاصی این گروه"),
        f"👹 <b>باس: {escape(str(b['boss_type']))}</b>",
        "",
        "❤️ <b>قدرت و سلامتی باس</b>",
        f"<b>{fmt_num(hp)}</b> از <b>{fmt_num(total)}</b>",
        f"📊 سلامتی باقی‌مانده: <b>{percent}٪</b>",
        bar,
        ""
    ]

    if b["status"] == "alive":
        left = max(
            0, 8 * 3600 - int(time.time() - float(b["started_at"]))
        )
        lines.append("🟢 <b>وضعیت: باس زنده است</b>")
        lines.append(
            f"⏳ باس بعدی تا {left // 3600} ساعت و "
            f"{(left % 3600) // 60} دقیقه"
        )
    elif b["status"] == "defeated":
        lines.append("🏆 <b>این باس شکست خورده است!</b>")
    else:
        lines.append("⌛ <b>مهلت این باس به پایان رسیده است.</b>")

    if show_rank:
        lines += [
            "",
            "━━━━━━━━━━━━━━━━━━━━",
            "🏆 <b>قهرمانان آسیب‌رسان همین گروه</b>",
            "━━━━━━━━━━━━━━━━━━━━"
        ]
        for i, r in enumerate(rows, 1):
            name = r["first_name"] or r["username"] or str(r["user_id"])
            lines.append(
                f"<b>{i}.</b> {escape(str(name)[:24])}"
                f"  ┃  ⚔️ <b>{fmt_num(r['damage'])}</b>"
            )

        if not rows:
            lines.append("هنوز هیچ حمله‌ای ثبت نشده است.")

    return "\n".join(lines)

def world_boss_attack(user, group_id, boss_id=None):
    if group_id is None: return False,"⚠️ فقط در گروه."
    my_reward=0
    reward_notice=[]
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if boss_id is None:
            b = world_boss_current(conn, group_id)
        else:
            b = conn.execute(
                "SELECT * FROM feature_world_boss_rooms WHERE boss_id=? AND group_id=?",
                (boss_id, group_id)
            ).fetchone()
        if not b:
            conn.rollback()
            return False, "💀 پیام مربوط به باس معتبر نیست."
        now=time.time()
        if b["status"]!="alive" or int(b["hp"])<=0:
            conn.rollback(); return False,"💀 باس این گروه فعال نیست."
        if now-float(b["started_at"])>=12*3600:
            conn.execute("UPDATE feature_world_boss_rooms SET status='expired',ended_at=? WHERE boss_id=?",(now,b["boss_id"]))
            conn.commit(); return False,"⌛ مهلت حمله تمام شده است."
        player=conn.execute("SELECT * FROM players WHERE user_id=?",(user.id,)).fetchone()
        if not player:
            conn.rollback(); return False,"ابتدا ثبت‌نام کن."
        if int(player["hp"])<=0 or player["death_time"]:
            conn.rollback(); return False,"💀 در دوران احیا نمی‌توانی حمله کنی."
        cd=conn.execute("SELECT last_attack FROM feature_world_boss_room_cooldowns WHERE group_id=? AND user_id=?",(group_id,user.id)).fetchone()
        wait=max(0,int(14-(now-float(cd["last_attack"] if cd else 0))+0.999))
        if wait: conn.rollback(); return False,f"⏳ {wait} ثانیه صبر کن."
        stats=WEAPONS.get(player["weapon"],WEAPONS["خنجر زنگ‌زده"])
        ammo=int(stats.get("ammo",0) or 0)
        if ammo and int(player["ammo"])<ammo:
            conn.rollback(); return False,"🎯 مهمات کافی نداری."
        wd=random.randint(*stats["damage"])
        skin=conn.execute("SELECT i.skin_key FROM player_weapon_skin p JOIN weapon_skin_inventory i ON i.id=p.inventory_id WHERE p.user_id=? AND p.weapon_key=? AND i.user_id=?",(user.id,player["weapon"],user.id)).fetchone()
        if skin:
            spec=SKIN_CATALOG.get(skin["skin_key"])
            if spec and spec["weapon"]==player["weapon"]: wd=int(round(wd*(100+spec["bonus"])/100))
        sd=0
        for t in conn.execute("SELECT soldier_type FROM soldier_units WHERE user_id=?",(user.id,)).fetchall():
            spec=SOLDIER_TYPES.get(t["soldier_type"],SOLDIER_TYPES["infantry"])
            sd+=random.randint(*spec["damage"])
        damage=min(20000,max(1,wd+sd),int(b["hp"]))
        remain=int(b["hp"])-damage
        status="defeated" if remain==0 else "alive"
        conn.execute("UPDATE feature_world_boss_rooms SET hp=?,status=?,ended_at=? WHERE boss_id=?",(remain,status,now if remain==0 else 0,b["boss_id"]))
        conn.execute("""INSERT INTO feature_world_boss_room_damage(boss_id,user_id,damage,attacks) VALUES(?,?,?,1)
            ON CONFLICT(boss_id,user_id) DO UPDATE SET damage=damage+excluded.damage,attacks=attacks+1""",(b["boss_id"],user.id,damage))
        conn.execute("""INSERT INTO feature_world_boss_room_cooldowns(group_id,user_id,last_attack) VALUES(?,?,?)
            ON CONFLICT(group_id,user_id) DO UPDATE SET last_attack=excluded.last_attack""",(group_id,user.id,now))
        if remain==0:
            pools={"سایه‌خوار": 50000, "فرمانروای دوزخ": 40000, "خدای ویرانی": 30000}
            marker=conn.execute(
                "INSERT OR IGNORE INTO feature_world_boss_payouts(boss_id,paid_at) VALUES(?,?)",
                (b["boss_id"],now)
            )
            if marker.rowcount==1:
                contributors=conn.execute(
                    "SELECT d.user_id,d.damage,p.first_name,p.username FROM feature_world_boss_room_damage d LEFT JOIN players p ON p.user_id=d.user_id WHERE d.boss_id=? ORDER BY d.user_id",
                    (b["boss_id"],)
                ).fetchall()
                total_damage=sum(int(r["damage"]) for r in contributors)
                pool=pools.get(b["boss_type"],0)
                if total_damage>0 and pool>0:
                    shares=[]
                    distributed=0
                    for r in contributors:
                        share=pool*int(r["damage"])//total_damage
                        shares.append([int(r["user_id"]),share])
                        distributed+=share
                    for i in range(pool-distributed):
                        shares[i % len(shares)][1]+=1
                    for r,(uid,share) in zip(contributors,shares):
                        if share:
                            conn.execute("UPDATE players SET souls=souls+? WHERE user_id=?",(share,uid))
                        if uid==user.id:
                            my_reward=share
                        player_name=(r["first_name"] or r["username"] or str(uid))
                        reward_notice.append((player_name,share,int(r["damage"])))
        conn.execute("UPDATE players SET ammo=MAX(0,ammo-?) WHERE user_id=?",(ammo,user.id))
        conn.commit()
    if remain==0 and reward_notice:
        notice="🏆 تقسیم جایزه باس بین تمام مهاجمان:\n"
        notice+="\n".join(f"👤 {escape(str(name))}: 👻 {share:,} روح" for name,share,_ in reward_notice)
        try:
            bot.send_message(group_id,notice,parse_mode="HTML")
        except Exception:
            log.exception("World boss reward announcement failed")
    msg=f"⚔️ <b>آسیب سلاح:</b> {wd}\n🪖 <b>آسیب سربازان:</b> {sd}\n💥 <b>مجموع:</b> {fmt_num(damage)}\n❤️ <b>جان باقی‌مانده:</b> {fmt_num(remain)}"
    if remain==0: msg+=f"\n🏆 باس این گروه شکست خورد!\n👻 سهم روح تو: {my_reward:,}"
    return True,msg


def hunter_current(conn):
    day = time.strftime("%Y-%m-%d", time.localtime())
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_hunter_monsters (
            day_key TEXT PRIMARY KEY,
            monster_name TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            hp INTEGER NOT NULL,
            max_hp INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'alive',
            created_at REAL NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_hunter_damage (
            day_key TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            damage INTEGER NOT NULL DEFAULT 0,
            attacks INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(day_key, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_hunter_cooldowns (
            user_id INTEGER PRIMARY KEY,
            last_attack REAL NOT NULL DEFAULT 0
        )
    """)
    monster = conn.execute(
        "SELECT * FROM feature_hunter_monsters WHERE day_key=?", (day,)
    ).fetchone()
    if not monster:
        name, difficulty, hp = random.choice([
            ("گرگ سایه", "آسان", 10000),
            ("غول سنگی", "متوسط", 25000),
            ("اژدهای تباهی", "سخت", 50000)
        ])
        conn.execute("""
            INSERT INTO feature_hunter_monsters
            (day_key, monster_name, difficulty, hp, max_hp, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'alive', ?)
        """, (day, name, difficulty, hp, hp, time.time()))
        monster = conn.execute(
            "SELECT * FROM feature_hunter_monsters WHERE day_key=?", (day,)
        ).fetchone()
    return monster


def hunter_panel_text(show_rank=False):
    with closing(db()) as conn:
        monster = hunter_current(conn)
        conn.commit()
        hp = max(0, int(monster["hp"]))
        maximum = int(monster["max_hp"])
        filled = max(0, min(10, round(10 * hp / max(1, maximum))))
        lines = [
            "🎯 <b>شکارچی جایزه‌بگیر</b>",
            "━━━━━━━━━━━━━━━━━━",
            f"👹 هیولای امروز: <b>{escape(monster['monster_name'])}</b>",
            f"⚔️ درجه سختی: <b>{monster['difficulty']}</b>",
            f"❤️ سلامتی: <b>{fmt_num(hp)} / {fmt_num(maximum)}</b>",
            "🟥" * filled + "⬛" * (10 - filled)
        ]
        if monster["status"] == "defeated":
            lines.append("🏆 این هیولا امروز شکست خورده است.")
        else:
            lines.append("⚔️ هیولا زنده است؛ برای ثبت آسیب حمله کن.")
        if show_rank:
            rows = conn.execute("""
                SELECT d.user_id, d.damage, d.attacks,
                       p.first_name, p.username
                FROM feature_hunter_damage d
                LEFT JOIN players p ON p.user_id=d.user_id
                WHERE d.day_key=?
                ORDER BY d.damage DESC LIMIT 10
            """, (monster["day_key"],)).fetchall()
            lines += ["", "🏆 <b>رتبه‌بندی شکار امروز</b>"]
            for i, row in enumerate(rows, 1):
                name = row["first_name"] or row["username"] or str(row["user_id"])
                lines.append(
                    f"{i}. {escape(str(name)[:24])} — "
                    f"<b>{fmt_num(row['damage'])}</b> آسیب"
                )
            if not rows:
                lines.append("هنوز آسیبی ثبت نشده است.")
        return "\n".join(lines)


def hunter_attack(user):
    now = time.time()

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        monster = hunter_current(conn)
        if monster["status"] != "alive" or int(monster["hp"]) <= 0:
            conn.rollback()
            return False, "🏆 هیولای امروز قبلاً شکست خورده است."

        player = conn.execute(
            "SELECT * FROM players WHERE user_id=?", (user.id,)
        ).fetchone()
        if not player:
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        if int(player["hp"]) <= 0 or player["death_time"]:
            conn.rollback()
            return False, "💀 در دوران احیا نمی‌توانی شکار کنی."

        cooldown = conn.execute(
            "SELECT last_attack FROM feature_hunter_cooldowns WHERE user_id=?",
            (user.id,)
        ).fetchone()
        wait = max(
            0,
            int(ATTACK_COOLDOWN - (
                now - float(cooldown["last_attack"] if cooldown else 0)
            ) + 0.999)
        )
        if wait:
            conn.rollback()
            return False, f"⏳ برای شکار بعدی {wait} ثانیه صبر کن."

        weapon = player["weapon"]
        stats = WEAPONS.get(weapon, WEAPONS["خنجر زنگ‌زده"])
        weapon_damage = random.randint(*stats["damage"])

        skin = conn.execute("""
            SELECT i.skin_key
            FROM player_weapon_skin p
            JOIN weapon_skin_inventory i ON i.id=p.inventory_id
            WHERE p.user_id=? AND p.weapon_key=? AND i.user_id=?
        """, (user.id, weapon, user.id)).fetchone()
        if skin:
            skin_spec = SKIN_CATALOG.get(skin["skin_key"])
            if skin_spec and skin_spec["weapon"] == weapon:
                weapon_damage = int(round(
                    weapon_damage * (100 + skin_spec["bonus"]) / 100
                ))

        soldier_damage = 0
        troops = conn.execute(
            "SELECT soldier_type FROM soldier_units WHERE user_id=?",
            (user.id,)
        ).fetchall()
        for troop in troops:
            troop_spec = SOLDIER_TYPES.get(
                troop["soldier_type"], SOLDIER_TYPES["infantry"]
            )
            soldier_damage += random.randint(*troop_spec["damage"])

        damage = max(1, weapon_damage + soldier_damage)
        damage = min(damage, int(monster["hp"]))
        remaining = int(monster["hp"]) - damage
        status = "defeated" if remaining == 0 else "alive"

        conn.execute("""
            UPDATE feature_hunter_monsters
            SET hp=?, status=?
            WHERE day_key=?
        """, (remaining, status, monster["day_key"]))

        conn.execute("""
            INSERT INTO feature_hunter_damage
            (day_key, user_id, damage, attacks)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(day_key, user_id) DO UPDATE SET
                damage=damage+excluded.damage,
                attacks=attacks+1
        """, (monster["day_key"], user.id, damage))

        conn.execute("""
            INSERT INTO feature_hunter_cooldowns(user_id, last_attack)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET last_attack=excluded.last_attack
        """, (user.id, now))
        conn.commit()

    result = (
        f"🎯 <b>شکار ثبت شد!</b>\n"
        f"⚔️ آسیب سلاح: <b>{fmt_num(weapon_damage)}</b>\n"
        f"🪖 آسیب سربازان: <b>{fmt_num(soldier_damage)}</b>\n"
        f"💥 مجموع آسیب: <b>{fmt_num(damage)}</b>\n"
        f"❤️ سلامتی باقی‌مانده هیولا: <b>{fmt_num(remaining)}</b>"
    )
    if remaining == 0:
        result += "\n🏆 <b>هیولای امروز شکست خورد!</b>"
    return True, result



def dungeon_ensure_schema(conn):
    columns = {
        row["name"] for row in conn.execute(
            "PRAGMA table_info(feature_dungeons)"
        ).fetchall()
    }
    additions = {
        "group_id": "INTEGER NOT NULL DEFAULT 0",
        "wave_hp": "INTEGER NOT NULL DEFAULT 0",
        "wave_max_hp": "INTEGER NOT NULL DEFAULT 0",
    }
    for name, definition in additions.items():
        if name not in columns:
            conn.execute(
                f"ALTER TABLE feature_dungeons ADD COLUMN {name} {definition}"
            )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_dungeon_cooldowns (
            dungeon_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            last_attack REAL NOT NULL DEFAULT 0,
            PRIMARY KEY(dungeon_id, user_id)
        )
    """)


def dungeon_active(conn, group_id):
    return conn.execute("""
        SELECT * FROM feature_dungeons
        WHERE group_id=? AND status IN ('recruiting','running')
        ORDER BY id DESC LIMIT 1
    """, (group_id,)).fetchone()


def dungeon_panel_text(group_id, show_rank=False):
    with closing(db()) as conn:
        dungeon_ensure_schema(conn)
        room = dungeon_active(conn, group_id)
        if not room:
            conn.commit()
            return (
                "🏰 <b>سیاه‌چال گروهی</b>\n"
                "━━━━━━━━━━━━━━━━━━\n"
                "هنوز سیاه‌چال فعالی در این گروه ساخته نشده است.\n"
                "برای آغاز ماجراجویی، دکمهٔ ساخت سیاه‌چال را بزن."
            )

        members = conn.execute("""
            SELECT m.user_id, m.damage, p.first_name, p.username
            FROM feature_dungeon_members m
            LEFT JOIN players p ON p.user_id=m.user_id
            WHERE m.dungeon_id=?
            ORDER BY m.damage DESC, m.user_id
        """, (room["id"],)).fetchall()

        status = "در حال عضوگیری" if room["status"] == "recruiting" else "در حال نبرد"
        lines = [
            "🏰 <b>سیاه‌چال گروهی</b>",
            "━━━━━━━━━━━━━━━━━━",
            f"🆔 سیاه‌چال: <b>#{room['id']}</b>",
            f"📌 وضعیت: <b>{status}</b>",
            f"👥 اعضا: <b>{len(members)} / 5</b>",
        ]

        if room["status"] == "running":
            hp = max(0, int(room["wave_hp"]))
            maximum = max(1, int(room["wave_max_hp"]))
            filled = max(0, min(10, round(10 * hp / maximum)))
            lines += [
                f"🌊 موج: <b>{room['wave']} از ۳</b>",
                f"👹 جان دشمن: <b>{fmt_num(hp)} / {fmt_num(maximum)}</b>",
                "🟥" * filled + "⬛" * (10 - filled),
            ]

        lines += ["", "👥 <b>اعضای گروه</b>"]
        if members:
            for i, member in enumerate(members, 1):
                name = member["first_name"] or member["username"] or str(member["user_id"])
                lines.append(
                    f"{i}. {escape(str(name)[:24])} — "
                    f"{fmt_num(member['damage'])} آسیب"
                )
        else:
            lines.append("هنوز عضوی ثبت نشده است.")

        if show_rank:
            lines += ["", "🏆 <b>رتبه‌بندی آسیب اعضا</b>"]
            if not members:
                lines.append("هنوز آسیبی ثبت نشده است.")

        conn.commit()
        return "\n".join(lines)


def dungeon_create(user, group_id):
    if group_id == 0:
        return False, "این قابلیت فقط در گروه فعال است."
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (user.id,)).fetchone():
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        dungeon_ensure_schema(conn)
        active = dungeon_active(conn, group_id)
        if active:
            conn.rollback()
            return False, "در این گروه یک سیاه‌چال فعال وجود دارد."
        cur = conn.execute("""
            INSERT INTO feature_dungeons
            (leader_id, status, wave, created_at, ended_at,
             group_id, wave_hp, wave_max_hp)
            VALUES (?, 'recruiting', 0, ?, 0, ?, 0, 0)
        """, (user.id, time.time(), group_id))
        dungeon_id = cur.lastrowid
        conn.execute("""
            INSERT INTO feature_dungeon_members(dungeon_id,user_id,damage,status)
            VALUES (?, ?, 0, 'joined')
        """, (dungeon_id, user.id))
        conn.commit()
    return True, "🏰 سیاه‌چال ساخته شد! اعضای گروه می‌توانند با دکمهٔ پیوستن وارد شوند."


def dungeon_join(user, group_id):
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (user.id,)).fetchone():
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        dungeon_ensure_schema(conn)
        room = dungeon_active(conn, group_id)
        if not room or room["status"] != "recruiting":
            conn.rollback()
            return False, "سیاه‌چالی برای عضوگیری وجود ندارد."
        existing = conn.execute("""
            SELECT 1 FROM feature_dungeon_members
            WHERE dungeon_id=? AND user_id=?
        """, (room["id"], user.id)).fetchone()
        if existing:
            conn.rollback()
            return False, "تو از قبل عضو این سیاه‌چال هستی."
        count = conn.execute("""
            SELECT COUNT(*) FROM feature_dungeon_members WHERE dungeon_id=?
        """, (room["id"],)).fetchone()[0]
        if count >= 5:
            conn.rollback()
            return False, "ظرفیت سیاه‌چال تکمیل است؛ حداکثر ۵ نفر."
        conn.execute("""
            INSERT INTO feature_dungeon_members(dungeon_id,user_id,damage,status)
            VALUES (?, ?, 0, 'joined')
        """, (room["id"], user.id))
        conn.commit()
    return True, "✅ به سیاه‌چال پیوستی."


def dungeon_start(user, group_id):
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        dungeon_ensure_schema(conn)
        room = dungeon_active(conn, group_id)
        if not room or room["status"] != "recruiting":
            conn.rollback()
            return False, "سیاه‌چال آمادهٔ شروع نیست."
        if int(room["leader_id"]) != user.id:
            conn.rollback()
            return False, "فقط رهبر سیاه‌چال می‌تواند نبرد را شروع کند."
        count = conn.execute("""
            SELECT COUNT(*) FROM feature_dungeon_members WHERE dungeon_id=?
        """, (room["id"],)).fetchone()[0]
        if count < 2:
            conn.rollback()
            return False, "برای شروع نبرد حداقل ۲ بازیکن لازم است."
        conn.execute("""
            UPDATE feature_dungeons
            SET status='running', wave=1, wave_hp=12000, wave_max_hp=12000
            WHERE id=?
        """, (room["id"],))
        conn.commit()
    return True, "⚔️ نبرد سیاه‌چال آغاز شد! موج اول ظاهر شد."


def dungeon_attack(user, group_id):
    now = time.time()
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        dungeon_ensure_schema(conn)
        room = dungeon_active(conn, group_id)
        if not room or room["status"] != "running":
            conn.rollback()
            return False, "در این گروه نبرد فعالی وجود ندارد."
        member = conn.execute("""
            SELECT 1 FROM feature_dungeon_members
            WHERE dungeon_id=? AND user_id=?
        """, (room["id"], user.id)).fetchone()
        if not member:
            conn.rollback()
            return False, "ابتدا باید عضو این سیاه‌چال شوی."

        player = conn.execute(
            "SELECT * FROM players WHERE user_id=?", (user.id,)
        ).fetchone()
        if not player:
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        if int(player["hp"]) <= 0 or player["death_time"]:
            conn.rollback()
            return False, "💀 در دوران احیا نمی‌توانی حمله کنی."

        cooldown = conn.execute("""
            SELECT last_attack FROM feature_dungeon_cooldowns
            WHERE dungeon_id=? AND user_id=?
        """, (room["id"], user.id)).fetchone()
        wait = max(0, int(
            ATTACK_COOLDOWN -
            (now - float(cooldown["last_attack"] if cooldown else 0)) + 0.999
        ))
        if wait:
            conn.rollback()
            return False, f"⏳ برای حملهٔ بعدی {wait} ثانیه صبر کن."

        weapon = player["weapon"]
        stats = WEAPONS.get(weapon, WEAPONS["خنجر زنگ‌زده"])
        weapon_damage = random.randint(*stats["damage"])
        soldier_damage = 0
        troops = conn.execute(
            "SELECT soldier_type FROM soldier_units WHERE user_id=?",
            (user.id,)
        ).fetchall()
        for troop in troops:
            spec = SOLDIER_TYPES.get(
                troop["soldier_type"], SOLDIER_TYPES["infantry"]
            )
            soldier_damage += random.randint(*spec["damage"])

        damage = max(1, weapon_damage + soldier_damage)
        damage = min(damage, int(room["wave_hp"]))
        remaining = int(room["wave_hp"]) - damage
        wave = int(room["wave"])
        completed = False

        conn.execute("""
            UPDATE feature_dungeon_members
            SET damage=damage+?
            WHERE dungeon_id=? AND user_id=?
        """, (damage, room["id"], user.id))

        if remaining <= 0:
            if wave >= 3:
                conn.execute("""
                    UPDATE feature_dungeons
                    SET status='completed', wave_hp=0, ended_at=?
                    WHERE id=?
                """, (now, room["id"]))
                completed = True
            else:
                next_wave = wave + 1
                next_hp = {2: 18000, 3: 25000}[next_wave]
                conn.execute("""
                    UPDATE feature_dungeons
                    SET wave=?, wave_hp=?, wave_max_hp=?
                    WHERE id=?
                """, (next_wave, next_hp, next_hp, room["id"]))
        else:
            conn.execute("""
                UPDATE feature_dungeons SET wave_hp=? WHERE id=?
            """, (remaining, room["id"]))

        conn.execute("""
            INSERT INTO feature_dungeon_cooldowns(dungeon_id,user_id,last_attack)
            VALUES (?, ?, ?)
            ON CONFLICT(dungeon_id,user_id)
            DO UPDATE SET last_attack=excluded.last_attack
        """, (room["id"], user.id, now))
        conn.commit()

    result = (
        f"⚔️ آسیب سلاح: <b>{fmt_num(weapon_damage)}</b>\n"
        f"🪖 آسیب سربازان: <b>{fmt_num(soldier_damage)}</b>\n"
        f"💥 مجموع آسیب: <b>{fmt_num(damage)}</b>"
    )
    if remaining <= 0:
        result += (
            "\n🏆 هر سه موج شکست خوردند؛ سیاه‌چال با موفقیت تمام شد!"
            if completed else f"\n🌊 موج {wave} شکست خورد؛ موج بعدی آغاز شد!"
        )
    else:
        result += f"\n❤️ جان باقی‌مانده دشمن: <b>{fmt_num(remaining)}</b>"
    return True, result




RELIC_CATALOG = {
    "sun": ("🜂 سنگ خورشید", "معمولی", "سنگی با انرژی گرم و باستانی"),
    "moon": ("🌙 هلال ماه", "معمولی", "تکه‌ای از یک نشان ماه‌گون"),
    "rune": ("🔮 لوح رونیک", "کمیاب", "لوحی پوشیده از نشانه‌های جادویی"),
    "crown": ("👑 تاج فراموش‌شده", "کمیاب", "تاجی از پادشاهی گمشده"),
    "eye": ("👁 چشم ناظر", "حماسی", "چشمی که رازهای پنهان را می‌بیند"),
    "heart": ("❤️ قلب اژدها", "حماسی", "قلبی که هنوز نیروی آتش دارد"),
    "void": ("🌌 مهر خلأ", "افسانه‌ای", "مُهری از ژرفای جهان"),
    "divine": ("✨ هسته الوهیت", "افسانه‌ای", "اثری با نیرویی ناشناخته"),
}


def relic_ensure_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_relic_discoveries (
            user_id INTEGER NOT NULL,
            day_key TEXT NOT NULL,
            discovered_at REAL NOT NULL,
            PRIMARY KEY(user_id, day_key)
        )
    """)


def relic_panel_text(uid):
    import time
    with closing(db()) as conn:
        relic_ensure_schema(conn)
        rows = conn.execute(
            "SELECT relic_key, level FROM feature_relics WHERE user_id=? ORDER BY acquired_at",
            (uid,)
        ).fetchall()

    lines = [
        game_header("🏺 کلکسیون آثار باستانی").rstrip(),
        f"📚 آثار کشف‌شده: <b>{len(rows)}/{len(RELIC_CATALOG)}</b>",
        ""
    ]
    if not rows:
        lines.append("هنوز هیچ اثر باستانی کشف نکرده‌ای.")
    else:
        for row in rows:
            item = RELIC_CATALOG.get(row["relic_key"])
            if item:
                lines.append(
                    f"{item[0]} | {item[1]} | سطح <b>{row['level']}</b>"
                )
    lines += ["", "🔎 روزانه یک بار فرصت کشف اثر داری."]
    return "\n".join(lines)


def relic_discover(user):
    import random
    import time

    uid = user.id
    day_key = time.strftime("%Y-%m-%d")
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (uid,)).fetchone():
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        relic_ensure_schema(conn)

        used = conn.execute(
            "SELECT 1 FROM feature_relic_discoveries WHERE user_id=? AND day_key=?",
            (uid, day_key)
        ).fetchone()
        if used:
            conn.rollback()
            return False, "⏳ فرصت کشف امروزت را استفاده کرده‌ای."

        owned = {
            row["relic_key"] for row in conn.execute(
                "SELECT relic_key FROM feature_relics WHERE user_id=?",
                (uid,)
            ).fetchall()
        }
        available = [key for key in RELIC_CATALOG if key not in owned]
        if not available:
            conn.rollback()
            return False, "🏆 کلکسیون آثار باستانی‌ات کامل شده است!"

        key = random.choice(available)
        conn.execute(
            "INSERT INTO feature_relic_discoveries(user_id,day_key,discovered_at) VALUES(?,?,?)",
            (uid, day_key, time.time())
        )
        conn.execute(
            "INSERT INTO feature_relics(user_id,relic_key,level,acquired_at) VALUES(?,?,1,?)",
            (uid, key, time.time())
        )
        conn.commit()

    name, rarity, description = RELIC_CATALOG[key]
    return True, (
        f"🎉 اثر تازه کشف شد!\n\n{name}\n"
        f"💎 کمیابی: {rarity}\n"
        f"📜 {description}\n"
        "⭐ سطح اولیه: ۱"
    )


def relic_upgrade(user):
    uid = user.id
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (uid,)).fetchone():
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        row = conn.execute(
            "SELECT relic_key, level FROM feature_relics "
            "WHERE user_id=? ORDER BY level ASC, acquired_at ASC LIMIT 1",
            (uid,)
        ).fetchone()
        if not row:
            conn.rollback()
            return False, "ابتدا یک اثر باستانی کشف کن."

        if int(row["level"]) >= 40:
            conn.rollback()
            return False, "سطح تمام آثار تو به حداکثر ۴۰ رسیده است."

        conn.execute(
            "UPDATE feature_relics SET level=level+1 WHERE user_id=? AND relic_key=?",
            (uid, row["relic_key"])
        )
        conn.commit()

    item = RELIC_CATALOG.get(row["relic_key"])
    name = item[0] if item else row["relic_key"]
    return True, f"✨ {name} به سطح {int(row['level']) + 1} ارتقا یافت."




def tournament_ensure_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_tournament_matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tournament_id INTEGER NOT NULL,
            player1_id INTEGER NOT NULL,
            player2_id INTEGER NOT NULL,
            winner_id INTEGER NOT NULL,
            player1_hp INTEGER NOT NULL,
            player2_hp INTEGER NOT NULL,
            created_at REAL NOT NULL,
            UNIQUE(tournament_id, player1_id, player2_id)
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_tournament_matches_week
        ON feature_tournament_matches(tournament_id)
    """)


def tournament_current(conn):
    week_key = time.strftime("%G-W%V")
    now = time.time()

    conn.execute(
        """UPDATE feature_tournaments
           SET status='completed',
               ended_at=CASE WHEN ended_at=0 THEN ? ELSE ended_at END
           WHERE week_key<>? AND status<>'completed'""",
        (now, week_key)
    )

    conn.execute(
        """INSERT OR IGNORE INTO feature_tournaments
           (week_key, status, started_at)
           VALUES (?, 'registration', ?)""",
        (week_key, now)
    )

    return conn.execute(
        "SELECT * FROM feature_tournaments WHERE week_key=?",
        (week_key,)
    ).fetchone()

def tournament_register(user):
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (user.id,)).fetchone():
            conn.rollback()
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        tournament_ensure_schema(conn)
        tournament = tournament_current(conn)
        cur = conn.execute(
            """INSERT OR IGNORE INTO feature_tournament_entries
               (tournament_id, user_id)
               VALUES (?, ?)""",
            (tournament["id"], user.id)
        )
        conn.commit()
        if cur.rowcount:
            return True, "✅ با موفقیت در تورنمنت این هفته ثبت‌نام شدی."
        return True, "ℹ️ از قبل در تورنمنت این هفته ثبت‌نام کرده‌ای."


def tournament_player_stats(conn, user_id):
    player = conn.execute(
        "SELECT weapon, armor FROM players WHERE user_id=?",
        (user_id,)
    ).fetchone()
    if not player:
        return None

    weapon = str(player["weapon"] or "خنجر زنگ‌زده")
    weapon_spec = WEAPONS.get(weapon, WEAPONS["خنجر زنگ‌زده"])

    troops = conn.execute(
        "SELECT soldier_type FROM soldier_units WHERE user_id=?",
        (user_id,)
    ).fetchall()

    bonus = 0
    active_skin = conn.execute(
        """SELECT i.skin_key
           FROM player_weapon_skin p
           JOIN weapon_skin_inventory i ON i.id=p.inventory_id
           WHERE p.user_id=? AND p.weapon_key=? AND i.user_id=?""",
        (user_id, weapon, user_id)
    ).fetchone()

    if active_skin:
        skin_spec = SKIN_CATALOG.get(active_skin["skin_key"])
        if skin_spec and skin_spec["weapon"] == weapon:
            bonus = int(skin_spec["bonus"])

    return {
        "weapon_damage": weapon_spec["damage"],
        "skin_bonus": bonus,
        "armor": str(player["armor"] or "خرقه کهنه"),
        "troops": [
            SOLDIER_TYPES.get(
                troop["soldier_type"], SOLDIER_TYPES["infantry"]
            )["damage"]
            for troop in troops
        ]
    }


def tournament_simulate(conn, player1_id, player2_id):
    stats = {
        player1_id: tournament_player_stats(conn, player1_id),
        player2_id: tournament_player_stats(conn, player2_id)
    }
    if not stats[player1_id] or not stats[player2_id]:
        raise ValueError("اطلاعات یکی از بازیکنان پیدا نشد.")

    hp = {player1_id: 1000, player2_id: 1000}
    order = [player1_id, player2_id]
    random.shuffle(order)

    # نبرد کاملاً مجازی؛ حداکثر ۲۰ نوبت و بدون تغییر منابع واقعی.
    for turn in range(20):
        attacker = order[turn % 2]
        defender = player2_id if attacker == player1_id else player1_id
        spec = stats[attacker]

        weapon_damage = random.randint(*spec["weapon_damage"])
        if spec["skin_bonus"]:
            weapon_damage = int(round(
                weapon_damage * (100 + spec["skin_bonus"]) / 100
            ))

        soldier_damage = sum(
            random.randint(*damage_range)
            for damage_range in spec["troops"]
        )
        raw_damage = weapon_damage + soldier_damage
        defense = armor_reduction(stats[defender]["armor"])
        damage = max(1, round(raw_damage * (100 - defense) / 100))
        hp[defender] = max(0, hp[defender] - damage)

        if hp[defender] <= 0:
            break

    if hp[player1_id] == hp[player2_id]:
        winner = random.choice([player1_id, player2_id])
    else:
        winner = max(hp, key=hp.get)

    return winner, hp[player1_id], hp[player2_id]


def tournament_find_opponent(user):
    with closing(db()) as conn:
        tournament_ensure_schema(conn)
        conn.execute("BEGIN IMMEDIATE")
        tournament = tournament_current(conn)
        tid = tournament["id"]

        registered = conn.execute(
            """SELECT 1 FROM feature_tournament_entries
               WHERE tournament_id=? AND user_id=?""",
            (tid, user.id)
        ).fetchone()

        if not registered:
            conn.rollback()
            return False, "ابتدا با دکمهٔ ثبت‌نام وارد تورنمنت شو."

        candidates = conn.execute(
            """SELECT e.user_id
               FROM feature_tournament_entries e
               WHERE e.tournament_id=? AND e.user_id<>?
               AND NOT EXISTS (
                   SELECT 1 FROM feature_tournament_matches m
                   WHERE m.tournament_id=e.tournament_id
                   AND (
                       (m.player1_id=? AND m.player2_id=e.user_id)
                       OR
                       (m.player2_id=? AND m.player1_id=e.user_id)
                   )
               )""",
            (tid, user.id, user.id, user.id)
        ).fetchall()

        if not candidates:
            conn.rollback()
            return False, "فعلاً حریف ثبت‌نام‌شدهٔ جدیدی برایت باقی نمانده است."

        opponent_id = random.choice(candidates)["user_id"]

        try:
            winner, hp1, hp2 = tournament_simulate(
                conn, user.id, opponent_id
            )
        except ValueError as exc:
            conn.rollback()
            return False, str(exc)

        now = time.time()
        conn.execute(
            """INSERT INTO feature_tournament_matches
               (tournament_id, player1_id, player2_id, winner_id,
                player1_hp, player2_hp, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (tid, user.id, opponent_id, winner, hp1, hp2, now)
        )

        loser = opponent_id if winner == user.id else user.id
        conn.execute(
            """UPDATE feature_tournament_entries
               SET wins=wins+1, points=points+3
               WHERE tournament_id=? AND user_id=?""",
            (tid, winner)
        )
        conn.execute(
            """UPDATE feature_tournament_entries
               SET losses=losses+1
               WHERE tournament_id=? AND user_id=?""",
            (tid, loser)
        )
        conn.commit()

    with closing(db()) as conn:
        winner_row = conn.execute(
            "SELECT first_name FROM players WHERE user_id=?",
            (winner,)
        ).fetchone()
        opponent_row = conn.execute(
            "SELECT first_name FROM players WHERE user_id=?",
            (opponent_id,)
        ).fetchone()

    winner_name = escape(
        (winner_row["first_name"] if winner_row else "بازیکن")
    )
    opponent_name = escape(
        (opponent_row["first_name"] if opponent_row else "بازیکن")
    )

    if winner == user.id:
        result = f"🏆 پیروز شدی! حریف: <b>{opponent_name}</b>"
    else:
        result = f"⚔️ این مسابقه را باختی. حریف: <b>{opponent_name}</b>"

    return True, (
        f"{result}\n"
        f"❤️ جان مجازی تو: <b>{hp1}</b>\n"
        f"❤️ جان مجازی حریف: <b>{hp2}</b>\n"
        "⭐ امتیاز پیروزی: ۳"
    )


def tournament_panel_text(user_id, show_rank=False):
    with closing(db()) as conn:
        tournament_ensure_schema(conn)
        tournament = tournament_current(conn)
        tid = tournament["id"]

        count = conn.execute(
            """SELECT COUNT(*) AS n FROM feature_tournament_entries
               WHERE tournament_id=?""",
            (tid,)
        ).fetchone()["n"]

        mine = conn.execute(
            """SELECT wins, losses, points
               FROM feature_tournament_entries
               WHERE tournament_id=? AND user_id=?""",
            (tid, user_id)
        ).fetchone()

        lines = [
            "<b>⚔️ تورنمنت هفتگی PvP</b>",
            "━━━━━━━━━━━━━━",
            f"📅 هفته: <b>{escape(tournament['week_key'])}</b>",
            f"👥 شرکت‌کنندگان: <b>{count}</b>",
            (
                "✅ وضعیت تو: ثبت‌نام‌شده"
                if mine else "📝 وضعیت تو: هنوز ثبت‌نام نکرده‌ای"
            )
        ]

        if mine:
            lines.extend([
                f"🏆 برد: <b>{mine['wins']}</b>",
                f"💔 باخت: <b>{mine['losses']}</b>",
                f"⭐ امتیاز: <b>{mine['points']}</b>"
            ])

        if show_rank:
            rows = conn.execute(
                """SELECT p.first_name, e.wins, e.losses, e.points
                   FROM feature_tournament_entries e
                   JOIN players p ON p.user_id=e.user_id
                   WHERE e.tournament_id=?
                   ORDER BY e.points DESC, e.wins DESC, e.losses ASC
                   LIMIT 10""",
                (tid,)
            ).fetchall()
            lines.extend(["", "<b>🏆 رتبه‌بندی تورنمنت</b>"])
            if not rows:
                lines.append("هنوز بازیکنی ثبت‌نام نکرده است.")
            for index, row in enumerate(rows, 1):
                name = escape(row["first_name"] or "بازیکن")
                lines.append(
                    f"{index}. {name} — ⭐ {row['points']} "
                    f"· برد {row['wins']} · باخت {row['losses']}"
                )

        return "\n".join(lines)


CASTLE_ROOM_NAMES = {
    "hall": "تالار اصلی",
    "forge": "آهنگری",
    "library": "کتابخانه",
    "treasury": "خزانه",
    "garden": "باغ",
}


def castle_create(user):
    with closing(db()) as conn:
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (user.id,)).fetchone():
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        cur = conn.execute(
            """INSERT OR IGNORE INTO feature_castles
               (user_id, level, created_at) VALUES (?, 1, ?)""",
            (user.id, time.time())
        )
        if cur.rowcount:
            conn.executemany(
                """INSERT OR IGNORE INTO feature_castle_rooms
                   (user_id, room_key, level, upgraded_at)
                   VALUES (?, ?, 0, 0)""",
                [(user.id, key) for key in CASTLE_ROOM_NAMES]
            )
            conn.commit()
            return True, "🏯 قلعهٔ شخصی تو ساخته شد!"
        return True, "ℹ️ تو از قبل یک قلعهٔ شخصی داری."


def castle_panel_text(user_id):
    with closing(db()) as conn:
        castle = conn.execute(
            "SELECT level FROM feature_castles WHERE user_id=?",
            (user_id,)
        ).fetchone()

        if not castle:
            return (
                "<b>🏯 قلعهٔ شخصی</b>\n"
                "━━━━━━━━━━━━━━\n"
                "هنوز قلعه‌ای نساخته‌ای. از دکمهٔ ساخت قلعه شروع کن."
            )

        rooms = conn.execute(
            """SELECT room_key, level FROM feature_castle_rooms
               WHERE user_id=? ORDER BY room_key""",
            (user_id,)
        ).fetchall()

        lines = [
            "<b>🏯 قلعهٔ شخصی تو</b>",
            "━━━━━━━━━━━━━━",
            f"⭐ سطح قلعه: <b>{castle['level']}</b>",
            "🏗 <b>اتاق‌های قلعه</b>"
        ]

        for room in rooms:
            name = CASTLE_ROOM_NAMES.get(
                room["room_key"], room["room_key"]
            )
            level = int(room["level"])
            state = f"سطح {level}" if level > 0 else "هنوز ارتقا نیافته"
            lines.append(f"▫️ <b>{name}</b>: {state}")

        lines.extend([
            "",
            "🔒 ارتقای اتاق‌ها و تولید منابع در مرحلهٔ بعد فعال می‌شود."
        ])
        return "\n".join(lines)


WORLD_REGIONS = {
    "cursed_forest": ("🌲 جنگل نفرین‌شده", "جنگلی تاریک با درختان باستانی و رازهای پنهان."),
    "ash_desert": ("🏜 بیابان خاکستر", "سرزمینی سوزان پوشیده از خاکستر و ویرانه‌های کهن."),
    "frozen_land": ("❄️ سرزمین یخ‌زده", "دشت‌هایی یخی که سرمای جادویی بر آن‌ها فرمان می‌راند."),
    "fire_mountains": ("🌋 کوهستان آتش", "کوه‌هایی آتشفشانی با رودهای گدازه و غارهای داغ."),
    "shadow_realm": ("🌑 قلمرو سایه‌ها", "منطقه‌ای مرموز که نور در آن به‌سختی نفوذ می‌کند."),
}


def world_map_ensure(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_world_regions (
            region_key TEXT PRIMARY KEY,
            owner_id INTEGER DEFAULT 0,
            level INTEGER NOT NULL DEFAULT 1,
            updated_at REAL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_player_regions (
            user_id INTEGER NOT NULL,
            region_key TEXT NOT NULL,
            discovered_at REAL NOT NULL,
            PRIMARY KEY(user_id, region_key)
        )
    """)
    conn.executemany(
        """INSERT OR IGNORE INTO feature_world_regions
           (region_key, owner_id, level, updated_at)
           VALUES (?, 0, 1, 0)""",
        [(key,) for key in WORLD_REGIONS]
    )
    conn.commit()


def world_map_panel_text(user_id):
    with closing(db()) as conn:
        world_map_ensure(conn)
        rows = conn.execute(
            "SELECT region_key FROM feature_player_regions WHERE user_id=?",
            (user_id,)
        ).fetchall()
        discovered = {row["region_key"] for row in rows}

    lines = [
        "<b>🗺 نقشهٔ جهان قلمرو دیو</b>",
        "━━━━━━━━━━━━━━",
        f"🔎 مناطق کشف‌شده: <b>{len(discovered)}/{len(WORLD_REGIONS)}</b>",
        ""
    ]
    for key, (name, description) in WORLD_REGIONS.items():
        if key in discovered:
            lines.append(f"🟢 <b>{name}</b> — کشف‌شده")
        else:
            lines.append(f"🔒 <b>{name}</b> — ناشناخته")
        lines.append(description)
        lines.append("")
    lines.append("برای کشف یک منطقهٔ ناشناخته، دکمهٔ کشف را بزن.")
    return "\n".join(lines)


def world_map_discover(user_id):
    with closing(db()) as conn:
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (user_id,)).fetchone():
            return False, "ابتدا در قلمرو ثبت‌نام کن."
        world_map_ensure(conn)
        discovered = {
            row["region_key"] for row in conn.execute(
                "SELECT region_key FROM feature_player_regions WHERE user_id=?",
                (user_id,)
            ).fetchall()
        }
        next_region = next(
            ((key, data) for key, data in WORLD_REGIONS.items()
             if key not in discovered),
            None
        )
        if next_region is None:
            return False, "🏆 تمام مناطق جهان را کشف کرده‌ای!"
        key, (name, description) = next_region
        conn.execute(
            """INSERT OR IGNORE INTO feature_player_regions
               (user_id, region_key, discovered_at) VALUES (?, ?, ?)""",
            (user_id, key, time.time())
        )
        conn.commit()
        return True, f"✨ منطقهٔ جدید کشف شد: <b>{name}</b>\n{description}"


def quest_record_attack(conn, user_id, won, now):
    day_key = time.strftime("%Y%m%d", time.localtime(now))
    daily_key = "daily_attack_" + day_key

    conn.execute(
        """INSERT OR IGNORE INTO feature_quests
           (user_id, quest_key, progress, status, started_at, completed_at)
           VALUES (?, ?, 0, 'active', ?, 0)""",
        (user_id, daily_key, now)
    )
    conn.execute(
        """UPDATE feature_quests
           SET progress=MIN(5, progress+1),
               status=CASE WHEN progress+1>=5 THEN 'completed' ELSE 'active' END,
               completed_at=CASE WHEN progress+1>=5 THEN ? ELSE completed_at END
           WHERE user_id=? AND quest_key=? AND status='active'""",
        (now, user_id, daily_key)
    )

    if won:
        for stage, target in ((1, 1), (2, 2), (3, 3)):
            quest_key = f"chain_victory_{stage}"
            row = conn.execute(
                "SELECT status FROM feature_quests WHERE user_id=? AND quest_key=?",
                (user_id, quest_key)
            ).fetchone()

            if row and row["status"] == "completed":
                continue

            conn.execute(
                """INSERT OR IGNORE INTO feature_quests
                   (user_id, quest_key, progress, status, started_at, completed_at)
                   VALUES (?, ?, 0, 'active', ?, 0)""",
                (user_id, quest_key, now)
            )
            conn.execute(
                """UPDATE feature_quests
                   SET progress=MIN(?, progress+1),
                       status=CASE WHEN progress+1>=? THEN 'completed' ELSE 'active' END,
                       completed_at=CASE WHEN progress+1>=? THEN ? ELSE completed_at END
                   WHERE user_id=? AND quest_key=? AND status='active'""",
                (target, target, target, now, user_id, quest_key)
            )
            break


def quest_panel_text(user_id):
    with closing(db()) as check_conn:
        if not check_conn.execute("SELECT 1 FROM players WHERE user_id=?", (user_id,)).fetchone():
            return "ابتدا در قلمرو ثبت‌نام کن."
    now = time.time()
    day_key = time.strftime("%Y%m%d", time.localtime(now))
    daily_key = "daily_attack_" + day_key

    with closing(db()) as conn:
        conn.execute(
            """INSERT OR IGNORE INTO feature_quests
               (user_id, quest_key, progress, status, started_at, completed_at)
               VALUES (?, ?, 0, 'active', ?, 0)""",
            (user_id, daily_key, now)
        )
        conn.execute(
            """INSERT OR IGNORE INTO feature_quests
               (user_id, quest_key, progress, status, started_at, completed_at)
               VALUES (?, 'chain_victory_1', 0, 'active', ?, 0)""",
            (user_id, now)
        )
        conn.commit()

        daily = conn.execute(
            "SELECT progress, status FROM feature_quests WHERE user_id=? AND quest_key=?",
            (user_id, daily_key)
        ).fetchone()

        chain = None
        for stage, target in ((1, 1), (2, 2), (3, 3)):
            row = conn.execute(
                "SELECT progress, status FROM feature_quests WHERE user_id=? AND quest_key=?",
                (user_id, f"chain_victory_{stage}")
            ).fetchone()
            if row is None or row["status"] != "completed":
                chain = (stage, target, row["progress"] if row else 0)
                break

    daily_progress = min(5, int(daily["progress"] or 0))
    daily_status = "تکمیل‌شده" if daily["status"] == "completed" else "در حال انجام"

    lines = [
        "<b>📜 مأموریت‌های قلمرو دیو</b>",
        "━━━━━━━━━━━━━━",
        "<b>☀️ مأموریت روزانه</b>",
        f"⚔️ انجام حملهٔ موفق: <b>{daily_progress}/5</b>",
        f"وضعیت: <b>{daily_status}</b>",
        "",
        "<b>⛓ مأموریت زنجیره‌ای پیروزی</b>"
    ]

    if chain is None:
        lines.append("🏆 هر سه مرحلهٔ زنجیره تکمیل شده‌اند.")
    else:
        stage, target, progress = chain
        lines.append(f"مرحلهٔ <b>{stage}/3</b> — پیروزی: <b>{progress}/{target}</b>")
        lines.append("با پیروزی در نبردهای واقعی، مرحله را کامل کن.")

    lines.extend([
        "",
        "ℹ️ این نسخه فعلاً بدون پاداش اقتصادی است."
    ])
    return "\n".join(lines)



ACHIEVEMENT_CATALOG = {
    "first_attack": ("جنگجوی تازه‌کار", "اولین حمله", "shots", 1),
    "veteran": ("جنگجوی باتجربه", "۱۰۰ حمله", "shots", 100),
    "first_win": ("فاتح میدان", "اولین پیروزی", "wins", 1),
    "legend": ("افسانه نبرد", "۱۰۰ پیروزی", "wins", 100),
    "level_10": ("جنگجوی قدرتمند", "رسیدن به سطح ۱۰", "level", 10),
    "level_40": ("قهرمان قلمرو", "رسیدن به سطح ۴۰", "level", 40),
}


def achievement_ensure_schema(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feature_player_titles (
            user_id INTEGER PRIMARY KEY,
            achievement_key TEXT NOT NULL DEFAULT '',
            updated_at REAL NOT NULL DEFAULT 0
        )
    """)


def achievement_sync(user_id):
    with closing(db()) as conn:
        achievement_ensure_schema(conn)
        player = conn.execute(
            "SELECT shots, wins, level FROM players WHERE user_id=?",
            (user_id,)
        ).fetchone()
        if player is None:
            return []
        values = {
            "shots": int(player["shots"] or 0),
            "wins": int(player["wins"] or 0),
            "level": int(player["level"] or 1),
        }
        unlocked = []
        now = time.time()
        for key, item in ACHIEVEMENT_CATALOG.items():
            title, description, field, target = item
            progress = min(values[field], target)
            conn.execute("""
                INSERT INTO feature_achievements
                    (user_id, achievement_key, progress, unlocked_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, achievement_key) DO UPDATE SET
                    progress=MAX(feature_achievements.progress, excluded.progress),
                    unlocked_at=CASE
                        WHEN feature_achievements.unlocked_at=0
                             AND excluded.progress>=?
                        THEN ?
                        ELSE feature_achievements.unlocked_at
                    END
            """, (user_id, key, progress,
                  now if progress >= target else 0, target, now))
            row = conn.execute("""
                SELECT unlocked_at FROM feature_achievements
                WHERE user_id=? AND achievement_key=?
            """, (user_id, key)).fetchone()
            if row and float(row["unlocked_at"] or 0) > 0:
                unlocked.append(key)
        conn.commit()
        return unlocked


def achievement_title_text(user_id):
    with closing(db()) as conn:
        achievement_ensure_schema(conn)
        row = conn.execute(
            "SELECT achievement_key FROM feature_player_titles WHERE user_id=?",
            (user_id,)
        ).fetchone()
        if not row or not row["achievement_key"]:
            return ""
        item = ACHIEVEMENT_CATALOG.get(row["achievement_key"])
        if not item:
            return ""
        return item[0]


def achievements_panel_text(user_id):
    unlocked = achievement_sync(user_id)
    with closing(db()) as conn:
        row = conn.execute(
            "SELECT achievement_key FROM feature_player_titles WHERE user_id=?",
            (user_id,)
        ).fetchone()
        selected = row["achievement_key"] if row else ""
    lines = [
        "<b>🏆 دستاوردها و عنوان‌ها</b>",
        "━━━━━━━━━━━━━━━━━━",
        "با پیشرفت در بازی، عنوان‌های جدید آزاد می‌شوند.",
        ""
    ]
    for key, item in ACHIEVEMENT_CATALOG.items():
        title, description, field, target = item
        mark = "✅" if key in unlocked else "🔒"
        active = " 👑 عنوان فعال" if key == selected else ""
        lines.append(f"{mark} <b>{title}</b> — {description}{active}")
    lines.extend([
        "",
        "برای انتخاب عنوان، از دکمه‌های زیر استفاده کن.",
        "عنوان انتخابی در شناسنامهٔ جنگجو نمایش داده می‌شود."
    ])
    return "\n".join(lines)


def achievement_select_title(user_id, achievement_key):
    if achievement_key not in ACHIEVEMENT_CATALOG:
        return False, "عنوان معتبر نیست."
    unlocked = achievement_sync(user_id)
    if achievement_key not in unlocked:
        return False, "🔒 این عنوان هنوز آزاد نشده است."
    with closing(db()) as conn:
        achievement_ensure_schema(conn)
        conn.execute("""
            INSERT INTO feature_player_titles
                (user_id, achievement_key, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                achievement_key=excluded.achievement_key,
                updated_at=excluded.updated_at
        """, (user_id, achievement_key, time.time()))
        conn.commit()
    return True, "👑 عنوان جدید با موفقیت انتخاب شد."


def evolution_panel_text(user_id):
    with closing(db()) as conn:
        if not conn.execute("SELECT 1 FROM players WHERE user_id=?", (user_id,)).fetchone():
            return "ابتدا در قلمرو ثبت‌نام کن."
        row = conn.execute(
            "SELECT race_key, evolution_level FROM feature_evolution WHERE user_id=?",
            (user_id,)
        ).fetchone()
        if row is None:
            conn.execute(
                """INSERT OR IGNORE INTO feature_evolution
                   (user_id, race_key, evolution_level, updated_at)
                   VALUES (?, 'default', 0, ?)""",
                (user_id, time.time())
            )
            conn.commit()
            row = conn.execute(
                "SELECT race_key, evolution_level FROM feature_evolution WHERE user_id=?",
                (user_id,)
            ).fetchone()

    race = row["race_key"] or "default"
    level = int(row["evolution_level"] or 0)
    return "\n".join([
        "<b>🧬 تکامل نژاد</b>",
        "━━━━━━━━━━━━━━",
        f"🧬 نژاد ثبت‌شده: <b>{race}</b>",
        f"⭐ سطح تکامل: <b>{level}</b>",
        "",
        "🔒 مسیرهای اختصاصی نژاد پس از تعریف نژادهای بازی فعال می‌شوند.",
        "⚔️ قدرت‌ها و هزینه‌های تکامل هنوز فعال نشده‌اند.",
        "اطلاعات فعلی بازیکن بدون تغییر حفظ شده است."
    ])


def feature_menu_text(key, guide=False):
    item = FEATURE_MENU_DATA[key]
    header = game_header(item[1], item[0])

    if guide:
        return (
            header
            + "📖 <b>راهنمای این قابلیت</b>\n"
            + "━━━━━━━━━━━━━━━━━━━━\n"
            + f"{item[3]}\n\n"
            + "🚀 <b>از کجا شروع کنم؟</b>\n"
            + "وضعیت و اطلاعات این بخش را بررسی کن و سپس "
              "از دکمه‌های زیر برای ادامه استفاده کن.\n"
            + "━━━━━━━━━━━━━━━━━━━━"
        )

    return (
        header
        + f"✨ {item[2]}\n\n"
        + "💠 <b>روش کار</b>\n"
        + f"{item[3]}\n\n"
        + "━━━━━━━━━━━━━━━━━━━━\n"
        + "📚 برای مشاهده راهنمای کامل این قابلیت، "
          "دکمه راهنما را انتخاب کن."
    )

def feature_menu_keyboard(key, guide=False, user_id=None):
    kb = types.InlineKeyboardMarkup(row_width=1)

    if key == "tournament" and not guide:
        kb.add(types.InlineKeyboardButton(
            "📝 ثبت‌نام در تورنمنت",
            callback_data="feature:register:tournament"
        ))
        kb.add(types.InlineKeyboardButton(
            "⚔️ پیدا کردن حریف تصادفی",
            callback_data="feature:match:tournament"
        ))
        kb.add(types.InlineKeyboardButton(
            "🏆 رتبه‌بندی تورنمنت",
            callback_data="feature:rank:tournament"
        ))

    if key == "hunter" and not guide:
        kb.add(types.InlineKeyboardButton(
            "⚔️ حمله به هیولای امروز", callback_data="feature:attack:hunter"
        ))
        kb.add(types.InlineKeyboardButton(
            "🏆 رتبه‌بندی شکار", callback_data="feature:rank:hunter"
        ))

    if key == "boss" and not guide:
        kb.add(types.InlineKeyboardButton(
            "⚔️ حمله به باس جهانی", callback_data="feature:attack:boss"
        ))
        kb.add(types.InlineKeyboardButton(
            "🏆 رتبه‌بندی آسیب", callback_data="feature:rank:boss"
        ))

    if key == "achievements" and not guide:
        kb.add(types.InlineKeyboardButton(
            "🏆 مشاهدهٔ دستاوردها",
            callback_data="feature:status:achievements"
        ))
        unlocked_titles = achievement_sync(user_id) if user_id is not None else []
        for achievement_key, item in ACHIEVEMENT_CATALOG.items():
            if achievement_key in unlocked_titles:
                kb.add(types.InlineKeyboardButton(
                    "👑 انتخاب: " + item[0],
                    callback_data=f"feature:title_{achievement_key}:achievements"
                ))

    if key == "quests" and not guide:
        kb.add(types.InlineKeyboardButton(
            "📜 مشاهدهٔ مأموریت‌ها", callback_data="feature:status:quests"
        ))

    label = "🔙 بازگشت به معرفی" if guide else "📖 راهنمای استفاده"
    action = "home" if guide else "help"
    kb.add(types.InlineKeyboardButton(
        label, callback_data=f"feature:{action}:{key}"
    ))
    kb.add(types.InlineKeyboardButton(
        "🔄 بروزرسانی", callback_data=f"feature:home:{key}"
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به منوی اصلی", callback_data="nav:main"
    ))
    return kb



_FEATURE_ART = {
    "boss": "div_realm_images/04_world_boss_feature.png",
    "quests": "div_realm_images/05_daily_and_chain_missions.png",
    "achievements": "div_realm_images/06_achievements_and_titles.png",
    "hunter": "div_realm_images/07_demon_hunter.png",
    "tournament": "div_realm_images/10_championship_tournament.png",
    "animal": "features/animal.jpg",
}

_BOSS_ART = {
    "سایه‌خوار": "div_realm_images/11_boss_shadow_eater.png",
    "فرمانروای دوزخ": "div_realm_images/12_boss_lord_of_hell.png",
    "خدای ویرانی": "div_realm_images/13_boss_god_of_destruction.png",
}

_feature_image_context = threading.local()


def send_feature_card(chat_id, caption, *args, **kwargs):
    key = getattr(_feature_image_context, "key", None)
    relpath = _FEATURE_ART.get(key)

    if key == "boss":
        for boss_name, boss_path in _BOSS_ART.items():
            if boss_name in caption:
                relpath = boss_path
                break

    path = ASSET_DIR / relpath if relpath else None

    if path is not None and path.is_file() and len(caption) <= 900:
        with path.open("rb") as photo:
            return ui_send_photo(
                chat_id, photo, *args,
                caption=caption, **kwargs
            )

    return ui_send_text(chat_id, caption, *args, **kwargs)


@bot.callback_query_handler(func=lambda call: call.data.startswith("feature:"))
@in_place_ui_callback
def feature_menu_callback(call):
    parts = call.data.split(":")
    if len(parts) != 3:
        bot.answer_callback_query(call.id)
        return

    action, key = parts[1], parts[2]
    _feature_image_context.key = key
    if key not in FEATURE_MENU_DATA:
        bot.answer_callback_query(call.id, "درخواست معتبر نیست.")
        return

    if key == "boss" and call.message.chat.type == "private":
        bot.answer_callback_query(
            call.id,
            "⚠️ باس جهانی فقط در گروه فعال است.",
            show_alert=True
        )
        return

    if key == "tournament" and action in ("register", "match", "rank"):
        if action == "register":
            ok, result = tournament_register(call.from_user)
        elif action == "match":
            ok, result = tournament_find_opponent(call.from_user)
        else:
            ok, result = True, ""

        panel = tournament_panel_text(
            call.from_user.id, show_rank=(action == "rank")
        )
        content = (result + "\n\n" if result else "") + panel
        send_feature_card(
            call.message.chat.id,
            content,
            reply_markup=feature_menu_keyboard("tournament"),
            parse_mode="HTML"
        )
        bot.answer_callback_query(
            call.id,
            "انجام شد." if ok else result[:180],
            show_alert=not ok
        )
        return

    if action == "attack" and key == "hunter":
        ok, result = hunter_attack(call.from_user)
        panel = hunter_panel_text()
        send_feature_card(
            call.message.chat.id,
            result + "\n\n" + panel,
            reply_markup=feature_menu_keyboard("hunter"),
            parse_mode="HTML"
        )
        bot.answer_callback_query(
            call.id, "شکار ثبت شد." if ok else result[:180],
            show_alert=not ok
        )
        return

    if action == "rank" and key == "hunter":
        send_feature_card(
            call.message.chat.id,
            hunter_panel_text(show_rank=True),
            reply_markup=feature_menu_keyboard("hunter"),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id)
        return

    if key == "achievements" and action == "status":
        send_feature_card(
            call.message.chat.id,
            achievements_panel_text(call.from_user.id),
            reply_markup=feature_menu_keyboard("achievements", user_id=call.from_user.id),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id, "دستاوردها بروزرسانی شدند.")
        return

    if key == "achievements" and action.startswith("title_"):
        achievement_key = action[len("title_"):]
        ok, result = achievement_select_title(
            call.from_user.id, achievement_key
        )
        send_feature_card(
            call.message.chat.id,
            result + "\n\n" + achievements_panel_text(call.from_user.id),
            reply_markup=feature_menu_keyboard("achievements", user_id=call.from_user.id),
            parse_mode="HTML"
        )
        bot.answer_callback_query(
            call.id, result[:180], show_alert=not ok
        )
        return

    if key == "quests" and action == "status":
        send_feature_card(
            call.message.chat.id,
            quest_panel_text(call.from_user.id),
            reply_markup=feature_menu_keyboard("quests"),
            parse_mode="HTML"
        )
        bot.answer_callback_query(call.id, "مأموریت‌ها نمایش داده شدند.")
        return

    if action not in ("home", "help"):
        bot.answer_callback_query(call.id, "درخواست معتبر نیست.")
        return

    guide = action == "help"
    content = (
        world_boss_panel_text(call.message.chat.id)
        if key == "boss" and not guide
        else hunter_panel_text()
        if key == "hunter" and not guide
        else tournament_panel_text(call.from_user.id)
        if key == "tournament" and not guide
        else achievements_panel_text(call.from_user.id)
        if key == "achievements" and not guide
        else quest_panel_text(call.from_user.id)
        if key == "quests" and not guide
        else feature_menu_text(key, guide)
    )
    send_feature_card(
        call.message.chat.id,
        content,
        reply_markup=feature_menu_keyboard(key, guide, call.from_user.id),
        parse_mode="HTML"
    )
    bot.answer_callback_query(call.id)


@bot.message_handler(func=lambda m: m.text is not None, content_types=["text"])
def text_router(message):
    if message.chat.type in ("group", "supergroup"):
        now = time.time()
        with closing(db()) as conn:
            conn.execute(
                """INSERT INTO feature_world_boss_groups
                   (group_id, group_title, active, discovered_at, last_seen)
                   VALUES (?, ?, 1, ?, ?)
                   ON CONFLICT(group_id) DO UPDATE SET
                   group_title=excluded.group_title,
                   active=1,
                   last_seen=excluded.last_seen""",
                (message.chat.id, message.chat.title or "", now, now)
            )
            conn.commit()
    with closing(db()) as conn:
        conn.execute(
            "UPDATE players SET active_at=? WHERE user_id=?",
            (time.time(), message.from_user.id)
        )
        conn.commit()

    text = message.text.strip()

    if text == "دیو حمله قبیله":
        handle_clanwar_attack(message)
        return

    if message.chat.type == "private" and text == "دیو آمار":
        if not is_admin(message.from_user.id):
            bot.reply_to(message, "⛔ دسترسی این بخش فقط برای مدیران فعال است.")
            return

        now = time.time()
        try:
            with closing(db()) as conn:
                total = conn.execute(
                    "SELECT COUNT(*) FROM players"
                ).fetchone()[0]
                active_24h = conn.execute(
                    "SELECT COUNT(*) FROM players WHERE active_at >= ?",
                    (now - 24 * 3600,)
                ).fetchone()[0]
                active_7d = conn.execute(
                    "SELECT COUNT(*) FROM players WHERE active_at >= ?",
                    (now - 7 * 86400,)
                ).fetchone()[0]
                active_5m = conn.execute(
                    "SELECT COUNT(*) FROM players WHERE active_at >= ?",
                    (now - 5 * 60,)
                ).fetchone()[0]
                groups_7d = conn.execute(
                    """SELECT COUNT(*) FROM feature_world_boss_groups
                       WHERE active=1 AND last_seen >= ?""",
                    (now - 7 * 86400,)
                ).fetchone()[0]
                group_rows = conn.execute(
                    """SELECT group_id, group_title
                       FROM feature_world_boss_groups
                       WHERE active=1 AND last_seen >= ?
                       ORDER BY last_seen DESC LIMIT 20""",
                    (now - 7 * 86400,)
                ).fetchall()

            group_lines = []
            for group in group_rows:
                gid = int(group["group_id"])
                title = escape(str(group["group_title"] or "گروه بدون نام"))
                link = ""
                try:
                    chat = bot.get_chat(gid)
                    username = getattr(chat, "username", None)
                    invite = getattr(chat, "invite_link", None)
                    url = f"https://t.me/{username}" if username else invite
                    if url:
                        link = f' | <a href="{escape(str(url), quote=True)}">بازکردن گروه</a>'
                except Exception:
                    pass
                group_lines.append(f"• {title} | آیدی: <code>{gid}</code>{link}")

            groups_detail = "\\n".join(group_lines) if group_lines else "گروهی ثبت نشده است."

            bot.reply_to(
                message,
                "📊 <b>آمار قلمرو دیو</b>\n"
                "━━━━━━━━━━━━━━━━━━\n"
                f"👥 کل بازیکنان ثبت‌شده: <b>{total:,}</b>\n"
                f"🟢 فعال در ۲۴ ساعت اخیر: <b>{active_24h:,}</b>\n"
                f"🔥 فعال در ۷ روز اخیر: <b>{active_7d:,}</b>\n"
                f"⚡ فعال در ۵ دقیقهٔ اخیر: <b>{active_5m:,}</b>\n"
                f"🏰 گروه‌های فعال در ۷ روز اخیر: <b>{groups_7d:,}</b>\n"
                "📋 <b>فهرست گروه‌ها (۲۰ مورد آخر):</b>\\n"
                f"{groups_detail}\\n"
                "━━━━━━━━━━━━━━━━━━",
                parse_mode="HTML"
            )
        except Exception:
            log.exception("Game statistics panel failed")
            bot.reply_to(message, "❌ دریافت آمار با خطا مواجه شد.")
        return

    if message.chat.type == "private" and text == "اعمال اصلاح موجودی":
        if message.from_user.id != OWNER_ADMIN_ID:
            bot.reply_to(message, "⛔ این فرمان فقط برای مالک اصلی است.")
            return

        stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
        backup_path = f"{DB_PATH}.before_soul_reset_{stamp}.bak"

        try:
            with closing(db()) as src:
                backup = sqlite3.connect(backup_path)
                try:
                    src.backup(backup)
                    integrity = backup.execute("PRAGMA integrity_check").fetchone()[0]
                    players_count = backup.execute(
                        "SELECT COUNT(*) FROM players"
                    ).fetchone()[0]
                    if integrity != "ok":
                        raise RuntimeError("بررسی سلامت نسخه پشتیبان ناموفق بود.")
                    if players_count == 0:
                        raise RuntimeError("جدول بازیکنان خالی است؛ عملیات متوقف شد.")
                finally:
                    backup.close()

            with closing(db()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS div_realm_maintenance (
                        action TEXT PRIMARY KEY,
                        completed_at REAL NOT NULL
                    )
                """)
                action_key = "balance_caps_20270101_v1"
                done = conn.execute(
                    "SELECT 1 FROM div_realm_maintenance WHERE action=?",
                    (action_key,)
                ).fetchone()
                if done:
                    conn.rollback()
                    bot.reply_to(message, "این اصلاح قبلاً انجام شده و دوباره اجرا نمی‌شود.")
                    return

                changed_levels = conn.execute(
                    "UPDATE players SET level=8000 WHERE level>8000"
                ).rowcount
                changed_souls = conn.execute(
                    "UPDATE players SET souls=10000 WHERE souls>10000"
                ).rowcount
                changed_vaults = conn.execute(
                    "UPDATE players SET vault=10000 WHERE vault>10000"
                ).rowcount
                changed_gems = conn.execute(
                    "UPDATE players SET gems=8000 WHERE gems>8000"
                ).rowcount
                changed_treasuries = conn.execute(
                    "UPDATE clans SET treasury=10000 WHERE treasury>10000"
                ).rowcount

                conn.execute(
                    "INSERT INTO div_realm_maintenance(action, completed_at) VALUES (?, ?)",
                    (action_key, time.time())
                )
                conn.commit()

            bot.reply_to(
                message,
                f"✅ اصلاح انجام شد. تعداد بازیکنان: {players_count:,}\\n"
                f"لول اصلاح‌شده: {changed_levels:,}\\n"
                f"روح کیف پول: {changed_souls:,}\\n"
                f"خزانه شخصی: {changed_vaults:,}\\n"
                f"جم اصلاح‌شده: {changed_gems:,}\\n"
                f"خزانه قبیله: {changed_treasuries:,}\\n"
                f"نسخه پشتیبان: {backup_path}"
            )
        except Exception:
            log.exception("Owner player balance maintenance failed")
            bot.reply_to(message, "❌ عملیات ناموفق بود. گزارش خطا در گزارش‌های ربات ثبت شد.")
        return

    if message.chat.type == "private" and text in ("بانک جم", "مدیریت بانک جم"):
        uid = message.from_user.id
        if text == "مدیریت بانک جم" and uid != OWNER_ADMIN_ID:
            bot.reply_to(message, "⛔ این بخش فقط برای مدیر اصلی است.")
            return
        if text == "بانک جم" and not is_gem_seller(uid):
            bot.reply_to(message, "⛔ دسترسی پنل فروش جم برای حساب تو فعال نیست.")
            return
        show_admin_gem_bank(message.chat.id, uid)
        return

    if (
        message.chat.type in ("group", "supergroup")
        and text == "دیو این"
        and message.reply_to_message
        and message.reply_to_message.from_user
        and not message.reply_to_message.from_user.is_bot
    ):
        target = message.reply_to_message.from_user
        with closing(db()) as conn:
            row = conn.execute(
                "SELECT * FROM players WHERE user_id=?",
                (target.id,)
            ).fetchone()

        if row is None:
            bot.reply_to(message, "این بازیکن هنوز شناسنامه‌ای در قلمرو ندارد.")
        else:
            send_profile(message.chat.id, target)
        return
    if text.startswith("/sethuntgroup"):
        set_hunt_group(message); return
    if text.startswith("/confirmreceipt"):
        confirm_receipt_command(message); return
    if message.chat.type == "private" and text == "/cancel":
        with closing(db()) as conn:
            cur = conn.execute(
                "DELETE FROM user_states WHERE user_id=? AND state IN "
                "('admin_gem_sell_player','admin_gem_sell_amount',"
                "'admin_gem_credit_target','admin_gem_credit_amount',"
                "'admin_gem_debit_target','admin_gem_debit_amount')",
                (message.from_user.id,)
            )
            conn.commit()
        if cur.rowcount:
            bot.reply_to(message, "❎ عملیات بانک جم لغو شد؛ هیچ اعتباری جابه‌جا نشد.")
            return

    if message.chat.type == "private" and not channel_member(message.from_user.id):
        send_join_gate(message.chat.id); return

    if text == "دیو باس جهانی":
        return

    feature_key = next(
        (key for key, item in FEATURE_MENU_DATA.items() if item[0] == text),
        None
    )
    if feature_key:
        _feature_image_context.key = feature_key
        if feature_key == "boss" and message.chat.type == "private":
            send_feature_card(message.chat.id, "⚠️ باس جهانی فقط در گروه فعال است.")
            return

        get_player(message.from_user)
        send_feature_card(
            message.chat.id,
            world_boss_panel_text(message.chat.id) if feature_key == "boss"
            else hunter_panel_text() if feature_key == "hunter"
            else tournament_panel_text(message.from_user.id) if feature_key == "tournament"
            else achievements_panel_text(message.from_user.id) if feature_key == "achievements"
            else quest_panel_text(message.from_user.id) if feature_key == "quests"
            else feature_menu_text(feature_key),
            reply_markup=feature_menu_keyboard(feature_key, user_id=message.from_user.id),
            parse_mode="HTML"
        )
        return

    if message.chat.type in ("private", "group", "supergroup") and text == "دیو تبدیل جم":
        uid = message.from_user.id
        with closing(db()) as conn:
            row = conn.execute(
                "SELECT gems FROM players WHERE user_id=?", (uid,)
            ).fetchone()
            if not row:
                bot.reply_to(message, "⛔ ابتدا در قلمرو ثبت‌نام کن.")
                return
            balance = int(row["gems"])
            if balance <= 0:
                bot.reply_to(message, "💎 موجودی جم تو برای تبدیل کافی نیست.")
                return
            conn.execute(
                "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
                (uid, "convert_gems", "", time.time())
            )
            conn.commit()
        bot.reply_to(
            message,
            f"💎 چه مقدار جم می‌خواهی تبدیل کنی؟\n"
            f"موجودی فعلی: <b>{fmt_num(balance)}</b> جم\n"
            "👻 هر ۱ جم = ۱۰۰۰ روح\n"
            "فقط مقدار عددی را بفرست."
        )
        return

    if message.chat.type == "private":
        with closing(db()) as conn:
            phrase_state = conn.execute(
                "SELECT state FROM user_states WHERE user_id=?",
                (message.from_user.id,)
            ).fetchone()

        if phrase_state and phrase_state["state"] == "animal_phrase_input":
            if text == "/cancel":
                with closing(db()) as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.execute(
                        "UPDATE animal_attack_phrases "
                        "SET pending_phrase=NULL, updated_at=? WHERE user_id=?",
                        (time.time(), message.from_user.id)
                    )
                    conn.execute(
                        "DELETE FROM user_states WHERE user_id=? AND state=?",
                        (message.from_user.id, "animal_phrase_input")
                    )
                    conn.commit()
                bot.reply_to(message, "تنظیم عبارت لغو شد؛ عبارت فعال قبلی حفظ شد.")
                return

            phrase = " ".join(text.split())
            if (
                not 3 <= len(phrase) <= 30
                or not re.fullmatch(r"[\w ]+", phrase, flags=re.UNICODE)
                or "_" in phrase
            ):
                bot.reply_to(
                    message,
                    "عبارت معتبر نیست. فقط حروف، عدد و فاصله؛ بین ۳ تا ۳۰ کاراکتر بفرست."
                )
                return

            uid = message.from_user.id
            with closing(db()) as conn:
                conn.execute("BEGIN IMMEDIATE")

                current = conn.execute(
                    "SELECT active_phrase FROM animal_attack_phrases WHERE user_id=?",
                    (uid,)
                ).fetchone()

                if current and current["active_phrase"] == phrase:
                    conn.execute(
                        "DELETE FROM user_states WHERE user_id=?",
                        (uid,)
                    )
                    conn.commit()
                    bot.reply_to(message, "این عبارت همین حالا هم عبارت فعال توست.")
                    return

                duplicate = conn.execute(
                    "SELECT user_id FROM animal_attack_phrases "
                    "WHERE user_id<>? AND "
                    "(active_phrase=? OR pending_phrase=?) LIMIT 1",
                    (uid, phrase, phrase)
                ).fetchone()

                if duplicate:
                    conn.rollback()
                    bot.reply_to(
                        message,
                        "این عبارت قبلاً انتخاب شده است؛ عبارت دیگری بفرست."
                    )
                    return

                conn.execute(
                    "INSERT INTO animal_attack_phrases "
                    "(user_id, active_phrase, pending_phrase, updated_at) "
                    "VALUES(?, NULL, ?, ?) "
                    "ON CONFLICT(user_id) DO UPDATE SET "
                    "pending_phrase=excluded.pending_phrase, "
                    "updated_at=excluded.updated_at",
                    (uid, phrase, time.time())
                )
                conn.execute(
                    "DELETE FROM user_states WHERE user_id=?",
                    (uid,)
                )
                conn.commit()

            kb = types.InlineKeyboardMarkup(row_width=2)
            kb.row(
                types.InlineKeyboardButton(
                    "✅ تأیید و فعال‌سازی",
                    callback_data="animal:phrase_confirm"
                ),
                types.InlineKeyboardButton(
                    "❌ لغو",
                    callback_data="animal:phrase_cancel"
                )
            )
            bot.reply_to(
                message,
                "عبارت جدیدت آماده است:\n"
                f"<code>{escape(phrase)}</code>\n\n"
                "با تأیید، این عبارت فعال و عبارت قبلی جایگزین می‌شود.",
                reply_markup=kb
            )
            return

    if (
        message.chat.type in ("group", "supergroup")
        and message.from_user
    ):
        with closing(db()) as conn:
            active_phrase = conn.execute(
                "SELECT active_phrase FROM animal_attack_phrases WHERE user_id=?",
                (message.from_user.id,)
            ).fetchone()

        if active_phrase and active_phrase["active_phrase"] == text:
            handle_animal_attack(message)
            return

    # Handle receipt amount (digits + words) before the digit-only router.
    with closing(db()) as conn:
        receipt_state = conn.execute(
            "SELECT state,payload FROM user_states WHERE user_id=?",
            (message.from_user.id,)
        ).fetchone()

        if receipt_state and receipt_state["state"] == "gem_receipt_details":
            import re
            match = re.fullmatch(
                r"\s*([0-9۰-۹٠-٩][0-9۰-۹٠-٩,٬، ]*)\s*[-–—]\s*(\S.*)\s*",
                text
            )
            if not match:
                bot.reply_to(
                    message,
                    "لطفاً مبلغ را به عدد و حروف وارد نمایید.\n"
                    "نمونه: <code>40000 - چهل هزار تومان</code>"
                )
                return

            digits = match.group(1).translate(str.maketrans(
                "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"
            ))
            amount = int(re.sub(r"[,٬، ]", "", digits))
            words = match.group(2).strip()

            if amount <= 0 or amount > 1000000000 or not words:
                bot.reply_to(message, "مبلغ معتبر وارد کن؛ حداکثر یک میلیارد تومان.")
                return

            rid = int(receipt_state["payload"])
            updated = conn.execute(
                "UPDATE receipts SET amount=?,amount_words=?,status='awaiting_user_confirmation' "
                "WHERE id=? AND user_id=? AND status='awaiting_details'",
                (amount, words, rid, message.from_user.id)
            ).rowcount

            if not updated:
                bot.reply_to(message, "درخواست رسید معتبر نیست؛ دوباره خرید جم را شروع کن.")
                return

            conn.commit()

            kb = types.InlineKeyboardMarkup()
            kb.row(
                types.InlineKeyboardButton(
                    "✅ تأیید ارسال فیش", callback_data=f"receipt_user:confirm:{rid}"
                ),
                types.InlineKeyboardButton(
                    "❌ لغو ارسال", callback_data=f"receipt_user:cancel:{rid}"
                )
            )
            bot.reply_to(
                message,
                f"لطفاً اطلاعات رسید را بررسی کن:\n"
                f"💰 مبلغ عددی: <b>{fmt_num(amount)} تومان</b>\n"
                f"✍️ مبلغ به حروف: <b>{escape(words)}</b>\n"
                "آیا ارسال فیش به مدیران را تأیید می‌کنی؟",
                reply_markup=kb
            )
            return

    if text.isdigit():
        with closing(db()) as conn:
            st=conn.execute("SELECT state,payload FROM user_states WHERE user_id=?",(message.from_user.id,)).fetchone()

            if st and st["state"] == "admin_gem_sell_player":
                if not is_gem_seller(message.from_user.id):
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(message, "⛔ دسترسی فروش نداری.")
                    return
                target_id = int(text)
                target = conn.execute(
                    "SELECT user_id FROM players WHERE user_id=?", (target_id,)
                ).fetchone()
                if not target:
                    bot.reply_to(message, "⛔ این بازیکن هنوز ثبت‌نام نکرده است؛ ابتدا باید /start بزند.")
                    return
                conn.execute(
                    "UPDATE user_states SET state=?, payload=?, updated_at=? WHERE user_id=?",
                    ("admin_gem_sell_amount", str(target_id), time.time(), message.from_user.id)
                )
                conn.commit()
                bot.reply_to(message, f"💎 چه مقدار جم به بازیکن <code>{target_id}</code> بفروشم؟ مقدار دلخواه را وارد کن.")
                return

            if st and st["state"] == "admin_gem_credit_target":
                if message.from_user.id != OWNER_ADMIN_ID:
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(message, "⛔ فقط مدیر اصلی دسترسی دارد.")
                    return
                seller_id = int(text)
                if not is_gem_seller(seller_id):
                    bot.reply_to(message, "⛔ این شناسه متعلق به ادمین فروشندهٔ مجاز نیست.")
                    return
                conn.execute(
                    "UPDATE user_states SET state=?, payload=?, updated_at=? WHERE user_id=?",
                    ("admin_gem_credit_amount", str(seller_id), time.time(), message.from_user.id)
                )
                conn.commit()
                bot.reply_to(message, f"💎 چه مقدار اعتبار جم به فروشنده <code>{seller_id}</code> اختصاص بدهم؟")
                return

            if st and st["state"] == "admin_gem_debit_target":
                if message.from_user.id != OWNER_ADMIN_ID:
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(message, "⛔ فقط مدیر اصلی دسترسی دارد.")
                    return
                seller_id = int(text)
                if not is_gem_seller(seller_id):
                    bot.reply_to(message, "⛔ این شناسه متعلق به ادمین فروشندهٔ مجاز نیست.")
                    return
                conn.execute(
                    "UPDATE user_states SET state=?, payload=?, updated_at=? WHERE user_id=?",
                    ("admin_gem_debit_amount", str(seller_id), time.time(), message.from_user.id)
                )
                conn.commit()
                bot.reply_to(message, f"➖ چه مقدار از اعتبار فروشنده <code>{seller_id}</code> کم کنم؟")
                return

            if st and st["state"] in ("admin_gem_sell_amount", "admin_gem_credit_amount", "admin_gem_debit_amount"):
                amount = int(text)
                state = st["state"]
                if amount <= 0 or amount > 1000000000000:
                    bot.reply_to(message, "⚠️ مقدار باید بین ۱ تا ۱٬۰۰۰٬۰۰۰٬۰۰۰٬۰۰۰ جم باشد.")
                    return

                if state == "admin_gem_debit_amount":
                    if message.from_user.id != OWNER_ADMIN_ID:
                        conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                        conn.commit()
                        bot.reply_to(message, "⛔ فقط مدیر اصلی دسترسی دارد.")
                        return

                    seller_id = int(st["payload"])
                    if not is_gem_seller(seller_id):
                        bot.reply_to(message, "⛔ فروشنده معتبر نیست.")
                        return

                    conn.execute("BEGIN IMMEDIATE")
                    wallet = conn.execute(
                        "SELECT balance FROM admin_gem_wallets WHERE admin_id=?",
                        (seller_id,)
                    ).fetchone()
                    available = int(wallet["balance"]) if wallet else 0

                    if available < amount:
                        conn.rollback()
                        bot.reply_to(
                            message,
                            f"⛔ اعتبار فروشنده کافی نیست.\n💎 موجودی فعلی: <b>{fmt_num(available)}</b> جم"
                        )
                        return

                    now = time.time()
                    conn.execute(
                        "UPDATE admin_gem_wallets SET balance=balance-?, updated_at=? WHERE admin_id=?",
                        (amount, now, seller_id)
                    )
                    conn.execute(
                        "INSERT INTO admin_gem_transactions(admin_id,actor_id,action,amount,player_id,created_at,note) "
                        "VALUES(?,?,?,?,?,?,?)",
                        (seller_id, message.from_user.id, "debit", amount, None, now, "کاهش اعتبار توسط مدیر اصلی")
                    )
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()

                    bot.reply_to(
                        message,
                        f"✅ <b>کاهش اعتبار انجام شد</b>\n"
                        f"━━━━━━━━━━━━━━━━━━\n"
                        f"🛡 فروشنده: <code>{seller_id}</code>\n"
                        f"➖ اعتبار کسرشده: <b>{fmt_num(amount)}</b> جم\n"
                        f"💰 مانده جدید: <b>{fmt_num(available - amount)}</b> جم"
                    )
                    try:
                        bot.send_message(
                            seller_id,
                            f"⚠️ <b>{fmt_num(amount)} جم</b> از اعتبار پنل فروش تو توسط مدیر اصلی کسر شد.",
                            parse_mode="HTML"
                        )
                    except Exception:
                        log.exception("Could not notify gem seller about debit")
                    return

                if state == "admin_gem_sell_amount":
                    if not is_gem_seller(message.from_user.id):
                        conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                        conn.commit()
                        bot.reply_to(message, "⛔ دسترسی فروش نداری.")
                        return

                    target_id = int(st["payload"])
                    conn.execute("BEGIN IMMEDIATE")
                    player = conn.execute(
                        "SELECT user_id FROM players WHERE user_id=?", (target_id,)
                    ).fetchone()
                    wallet = conn.execute(
                        "SELECT balance FROM admin_gem_wallets WHERE admin_id=?",
                        (message.from_user.id,)
                    ).fetchone()

                    if not player:
                        conn.rollback()
                        bot.reply_to(message, "⛔ بازیکن پیدا نشد؛ فروش انجام نشد.")
                        return
                    if not wallet or int(wallet["balance"]) < amount:
                        available = int(wallet["balance"]) if wallet else 0
                        conn.rollback()
                        bot.reply_to(
                            message,
                            f"⛔ اعتبار کافی نیست.\n💎 اعتبار فعلی: <b>{fmt_num(available)}</b> جم"
                        )
                        return

                    now = time.time()
                    conn.execute(
                        "UPDATE players SET gems=gems+? WHERE user_id=?",
                        (amount, target_id)
                    )
                    conn.execute(
                        "UPDATE admin_gem_wallets SET balance=balance-?, total_sold=total_sold+?, updated_at=? WHERE admin_id=?",
                        (amount, amount, now, message.from_user.id)
                    )
                    conn.execute(
                        "INSERT INTO admin_gem_transactions(admin_id,actor_id,action,amount,player_id,created_at,note) VALUES(?,?,?,?,?,?,?)",
                        (message.from_user.id, message.from_user.id, "sale", amount, target_id, now, "")
                    )
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(
                        message,
                        f"✅ <b>فروش جم با موفقیت ثبت شد</b>\n"
                        f"━━━━━━━━━━━━━━━━━━\n"
                        f"👤 بازیکن: <code>{target_id}</code>\n"
                        f"💎 جم اضافه‌شده: <b>{fmt_num(amount)}</b>\n"
                        f"💰 اعتبار مصرف‌شده: <b>{fmt_num(amount)}</b>"
                    )
                    try:
                        bot.send_message(
                            target_id,
                            f"🎁 <b>{fmt_num(amount)} جم</b> از طرف فروشنده به حسابت اضافه شد.",
                            parse_mode="HTML"
                        )
                    except Exception:
                        log.exception("Could not notify gem sale recipient")
                    return

                if message.from_user.id != OWNER_ADMIN_ID:
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(message, "⛔ فقط مدیر اصلی اجازه تخصیص اعتبار دارد.")
                    return

                seller_id = int(st["payload"])
                if not is_gem_seller(seller_id):
                    bot.reply_to(message, "⛔ فروشنده معتبر نیست.")
                    return

                now = time.time()
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT INTO admin_gem_wallets(admin_id,balance,total_received,total_sold,updated_at) "
                    "VALUES(?,?,?,0,?) ON CONFLICT(admin_id) DO UPDATE SET "
                    "balance=admin_gem_wallets.balance+excluded.balance, "
                    "total_received=admin_gem_wallets.total_received+excluded.total_received, "
                    "updated_at=excluded.updated_at",
                    (seller_id, amount, amount, now)
                )
                conn.execute(
                    "INSERT INTO admin_gem_transactions(admin_id,actor_id,action,amount,player_id,created_at,note) VALUES(?,?,?,?,?,?,?)",
                    (seller_id, message.from_user.id, "credit", amount, None, now, "تخصیص مدیر اصلی")
                )
                conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                conn.commit()
                bot.reply_to(
                    message,
                    f"✅ <b>اعتبار فروشنده افزایش یافت</b>\n"
                    f"━━━━━━━━━━━━━━━━━━\n"
                    f"🛡 فروشنده: <code>{seller_id}</code>\n"
                    f"💎 اعتبار تخصیص‌یافته: <b>{fmt_num(amount)}</b>"
                )
                try:
                    bot.send_message(
                        seller_id,
                        f"💎 <b>{fmt_num(amount)} جم</b> اعتبار جدید به پنل فروش تو اضافه شد.",
                        parse_mode="HTML"
                    )
                except Exception:
                    log.exception("Could not notify gem seller about credit")
                return

            if st and st["state"] in ("vault_deposit", "vault_withdraw"):
                amount = int(text)
                if amount <= 0:
                    bot.reply_to(message, "⛔ مبلغ باید بیشتر از صفر باشد.")
                    return

                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT souls, vault, level FROM players WHERE user_id=?",
                    (message.from_user.id,)
                ).fetchone()

                if not row:
                    conn.rollback()
                    bot.reply_to(message, "⛔ اطلاعات بازیکن پیدا نشد.")
                    return

                wallet = int(row["souls"] or 0)
                vault = int(row["vault"] or 0)

                if st["state"] == "vault_deposit":
                    capacity = max(int(row["level"] or 1) * 100, vault)
                    available = capacity - vault

                    if amount > wallet:
                        conn.rollback()
                        bot.reply_to(message, f"⛔ موجودی کیف پول کافی نیست. موجودی: GP {fmt_num(wallet)}")
                        return
                    if amount > available:
                        conn.rollback()
                        bot.reply_to(message, f"⛔ ظرفیت خالی خزانه کافی نیست. ظرفیت خالی: GP {fmt_num(available)}")
                        return

                    conn.execute(
                        "UPDATE players SET souls=souls-?, vault=vault+? WHERE user_id=?",
                        (amount, amount, message.from_user.id)
                    )
                    result_text = f"✅ مبلغ GP {fmt_num(amount)} با موفقیت به خزانه واریز شد."

                else:
                    if amount > vault:
                        conn.rollback()
                        bot.reply_to(message, f"⛔ موجودی خزانه کافی نیست. موجودی خزانه: GP {fmt_num(vault)}")
                        return

                    conn.execute(
                        "UPDATE players SET souls=souls+?, vault=vault-? WHERE user_id=?",
                        (amount, amount, message.from_user.id)
                    )
                    result_text = f"✅ مبلغ GP {fmt_num(amount)} با موفقیت از خزانه برداشت شد."

                conn.execute(
                    "DELETE FROM user_states WHERE user_id=?",
                    (message.from_user.id,)
                )
                conn.commit()

                updated = conn.execute(
                    "SELECT souls, vault, level FROM players WHERE user_id=?",
                    (message.from_user.id,)
                ).fetchone()
                capacity = max(int(updated["level"] or 1) * 100, int(updated["vault"] or 0))
                bot.reply_to(
                    message,
                    result_text + "\n"
                    + f"🏛️ موجودی خزانه: GP {fmt_num(int(updated['vault']))}/{fmt_num(capacity)}\n"
                    + f"👻 کیف پول: GP {fmt_num(int(updated['souls']))}"
                )
                return

            if st and st["state"] == "convert_gems":
                amount = int(text)
                if amount <= 0:
                    bot.reply_to(message, "تعداد جم باید بیشتر از صفر باشد.")
                    return
                conn.execute("BEGIN IMMEDIATE")
                row = conn.execute(
                    "SELECT gems FROM players WHERE user_id=?",
                    (message.from_user.id,)
                ).fetchone()
                if not row or amount > int(row["gems"]):
                    conn.rollback()
                    bot.reply_to(message, "موجودی جم کافی نیست؛ مقدار کمتری وارد کن.")
                    return
                souls = amount * 1000
                conn.execute(
                    "UPDATE players SET gems=gems-? WHERE user_id=?",
                    (amount, message.from_user.id)
                )
                gained_levels = add_souls_and_level(
                    conn, message.from_user.id, souls
                )
                conn.execute(
                    "DELETE FROM user_states WHERE user_id=?",
                    (message.from_user.id,)
                )
                conn.commit()
                updated = conn.execute(
                    "SELECT gems, souls FROM players WHERE user_id=?",
                    (message.from_user.id,)
                ).fetchone()
                bot.reply_to(
                    message,
                    f"✅ تبدیل با موفقیت انجام شد!\n"
                    f"💎 جم مصرف‌شده: <b>{fmt_num(amount)}</b>\n"
                    f"👻 روح دریافت‌شده: <b>{fmt_num(souls)}</b>\n"
                    f"💎 جم باقی‌مانده: <b>{fmt_num(updated['gems'])}</b>\n"
                    f"👻 موجودی روح: <b>{fmt_num(updated['souls'])}</b>"
                )
                return

            if st and st["state"]=="skin_gift":
                try:
                    inventory_id = int(st["payload"])
                    target_id = int(text)
                except (TypeError, ValueError):
                    bot.reply_to(message, "شناسه عددی معتبر وارد کن.")
                    return

                if target_id <= 0 or target_id == message.from_user.id:
                    bot.reply_to(message, "شناسه گیرنده معتبر نیست.")
                    return

                conn.execute("BEGIN IMMEDIATE")
                recipient = conn.execute(
                    "SELECT user_id FROM players WHERE user_id=?", (target_id,)
                ).fetchone()
                if not recipient:
                    conn.rollback()
                    bot.reply_to(message, "این بازیکن هنوز ربات را فعال نکرده است؛ باید ابتدا /start بزند.")
                    return

                owned = conn.execute(
                    "SELECT id FROM weapon_skin_inventory WHERE id=? AND user_id=? AND gifted_once=0",
                    (inventory_id, message.from_user.id)
                ).fetchone()
                if not owned:
                    conn.rollback()
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(message, "این اسکین دیگر قابل هدیه نیست.")
                    return

                received_before = conn.execute(
                    "SELECT 1 FROM weapon_skin_inventory WHERE gifted_once=1 AND gifted_to=? LIMIT 1",
                    (target_id,)
                ).fetchone()
                if received_before:
                    conn.rollback()
                    conn.execute("DELETE FROM user_states WHERE user_id=?", (message.from_user.id,))
                    conn.commit()
                    bot.reply_to(message, "این بازیکن قبلاً اسکین هدیه گرفته و امکان دریافت دوباره ندارد.")
                    return

                conn.execute(
                    "UPDATE weapon_skin_inventory SET user_id=?, gifted_once=1, gifted_to=? WHERE id=? AND user_id=?",
                    (target_id, target_id, inventory_id, message.from_user.id)
                )
                conn.execute(
                    "DELETE FROM player_weapon_skin WHERE user_id=? AND inventory_id=?",
                    (message.from_user.id, inventory_id)
                )
                conn.execute(
                    "DELETE FROM user_states WHERE user_id=?", (message.from_user.id,)
                )
                conn.commit()

                bot.reply_to(message, f"🎁 اسکین با موفقیت به بازیکن {target_id} هدیه شد.")
                try:
                    bot.send_message(target_id, "🎁 یک اسکین جدید به مجموعه‌ات اضافه شد!")
                except Exception:
                    log.exception("Could not notify skin gift recipient")
                return

    if text.startswith("دیو روح دادن"):
        if message.chat.type not in ("group", "supergroup"):
            bot.reply_to(message, "این دستور فقط داخل گروه قابل استفاده است.")
            return
        parts = text.split()
        if len(parts) != 4 or parts[:3] != ["دیو", "روح", "دادن"] or not parts[3].isdigit():
            bot.reply_to(message, "فرمت درست: روی پیام بازیکن ریپلای کن و بنویس: دیو روح دادن 100")
            return
        if not message.reply_to_message or not message.reply_to_message.from_user:
            bot.reply_to(message, "برای انتقال روح باید روی پیام بازیکن ریپلای کنی.")
            return

        amount = int(parts[3])
        if amount > 9000000000000000000:
            bot.reply_to(message, "مقدار انتقال بیش از حد مجاز است.")
            return
        sender_id = message.from_user.id
        recipient_id = message.reply_to_message.from_user.id

        if amount <= 0:
            bot.reply_to(message, "مقدار روح باید بیشتر از صفر باشد.")
            return
        if sender_id == recipient_id:
            bot.reply_to(message, "نمی‌توانی به خودت روح انتقال بدهی.")
            return

        with closing(db()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            sender = conn.execute(
                "SELECT souls FROM players WHERE user_id=?", (sender_id,)
            ).fetchone()
            recipient = conn.execute(
                "SELECT user_id FROM players WHERE user_id=?", (recipient_id,)
            ).fetchone()

            if not sender:
                conn.rollback()
                bot.reply_to(message, "ابتدا باید با دستور /start در ربات ثبت‌نام کنی.")
                return
            if not recipient:
                conn.rollback()
                bot.reply_to(message, "این بازیکن هنوز در ربات ثبت‌نام نکرده است.")
                return
            if int(sender["souls"]) < amount:
                conn.rollback()
                bot.reply_to(message, "موجودی روح تو برای این انتقال کافی نیست.")
                return

            day_key = time.strftime("%Y-%m-%d", time.gmtime())
            daily = conn.execute(
                "SELECT amount FROM daily_soul_transfers WHERE sender_id=? AND day_key=?",
                (sender_id, day_key)
            ).fetchone()
            used_today = int(daily["amount"]) if daily else 0
            remaining_today = max(0, 20000 - used_today)
            if amount > remaining_today:
                conn.rollback()
                bot.reply_to(
                    message,
                    f"⛔ سقف انتقال روزانه ۲۰٬۰۰۰ روح است.\n"
                    f"امروز {fmt_num(used_today)} روح انتقال داده‌ای و فقط "
                    f"{fmt_num(remaining_today)} روح دیگر می‌توانی منتقل کنی."
                )
                return

            cur = conn.execute(
                "UPDATE players SET souls=souls-? WHERE user_id=? AND souls>=?",
                (amount, sender_id, amount)
            )
            if cur.rowcount != 1:
                conn.rollback()
                bot.reply_to(message, "انتقال انجام نشد؛ موجودی را دوباره بررسی کن.")
                return

            conn.execute(
                """INSERT INTO daily_soul_transfers(sender_id, day_key, amount)
                   VALUES(?,?,?)
                   ON CONFLICT(sender_id, day_key)
                   DO UPDATE SET amount=amount+excluded.amount""",
                (sender_id, day_key, amount)
            )
            gained_levels = add_souls_and_level(
                conn, recipient_id, amount
            )
            conn.commit()

        bot.reply_to(
            message,
            f"✅ انتقال موفق بود!\n"
            f"👻 مقدار انتقال: <b>{fmt_num(amount)}</b> روح\n"
            f"🎁 گیرنده: <b>{escape(message.reply_to_message.from_user.first_name or 'بازیکن')}</b>"
        )
        try:
            bot.send_message(
                recipient_id,
                f"🎁 یک بازیکن برایت <b>{fmt_num(amount)}</b> روح فرستاد!"
            )
        except Exception:
            log.exception("Could not notify soul transfer recipient")
        return

    if text == "دیو دیو" and message.chat.type in ("group", "supergroup") and message.reply_to_message:
        boss_row = None
        try:
            with closing(db()) as conn:
                conn.execute("""CREATE TABLE IF NOT EXISTS feature_world_boss_announcements (
                    boss_id INTEGER PRIMARY KEY, announced_at REAL NOT NULL, message_id INTEGER DEFAULT 0)""")
                cols = {r[1] for r in conn.execute("PRAGMA table_info(feature_world_boss_announcements)").fetchall()}
                if "message_id" not in cols:
                    conn.execute("ALTER TABLE feature_world_boss_announcements ADD COLUMN message_id INTEGER DEFAULT 0")
                boss_row = conn.execute(
                    """SELECT a.boss_id FROM feature_world_boss_announcements a
                       JOIN feature_world_boss_rooms b ON b.boss_id=a.boss_id
                       WHERE b.group_id=? AND a.message_id=?""",
                    (message.chat.id, message.reply_to_message.message_id)
                ).fetchone()
                conn.commit()
        except Exception:
            log.exception("Could not identify replied world boss message")

        if boss_row:
            ok, result = world_boss_attack(message.from_user, message.chat.id, int(boss_row["boss_id"]))
            if ok:
                try:
                    boss_id = int(boss_row["boss_id"])
                    caption = world_boss_panel_text(
                        message.chat.id, show_rank=True, boss_id=boss_id
                    )
                    try:
                        bot.edit_message_caption(
                            chat_id=message.chat.id,
                            message_id=message.reply_to_message.message_id,
                            caption=caption,
                            parse_mode="HTML"
                        )
                    except Exception:
                        log.exception("Could not update world boss caption with ranking; retrying without ranking")
                        caption = world_boss_panel_text(
                            message.chat.id, show_rank=False, boss_id=boss_id
                        )
                        bot.edit_message_caption(
                            chat_id=message.chat.id,
                            message_id=message.reply_to_message.message_id,
                            caption=caption,
                            parse_mode="HTML"
                        )
                except Exception:
                    log.exception("Could not refresh world boss announcement after attack")

                flavor = random.choice([
                    "🌲 زمین زیر پای هیولا لرزید.",
                    "🌑 ضربه‌ات تاریکی اطراف باس را شکافت.",
                    "⚡ فریاد باس در سراسر میدان نبرد پیچید.",
                    "🔥 زخم تازه‌ای بر پیکر هیولای باستانی نشست."
                ])
                bot.send_message(message.chat.id, flavor + "\n\n" + result, parse_mode="HTML")
            else:
                bot.reply_to(message, result, parse_mode="HTML")
            return

    if text in ("دیو دیو", "دیو شلیک"):
        handle_attack(message)
        return
    if text in ("دیو شاپ", "دیو انبار", "دیو خزانه", "دیو زمین", "دیو قبیله", "دیو سرباز", "دیو سلامت"):
        open_game_section(message, {"دیو شاپ":"shop", "دیو انبار":"inventory", "دیو خزانه":"vault", "دیو زمین":"farm", "دیو قبیله":"clan", "دیو سرباز":"soldiers", "دیو سلامت":"health"}[text])
        return
    if text == "دیو خروج قبیله":
        leave_clan(message)
        return
    if text.startswith("دیو قبیله ساخت "):
        create_clan(message, text[len("دیو قبیله ساخت "):].strip())
        return
    if text == "دیو معاون":
        promote_clan_officer(message); return
    if text == "دیو جانشینی":
        start_clan_succession(message); return
    if text == "دیو جنگ قبیله":
        challenge_clan(message); return
    if text == "دیو دعوت" and message.reply_to_message and message.reply_to_message.from_user:
        invite_to_clan(message)
        return
    if text == "دیو کشت":
        farm_action(message, "plant"); return
    if text == "دیو برداشت":
        farm_action(message, "harvest"); return

    if text in ("دیو حیوان", "دیو حیوان من"):
        get_player(message.from_user)
        show_animal_home(message.chat.id, message.from_user.id)
        return
    if text in ("دیو زره", "دیو بازار زره"):
        open_game_section(message, "armor")
        return
    if text in ("دیو اسکین", "دیو اسکین من"):
        get_player(message.from_user)
        skin_menu(message.chat.id, message.from_user.id)
        return
    if text in ("دیو غذا", "دیو آذوقه", "دیو غذا دادن"):
        get_player(message.from_user)
        show_food_detail(message.chat.id, message.from_user.id)
        return
    if text in ("دیو مدیریت سرباز", "دیو حذف سرباز"):
        get_player(message.from_user)
        show_soldier_manage(message.chat.id, message.from_user.id)
        return
    if text in ("دیو کلکسیون", "دیو مجموعه"):
        get_player(message.from_user)
        show_collection_page(message.chat.id, message.from_user.id)
        return

    if text in ("دیو من", "👹 دیو من"):
        send_profile(message.chat.id, message.from_user)
        return
    if text == "🎒 انبار":
        get_player(message.from_user)
        row = refresh_player(message.from_user.id)
        bot.send_message(
            message.chat.id,
            "🎒 <b>انبار جنگجو</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"⚔️ سلاح: <b>{escape(row['weapon'])}</b>\n"
            f"🛡 زره: <b>{escape(row['armor'])}</b>\n"
        f"🎯 مهمات: <b>{fmt_num(row['ammo'])}</b>\n"
        f"🌾 زمین: <b>{row['land_plots']}</b> | 🌱 گندم: <b>{row['wheat']}</b>\n"
        f"🍖 غذا: <b>{row['food']}</b> | 🪖 سرباز: <b>{row['soldiers']}</b>\n"
            f"🩸 بسته هیل: <b>{row['heals']}</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "فعلاً تجهیزات قابل‌نمایش در انبارت همین موارد هستند.",
            reply_markup=back_keyboard()
        )
    elif text in ("🏆 رتبه‌بندی", "دیو رتبه", "دیو رتبه‌بندی"):
        with closing(db()) as conn:
            rows = conn.execute(
                "SELECT first_name, username, user_id, level, xp, wins FROM players "
                "ORDER BY level DESC, xp DESC, wins DESC LIMIT 10"
            ).fetchall()
        lines = ["🏆 <b>ده جنگجوی برتر</b>", "━━━━━━━━━━━━━━━━━━"]
        for i, row in enumerate(rows, 1):
            name = row["first_name"] or "بازیکن"
            lines.append(f"{i}. <b>{name}</b> — سطح {row['level']} | پیروزی {row['wins']}")
        if not rows:
            lines.append("هنوز بازیکنی ثبت نشده است.")
        bot.send_message(message.chat.id, "\n".join(lines), reply_markup=back_keyboard())
    elif text in ("📖 راهنما", "دیو راهنما"):
        show_help(message.chat.id)
    elif text == "🏦 خزانه":
        get_player(message.from_user)
        row = refresh_player(message.from_user.id)
        bot.send_message(
            message.chat.id,
            vault_caption(row),
            reply_markup=vault_keyboard(message.from_user.id),
            parse_mode="HTML"
        )
    elif text in ("💎 خرید جم", "💎 فروش جم"):
        if message.chat.type == "private":
            begin_purchase(message)
        else:
            try:
                bot.send_message(message.from_user.id, "💎 برای خرید جم، ادامه مراحل را در پیوی انجام بده.")
                begin_purchase_for_user(message.from_user.id, message.from_user)
            except ApiTelegramException:
                bot.reply_to(message, "ابتدا ربات را در پیوی باز کن و /start بزن.")
    elif text == "⚔️ فروشگاه اسلحه":
        get_player(message.from_user)
        send_shop_hub(message.chat.id, message.from_user.id)
    elif text in ("🩸 استفاده از هیل", "هیل", "دیو هیل"):
        use_heal(message)
    elif text.startswith("/"):
        return



SECTION_INFO = {
    "shop": ("", "⚔️ <b>بازار اسلحه و مهمات</b>\nبرای دیدن تصویر و مشخصات هر سلاح روی نامش بزن."),
    "inventory": ("", "🎒 <b>انبار جنگجو</b>\nتجهیزات، مهمات، غذا و منابع تو."),
    "vault": ("", "🏛️ <b>دیو خزانه</b>"),
    "farm": ("", "🌾 <b>زمین کشاورزی</b>\nگندم ۶ساعته، سبزیجات ۱۲ساعته و ذرت ۱۸ساعته."),
    "clan": ("", "🏰 <b>تالار قبیله</b>\nقبیله بساز و بازیکنان را دعوت کن."),
    "war": ("", "⚔️ <b>میدان نبرد</b>\nدر نبرد گروهی، سلاح و سربازهایت دمیج وارد می‌کنند."),
    "soldiers": ("soldiers/demon_lord.jpg", "🪖 <b>پادگان سربازها</b>\nسربازهای عادی با روح و سرباز افسانه‌ای با جم خریداری می‌شود."),
    "health": ("", "💚 <b>ارتقای سلامتی</b>\nحداکثر جانت را مرحله‌به‌مرحله تا ۵۰۰ افزایش بده."),
    "armor": ("", "🛡 <b>بازار زره‌ها</b>\nزره مناسب انتخاب کن تا آسیب حمله دشمن کاهش پیدا کند."),
}


def section_keyboard(section, user_id=None):
    kb = types.InlineKeyboardMarkup(row_width=1)
    if section == "shop":
        for weapon in SHOP_WEAPONS:
            info = WEAPONS[weapon]
            if info["price"]:
                currency = "جم" if info.get("currency") == "gems" else "روح"
                kb.add(types.InlineKeyboardButton(f"🔍 {info['emoji']} {weapon} | {fmt_num(info['price'])} {currency}", callback_data="weapon:view:" + weapon))
        kb.add(types.InlineKeyboardButton("🎯 خرید ۲۰ فشنگ", callback_data="ammo:buy:20"))
    elif section == "armor":
        for key, armor in ARMOR_TYPES.items():
            currency = "جم" if armor["currency"] == "gems" else "روح"
            kb.add(types.InlineKeyboardButton(
                f"🛡 {armor['name']} | {armor['reduction']}٪ کاهش آسیب | {fmt_num(armor['price'])} {currency}",
                callback_data="armor:buy:" + key
            ))
    elif section == "inventory":
        if user_id:
            with closing(db()) as conn:
                current = conn.execute("SELECT weapon FROM players WHERE user_id=?", (user_id,)).fetchone()
                owned_weapons = conn.execute(
                    "SELECT weapon_key FROM weapon_inventory WHERE user_id=? ORDER BY acquired_at, weapon_key",
                    (user_id,),
                ).fetchall()
            active_weapon = current["weapon"] if current else ""
            for item in owned_weapons:
                weapon_key = item["weapon_key"]
                if weapon_key in WEAPONS:
                    mark = "✅ " if weapon_key == active_weapon else "⚔️ "
                    label = f"{mark}{weapon_key}" + (" (فعال)" if weapon_key == active_weapon else " — فعال‌سازی")
                    kb.add(types.InlineKeyboardButton(label, callback_data="weapon:activate:" + weapon_key))
        kb.add(types.InlineKeyboardButton("⚔️ فروشگاه سلاح", callback_data="section:shop"), types.InlineKeyboardButton(" 🪖 پادگان", callback_data="section:soldiers"))
        kb.add(types.InlineKeyboardButton("🍖 تصویر آذوقه", callback_data="food:view"))
    elif section == "vault":
        return vault_keyboard(user_id)
    elif section == "farm":
        kb.add(types.InlineKeyboardButton("🖼 دیدن زمین‌ها", callback_data="land:view"))
        kb.add(types.InlineKeyboardButton("🧱 خرید یک زمین اضافه", callback_data="farm:land"))
        for key, crop in CROPS.items():
            kb.add(types.InlineKeyboardButton(f"{crop['emoji']} {crop['name']} — {crop['hours']} ساعت | {crop['yield']} غذا", callback_data="crop:view:" + key))
        kb.add(types.InlineKeyboardButton("🌾 برداشت محصولات آماده", callback_data="farm:harvest"))
    elif section == "soldiers":
        for key, soldier in SOLDIER_TYPES.items():
            cur = "جم" if soldier["currency"] == "gems" else "روح"
            kb.add(types.InlineKeyboardButton(f"🪖 {soldier['name']} — {fmt_num(soldier['price'])} {cur}", callback_data="soldier:view:" + key))
        kb.add(types.InlineKeyboardButton("🗑 مدیریت و حذف سربازها", callback_data="soldier:manage"))
        kb.add(types.InlineKeyboardButton("🍖 غذا دادن به سربازها", callback_data="food:view"))
    elif section == "health":
        kb.add(types.InlineKeyboardButton("💚 خرید ارتقای سلامتی", callback_data="health:upgrade"))
    elif section == "clan":
        kb.add(types.InlineKeyboardButton("👥 قبیله من و اعضا", callback_data="clan:mine"))
        kb.add(types.InlineKeyboardButton("🏰 ساخت قبیله", callback_data="clan:hint:create"))
        kb.add(types.InlineKeyboardButton("🤝 دعوت عضو", callback_data="clan:hint:invite"))
        kb.add(types.InlineKeyboardButton("⭐ انتخاب معاون", callback_data="clan:hint:officer"))
        kb.add(types.InlineKeyboardButton("⚔️ نبرد با قبیله رقیب", callback_data="clan:hint:battle"))
        kb.add(types.InlineKeyboardButton("🚪 خروج از قبیله", callback_data="clan:hint:leave"))
        kb.add(types.InlineKeyboardButton("📜 راهنمای کامل قوانین قبیله", callback_data="clan:how"))
        kb.add(types.InlineKeyboardButton("🏆 رتبه قبیله‌ها", callback_data="clan:rank"))
    if section != "clan":
        kb.add(types.InlineKeyboardButton("🔙 بازگشت به صفحه قبل", callback_data="nav:back"))
    return kb


def send_section(chat_id, section, user_id=None):
    if section not in SECTION_INFO:
        return

    filename, caption = SECTION_INFO[section]

    if user_id:
        row = refresh_player(user_id)

        if section == "inventory":
            caption += (
                f"\n\n⚔️ سلاح: <b>{escape(row['weapon'])}</b>"
                f"\n🎯 مهمات: <b>{fmt_num(row['ammo'])}</b>"
                f"\n🌾 زمین: <b>{row['land_plots']}</b>"
                f" | 🍖 غذا: <b>{row['food']}</b>"
                f"\n🪖 سربازها: <b>{soldier_count(user_id)}</b>"
            )
        elif section == "vault":
            caption = vault_caption(row)
        elif section == "farm":
            with closing(db()) as conn:
                crops = conn.execute(
                    "SELECT crop_type,ready_at FROM farm_crops WHERE user_id=? ORDER BY id",
                    (user_id,),
                ).fetchall()

            caption += (
                f"\n\n🧱 زمین‌های تو: <b>{row['land_plots']}</b>"
                f" | زمین‌های کاشته‌شده: <b>{len(crops)}</b>"
                f"\n🍖 غذای انبار: <b>{row['food']}</b>"
            )
            if crops:
                caption += "\n" + "\n".join(
                    f"• {CROPS[c['crop_type']]['name']}: "
                    f"{'آماده برداشت' if c['ready_at'] <= time.time() else 'در حال رشد'}"
                    for c in crops
                )
        elif section == "armor":
            current = row["armor"] or "خرقه کهنه"
            caption += (
                f"\n\n🛡 زره فعال: <b>{escape(current)}</b>"
                f"\n📉 کاهش آسیب: <b>{armor_reduction(current)}٪</b>"
                "\n\nبا خرید زره جدید، زره قبلی جایگزین می‌شود."
            )
        elif section == "health":
            nxt = HEALTH_UPGRADES.get(int(row["max_hp"]))
            caption += f"\n\n💚 جان فعلی: <b>{row['hp']}/{row['max_hp']}</b>"
            if nxt:
                new_max, currency, price = nxt
                cur = "جم" if currency == "gems" else "روح"
                caption += f"\n⬆️ ارتقای بعدی: <b>{new_max} جان</b> با <b>{fmt_num(price)} {cur}</b>"
            else:
                caption += "\n👑 به حداکثر سلامتی یعنی ۵۰۰ جان رسیده‌ای!"
        elif section == "soldiers":
            caption += (
                f"\n\n🪖 تعداد سربازها: <b>{soldier_count(user_id)}</b>"
                f"\n🍖 غذا: <b>{row['food']}</b>"
            )

    return send_asset_card(
        chat_id,
        filename,
        caption,
        keyboard=section_keyboard(section, user_id),
        user_id=user_id,
    )


def soldier_count(user_id):
    with closing(db()) as conn:
        return conn.execute("SELECT COUNT(*) FROM soldier_units WHERE user_id=?", (user_id,)).fetchone()[0]


def skin_month_key():
    return time.strftime("%Y-%m", time.gmtime())


def register_ui_owner(chat_id, message_id, user_id):
    with closing(db()) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ui_owners(chat_id,message_id,user_id) VALUES(?,?,?)",
            (chat_id, message_id, user_id)
        )
        conn.commit()







def send_owned_message(chat_id, user_id, *args, **kwargs):
    sent = ui_send_text(chat_id, *args, **kwargs)
    register_ui_owner(chat_id, sent.message_id, user_id)
    return sent


def skin_menu(chat_id, uid):
    kb = types.InlineKeyboardMarkup(row_width=1)
    for i, weapon in enumerate(SKIN_WEAPONS, 1):
        kb.add(types.InlineKeyboardButton(
            f"🔫 {weapon}", callback_data=f"skin:gun:{i}"
        ))
    kb.add(types.InlineKeyboardButton("🎒 اسکین‌های من", callback_data="skin:mine"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به صفحه قبل", callback_data="nav:back"))
    send_owned_message(
        chat_id, uid,
        game_header("🎨 فروشگاه اسکین تفنگ‌ها", "برای دیدن هفت اسکین هر تفنگ انتخابش کن."),
        reply_markup=kb
    )


def skin_gun_page(chat_id, uid, weapon_index):
    weapon = SKIN_WEAPONS[weapon_index - 1]
    kb = types.InlineKeyboardMarkup(row_width=1)
    for key, item in SKIN_CATALOG.items():
        if item["weapon"] == weapon:
            kb.add(types.InlineKeyboardButton(
                f"🎨 {item['name']} · +{item['bonus']}% · {item['price']:,} جم",
                callback_data=f"skin:view:{key}"
            ))
    kb.add(types.InlineKeyboardButton("🎒 اسکین‌های من", callback_data="skin:mine"))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به صفحه قبل", callback_data="nav:back"))
    send_owned_message(
        chat_id, uid,
        game_header(f"🔫 {weapon}", "هفت اسکین اختصاصی این تفنگ:"),
        reply_markup=kb
    )


def send_skin_card(chat_id, uid, item, caption, keyboard):
    image_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets",
        item["image"],
    )
    if not os.path.isfile(image_path):
        return send_owned_message(
            chat_id, uid, caption,
            reply_markup=keyboard, parse_mode="HTML",
        )

    with open(image_path, "rb") as photo:
        sent = ui_send_photo(
            chat_id, photo,
            caption=caption,
            reply_markup=keyboard,
            parse_mode="HTML",
        )
    register_ui_owner(chat_id, sent.message_id, uid)
    return sent


def skin_mine_page(chat_id, uid, index=None):
    with closing(db()) as conn:
        rows = conn.execute(
            "SELECT id, skin_key, gifted_once, edition_no FROM weapon_skin_inventory "
            "WHERE user_id=? ORDER BY id",
            (uid,)
        ).fetchall()

    owned = [(row, SKIN_CATALOG.get(row["skin_key"])) for row in rows]
    owned = [(row, item) for row, item in owned if item]

    if index is None:
        kb = types.InlineKeyboardMarkup(row_width=1)
        if not owned:
            caption = game_header("🎒 اسکین‌های من", "هنوز اسکینی در کلکسیونت نداری.")
            kb.add(types.InlineKeyboardButton("🛒 فروشگاه اسکین", callback_data="skin:menu"))
        else:
            caption = game_header("🎒 کلکسیون اسکین‌های من", f"تعداد اسکین‌ها: {len(owned)}")
            for i, (row, item) in enumerate(owned):
                kb.add(types.InlineKeyboardButton(
                    f"🎨 {item['name']} · {item['weapon']}",
                    callback_data=f"skin:owned:{i}"
                ))
            kb.add(types.InlineKeyboardButton("🛒 فروشگاه اسکین", callback_data="skin:menu"))
        send_owned_message(chat_id, uid, caption, reply_markup=kb)
        return

    index = max(0, min(int(index), len(owned) - 1)) if owned else -1
    if index < 0:
        skin_mine_page(chat_id, uid)
        return

    row, item = owned[index]
    with closing(db()) as conn:
        active = conn.execute(
            "SELECT 1 FROM player_weapon_skin WHERE user_id=? AND weapon_key=? AND inventory_id=?",
            (uid, item["weapon"], row["id"])
        ).fetchone()

    weapon_stats = WEAPONS.get(item["weapon"])
    damage_text = ""
    if weapon_stats:
        low, high = weapon_stats["damage"]
        bonus = item["bonus"]
        damage_text = (
            f"💥 دمیج نهایی: <b>{round(low * (100 + bonus) / 100)} تا "
            f"{round(high * (100 + bonus) / 100)}</b>\n"
        )

    caption = (
        game_header(f"🎨 {item['name']}", f"اسکین {index + 1} از {len(owned)}")
        + f"🔫 سلاح: <b>{escape(item['weapon'])}</b>\n"
        + f"⚡ افزایش قدرت: <b>+{item['bonus']}٪</b>\n"
        + damage_text
        + f"🏷️ شماره نسخه: <b>#{int(row['edition_no'] or 0)}</b>\n"
        + f"🆔 شناسه کلکسیون: <b>#{row['id']}</b>\n"
        + ("🟢 وضعیت: فعال" if active else "⚪ وضعیت: غیرفعال")
    )
    if int(row["gifted_once"]):
        caption += "\n🔒 این نسخه قبلاً هدیه شده و قابل هدیه‌دادن مجدد نیست."

    kb = types.InlineKeyboardMarkup(row_width=2)
    if not active:
        kb.add(types.InlineKeyboardButton(
            f"⚔️ فعال کردن", callback_data=f"skin:equip:{row['id']}"
        ))
    if not int(row["gifted_once"]):
        kb.add(types.InlineKeyboardButton(
            "🎁 هدیه دادن", callback_data=f"skin:gift:{row['id']}"
        ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به اسکین‌های من", callback_data="skin:mine"
    ))
    send_skin_card(chat_id, uid, item, caption, kb)

def send_asset_card(chat_id, relpath, caption, keyboard=None, user_id=None):
    # Legacy game artwork is disabled; preserve all text and buttons.
    sent = ui_send_text(
        chat_id,
        caption,
        reply_markup=keyboard,
        parse_mode="HTML",
    )

    if user_id is not None:
        register_ui_owner(chat_id, sent.message_id, user_id)
    return sent


def open_game_section(message, section):
    get_player(message.from_user)
    if section == "shop":
        send_shop_hub(message.chat.id, message.from_user.id)
    else:
        send_section(message.chat.id, section, message.from_user.id)


def show_crop_detail(chat_id, uid, crop_key):
    crop = CROPS.get(crop_key)
    if not crop:
        send_section(chat_id, "farm", uid)
        return

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        f"🌱 کاشت {crop['name']} ({fmt_num(crop['seed_price'])} روح)",
        callback_data="crop:plant:" + crop_key
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="nav:back"
    ))

    caption = (
        game_header(f"{crop['emoji']} {crop['name']}")
        + f"⏳ زمان رشد: <b>{crop['hours']} ساعت</b>\n"
        + f"🍖 محصول: <b>{crop['yield']} غذا</b>\n"
        + f"🌱 هزینه بذر: <b>{fmt_num(crop['seed_price'])} روح</b>"
    )
    send_asset_card(chat_id, crop["image"], caption, kb, uid)


def plant_crop(user_id, crop_key, chat_id, callback=None):
    crop = CROPS.get(crop_key)
    if not crop:
        if callback: bot.answer_callback_query(callback.id, "محصول نامعتبر است.", show_alert=True)
        return
    with closing(db()) as conn:
        row = conn.execute("SELECT souls,land_plots FROM players WHERE user_id=?", (user_id,)).fetchone()
        planted = conn.execute("SELECT COUNT(*) FROM farm_crops WHERE user_id=?", (user_id,)).fetchone()[0]
        if planted >= int(row['land_plots']):
            if callback: bot.answer_callback_query(callback.id, "همه زمین‌ها کاشته شده‌اند؛ ابتدا محصول آماده را برداشت کن.", show_alert=True)
            else: bot.send_message(chat_id, "همه زمین‌ها کاشته شده‌اند؛ ابتدا محصول آماده را برداشت کن.")
            return
        if int(row['souls']) < crop['seed_price']:
            if callback: bot.answer_callback_query(callback.id, f"برای بذر {fmt_num(crop['seed_price'])} روح لازم داری.", show_alert=True)
            else: bot.send_message(chat_id, "روح کافی برای خرید بذر نداری.")
            return
        now = time.time()
        conn.execute("UPDATE players SET souls=souls-? WHERE user_id=?", (crop['seed_price'], user_id))
        conn.execute("INSERT INTO farm_crops(user_id,crop_type,planted_at,ready_at) VALUES(?,?,?,?)", (user_id,crop_key,now,now+crop['hours']*3600))
        conn.commit()
    if callback: bot.answer_callback_query(callback.id, "🌱 بذر با موفقیت کاشته شد! پس از پایان زمان رشد، محصول آمادهٔ برداشت است. ✨")
    else: bot.send_message(chat_id, f"🌱 <b>{crop['name']}</b> با موفقیت کاشته شد! ✨\n⏳ زمان آماده‌شدن: <b>{crop['hours']} ساعت</b>")
    nav_save(chat_id, user_id, "section:farm", push=False)
    send_section(chat_id, "farm", user_id)


def harvest_crops(user_id, chat_id, callback=None):
    now = time.time()
    with closing(db()) as conn:
        rows = conn.execute("SELECT * FROM farm_crops WHERE user_id=? AND ready_at<=?", (user_id,now)).fetchall()
        if not rows:
            if callback: bot.answer_callback_query(callback.id, "🍃 هنوز محصولی آمادهٔ برداشت نیست؛ کمی صبر کن!", show_alert=True)
            else: bot.send_message(chat_id, "🍃 هنوز محصولی آمادهٔ برداشت نیست؛ کمی صبر کن!")
            return
        total = sum(CROPS[r['crop_type']]['yield'] for r in rows)
        conn.executemany("DELETE FROM farm_crops WHERE id=?", [(r['id'],) for r in rows])
        conn.execute("UPDATE players SET food=food+? WHERE user_id=?", (total,user_id))
        conn.commit()
    if callback: bot.answer_callback_query(callback.id, f"🌾 برداشت موفق بود! ✨ {total} واحد غذا به انبار اضافه شد.")
    else: bot.send_message(chat_id, f"🌾 <b>برداشت با موفقیت انجام شد!</b> ✨\n🍖 مقدار غذای دریافتی: <b>{total}</b> واحد")
    nav_save(chat_id, user_id, "section:farm", push=False)
    send_section(chat_id, "farm", user_id)


def show_soldier_detail(chat_id, uid, soldier_key):
    spec = SOLDIER_TYPES.get(soldier_key)
    if not spec:
        send_section(chat_id, "soldiers", uid)
        return

    cur = "جم" if spec["currency"] == "gems" else "روح"
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        f"🛒 استخدام — {fmt_num(spec['price'])} {cur}",
        callback_data="soldier:buy:" + soldier_key
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="nav:back"
    ))

    caption = (
        game_header(f"🪖 {spec['name']}")
        + f"💥 دمیج در هر حمله: <b>{spec['damage'][0]} تا {spec['damage'][1]}</b>\n"
        + f"🍖 مصرف غذا در هر ۱۲ ساعت: <b>{spec['food']} واحد</b>\n"
        + f"💰 قیمت: <b>{fmt_num(spec['price'])} {cur}</b>"
    )
    send_asset_card(chat_id, spec["image"], caption, kb, uid)


def show_land_detail(chat_id, uid):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        "🧱 خرید زمین اضافه", callback_data="farm:land"
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="nav:back"
    ))
    send_asset_card(
        chat_id, "lands/royal_farm.jpg",
        game_header("🌱 زمین کشاورزی قلمرو دیو")
        + "هر بازیکن یک قطعه زمین رایگان دارد؛ "
        "زمین‌های بیشتر با روح خریداری می‌شوند.",
        kb, uid
    )


def show_soldier_manage(chat_id, uid):
    with closing(db()) as conn:
        units = conn.execute(
            "SELECT id,soldier_type FROM soldier_units WHERE user_id=? ORDER BY id",
            (uid,)
        ).fetchall()
    kb = types.InlineKeyboardMarkup(row_width=1)
    if not units:
        caption = game_header("🪖 مدیریت سربازها", "هنوز سربازی نداری.")
    else:
        caption = game_header("🪖 مدیریت سربازها", f"تعداد: {len(units)} از ۵\nبرای حذف، سرباز موردنظر را انتخاب کن.")
        for unit in units:
            spec = SOLDIER_TYPES.get(unit["soldier_type"], SOLDIER_TYPES["infantry"])
            kb.add(types.InlineKeyboardButton(
                "🗑 حذف " + spec["name"] + f" | کد {unit['id']}",
                callback_data=f"soldier:delask:{unit['id']}"
            ))
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به پادگان", callback_data="section:soldiers"))
    send_asset_card(chat_id, "soldiers/demon_lord.jpg", caption, kb, uid)


def show_food_detail(chat_id, uid):
    now = time.time()
    with closing(db()) as conn:
        player = conn.execute("SELECT food FROM players WHERE user_id=?", (uid,)).fetchone()
        units = conn.execute(
            "SELECT id,soldier_type,last_fed,hungry_since FROM soldier_units WHERE user_id=? ORDER BY id",
            (uid,)
        ).fetchall()
    food = int(player["food"]) if player else 0
    due = []
    total = 0
    lines = []
    for unit in units:
        spec = SOLDIER_TYPES.get(unit["soldier_type"], SOLDIER_TYPES["infantry"])
        needs_food = bool(unit["hungry_since"]) or now - float(unit["last_fed"]) >= 43200
        if needs_food:
            due.append(unit["id"])
            total += int(spec["food"])
            lines.append(f"• {spec['name']}: {spec['food']} غذا")
    kb = types.InlineKeyboardMarkup(row_width=1)
    if due:
        kb.add(types.InlineKeyboardButton(
            f"🍖 غذا دادن به سربازهای نیازمند ({total} غذا)",
            callback_data="food:feedall"
        ))
        for unit in units:
            if unit["id"] in due:
                spec = SOLDIER_TYPES.get(unit["soldier_type"], SOLDIER_TYPES["infantry"])
                kb.add(types.InlineKeyboardButton(
                    f"🍖 غذا دادن به {spec['name']} ({spec['food']})",
                    callback_data=f"food:feed:{unit['id']}"
                ))
    else:
        lines.append("همهٔ سربازها فعلاً سیر هستند.")
    caption = (
        game_header("🍖 آذوقه سربازها", f"غذای موجود در انبار: {fmt_num(food)}")
        + "━━━━━━━━━━━━━━━━━━\n"
        + "⏳ هر سرباز هر ۱۲ ساعت غذا می‌خواهد.\n"
        + "⚠️ پس از ۴۸ ساعت بی‌غذایی فرار می‌کند.\n\n"
        + "\n".join(lines)
    )
    kb.add(types.InlineKeyboardButton("🔙 بازگشت به پادگان", callback_data="section:soldiers"))
    send_asset_card(chat_id, "food/food_pack.jpg", caption, kb, uid)


def feed_soldiers(uid, chat_id, callback, unit_id=None):
    now = time.time()
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if unit_id is None:
            units = conn.execute(
                "SELECT id,soldier_type,last_fed,hungry_since FROM soldier_units WHERE user_id=? ORDER BY id",
                (uid,)
            ).fetchall()
        else:
            units = conn.execute(
                "SELECT id,soldier_type,last_fed,hungry_since FROM soldier_units WHERE user_id=? AND id=?",
                (uid, unit_id)
            ).fetchall()
        due = []
        cost = 0
        for unit in units:
            if unit["hungry_since"] or now - float(unit["last_fed"]) >= 43200:
                spec = SOLDIER_TYPES.get(unit["soldier_type"], SOLDIER_TYPES["infantry"])
                due.append(unit["id"])
                cost += int(spec["food"])
        player = conn.execute("SELECT food FROM players WHERE user_id=?", (uid,)).fetchone()
        available = int(player["food"]) if player else 0
        if not due:
            conn.rollback()
            bot.answer_callback_query(callback.id, "این سربازها فعلاً به غذا نیاز ندارند.", show_alert=True)
            show_food_detail(chat_id, uid)
            return
        if available < cost:
            conn.rollback()
            bot.answer_callback_query(
                callback.id, f"غذای کافی نداری؛ {cost} غذا لازم است و {available} داری.",
                show_alert=True
            )
            show_food_detail(chat_id, uid)
            return
        conn.execute("UPDATE players SET food=food-? WHERE user_id=?", (cost, uid))
        conn.executemany(
            "UPDATE soldier_units SET last_fed=?,hungry_since=0 WHERE id=? AND user_id=?",
            [(now, soldier_id, uid) for soldier_id in due]
        )
        conn.commit()
    bot.answer_callback_query(callback.id, f"🍖 به {len(due)} سرباز غذا رسید! 💪\n📦 غذای مصرف‌شده: {cost} واحد")
    show_food_detail(chat_id, uid)


def delete_soldier(uid, soldier_id, chat_id, callback):
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "DELETE FROM soldier_units WHERE id=? AND user_id=?",
            (soldier_id, uid)
        )
        if cur.rowcount:
            conn.execute(
                "UPDATE players SET soldiers=(SELECT COUNT(*) FROM soldier_units WHERE user_id=?) WHERE user_id=?",
                (uid, uid)
            )
        conn.commit()
    if cur.rowcount:
        bot.answer_callback_query(callback.id, "🗑 سرباز با موفقیت از ارتش خارج شد.")
    else:
        bot.answer_callback_query(callback.id, "این سرباز پیدا نشد.", show_alert=True)
    show_soldier_manage(chat_id, uid)


def buy_soldier(user_id, soldier_key, chat_id, callback=None):
    spec = SOLDIER_TYPES.get(soldier_key)
    if not spec:
        return
    field = "gems" if spec["currency"] == "gems" else "souls"
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        count = conn.execute(
            "SELECT COUNT(*) FROM soldier_units WHERE user_id=?", (user_id,)
        ).fetchone()[0]
        if count >= 5:
            conn.rollback()
            if callback:
                bot.answer_callback_query(callback.id, "حداکثر ۵ سرباز می‌توانی داشته باشی؛ ابتدا یکی را حذف کن.", show_alert=True)
            else:
                bot.send_message(chat_id, "حداکثر ۵ سرباز می‌توانی داشته باشی؛ ابتدا یکی را حذف کن.")
            return
        row = conn.execute(
            f"SELECT {field} FROM players WHERE user_id=?", (user_id,)
        ).fetchone()
        if not row or int(row[field]) < spec["price"]:
            conn.rollback()
            if callback:
                bot.answer_callback_query(
                    callback.id,
                    f"برای خرید {fmt_num(spec['price'])} {'جم' if field == 'gems' else 'روح'} لازم داری.",
                    show_alert=True
                )
            else:
                bot.send_message(chat_id, "موجودی کافی نیست.")
            return
        now = time.time()
        conn.execute(
            f"UPDATE players SET {field}={field}-? WHERE user_id=?",
            (spec["price"], user_id)
        )
        conn.execute(
            "INSERT INTO soldier_units(user_id,soldier_type,recruited_at,last_fed,hungry_since) VALUES(?,?,?,?,0)",
            (user_id, soldier_key, now, now)
        )
        conn.execute(
            "UPDATE players SET soldiers=(SELECT COUNT(*) FROM soldier_units WHERE user_id=?) WHERE user_id=?",
            (user_id, user_id)
        )
        conn.commit()
    if callback:
        bot.answer_callback_query(callback.id, "🪖 سرباز با موفقیت استخدام شد!")


def process_soldier_upkeep():
    """Consume food every 12h; a soldier deserts after 48h without food, even if owner is offline."""
    now = time.time()
    with closing(db()) as conn:
        users = conn.execute("SELECT DISTINCT user_id FROM soldier_units").fetchall()
        for u in users:
            uid = u['user_id']
            conn.execute("BEGIN IMMEDIATE")
            units = conn.execute("SELECT * FROM soldier_units WHERE user_id=? ORDER BY id", (uid,)).fetchall()
            foodrow = conn.execute("SELECT food FROM players WHERE user_id=?", (uid,)).fetchone()
            food = int(foodrow['food']) if foodrow else 0
            for unit in units:
                spec = SOLDIER_TYPES.get(unit['soldier_type'], SOLDIER_TYPES['infantry'])
                elapsed_ticks = int((now - float(unit['last_fed'])) // 43200)
                for _ in range(min(elapsed_ticks, 1000)):
                    if food >= spec['food']:
                        food -= spec['food']
                        conn.execute("UPDATE soldier_units SET last_fed=last_fed+43200,hungry_since=0 WHERE id=?", (unit['id'],))
                        unit = dict(unit); unit['last_fed'] = float(unit['last_fed']) + 43200; unit['hungry_since'] = 0
                    else:
                        hungry = float(unit['hungry_since'] or now)
                        if not unit['hungry_since']:
                            conn.execute("UPDATE soldier_units SET hungry_since=? WHERE id=?", (now,unit['id']))
                            hungry = now
                        if now - hungry >= 48*3600:
                            conn.execute("DELETE FROM soldier_units WHERE id=?", (unit['id'],))
                        break
            conn.execute("UPDATE players SET food=?, soldiers=(SELECT COUNT(*) FROM soldier_units WHERE user_id=?) WHERE user_id=?", (food,uid,uid))
            conn.commit()


def upkeep_loop():
    last_soldier_upkeep = 0

    while True:
        try:
            process_animal_missions()
        except Exception:
            log.exception("Animal mission upkeep failed")

        now = time.time()
        if now - last_soldier_upkeep >= 300:
            try:
                process_soldier_upkeep()
            except Exception:
                log.exception("Soldier food upkeep failed")
            last_soldier_upkeep = now

        time.sleep(60)

def leave_clan(message):
    uid = message.from_user.id
    target = (
        message.reply_to_message.from_user
        if message.reply_to_message and message.reply_to_message.from_user
        else None
    )
    now = time.time()
    error = None
    result = None

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")

        member = conn.execute(
            "SELECT clan_id, role FROM clan_members WHERE user_id=?",
            (uid,)
        ).fetchone()

        if not member:
            error = "تو عضو هیچ قبیله‌ای نیستی."
        else:
            clan_id = member["clan_id"]
            role = member["role"]
            clan = conn.execute(
                "SELECT id, name, owner_id, COALESCE(disbanded_at,0) AS disbanded_at "
                "FROM clans WHERE id=?",
                (clan_id,)
            ).fetchone()

            if not clan or clan["disbanded_at"]:
                error = "این قبیله فعال نیست."
            elif role == "leader" and clan["owner_id"] != uid:
                error = "اطلاعات رهبری قبیله هماهنگ نیست؛ خروج متوقف شد."
            elif role == "leader":
                officers = conn.execute(
                    """SELECT user_id FROM clan_members
                       WHERE clan_id=? AND role='officer'
                       ORDER BY CASE WHEN COALESCE(officer_order,0)>0
                                     THEN officer_order ELSE 2147483647 END,
                                joined_at, user_id""",
                    (clan_id,)
                ).fetchall()

                if officers:
                    if not target:
                        error = "برای انتقال رهبری، روی پیام یکی از معاونان قبیله ریپلای کن و دوباره «دیو خروج قبیله» را بفرست."
                    elif target.is_bot or target.id == uid or target.id not in {
                        int(row["user_id"]) for row in officers
                    }:
                        error = "برای انتقال رهبری باید روی پیام یکی از معاونان همین قبیله ریپلای کنی."
                    else:
                        updated = conn.execute(
                            """UPDATE clan_members
                               SET role='leader', officer_order=0
                               WHERE user_id=? AND clan_id=? AND role='officer'""",
                            (target.id, clan_id)
                        )
                        if updated.rowcount != 1:
                            error = "وضعیت معاون تغییر کرده است؛ دوباره تلاش کن."
                        else:
                            conn.execute(
                                "UPDATE clans SET owner_id=? WHERE id=? AND owner_id=?",
                                (target.id, clan_id, uid)
                            )
                            if conn.execute(
                                "SELECT changes()"
                            ).fetchone()[0] != 1:
                                error = "انتقال رهبری انجام نشد؛ دوباره تلاش کن."
                            else:
                                conn.execute(
                                    """INSERT INTO clan_leadership_history
                                       (clan_id,old_leader_id,new_leader_id,changed_at,reason)
                                       VALUES(?,?,?,?,?)""",
                                    (clan_id, uid, target.id, now, "leader_voluntary_transfer")
                                )
                                conn.execute(
                                    """UPDATE clan_leadership_requests
                                       SET status='cancelled', resolved_at=?
                                       WHERE clan_id=? AND status='pending'""",
                                    (now, clan_id)
                                )
                                conn.execute(
                                    "DELETE FROM clan_members WHERE user_id=? AND clan_id=?",
                                    (uid, clan_id)
                                )
                                remaining = conn.execute(
                                    """SELECT user_id FROM clan_members
                                       WHERE clan_id=? AND role='officer'
                                       ORDER BY CASE WHEN COALESCE(officer_order,0)>0
                                                     THEN officer_order ELSE 2147483647 END,
                                                joined_at, user_id""",
                                    (clan_id,)
                                ).fetchall()
                                for order, officer in enumerate(remaining, 1):
                                    conn.execute(
                                        """UPDATE clan_members SET officer_order=?
                                           WHERE user_id=? AND clan_id=? AND role='officer'""",
                                        (order, officer["user_id"], clan_id)
                                    )
                                result = ("transfer", clan["name"], target.id)

                else:
                    conn.execute(
                        """UPDATE clans SET disbanded_at=?
                           WHERE id=? AND owner_id=? AND COALESCE(disbanded_at,0)=0""",
                        (now, clan_id, uid)
                    )
                    if conn.execute("SELECT changes()").fetchone()[0] != 1:
                        error = "انحلال قبیله انجام نشد؛ دوباره تلاش کن."
                    else:
                        conn.execute(
                            "DELETE FROM clan_members WHERE clan_id=?",
                            (clan_id,)
                        )
                        conn.execute(
                            """UPDATE clan_invites SET status='cancelled'
                               WHERE clan_id=? AND status='pending'""",
                            (clan_id,)
                        )
                        conn.execute(
                            """UPDATE clan_leadership_requests
                               SET status='cancelled', resolved_at=?
                               WHERE clan_id=? AND status='pending'""",
                            (now, clan_id)
                        )
                        conn.execute(
                            """UPDATE clan_battles SET status='cancelled', resolved_at=?
                               WHERE status='pending'
                               AND (attacker_clan=? OR defender_clan=?)""",
                            (now, clan_id, clan_id)
                        )
                        result = ("disband", clan["name"])

            elif role in ("member", "officer"):
                deleted = conn.execute(
                    "DELETE FROM clan_members WHERE user_id=? AND clan_id=?",
                    (uid, clan_id)
                )
                if deleted.rowcount != 1:
                    error = "عضویتت تغییر کرده است؛ دوباره تلاش کن."
                else:
                    if role == "officer":
                        remaining = conn.execute(
                            """SELECT user_id FROM clan_members
                               WHERE clan_id=? AND role='officer'
                               ORDER BY CASE WHEN COALESCE(officer_order,0)>0
                                             THEN officer_order ELSE 2147483647 END,
                                        joined_at, user_id""",
                            (clan_id,)
                        ).fetchall()
                        for order, officer in enumerate(remaining, 1):
                            conn.execute(
                                """UPDATE clan_members SET officer_order=?
                                   WHERE user_id=? AND clan_id=? AND role='officer'""",
                                (order, officer["user_id"], clan_id)
                            )
                    result = ("leave", clan["name"])
            else:
                error = "نقش عضویت قبیله معتبر نیست."

        if error:
            conn.rollback()
        else:
            conn.commit()

    if error:
        bot.reply_to(message, "⚠️ " + error)
    elif result[0] == "transfer":
        bot.reply_to(
            message,
            f"👑 رهبری قبیله <b>{escape(result[1])}</b> به معاون منتخب منتقل شد و تو از قبیله خارج شدی."
        )
    elif result[0] == "disband":
        bot.reply_to(
            message,
            f"📦 قبیله <b>{escape(result[1])}</b> منحل و آرشیو شد. تاریخچهٔ جنگ‌ها و سوابق حفظ شدند."
        )
    else:
        bot.reply_to(
            message,
            f"🚪 با موفقیت از قبیله <b>{escape(result[1])}</b> خارج شدی."
        )


def create_clan(message, name):
    if not name or len(name) > 24:
        bot.reply_to(message, "نام قبیله باید بین ۱ تا ۲۴ حرف باشد."); return
    with closing(db()) as conn:
        if conn.execute("SELECT 1 FROM clan_members WHERE user_id=?", (message.from_user.id,)).fetchone():
            bot.reply_to(message, "تو هم‌اکنون عضو یک قبیله هستی."); return
        try:
            cur = conn.execute("INSERT INTO clans(name,owner_id,created_at) VALUES(?,?,?)", (name, message.from_user.id, time.time()))
        except sqlite3.IntegrityError:
            bot.reply_to(message, "این نام قبیله قبلاً گرفته شده است."); return
        conn.execute("INSERT INTO clan_members(user_id,clan_id,role,joined_at) VALUES(?,?, 'leader', ?)", (message.from_user.id, cur.lastrowid, time.time()))
        conn.commit()
    bot.reply_to(message, f"🏰 قبیله <b>{escape(name)}</b> ساخته شد! برای دعوت، روی پیام بازیکن ریپلای کن و بنویس <code>دیو دعوت</code>.")

def invite_to_clan(message):
    inviter, invitee = message.from_user, message.reply_to_message.from_user
    if invitee.is_bot or invitee.id == inviter.id:
        bot.reply_to(message, "این بازیکن قابل دعوت نیست."); return
    with closing(db()) as conn:
        member = conn.execute("SELECT clan_id,role FROM clan_members WHERE user_id=?", (inviter.id,)).fetchone()
        if not member or member["role"] not in ("leader", "officer"):
            bot.reply_to(message, "فقط رئیس یا معاون قبیله می‌تواند دعوت کند."); return
        if conn.execute("SELECT 1 FROM clan_members WHERE user_id=?", (invitee.id,)).fetchone():
            bot.reply_to(message, "این بازیکن از قبل عضو یک قبیله است."); return
        cur = conn.execute("INSERT INTO clan_invites(clan_id,inviter,invitee,created_at) VALUES(?,?,?,?)", (member["clan_id"], inviter.id, invitee.id, time.time()))
        clan = conn.execute("SELECT name FROM clans WHERE id=?", (member["clan_id"],)).fetchone()
        conn.commit()
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("✅ پیوستن به قبیله", callback_data=f"clan:join:{cur.lastrowid}"))
    try:
        bot.send_message(invitee.id, f"🏰 به قبیله <b>{escape(clan['name'])}</b> دعوت شدی.", reply_markup=kb)
        bot.reply_to(message, "دعوت به پیوی بازیکن ارسال شد.")
    except ApiTelegramException:
        bot.reply_to(message, "بازیکن باید ابتدا ربات را در پیوی باز کند و /start بزند.")

def promote_clan_officer(message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        bot.reply_to(message, "برای انتخاب معاون، روی پیام عضو قبیله ریپلای کن و بنویس دیو معاون.")
        return

    target = message.reply_to_message.from_user
    if target.is_bot or target.id == message.from_user.id:
        bot.reply_to(message, "این بازیکن برای معاونت قابل انتخاب نیست.")
        return

    next_order = None
    error = None

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")

        owner = conn.execute(
            "SELECT clan_id, role FROM clan_members WHERE user_id=?",
            (message.from_user.id,)
        ).fetchone()

        member = conn.execute(
            "SELECT clan_id, role FROM clan_members WHERE user_id=?",
            (target.id,)
        ).fetchone()

        if not owner or owner["role"] != "leader" or not member or member["clan_id"] != owner["clan_id"]:
            error = "فقط رهبر می‌تواند یکی از اعضای قبیلهٔ خودش را معاون کند."
        elif member["role"] == "officer":
            error = "این بازیکن از قبل معاون قبیله است."
        elif member["role"] == "leader":
            error = "رهبر قبیله نمی‌تواند دوباره معاون شود."
        else:
            officers = conn.execute(
                """SELECT user_id, officer_order FROM clan_members
                   WHERE clan_id=? AND role='officer'
                   ORDER BY CASE WHEN COALESCE(officer_order,0)>0
                                 THEN officer_order ELSE 2147483647 END,
                            joined_at ASC, user_id ASC""",
                (owner["clan_id"],)
            ).fetchall()

            if len(officers) >= 3:
                error = "ظرفیت معاونان تکمیل است؛ هر قبیله حداکثر ۳ معاون دارد."
            else:
                next_order = max(
                    (
                        int(row["officer_order"])
                        for row in officers
                        if row["officer_order"] is not None
                        and int(row["officer_order"]) > 0
                    ),
                    default=0
                ) + 1

                updated = conn.execute(
                    """UPDATE clan_members
                       SET role='officer', officer_order=?
                       WHERE user_id=? AND clan_id=? AND role='member'""",
                    (next_order, target.id, owner["clan_id"])
                )

                if updated.rowcount != 1:
                    error = "وضعیت عضویت بازیکن تغییر کرده است؛ دوباره تلاش کن."
                    conn.rollback()
                else:
                    conn.commit()

        if error:
            conn.rollback()

    if error:
        bot.reply_to(message, error)
        return

    bot.reply_to(
        message,
        f"⭐ <b>{escape(target.first_name or 'بازیکن')}</b> به‌عنوان معاون شمارهٔ {next_order} قبیله انتخاب شد."
    )

def start_clan_succession(message):
    uid = message.from_user.id
    now = time.time()
    cutoff = now - 7 * 86400
    request_id = None
    candidate_name = message.from_user.first_name or "معاون"
    leader_name = "رهبر قبیله"

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        member = conn.execute(
            "SELECT clan_id, role, officer_order FROM clan_members WHERE user_id=?",
            (uid,)
        ).fetchone()

        if not member or member["role"] != "officer":
            bot.reply_to(message, "⚠️ فقط معاونان قبیله می‌توانند درخواست جانشینی ثبت کنند.")
            return

        clan_id = member["clan_id"]
        clan = conn.execute(
            "SELECT id, name, owner_id FROM clans WHERE id=?",
            (clan_id,)
        ).fetchone()
        if not clan:
            bot.reply_to(message, "قبیله پیدا نشد.")
            return

        leader = conn.execute(
            """SELECT m.user_id, p.active_at, p.first_name
               FROM clan_members m
               JOIN players p ON p.user_id=m.user_id
               WHERE m.clan_id=? AND m.role='leader'""",
            (clan_id,)
        ).fetchone()

        if (
            not leader
            or clan["owner_id"] != leader["user_id"]
            or float(leader["active_at"] or 0) <= 0
            or float(leader["active_at"] or 0) > cutoff
        ):
            bot.reply_to(
                message,
                "⚠️ وضعیت رهبر یا مالکیت قبیله معتبر نیست؛ ابتدا باید اطلاعات رهبری بررسی شود."
            )
            return

        pending = conn.execute(
            """SELECT id FROM clan_leadership_requests
               WHERE clan_id=? AND status='pending' AND expires_at>?""",
            (clan_id, now)
        ).fetchone()
        if pending:
            bot.reply_to(message, "📩 برای این قبیله یک رأی‌گیری جانشینی در حال برگزاری است.")
            return

        conn.execute(
            """UPDATE clan_leadership_requests SET status='expired', resolved_at=?
               WHERE clan_id=? AND status='pending' AND expires_at<=?""",
            (now, clan_id, now)
        )

        first_officer = conn.execute(
            """SELECT user_id FROM clan_members
               WHERE clan_id=? AND role='officer'
               ORDER BY CASE WHEN COALESCE(officer_order,0)>0
                             THEN officer_order ELSE 2147483647 END,
                        joined_at ASC, user_id ASC
               LIMIT 1""",
            (clan_id,)
        ).fetchone()

        if not first_officer or first_officer["user_id"] != uid:
            bot.reply_to(message, "⭐ فعلاً معاون ارشدترِ واجد شرایط اولویت ثبت درخواست را دارد.")
            return

        cur = conn.execute(
            """INSERT INTO clan_leadership_requests
               (clan_id,candidate_id,old_leader_id,status,created_at,expires_at)
               VALUES(?,?,?,'pending',?,?)""",
            (clan_id, uid, leader["user_id"], now, now + 86400)
        )
        request_id = cur.lastrowid
        leader_name = leader["first_name"] or leader_name
        conn.commit()

    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton(
            "✅ موافقم",
            callback_data=f"clan:succession:vote:{request_id}:1"
        ),
        types.InlineKeyboardButton(
            "❌ مخالفم",
            callback_data=f"clan:succession:vote:{request_id}:0"
        )
    )
    bot.reply_to(
        message,
        game_header("درخواست جانشینی قبیله", "انتقال رهبری با رأی اعضا")
        + f"🏰 قبیله: <b>{escape(clan['name'])}</b>\\n"
        + f"👤 رهبر فعلی: <b>{escape(leader_name)}</b>\\n"
        + f"⭐ نامزد جانشینی: <b>{escape(candidate_name)}</b>\\n"
        + "⏳ مهلت رأی‌گیری: <b>۲۴ ساعت</b>\\n\\n"
        + "📊 برای تصویب، رأی موافق باید از نصف کل اعضای قبیله بیشتر باشد.",
        reply_markup=kb
    )


def vote_clan_succession(call, request_id, vote):
    uid = call.from_user.id
    now = time.time()
    cutoff = now - 7 * 86400
    result_message = None

    if vote not in (0, 1):
        bot.answer_callback_query(call.id, "رأی نامعتبر است.", show_alert=True)
        return

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        req = conn.execute(
            "SELECT * FROM clan_leadership_requests WHERE id=?",
            (request_id,)
        ).fetchone()

        if not req or req["status"] != "pending":
            bot.answer_callback_query(call.id, "این رأی‌گیری فعال نیست.", show_alert=True)
            return

        if now >= req["expires_at"]:
            conn.execute(
                "UPDATE clan_leadership_requests SET status='expired', resolved_at=? WHERE id=?",
                (now, request_id)
            )
            conn.commit()
            bot.answer_callback_query(call.id, "مهلت رأی‌گیری تمام شده است.", show_alert=True)
            return

        voter = conn.execute(
            "SELECT 1 FROM clan_members WHERE clan_id=? AND user_id=?",
            (req["clan_id"], uid)
        ).fetchone()
        if not voter:
            bot.answer_callback_query(call.id, "فقط اعضای همین قبیله حق رأی دارند.", show_alert=True)
            return

        leader = conn.execute(
            """SELECT m.user_id, p.active_at
               FROM clan_members m
               JOIN players p ON p.user_id=m.user_id
               WHERE m.clan_id=? AND m.role='leader'""",
            (req["clan_id"],)
        ).fetchone()

        clan_owner = conn.execute(
            "SELECT owner_id FROM clans WHERE id=?",
            (req["clan_id"],)
        ).fetchone()

        if (
            not leader
            or leader["user_id"] != req["old_leader_id"]
            or not clan_owner
            or clan_owner["owner_id"] != req["old_leader_id"]
            or float(leader["active_at"] or 0) <= 0
            or float(leader["active_at"] or 0) > cutoff
        ):
            conn.execute(
                "UPDATE clan_leadership_requests SET status='cancelled', resolved_at=? WHERE id=?",
                (now, request_id)
            )
            conn.commit()
            bot.answer_callback_query(call.id, "رهبر دوباره فعال شده یا وضعیت رهبری تغییر کرده؛ درخواست لغو شد.", show_alert=True)
            return

        candidate = conn.execute(
            """SELECT user_id FROM clan_members
               WHERE clan_id=? AND user_id=? AND role='officer'""",
            (req["clan_id"], req["candidate_id"])
        ).fetchone()

        first_officer = conn.execute(
            """SELECT user_id FROM clan_members
               WHERE clan_id=? AND role='officer'
               ORDER BY CASE WHEN COALESCE(officer_order,0)>0
                             THEN officer_order ELSE 2147483647 END,
                        joined_at ASC, user_id ASC
               LIMIT 1""",
            (req["clan_id"],)
        ).fetchone()

        if not candidate or not first_officer or first_officer["user_id"] != req["candidate_id"]:
            conn.execute(
                "UPDATE clan_leadership_requests SET status='cancelled', resolved_at=? WHERE id=?",
                (now, request_id)
            )
            conn.commit()
            bot.answer_callback_query(call.id, "نامزد دیگر شرایط جانشینی را ندارد؛ درخواست لغو شد.", show_alert=True)
            return

        try:
            conn.execute(
                "INSERT INTO clan_leadership_votes(request_id,user_id,vote,created_at) VALUES(?,?,?,?)",
                (request_id, uid, vote, now)
            )
        except sqlite3.IntegrityError:
            conn.rollback()
            bot.answer_callback_query(call.id, "قبلاً رأی خود را ثبت کرده‌ای.", show_alert=True)
            return

        counts = conn.execute(
            """SELECT
                 SUM(CASE WHEN v.vote=1 THEN 1 ELSE 0 END) AS yes_count,
                 SUM(CASE WHEN v.vote=0 THEN 1 ELSE 0 END) AS no_count
               FROM clan_leadership_votes v
               JOIN clan_members m
                 ON m.user_id=v.user_id AND m.clan_id=?
               WHERE v.request_id=?""",
            (req["clan_id"], request_id)
        ).fetchone()
        total_members = conn.execute(
            "SELECT COUNT(*) FROM clan_members WHERE clan_id=?",
            (req["clan_id"],)
        ).fetchone()[0]

        if total_members <= 0:
            conn.rollback()
            bot.answer_callback_query(call.id, "اعضای قبیله معتبر نیستند؛ رأی‌گیری لغو شد.", show_alert=True)
            return
        yes_count = counts["yes_count"] or 0
        no_count = counts["no_count"] or 0

        conn.execute(
            "UPDATE clan_leadership_requests SET votes_for=?, votes_against=? WHERE id=?",
            (yes_count, no_count, request_id)
        )

        if yes_count * 2 > total_members:
            old_leader_update = conn.execute(
                """UPDATE clan_members SET role='member', officer_order=0
                   WHERE clan_id=? AND user_id=? AND role='leader'""",
                (req["clan_id"], req["old_leader_id"])
            )
            if old_leader_update.rowcount != 1:
                conn.rollback()
                bot.answer_callback_query(
                    call.id,
                    "انتقال انجام نشد؛ وضعیت رهبر قبلی تغییر کرده است.",
                    show_alert=True
                )
                return

            new_leader_update = conn.execute(
                """UPDATE clan_members SET role='leader', officer_order=0
                   WHERE clan_id=? AND user_id=? AND role='officer'""",
                (req["clan_id"], req["candidate_id"])
            )
            if new_leader_update.rowcount != 1:
                conn.rollback()
                bot.answer_callback_query(
                    call.id,
                    "انتقال انجام نشد؛ وضعیت معاون منتخب تغییر کرده است.",
                    show_alert=True
                )
                return

            owner_update = conn.execute(
                "UPDATE clans SET owner_id=? WHERE id=? AND owner_id=?",
                (req["candidate_id"], req["clan_id"], req["old_leader_id"])
            )
            if owner_update.rowcount != 1:
                conn.rollback()
                bot.answer_callback_query(
                    call.id,
                    "انتقال انجام نشد؛ مالکیت قبیله تغییر کرده است.",
                    show_alert=True
                )
                return
            conn.execute(
                """INSERT INTO clan_leadership_history
                   (clan_id,old_leader_id,new_leader_id,changed_at,reason)
                   VALUES(?,?,?,?,?)""",
                (req["clan_id"], req["old_leader_id"], req["candidate_id"], now, "succession_vote")
            )
            conn.execute(
                """UPDATE clan_leadership_requests
                   SET status='cancelled', resolved_at=?
                   WHERE clan_id=? AND status='pending' AND id<>?""",
                (now, req["clan_id"], request_id)
            )
            conn.execute(
                """UPDATE clan_leadership_requests
                   SET status='approved', resolved_at=?, votes_for=?, votes_against=?
                   WHERE id=?""",
                (now, yes_count, no_count, request_id)
            )
            result_message = (
                game_header("انتقال رهبری قبیله", "جانشینی با رأی اعضا")
                + f"✅ رأی موافق: <b>{yes_count}</b> از <b>{total_members}</b> عضو\n"
                + f"❌ رأی مخالف: <b>{no_count}</b>\n"
                + "👑 نامزد جانشینی اکنون رهبر جدید قبیله است."
            )

        conn.commit()

    bot.answer_callback_query(call.id, "رأی تو ثبت شد. سپاس از مشارکتت.")
    if result_message:
        bot.send_message(call.message.chat.id, result_message)


def challenge_clan(message):
    if not message.reply_to_message or not message.reply_to_message.from_user:
        bot.reply_to(message, "برای اعلام جنگ، روی پیام یکی از اعضای قبیله رقیب ریپلای کن و بنویس دیو جنگ قبیله."); return
    target = message.reply_to_message.from_user
    if target.is_bot or target.id == message.from_user.id:
        bot.reply_to(message, "این بازیکن هدف مناسبی برای جنگ قبیله‌ای نیست."); return
    with closing(db()) as conn:
        a = conn.execute("SELECT clan_id,role FROM clan_members WHERE user_id=?", (message.from_user.id,)).fetchone()
        b = conn.execute("SELECT clan_id FROM clan_members WHERE user_id=?", (target.id,)).fetchone()
        if not a or a['role'] not in ('leader','officer') or not b or a['clan_id'] == b['clan_id']:
            bot.reply_to(message, "باید رئیس یا معاون قبیله باشی و بازیکن هدف عضو قبیله دیگری باشد."); return
        conn.execute("BEGIN IMMEDIATE")
        ongoing = conn.execute(
            """SELECT 1
               FROM clan_battle_sessions s
               JOIN clan_battles b ON b.id=s.battle_id
               WHERE s.status IN ('selecting','active')
                 AND b.status IN ('pending','selecting','active')
                 AND (s.chat_id=? OR b.attacker_clan IN (?,?)
                      OR b.defender_clan IN (?,?))
               LIMIT 1""",
            (message.chat.id, a["clan_id"], b["clan_id"],
             a["clan_id"], b["clan_id"])
        ).fetchone()
        if ongoing:
            conn.rollback()
            bot.reply_to(message, "یکی از این قبیله‌ها یا این گروه درگیر جنگ دیگری است؛ ابتدا آن جنگ باید تمام شود.")
            return
        defender = conn.execute("SELECT owner_id,name FROM clans WHERE id=?", (b['clan_id'],)).fetchone()
        attacker = conn.execute("SELECT name FROM clans WHERE id=?", (a['clan_id'],)).fetchone()
        cur = conn.execute("INSERT INTO clan_battles(attacker_clan,defender_clan,challenger_id,status,created_at) VALUES(?,?,?,'pending',?)", (a['clan_id'],b['clan_id'],message.from_user.id,time.time()))
        battle_id = cur.lastrowid
        conn.execute("INSERT INTO clan_battle_sessions(battle_id, chat_id, status) VALUES(?, ?, ?)", (battle_id, message.chat.id, "selecting"))
        conn.commit()
    kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("⚔️ قبول جنگ",callback_data=f"clanwar:accept:{battle_id}"),types.InlineKeyboardButton("❌ رد",callback_data=f"clanwar:reject:{battle_id}"))
    try:
        bot.send_message(defender['owner_id'], game_header("دعوت به جنگ قبیله‌ای", "چالش میان دو قبیله")
                + f"⚔️ قبیله <b>{escape(attacker['name'])}</b>، قبیله شما (<b>{escape(defender['name'])}</b>) را به نبرد دعوت کرده است.", reply_markup=kb)
        bot.reply_to(message, "دعوت جنگ برای رئیس قبیله رقیب ارسال شد.")
    except ApiTelegramException:
        with closing(db()) as conn:
            conn.execute(
                "UPDATE clan_battles SET status='cancelled', resolved_at=? WHERE id=? AND status='pending'",
                (time.time(), battle_id)
            )
            conn.execute(
                "UPDATE clan_battle_sessions SET status='cancelled', finished_at=? WHERE battle_id=? AND status='selecting'",
                (time.time(), battle_id)
            )
            conn.commit()
        bot.reply_to(message, "رئیس قبیله رقیب باید ابتدا ربات را در پیوی باز کند و /start بزند. درخواست جنگ لغو شد.")


def send_clan_team_selection(chat_id, battle_id, clan_id, clan_name):
    with closing(db()) as conn:
        members = conn.execute(
            """SELECT m.user_id, COALESCE(p.first_name, 'بازیکن') AS first_name
               FROM clan_members m
               LEFT JOIN players p ON p.user_id=m.user_id
               WHERE m.clan_id=?
               ORDER BY m.joined_at, m.user_id""",
            (clan_id,)
        ).fetchall()
        selected = {
            int(row["user_id"]) for row in conn.execute(
                "SELECT user_id FROM clan_battle_team_drafts WHERE battle_id=? AND clan_id=?",
                (battle_id, clan_id)
            ).fetchall()
        }

    kb = types.InlineKeyboardMarkup()
    for member in members:
        member_id = int(member["user_id"])
        mark = "✅" if member_id in selected else "⬜"
        kb.add(types.InlineKeyboardButton(
            f"{mark} {member['first_name'][:30]}",
            callback_data=f"clanwar:toggle:{battle_id}:{member_id}"
        ))
    kb.add(types.InlineKeyboardButton(
        "🔒 تأیید تیم ۵ نفره",
        callback_data=f"clanwar:confirm:{battle_id}"
    ))
    bot.send_message(
        chat_id,
        game_header("انتخاب تیم جنگ قبیله‌ای", clan_name)
        + f"\n۵ بازیکن را انتخاب کنید. انتخاب‌شده: {len(selected)}/5",
        reply_markup=kb
    )


def resolve_clan_battle(call, battle_id, accept):
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        battle = conn.execute(
            "SELECT * FROM clan_battles WHERE id=? AND status='pending'",
            (battle_id,)
        ).fetchone()
        if not battle:
            conn.rollback()
            bot.answer_callback_query(call.id, "این درخواست قبلاً بررسی شده است.", show_alert=True)
            return

        defender = conn.execute(
            "SELECT owner_id, name FROM clans WHERE id=?",
            (battle["defender_clan"],)
        ).fetchone()
        attacker = conn.execute(
            "SELECT name FROM clans WHERE id=?",
            (battle["attacker_clan"],)
        ).fetchone()
        session = conn.execute(
            "SELECT chat_id FROM clan_battle_sessions WHERE battle_id=?",
            (battle_id,)
        ).fetchone()

        if not defender or defender["owner_id"] != call.from_user.id:
            conn.rollback()
            bot.answer_callback_query(call.id, "فقط رئیس قبیله مقصد می‌تواند پاسخ بدهد.", show_alert=True)
            return

        if not accept:
            conn.execute(
                "UPDATE clan_battles SET status='rejected', resolved_at=? WHERE id=?",
                (time.time(), battle_id)
            )
            conn.execute(
                "UPDATE clan_battle_sessions SET status='rejected', finished_at=? WHERE battle_id=?",
                (time.time(), battle_id)
            )
            conn.commit()
            bot.answer_callback_query(call.id, "دعوت جنگ رد شد.")
            bot.edit_message_reply_markup(
                call.message.chat.id, call.message.message_id, reply_markup=None
            )
            return

        if not session or not int(session["chat_id"] or 0):
            conn.rollback()
            bot.answer_callback_query(call.id, "گروه آغاز جنگ پیدا نشد.", show_alert=True)
            return

        conn.execute(
            "UPDATE clan_battles SET status='selecting' WHERE id=? AND status='pending'",
            (battle_id,)
        )
        conn.execute(
            "UPDATE clan_battle_sessions SET status='selecting' WHERE battle_id=?",
            (battle_id,)
        )
        conn.commit()
        chat_id = int(session["chat_id"])

    bot.answer_callback_query(call.id, "جنگ پذیرفته شد؛ تیم‌ها را انتخاب کنید.")
    bot.edit_message_reply_markup(
        call.message.chat.id, call.message.message_id, reply_markup=None
    )
    bot.send_message(
        chat_id,
        game_header("آغاز مرحله انتخاب تیم", "نبرد ۵ در برابر ۵")
        + f"\n⚔️ قبیله {escape(attacker['name'])}"
        + f"\n🛡️ قبیله {escape(defender['name'])}"
        + "\nرئیس یا معاون هر قبیله باید ۵ عضو تیم خود را انتخاب و تأیید کند."
    )
    send_clan_team_selection(chat_id, battle_id, int(battle["attacker_clan"]), attacker["name"])
    send_clan_team_selection(chat_id, battle_id, int(battle["defender_clan"]), defender["name"])




def handle_clanwar_team_callback(call, data):
    if len(data) < 3 or data[1] not in ("toggle", "confirm"):
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
        return

    try:
        battle_id = int(data[2])
        target_id = int(data[3]) if data[1] == "toggle" and len(data) > 3 else None
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "شناسه نامعتبر است.", show_alert=True)
        return

    uid = call.from_user.id
    now = time.time()
    announcement = None
    refresh_selection = False

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        battle = conn.execute(
            "SELECT * FROM clan_battles WHERE id=? AND status='selecting'",
            (battle_id,)
        ).fetchone()
        session = conn.execute(
            "SELECT * FROM clan_battle_sessions WHERE battle_id=? AND status='selecting'",
            (battle_id,)
        ).fetchone()

        if not battle or not session:
            conn.rollback()
            bot.answer_callback_query(call.id, "مرحله انتخاب تیم فعال نیست.", show_alert=True)
            return

        member = conn.execute(
            """SELECT clan_id, role FROM clan_members
               WHERE user_id=? AND clan_id IN (?,?)
               AND role IN ('leader','officer')""",
            (uid, battle["attacker_clan"], battle["defender_clan"])
        ).fetchone()

        if not member:
            conn.rollback()
            bot.answer_callback_query(call.id, "فقط رئیس یا معاون قبیله می‌تواند تیم را انتخاب کند.", show_alert=True)
            return

        clan_id = int(member["clan_id"])
        ready_field = "attacker_ready" if clan_id == int(battle["attacker_clan"]) else "defender_ready"

        if int(session[ready_field] or 0):
            conn.rollback()
            bot.answer_callback_query(call.id, "تیم این قبیله قبلاً تأیید شده است.", show_alert=True)
            return

        if data[1] == "toggle":
            target = conn.execute(
                "SELECT 1 FROM clan_members WHERE user_id=? AND clan_id=?",
                (target_id, clan_id)
            ).fetchone()
            if not target:
                conn.rollback()
                bot.answer_callback_query(call.id, "این بازیکن عضو قبیله شما نیست.", show_alert=True)
                return

            existing = conn.execute(
                """SELECT 1 FROM clan_battle_team_drafts
                   WHERE battle_id=? AND clan_id=? AND user_id=?""",
                (battle_id, clan_id, target_id)
            ).fetchone()

            if existing:
                conn.execute(
                    """DELETE FROM clan_battle_team_drafts
                       WHERE battle_id=? AND clan_id=? AND user_id=?""",
                    (battle_id, clan_id, target_id)
                )
            else:
                count = conn.execute(
                    """SELECT COUNT(*) FROM clan_battle_team_drafts
                       WHERE battle_id=? AND clan_id=?""",
                    (battle_id, clan_id)
                ).fetchone()[0]
                if int(count) >= 5:
                    conn.rollback()
                    bot.answer_callback_query(call.id, "تیم فقط می‌تواند ۵ بازیکن داشته باشد.", show_alert=True)
                    return
                conn.execute(
                    """INSERT INTO clan_battle_team_drafts(battle_id,clan_id,user_id)
                       VALUES(?,?,?)""",
                    (battle_id, clan_id, target_id)
                )

            conn.commit()
            bot.answer_callback_query(call.id, "انتخاب تیم به‌روزرسانی شد.")
            refresh_selection = True

        else:
            selected = conn.execute(
                """SELECT d.user_id FROM clan_battle_team_drafts d
                   JOIN clan_members m
                     ON m.user_id=d.user_id AND m.clan_id=d.clan_id
                   WHERE d.battle_id=? AND d.clan_id=?
                   ORDER BY d.user_id""",
                (battle_id, clan_id)
            ).fetchall()

            if len(selected) != 5:
                conn.rollback()
                bot.answer_callback_query(call.id, f"برای تأیید باید دقیقاً ۵ نفر انتخاب شوند؛ فعلاً {len(selected)} نفر.", show_alert=True)
                return

            for row in selected:
                conn.execute(
                    """INSERT INTO clan_battle_teams
                       (battle_id,clan_id,user_id,hp,max_hp,damage,attacks,last_attack_at,knocked_out)
                       VALUES(?,?,?,100,100,0,0,0,0)""",
                    (battle_id, clan_id, int(row["user_id"]))
                )

            conn.execute(
                f"UPDATE clan_battle_sessions SET {ready_field}=1 WHERE battle_id=?",
                (battle_id,)
            )

            updated = conn.execute(
                "SELECT * FROM clan_battle_sessions WHERE battle_id=?",
                (battle_id,)
            ).fetchone()

            if int(updated["attacker_ready"]) and int(updated["defender_ready"]):
                conn.execute(
                    """UPDATE clan_battle_sessions
                       SET status='active', started_at=?, ends_at=?
                       WHERE battle_id=? AND status='selecting'""",
                    (now, now + 3600, battle_id)
                )
                conn.execute(
                    "UPDATE clan_battles SET status='active' WHERE id=? AND status='selecting'",
                    (battle_id,)
                )
                announcement = int(updated["chat_id"])

            conn.commit()
            bot.answer_callback_query(call.id, "تیم ۵ نفره تأیید شد.")

    if refresh_selection:
        bot.edit_message_reply_markup(
            call.message.chat.id, call.message.message_id, reply_markup=None
        )
        send_clan_team_selection(
            call.message.chat.id, battle_id, clan_id,
            "قبیله شما"
        )
    elif announcement:
        bot.send_message(
            announcement,
            game_header("جنگ قبیله‌ای آغاز شد", "نبرد ۵ در برابر ۵")
            + "\n⏳ مدت جنگ: یک ساعت"
            + "\n⚔️ فرمان حمله: دیو حمله قبیله"
        )

def farm_action(message, action):
    if action == "plant":
        bot.reply_to(message, "برای کاشت، بخش زمین را باز کن و نوع محصول را انتخاب کن: دیو زمین")
    else:
        harvest_crops(message.from_user.id, message.chat.id)


def recruit_soldier(message):
    open_game_section(message, "soldiers")



def show_skin_detail(chat_id, uid, key):
    item = SKIN_CATALOG.get(key)
    if not item:
        send_owned_message(chat_id, uid, "اسکین پیدا نشد.")
        return

    now = time.time()
    with closing(db()) as conn:
        stock = conn.execute(
            "SELECT sold_count, restock_at FROM weapon_skin_stock WHERE month_key='limited-v1' AND skin_key=?",
            (key,)
        ).fetchone()

    sold = int(stock["sold_count"]) if stock else 0
    restock_at = float(stock["restock_at"] or 0) if stock else 0
    available = sold == 0 or restock_at <= now

    kb = types.InlineKeyboardMarkup()
    if available:
        kb.add(types.InlineKeyboardButton(
            f"🛒 خرید · {item['price']:,} جم",
            callback_data=f"skin:buy:{key}"
        ))
        stock_text = "📦 موجودی: ۱ نسخه آماده خرید"
    else:
        days = max(1, int((restock_at - now + 86399) // 86400))
        stock_text = f"⏳ شارژ مجدد تا {days} روز دیگر"

    kb.add(types.InlineKeyboardButton(
        "🎒 اسکین‌های من", callback_data="skin:mine"
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="menu:shop"
    ))

    caption = (
        game_header(f"🎨 {item['name']}", f"🔫 سلاح: {item['weapon']}")
        + f"💥 افزایش قدرت دمیج: <b>+{item['bonus']}٪</b>\n"
        + f"💎 قیمت: <b>{fmt_num(item['price'])} جم</b>\n"
        + f"{stock_text}"
    )
    send_skin_card(chat_id, uid, item, caption, kb)


def show_weapon_detail(chat_id, uid, weapon):
    info = WEAPONS.get(weapon)
    if not info:
        send_section(chat_id, "shop", uid)
        return

    kb = types.InlineKeyboardMarkup()
    if info["price"]:
        cur = "جم" if info.get("currency") == "gems" else "روح"
        kb.add(types.InlineKeyboardButton(
            f"🛒 خرید {fmt_num(info['price'])} {cur}",
            callback_data="weapon:buy:" + weapon
        ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="menu:shop"
    ))

    caption = (
        game_header(f"{info['emoji']} {weapon}")
        + f"💥 قدرت تخریب: <b>{info['damage'][0]} تا {info['damage'][1]}</b>\n"
        + f"🎯 مهمات: <b>{'نامحدود' if not info['ammo'] else 'مصرفی'}</b>\n"
        + f"📝 {escape(info['description'])}"
    )
    send_asset_card(chat_id, info["image"], caption, kb, uid)


def skin_callback(call, data, uid):
    action = data[1] if len(data) > 1 else ""

    if action == "menu":
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "skin:menu")
        skin_menu(call.message.chat.id, uid)
        return

    if action == "gun":
        try:
            index = int(data[2])
            if not 1 <= index <= len(SKIN_WEAPONS):
                raise ValueError
        except (IndexError, ValueError):
            bot.answer_callback_query(call.id, "تفنگ نامعتبر است.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, f"skin:gun:{index}")
        skin_gun_page(call.message.chat.id, uid, index)
        return

    if action == "mine":
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "skin:mine")
        skin_mine_page(call.message.chat.id, uid)
        return

    if action == "owned":
        try:
            index = int(data[2])
        except (IndexError, ValueError):
            bot.answer_callback_query(call.id, "صفحه نامعتبر است.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        skin_mine_page(call.message.chat.id, uid, index)
        return

    if action == "view":
        key = data[2] if len(data) > 2 else ""
        if key not in SKIN_CATALOG:
            bot.answer_callback_query(call.id, "اسکین پیدا نشد.", show_alert=True)
            return

        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, f"skin:detail:{key}")
        show_skin_detail(call.message.chat.id, uid, key)
        return

    if action == "buy":
        key = data[2] if len(data) > 2 else ""
        item = SKIN_CATALOG.get(key)
        if not item:
            bot.answer_callback_query(call.id, "اسکین نامعتبر است.", show_alert=True)
            return

        try:
            with closing(db()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                player = conn.execute(
                    "SELECT gems FROM players WHERE user_id=?", (uid,)
                ).fetchone()

                if not player or int(player["gems"]) < item["price"]:
                    conn.rollback()
                    bot.answer_callback_query(call.id, "جم کافی نداری.", show_alert=True)
                    return

                now = time.time()
                conn.execute(
                    """INSERT OR IGNORE INTO weapon_skin_stock
                       (month_key, skin_key, sold_count, restock_at, edition_counter)
                       VALUES('limited-v1', ?, 0, 0, 0)""",
                    (key,)
                )
                stock = conn.execute(
                    """SELECT sold_count, restock_at, edition_counter
                       FROM weapon_skin_stock
                       WHERE month_key='limited-v1' AND skin_key=?""",
                    (key,)
                ).fetchone()

                if int(stock["sold_count"]) >= 1 and float(stock["restock_at"] or 0) > now:
                    days = max(1, int((float(stock["restock_at"]) - now + 86399) // 86400))
                    conn.rollback()
                    bot.answer_callback_query(
                        call.id,
                        f"این اسکین {days} روز دیگر شارژ می‌شود.",
                        show_alert=True
                    )
                    return

                edition_no = int(stock["edition_counter"] or 0) + 1

                conn.execute(
                    "UPDATE players SET gems=gems-? WHERE user_id=?",
                    (item["price"], uid)
                )
                conn.execute(
                    """INSERT INTO weapon_skin_inventory
                       (user_id, skin_key, acquired_at, edition_no)
                       VALUES(?,?,?,?)""",
                    (uid, key, now, edition_no)
                )
                conn.execute(
                    """UPDATE weapon_skin_stock
                       SET sold_count=1, restock_at=?, edition_counter=?
                       WHERE month_key='limited-v1' AND skin_key=?""",
                    (now + 16 * 86400, edition_no, key)
                )
                conn.commit()

        except Exception:
            log.exception("skin purchase database transaction failed")
            try:
                conn.rollback()
            except Exception:
                pass
            bot.answer_callback_query(
                call.id, "خرید انجام نشد؛ دوباره تلاش کن.", show_alert=True
            )
            return

        bot.answer_callback_query(call.id, "🎉 اسکین کمیاب با موفقیت به کلکسیونت اضافه شد!")
        skin_mine_page(call.message.chat.id, uid)
        return

    if action == "equip":
        try:
            inventory_id = int(data[2])
        except (IndexError, ValueError):
            bot.answer_callback_query(call.id, "شناسه نامعتبر است.", show_alert=True)
            return

        with closing(db()) as conn:
            row = conn.execute(
                "SELECT skin_key FROM weapon_skin_inventory WHERE id=? AND user_id=?",
                (inventory_id, uid)
            ).fetchone()
            player = conn.execute(
                "SELECT weapon FROM players WHERE user_id=?", (uid,)
            ).fetchone()
            item = SKIN_CATALOG.get(row["skin_key"]) if row else None

            if not item or not player or player["weapon"] != item["weapon"]:
                bot.answer_callback_query(
                    call.id,
                    "برای تجهیز، باید همان تفنگ را در دست داشته باشی.",
                    show_alert=True
                )
                return

            conn.execute(
                "INSERT INTO player_weapon_skin(user_id,weapon_key,inventory_id) VALUES(?,?,?) "
                "ON CONFLICT(user_id,weapon_key) DO UPDATE SET inventory_id=excluded.inventory_id",
                (uid, item["weapon"], inventory_id)
            )
            conn.commit()

        bot.answer_callback_query(call.id, "اسکین روی تفنگت فعال شد!")
        skin_mine_page(call.message.chat.id, uid)
        return

    if action == "gift":
        try:
            inventory_id = int(data[2])
        except (IndexError, ValueError):
            bot.answer_callback_query(call.id, "شناسه نامعتبر است.", show_alert=True)
            return

        with closing(db()) as conn:
            row = conn.execute(
                "SELECT id FROM weapon_skin_inventory WHERE id=? AND user_id=? AND gifted_once=0",
                (inventory_id, uid)
            ).fetchone()

            if not row:
                bot.answer_callback_query(
                    call.id, "این اسکین قابل انتقال نیست یا قبلاً هدیه شده.",
                    show_alert=True
                )
                return

            conn.execute(
                "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload=excluded.payload,updated_at=excluded.updated_at",
                (uid, "skin_gift", str(inventory_id), time.time())
            )
            conn.commit()

        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"شناسه عددی بازیکنی را بفرست که می‌خواهی اسکین #{inventory_id} را به او هدیه بدهی. انتقال برگشت‌ناپذیر است."
        )
        return

    bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)


def start_animal_mission(call, difficulty):
    uid = call.from_user.id

    if difficulty not in ANIMAL_MISSION_TYPES:
        bot.answer_callback_query(
            call.id, "نوع مأموریت نامعتبر است.", show_alert=True
        )
        return

    label, chance, duration = ANIMAL_MISSION_TYPES[difficulty]
    now = time.time()

    try:
        with closing(db()) as conn:
            conn.execute("BEGIN IMMEDIATE")

            player = conn.execute(
                "SELECT level FROM players WHERE user_id=?", (uid,)
            ).fetchone()

            if not player:
                conn.rollback()
                bot.answer_callback_query(
                    call.id, "حساب بازیکن پیدا نشد.", show_alert=True
                )
                return

            if difficulty == "legendary" and int(player["level"]) < 80:
                conn.rollback()
                bot.answer_callback_query(
                    call.id,
                    "برای مأموریت افسانه‌ای باید حداقل سطح ۸۰ داشته باشی.",
                    show_alert=True
                )
                return

            active = conn.execute(
                "SELECT id FROM animal_missions "
                "WHERE user_id=? AND status IN ('running','ready','awaiting_replace') "
                "LIMIT 1",
                (uid,)
            ).fetchone()

            if active:
                conn.rollback()
                bot.answer_callback_query(
                    call.id,
                    "هنوز مأموریت قبلی‌ات تعیین تکلیف نشده است.",
                    show_alert=True
                )
                return

            conn.execute(
                "INSERT INTO animal_missions "
                "(user_id,difficulty,started_at,completes_at,status) "
                "VALUES(?,?,?,?, 'running')",
                (uid, difficulty, now, now + duration)
            )
            conn.commit()

    except sqlite3.IntegrityError:
        bot.answer_callback_query(
            call.id,
            "یک مأموریت فعال داری؛ ابتدا نتیجه آن را مشخص کن.",
            show_alert=True
        )
        return
    except Exception:
        log.exception("Starting animal mission failed")
        bot.answer_callback_query(
            call.id, "شروع مأموریت انجام نشد؛ دوباره تلاش کن.",
            show_alert=True
        )
        return

    bot.answer_callback_query(call.id, "🧭 مأموریت با موفقیت آغاز شد!")
    nav_save(call.message.chat.id, uid, "animal:home", push=False)
    show_animal_home(call.message.chat.id, uid)



def process_animal_missions():
    now = time.time()

    try:
        with closing(db()) as conn:
            conn.execute("BEGIN IMMEDIATE")

            due = conn.execute(
                "SELECT id, user_id, difficulty FROM animal_missions "
                "WHERE status='running' AND completes_at<=?",
                (now,)
            ).fetchall()

            for mission in due:
                uid = int(mission["user_id"])
                difficulty = mission["difficulty"]
                mission_info = ANIMAL_MISSION_TYPES.get(difficulty)

                player = conn.execute(
                    "SELECT level FROM players WHERE user_id=?", (uid,)
                ).fetchone()

                reward = ""
                if mission_info and player:
                    _, chance, _ = mission_info

                    if random.random() < chance:
                        if difficulty == "legendary":
                            reward = "phoenix"
                        else:
                            eligible = [
                                key for key, info in ANIMAL_DATA.items()
                                if int(info[1]) <= int(player["level"])
                                and key != "phoenix"
                            ]
                            if eligible:
                                reward = random.choice(eligible)

                if reward:
                    owned = conn.execute(
                        "SELECT 1 FROM player_animals WHERE user_id=?",
                        (uid,)
                    ).fetchone()

                    if owned:
                        status = "awaiting_replace"
                        result = (
                            "👑 <b>⚜️ مأموریت با موفقیت پایان یافت ⚜️</b>\n"
                            "━━━━━━━━━━━━━━━━━━\n"
                            "🎉 یک حیوان جدید پیدا کردی!\n"
                            f"🐾 حیوان: <b>{escape(ANIMAL_DATA[reward][0])}</b>\n"
                            "🔄 برای جایگزینی حیوان فعلی تصمیم بگیر.\n"
                            "━━━━━━━━━━━━━━━━━━"
                        )
                    else:
                        status = "ready"
                        result = (
                            "👑 <b>⚜️ مأموریت با موفقیت پایان یافت ⚜️</b>\n"
                            "━━━━━━━━━━━━━━━━━━\n"
                            "🎉 گنجینهٔ قلمرو به تو لبخند زد!\n"
                            f"🐾 حیوان تازه: <b>{escape(ANIMAL_DATA[reward][0])}</b>\n"
                            "✨ حیوانت آماده دریافت است.\n"
                            "━━━━━━━━━━━━━━━━━━"
                        )
                else:
                    status = "ready"
                    result = (
                        "🧭 <b>پایان مأموریت</b>\n"
                        "━━━━━━━━━━━━━━━━━━\n"
                        "🍃 این بار حیوانی پیدا نشد.\n"
                        "🔥 جنگجوی واقعی دوباره تلاش می‌کند!\n"
                        "━━━━━━━━━━━━━━━━━━"
                    )

                conn.execute(
                    "UPDATE animal_missions SET status=?, reward_species=?, "
                    "result_text=?, resolved_at=0 WHERE id=? AND status='running'",
                    (status, reward, result, mission["id"])
                )

            conn.commit()

        # فقط ارسال موفق اعلان ثبت می‌شود؛ در صورت شکست، اجرای بعدی دوباره تلاش می‌کند.
        with closing(db()) as conn:
            pending = conn.execute(
                "SELECT id, user_id, result_text FROM animal_missions "
                "WHERE status IN ('ready','awaiting_replace') "
                "AND notified_at=0 AND resolved_at=0"
            ).fetchall()

        for item in pending:
            try:
                bot.send_message(int(item["user_id"]), item["result_text"])
            except Exception:
                log.warning(
                    "Could not send animal mission result to user %s; will retry",
                    item["user_id"]
                )
                continue

            with closing(db()) as conn:
                conn.execute(
                    "UPDATE animal_missions SET notified_at=? "
                    "WHERE id=? AND notified_at=0 AND resolved_at=0",
                    (time.time(), item["id"])
                )
                conn.commit()

    except Exception:
        log.exception("Animal mission processing failed")


def show_animal_missions(chat_id, uid):
    kb = types.InlineKeyboardMarkup(row_width=2)
    missions = [
        ("easy", "🟢 آسان | ۱ ساعت | شانس ۱۰٪"),
        ("medium", "🟡 متوسط | ۳ ساعت | شانس ۲۰٪"),
        ("hard", "🔴 سخت | ۶ ساعت | شانس ۳۰٪"),
        ("legendary", "✨ افسانه‌ای | ۱۲ ساعت | شانس ۵٪ ققنوس"),
    ]
    for key, label in missions:
        kb.add(types.InlineKeyboardButton(
            label, callback_data="animal:start:" + key
        ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت", callback_data="animal:home"
    ))

    sent = ui_send_text(
        chat_id,
        game_header(
            "🧭 مأموریت‌های حیوانات",
            "یک مأموریت انتخاب کن."
        )
        + "⏳ زمان مأموریت حتی هنگام آفلاین بودن ادامه دارد.\n"
        + "⚠️ پس از شروع، امکان لغو وجود ندارد.\n"
        + "✨ مأموریت افسانه‌ای فقط برای سطح ۸۰ به بالا است.",
        reply_markup=kb
    )
    register_ui_owner(chat_id, sent.message_id, uid)


def show_animal_defense(chat_id, uid):
    with closing(db()) as conn:
        animal = conn.execute(
            "SELECT species, level FROM player_animals WHERE user_id=?",
            (uid,)
        ).fetchone()

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به حیوان من", callback_data="animal:home"
    ))

    if not animal or animal["species"] not in ANIMAL_DATA:
        body = (
            game_header("🛡️ وضعیت دفاع حیوان") +
            "هنوز حیوانی نداری. ابتدا از بخش مأموریت‌ها حیوان به‌دست بیاور."
        )
    else:
        species = animal["species"]
        level = int(animal["level"])
        info = ANIMAL_DATA[species]
        base_defense = int(info[3])
        upgrade_bonus = (level - 1) * ANIMAL_DEFENSE_PER_LEVEL
        total_defense = animal_defense(species, level)

        body = (
            game_header("🛡️ وضعیت دفاع حیوان") +
            f"🐾 حیوان: <b>{escape(info[0])}</b>\n"
            f"⭐ سطح: <b>{level}/{ANIMAL_MAX_LEVEL}</b>\n"
            f"🛡️ دفاع پایه: <b>{base_defense}%</b>\n"
            f"⬆️ افزایش ارتقاها: <b>+{upgrade_bonus}%</b>\n"
            f"🔰 دفاع نهایی: <b>{total_defense}%</b>\n\n"
            "این مقدار از آسیب حملهٔ دریافتی کم می‌کند؛ حیوان مدافع ضدحمله نمی‌زند."
        )

    sent = ui_send_text(chat_id, body, reply_markup=kb)
    register_ui_owner(chat_id, sent.message_id, uid)


def show_animal_home(chat_id, uid):
    with closing(db()) as conn:
        animal = conn.execute(
            "SELECT species, level FROM player_animals WHERE user_id=?",
            (uid,)
        ).fetchone()
        mission = conn.execute(
            "SELECT id, difficulty, completes_at, status, reward_species, result_text "
            "FROM animal_missions WHERE user_id=? "
            "AND status IN ('running', 'ready', 'awaiting_replace') "
            "ORDER BY id DESC LIMIT 1",
            (uid,)
        ).fetchone()
        combat = conn.execute(
            "SELECT attacks_left, cooldown_until FROM animal_combat_state "
            "WHERE user_id=?",
            (uid,)
        ).fetchone()
        phrase = conn.execute(
            "SELECT active_phrase FROM animal_attack_phrases WHERE user_id=?",
            (uid,)
        ).fetchone()

    kb = types.InlineKeyboardMarkup(row_width=2)

    if animal and animal["species"] in ANIMAL_DATA:
        species = animal["species"]
        level = int(animal["level"])
        info = ANIMAL_DATA[species]
        defense = animal_defense(species, level)
        damage = animal_damage(species)

        body = (
            game_header("👹 دیو حیوان من") +
            f"🐾 حیوان: <b>{escape(info[0])}</b>\n"
            f"⭐ سطح: <b>{level}/{ANIMAL_MAX_LEVEL}</b>\n"
            f"⚔️ قدرت حمله: <b>{damage}</b>\n"
            f"🛡️ قدرت دفاع: <b>{defense}%</b>\n"
        )
        if level < ANIMAL_MAX_LEVEL:
            cost = animal_upgrade_cost(species, level)
            body += f"\n⬆️ هزینه ارتقای بعدی: <b>{fmt_num(cost)} روح</b>\n"
    else:
        body = (
            game_header("👹 دیو حیوان من") +
            "هنوز حیوانی نداری.\n"
            "برای به‌دست‌آوردن حیوان، مأموریت انجام بده."
        )

    if animal and animal["species"] in ANIMAL_DATA:
        now = time.time()
        attacks_left = int(combat["attacks_left"]) if combat else 2
        cooldown_until = float(combat["cooldown_until"] or 0) if combat else 0

        if cooldown_until > now:
            remaining = int(cooldown_until - now)
            minutes, seconds = divmod(remaining, 60)
            body += (
                f"\n\n⏳ <b>استراحت حیوان</b>\n"
                f"زمان باقی‌مانده: <b>{minutes} دقیقه و {seconds} ثانیه</b>"
            )
        else:
            if attacks_left <= 0:
                attacks_left = ANIMAL_ATTACKS_PER_CYCLE
            body += f"\n\n🎯 حملهٔ باقی‌مانده: <b>{attacks_left} از ۲</b>"

        if phrase and phrase["active_phrase"]:
            body += f"\n🔐 عبارت فعال: <code>{escape(phrase['active_phrase'])}</code>"
        else:
            body += "\n🔐 هنوز عبارت حمله تنظیم نکرده‌ای."

    if mission:
        mission_id = int(mission["id"])
        status = mission["status"]

        if status == "running":
            remaining = max(
                0, int(float(mission["completes_at"]) - time.time())
            )
            minutes, seconds = divmod(remaining, 60)
            body += (
                f"\n\n⏳ <b>مأموریت فعال</b>\n"
                f"زمان باقی‌مانده: {minutes} دقیقه و {seconds} ثانیه"
            )

        elif status == "awaiting_replace":
            body += (
                "\n\n" + (mission["result_text"] or "حیوان جدید آماده است.")
                + "\nآیا حیوان جدید جایگزین حیوان فعلی شود؟"
            )
            kb.row(
                types.InlineKeyboardButton(
                    "بله، جایگزین کن",
                    callback_data=f"animal:replace:{mission_id}"
                ),
                types.InlineKeyboardButton(
                    "خیر",
                    callback_data=f"animal:keep:{mission_id}"
                )
            )

        elif status == "ready":
            if mission["reward_species"] in ANIMAL_DATA:
                body += (
                    "\n\n" + (mission["result_text"] or "حیوان جدید آماده دریافت است.")
                )
                kb.add(types.InlineKeyboardButton(
                    "🎁 دریافت حیوان",
                    callback_data=f"animal:claim:{mission_id}"
                ))
            else:
                body += "\n\n" + (
                    mission["result_text"] or "مأموریت به پایان رسید."
                )
                kb.add(types.InlineKeyboardButton(
                    "بستن نتیجه",
                    callback_data=f"animal:close:{mission_id}"
                ))

    kb.row(
        types.InlineKeyboardButton(
            "🧭 مأموریت‌های حیوانات", callback_data="animal:missions"
        ),
        types.InlineKeyboardButton(
            "⬆️ ارتقای حیوان", callback_data="animal:upgrade"
        )
    )
    kb.row(
        types.InlineKeyboardButton(
            "⚔️ حمله حیوان", callback_data="animal:attack"
        ),
        types.InlineKeyboardButton(
            "🛡️ وضعیت دفاع", callback_data="animal:defense"
        )
    )
    kb.add(types.InlineKeyboardButton(
        "🔐 عبارت حمله", callback_data="animal:phrase"
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="nav:back"
    ))

    sent = ui_send_text(chat_id, body, reply_markup=kb)
    register_ui_owner(chat_id, sent.message_id, uid)

def buy_armor(call, key, uid):
    spec = ARMOR_TYPES.get(key)
    if not spec:
        bot.answer_callback_query(call.id, "زره نامعتبر است.", show_alert=True)
        return
    field = spec["currency"]
    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT souls, gems, armor FROM players WHERE user_id=?", (uid,)
        ).fetchone()
        if row is None:
            conn.rollback()
            bot.answer_callback_query(call.id, "بازیکن پیدا نشد.", show_alert=True)
            return
        if (row["armor"] or "خرقه کهنه") == spec["name"]:
            conn.rollback()
            bot.answer_callback_query(call.id, "این زره همین حالا فعال است.", show_alert=True)
            return
        if int(row[field]) < spec["price"]:
            conn.rollback()
            currency = "جم" if field == "gems" else "روح"
            bot.answer_callback_query(
                call.id, f"برای خرید {fmt_num(spec['price'])} {currency} لازم داری.",
                show_alert=True
            )
            return
        conn.execute(
            f"UPDATE players SET {field}={field}-?, armor=? WHERE user_id=?",
            (spec["price"], spec["name"], uid)
        )
        conn.commit()
    bot.answer_callback_query(call.id, f"🛡️ زره {spec['name']} با موفقیت فعال شد!")
    nav_save(call.message.chat.id, uid, "section:armor", push=False)
    send_section(call.message.chat.id, "armor", uid)


@bot.callback_query_handler(func=lambda c: c.data.startswith(("section:", "ammo:", "farm:", "clan:", "weapon:", "crop:", "soldier:", "health:", "food:", "land:", "clanwar:", "skin:", "animal:", "armor:", "gem_bank:")))
@in_place_ui_callback
def expansion_callback(call):
    data = call.data.split(":")
    uid = call.from_user.id
    if data[:2] != ["clan", "succession"] and not (data[0] == "gem_bank" and len(data) > 1):
        get_player(call.from_user)
    if data[0] == "gem_bank" and len(data) > 1:
        action = data[1]

        if call.message.chat.type != "private":
            bot.answer_callback_query(call.id, "این پنل فقط در گفت‌وگوی خصوصی فعال است.", show_alert=True)
            return

        if action == "sell":
            if not is_gem_seller(uid):
                bot.answer_callback_query(call.id, "دسترسی فروش نداری.", show_alert=True)
                return
            with closing(db()) as conn:
                conn.execute(
                    "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                    "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
                    (uid, "admin_gem_sell_player", "", time.time())
                )
                conn.commit()
            bot.send_message(call.message.chat.id, "🆔 شناسه عددی بازیکنی را که می‌خواهی به او جم بفروشی بفرست.\nبرای لغو: /cancel")
            bot.answer_callback_query(call.id)
            return

        if action == "credit":
            if uid != OWNER_ADMIN_ID:
                bot.answer_callback_query(call.id, "فقط مدیر اصلی می‌تواند اعتبار تخصیص دهد.", show_alert=True)
                return
            with closing(db()) as conn:
                conn.execute(
                    "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                    "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
                    (uid, "admin_gem_credit_target", "", time.time())
                )
                conn.commit()
            bot.send_message(call.message.chat.id, "🆔 شناسه عددی ادمین فروشنده را بفرست.\nبرای لغو: /cancel")
            bot.answer_callback_query(call.id)
            return

        if action == "debit":
            if uid != OWNER_ADMIN_ID:
                bot.answer_callback_query(call.id, "فقط مدیر اصلی دسترسی دارد.", show_alert=True)
                return
            with closing(db()) as conn:
                conn.execute(
                    "INSERT INTO user_states(user_id,state,payload,updated_at) VALUES(?,?,?,?) "
                    "ON CONFLICT(user_id) DO UPDATE SET state=excluded.state,payload='',updated_at=excluded.updated_at",
                    (uid, "admin_gem_debit_target", "", time.time())
                )
                conn.commit()
            bot.send_message(
                call.message.chat.id,
                "🆔 شناسه عددی فروشنده را بفرست.\nبرای لغو: /cancel"
            )
            bot.answer_callback_query(call.id)
            return

        if action == "history":
            if not is_gem_seller(uid):
                bot.answer_callback_query(call.id, "دسترسی نداری.", show_alert=True)
                return
            with closing(db()) as conn:
                rows = conn.execute(
                    "SELECT amount, player_id, created_at FROM admin_gem_transactions "
                    "WHERE admin_id=? AND action='sale' ORDER BY id DESC LIMIT 15",
                    (uid,)
                ).fetchall()
            lines = [game_header("تاریخچه فروش جم", "۱۵ تراکنش اخیر فروشنده").rstrip(), "━━━━━━━━━━━━━━━━━━"]
            for row in rows:
                when = time.strftime("%Y/%m/%d %H:%M", time.localtime(row["created_at"]))
                lines.append(
                    f"💎 {fmt_num(row['amount'])} جم ← بازیکن <code>{row['player_id']}</code>\n"
                    f"🕒 {when}"
                )
            if not rows:
                lines.append("هنوز فروشی ثبت نشده است.")
            bot.send_message(call.message.chat.id, "\n".join(lines), parse_mode="HTML")
            bot.answer_callback_query(call.id)
            return

        if action == "overview":
            if uid != OWNER_ADMIN_ID:
                bot.answer_callback_query(call.id, "فقط مدیر اصلی دسترسی دارد.", show_alert=True)
                return
            with closing(db()) as conn:
                rows = conn.execute(
                    "SELECT admin_id, balance, total_received, total_sold "
                    "FROM admin_gem_wallets WHERE admin_id != ? ORDER BY admin_id",
                    (OWNER_ADMIN_ID,)
                ).fetchall()
            tx_rows = conn.execute(
                """SELECT admin_id, actor_id, action, amount, player_id,
                          created_at, note
                   FROM admin_gem_transactions
                   ORDER BY id DESC LIMIT 30"""
            ).fetchall()

            total_balance = sum(int(r["balance"]) for r in rows)
            total_received = sum(int(r["total_received"]) for r in rows)
            total_sold = sum(int(r["total_sold"]) for r in rows)

            lines = [
                game_header("گزارش بانک جم", "وضعیت اعتبار و عملکرد فروشندگان").rstrip(),
                "━━━━━━━━━━━━━━━━━━",
                f"💎 اعتبار تخصیص‌یافته: <b>{fmt_num(total_received)}</b> جم",
                f"💰 اعتبار باقی‌مانده: <b>{fmt_num(total_balance)}</b> جم",
                f"📤 مجموع فروش ثبت‌شده: <b>{fmt_num(total_sold)}</b> جم",
                "━━━━━━━━━━━━━━━━━━",
                "<b>وضعیت فروشنده‌ها:</b>"
            ]

            for row in rows:
                lines.append(
                    f"🛡 <code>{row['admin_id']}</code>\n"
                    f"💰 مانده: <b>{fmt_num(row['balance'])}</b> | "
                    f"📥 دریافتی: <b>{fmt_num(row['total_received'])}</b>\n"
                    f"📤 فروش: <b>{fmt_num(row['total_sold'])}</b>"
                )

            if not rows:
                lines.append("هنوز برای هیچ فروشنده‌ای اعتباری ثبت نشده است.")

            lines.extend(["━━━━━━━━━━━━━━━━━━", "<b>۳۰ تراکنش اخیر مدیران:</b>"])
            action_names = {
                "credit": "تخصیص اعتبار",
                "debit": "کاهش اعتبار",
                "sale": "فروش جم",
                "receipt_approval": "تأیید رسید",
                "manual_add": "افزایش مستقیم مالک",
                "manual_remove": "کاهش مستقیم مالک",
            }
            for tx in tx_rows:
                when = time.strftime("%Y/%m/%d %H:%M", time.localtime(tx["created_at"]))
                target = (
                    f" | بازیکن <code>{tx['player_id']}</code>"
                    if tx["player_id"] is not None else ""
                )
                note = f"\n{tx['note']}" if tx["note"] else ""
                label = action_names.get(tx["action"], tx["action"])
                lines.append(
                    f"• {label}: <b>{fmt_num(tx['amount'])} جم</b>\n"
                    f"مدیر: <code>{tx['admin_id']}</code> | "
                    f"انجام‌دهنده: <code>{tx['actor_id']}</code>{target}\n"
                    f"🕒 {when}{note}"
                )
            if not tx_rows:
                lines.append("هنوز تراکنشی ثبت نشده است.")

            bot.send_message(
                call.message.chat.id, "\n".join(lines), parse_mode="HTML"
            )
            bot.answer_callback_query(call.id)
            return

        bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
        return

    if data[0] == "animal" and len(data) > 1:
        action = data[1]

        if action == "attack":
            with closing(db()) as conn:
                animal = conn.execute(
                    "SELECT species FROM player_animals WHERE user_id=?",
                    (uid,)
                ).fetchone()
                phrase = conn.execute(
                    "SELECT active_phrase FROM animal_attack_phrases WHERE user_id=?",
                    (uid,)
                ).fetchone()

            if not animal:
                bot.answer_callback_query(
                    call.id, "ابتدا باید حیوان داشته باشی.",
                    show_alert=True
                )
                return

            if not phrase or not phrase["active_phrase"]:
                bot.answer_callback_query(
                    call.id, "ابتدا از بخش عبارت حمله، عبارت اختصاصی‌ات را تنظیم و تأیید کن.",
                    show_alert=True
                )
                return

            text = (
                "⚔️ <b>حمله با حیوان</b>\n\n"
                f"🔐 عبارت فعال تو: <code>{escape(phrase['active_phrase'])}</code>\n\n"
                "برای حمله در گروه، روی پیام بازیکن موردنظر ریپلای کن "
                "و همین عبارت را دقیقاً ارسال کن.\n"
                "هر نوبت ۲ حمله داری؛ پس از حملهٔ دوم، حیوان ۳۰ دقیقه استراحت می‌کند.\n"
                "سرقت فقط از کیف پول روح بازیکن انجام می‌شود، نه خزانه."
            )
            nav_save(call.message.chat.id, uid, "animal:attack")
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton(
                "🔙 بازگشت", callback_data="nav:back"
            ))
            sent = ui_send_text(
                call.message.chat.id, text, reply_markup=kb
            )
            register_ui_owner(call.message.chat.id, sent.message_id, uid)
            bot.answer_callback_query(call.id)
            return

        if action == "phrase":
            with closing(db()) as conn:
                animal = conn.execute(
                    "SELECT species FROM player_animals WHERE user_id=?",
                    (uid,)
                ).fetchone()

            if not animal:
                bot.answer_callback_query(
                    call.id, "ابتدا باید یک حیوان داشته باشی.",
                    show_alert=True
                )
                return

            try:
                bot.send_message(
                    uid,
                    "🔐 <b>تنظیم عبارت حمله</b>\n\n"
                    "عبارت دلخواهت را بفرست. طول آن باید ۳ تا ۳۰ کاراکتر باشد.\n"
                    "عبارت باید بین بازیکنان یکتا باشد.\n"
                    "عبارت قبلی تا زمان تأیید عبارت جدید فعال می‌ماند.\n\n"
                    "برای انصراف، /cancel را بفرست."
                )
            except Exception:
                bot.answer_callback_query(
                    call.id,
                    "ابتدا ربات را در گفت‌وگوی خصوصی /start کن.",
                    show_alert=True
                )
                return

            with closing(db()) as conn:
                conn.execute(
                    "INSERT INTO user_states(user_id,state,payload,updated_at) "
                    "VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET "
                    "state=excluded.state,payload='',updated_at=excluded.updated_at",
                    (uid, "animal_phrase_input", "", time.time())
                )
                conn.commit()

            bot.answer_callback_query(call.id, "پیام خصوصی ارسال شد.")
            return

        if action == "phrase_confirm":
            try:
                with closing(db()) as conn:
                    conn.execute("BEGIN IMMEDIATE")

                    owned = conn.execute(
                        "SELECT 1 FROM player_animals WHERE user_id=?",
                        (uid,)
                    ).fetchone()

                    if not owned:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "برای فعال‌سازی عبارت باید حیوان داشته باشی.",
                            show_alert=True
                        )
                        return

                    row = conn.execute(
                        "SELECT pending_phrase FROM animal_attack_phrases "
                        "WHERE user_id=?",
                        (uid,)
                    ).fetchone()

                    if not row or not row["pending_phrase"]:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "عبارت در انتظار تأیید پیدا نشد.",
                            show_alert=True
                        )
                        return

                    phrase = row["pending_phrase"]
                    duplicate = conn.execute(
                        "SELECT user_id FROM animal_attack_phrases "
                        "WHERE user_id<>? AND "
                        "(active_phrase=? OR pending_phrase=?) LIMIT 1",
                        (uid, phrase, phrase)
                    ).fetchone()

                    if duplicate:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "این عبارت قبلاً توسط بازیکن دیگری انتخاب شده است.",
                            show_alert=True
                        )
                        return

                    conn.execute(
                        "UPDATE animal_attack_phrases "
                        "SET active_phrase=pending_phrase, pending_phrase=NULL, "
                        "updated_at=? WHERE user_id=?",
                        (time.time(), uid)
                    )
                    conn.commit()

                bot.answer_callback_query(call.id, "عبارت حمله فعال شد.")
                bot.edit_message_text(
                    "✅ عبارت حمله با موفقیت فعال شد:\n"
                    f"<code>{escape(phrase)}</code>",
                    call.message.chat.id,
                    call.message.message_id
                )
            except Exception:
                log.exception("Animal phrase confirmation failed")
                bot.answer_callback_query(
                    call.id, "فعال‌سازی انجام نشد؛ دوباره تلاش کن.",
                    show_alert=True
                )
            return

        if action == "phrase_cancel":
            with closing(db()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "UPDATE animal_attack_phrases SET pending_phrase=NULL, "
                    "updated_at=? WHERE user_id=?",
                    (time.time(), uid)
                )
                conn.execute(
                    "DELETE FROM user_states WHERE user_id=? AND state=?",
                    (uid, "animal_phrase_input")
                )
                conn.commit()

            bot.answer_callback_query(call.id, "عبارت جدید لغو شد.")
            bot.edit_message_text(
                "❌ تنظیم عبارت جدید لغو شد. عبارت قبلی همچنان فعال است.",
                call.message.chat.id,
                call.message.message_id
            )
            return

        if action == "missions":
            bot.answer_callback_query(call.id)
            nav_save(call.message.chat.id, uid, "animal:missions")
            show_animal_missions(call.message.chat.id, uid)
            return

        if action == "start" and len(data) == 3:
            start_animal_mission(call, data[2])
            return

        if action == "home":
            bot.answer_callback_query(call.id)
            nav_save(call.message.chat.id, uid, "animal:home")
            show_animal_home(call.message.chat.id, uid)
            return

        if action == "defense":
            bot.answer_callback_query(call.id)
            nav_save(call.message.chat.id, uid, "animal:defense")
            show_animal_defense(call.message.chat.id, uid)
            return

        if action == "upgrade":
            try:
                with closing(db()) as conn:
                    conn.execute("BEGIN IMMEDIATE")

                    animal = conn.execute(
                        "SELECT species, level FROM player_animals WHERE user_id=?",
                        (uid,)
                    ).fetchone()

                    if not animal or animal["species"] not in ANIMAL_DATA:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "هنوز حیوانی نداری.", show_alert=True
                        )
                        return

                    species = animal["species"]
                    level = int(animal["level"])

                    if level >= ANIMAL_MAX_LEVEL:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "حیوان به حداکثر سطح ۴۰ رسیده است.",
                            show_alert=True
                        )
                        return

                    cost = animal_upgrade_cost(species, level)

                    cur = conn.execute(
                        "UPDATE players SET souls=souls-? "
                        "WHERE user_id=? AND souls>=?",
                        (cost, uid, cost)
                    )

                    if cur.rowcount != 1:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "موجودی روح برای این ارتقا کافی نیست.",
                            show_alert=True
                        )
                        return

                    cur = conn.execute(
                        "UPDATE player_animals SET level=level+1 "
                        "WHERE user_id=? AND species=? AND level=?",
                        (uid, species, level)
                    )

                    if cur.rowcount != 1:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "ارتقا انجام نشد؛ دوباره تلاش کن.",
                            show_alert=True
                        )
                        return

                    conn.commit()

                bot.answer_callback_query(
                    call.id,
                    f"👑 ارتقای حیوان موفق بود! هزینه: {fmt_num(cost)} روح",
                    show_alert=True
                )
                nav_save(
                    call.message.chat.id, uid, "animal:home", push=False
                )
                show_animal_home(call.message.chat.id, uid)
            except Exception:
                log.exception("Animal upgrade failed")
                bot.answer_callback_query(
                    call.id, "ارتقا ناموفق بود؛ دوباره تلاش کن.",
                    show_alert=True
                )
            return

        if action in ("claim", "replace", "keep", "close") and len(data) == 3:
            try:
                mission_id = int(data[2])
                now = time.time()

                with closing(db()) as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    mission = conn.execute(
                        "SELECT id, reward_species, status FROM animal_missions "
                        "WHERE id=? AND user_id=?",
                        (mission_id, uid)
                    ).fetchone()

                    if not mission:
                        conn.rollback()
                        bot.answer_callback_query(
                            call.id, "این نتیجه متعلق به تو نیست یا پیدا نشد.",
                            show_alert=True
                        )
                        return

                    reward = mission["reward_species"]
                    status = mission["status"]

                    if action == "claim":
                        if status != "ready" or reward not in ANIMAL_DATA:
                            conn.rollback()
                            bot.answer_callback_query(
                                call.id, "این جایزه دیگر قابل دریافت نیست.",
                                show_alert=True
                            )
                            return

                        owned = conn.execute(
                            "SELECT 1 FROM player_animals WHERE user_id=?",
                            (uid,)
                        ).fetchone()

                        if owned:
                            conn.rollback()
                            bot.answer_callback_query(
                                call.id,
                                "حیوان فعلی داری؛ برای جایگزینی باید از گزینهٔ مربوط استفاده کنی.",
                                show_alert=True
                            )
                            return

                        conn.execute(
                            "INSERT INTO player_animals "
                            "(user_id, species, level, acquired_at) VALUES (?, ?, 1, ?)",
                            (uid, reward, now)
                        )
                        conn.execute(
                            "UPDATE animal_missions SET status='claimed', resolved_at=? "
                            "WHERE id=? AND user_id=? AND status='ready'",
                            (now, mission_id, uid)
                        )
                        message = "🎉 حیوان جدید با شکوه به قلمروت پیوست!"

                    elif action == "replace":
                        if status != "awaiting_replace" or reward not in ANIMAL_DATA:
                            conn.rollback()
                            bot.answer_callback_query(
                                call.id, "این جایگزینی دیگر معتبر نیست.",
                                show_alert=True
                            )
                            return

                        owned = conn.execute(
                            "SELECT 1 FROM player_animals WHERE user_id=?",
                            (uid,)
                        ).fetchone()

                        if not owned:
                            conn.rollback()
                            bot.answer_callback_query(
                                call.id, "حیوان فعلی پیدا نشد؛ صفحه را تازه کن.",
                                show_alert=True
                            )
                            return

                        conn.execute(
                            "UPDATE player_animals SET species=?, level=1, acquired_at=? "
                            "WHERE user_id=?",
                            (reward, now, uid)
                        )
                        conn.execute(
                            "UPDATE animal_missions SET status='claimed', resolved_at=? "
                            "WHERE id=? AND user_id=? AND status='awaiting_replace'",
                            (now, mission_id, uid)
                        )
                        message = "🐾 حیوان جدید جایگزین شد؛ ماجراجویی‌اش را از سطح ۱ آغاز می‌کند."

                    elif action == "keep":
                        if status != "awaiting_replace":
                            conn.rollback()
                            bot.answer_callback_query(
                                call.id, "این نتیجه دیگر قابل تغییر نیست.",
                                show_alert=True
                            )
                            return

                        conn.execute(
                            "UPDATE animal_missions SET status='declined', "
                            "reward_species='', resolved_at=? "
                            "WHERE id=? AND user_id=? AND status='awaiting_replace'",
                            (now, mission_id, uid)
                        )
                        message = "🛡 حیوان وفادار قبلی‌ات حفظ شد؛ جایزهٔ جدید دریافت نشد."

                    else:  # close
                        if status != "ready" or reward:
                            conn.rollback()
                            bot.answer_callback_query(
                                call.id, "این نتیجه قابل بستن نیست.",
                                show_alert=True
                            )
                            return

                        conn.execute(
                            "UPDATE animal_missions SET status='closed', resolved_at=? "
                            "WHERE id=? AND user_id=? AND status='ready' "
                            "AND reward_species=''",
                            (now, mission_id, uid)
                        )
                        message = "نتیجه مأموریت بسته شد."

                    conn.commit()

                bot.answer_callback_query(call.id, message, show_alert=True)
                nav_save(
                    call.message.chat.id, uid, "animal:home", push=False
                )
                show_animal_home(call.message.chat.id, uid)
                return

            except Exception:
                log.exception("Animal mission result action failed")
                bot.answer_callback_query(
                    call.id, "انجام عملیات ناموفق بود؛ دوباره تلاش کن.",
                    show_alert=True
                )
                return

    if data[0] == "skin":
        skin_callback(call, data, uid)
        return
    if data[0] == "armor" and len(data) == 3 and data[1] == "buy":
        buy_armor(call, data[2], uid)
        return
    if data[0] == "section":
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "section:" + data[1])
        send_section(call.message.chat.id, data[1], uid)
        return
    if data[0] == "weapon" and data[1] == "buy":
        buy_weapon(call, ":".join(data[2:])); return
    if data[0] == "weapon" and data[1] == "activate":
        weapon = ":".join(data[2:])
        if weapon not in WEAPONS:
            bot.answer_callback_query(call.id, "سلاح نامعتبر است.", show_alert=True)
            return
        with closing(db()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            player = conn.execute("SELECT weapon, ammo FROM players WHERE user_id=?", (uid,)).fetchone()
            owned = conn.execute(
                "SELECT 1 FROM weapon_inventory WHERE user_id=? AND weapon_key=?",
                (uid, weapon),
            ).fetchone()
            if not player or not owned:
                conn.rollback()
                bot.answer_callback_query(call.id, "این سلاح در انبار تو نیست.", show_alert=True)
                return
            if player["weapon"] == weapon:
                conn.rollback()
                bot.answer_callback_query(call.id, "این سلاح همین الان فعاله.", show_alert=True)
                return
            now = time.time()
            conn.execute(
                "INSERT OR IGNORE INTO weapon_inventory(user_id, weapon_key, acquired_at, ammo) VALUES(?,?,?,0)",
                (uid, player["weapon"], now),
            )
            conn.execute(
                "UPDATE weapon_inventory SET ammo=? WHERE user_id=? AND weapon_key=?",
                (int(player["ammo"] or 0), uid, player["weapon"]),
            )
            next_ammo = conn.execute(
                "SELECT ammo FROM weapon_inventory WHERE user_id=? AND weapon_key=?",
                (uid, weapon),
            ).fetchone()["ammo"]
            conn.execute(
                "UPDATE players SET weapon=?, ammo=? WHERE user_id=?",
                (weapon, int(next_ammo or 0), uid),
            )
            conn.commit()
        bot.answer_callback_query(call.id, "⚔️ سلاح با موفقیت فعال شد!")
        nav_save(call.message.chat.id, uid, "section:inventory", push=False)
        send_section(call.message.chat.id, "inventory", uid)
        return

    if data[0] == "weapon" and data[1] == "view":
        weapon = ":".join(data[2:])
        if weapon not in WEAPONS:
            bot.answer_callback_query(call.id, "سلاح پیدا نشد.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "weapon:detail:" + weapon)
        show_weapon_detail(call.message.chat.id, uid, weapon)
        return

    if data[0] == "ammo":
        qty = max(1, min(100, int(data[2])))
        with closing(db()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT souls,weapon,ammo FROM players WHERE user_id=?", (uid,)).fetchone()
            if not row:
                conn.rollback()
                bot.answer_callback_query(call.id, "بازیکن پیدا نشد.", show_alert=True)
                return
            weapon = row["weapon"]
            stats = WEAPONS.get(weapon, WEAPONS["خنجر زنگ‌زده"])
            if not stats.get("ammo"):
                conn.rollback()
                bot.answer_callback_query(call.id, "این سلاح مهمات نامحدود دارد.", show_alert=True)
                return
            price = qty * int(stats.get("ammo_price", 0))
            if row["souls"] < price:
                conn.rollback()
                bot.answer_callback_query(call.id, f"برای این بسته {fmt_num(price)} روح لازم داری.", show_alert=True)
                return
            now = time.time()
            conn.execute(
                "INSERT OR IGNORE INTO weapon_inventory(user_id,weapon_key,acquired_at,ammo) VALUES(?,?,?,0)",
                (uid, weapon, now),
            )
            conn.execute(
                "UPDATE weapon_inventory SET ammo=ammo+? WHERE user_id=? AND weapon_key=?",
                (qty, uid, weapon),
            )
            conn.execute(
                "UPDATE players SET souls=souls-?, ammo=ammo+? WHERE user_id=?",
                (price, qty, uid),
            )
            conn.commit()
        bot.answer_callback_query(call.id, f"{qty} فشنگ خریداری شد.")
        nav_save(call.message.chat.id, uid, "section:shop", push=False)
        send_section(call.message.chat.id, "shop", uid); return
    if data[0] == "crop" and data[1] == "plant":
        plant_crop(uid,data[2],call.message.chat.id,call); return
    if data[0] == "crop" and data[1] == "view":
        crop_key = data[2] if len(data) > 2 else ""
        if crop_key not in CROPS:
            bot.answer_callback_query(call.id, "محصول نامعتبر است.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "crop:detail:" + crop_key)
        show_crop_detail(call.message.chat.id, uid, crop_key)
        return

    if data[0] == "farm":
        if data[1] == "land":
            with closing(db()) as conn:
                row=conn.execute("SELECT souls,land_plots FROM players WHERE user_id=?",(uid,)).fetchone()
                price=15000*int(row['land_plots'])
                if row['souls']<price:
                    bot.answer_callback_query(call.id,f"قیمت زمین جدید {fmt_num(price)} روح است.",show_alert=True); return
                conn.execute("UPDATE players SET souls=souls-?,land_plots=land_plots+1,land_level=land_level+1 WHERE user_id=?",(price,uid)); conn.commit()
            bot.answer_callback_query(call.id,"یک زمین جدید خریدی!")
            nav_save(call.message.chat.id, uid, "section:farm", push=False)
            send_section(call.message.chat.id,"farm",uid); return
        if data[1] == "harvest": harvest_crops(uid,call.message.chat.id,call); return
    if data[0] == "soldier":
        key = data[2] if len(data) > 2 else ""
        if data[1] == "buy":
            buy_soldier(uid, key, call.message.chat.id, call)
            return
        if data[1] == "manage":
            bot.answer_callback_query(call.id)
            nav_save(call.message.chat.id, uid, "soldier:manage")
            show_soldier_manage(call.message.chat.id, uid)
            return
        if data[1] == "delask" and len(data) > 2:
            soldier_id = int(data[2])
            with closing(db()) as conn:
                unit = conn.execute(
                    "SELECT soldier_type FROM soldier_units WHERE id=? AND user_id=?",
                    (soldier_id, uid)
                ).fetchone()
            if not unit:
                bot.answer_callback_query(call.id, "سرباز پیدا نشد.", show_alert=True)
                show_soldier_manage(call.message.chat.id, uid)
                return
            spec = SOLDIER_TYPES.get(unit["soldier_type"], SOLDIER_TYPES["infantry"])
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("بله، حذف شود", callback_data=f"soldier:delete:{soldier_id}"))
            kb.add(types.InlineKeyboardButton("انصراف", callback_data="soldier:manage"))
            bot.answer_callback_query(call.id)
            send_asset_card(
                call.message.chat.id, "soldiers/demon_lord.jpg",
                f"⚠️ مطمئنی سرباز «{spec['name']}» حذف شود؟ این کار قابل بازگشت نیست.",
                kb, uid
            )
            return
        if data[1] == "delete" and len(data) > 2:
            delete_soldier(uid, int(data[2]), call.message.chat.id, call)
            return
        if key not in SOLDIER_TYPES:
            bot.answer_callback_query(call.id, "نوع سرباز نامعتبر است.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "soldier:detail:" + key)
        show_soldier_detail(call.message.chat.id, uid, key)
        return

    if data[0] == "health":
        if len(data) < 2 or data[1] != "upgrade":
            return
        with closing(db()) as conn:
            row = conn.execute("SELECT hp,max_hp,souls,gems FROM players WHERE user_id=?", (uid,)).fetchone()
            if not row:
                bot.answer_callback_query(call.id, "بازیکن پیدا نشد.", show_alert=True)
                return
            current_max = int(row["max_hp"])
            upgrade = HEALTH_UPGRADES.get(current_max)
            if not upgrade:
                bot.answer_callback_query(call.id, "سلامتی تو به سقف ۵۰۰ رسیده است.", show_alert=True)
                return
            new_max, currency, price = upgrade
            field = "gems" if currency == "gems" else "souls"
            if int(row[field]) < price:
                cur = "جم" if currency == "gems" else "روح"
                bot.answer_callback_query(call.id, f"برای ارتقا {fmt_num(price)} {cur} لازم داری.", show_alert=True)
                return
            added_hp = new_max - current_max
            conn.execute(
                f"UPDATE players SET {field}={field}-?, max_hp=?, hp=MIN(?, hp+?) WHERE user_id=?",
                (price, new_max, new_max, added_hp, uid)
            )
            conn.commit()
        bot.answer_callback_query(call.id, f"💚 ارتقای سلامتی موفق بود؛ حداکثر جان به {new_max} رسید!")
        nav_save(call.message.chat.id, uid, "section:health", push=False)
        send_section(call.message.chat.id, "health", uid)
        return

    if data[0] == "land":
        if data[1] == "buy":
            # Reuse the existing land purchase transaction.
            fake = type("CallbackProxy", (), {"id": call.id, "from_user": call.from_user, "message": call.message, "data": "farm:land"})()
            bot.answer_callback_query(call.id)
            with closing(db()) as conn:
                row=conn.execute("SELECT souls,land_plots FROM players WHERE user_id=?",(uid,)).fetchone()
                price=15000*int(row['land_plots'])
                if row['souls']<price:
                    bot.send_message(
                        call.message.chat.id,
                        game_header("گسترش قلمرو", "خرید زمین تازه")
                        + f"برای زمین بعدی به <b>{fmt_num(price)} روح</b> نیاز داری."
                    ); return
                conn.execute("UPDATE players SET souls=souls-?,land_plots=land_plots+1,land_level=land_level+1 WHERE user_id=?",(price,uid)); conn.commit()
            nav_save(call.message.chat.id, uid, "section:farm", push=False)
            send_section(call.message.chat.id,"farm",uid); return
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "land:detail")
        show_land_detail(call.message.chat.id, uid)
        return
    if data[0] == "food":
        if data[1] == "feedall":
            feed_soldiers(uid, call.message.chat.id, call)
            return
        if data[1] == "feed" and len(data) > 2:
            feed_soldiers(uid, call.message.chat.id, call, int(data[2]))
            return
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, uid, "food:detail")
        show_food_detail(call.message.chat.id, uid)
        return
    if data[0] == "clanwar":
        if len(data) >= 3 and data[1] in ("accept", "reject"):
            resolve_clan_battle(call, int(data[2]), data[1] == "accept")
        elif len(data) >= 3 and data[1] in ("toggle", "confirm"):
            handle_clanwar_team_callback(call, data)
        else:
            bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
        return
    if data[0] == "clan":
        if len(data) >= 5 and data[1] == "succession" and data[2] == "vote":
            try:
                request_id = int(data[3])
                vote = int(data[4])
                if vote not in (0, 1):
                    raise ValueError
            except (ValueError, IndexError):
                bot.answer_callback_query(call.id, "درخواست رأی نامعتبر است.", show_alert=True)
                return
            vote_clan_succession(call, request_id, vote)
            return
        if data[1] == "mine":
            with closing(db()) as conn:
                membership = conn.execute(
                    "SELECT clan_id FROM clan_members WHERE user_id=?", (uid,)
                ).fetchone()
            if not membership:
                bot.answer_callback_query(call.id, "هنوز عضو هیچ قبیله‌ای نیستی.", show_alert=True)
                return
            data = ["clan", "view", str(membership["clan_id"]), "0"]

        if len(data) >= 3 and data[1] == "hint":
            hints = {
                "create": "برای ساخت قبیله بنویس:\nدیو قبیله ساخت نام قبیله",
                "invite": "برای دعوت، به پیام بازیکن موردنظر پاسخ بده و بنویس:\nدیو دعوت",
                "officer": "برای انتخاب معاون، به پیام عضو قبیله پاسخ بده و بنویس:\nدیو معاون",
                "battle": "برای شروع جنگ، به پیام یکی از اعضای قبیله رقیب پاسخ بده و بنویس:\nدیو جنگ قبیله",
                "leave": "برای خروج از قبیله بنویس:\nدیو خروج قبیله",
            }
            bot.answer_callback_query(
                call.id, hints.get(data[2], "فرمان نامعتبر است."), show_alert=True
            )
            return

        if data[1] == "how":
            nav_save(call.message.chat.id, uid, "clan:how")
            guide = (
                game_header("راهنمای کامل قبیله", "قوانین و شیوه اداره قلمروهای قبیله‌ای").rstrip()
                + "\n\n🏰 <b>۱. ساخت قبیله</b>\n"
                + "برای ساخت قبیله بنویسید:\\n<code>دیو قبیله ساخت نام قبیله</code>\\n\\n"
                + "🤝 <b>۲. عضویت و دعوت</b>\\n"
                + "بازیکن برای عضویت باید دعوت معتبر قبیله را بپذیرد. هر بازیکن هم‌زمان فقط می‌تواند عضو یک قبیله باشد.\\n\\n"
                + "👑 <b>۳. رهبر قبیله</b>\\n"
                + "رهبر مسئول اداره قبیله و مدیریت اعضاست. انتقال رهبری باید به یکی از معاونان انجام شود.\\n\\n"
                + "⭐ <b>۴. معاونان</b>\\n"
                + "هر قبیله حداکثر ۳ معاون دارد. ترتیب انتخاب معاونان حفظ می‌شود و در تعیین اولویت جانشینی اهمیت دارد.\\n\\n"
                + "🚪 <b>۵. خروج از قبیله</b>\\n"
                + "اعضای عادی می‌توانند آزادانه خارج شوند. رهبر برای خروج باید ابتدا رهبری را به یکی از معاونان منتقل کند؛ اگر هیچ معاونی وجود نداشته باشد، خروج رهبر باعث انحلال قبیله می‌شود.\\n\\n"
                + "⚔️ <b>۶. جنگ قبیله‌ای</b>\\n"
                + "برای به چالش کشیدن قبیله رقیب، به یکی از اعضای آن پاسخ دهید و فرمان <code>دیو جنگ قبیله</code> را ارسال کنید.\\n\\n"
                + "👑 <b>۷. جانشینی رهبر</b>\\n"
                + "اگر رهبر به مدت ۷ روز غیرفعال باشد، معاون اولِ واجد شرایط در اولویت درخواست جانشینی قرار می‌گیرد؛ سپس نوبت معاونان بعدی است.\\n\\n"
                + "🏆 <b>۸. رتبه‌بندی قبیله‌ها</b>\\n"
                + "رتبه قبیله‌ها بر اساس پیروزی‌ها، تعداد سربازان و تعداد اعضا نمایش داده می‌شود.\\n\\n"
                + "📌 <i>برای حفظ نظم قبیله، قوانین خروج، جانشینی و مدیریت معاونان را رعایت کنید.</i>"
            )
            kb = types.InlineKeyboardMarkup()
            kb.add(types.InlineKeyboardButton("🔙 بازگشت به قبیله", callback_data="nav:back"))
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, guide, reply_markup=kb, parse_mode="HTML")
            return
        if data[1] == "rank":
            with closing(db()) as conn:
                rows = conn.execute("""
                    SELECT c.id, c.name, c.wins, c.soldiers,
                           COUNT(m.user_id) AS member_count
                    FROM clans c
                    LEFT JOIN clan_members m ON m.clan_id = c.id
                    WHERE COALESCE(c.disbanded_at, 0) = 0
                    GROUP BY c.id
                    ORDER BY c.wins DESC, c.soldiers DESC, member_count DESC
                    LIMIT 10
                """).fetchall()

            msg = [game_header("قبیله‌های برتر", "تالار افتخار قبایل").rstrip()]
            kb = types.InlineKeyboardMarkup()
            for i, row in enumerate(rows, 1):
                msg.append(
                    f"{i}. <b>{escape(row['name'])}</b> — "
                    f"🏆 {row['wins']} پیروزی | 👥 {row['member_count']} عضو"
                )
                kb.add(types.InlineKeyboardButton(
                    f"🏰 مشاهدهٔ {row['name']}",
                    callback_data=f"clan:view:{row['id']}:0"
                ))
            if not rows:
                msg.append("هنوز قبیله‌ای ساخته نشده است.")
            kb.add(types.InlineKeyboardButton("🔙 بازگشت", callback_data="nav:back"))
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, "\n".join(msg), reply_markup=kb)
            return

        if data[1] == "view":
            try:
                clan_id = int(data[2])
                page = max(0, int(data[3])) if len(data) > 3 else 0
            except (ValueError, IndexError):
                bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
                return

            page_size = 10
            with closing(db()) as conn:
                clan_columns = {
                    row["name"] for row in conn.execute("PRAGMA table_info(clans)").fetchall()
                }
                treasury_expr = "treasury" if "treasury" in clan_columns else "0 AS treasury"
                clan = conn.execute(
                    f"SELECT id, name, owner_id, wins, soldiers, {treasury_expr}, "
                    "COALESCE(disbanded_at,0) AS disbanded_at FROM clans WHERE id=?",
                    (clan_id,)
                ).fetchone()
                if not clan:
                    bot.answer_callback_query(call.id, "این قبیله دیگر وجود ندارد.", show_alert=True)
                    return

                members = conn.execute("""
                    SELECT m.user_id, m.role, p.first_name, p.username
                    FROM clan_members m
                    LEFT JOIN players p ON p.user_id = m.user_id
                    WHERE m.clan_id = ?
                    ORDER BY CASE m.role
                        WHEN 'leader' THEN 0
                        WHEN 'officer' THEN 1
                        ELSE 2
                    END, COALESCE(p.first_name, '')
                """, (clan_id,)).fetchall()

            total = len(members)
            pages = max(1, (total + page_size - 1) // page_size)
            page = min(page, pages - 1)
            start = page * page_size
            shown = members[start:start + page_size]

            role_names = {
                "leader": "👑 رهبر",
                "officer": "⭐ معاون",
                "member": "⚔️ عضو"
            }
            leader = next((m for m in members if m["role"] == "leader"), None)
            leader_name = (leader["first_name"] if leader else None) or "نامشخص"

            lines = [
                f"🏰 <b>{escape(clan['name'])}</b>",
                *([ "📦 <b>این قبیله منحل و آرشیو شده است.</b>" ] if clan["disbanded_at"] else []),
                "━━━━━━━━━━━━━━━━━━",
                f"👑 رهبر: <b>{escape(leader_name)}</b>",
                f"👥 تعداد اعضا: <b>{total}</b>",
                f"🏆 پیروزی قبیله: <b>{clan['wins']}</b>",
                f"🪖 سربازان قبیله: <b>{clan['soldiers']}</b>",
                f"🏦 خزانهٔ قبیله: <b>{fmt_num(int(clan['treasury'] or 0))} روح</b>",
                "━━━━━━━━━━━━━━━━━━",
                f"📜 <b>اعضای قبیله — صفحه {page + 1} از {pages}</b>"
            ]

            kb = types.InlineKeyboardMarkup()
            for member in shown:
                name = (member["first_name"] or "بازیکن").strip()
                role = role_names.get(member["role"], "⚔️ عضو")
                username = (member["username"] or "").strip().lstrip("@")
                profile_url = (
                    f"https://t.me/{username}"
                    if username else f"tg://user?id={int(member['user_id'])}"
                )
                lines.append(f"• {role}: <b>{escape(name)}</b>")
                kb.add(types.InlineKeyboardButton(
                    f"{role} | {name[:35]}",
                    url=profile_url
                ))

            if not members:
                lines.append("هنوز عضوی در این قبیله ثبت نشده است.")

            nav_buttons = []
            if page > 0:
                nav_buttons.append(types.InlineKeyboardButton(
                    "⬅️ صفحهٔ قبل",
                    callback_data=f"clan:view:{clan_id}:{page - 1}"
                ))
            if page + 1 < pages:
                nav_buttons.append(types.InlineKeyboardButton(
                    "صفحهٔ بعد ➡️",
                    callback_data=f"clan:view:{clan_id}:{page + 1}"
                ))
            if nav_buttons:
                kb.row(*nav_buttons)
            kb.add(types.InlineKeyboardButton("🔙 بازگشت به قبیله‌ها", callback_data="clan:rank"))

            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, "\n".join(lines), reply_markup=kb)
            return
        if data[1] == "join":
            try:
                invite_id = int(data[2])
            except (ValueError, IndexError):
                bot.answer_callback_query(call.id, "دعوت نامعتبر است.", show_alert=True)
                return

            error = None
            with closing(db()) as conn:
                conn.execute("BEGIN IMMEDIATE")
                inv = conn.execute(
                    """SELECT i.*, c.disbanded_at
                       FROM clan_invites i
                       JOIN clans c ON c.id = i.clan_id
                       WHERE i.id=? AND i.invitee=? AND i.status='pending'""",
                    (invite_id, uid)
                ).fetchone()

                if not inv or inv["disbanded_at"]:
                    error = "دعوت معتبر نیست یا قبیله منحل شده است."
                elif conn.execute(
                    "SELECT 1 FROM clan_members WHERE user_id=?", (uid,)
                ).fetchone():
                    error = "تو هم‌اکنون عضو یک قبیله هستی."
                else:
                    conn.execute(
                        """INSERT INTO clan_members
                           (user_id,clan_id,role,joined_at)
                           VALUES(?,?,'member',?)""",
                        (uid, inv["clan_id"], time.time())
                    )
                    updated = conn.execute(
                        """UPDATE clan_invites SET status='accepted'
                           WHERE id=? AND invitee=? AND status='pending'""",
                        (invite_id, uid)
                    )
                    if updated.rowcount != 1:
                        error = "این دعوت قبلاً استفاده یا لغو شده است."

                if error:
                    conn.rollback()
                else:
                    conn.commit()

            if error:
                bot.answer_callback_query(call.id, error, show_alert=True)
                return
            bot.answer_callback_query(call.id, "به قبیله پیوستی!")
            bot.send_message(call.message.chat.id, game_header("عضویت در قبیله", "به جمع جنگجویان قبیله پیوستی") + "🏰 با موفقیت عضو قبیله شدی.")
            return


def use_heal(message):
    get_player(message.from_user)
    row = refresh_player(message.from_user.id)
    if row["hp"] <= 0 or row["death_time"]:
        bot.reply_to(message, game_header("وضعیت جنگجو", "دورهٔ احیا") + "💀 در دوران مرگ هستی؛ بعد از ۵ دقیقه احیا می‌شی.")
        return
    max_hp = int(row["max_hp"])
    if row["hp"] >= max_hp:
        bot.reply_to(message, game_header("سلامتی جنگجو", "وضعیت کامل") + "💚 جانت کامله و نیازی به هیل نداری.")
        return
    if row["heals"] <= 0:
        elapsed = int(time.time() - float(row["last_healed"] or time.time()))
        seconds_left = max(0, HEAL_REFILL_SECONDS - elapsed)
        minutes, seconds = divmod(seconds_left, 60)
        wait_text = f"{minutes} دقیقه و {seconds} ثانیه" if minutes else f"{seconds} ثانیه"
        bot.reply_to(
            message,
            game_header("جعبه کمک‌های اولیه", "وضعیت ذخیرهٔ درمان")
 +
            "🩸 جعبه‌ای برای درمان باقی نمانده!\n"
            "📦 موجودی: <b>۰ از ۱۰</b>\n"
            f"⏳ شارژ مجدد: <b>{wait_text} دیگر</b>\n"
            ""
        )
        return
    new_hp = min(max_hp, int(row["hp"]) + HEAL_AMOUNT)
    with closing(db()) as conn:
        conn.execute(
            "UPDATE players SET hp=?, heals=heals-1, last_healed=? WHERE user_id=?",
            (new_hp, time.time(), message.from_user.id)
        )
        conn.commit()
    bot.reply_to(
        message,
        game_header("درمان موفق", "سلامتی جنگجو بازیابی شد")
 +
        f"💚 جان: <b>{row['hp']} → {new_hp}</b>\n"
        f"🩸 هیل باقی‌مانده: <b>{row['heals'] - 1}</b>"
    )



def receipt_amount_for_id(rid):
    with closing(db()) as conn:
        row=conn.execute("SELECT amount FROM receipts WHERE id=?",(rid,)).fetchone()
    return int(row["amount"]) if row else 0


def channel_member(uid):
    try:
        m=bot.get_chat_member(CHANNEL_USERNAME,uid)
        return m.status in ("creator","administrator","member") or (m.status=="restricted" and bool(getattr(m,"is_member",False)))
    except Exception as exc:
        log.warning("Channel membership check failed for %s: %s",uid,exc)
        return False


def send_join_gate(chat_id):
    kb=types.InlineKeyboardMarkup()
    kb.row(types.InlineKeyboardButton("📢 عضویت در کانال",url="https://t.me/DivRealm"))
    kb.add(types.InlineKeyboardButton("✅ بررسی عضویت",callback_data="gate:check"))
    bot.send_message(chat_id, game_header("دروازهٔ قلمرو دیو", "ورود به دنیای بازی") + "برای ورود، ابتدا در کانال رسمی عضو شو و سپس دکمهٔ بررسی عضویت را بزن.\n@DivRealm", reply_markup=kb)


@bot.callback_query_handler(func=lambda c:c.data=="gate:check")
@in_place_ui_callback
def gate_check_callback(call):
    if channel_member(call.from_user.id):
        bot.answer_callback_query(call.id,"عضویت تأیید شد!")
        register_new_player_referral(call.from_user)
        send_profile(call.message.chat.id,call.from_user)
    else:
        bot.answer_callback_query(call.id,"هنوز عضویتت تأیید نشده؛ اول عضو کانال شو.",show_alert=True)


def show_collectible_detail(chat_id, uid, kind, key):
    catalog = DEMON_ITEMS if kind == "demon" else SHADOW_ITEMS
    item = catalog.get(key)
    if not item:
        ui_send_text(chat_id, "آیتم پیدا نشد.")
        return

    name, rarity, currency, price, _ = item
    cur = "جم" if currency == "gems" else "روح"

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        f"🛒 خرید {fmt_num(price)} {cur}",
        callback_data=f"collect:{kind}:{key}"
    ))
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل",
        callback_data="nav:back"
    ))

    art = ASSET_DIR / "collectibles" / (key + ".jpg")
    caption = (
        game_header(f"✨ {name}")
        + f"💎 درجه کمیابی: <b>{rarity}</b>\n"
        + f"💰 قیمت: <b>{fmt_num(price)} {cur}</b>"
    )

    sent = ui_send_text(chat_id, caption, reply_markup=kb)

    register_ui_owner(chat_id, sent.message_id, uid)


@bot.callback_query_handler(func=lambda c: c.data.startswith("collectview:"))
@in_place_ui_callback
def collectible_view_callback(call):
    bot.answer_callback_query(call.id, "این بخش از بازی حذف شده است.", show_alert=True)
    return
    if not channel_member(call.from_user.id):
        bot.answer_callback_query(call.id, "ابتدا عضو کانال شو.", show_alert=True)
        return

    try:
        _, kind, key = call.data.split(":")
    except ValueError:
        bot.answer_callback_query(call.id, "درخواست نامعتبر است.", show_alert=True)
        return

    catalog = DEMON_ITEMS if kind == "demon" else SHADOW_ITEMS
    if kind not in ("demon", "shadow") or key not in catalog:
        bot.answer_callback_query(call.id, "آیتم پیدا نشد.", show_alert=True)
        return

    bot.answer_callback_query(call.id)
    nav_save(call.message.chat.id, call.from_user.id, f"collectdetail:{kind}:{key}")
    show_collectible_detail(call.message.chat.id, call.from_user.id, kind, key)


def show_collection_page(chat_id, uid):
    with closing(db()) as conn:
        rows = conn.execute(
            "SELECT kind,item_key FROM player_collectibles WHERE user_id=? ORDER BY id DESC",
            (uid,)
        ).fetchall()

    lines = [game_header("📚 کلکسیون تو").rstrip()]
    for row in rows:
        catalog = DEMON_ITEMS if row["kind"] == "demon" else SHADOW_ITEMS
        item = catalog.get(row["item_key"])
        if item:
            lines.append(("👹 " if row["kind"] == "demon" else "🌑 ") + item[0])

    message_text = "\n".join(lines) if len(lines) > 2 else "هنوز آیتمی در کلکسیونت نداری."
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(
        "🔙 بازگشت به صفحه قبل", callback_data="nav:back"
    ))
    send_owned_message(chat_id, uid, message_text, reply_markup=kb)


@bot.callback_query_handler(func=lambda c:c.data.startswith("collect:") or c.data.startswith("collection:"))
@in_place_ui_callback
def collection_callback(call):
    bot.answer_callback_query(call.id, "این بخش از بازی حذف شده است.", show_alert=True)
    return
    if not channel_member(call.from_user.id):
        bot.answer_callback_query(call.id, "ابتدا عضو کانال شو.", show_alert=True)
        send_join_gate(call.from_user.id)
        return

    bits = call.data.split(":")
    if bits[0] == "collection":
        bot.answer_callback_query(call.id)
        nav_save(call.message.chat.id, call.from_user.id, "collection:mine")
        show_collection_page(call.message.chat.id, call.from_user.id)
        return

    _,kind,key=bits
    catalog=DEMON_ITEMS if kind=="demon" else SHADOW_ITEMS
    item=catalog.get(key)
    if not item: bot.answer_callback_query(call.id,"آیتم پیدا نشد.",show_alert=True); return
    name,rarity,currency,price,img=item
    field="gems" if currency=="gems" else "souls"
    with closing(db()) as conn:
        exists=conn.execute("SELECT 1 FROM player_collectibles WHERE user_id=? AND kind=? AND item_key=?",(call.from_user.id,kind,key)).fetchone()
        row=conn.execute(f"SELECT {field} FROM players WHERE user_id=?",(call.from_user.id,)).fetchone()
        if exists: bot.answer_callback_query(call.id,"این آیتم را قبلاً داری.",show_alert=True); return
        if not row or row[field]<price: bot.answer_callback_query(call.id,"موجودی کافی نیست.",show_alert=True); return
        conn.execute(f"UPDATE players SET {field}={field}-? WHERE user_id=?",(price,call.from_user.id))
        conn.execute("INSERT INTO player_collectibles(user_id,kind,item_key,acquired_at,source) VALUES(?,?,?,?,?)",(call.from_user.id,kind,key,time.time(),"shop"))
        conn.commit()
    bot.answer_callback_query(call.id,"به کلکسیونت اضافه شد!")
    caption=f"🎉 <b>{name}</b> به کلکسیونت اضافه شد.\nکمیابی: {rarity}"
    bot.send_message(call.message.chat.id, caption)


def show_collectible_shop(chat_id,uid,kind):
    catalog=DEMON_ITEMS if kind=="demon" else SHADOW_ITEMS
    title="👹 فروشگاه دیو شیطان" if kind=="demon" else "🌑 شاپ سایه"
    kb=types.InlineKeyboardMarkup(row_width=1)
    for key,item in catalog.items():
        name,rarity,cur,price,img=item
        curname="جم" if cur=="gems" else "روح"
        kb.add(types.InlineKeyboardButton(f"{name} | {fmt_num(price)} {curname}",callback_data=f"collectview:{kind}:{key}"))
    kb.add(types.InlineKeyboardButton("📚 کلکسیون من",callback_data="collection:mine"))
    preview=ASSET_DIR/"collectibles"/("inferno.jpg" if kind=="demon" else "shadow_blade.jpg")
    caption=f"{title}\nبرای خرید هر شخصیت روی نامش بزن. آیتم‌های تکراری قابل خرید نیستند."
    sent=ui_send_text(chat_id,caption,reply_markup=kb)
    with closing(db()) as conn:
        conn.execute("INSERT OR REPLACE INTO ui_owners(chat_id,message_id,user_id) VALUES(?,?,?)",(chat_id,sent.message_id,uid)); conn.commit()


def set_hunt_group(message):
    if not is_admin(message.from_user.id): return
    with closing(db()) as conn:
        conn.execute("INSERT INTO app_settings(key,value) VALUES('hunt_chat',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(str(message.chat.id),)); conn.commit()
    bot.reply_to(message,"✅ این گروه برای شکار ۱۲ ساعته تنظیم شد. ربات باید اجازه ارسال پیام داشته باشد.")


def spawn_hunt(chat_id):
    key,item=random.choice(list(DEMON_ITEMS.items()))
    answer="".join(random.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(5))
    msg=bot.send_message(chat_id,f"⚡ <b>شکار آزاد دیو!</b>\n👹 جایزه: <b>{item[0]}</b>\nبرای گرفتنش، همین پیام را ریپلای کن و کد زیر را دقیق بفرست:\n\n<code>{answer}</code>\n\nاولین پاسخ درست برنده می‌شود! فرصت: ۱۲ ساعت.")
    with closing(db()) as conn:
        conn.execute("UPDATE demon_hunts SET active=0 WHERE chat_id=? AND active=1",(chat_id,))
        conn.execute("INSERT INTO demon_hunts(chat_id,message_id,item_key,answer,created_at,expires_at,active) VALUES(?,?,?,?,?,?,1)",(chat_id,msg.message_id,key,answer,time.time(),time.time()+HUNT_INTERVAL)); conn.commit()


def hunt_loop():
    while True:
        try:
            with closing(db()) as conn:
                row=conn.execute("SELECT value FROM app_settings WHERE key='hunt_chat'").fetchone()
                chat=int(row["value"]) if row else 0
                active=conn.execute("SELECT created_at FROM demon_hunts WHERE chat_id=? AND active=1 ORDER BY id DESC LIMIT 1",(chat,)).fetchone() if chat else None
            if chat and (not active or time.time()-active["created_at"]>=HUNT_INTERVAL): spawn_hunt(chat)
        except Exception: log.exception("Hunt scheduler error")
        time.sleep(60)


@bot.message_handler(commands=["sethuntgroup"])
def set_hunt_group_command(message): set_hunt_group(message)



@bot.message_handler(commands=["confirmreceipt"])
def confirm_receipt_command(message):
    if not is_admin(message.from_user.id):
        return
    parts = message.text.split()
    if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
        bot.reply_to(message, "فرمت: <code>/confirmreceipt شماره_رسید مبلغ_واقعی_تومان</code>")
        return
    rid, amount = int(parts[1]), int(parts[2])
    if amount <= 0:
        bot.reply_to(message, "مبلغ باید بیشتر از صفر باشد.")
        return
    gems = (amount * GEM_PACKAGE) // GEM_PRICE_TOMAN
    if gems <= 0:
        bot.reply_to(message, "این مبلغ برای دریافت حتی یک جم کافی نیست.")
        return
    with closing(db()) as conn:
        rec = conn.execute(
            "SELECT * FROM receipts WHERE id=? AND status='awaiting_admin_amount'",
            (rid,)
        ).fetchone()
        if not rec:
            bot.reply_to(message, "رسید پیدا نشد یا قبلاً بررسی شده است.")
            return
        conn.execute(
            "UPDATE players SET gems=gems+? WHERE user_id=?",
            (gems, rec["user_id"])
        )
        conn.execute(
            "UPDATE receipts SET gems=?,amount=?,status='approved',reviewed_at=? WHERE id=?",
            (gems, amount, time.time(), rid)
        )
        conn.execute(
            """INSERT INTO admin_gem_transactions
               (admin_id, actor_id, action, amount, player_id, created_at, note)
               VALUES(?,?,?,?,?,?,?)""",
            (message.from_user.id, message.from_user.id,
             "receipt_approval", gems, rec["user_id"], time.time(),
             f"تأیید رسید #{rid}؛ مبلغ {amount} تومان")
        )
        conn.commit()
    bot.reply_to(message, f"✅ رسید #{rid} تأیید شد؛ {gems:,} جم واریز شد.")
    try:
        bot.send_message(
            rec["user_id"],
            f"🎉 پرداختت تأیید شد! مبلغ تأییدشده: {amount:,} تومان | جم واریزی: {gems:,}"
        )
    except ApiTelegramException:
        pass


@bot.my_chat_member_handler()
def track_world_boss_group(update):
    chat = update.chat
    if chat.type not in ("group", "supergroup"):
        return
    status = update.new_chat_member.status
    active = 1 if status in ("member", "administrator") else 0
    now = time.time()
    with closing(db()) as conn:
        conn.execute(
            """INSERT INTO feature_world_boss_groups
            (group_id,group_title,active,discovered_at,last_seen)
            VALUES(?,?,?,?,?)
            ON CONFLICT(group_id) DO UPDATE SET
            group_title=excluded.group_title,
            active=excluded.active,
            last_seen=excluded.last_seen""",
            (chat.id, chat.title or "", active, now, now)
        )
        conn.commit()




def finalize_clan_battle(battle_id, early=False):
    chat_id = 0
    report = None

    with closing(db()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        session = conn.execute(
            """SELECT * FROM clan_battle_sessions
               WHERE battle_id=? AND status='active'""",
            (battle_id,)
        ).fetchone()
        battle = conn.execute(
            "SELECT * FROM clan_battles WHERE id=? AND status='active'",
            (battle_id,)
        ).fetchone()

        if not session or not battle:
            conn.rollback()
            return False

        teams = conn.execute(
            """SELECT clan_id,
                      SUM(damage) AS total_damage,
                      SUM(CASE WHEN knocked_out=0 THEN 1 ELSE 0 END) AS alive
               FROM clan_battle_teams
               WHERE battle_id=?
               GROUP BY clan_id""",
            (battle_id,)
        ).fetchall()

        if len(teams) != 2:
            conn.rollback()
            log.error("Clan battle %s has invalid team count", battle_id)
            return False

        by_clan = {int(row["clan_id"]): row for row in teams}
        attacker_id = int(battle["attacker_clan"])
        defender_id = int(battle["defender_clan"])
        a_team = by_clan.get(attacker_id)
        d_team = by_clan.get(defender_id)

        if not a_team or not d_team:
            conn.rollback()
            return False
        team_sizes = conn.execute(
            """SELECT clan_id, COUNT(*) AS members
               FROM clan_battle_teams
               WHERE battle_id=?
               GROUP BY clan_id""",
            (battle_id,)
        ).fetchall()
        sizes = {int(row["clan_id"]): int(row["members"]) for row in team_sizes}
        if sizes.get(attacker_id) != 5 or sizes.get(defender_id) != 5:
            conn.rollback()
            log.error("Clan battle %s has invalid 5v5 team size: %s", battle_id, sizes)
            return False

        now = time.time()
        if early:
            if int(a_team["alive"]) == 0 and int(d_team["alive"]) == 0:
                winner_id = 0
            elif int(a_team["alive"]) == 0:
                winner_id = defender_id
            elif int(d_team["alive"]) == 0:
                winner_id = attacker_id
            else:
                conn.rollback()
                return False
        else:
            if now < float(session["ends_at"] or 0):
                conn.rollback()
                return False
            a_damage = int(a_team["total_damage"] or 0)
            d_damage = int(d_team["total_damage"] or 0)
            winner_id = (
                attacker_id if a_damage > d_damage
                else defender_id if d_damage > a_damage
                else 0
            )

        winner_name = None
        loser_name = None
        if winner_id:
            winner = conn.execute(
                "SELECT name FROM clans WHERE id=?", (winner_id,)
            ).fetchone()
            loser_id = defender_id if winner_id == attacker_id else attacker_id
            loser = conn.execute(
                "SELECT name FROM clans WHERE id=?", (loser_id,)
            ).fetchone()
            winner_name = winner["name"] if winner else "قبیله برنده"
            loser_name = loser["name"] if loser else "قبیله رقیب"

            conn.execute(
                "UPDATE clans SET treasury=COALESCE(treasury,0)+10000, wins=COALESCE(wins,0)+1 WHERE id=?",
                (winner_id,)
            )
            winners = conn.execute(
                """SELECT user_id FROM clan_battle_teams
                   WHERE battle_id=? AND clan_id=?""",
                (battle_id, winner_id)
            ).fetchall()
            for player in winners:
                add_souls_and_level(conn, int(player["user_id"]), 5000)

        conn.execute(
            """UPDATE clan_battle_sessions
               SET status='finished', finished_at=?
               WHERE battle_id=? AND status='active'""",
            (now, battle_id)
        )
        conn.execute(
            """UPDATE clan_battles
               SET status='finished', winner_clan=?, resolved_at=?
               WHERE id=? AND status='active'""",
            (winner_id, now, battle_id)
        )
        chat_id = int(session["chat_id"] or 0)

        if winner_id:
            report = (
                game_header("پایان جنگ قبیله‌ای", "پیروزی در نبرد ۵ در برابر ۵")
                + f"\n🏆 برنده: <b>{escape(str(winner_name))}</b>"
                + f"\n⚔️ قبیله رقیب: <b>{escape(str(loser_name))}</b>"
                + "\n🏦 جایزه خزانه قبیله: <b>۱۰٬۰۰۰ روح</b>"
                + "\n👥 جایزه هر یک از ۵ عضو تیم برنده: <b>۵٬۰۰۰ روح</b>"
            )
        else:
            report = (
                game_header("پایان جنگ قبیله‌ای", "نتیجه مساوی")
                + "\n🤝 مجموع دمیج دو قبیله برابر شد؛ هیچ جایزه‌ای پرداخت نشد."
            )

        conn.commit()

    if chat_id:
        try:
            bot.send_message(chat_id, report, parse_mode="HTML")
        except Exception:
            log.exception("Could not send clan battle result")
    return True


def world_boss_scheduler():
    import time

    rewards = {
        "سایه‌خوار": 50000,
        "فرمانروای دوزخ": 40000,
        "خدای ویرانی": 30000,
    }

    stories = [
        "🌲 در ژرفای جنگل سبز و سیاه، زمین شکافت و موجودی هولناک از دل تاریکی برخاست.",
        "🌫 مه سیاه سراسر قلمرو را پوشاند؛ صدای قدم‌های یک هیولای باستانی نزدیک‌تر شد.",
        "⚡ آسمان تیره شد و شکافی عظیم گشوده شد؛ موجودی باستانی وارد میدان شد.",
    ]

    while True:
        try:
            with closing(db()) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS feature_world_boss_announcements (
                        boss_id INTEGER PRIMARY KEY,
                        announced_at REAL NOT NULL,
                        message_id INTEGER DEFAULT 0
                    )
                """)

                cols = {
                    r[1] for r in conn.execute(
                        "PRAGMA table_info(feature_world_boss_announcements)"
                    ).fetchall()
                }
                if "message_id" not in cols:
                    conn.execute(
                        "ALTER TABLE feature_world_boss_announcements "
                        "ADD COLUMN message_id INTEGER DEFAULT 0"
                    )

                groups = conn.execute(
                    "SELECT group_id FROM feature_world_boss_groups WHERE active=1"
                ).fetchall()

                for group in groups:
                    gid = int(group["group_id"])

                    try:
                        # این تابع باس جدید را در چرخهٔ ۸ ساعته می‌سازد.
                        world_boss_current(conn, gid)
                        conn.commit()

                        # همهٔ باس‌های زنده را می‌گیریم، نه فقط جدیدترین باس.
                        alive_bosses = conn.execute(
                            """SELECT * FROM feature_world_boss_rooms
                               WHERE group_id=? AND status='alive'
                               ORDER BY boss_id ASC""",
                            (gid,)
                        ).fetchall()

                        for boss in alive_bosses:
                            exists = conn.execute(
                                """SELECT 1 FROM feature_world_boss_announcements
                                   WHERE boss_id=?""",
                                (boss["boss_id"],)
                            ).fetchone()

                            if exists:
                                continue

                            boss_name = str(boss["boss_type"])
                            relpath = _BOSS_ART.get(boss_name)
                            image_path = ASSET_DIR / relpath if relpath else None

                            caption = "\n\n".join([
                                random.choice(stories),
                                "👹 <b>" + escape(boss_name) + "</b>",
                                "❤️ سلامتی: <b>" +
                                fmt_num(int(boss["max_hp"])) + "</b>",
                                "📊 پیشرفت سلامتی: <b>۱۰۰٪</b>",
                                "🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥",
                                "⚔️ درجه سختی: <b>" +
                                ("آسان" if boss_name == "سایه‌خوار" else "سخت" if boss_name == "فرمانروای دوزخ" else "افسانه‌ای") + "</b>",
                                "👻 جایزهٔ کل: <b>" +
                                fmt_num(rewards.get(boss_name, 0)) + " روح</b>",
                                "⚔️ برای حمله، به همین پیام ریپلای کن و بنویس: <b>دیو دیو</b>",
                                "⏳ مهلت حمله: ۱۲ ساعت",
                            ])

                            if not image_path or not image_path.is_file():
                                log.error(
                                    "World boss image missing: %s",
                                    image_path
                                )
                                continue

                            with image_path.open("rb") as photo:
                                sent = bot.send_photo(
                                    gid,
                                    photo,
                                    caption=caption,
                                    parse_mode="HTML"
                                )

                            conn.execute(
                                """INSERT OR IGNORE INTO
                                   feature_world_boss_announcements
                                   (boss_id, announced_at, message_id)
                                   VALUES(?,?,?)""",
                                (boss["boss_id"], time.time(), sent.message_id)
                            )
                            conn.commit()

                    except Exception:
                        log.exception(
                            "World boss processing failed for group %s", gid
                        )

        except Exception:
            log.exception("World boss scheduler error")
        try:
            now = time.time()
            with closing(db()) as conn:
                expired = conn.execute(
                    "SELECT battle_id FROM clan_battle_sessions WHERE status='active' AND ends_at>0 AND ends_at<=?",
                    (now,)
                ).fetchall()
            for row in expired:
                finalize_clan_battle(int(row["battle_id"]), early=False)
        except Exception:
            log.exception("Clan battle expiry scheduler error")


        time.sleep(60)


def main():
    init_db()
    try:
        bot.set_my_commands([
            types.BotCommand("start", "شروع بازی"),
            types.BotCommand("me", "شناسنامه من"),
            types.BotCommand("help", "راهنمای بازی"),
        ])
    except ApiTelegramException:
        log.warning("Could not set bot commands.")
    log.info("Div Realm is starting...")
    import threading
    upkeep_thread = threading.Thread(target=upkeep_loop, daemon=True, name="soldier-upkeep")
    upkeep_thread.start()
    boss_thread = threading.Thread(target=world_boss_scheduler, daemon=True, name="world-boss-scheduler")
    boss_thread.start()
    # Polling should be run by exactly one process/service for this token.
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)


if __name__ == "__main__":
    main()
