# -*- coding: utf-8 -*-
"""
Telegram Proxy Bot v13 - FINAL
- نسخ ومشاركة رابط البروكسي الكامل
- لوحة مالك كاملة (حظر، إحصائيات، إذاعة، ZIP، كشف اليوزرات، تواصل مع الأعضاء)
- تحديث يومي + فلترة كل 5 ساعات + نسخة ZIP كل 696 ساعة
- أعلام الدول + تقييم البوت + كيف يعمل
- مصادر GitHub + قنوات تيليجرام + مصدر خاص
- زر إنشاء صور من نص (منفصل عن البروكسي)
- زر كشف يوزرات جميع المستخدمين
- نظام محادثة بين المالك والأعضاء
- مطور: @Mohammed_6060
- أدمن: 8980207426
- المالك: 9279000825
- القناة: https://t.me/source_88
"""

import os
import re
import io
import csv
import json
import time
import html
import socket
import random
import base64
import hashlib
import hmac
import uuid
import logging
import sqlite3
import zipfile
import threading
import concurrent.futures
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qsl, urlencode, quote

import requests

# ============================ الإعدادات ============================
BOT_API = "https://api.telegram.org/bot{}/{}"
DB_FILE = "proxy_bot_v13.sqlite3"
LOG_FILE = "proxy_bot_v13.log"

FETCH_TIMEOUT = 8
TELEGRAM_TIMEOUT = 40
POLL_TIMEOUT = 25
FETCH_WORKERS = 30
PROBE_WORKERS = 24
PROBE_TIMEOUT = 1.4
PROBE_RECHECK_SECONDS = 600
FAILED_RETRY_SECONDS = 300
REFRESH_CACHE_SECONDS = 180
MAX_CANDIDATES_TO_PROBE = 70
WEAK_PING_THRESHOLD = 1200

# ⚠️ المعرفات
OWNER_ID = 9279000825
ADMIN_ID = 8980207426
DEVELOPER_USERNAME = "Mohammed_6060"
CHANNEL_URL = "https://t.me/source_88"

# المؤقتات التلقائية
DAILY_REFRESH_SECONDS = 24 * 60 * 60
FILTER_INTERVAL_SECONDS = 5 * 60 * 60
ZIP_BACKUP_INTERVAL = 696 * 60 * 60
ZIP_FILE_NAME = "proxy_bot_monthly_backup.zip"
RATING_DESC_TIMEOUT = 60

# حالات المستخدمين
UPLOAD_STATES = set()
BROADCAST_STATES = set()
RATING_STATES = {}
ADMIN_STATES = {}
IMAGE_STATES = {}          # {user_id: {"stage": "waiting_prompt"}}
CONTACT_STATES = {}        # {owner_id: {"target_user_id": int, "target_chat_id": int, "active": bool}}
USER_CONTACT_STATES = {}   # {user_id: {"owner_chat_id": int, "active": bool}}
BACKUP_LOCK = threading.Lock()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)
log = logging.getLogger("proxy-bot")

BOT_TOKEN = ""
DB = None
DB_LOCK = threading.RLock()
HTTP = requests.Session()
HTTP.mount("https://", requests.adapters.HTTPAdapter(pool_connections=40, pool_maxsize=40))
HTTP.mount("http://", requests.adapters.HTTPAdapter(pool_connections=40, pool_maxsize=40))
HTTP.headers.update({"User-Agent": "TelegramMTProtoBot/13.0"})
REFRESH_LOCK = threading.Lock()
LAST_REFRESH = 0
LAST_REFRESH_RESULT = {"feeds_ok": 0, "feeds_total": 0, "new": 0, "total": 0}

# ============================ المصادر ============================
PROXY_SOURCES = [
    ("private-sabatraveling", "https://sabatraveling.com/api/mtproto/list", "private"),
    ("tgmtproxy", "https://raw.githubusercontent.com/tgmtproxy/telegram-mtproto-proxy-list/main/proxies.txt", "text"),
    ("tgproxypink", "https://raw.githubusercontent.com/tgproxypink/telegram-proxy-list/main/mtproto.txt", "text"),
    ("weltimistar", "https://raw.githubusercontent.com/weltimistar777-crypto/MTProxy/refs/heads/main/proxy.txt", "text"),
    ("vestranet", "https://raw.githubusercontent.com/MustafaBaqer/VestraNet-Nodes/main/protocols/mtproto.txt", "text"),
    ("whoahaow", "https://raw.githubusercontent.com/whoahaow/rjsxrd/main/source/config/tg_proxies.txt", "text"),
    ("dubblebyte", "https://raw.githubusercontent.com/dubblebyte/free-mtproto-proxies/main/all_proxies.txt", "text"),
    ("ryazhapov", "https://raw.githubusercontent.com/ryazhapov/tg-proxy-list/main/proxy.txt", "text"),
    ("therealwh-eu", "https://raw.githubusercontent.com/Therealwh/MTPproxyLIST/refs/heads/main/verified/proxy_eu_verified.txt", "text"),
    ("surfboard", "https://raw.githubusercontent.com/Surfboardv2ray/TGProto/refs/heads/main/proxies.txt", "text"),
    ("argh94-scraper", "https://raw.githubusercontent.com/Argh94/telegram-proxy-scraper/refs/heads/main/proxy.txt", "text"),
    ("airuop", "https://raw.githubusercontent.com/Airuop/MTProtoCollector/main/proxy/mtproto.json", "json"),
    ("whitegram", "https://raw.githubusercontent.com/whitegramseo/mtproxy-list/main/mtproto_proxies.json", "json"),
    ("solispirit", "https://raw.githubusercontent.com/SoliSpirit/mtproto/master/all_proxies.txt", "text"),
    ("pengvench", "https://raw.githubusercontent.com/pengvench/MTProxyAutoSwitch/main/list/all_list.txt", "text"),
    ("onlymeoneme", "https://raw.githubusercontent.com/onlymeoneme/mtproto/refs/heads/main/all_proxies_list.txt", "text"),
    ("shablin", "https://raw.githubusercontent.com/shablin/mtproto-proxy/refs/heads/main/data/valid_proxy.txt", "text"),
    ("kira00011", "https://raw.githubusercontent.com/Kira00011/MTProto/main/all_proxies.txt", "text"),
    ("suryadev", "https://raw.githubusercontent.com/suryadev-sm/free-mtproto-proxy-list/main/proxies.txt", "text"),
    ("kamishiro", "https://raw.githubusercontent.com/KamishiroIyamoto/mtproto-proxies-list/master/all_proxies.txt", "text"),
    ("iwizard7", "https://iwizard7.github.io/MTProxy_list/working.txt", "text"),
    ("radikal-top100", "https://raw.githubusercontent.com/0xRadikal/Free-Telegram-Proxy/main/top100.txt", "text"),
    ("channel-proxy-telegramt", "https://t.me/s/proxy_telegramt", "telegram"),
    ("channel-ProxyMTProto", "https://t.me/s/ProxyMTProto", "telegram"),
    ("channel-proxy_mtm", "https://t.me/s/proxy_mtm", "telegram"),
    ("channel-MTPROTO_MTPROXY_Telegram", "https://t.me/s/MTPROTO_MTPROXY_Telegram", "telegram"),
    ("channel-TelMTProto", "https://t.me/s/TelMTProto", "telegram"),
    ("channel-Myporoxy", "https://t.me/s/Myporoxy", "telegram"),
    ("channel-TProxyRU", "https://t.me/s/TProxyRU", "telegram"),
    ("channel-mtp4tg", "https://t.me/s/mtp4tg", "telegram"),
    ("proxydb-mtproto", "https://proxydb.net/?protocol=mtproto", "web"),
]

PRIVATE_SOURCE = {
    "host": "sabatraveling.com",
    "token": "eyJ1aWQiOiI3MTU0NTk3Ni1mNjFlLTUwODctOWE3YS0yZTk4ZWZjOWE2M2IiLCJpYXQiOjE3OTY1NzE2MDgsImV4cCI6MTc5OTE2MzYwOH0.ct51dH9O4OCtPqHbWxAEHPvB5uUw-FJgXf3O37cxCy4",
    "signature": "80ca38f2c7ca35b8cc53e6a1915d1b2254ca7bb2d346312c9486d015e166e83c",
    "timestamp": 1796572288,
}

# ============================ الأعلام ============================
COUNTRY_FLAGS = {
    "YE": "🇾🇪", "IQ": "🇮🇶", "SA": "🇸🇦", "EG": "🇪🇬", "LB": "🇱🇧",
    "PS": "🇵🇸", "SD": "🇸🇩", "SY": "🇸🇾", "QA": "🇶🇦", "OM": "🇴🇲",
    "AE": "🇦🇪", "KW": "🇰🇼", "BH": "🇧🇭", "JO": "🇯🇴", "MA": "🇲🇦",
    "DZ": "🇩🇿", "TN": "🇹🇳", "LY": "🇱🇾", "TR": "🇹🇷", "IR": "🇮🇷",
    "US": "🇺🇸", "GB": "🇬🇧", "DE": "🇩🇪", "FR": "🇫🇷", "RU": "🇷🇺",
    "NL": "🇳🇱", "CA": "🇨🇦", "IN": "🇮🇳", "PK": "🇵🇰", "AF": "🇦🇫",
    "ID": "🇮🇩", "MY": "🇲🇾", "SG": "🇸🇬", "CN": "🇨🇳", "JP": "🇯🇵",
    "KR": "🇰🇷", "BR": "🇧🇷", "AR": "🇦🇷", "MX": "🇲🇽", "ZA": "🇿🇦",
    "NG": "🇳🇬", "KE": "🇰🇪", "ET": "🇪🇹", "UA": "🇺🇦", "PL": "🇵🇱",
    "IT": "🇮🇹", "ES": "🇪🇸", "PT": "🇵🇹", "SE": "🇸🇪", "NO": "🇳🇴",
    "FI": "🇫🇮", "DK": "🇩🇰", "CH": "🇨🇭", "AT": "🇦🇹", "BE": "🇧🇪",
    "AU": "🇦🇺", "NZ": "🇳🇿", "TH": "🇹🇭", "VN": "🇻🇳", "PH": "🇵🇭",
    "BD": "🇧🇩", "LK": "🇱🇰", "NP": "🇳🇵",
}

def country_flag(code):
    return COUNTRY_FLAGS.get(normalize_country(code), "🌐")

def is_owner_or_admin(user_id):
    return int(user_id) in (OWNER_ID, ADMIN_ID)

# ============================ قاعدة البيانات ============================
def db_init():
    global DB
    DB = sqlite3.connect(DB_FILE, check_same_thread=False, timeout=30)
    DB.row_factory = sqlite3.Row
    with DB_LOCK:
        DB.execute("PRAGMA journal_mode=WAL")
        DB.execute("PRAGMA busy_timeout=30000")
        DB.execute("""CREATE TABLE IF NOT EXISTS proxies (
            id TEXT PRIMARY KEY,
            url TEXT NOT NULL,
            server TEXT NOT NULL,
            port INTEGER NOT NULL,
            country TEXT DEFAULT '',
            proxy_type TEXT NOT NULL,
            ping INTEGER DEFAULT 0,
            uptime REAL,
            source TEXT DEFAULT '',
            created_at INTEGER NOT NULL,
            last_seen INTEGER NOT NULL,
            last_probe INTEGER DEFAULT 0,
            port_open INTEGER DEFAULT -1,
            country_name TEXT DEFAULT '', city TEXT DEFAULT '', region TEXT DEFAULT '',
            isp TEXT DEFAULT '', org TEXT DEFAULT '', asn TEXT DEFAULT '', geo_checked INTEGER DEFAULT 0,
            is_golden INTEGER DEFAULT 0,
            display_order INTEGER DEFAULT 0
        )""")
        existing_cols = {r[1] for r in DB.execute("PRAGMA table_info(proxies)").fetchall()}
        for col in ("country_name", "city", "region", "isp", "org", "asn", "geo_checked"):
            if col not in existing_cols:
                DB.execute(f"ALTER TABLE proxies ADD COLUMN {col} TEXT DEFAULT ''")
        if "is_golden" not in existing_cols:
            DB.execute("ALTER TABLE proxies ADD COLUMN is_golden INTEGER DEFAULT 0")
        if "display_order" not in existing_cols:
            DB.execute("ALTER TABLE proxies ADD COLUMN display_order INTEGER DEFAULT 0")

        DB.execute("""CREATE TABLE IF NOT EXISTS seen_proxies (
            user_id INTEGER NOT NULL,
            proxy_id TEXT NOT NULL,
            seen_at INTEGER NOT NULL,
            PRIMARY KEY (user_id, proxy_id)
        )""")
        DB.execute("""CREATE TABLE IF NOT EXISTS source_stats (
            source_id TEXT PRIMARY KEY,
            fetched_at INTEGER NOT NULL,
            http_ok INTEGER NOT NULL,
            found_count INTEGER NOT NULL,
            new_count INTEGER NOT NULL,
            note TEXT DEFAULT ''
        )""")
        DB.execute("CREATE INDEX IF NOT EXISTS idx_proxies_type ON proxies(proxy_type)")
        DB.execute("CREATE INDEX IF NOT EXISTS idx_proxies_country ON proxies(country)")
        DB.execute("CREATE INDEX IF NOT EXISTS idx_seen_user ON seen_proxies(user_id)")
        DB.execute("""CREATE TABLE IF NOT EXISTS subscribers (
            chat_id INTEGER PRIMARY KEY,
            user_id INTEGER,
            first_seen INTEGER,
            username TEXT DEFAULT '',
            first_name TEXT DEFAULT ''
        )""")
        existing_sub = {r[1] for r in DB.execute("PRAGMA table_info(subscribers)").fetchall()}
        if "username" not in existing_sub:
            DB.execute("ALTER TABLE subscribers ADD COLUMN username TEXT DEFAULT ''")
        if "first_name" not in existing_sub:
            DB.execute("ALTER TABLE subscribers ADD COLUMN first_name TEXT DEFAULT ''")

        DB.execute("""CREATE TABLE IF NOT EXISTS ratings (
            user_id INTEGER, proxy_id TEXT, vote INTEGER, rated_at INTEGER,
            PRIMARY KEY(user_id, proxy_id)
        )""")
        DB.execute("CREATE TABLE IF NOT EXISTS bot_state (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        DB.execute("""CREATE TABLE IF NOT EXISTS banned_users (
            user_id INTEGER PRIMARY KEY,
            username TEXT DEFAULT '',
            reason TEXT DEFAULT '',
            banned_at INTEGER NOT NULL
        )""")
        DB.execute("""CREATE TABLE IF NOT EXISTS bot_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            first_name TEXT DEFAULT '',
            stars INTEGER NOT NULL,
            description TEXT DEFAULT '',
            created_at INTEGER NOT NULL
        )""")
        DB.execute("""CREATE TABLE IF NOT EXISTS user_actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )""")
        DB.execute("CREATE INDEX IF NOT EXISTS idx_actions_user ON user_actions(user_id)")
        DB.execute("""CREATE TABLE IF NOT EXISTS broadcasts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            sent_at INTEGER NOT NULL,
            recipients INTEGER DEFAULT 0
        )""")
        # جدول رسائل التواصل بين المالك والأعضاء
        DB.execute("""CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            sender TEXT NOT NULL,  -- 'owner' or 'user'
            message TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )""")
        DB.execute("DELETE FROM proxies WHERE proxy_type!='mtproto'")
        DB.execute("DELETE FROM seen_proxies WHERE proxy_id NOT IN (SELECT id FROM proxies)")
        DB.execute("DELETE FROM ratings WHERE proxy_id NOT IN (SELECT id FROM proxies)")
        DB.commit()

def db_one(sql, params=()):
    with DB_LOCK:
        return DB.execute(sql, params).fetchone()

def db_all(sql, params=()):
    with DB_LOCK:
        return DB.execute(sql, params).fetchall()

def db_run(sql, params=()):
    with DB_LOCK:
        cur = DB.execute(sql, params)
        DB.commit()
        return cur.rowcount

def db_upsert_proxy(item, source_id):
    if not item or item.get("proxy_type") != "mtproto":
        return False
    now = int(time.time())
    with DB_LOCK:
        existed = DB.execute("SELECT 1 FROM proxies WHERE id=?", (item["id"],)).fetchone() is not None
        if not existed:
            DB.execute("UPDATE proxies SET display_order=display_order+1 WHERE display_order>0")
            new_order = 0
        else:
            new_order = 0
        DB.execute("""INSERT INTO proxies
            (id,url,server,port,country,proxy_type,ping,uptime,source,created_at,last_seen,display_order)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
              url=excluded.url,
              country=CASE WHEN excluded.country!='' THEN excluded.country ELSE proxies.country END,
              ping=CASE WHEN excluded.ping>0 THEN excluded.ping ELSE proxies.ping END,
              uptime=COALESCE(excluded.uptime,proxies.uptime),
              source=CASE WHEN proxies.source='' THEN excluded.source ELSE proxies.source END,
              last_seen=excluded.last_seen""",
            (item["id"], item["url"], item["server"], item["port"],
             item.get("country", ""), item["proxy_type"], item.get("ping", 0),
             item.get("uptime"), source_id, now, now, new_order))
        DB.commit()
        return not existed

def db_save_source_stat(source_id, ok, found, new, note=""):
    db_run("""INSERT OR REPLACE INTO source_stats
        (source_id,fetched_at,http_ok,found_count,new_count,note) VALUES (?,?,?,?,?,?)""",
        (source_id, int(time.time()), int(bool(ok)), int(found), int(new), str(note)[:180]))

def is_banned(user_id):
    return db_one("SELECT 1 FROM banned_users WHERE user_id=?", (int(user_id),)) is not None

def log_user_action(user_id, action):
    try:
        db_run("INSERT INTO user_actions(user_id,action,created_at) VALUES(?,?,?)",
               (int(user_id), str(action)[:60], int(time.time())))
    except Exception:
        pass

# ============================ تحليل البروكسيات ============================
def _first(params, key, default=""):
    value = params.get(key, default)
    if isinstance(value, list):
        return str(value[0]) if value else default
    return str(value)

def normalize_country(value):
    value = str(value or "").strip().upper()
    return value if re.fullmatch(r"[A-Z]{2}", value) else ""

def make_proxy(kind, server, port, params=None, country="", ping=0, uptime=None):
    params = params or {}
    server = str(server or "").strip().rstrip(".")
    try:
        port = int(port)
    except (TypeError, ValueError):
        return None
    if not server or not (1 <= port <= 65535) or len(server) > 253:
        return None
    if re.search(r"[\s/?#@<>]", server):
        return None
    kind = str(kind or "").lower()
    if kind in ("proxy", "mtproto", "mtproxy"):
        proxy_type = "mtproto"
        secret = str(params.get("secret", "") or "").strip()
        if not secret or len(secret) > 512 or re.search(r"\s", secret):
            return None
        query = [("server", server), ("port", str(port)), ("secret", secret)]
        identity = "|".join((proxy_type, server.lower(), str(port), secret.lower()))
    else:
        return None
    pid = hashlib.sha256(identity.encode("utf-8", "ignore")).hexdigest()[:24]
    url = "https://t.me/proxy?" + urlencode(query)
    try:
        ping = max(0, int(ping or 0))
    except (TypeError, ValueError):
        ping = 0
    try:
        uptime = float(uptime) if uptime is not None else None
    except (TypeError, ValueError):
        uptime = None
    return {
        "id": pid, "url": url, "server": server, "port": port,
        "country": normalize_country(country), "proxy_type": proxy_type,
        "ping": ping, "uptime": uptime,
    }

def parse_proxy_link(link, country_hint=""):
    link = html.unescape(str(link or "")).strip().strip("\"'<>[](){}.,;")
    if len(link) > 2500:
        return None
    try:
        parsed = urlparse(link)
    except Exception:
        return None
    scheme = parsed.scheme.lower()
    host = (parsed.netloc or "").lower()
    path = parsed.path.strip("/").lower()
    if scheme == "tg":
        kind = host
    elif scheme in ("https", "http") and host in ("t.me", "www.t.me"):
        kind = path.split("/")[0] if path else ""
    else:
        return None
    if kind != "proxy":
        return None
    values = dict(parse_qsl(parsed.query, keep_blank_values=True))
    server = values.get("server", "")
    port = values.get("port", "")
    return make_proxy(kind, server, port, values,
                      values.get("country", values.get("countryCode", country_hint)),
                      values.get("ping", 0), values.get("uptime"))

def _walk_json(value, results, country_hint=""):
    if isinstance(value, dict):
        server = (value.get("server") or value.get("host") or value.get("ip") or
                  value.get("address") or value.get("hostname"))
        port = value.get("port")
        secret = value.get("secret")
        if server and port:
            kind = ("proxy" if secret else str(value.get("type") or value.get("protocol") or "").lower())
            params = {"secret": secret or ""}
            item = make_proxy(kind, server, port, params,
                              value.get("country") or value.get("country_code") or value.get("cc") or country_hint,
                              value.get("ping") or value.get("ping_ms") or 0,
                              value.get("uptime"))
            if item:
                results.append(item)
        for key, child in value.items():
            if isinstance(child, (dict, list)):
                _walk_json(child, results, country_hint)
            elif isinstance(child, str) and (child.startswith("tg://") or "t.me/proxy?" in child):
                item = parse_proxy_link(child, country_hint)
                if item:
                    results.append(item)
    elif isinstance(value, list):
        for child in value:
            _walk_json(child, results, country_hint)
    elif isinstance(value, str) and (value.startswith("tg://") or "t.me/proxy?" in value):
        item = parse_proxy_link(value, country_hint)
        if item:
            results.append(item)

def extract_items(body, source_kind, source_id):
    body = html.unescape(str(body or ""))
    items = []
    if source_kind in ("json", "private") or body.lstrip().startswith(("{", "[")):
        try:
            _walk_json(json.loads(body), items)
        except Exception:
            pass
    # نص عادي: server:port:secret أو links
    if source_kind in ("text", "web", "kira"):
        for line in body.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # صيغة server:port:secret
            if ":" in line and "://" not in line:
                parts = line.split(":")
                if len(parts) >= 3:
                    server, port, secret = parts[0], parts[1], ":".join(parts[2:])
                    item = make_proxy("proxy", server, port, {"secret": secret})
                    if item:
                        items.append(item)
    pattern = re.compile(r"(?:tg://proxy\?[^\s\"'<>]+|https?://t\.me/proxy\?[^\s\"'<>]+)", re.I)
    for match in pattern.findall(body):
        item = parse_proxy_link(match)
        if item:
            items.append(item)
    unique = {item["id"]: item for item in items if item.get("proxy_type") == "mtproto"}
    return list(unique.values())

# ============================ جلب المصادر ============================
def fetch_private_source():
    try:
        url = f"https://{PRIVATE_SOURCE['host']}/api/mtproto/list"
        headers = {
            "Authorization": f"Bearer {PRIVATE_SOURCE['token']}",
            "X-Signature": PRIVATE_SOURCE["signature"],
            "X-Timestamp": str(PRIVATE_SOURCE["timestamp"]),
        }
        r = HTTP.get(url, headers=headers, timeout=FETCH_TIMEOUT)
        r.raise_for_status()
        items = extract_items(r.text, "private", "private-sabatraveling")
        added = 0
        for item in items:
            if db_upsert_proxy(item, "private-sabatraveling"):
                added += 1
        db_save_source_stat("private-sabatraveling", True, len(items), added, "")
        return True, len(items), added, ""
    except Exception as exc:
        note = type(exc).__name__
        db_save_source_stat("private-sabatraveling", False, 0, 0, note)
        log.warning("private source failed: %s", note)
        return False, 0, 0, note

def fetch_one_source(source):
    source_id, url, source_kind = source
    if source_kind == "private":
        return fetch_private_source()
    try:
        response = HTTP.get(url, timeout=FETCH_TIMEOUT)
        response.raise_for_status()
        items = extract_items(response.text, source_kind, source_id)
        added = 0
        for item in items:
            if db_upsert_proxy(item, source_id):
                added += 1
        db_save_source_stat(source_id, True, len(items), added, "")
        return True, len(items), added, ""
    except Exception as exc:
        note = type(exc).__name__
        db_save_source_stat(source_id, False, 0, 0, note)
        log.warning("source %s failed: %s", source_id, note)
        return False, 0, 0, note

def refresh_sources(force=False):
    global LAST_REFRESH, LAST_REFRESH_RESULT
    with REFRESH_LOCK:
        now = time.time()
        if not force and now - LAST_REFRESH < REFRESH_CACHE_SECONDS:
            return dict(LAST_REFRESH_RESULT)
        log.info("Refreshing %d sources", len(PROXY_SOURCES))
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=FETCH_WORKERS) as executor:
            futures = [executor.submit(fetch_one_source, source) for source in PROXY_SOURCES]
            for future in concurrent.futures.as_completed(futures):
                try:
                    results.append(future.result())
                except Exception:
                    results.append((False, 0, 0, "worker-error"))
        ok_count = sum(1 for result in results if result[0])
        new_count = sum(result[2] for result in results)
        total = db_one("SELECT COUNT(*) AS n FROM proxies")["n"]
        LAST_REFRESH = time.time()
        LAST_REFRESH_RESULT = {
            "feeds_ok": ok_count, "feeds_total": len(PROXY_SOURCES),
            "new": new_count, "total": int(total),
        }
        log.info("Refresh done: %d/%d, %d new, %d stored",
                 ok_count, len(PROXY_SOURCES), new_count, total)
        return dict(LAST_REFRESH_RESULT)

# ============================ الفحص والفلترة ============================
def tcp_probe(server, port):
    started = time.monotonic()
    try:
        with socket.create_connection((server, int(port)), timeout=PROBE_TIMEOUT):
            return True, int((time.monotonic() - started) * 1000)
    except Exception:
        return False, 0

def get_candidates(uid, proxy_type=None, country=None, limit=MAX_CANDIDATES_TO_PROBE):
    now = int(time.time())
    query = """SELECT p.* FROM proxies p
        LEFT JOIN seen_proxies s ON s.proxy_id=p.id AND s.user_id=?
        WHERE s.proxy_id IS NULL
          AND (p.last_probe=0 OR p.port_open=1 OR p.last_probe<?)"""
    params = [int(uid), now - FAILED_RETRY_SECONDS]
    query += " AND p.proxy_type='mtproto'"
    if country:
        query += " AND p.country=?"
        params.append(normalize_country(country))
    query += (" ORDER BY CASE WHEN p.is_golden=1 THEN 0 ELSE 1 END, "
              "p.display_order ASC, CASE WHEN p.port_open=1 THEN 0 ELSE 1 END, "
              "p.last_seen DESC LIMIT ?")
    params.append(int(limit))
    return db_all(query, tuple(params))

def update_probe(pid, ok, ping):
    db_run("UPDATE proxies SET last_probe=?, port_open=?, ping=? WHERE id=?",
           (int(time.time()), 1 if ok else 0, int(ping), str(pid)))

def mark_seen_once(uid, pid):
    with DB_LOCK:
        cur = DB.execute("INSERT OR IGNORE INTO seen_proxies (user_id,proxy_id,seen_at) VALUES (?,?,?)",
                         (int(uid), str(pid), int(time.time())))
        DB.commit()
        return cur.rowcount == 1

def pick_new_proxy(uid, mode="random", proxy_type=None, country=None):
    candidates = get_candidates(uid, proxy_type, country)
    if not candidates:
        refresh_sources(force=False)
        candidates = get_candidates(uid, proxy_type, country)
    if not candidates:
        return None
    now = int(time.time())
    to_probe = [row for row in candidates if not row["last_probe"] or
                now - int(row["last_probe"]) >= PROBE_RECHECK_SECONDS]
    if to_probe:
        with concurrent.futures.ThreadPoolExecutor(max_workers=PROBE_WORKERS) as executor:
            future_map = {executor.submit(tcp_probe, row["server"], row["port"]): row for row in to_probe}
            for future in concurrent.futures.as_completed(future_map):
                row = future_map[future]
                try:
                    ok, ping = future.result()
                except Exception:
                    ok, ping = False, 0
                update_probe(row["id"], ok, ping)
    candidates = get_candidates(uid, proxy_type, country, limit=MAX_CANDIDATES_TO_PROBE)
    live = [row for row in candidates if int(row["port_open"] or 0) == 1]
    if not live:
        return None
    if mode == "fastest":
        live.sort(key=lambda row: (int(row["ping"] or 99999), -int(row["last_seen"])))
    elif mode == "strongest":
        live.sort(key=lambda row: (-(float(row["uptime"]) if row["uptime"] is not None else -1),
                                   int(row["ping"] or 99999)))
    elif mode == "newest":
        live.sort(key=lambda row: -int(row["last_seen"]))
    else:
        random.shuffle(live)
    for row in live:
        if mark_seen_once(uid, row["id"]):
            return row
    return None

def filter_dead_and_weak_proxies():
    log.info("بدء الفلترة التلقائية...")
    rows = db_all("SELECT id,server,port FROM proxies")
    if not rows:
        return
    dead_ids = []
    weak_ids = []
    def check(row):
        ok, ping = tcp_probe(row["server"], row["port"])
        return row["id"], ok, ping
    with concurrent.futures.ThreadPoolExecutor(max_workers=PROBE_WORKERS) as executor:
        futures = [executor.submit(check, row) for row in rows]
        for fut in concurrent.futures.as_completed(futures):
            try:
                pid, ok, ping = fut.result()
                if not ok:
                    dead_ids.append(pid)
                elif ping > WEAK_PING_THRESHOLD:
                    weak_ids.append(pid)
            except Exception:
                pass
    to_delete = dead_ids + weak_ids
    if to_delete:
        with DB_LOCK:
            for i in range(0, len(to_delete), 500):
                chunk = to_delete[i:i+500]
                marks = ",".join("?" for _ in chunk)
                DB.execute(f"DELETE FROM proxies WHERE id IN ({marks})", chunk)
                DB.execute(f"DELETE FROM seen_proxies WHERE proxy_id IN ({marks})", chunk)
                DB.execute(f"DELETE FROM ratings WHERE proxy_id IN ({marks})", chunk)
            DB.commit()
    log.info("الفلترة: حذف %d ميت + %d ضعيف = %d", len(dead_ids), len(weak_ids), len(to_delete))

# ============================ Telegram API ============================
def api_call(method, data=None, use_get=False, retries=2):
    url = BOT_API.format(BOT_TOKEN, method)
    last_error = None
    for attempt in range(retries):
        try:
            if use_get:
                response = HTTP.get(url, params=data or {}, timeout=TELEGRAM_TIMEOUT)
            else:
                response = HTTP.post(url, json=data or {}, timeout=TELEGRAM_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            if not payload.get("ok"):
                description = str(payload.get("description", "Telegram API error"))
                if "message is not modified" in description.lower():
                    return None
                raise RuntimeError(description)
            return payload.get("result")
        except Exception as exc:
            last_error = type(exc).__name__
            if attempt + 1 < retries:
                time.sleep(0.6)
    raise RuntimeError(f"Telegram {method} failed ({last_error or 'unknown'})")

def send_message(chat_id, text, markup=None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
               "disable_web_page_preview": True}
    if markup:
        payload["reply_markup"] = markup
    try:
        return api_call("sendMessage", payload)
    except Exception as exc:
        log.error("sendMessage failed: %s", type(exc).__name__)
        return None

def edit_message(chat_id, message_id, text, markup=None):
    payload = {"chat_id": chat_id, "message_id": message_id, "text": text,
               "parse_mode": "HTML", "disable_web_page_preview": True}
    if markup:
        payload["reply_markup"] = markup
    try:
        return api_call("editMessageText", payload)
    except Exception as exc:
        log.warning("editMessageText failed: %s", type(exc).__name__)
        return send_message(chat_id, text, markup)

def answer_callback(callback_id, text=""):
    try:
        data = {"callback_query_id": callback_id}
        if text:
            data["text"] = text[:180]
        api_call("answerCallbackQuery", data, retries=1)
    except Exception:
        pass

def run_async(function, *args):
    def runner():
        try:
            function(*args)
        except Exception as exc:
            log.exception("background task failed: %s", type(exc).__name__)
    threading.Thread(target=runner, daemon=True).start()

def send_photo(chat_id, photo_bytes, caption=""):
    url = BOT_API.format(BOT_TOKEN, "sendPhoto")
    files = {"photo": ("image.jpg", photo_bytes, "image/jpeg")}
    data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
    try:
        r = HTTP.post(url, data=data, files=files, timeout=90)
        r.raise_for_status()
        return r.json().get("result")
    except Exception as exc:
        log.error("sendPhoto failed: %s", type(exc).__name__)
        return None

def send_document(chat_id, file_bytes, filename, caption=""):
    url = BOT_API.format(BOT_TOKEN, "sendDocument")
    files = {"document": (filename, file_bytes, "application/octet-stream")}
    data = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
    try:
        r = HTTP.post(url, data=data, files=files, timeout=120)
        r.raise_for_status()
        return r.json().get("result")
    except Exception as exc:
        log.error("sendDocument failed: %s", type(exc).__name__)
        return None

# ============================ صور من نص (Text2Image) ============================
def generate_image_from_text(prompt):
    """استدعاء API إنشاء الصور. يُرجع (bytes, None) أو (None, error_message)."""
    try:
        url = "https://bus-ie.aibotplatform.com/assistant/vision/text2image"
        host = "bus-ie.aibotplatform.com"
        path = "/assistant/vision/text2image"
        app_id = "eieuihnl"
        secret_key = b"LgGWPf5cEnHRYWIj"
        device = {
            "clientID": "0e4d409a12b68dfc6e7924cbafd7d302c36efdc6b0b4ddc65546255c1fd02780",
            "clientVersion": "3.1.0.033", "clientRegion": "arab", "clientLanguage": "ar",
            "productBrand": "Infinix", "productLine": "HOT", "productModel": "Infinix",
            "osVersion": "xos16.3.0", "osLanguage": "ar"
        }
        ts = str(int(time.time()))
        nonce = str(uuid.uuid4())
        payload = {
            "metadata": {
                "requestID": f"2pc_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}",
                "businessName": "com.transsion.aiwallpaper",
                "appID": app_id,
                **device
            },
            "payload": {
                "param": {"size": {"height": 1576, "width": 720}, "style": "000"},
                "prompt": prompt
            }
        }
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        sign_str = f"app_id={app_id}&host={host}&nonce={nonce}&path={path}&timestamp={ts}{body}"
        signature = base64.b64encode(
            hmac.new(secret_key, sign_str.encode(), hashlib.sha256).digest()
        ).decode()
        headers = {
            "User-Agent": "okhttp/4.12.0", "Connection": "Keep-Alive",
            "Accept-Encoding": "gzip", "Signature": signature,
            "timestamp": ts, "nonce": nonce,
            "Content-Type": "application/json; charset=utf-8"
        }
        r = HTTP.post(url, data=body.encode(), headers=headers, timeout=70)
        if r.status_code != 200:
            return None, f"HTTP {r.status_code}"
        data = r.json()
        pr = data.get("payload") or {}
        # محاولة الحصول على الصورة
        for sec in ("resultImage", "thumbnailImage"):
            img = pr.get(sec) or {}
            if not img:
                continue
            b64 = img.get("imageBytes")
            if b64:
                if b64.startswith("data:"):
                    b64 = b64.split(",", 1)[1]
                try:
                    return base64.b64decode(b64), None
                except Exception:
                    pass
            for key in ("imageUrl", "standardFileKey"):
                u = img.get(key)
                if u and str(u).startswith("http"):
                    try:
                        resp = requests.get(u, timeout=60)
                        if resp.ok:
                            return resp.content, None
                    except Exception:
                        pass
        return None, "لم يتم العثور على صورة في الاستجابة"
    except Exception as exc:
        return None, type(exc).__name__

# ============================ لوحات المفاتيح ============================
def main_keyboard(user_id=None):
    rows = [
        [{"text": "🎲 عشوائي جديد", "callback_data": "R"},
         {"text": "⚡ الأسرع", "callback_data": "F"}],
        [{"text": "🏆 الأعلى ثباتاً", "callback_data": "B"},
         {"text": "🆕 الأحدث", "callback_data": "W"}],
        [{"text": "🌍 حسب الدولة", "callback_data": "C"}],
        [{"text": "🖼️ إنشاء صورة من نص", "callback_data": "IMG_MAKE"}],  # زر منفصل بلون مختلف
        [{"text": "❓ كيف يعمل", "callback_data": "HOW"}],
        [{"text": "⭐ تقييم البوت", "callback_data": "RATE"}],
        [{"text": "🔄 تحديث المصادر", "callback_data": "RF"},
         {"text": "📊 الإحصائيات", "callback_data": "S"}],
        [{"text": "📢 قناة المطور", "url": CHANNEL_URL}],
    ]
    if user_id is not None and is_owner_or_admin(user_id):
        rows.insert(6, [{"text": "🪄 لوحة المالك", "callback_data": "ADMIN"}])
    return {"inline_keyboard": rows}

def admin_keyboard():
    return {"inline_keyboard": [
        [{"text": "🚫 حظر عضو", "callback_data": "BAN"},
         {"text": "✅ حذف الحظر", "callback_data": "UNBAN"}],
        [{"text": "📊 إحصائيات تفصيلية", "callback_data": "ADM_STATS"}],
        [{"text": "🔍 كشف يوزرات المستخدمين", "callback_data": "EXPOSE_USERS"}],
        [{"text": "💬 تواصل مع أحد الأعضاء", "callback_data": "CONTACT_MENU"}],
        [{"text": "📢 إذاعة", "callback_data": "BCAST"}],
        [{"text": "📦 نسخة ZIP فورية", "callback_data": "ZIP_NOW"}],
        [{"text": "🏠 الرئيسية", "callback_data": "0"}],
    ]}

def home_text(name=""):
    name = html.escape(name or "صديقي")
    total = db_one("SELECT COUNT(*) AS n FROM proxies WHERE proxy_type='mtproto'")["n"]
    return (f"مرحباً بك {name} 🪄\n\n"
            "يسعدنا انضمامك.\n"
            "هذا البوت مخصص لعرض خوادم MTProto الوسيطة (Telegram Proxy)، "
            "لتسهيل الاتصال بخدمة تيليجرام.\n\n"
            f"📡 نوع البروكسي: MTProto\n"
            f"📦 عدد الخوادم المتاحة: <b>{total}</b>\n\n"
            "اضغط أحد الأزرار للاتصال بخوادم البروكسي 💫")

def show_home(chat_id, name="", target=None, user_id=None):
    text = home_text(name)
    markup = main_keyboard(user_id)
    if target:
        edit_message(target[0], target[1], text, markup)
    else:
        send_message(chat_id, text, markup)

def status_markup():
    return {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "0"}]]}

# ============================ بطاقة البروكسي ============================
def enrich_proxy_geo(row):
    data = dict(row)
    if data.get("country_name") or int(data.get("geo_checked") or 0) > int(time.time()) - 86400:
        return data
    server = str(data.get("server") or "").strip()
    if not server:
        return data
    now = int(time.time())
    values = {"country": data.get("country", ""), "country_name": "", "region": "",
              "city": "", "isp": "", "org": "", "asn": ""}
    try:
        response = HTTP.get("https://ipwho.is/" + server, timeout=3.5)
        response.raise_for_status()
        geo = response.json()
        if geo.get("success"):
            connection = geo.get("connection") or {}
            values.update({
                "country": normalize_country(geo.get("country_code")) or values["country"],
                "country_name": str(geo.get("country") or ""),
                "region": str(geo.get("region") or ""),
                "city": str(geo.get("city") or ""),
                "isp": str(connection.get("isp") or ""),
                "org": str(connection.get("org") or ""),
                "asn": str(connection.get("asn") or ""),
            })
    except Exception:
        pass
    try:
        with DB_LOCK:
            DB.execute("UPDATE proxies SET country=?,country_name=?,region=?,city=?,isp=?,org=?,asn=?,geo_checked=? WHERE id=?",
                       (values["country"], values["country_name"], values["region"], values["city"],
                        values["isp"], values["org"], values["asn"], now, data["id"]))
            DB.commit()
        data.update(values)
        data["geo_checked"] = now
    except Exception:
        pass
    return data

def proxy_card_text(row):
    row = enrich_proxy_geo(row)
    votes = db_one("SELECT SUM(CASE WHEN vote=1 THEN 1 ELSE 0 END) AS likes, SUM(CASE WHEN vote=-1 THEN 1 ELSE 0 END) AS dislikes FROM ratings WHERE proxy_id=?", (row["id"],))
    likes = int(votes["likes"] or 0)
    dislikes = int(votes["dislikes"] or 0)
    country_code = normalize_country(row.get("country"))
    flag = country_flag(country_code) if country_code else "🌐"
    country_display = row.get("country_name") or country_code or "غير محددة"
    ping = int(row.get("ping") or 0)
    uptime = row.get("uptime")
    query = dict(parse_qsl(urlparse(row["url"]).query, keep_blank_values=True))
    secret = query.get("secret", "")
    golden_badge = "👑 <b>بروكسي ذهبي</b>\n" if int(row.get("is_golden") or 0) == 1 else ""
    text = (f"{golden_badge}<b>🔷 Telegram MTProto Proxy</b>\n\n"
            f"{flag} الدولة: <b>{html.escape(str(country_display))}</b>\n")
    if row.get("city"):
        text += f"🏙 المدينة: <b>{html.escape(str(row['city']))}</b>\n"
    if row.get("region"):
        text += f"🗺 المنطقة: <b>{html.escape(str(row['region']))}</b>\n"
    text += (f"🖥 الخادم / IP: <code>{html.escape(str(row['server']))}</code>\n"
             f"🔌 المنفذ: <code>{int(row['port'])}</code>\n"
             f"🔐 السر (Secret): <code>{html.escape(secret or 'غير متوفر')}</code>\n"
             f"📡 زمن فحص المنفذ: <b>{ping} ms</b>\n")
    if row.get("isp"):
        text += f"📶 مزود الخدمة: <b>{html.escape(str(row['isp']))}</b>\n"
    if row.get("asn"):
        text += f"🧭 ASN: <b>{html.escape(str(row['asn']))}</b>\n"
    if uptime is not None:
        text += f"📈 الثبات المعلن: <b>{float(uptime):.1f}%</b>\n"
    text += f"\n👍 يعمل: <b>{likes}</b> | 👎 لا يعمل: <b>{dislikes}</b>\n"
    text += "\n✅ اجتاز فحص اتصال TCP.\n"
    text += "<i>بيانات الموقع تقريبية وقد لا تتوفر لكل الخوادم.</i>"
    return text

def proxy_card_markup(row, user_id=None):
    full_link = row["url"]
    share_title = "🔷 بروكسي MTProto مجاني وسريع\nافتح الرابط في تيليجرام:"
    share_url = f"https://t.me/share/url?url={quote(full_link, safe='')}&text={quote(share_title, safe='')}"
    return {"inline_keyboard": [
        [{"text": "⚡ فتح البروكسي في تيليجرام", "url": full_link}],
        [{"text": "📋 نسخ البروكسي", "callback_data": "COPY:" + row["id"]},
         {"text": "📤 مشاركة صديق", "url": share_url}],
        [{"text": "👍 يعمل", "callback_data": "LIKE:" + row["id"]},
         {"text": "👎 لا يعمل", "callback_data": "DISLIKE:" + row["id"]}],
        [{"text": "➡️ بروكسي جديد", "callback_data": "N"},
         {"text": "🏠 الرئيسية", "callback_data": "0"}],
    ]}

def send_new_proxy(chat_id, uid, mode="random", proxy_type=None, country=None, target=None):
    status_text = "چـاري البحـث عن بـروكسـي 🔍"
    if target:
        edit_message(target[0], target[1], status_text, status_markup())
    else:
        sent = send_message(chat_id, status_text, status_markup())
        if sent:
            target = (chat_id, sent.get("message_id"))
    if is_banned(uid):
        if target:
            edit_message(target[0], target[1], "🚫 أنت محظور. للتواصل مع الإدارة.", status_markup())
        return
    row = pick_new_proxy(uid, mode, proxy_type, country)
    if not row:
        text = ("⚠️ <b>لم أجد بروكسياً جديداً متاحاً الآن.</b>\n\n"
                "لم أعرض بروكسياً قديماً أو مكرراً. اضغط تحديث المصادر لاحقاً.")
        markup = {"inline_keyboard": [
            [{"text": "🔄 تحديث المصادر", "callback_data": "RF"}],
            [{"text": "🏠 الرئيسية", "callback_data": "0"}],
        ]}
        if target:
            edit_message(target[0], target[1], text, markup)
        else:
            send_message(chat_id, text, markup)
        return
    text = proxy_card_text(row)
    markup = proxy_card_markup(row, uid)
    if target:
        edit_message(target[0], target[1], text, markup)
    else:
        send_message(chat_id, text, markup)

def show_countries(chat_id, target=None):
    rows = db_all("""SELECT country, COUNT(*) AS n FROM proxies
                    WHERE country!='' GROUP BY country ORDER BY n DESC LIMIT 40""")
    if not rows:
        text = "ℹ️ لا توفر المصادر الحالية معلومات دولة كافية. جرّب العشوائي."
        if target:
            edit_message(target[0], target[1], text, status_markup())
        else:
            send_message(chat_id, text, status_markup())
        return
    buttons = []
    line = []
    for row in rows:
        code = normalize_country(row["country"])
        if not code:
            continue
        flag = country_flag(code)
        line.append({"text": f"{flag} ({row['n']})", "callback_data": f"T:{code}"})
        if len(line) == 3:
            buttons.append(line)
            line = []
    if line:
        buttons.append(line)
    buttons.append([{"text": "🏠 الرئيسية", "callback_data": "0"}])
    text = "🌍 <b>اختر دولة لعرض بروكسيها فوراً</b>"
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": buttons})
    else:
        send_message(chat_id, text, {"inline_keyboard": buttons})

def show_stats(chat_id, target=None):
    total = db_one("SELECT COUNT(*) AS n FROM proxies")["n"]
    live = db_one("SELECT COUNT(*) AS n FROM proxies WHERE port_open=1")["n"]
    seen = db_one("SELECT COUNT(*) AS n FROM seen_proxies")["n"]
    users = db_one("SELECT COUNT(*) AS n FROM subscribers")["n"]
    src_last = db_one("SELECT COUNT(*) AS n FROM source_stats WHERE http_ok=1 AND fetched_at>=?", (int(time.time()) - 3600,))["n"]
    text = ("📊 <b>إحصائيات البوت</b>\n\n"
            f"📦 إجمالي البروكسيات: <b>{total}</b>\n"
            f"🟢 منافذ تعمل: <b>{live}</b>\n"
            f"👁 مرات العرض: <b>{seen}</b>\n"
            f"👥 المستخدمون: <b>{users}</b>\n"
            f"🌐 المصادر التي ردت: <b>{src_last}/{len(PROXY_SOURCES)}</b>\n"
            f"📡 إجمالي المصادر: <b>{len(PROXY_SOURCES)}</b>")
    if target:
        edit_message(target[0], target[1], text, status_markup())
    else:
        send_message(chat_id, text, status_markup())

def refresh_and_report(chat_id, target=None):
    text = "🔄 أجلب القوائم من المصادر وأزيل التكرار..."
    if target:
        edit_message(target[0], target[1], text, status_markup())
    else:
        sent = send_message(chat_id, text, status_markup())
        if sent:
            target = (chat_id, sent.get("message_id"))
    result = refresh_sources(force=True)
    report = ("✅ <b>اكتمل تحديث المصادر</b>\n\n"
              f"🌐 مصادر استجابت: <b>{result['feeds_ok']}/{result['feeds_total']}</b>\n"
              f"🆕 بروكسيات جديدة: <b>{result['new']}</b>\n"
              f"📦 إجمالي المخزون: <b>{result['total']}</b>\n\n"
              "البروكسيات القديمة تبقى، والجديدة تُعرض في المقدمة.")
    markup = {"inline_keyboard": [
        [{"text": "🎲 جرّب بروكسياً جديداً", "callback_data": "R"}],
        [{"text": "🏠 الرئيسية", "callback_data": "0"}],
    ]}
    if target:
        edit_message(target[0], target[1], report, markup)
    else:
        send_message(chat_id, report, markup)

def show_how_it_works(chat_id, target=None):
    text = ("❓ <b>كيف يعمل البوت</b>\n\n"
            "🪄 <b>لماذا صُمم هذا البوت؟</b>\n"
            "بسبب حظر تيليجرام في الأردن والعراق وبعض الدول، "
            "تم تصميم هذا البوت لتوفير بروكسيات MTProto تعمل على تجاوز الحظر "
            "وإعادة الاتصال بخدمة تيليجرام بسرعة وأمان.\n\n"
            "📌 <b>شرح الأزرار:</b>\n\n"
            "🎲 <b>عشوائي جديد</b> — يعرض بروكسي عشوائي لم يظهر لك سابقاً.\n"
            "⚡ <b>الأسرع</b> — يعرض أسرع بروكسي متاح حسب زمن الفحص.\n"
            "🏆 <b>الأعلى ثباتاً</b> — يعرض بروكسي بنسبة ثبات عالية.\n"
            "🆕 <b>الأحدث</b> — يعرض آخر بروكسي تم إضافته.\n"
            "🌍 <b>حسب الدولة</b> — اختر دولة (بالأعلام) لعرض بروكسيها فوراً.\n"
            "🖼️ <b>إنشاء صورة من نص</b> — اكتب وصفاً وسيتم إنشاء صورة لك.\n"
            "❓ <b>كيف يعمل</b> — هذه الصفحة.\n"
            "⭐ <b>تقييم البوت</b> — قيّم البوت وشارك رأيك.\n"
            "🔄 <b>تحديث المصادر</b> — جلب بروكسيات جديدة من المصادر.\n"
            "📊 <b>الإحصائيات</b> — عرض إحصائيات البوت.\n\n"
            "📌 <b>أزرار بطاقة البروكسي:</b>\n"
            "⚡ <b>فتح البروكسي</b> — يفتح البروكسي مباشرة في تيليجرام.\n"
            "📋 <b>نسخ البروكسي</b> — ينسخ رابط البروكسي الكامل.\n"
            "📤 <b>مشاركة صديق</b> — يشارك رابط البروكسي الكامل مع صديق.\n"
            "👍 <b>يعمل</b> / 👎 <b>لا يعمل</b> — قيّم البروكسي لمساعدة الآخرين.\n\n"
            "⚠️ <b>ملاحظة:</b> البوت لا يعرض أي بروكسي مرتين لنفس المستخدم.")
    if target:
        edit_message(target[0], target[1], text, status_markup())
    else:
        send_message(chat_id, text, status_markup())

# ============================ إنشاء صور من نص ============================
def show_image_menu(chat_id, target=None):
    text = ("🖼️ <b>إنشاء صورة من نص</b>\n\n"
            "اكتب وصفاً لما تريد رسمه، وسأقوم بإنشاء صورة لك.\n\n"
            "مثال: «قطة لطيفة تحت السماء الزرقاء»\n\n"
            "⚠️ قد تستغرق العملية بعض الوقت.")
    markup = {"inline_keyboard": [
        [{"text": "✍️ اكتب الوصف الآن", "callback_data": "IMG_PROMPT"}],
        [{"text": "🏠 الرئيسية", "callback_data": "0"}],
    ]}
    if target:
        edit_message(target[0], target[1], text, markup)
    else:
        send_message(chat_id, text, markup)

def handle_image_prompt(chat_id, user_id, prompt, target=None):
    # إرسال "تم انشاء صورة بنجاح جاري الارسال..." عند النجاح فقط
    img_bytes, err = generate_image_from_text(prompt)
    if img_bytes:
        if target:
            edit_message(target[0], target[1],
                         "✅ <b>تم انشاء صورة بنجاح جاري الارسال...</b>",
                         status_markup())
        else:
            send_message(chat_id, "✅ <b>تم انشاء صورة بنجاح جاري الارسال...</b>", status_markup())
        res = send_photo(chat_id, img_bytes, caption=f"🖼️ <b>صورتك جاهزة!</b>\n\nالوصف: {html.escape(prompt[:200])}")
        if not res:
            send_message(chat_id, "❌ فشل إرسال الصورة، حاول مرة أخرى.", main_keyboard(user_id))
    else:
        if target:
            edit_message(target[0], target[1],
                         f"❌ <b>لم يرجع بصوره</b> — لم يتم إنشاء الصورة.\nالخطأ: {html.escape(str(err or 'غير معروف'))}",
                         main_keyboard(user_id))
        else:
            send_message(chat_id,
                         f"❌ <b>لم يرجع بصوره</b> — لم يتم إنشاء الصورة.\nالخطأ: {html.escape(str(err or 'غير معروف'))}",
                         main_keyboard(user_id))

# ============================ تقييم البوت ============================
def show_rating_menu(chat_id, target=None):
    text = "⭐ <b>تقييم البوت</b>\n\nاختر ما تريد:"
    buttons = [
        [{"text": "⭐ تقييم", "callback_data": "RATE_NEW"}],
        [{"text": "📋 عرض التقييمات", "callback_data": "RATE_LIST:0"}],
        [{"text": "🏠 الرئيسية", "callback_data": "0"}],
    ]
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": buttons})
    else:
        send_message(chat_id, text, {"inline_keyboard": buttons})

def show_reviews_list(chat_id, target=None, page=0):
    per_page = 5
    total = db_one("SELECT COUNT(*) AS n FROM bot_reviews")["n"]
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, pages - 1))
    rows = db_all("SELECT * FROM bot_reviews ORDER BY id DESC LIMIT ? OFFSET ?", (per_page, page * per_page))
    text = f"📋 <b>تقييمات البوت</b> — صفحة {page+1}/{pages}\n\n"
    if not rows:
        text += "لا توجد تقييمات بعد."
    else:
        for r in rows:
            stars = "⭐" * int(r["stars"])
            name = html.escape(str(r["first_name"] or "مستخدم"))
            desc = html.escape(str(r["description"] or ""))[:120]
            text += f"{stars} — <b>{name}</b>\n"
            if desc:
                text += f"<i>{desc}</i>\n"
            text += "\n"
    nav = []
    if page > 0:
        nav.append({"text": "⏪ السابق", "callback_data": f"RATE_LIST:{page-1}"})
    if page < pages - 1:
        nav.append({"text": "التالي ⏩", "callback_data": f"RATE_LIST:{page+1}"})
    buttons = []
    if nav:
        buttons.append(nav)
    buttons.append([{"text": "⭐ تقييم جديد", "callback_data": "RATE_NEW"}])
    buttons.append([{"text": "🏠 الرئيسية", "callback_data": "0"}])
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": buttons})
    else:
        send_message(chat_id, text, {"inline_keyboard": buttons})

def start_rating(chat_id, user_id, target=None):
    text = "⭐ <b>اختر عدد النجوم:</b>"
    buttons = []
    for i in range(1, 6):
        buttons.append([{"text": "⭐" * i, "callback_data": f"RATE_STARS:{i}"}])
    buttons.append([{"text": "🏠 الرئيسية", "callback_data": "0"}])
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": buttons})
    else:
        send_message(chat_id, text, {"inline_keyboard": buttons})

# ============================ لوحة المالك: إحصائيات ============================
def show_admin_stats(chat_id, target=None):
    total_users = db_one("SELECT COUNT(*) AS n FROM subscribers")["n"]
    banned = db_one("SELECT COUNT(*) AS n FROM banned_users")["n"]
    total_proxies = db_one("SELECT COUNT(*) AS n FROM proxies")["n"]
    golden = db_one("SELECT COUNT(*) AS n FROM proxies WHERE is_golden=1")["n"]
    reviews = db_one("SELECT COUNT(*) AS n FROM bot_reviews")["n"]
    avg_stars = db_one("SELECT AVG(stars) AS a FROM bot_reviews")["a"] or 0
    actions = db_all("SELECT user_id, COUNT(*) AS cnt FROM user_actions GROUP BY user_id ORDER BY cnt DESC LIMIT 10")
    text = ("📊 <b>إحصائيات تفصيلية</b>\n\n"
            f"👥 المستخدمون: <b>{total_users}</b>\n"
            f"🚫 المحظورون: <b>{banned}</b>\n"
            f"📦 البروكسيات: <b>{total_proxies}</b>\n"
            f"👑 الذهبية: <b>{golden}</b>\n"
            f"⭐ التقييمات: <b>{reviews}</b> (متوسط {avg_stars:.1f})\n\n"
            "<b>أكثر المستخدمين تفاعلاً:</b>\n")
    for row in actions:
        sub = db_one("SELECT first_name, username FROM subscribers WHERE user_id=?", (row["user_id"],))
        name = sub["first_name"] if sub else "مجهول"
        uname = sub["username"] if sub and sub["username"] else ""
        text += f"• {html.escape(name)} {('@'+uname) if uname else ''} — {row['cnt']} فعل\n"
    text += "\n<b>أحدث المستخدمين:</b>\n"
    recent = db_all("SELECT user_id, first_name, username FROM subscribers ORDER BY first_seen DESC LIMIT 10")
    for r in recent:
        text += f"• {html.escape(r['first_name'] or 'مستخدم')} ({r['user_id']})\n"
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "0"}]]})
    else:
        send_message(chat_id, text, {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "0"}]]})

# ============================ كشف اليوزرات ============================
def show_expose_users(chat_id, target=None, page=0):
    per_page = 10
    total = db_one("SELECT COUNT(*) AS n FROM subscribers")["n"]
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, pages - 1))
    rows = db_all("SELECT * FROM subscribers ORDER BY first_seen DESC LIMIT ? OFFSET ?",
                  (per_page, page * per_page))
    text = f"🔍 <b>كشف يوزرات المستخدمين</b> — صفحة {page+1}/{pages}\n\n"
    if not rows:
        text += "لا يوجد مستخدمون."
    else:
        for r in rows:
            uid = r["user_id"]
            name = html.escape(str(r["first_name"] or "مستخدم"))
            uname = str(r["username"] or "")
            if uname:
                text += f"• <b>{name}</b> — @{html.escape(uname)} (ID: <code>{uid}</code>)\n"
            else:
                text += f"• <b>{name}</b> — بدون يوزر (ID: <code>{uid}</code>)\n"
    nav = []
    if page > 0:
        nav.append({"text": "⏪ السابق", "callback_data": f"EXPOSE_USERS:{page-1}"})
    if page < pages - 1:
        nav.append({"text": "التالي ⏩", "callback_data": f"EXPOSE_USERS:{page+1}"})
    buttons = []
    if nav:
        buttons.append(nav)
    buttons.append([{"text": "🏠 لوحة المالك", "callback_data": "ADMIN"}])
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": buttons})
    else:
        send_message(chat_id, text, {"inline_keyboard": buttons})

# ============================ نظام التواصل مع الأعضاء ============================
def show_contact_menu(chat_id, target=None, page=0):
    per_page = 8
    total = db_one("SELECT COUNT(*) AS n FROM subscribers")["n"]
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, pages - 1))
    rows = db_all("SELECT * FROM subscribers ORDER BY first_seen DESC LIMIT ? OFFSET ?",
                  (per_page, page * per_page))
    buttons = []
    for r in rows:
        uid = int(r["user_id"])
        name = str(r["first_name"] or "مستخدم")
        # اسم الزر: «الاسم» كما هو مطلوب
        label = f"«{name}»"
        buttons.append([{"text": label, "callback_data": f"CONTACT_PICK:{uid}"}])
    if not buttons:
        text = "لا يوجد مستخدمون للتواصل معهم."
        buttons.append([{"text": "🏠 لوحة المالك", "callback_data": "ADMIN"}])
    else:
        text = ("💬 <b>تواصل مع أحد الأعضاء</b>\n\n"
                "اختر عضواً لبدء محادثة معه:")
    nav = []
    if page > 0:
        nav.append({"text": "⏪ السابق", "callback_data": f"CONTACT_MENU:{page-1}"})
    if page < pages - 1:
        nav.append({"text": "التالي ⏩", "callback_data": f"CONTACT_MENU:{page+1}"})
    if nav:
        buttons.append(nav)
    buttons.append([{"text": "🏠 لوحة المالك", "callback_data": "ADMIN"}])
    if target:
        edit_message(target[0], target[1], text, {"inline_keyboard": buttons})
    else:
        send_message(chat_id, text, {"inline_keyboard": buttons})

def start_contact_with_user(owner_chat_id, owner_id, target_user_id):
    sub = db_one("SELECT * FROM subscribers WHERE user_id=?", (int(target_user_id),))
    if not sub:
        send_message(owner_chat_id, "❌ لم أجد هذا المستخدم.", admin_keyboard())
        return
    user_chat_id = int(sub["chat_id"])
    # حالة المالك
    CONTACT_STATES[int(owner_id)] = {
        "target_user_id": int(target_user_id),
        "target_chat_id": user_chat_id,
        "active": True,
    }
    # حالة المستخدم
    USER_CONTACT_STATES[int(target_user_id)] = {
        "owner_chat_id": owner_chat_id,
        "owner_id": int(owner_id),
        "active": True,
    }
    name = str(sub["first_name"] or "العضو")
    send_message(owner_chat_id,
                 f"✅ <b>بدأت المحادثة مع «{html.escape(name)}»</b>\n\n"
                 f"أرسل رسالتك الآن. أي رسالة ترسلها ستُرسل إلى العضو.\n"
                 f"اضغط <b>إيقاف المحادثة</b> لإنهائها.",
                 {"inline_keyboard": [
                     [{"text": "⏹️ إيقاف المحادثة", "callback_data": "CONTACT_STOP"}],
                     [{"text": "🏠 لوحة المالك", "callback_data": "ADMIN"}],
                 ]})
    # إشعار العضو
    send_message(user_chat_id,
                 f"💬 <b>لديك محادثة جديدة من إدارة البوت</b>\n\n"
                 f"يمكنك الرد الآن، وسيصل ردك إلى الإدارة.",
                 {"inline_keyboard": [
                     [{"text": "⏹️ إنهاء المحادثة", "callback_data": "USER_CONTACT_STOP"}],
                 ]})

def stop_contact(owner_chat_id, owner_id):
    state = CONTACT_STATES.pop(int(owner_id), None)
    if not state:
        send_message(owner_chat_id, "ℹ️ لا توجد محادثة نشطة.", admin_keyboard())
        return
    target_user_id = state.get("target_user_id")
    target_chat_id = state.get("target_chat_id")
    USER_CONTACT_STATES.pop(int(target_user_id), None)
    send_message(owner_chat_id, "⏹️ <b>تم إيقاف المحادثة.</b>", admin_keyboard())
    if target_chat_id:
        send_message(target_chat_id, "⏹️ <b>تم إيقاف المحادثة مع الإدارة.</b>")

def stop_user_contact(user_chat_id, user_id):
    state = USER_CONTACT_STATES.pop(int(user_id), None)
    if state:
        owner_chat_id = state.get("owner_chat_id")
        owner_id = state.get("owner_id")
        CONTACT_STATES.pop(int(owner_id), None)
        send_message(owner_chat_id, "⏹️ <b>قام العضو بإنهاء المحادثة.</b>", admin_keyboard())
    send_message(user_chat_id, "⏹️ <b>تم إنهاء المحادثة.</b>", main_keyboard(user_id))

# ============================ النسخة ZIP ============================
def build_zip_backup():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        with DB_LOCK:
            backup = sqlite3.connect(":memory:")
            DB.backup(backup)
            db_dump = io.BytesIO()
            for line in backup.iterdump():
                db_dump.write((line + "\n").encode("utf-8"))
            zf.writestr("database_dump.sql", db_dump.getvalue())
            backup.close()
        with DB_LOCK:
            proxies = [dict(r) for r in DB.execute("SELECT * FROM proxies").fetchall()]
            users = [dict(r) for r in DB.execute("SELECT * FROM subscribers").fetchall()]
            ratings = [dict(r) for r in DB.execute("SELECT * FROM ratings").fetchall()]
            banned = [dict(r) for r in DB.execute("SELECT * FROM banned_users").fetchall()]
            reviews = [dict(r) for r in DB.execute("SELECT * FROM bot_reviews").fetchall()]
        def csv_bytes(rows, fields):
            s = io.StringIO()
            w = csv.DictWriter(s, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for row in rows:
                w.writerow(row)
            return s.getvalue().encode("utf-8-sig")
        zf.writestr("proxies.csv", csv_bytes(proxies, ["id","server","port","country","ping","uptime","is_golden","url"]))
        zf.writestr("users.csv", csv_bytes(users, ["user_id","first_name","username","first_seen"]))
        zf.writestr("ratings.csv", csv_bytes(ratings, ["user_id","proxy_id","vote","rated_at"]))
        zf.writestr("banned.csv", csv_bytes(banned, ["user_id","username","reason","banned_at"]))
        zf.writestr("reviews.csv", csv_bytes(reviews, ["user_id","first_name","stars","description","created_at"]))
        report = (f"تقرير البوت الشهري\n"
                  f"التاريخ: {datetime.now(timezone.utc).isoformat()}\n"
                  f"البروكسيات: {len(proxies)}\n"
                  f"المستخدمون: {len(users)}\n"
                  f"المحظورون: {len(banned)}\n"
                  f"التقييمات: {len(reviews)}\n")
        zf.writestr("report.txt", report.encode("utf-8"))
    return buf.getvalue()

def send_zip_backup(chat_id):
    if int(chat_id) not in (OWNER_ID, ADMIN_ID):
        return
    try:
        data = build_zip_backup()
        caption = "📦 نسخة ZIP شهرية: قاعدة البيانات + البروكسيات + المستخدمون + المحظورون + التقييمات."
        send_document(chat_id, data, ZIP_FILE_NAME, caption)
        log.info("ZIP backup sent")
    except Exception as exc:
        log.exception("ZIP backup failed: %s", type(exc).__name__)

# ============================ المهام التلقائية ============================
def daily_refresh_loop():
    while True:
        time.sleep(DAILY_REFRESH_SECONDS)
        try:
            log.info("تحديث يومي تلقائي...")
            refresh_sources(force=True)
        except Exception as exc:
            log.exception("daily refresh failed: %s", type(exc).__name__)

def filter_loop():
    while True:
        time.sleep(FILTER_INTERVAL_SECONDS)
        try:
            filter_dead_and_weak_proxies()
        except Exception as exc:
            log.exception("filter failed: %s", type(exc).__name__)

def zip_backup_loop():
    while True:
        time.sleep(ZIP_BACKUP_INTERVAL)
        try:
            send_zip_backup(OWNER_ID)
        except Exception as exc:
            log.exception("ZIP loop failed: %s", type(exc).__name__)

# ============================ معالجة الرسائل ============================
def load_offset():
    try:
        row = db_one("SELECT value FROM bot_state WHERE key='telegram_update_offset'")
        return int(row["value"]) if row else None
    except Exception:
        return None

def save_offset(offset):
    try:
        db_run("INSERT OR REPLACE INTO bot_state(key,value) VALUES('telegram_update_offset',?)", (str(int(offset)),))
    except Exception:
        pass

def handle_message(message):
    chat = message.get("chat") or {}
    user = message.get("from") or {}
    chat_id = chat.get("id")
    user_id = user.get("id")
    text = (message.get("text") or "").strip()
    if not chat_id or not user_id:
        return
    db_run("""INSERT OR REPLACE INTO subscribers(chat_id,user_id,first_seen,username,first_name)
              VALUES(?,?,COALESCE((SELECT first_seen FROM subscribers WHERE chat_id=?),?),?,?)""",
           (int(chat_id), int(user_id), int(chat_id), int(time.time()),
            str(user.get("username") or "").lower(), str(user.get("first_name") or "")))

    if is_banned(user_id):
        send_message(chat_id, "🚫 <b>أنت محظور.</b>\nللفهم سبب التواصل مع الإدارة.", status_markup())
        return

    # ---------- تواصل: رسالة من عضو إلى المالك ----------
    if int(user_id) in USER_CONTACT_STATES and text:
        state = USER_CONTACT_STATES[int(user_id)]
        if state.get("active"):
            owner_chat_id = state.get("owner_chat_id")
            db_run("INSERT INTO contact_messages(user_id,sender,message,created_at) VALUES(?,?,?,?)",
                   (int(user_id), "user", text[:2000], int(time.time())))
            name = html.escape(user.get("first_name") or "عضو")
            send_message(owner_chat_id,
                         f"💬 <b>رسالة من «{name}»</b>\n\n{html.escape(text[:2000])}")
        return

    # ---------- تواصل: رسالة من المالك إلى عضو ----------
    if int(user_id) in CONTACT_STATES and text:
        state = CONTACT_STATES[int(user_id)]
        if state.get("active"):
            target_chat_id = state.get("target_chat_id")
            target_user_id = state.get("target_user_id")
            db_run("INSERT INTO contact_messages(user_id,sender,message,created_at) VALUES(?,?,?,?)",
                   (int(target_user_id), "owner", text[:2000], int(time.time())))
            send_message(target_chat_id,
                         f"💬 <b>رسالة من إدارة البوت</b>\n\n{html.escape(text[:2000])}")
            send_message(chat_id, "✅ تم إرسال الرسالة.", {"inline_keyboard": [
                [{"text": "⏹️ إيقاف المحادثة", "callback_data": "CONTACT_STOP"}],
                [{"text": "🏠 لوحة المالك", "callback_data": "ADMIN"}],
            ]})
        return

    # ---------- إنشاء صورة: استقبال الوصف ----------
    if int(user_id) in IMAGE_STATES:
        state = IMAGE_STATES.pop(int(user_id), None)
        if state and state.get("stage") == "waiting_prompt":
            if not text:
                send_message(chat_id, "❌ أرسل وصفاً نصياً صالحاً.", main_keyboard(user_id))
                return
            send_message(chat_id, "⏳ <b>جاري إنشاء الصورة...</b>", status_markup())
            run_async(handle_image_prompt, chat_id, user_id, text, None)
            return

    # إلغاء الإذاعة
    if int(user_id) in BROADCAST_STATES and (text.startswith("/cancel") or not text):
        BROADCAST_STATES.discard(int(user_id))
        send_message(chat_id, "✅ تم إلغاء الإذاعة.", admin_keyboard())
        return

    # تنفيذ الإذاعة
    if int(user_id) in BROADCAST_STATES and text:
        BROADCAST_STATES.discard(int(user_id))
        if not is_owner_or_admin(user_id):
            return
        recipients = db_all("SELECT chat_id FROM subscribers")
        sent_count = 0
        for r in recipients:
            if send_message(r["chat_id"], f"📢 <b>إذاعة من الإدارة:</b>\n\n{html.escape(text)}"):
                sent_count += 1
                time.sleep(0.05)
        db_run("INSERT INTO broadcasts(text,sent_at,recipients) VALUES(?,?,?)",
               (text, int(time.time()), sent_count))
        send_message(chat_id, f"✅ تم إرسال الإذاعة إلى {sent_count} مستخدم.", admin_keyboard())
        return

    # تقييم — وصف
    if int(user_id) in RATING_STATES:
        state = RATING_STATES[int(user_id)]
        if state.get("stage") == "waiting_desc":
            if time.time() - state.get("ts", 0) > RATING_DESC_TIMEOUT:
                stars = state.get("stars", 5)
                db_run("INSERT INTO bot_reviews(user_id,first_name,stars,description,created_at) VALUES(?,?,?,?,?)",
                       (int(user_id), str(user.get("first_name") or ""), stars, "", int(time.time())))
                RATING_STATES.pop(int(user_id), None)
                send_message(chat_id, "⏰ انتهت المهلة — تم نشر تقييمك بدون وصف.", main_keyboard(user_id))
                return
            if text:
                stars = state.get("stars", 5)
                db_run("INSERT INTO bot_reviews(user_id,first_name,stars,description,created_at) VALUES(?,?,?,?,?)",
                       (int(user_id), str(user.get("first_name") or ""), stars, text[:500], int(time.time())))
                RATING_STATES.pop(int(user_id), None)
                send_message(chat_id, "✅ شكراً! تم نشر تقييمك.", main_keyboard(user_id))
                return

    # أوامر الأدمن
    if is_owner_or_admin(user_id) and int(user_id) in ADMIN_STATES:
        state = ADMIN_STATES[int(user_id)]
        action = state.get("action")
        ADMIN_STATES.pop(int(user_id), None)
        if action == "ban" and text:
            target = None
            if text.isdigit():
                target = int(text)
            else:
                sub = db_one("SELECT user_id FROM subscribers WHERE username=?", (text.lstrip("@").lower(),))
                if sub:
                    target = int(sub["user_id"])
            if target:
                sub = db_one("SELECT username FROM subscribers WHERE user_id=?", (target,))
                uname = sub["username"] if sub else ""
                db_run("INSERT OR REPLACE INTO banned_users(user_id,username,reason,banned_at) VALUES(?,?,?,?)",
                       (target, uname, text, int(time.time())))
                send_message(chat_id, f"✅ تم حظر {target}.", admin_keyboard())
                try:
                    send_message(target, "🚫 <b>تم حظرك من البوت.</b>\nللفهم سبب التواصل مع الإدارة.")
                except Exception:
                    pass
            else:
                send_message(chat_id, "❌ لم أجد العضو. تأكد من ID أو @username.", admin_keyboard())
        elif action == "unban" and text:
            target = int(text) if text.isdigit() else None
            if target:
                db_run("DELETE FROM banned_users WHERE user_id=?", (target,))
                send_message(chat_id, f"✅ تم حذف حظر {target}.", admin_keyboard())
            else:
                send_message(chat_id, "❌ أدخل ID صالح.", admin_keyboard())
        return

    if text.startswith("/start") or text.startswith("/menu"):
        show_home(chat_id, user.get("first_name", ""), user_id=user_id)
    elif text.startswith("/help"):
        show_how_it_works(chat_id)
    else:
        show_home(chat_id, user.get("first_name", ""), user_id=user_id)

def handle_callback(callback):
    callback_id = callback.get("id")
    data = str(callback.get("data") or "")
    message = callback.get("message") or {}
    chat = message.get("chat") or {}
    user = callback.get("from") or {}
    chat_id = chat.get("id")
    message_id = message.get("message_id")
    user_id = user.get("id")
    if not chat_id or not user_id:
        if callback_id:
            answer_callback(callback_id)
        return

    if is_banned(user_id):
        if callback_id:
            answer_callback(callback_id, "🚫 أنت محظور")
        send_message(chat_id, "🚫 <b>أنت محظور.</b>\nللفهم سبب التواصل مع الإدارة.", status_markup())
        return

    is_rating = data.startswith("LIKE:") or data.startswith("DISLIKE:") or data.startswith("RATE")
    if callback_id and not is_rating:
        answer_callback(callback_id)

    log_user_action(user_id, data[:40])
    target = (chat_id, message_id) if message_id else None
    try:
        if data == "0":
            show_home(chat_id, user.get("first_name", ""), target, user_id)
        elif data in ("R", "N"):
            run_async(send_new_proxy, chat_id, user_id, "random", None, None, target)
        elif data == "F":
            run_async(send_new_proxy, chat_id, user_id, "fastest", None, None, target)
        elif data == "B":
            run_async(send_new_proxy, chat_id, user_id, "strongest", None, None, target)
        elif data == "W":
            run_async(send_new_proxy, chat_id, user_id, "newest", None, None, target)
        elif data == "C":
            run_async(show_countries, chat_id, target)
        elif data.startswith("T:"):
            country = normalize_country(data[2:])
            if country:
                row = db_one("""SELECT * FROM proxies WHERE country=? AND proxy_type='mtproto'
                                ORDER BY CASE WHEN port_open=1 THEN 0 ELSE 1 END, RANDOM() LIMIT 1""",
                             (country,))
                if row:
                    if target:
                        edit_message(target[0], target[1], proxy_card_text(row), proxy_card_markup(row, user_id))
                    else:
                        send_message(chat_id, proxy_card_text(row), proxy_card_markup(row, user_id))
                else:
                    send_message(chat_id, f"لا توجد بروكسيات متاحة لـ {country_flag(country)}", main_keyboard(user_id))
            else:
                send_message(chat_id, "❌ رمز الدولة غير صالح.", main_keyboard(user_id))
        elif data == "HOW":
            run_async(show_how_it_works, chat_id, target)
        # ----- إنشاء صور -----
        elif data == "IMG_MAKE":
            show_image_menu(chat_id, target)
        elif data == "IMG_PROMPT":
            IMAGE_STATES[int(user_id)] = {"stage": "waiting_prompt"}
            send_message(chat_id,
                         "✍️ <b>أرسل وصف الصورة الآن:</b>\n\nمثال: «شمس تغرب على البحر»",
                         {"inline_keyboard": [[{"text": "❌ إلغاء", "callback_data": "IMG_CANCEL"}]]})
        elif data == "IMG_CANCEL":
            IMAGE_STATES.pop(int(user_id), None)
            send_message(chat_id, "✅ تم إلغاء إنشاء الصورة.", main_keyboard(user_id))
        # ----- تقييم -----
        elif data == "RATE":
            run_async(show_rating_menu, chat_id, target)
        elif data == "RATE_NEW":
            start_rating(chat_id, user_id, target)
        elif data.startswith("RATE_LIST:"):
            page = int(data.split(":")[1]) if ":" in data else 0
            show_reviews_list(chat_id, target, page)
        elif data.startswith("RATE_STARS:"):
            stars = int(data.split(":")[1])
            RATING_STATES[int(user_id)] = {"stage": "waiting_desc", "stars": stars, "ts": time.time()}
            send_message(chat_id,
                         "⭐ شكراً! هل تريد إضافة وصف لتقييمك؟\n"
                         "اكتب وصفك الآن (لديك 60 ثانية)، أو اضغط تجاهل.",
                         {"inline_keyboard": [
                             [{"text": "✅ تجاهل", "callback_data": "RATE_SKIP"}],
                         ]})
        elif data == "RATE_SKIP":
            state = RATING_STATES.get(int(user_id))
            if state:
                stars = state.get("stars", 5)
                db_run("INSERT INTO bot_reviews(user_id,first_name,stars,description,created_at) VALUES(?,?,?,?,?)",
                       (int(user_id), str(user.get("first_name") or ""), stars, "", int(time.time())))
                RATING_STATES.pop(int(user_id), None)
            send_message(chat_id, "✅ تم نشر تقييمك!", main_keyboard(user_id))
        elif data == "RF":
            run_async(refresh_and_report, chat_id, target)
        elif data == "S":
            run_async(show_stats, chat_id, target)
        elif data.startswith("COPY:"):
            proxy_id = data.split(":", 1)[1]
            row = db_one("SELECT * FROM proxies WHERE id=?", (proxy_id,))
            if row:
                full_link = row["url"]
                send_message(chat_id,
                             f"📋 <b>تم نسخ رابط البروكسي الكامل:</b>\n\n"
                             f"<code>{html.escape(full_link)}</code>\n\n"
                             "اضغط على الرابط أعلاه لنسخه، ثم افتحه في تيليجرام.",
                             {"inline_keyboard": [
                                 [{"text": "📋 نسخ مرة أخرى", "callback_data": "COPY:" + proxy_id}],
                                 [{"text": "🏠 الرئيسية", "callback_data": "0"}],
                             ]})
            else:
                send_message(chat_id, "هذا البروكسي لم يعد موجوداً.", main_keyboard(user_id))
        elif data.startswith("LIKE:") or data.startswith("DISLIKE:"):
            proxy_id = data.split(":", 1)[1]
            vote = 1 if data.startswith("LIKE:") else -1
            if db_one("SELECT 1 FROM proxies WHERE id=?", (proxy_id,)):
                db_run("INSERT OR REPLACE INTO ratings(user_id,proxy_id,vote,rated_at) VALUES(?,?,?,?)",
                       (int(user_id), proxy_id, vote, int(time.time())))
                if callback_id:
                    answer_callback(callback_id, "تم تسجيل تقييمك: " + ("يعمل 👍" if vote == 1 else "لا يعمل 👎"))
                row = db_one("SELECT * FROM proxies WHERE id=?", (proxy_id,))
                edit_message(chat_id, message_id, proxy_card_text(row), proxy_card_markup(row, user_id))
            else:
                send_message(chat_id, "هذا البروكسي لم يعد موجوداً.")
        # ----- لوحة المالك -----
        elif data == "ADMIN" and is_owner_or_admin(user_id):
            send_message(chat_id, "🪄 <b>لوحة المالك</b>", admin_keyboard())
        elif data == "BAN" and is_owner_or_admin(user_id):
            ADMIN_STATES[int(user_id)] = {"action": "ban", "ts": time.time()}
            send_message(chat_id, "🚫 أرسل ID أو @username للعضو:", admin_keyboard())
        elif data == "UNBAN" and is_owner_or_admin(user_id):
            ADMIN_STATES[int(user_id)] = {"action": "unban", "ts": time.time()}
            send_message(chat_id, "✅ أرسل ID العضو لحذف الحظر:", admin_keyboard())
        elif data == "ADM_STATS" and is_owner_or_admin(user_id):
            run_async(show_admin_stats, chat_id, target)
        elif data == "EXPOSE_USERS" and is_owner_or_admin(user_id):
            run_async(show_expose_users, chat_id, target, 0)
        elif data.startswith("EXPOSE_USERS:") and is_owner_or_admin(user_id):
            page = int(data.split(":")[1]) if ":" in data else 0
            run_async(show_expose_users, chat_id, target, page)
        elif data == "CONTACT_MENU" and is_owner_or_admin(user_id):
            run_async(show_contact_menu, chat_id, target, 0)
        elif data.startswith("CONTACT_MENU:") and is_owner_or_admin(user_id):
            page = int(data.split(":")[1]) if ":" in data else 0
            run_async(show_contact_menu, chat_id, target, page)
        elif data.startswith("CONTACT_PICK:") and is_owner_or_admin(user_id):
            target_uid = int(data.split(":")[1])
            run_async(start_contact_with_user, chat_id, user_id, target_uid)
        elif data == "CONTACT_STOP" and is_owner_or_admin(user_id):
            stop_contact(chat_id, user_id)
        elif data == "USER_CONTACT_STOP":
            stop_user_contact(chat_id, user_id)
        elif data == "BCAST" and is_owner_or_admin(user_id):
            BROADCAST_STATES.add(int(user_id))
            send_message(chat_id, "📢 أرسل النص للإذاعة الآن (أو /cancel للإلغاء):", admin_keyboard())
        elif data == "ZIP_NOW" and is_owner_or_admin(user_id):
            send_message(chat_id, "⏳ جارٍ إنشاء ZIP...", admin_keyboard())
            run_async(send_zip_backup, chat_id)
        else:
            send_message(chat_id, "هذا الزر غير معروف. افتح القائمة الرئيسية.", main_keyboard(user_id))
    except Exception as exc:
        log.exception("callback handler failed for %s", data[:40])
        if callback_id and is_rating:
            answer_callback(callback_id, "تعذر، حاول مرة أخرى")
        send_message(chat_id,
                     f"❌ حدث خطأ: <code>{html.escape(type(exc).__name__)}</code>\n"
                     "جرّب /start ثم اضغط الزر مرة أخرى.",
                     main_keyboard(user_id))

def poll_updates():
    offset = load_offset()
    error_count = 0
    while True:
        try:
            params = {"timeout": POLL_TIMEOUT, "limit": 100,
                      "allowed_updates": json.dumps(["message", "callback_query"])}
            if offset is not None:
                params["offset"] = offset
            updates = api_call("getUpdates", params, use_get=True, retries=1) or []
            error_count = 0
            for update in updates:
                offset = int(update["update_id"]) + 1
                save_offset(offset)
                try:
                    if "message" in update:
                        handle_message(update["message"])
                    elif "callback_query" in update:
                        handle_callback(update["callback_query"])
                except Exception as exc:
                    log.exception("update handler error: %s", type(exc).__name__)
        except KeyboardInterrupt:
            break
        except Exception as exc:
            error_count += 1
            log.warning("Polling error %s (%s)", error_count, type(exc).__name__)
            time.sleep(min(2 * error_count, 15))

# ============================ التشغيل ============================
def get_bot_token():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        token = "9272068079:AAElQsKPAL7o764NhAkvKTcouVAAa6_YiLw"
    return token

def main():
    global BOT_TOKEN
    print("=" * 58)
    print(" TELEGRAM PROXY BOT v13 - FINAL")
    print("=" * 58)
    print(f"[INFO] المصادر: {len(PROXY_SOURCES)}")
    print(f"[INFO] المالك: {OWNER_ID} | الأدمن: {ADMIN_ID}")
    print(f"[INFO] المطور: @{DEVELOPER_USERNAME}")
    BOT_TOKEN = get_bot_token()
    if not re.fullmatch(r"\d{5,15}:[A-Za-z0-9_-]{20,}", BOT_TOKEN):
        print("[ERROR] صيغة التوكن غير صحيحة.")
        return
    try:
        me = api_call("getMe")
        print(f"[OK] Connected: @{me.get('username', 'bot')}")
    except Exception as exc:
        print(f"[ERROR] Telegram connection failed: {type(exc).__name__}")
        return
    db_init()
    try:
        api_call("deleteWebhook", {"drop_pending_updates": False})
    except Exception:
        pass
    threading.Thread(target=refresh_sources, kwargs={"force": True}, daemon=True).start()
    threading.Thread(target=daily_refresh_loop, daemon=True).start()
    threading.Thread(target=filter_loop, daemon=True).start()
    threading.Thread(target=zip_backup_loop, daemon=True).start()
    print("[RUNNING] استخدم /start في تيليجرام")
    poll_updates()

if __name__ == "__main__":
    main()