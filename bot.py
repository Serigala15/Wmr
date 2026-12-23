import base64
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import cv2
import numpy as np
import pytesseract
import requests
from bs4 import BeautifulSoup

# ===================== LOGIKA ASLI =====================
BASE_URL = "https://wmrfast.com/"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
COOKIE_FILE = os.path.join(SCRIPT_DIR, "cookies.json")

DELAY_BETWEEN_TASKS = (3, 9)
CYCLE_COOLDOWN_RANGE = (3600, 5400)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Mobile Safari/537.36"
]

HEADERS = {
    "User-Agent": random.choice(USER_AGENTS),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1"
}

# ===================== TAMPILAN / WARNA =====================
HITAM       = "\033[0;30m"
MERAH       = "\033[0;31m"
HIJAU       = "\033[38;5;120m"
KUNING      = "\033[0;33m"
BIRU        = "\033[0;34m"
CYAN        = "\033[0;36m"
PUTIH       = "\033[0;37m"
PINK        = "\033[38;5;218m"
ABU_TERANG  = "\033[38;5;250m"
PINK_MUDA   = "\033[38;5;218m"
ORANGE_MUDA = "\033[38;5;215m"
HIJAU_NEON  = "\033[38;5;46m"
HIJAU_MUDA  = "\033[38;5;154m"
PUTIH_SOFT  = "\033[38;5;252m"
RESET       = "\033[0m"
TEBAL       = "\033[1m"

BIRU_PASTEL = "\033[38;5;153m"
BIRU_MUDA   = "\033[38;5;153m"
BIRU_SOFT   = "\033[38;5;153m"

# Label putih bold terang & input hijau muda soft
WHITE_BOLD_BRIGHT = "\033[1;97m"
INPUT_GREEN       = "\033[38;5;150m"

LOG_FILE    = os.path.join(SCRIPT_DIR, "wmrfast.log")


def clear():
    os.system("clear" if os.name != "nt" else "cls")


def term_width():
    try:
        w = os.get_terminal_size().columns
        return w if w >= 20 else 56
    except Exception:
        return 56


def center(text, width=None):
    if width is None:
        width = term_width()
    visible = re.sub(r"\033\[[0-9;]*m", "", text)
    length = len(visible)
    if length >= width:
        return text
    return " " * max(0, (width - length) // 2) + text


def fmt_time(secs):
    secs = int(secs)
    m, s = divmod(secs, 60)
    return f"{m}m {s:02d}s" if m > 0 else f"{s}s"


def timer(secs, label="Next Claim dalam", show_bar=False, bar_color=None):
    secs = int(secs)
    if secs <= 0:
        return
    bar_len = 12
    color = bar_color or PUTIH_SOFT
    for i in range(secs, -1, -1):
        time_str = fmt_time(i)
        bar = ""
        if show_bar:
            pct = (secs - i) / secs if secs > 0 else 1.0
            fill = int(pct * bar_len)
            bar_str = "".join("▓" if j < fill else "░" for j in range(bar_len))
            bar = f" {color}{bar_str}{RESET}"
        sys.stdout.write(f"\r\033[K{PUTIH}{label} {HIJAU}{time_str}{RESET}{bar}")
        sys.stdout.flush()
        if i > 0:
            time.sleep(1)
    print()


def typewriter_print(text, color="", delay=0.025):
    sys.stdout.write(color)
    sys.stdout.flush()
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write(RESET + "\n")
    sys.stdout.flush()


def banner():
    wmr = [
        "█   █ █▄ ▄█ ████ ",
        "█   █ █ ▀ █ █   █",
        "█ █ █ █   █ ████ ",
        "█ █ █ █   █ █  █ ",
        " █ █  █   █ █   █",
    ]
    fast = [
        "█████  ███  █████ █████",
        "█     █   █ █       █  ",
        "████  █████ ████    █  ",
        "█     █   █     █   █  ",
        "█     █   █ █████   █  ",
    ]
    blue  = BIRU_PASTEL
    white = "\033[1;37m"
    w = term_width()
    out = "\n"
    for l in wmr:
        out += center(blue + l + RESET, w) + "\n"
    out += "\n"
    for l in fast:
        out += center(white + l + RESET, w) + "\n"
    out += "\n"
    out += center(f"{PUTIH}Mod by Jendela Semesta REBORN{RESET}", w) + "\n"
    out += center(f"{PUTIH}Join my Group Telegram{RESET}", w) + "\n"
    out += center(f"{PUTIH}https://t.me/jendelasemesta{RESET}", w) + "\n\n"
    print(out)


def short_msg(msg, max_len=45):
    if not msg:
        return "-"
    msg = re.sub(r"\s+", " ", str(msg)).strip()
    for cut in ("Понравилось", "Не забудьте", "ЛАЙК"):
        if cut in msg:
            msg = msg.split(cut)[0].strip()
    if len(msg) > max_len:
        return msg[:max_len - 3].rstrip() + "..."
    return msg


def tugas_habis():
    print(f"\n{KUNING}{TEBAL}⏳ TUGAS HABIS{RESET}\n")
    print(f"{CYAN}Tekan ENTER kembali ke Menu{RESET}", end="", flush=True)
    try:
        input()
    except EOFError:
        pass


def log_event(line):
    try:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean = re.sub(r"\033\[[0-9;]*m", "", line)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{stamp}] {clean}\n")
    except Exception:
        pass


def log(msg):
    color = PUTIH
    prefix = "🔹️"
    if "Video loaded" in msg:
        color = PUTIH
        prefix = "📺"
    elif "ditemukan" in msg:
        color = PINK_MUDA
        prefix = "🌱"
    elif ("Berhasil" in msg or "saved" in msg or "loaded" in msg or
          "successful" in msg or "verified" in msg or "Selesai" in msg or
          "dihentikan" in msg.lower() or "SUKSES" in msg or
          "berhasil" in msg.lower() or "diterapkan" in msg.lower() or
          "Auto-login" in msg or "Login via COOKIE" in msg):
        color = HIJAU
        prefix = "✅️"
    elif ("GAGAL" in msg or "failed" in msg or "error" in msg or
          "expired" in msg or "Invalid" in msg or "Empty" in msg or
          "rejected" in msg or "Dihentikan" in msg or
          "Belum login" in msg or "invalid" in msg.lower() or
          "tidak valid" in msg.lower()):
        color = MERAH
        prefix = "❌"
    elif ("Mencari" in msg or "Login attempt" in msg or "Cooldown" in msg or
          "Memeriksa" in msg or "Logging in" in msg or "habis" in msg or
          "Melakukan" in msg or "Mencoba" in msg):
        color = KUNING
        prefix = "⏳"
    elif "TOTAL" in msg or "Total" in msg or "Cycle" in msg:
        color = CYAN
        prefix = "🔥"
    elif "Reward" in msg or "BALANCE" in msg or "Balance" in msg:
        color = PINK
        prefix = "💰"

    line = f"{color}{prefix} {msg}{RESET}"
    print(line, flush=True)
    log_event(line)


# ===================== PROMPT INPUT =====================
def prompt_field(label_text, required=True, default=""):
    """Label putih bold terang, input area hijau muda soft."""
    default = (default or "").strip()
    hint = ""
    if default:
        shown = default if len(default) <= 48 else default[:45] + "..."
        hint = f"{ABU_TERANG} [Enter = pakai tersimpan: {shown}]{RESET}"

    while True:
        sys.stdout.write(f"{WHITE_BOLD_BRIGHT}{label_text} : {RESET}{hint}{INPUT_GREEN}")
        sys.stdout.flush()
        try:
            val = input()
        except EOFError:
            val = ""
        sys.stdout.write(RESET)
        sys.stdout.flush()
        val = val.strip()
        if not val and default:
            return default
        if not required or val:
            return val
        print(f"{MERAH}  ⚠ Tidak boleh kosong, coba lagi.{RESET}")


# ===================== PROFIL & AUTOSAVE =====================
def load_profile():
    profile = {
        "username": "",
        "password": "",
        "cookie": "",
        "user_agent": "",
        "last_user_agent": ""
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k in profile:
                    v = data.get(k, "")
                    profile[k] = v.strip() if isinstance(v, str) else (v or "")
                if profile["username"]:
                    log(f"Loaded profil tersimpan untuk '{profile['username']}'.")
        except Exception as e:
            log(f"Gagal membaca profil tersimpan: {e}")
    return profile


def save_profile(profile):
    try:
        data = {
            "username": (profile.get("username") or "").strip(),
            "password": (profile.get("password") or "").strip(),
            "cookie": (profile.get("cookie") or "").strip(),
            "user_agent": (profile.get("user_agent") or "").strip(),
            "last_user_agent": (profile.get("last_user_agent") or "").strip(),
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        log(f"Profil autosave disimpan ke '{os.path.basename(CONFIG_FILE)}'.")
    except Exception as e:
        log(f"Gagal autosave profil: {e}")


def save_credentials(username, password):
    profile = load_profile()
    profile["username"] = username
    profile["password"] = password
    save_profile(profile)


def prompt_credentials():
    print(f"\n{CYAN}  ─── Setup Awal — Login WMRFast ───{RESET}")
    print(f"{PUTIH}Enter your WMRFast login details (will be saved):{RESET}")
    profile = load_profile()
    while True:
        username = prompt_field("Username", required=True, default=profile.get("username", ""))
        password = prompt_field("Password", required=True, default=profile.get("password", ""))
        if username and password:
            profile["username"] = username
            profile["password"] = password
            save_profile(profile)
            return username, password
        print(f"{MERAH}Username and password cannot be empty.{RESET}")


def load_credentials():
    profile = load_profile()
    if profile.get("username") and profile.get("password"):
        log(f"Loaded login details for '{profile['username']}'.")
        return profile["username"], profile["password"]
    return prompt_credentials()


def save_cookies(session):
    try:
        with open(COOKIE_FILE, "w", encoding="utf-8") as f:
            json.dump(requests.utils.dict_from_cookiejar(session.cookies), f, indent=2)
        log(f"Cookies saved to '{os.path.basename(COOKIE_FILE)}'.")
    except Exception as e:
        log(f"Failed to save cookies: {e}")


def parse_cookie_string(cookie_str):
    cookies = {}
    for part in cookie_str.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        k, v = part.split("=", 1)
        k = k.strip()
        if k.startswith("#HttpOnly_"):
            k = k[len("#HttpOnly_"):]
        elif k.startswith("#"):
            k = k[1:]
        k = k.strip()
        if k:
            cookies[k] = v.strip()
    return cookies


def load_cookies(session):
    if not os.path.exists(COOKIE_FILE):
        return False
    try:
        with open(COOKIE_FILE, "r", encoding="utf-8") as f:
            cookies = json.load(f)
        session.cookies.update(requests.utils.cookiejar_from_dict(cookies))
        log(f"Loaded cookies from '{os.path.basename(COOKIE_FILE)}'.")
        return True
    except Exception as e:
        log(f"Failed to load cookies: {e}")
        return False


def apply_profile_to_session(session, profile):
    """Terapkan UA + Cookie (manual atau cookies.json) ke session."""
    # UA: last_user_agent > user_agent > random header
    ua = (profile.get("last_user_agent") or profile.get("user_agent") or "").strip()
    if ua:
        session.headers["User-Agent"] = ua
        log(f"User-Agent diterapkan: MANUAL ({ua[:60]}...)")
    else:
        log(f"User-Agent diterapkan: RANDOM ({session.headers.get('User-Agent', '')[:60]}...)")

    # Cookie manual dari config
    manual_cookie = (profile.get("cookie") or "").strip()
    if manual_cookie:
        cookies = parse_cookie_string(manual_cookie)
        if cookies:
            session.cookies.update(cookies)
            log(f"COOKIE manual diterapkan ({len(cookies)} items).")

    # Fallback / gabungan dari cookies.json
    if not manual_cookie or not session.cookies:
        load_cookies(session)
    else:
        # Tetap load cookies.json kalau ada untuk melengkapi cookie lain
        if os.path.exists(COOKIE_FILE):
            try:
                with open(COOKIE_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for k, v in saved.items():
                    if k not in session.cookies:
                        session.cookies.set(k, v)
            except Exception:
                pass


def sync_after_login(profile, session):
    """Update last_user_agent + simpan cookie/profil setelah login sukses."""
    profile["last_user_agent"] = session.headers.get("User-Agent", "")
    save_profile(profile)
    save_cookies(session)


# ===================== BALANCE & LOGIN =====================
def fmt_balance(balance):
    if balance is None:
        return "N/A"
    if isinstance(balance, str):
        return balance
    return f"{balance:.4f} руб."


def _parse_amount(text):
    if not text:
        return None
    s = re.sub(r"[^\d,.\-]", "", str(text).replace("\xa0", "").replace(" ", ""))
    if not s:
        return None
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def extract_balance(html, soup=None):
    if not html:
        return None
    if soup is None:
        soup = BeautifulSoup(html, "html.parser")
    # 1) Selector utama osn_money
    bal_el = soup.find(id="osn_money")
    if bal_el:
        val = _parse_amount(bal_el.get_text(" ", strip=True))
        if val is not None:
            return val
    # 2) Regex fallback untuk osn_money (misal terpecah tag/JS)
    m = re.search(r'id\s*=\s*["\']osn_money["\'][^>]*>(.*?)<', html, re.S | re.I)
    if m:
        val = _parse_amount(re.sub(r"<[^>]+>", " ", m.group(1)))
        if val is not None:
            return val
    # 3) Fallback teks bahasa Rusia
    clean = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    for pat in (
        r"(?:Баланс|Ваш баланс|На балансе)\s*[:\-]?\s*([\d\s.,]+)\s*руб",
        r"([\d\s.,]+)\s*руб\.?",
    ):
        mm = re.search(pat, clean, re.I)
        if mm:
            val = _parse_amount(mm.group(1))
            if val is not None:
                return val
    return None


def is_logged_in(response):
    if response is None:
        return False
    text = response.text or ""
    if "login.php" in (response.url or "") and 'id="osn_money"' not in text:
        return False
    return (
        'id="osn_money"' in text
        or "id='osn_money'" in text
        or "/logout.php" in text
        or "serf_form_" in text
        or "ajax_vyt.php" in text
    )


def check_session_logged_in(session):
    """Cek login di beberapa endpoint penting."""
    for url in (
        BASE_URL,
        f"{BASE_URL}members.php",
        f"{BASE_URL}serfing_ytn.php",
        f"{BASE_URL}serfingnew.php",
    ):
        try:
            r = session.get(url, headers={"Referer": BASE_URL}, timeout=30)
            if is_logged_in(r):
                return True
        except requests.RequestException:
            continue
    return False


def fetch_live_balance(session):
    """Cari balance di beberapa endpoint, bukan cuma root."""
    for url in (
        BASE_URL,
        f"{BASE_URL}members.php",
        f"{BASE_URL}serfing_ytn.php",
        f"{BASE_URL}serfingnew.php",
    ):
        try:
            r = session.get(url, headers={"Referer": BASE_URL}, timeout=30)
            if not is_logged_in(r):
                continue
            bal = extract_balance(r.text)
            if bal is not None:
                return bal
        except requests.RequestException:
            continue
    return None


def _extract_login_error(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    for marker in ("Авторизация", "Пополнить"):
        if marker in text:
            return text.split(marker, 1)[1].strip()[:220]
    return text[:220]


def solve_captcha(img_bytes):
    for path in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    ):
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            break
    try:
        np_arr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if img is not None:
            blue = img[:, :, 0]
            scaled = cv2.resize(blue, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
            _, thresh = cv2.threshold(scaled, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            padded = cv2.copyMakeBorder(thresh, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
            for psm in (7, 8, 6):
                config = f"--psm {psm} -c tessedit_char_whitelist=0123456789"
                text = pytesseract.image_to_string(padded, config=config)
                digits = re.sub(r"\D+", "", text).strip()
                if len(digits) >= 4:
                    return digits
    except Exception as e:
        log(f"OCR error: {e}")
    return ""


def extract_csrf_headers(html, referer_page):
    token_m = re.search(r'"x-csrf-token"\s*:\s*"([^"]+)"', html)
    time_m = re.search(r'"x-csrf-time"\s*:\s*"([^"]+)"', html)
    headers = {
        "X-Requested-With": "XMLHttpRequest",
        "Referer": f"{BASE_URL}{referer_page}",
        "Origin": BASE_URL.rstrip("/"),
    }
    if token_m:
        headers["x-csrf-token"] = token_m.group(1)
    if time_m:
        headers["x-csrf-time"] = time_m.group(1)
    return headers


def generate_mt_token(duration_sec):
    key = "k29as8D!qP"
    payload = {
        "t": int(time.time() * 1000),
        "s": round(random.uniform(72.0, 94.0), 1),
        "r": "ok",
        "f": {k: False for k in ["la", "np", "ns", "nk", "wd", "sp", "fs", "ip", "is", "ss", "li"]},
        "d": {
            "ds": round(float(duration_sec) + random.uniform(0.5, 3.0), 1),
            "ar": round(random.uniform(0.75, 0.98), 2),
            "pm": random.randint(25, 110),
            "pp": round(random.uniform(400.0, 2200.0), 1),
            "se": random.randint(3, 18),
            "sd": random.randint(250, 1400),
        },
    }
    raw = json.dumps(payload, separators=(",", ":"))
    xored = bytes(ord(c) ^ ord(key[i % len(key)]) for i, c in enumerate(raw))
    return base64.b64encode(xored).decode("ascii")


def handle_subnet_otp(session, html, username, password):
    log("New IP/subnet detected: WMRFast requires email OTP verification.")
    ajax_headers = extract_csrf_headers(html, "login.php")
    t1_m = re.search(r"['\"]x-csrf-token1['\"]\s*:\s*['\"]([^'\"]+)['\"]", html)
    tm1_m = re.search(r"['\"]x-csrf-time1['\"]\s*:\s*['\"]([^'\"]+)['\"]", html)
    if t1_m:
        ajax_headers["x-csrf-token1"] = t1_m.group(1)
    if tm1_m:
        ajax_headers["x-csrf-time1"] = tm1_m.group(1)

    send_m = re.search(r'ajax_user3\.php["\']\s*,\s*\{\s*t_auth_send\s*:([^}]+)\}', html, re.S)
    check_m = re.search(r'ajax\.php["\']\s*,\s*\{\s*check_vhod\s*:\s*1\s*,([^}]+)\}', html, re.S)
    if not (send_m and check_m):
        log("Could not parse OTP verification parameters.")
        return False

    s_block = send_m.group(1)
    email_m = re.search(r'email\s*:\s*["\']([^"\']+)["\']', s_block)
    code_m = re.search(r'\bcode\s*:\s*["\']([^"\']+)["\']', s_block)
    code2_m = re.search(r'\bcode2\s*:\s*["\']([^"\']+)["\']', s_block)
    t_m = re.search(r'\bt\s*:\s*(\d+)', s_block)
    hash_m = re.search(r'\bhash\s*:\s*["\']([^"\']+)["\']', s_block)
    u_m = re.search(r'\bu\s*:\s*["\']([^"\']+)["\']', s_block)

    c_block = check_m.group(1)
    c_user_m = re.search(r'user\s*:\s*["\']([^"\']+)["\']', c_block)
    c_hash_m = re.search(r'hash\s*:\s*["\']([^"\']+)["\']', c_block)

    if not (email_m and code_m and code2_m and t_m and hash_m and c_hash_m):
        log("Incomplete OTP parameters.")
        return False

    send_payload_base = {
        "email": email_m.group(1),
        "code": code_m.group(1),
        "code2": code2_m.group(1),
        "t": t_m.group(1),
        "hash": hash_m.group(1),
        "u": u_m.group(1) if u_m else username,
    }
    check_user = c_user_m.group(1) if c_user_m else username
    check_hash = c_hash_m.group(1)

    def _send_email_code(mode="em"):
        r_send = session.post(
            f"{BASE_URL}ajax_user3.php",
            data={"t_auth_send": mode, **send_payload_base},
            headers=ajax_headers,
            timeout=30,
        )
        msg = BeautifulSoup(r_send.text, "html.parser").get_text(" ", strip=True)
        log(f"Send code response: {msg[:140] if msg else 'Sent'}")

    log(f"Sending login OTP to {send_payload_base['email']}...")
    _send_email_code("em")

    for otp_try in range(1, 4):
        print(f"{CYAN}📧 Enter WMRFast email OTP (resend/q): {RESET}", end="", flush=True)
        otp_code = input().strip()
        if not otp_code:
            continue
        if otp_code.lower() == "q":
            return False
        if otp_code.lower() == "resend":
            _send_email_code("em3")
            continue

        r_check = session.post(
            f"{BASE_URL}ajax.php",
            data={"check_vhod": 1, "user": check_user, "hash": check_hash, "sendpas": otp_code},
            headers=ajax_headers,
            timeout=30,
        )
        if r_check.text.strip() != "ok":
            log(f"Invalid OTP (attempt {otp_try}/3).")
            continue

        r_final = session.post(
            f"{BASE_URL}login.php",
            data={"username": username, "password": password, "sendcod": otp_code},
            headers={"Referer": f"{BASE_URL}login.php"},
            timeout=30,
        )
        if is_logged_in(r_final) or is_logged_in(session.get(BASE_URL, timeout=30)):
            log("OTP verified! Login successful.")
            save_cookies(session)
            return True
        log("OTP 'ok' but final login failed.")
        return False
    return False


def fetch_login_hashes(session):
    last_resp = None
    for url in (BASE_URL, f"{BASE_URL}login.php"):
        try:
            r = session.get(url, headers={"Referer": BASE_URL}, timeout=30)
            last_resp = r
            if is_logged_in(r):
                return r, None, None, None, None, True

            h1_m = re.search(r"hash1\s*:\s*(\d+)", r.text)
            h2_m = re.search(r'hash2\s*:\s*"([^"]+)"', r.text)
            csrf_t_m = re.search(r"'x-csrf-token1'\s*:\s*'([^']+)'", r.text)
            csrf_tm_m = re.search(r"'x-csrf-time1'\s*:\s*'([^']+)'", r.text)

            if h1_m and h2_m:
                return r, h1_m, h2_m, csrf_t_m, csrf_tm_m, False
        except requests.RequestException:
            continue
    return last_resp, None, None, None, None, False


def login(session, username, password, max_attempts=5):
    session.cookies.clear()
    cred_reentered = False
    for attempt in range(1, max_attempts + 1):
        log(f"Login attempt {attempt}/{max_attempts}...")

        resp, h1_m, h2_m, csrf_t_m, csrf_tm_m, already = fetch_login_hashes(session)

        if already:
            log("Already logged in.")
            save_cookies(session)
            return True

        if not (h1_m and h2_m) and "Android" in (session.headers.get("User-Agent") or ""):
            log("Mobile UA tidak dapat hash login, fallback ke Desktop UA...")
            session.headers["User-Agent"] = USER_AGENTS[0]
            resp, h1_m, h2_m, csrf_t_m, csrf_tm_m, already = fetch_login_hashes(session)
            if already:
                log("Already logged in.")
                save_cookies(session)
                return True

        if not (h1_m and h2_m):
            log("Could not find login hashes. Retrying...")
            time.sleep(2)
            continue

        ms = int(time.time() * 1000) % 1000
        cap_resp = session.get(f"{BASE_URL}newcaptcha2.php?{ms}", headers={"Referer": BASE_URL}, timeout=30)
        code = solve_captcha(cap_resp.content)
        log(f"Captcha code: '{code}'")

        if not code:
            time.sleep(2)
            continue

        ajax_headers = {"X-Requested-With": "XMLHttpRequest", "Referer": BASE_URL, "Origin": BASE_URL.rstrip("/")}
        if csrf_t_m:
            ajax_headers["x-csrf-token1"] = csrf_t_m.group(1)
        if csrf_tm_m:
            ajax_headers["x-csrf-time1"] = csrf_tm_m.group(1)

        time.sleep(2)
        ajax_resp = session.post(
            f"{BASE_URL}login_ajax.php",
            data={
                "hash1": h1_m.group(1),
                "hash2": h2_m.group(1),
                "cap": code,
                "username": username,
                "password": password,
                "response": "123",
            },
            headers=ajax_headers,
            timeout=30,
        )
        ajax_text = BeautifulSoup(ajax_resp.text, "html.parser").get_text(" ", strip=True)

        if ajax_text.lower() == "noh":
            log("Wrong captcha/hash (noh). Retrying...")
            time.sleep(2)
            continue

        resp = session.post(
            f"{BASE_URL}login.php",
            data={"username": username, "password": password, "logsuccess": ""},
            headers={"Referer": BASE_URL},
            timeout=30,
        )
        if is_logged_in(resp) or check_session_logged_in(session):
            log("Login successful.")
            save_cookies(session)
            return True

        if "с данной подсети" in resp.text or "выслан код для входа" in resp.text:
            return handle_subnet_otp(session, resp.text, username, password)

        err_msg = _extract_login_error(resp.text)
        log(f"Login failed: {err_msg[:100]}")

        if not cred_reentered and any(kw in err_msg.lower() for kw in ("парол", "логин", "password", "не найден")):
            log("Server rejected credentials re-enter.")
            username, password = prompt_credentials()
            cred_reentered = True
            continue
        time.sleep(2)

    log("Could not log in after max attempts.")
    return False


# ===================== TASK FETCH & EXECUTE =====================
def fetch_youtube_tasks(session, silent=False):
    if not silent:
        log("Mencari Tugas YouTube ...")
    r = session.get(f"{BASE_URL}serfing_ytn.php", headers={"Referer": BASE_URL}, timeout=30)
    if not is_logged_in(r):
        return None, {}, None

    soup = BeautifulSoup(r.text, "html.parser")
    csrf_headers = extract_csrf_headers(r.text, "serfing_ytn.php")
    balance = extract_balance(r.text, soup)
    if balance is None:
        balance = fetch_live_balance(session)

    if "Нет доступных" in r.text:
        if not silent:
            log("Tidak ada Tugas YouTube tersedia.")
        return [], csrf_headers, balance

    tasks = []
    goyt_re = re.compile(r"goyt\(\s*(\d+)\s*,\s*(\d+)\s*,\s*['\"]([^'\"]+)['\"]\s*\)")
    for form in soup.find_all("form", id=re.compile(r"^serf_form_\d+")):
        link = form.find("a", class_="serf_hash") or form.find("a", onclick=re.compile(r"goyt\("))
        if not link:
            continue
        match = goyt_re.search(link.get("onclick", ""))
        if not match:
            continue

        prices = form.find_all("span", class_="clickprice")
        reward = "0"
        time_sec = "0"
        if len(prices) >= 1:
            m = re.search(r"[\d.]+", prices[0].get_text())
            if m:
                reward = m.group(0)
        if len(prices) >= 2:
            m = re.search(r"\d+", prices[1].get_text())
            if m:
                time_sec = m.group(0)

        tasks.append({
            "form_id": form["id"].replace("serf_form_", ""),
            "task_id": match.group(1),
            "timestamp": match.group(2),
            "hash": match.group(3),
            "title": re.sub(r"\s+", " ", link.get_text()).strip(),
            "reward": float(reward),
            "duration": int(time_sec),
        })
    if not silent:
        log(f"Total {len(tasks)} Tugas YouTube ditemukan..")
    return tasks, csrf_headers, balance


def execute_youtube_task(session, task, csrf_headers):
    print(f"\n{CYAN}🔹️ Task #{task['task_id']} · {task['duration']}s · {task['reward']} руб.{RESET}")
    print(f"{PUTIH}📺 {task['title'][:45]}{RESET}")

    start_payload = {
        "load_video": 1,
        "id": task["task_id"],
        "time": task["timestamp"],
        "hash": task["hash"],
        "scrt": random.randint(100, 600),
    }
    r_start = session.post(f"{BASE_URL}ajax_vyt.php", data=start_payload, headers=csrf_headers, timeout=30)
    parts = r_start.text.strip().split("|-|")
    if not parts or parts[0] != "ok":
        return 0.0, f"Start failed: {r_start.text.strip()[:120]}"

    wait_sec = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else task["duration"]
    vid_id = parts[2] if len(parts) > 2 else ""
    claim_id = parts[4] if len(parts) > 4 else task["task_id"]
    yhash = parts[5] if len(parts) > 5 else task["hash"]
    yhash2 = parts[6] if len(parts) > 6 else ""
    tit_time = parts[7] if len(parts) > 7 else task["timestamp"]

    log(f"Video loaded (vid={vid_id}, timer={wait_sec}s)")

    jitter_watch = wait_sec + random.randint(2, 8)
    timer(jitter_watch, "📺 Nonton Video Youtube..", True, HIJAU_MUDA)

    claim_payload = {
        "check_yt_new": 1,
        "id": claim_id,
        "hash": yhash,
        "hash2": yhash2,
        "time": tit_time,
        "video": vid_id,
        "timer": wait_sec,
        "vss": 2,
        "ct": wait_sec + random.randint(1, 3),
        "dur": wait_sec + random.randint(30, 240),
    }
    claim_headers = {
        "Origin": "https://bestnetvideo1.blogspot.com",
        "Referer": "https://bestnetvideo1.blogspot.com/",
        "X-Requested-With": "XMLHttpRequest",
    }

    r_claim = session.post(f"{BASE_URL}ajax_vyt132.php", data=claim_payload, headers=claim_headers, timeout=30)
    clean_resp = BeautifulSoup(r_claim.text, "html.parser").get_text(" ", strip=True)

    if clean_resp:
        m_earned = re.search(r"\+\s*([\d.,]+)\s*руб", clean_resp)
        earned = 0.0
        if m_earned:
            earned = float(m_earned.group(1).replace(",", "."))
        elif "зачислена" in clean_resp.lower():
            earned = task["reward"]
        return earned, clean_resp
    return 0.0, "Empty response"


def fetch_website_tasks(session, silent=False):
    if not silent:
        log("Mencari Tugas Transisi Website ...")
    r = session.get(f"{BASE_URL}serfingnew.php", headers={"Referer": BASE_URL}, timeout=30)
    if not is_logged_in(r):
        return None, {}, None

    soup = BeautifulSoup(r.text, "html.parser")
    csrf_headers = extract_csrf_headers(r.text, "serfingnew.php")
    balance = extract_balance(r.text, soup)
    if balance is None:
        balance = fetch_live_balance(session)

    tasks = []
    for form in soup.find_all("form", id=re.compile(r"^serf_form_\d+")):
        link = form.find("a", class_="serf_hash")
        if not link or "view_sitesnew.php" not in link.get("href", ""):
            continue

        timer_attr = link.get("timer", "10")
        prices = form.find_all("span", class_="clickprice")
        reward = "0"
        if len(prices) >= 1:
            m = re.search(r"[\d.]+", prices[0].get_text())
            if m:
                reward = m.group(0)

        tasks.append({
            "task_id": form["id"].replace("serf_form_", ""),
            "href": link.get("href", ""),
            "title": re.sub(r"\s+", " ", link.get_text()).strip(),
            "reward": float(reward),
            "duration": int(timer_attr) if timer_attr.isdigit() else 10,
        })
    if not silent:
        log(f"Total {len(tasks)} Tugas Website ditemukan..")
    return tasks, csrf_headers, balance


def execute_website_task(session, task, csrf_headers):
    print(f"\n{CYAN}🔹️ Task #{task['task_id']} · {task['duration']}s · {task['reward']} руб.{RESET}")
    print(f"{PUTIH}🌐 {task['title'][:45]}{RESET}")

    session.cookies.set("viewserf", str(task["task_id"]), domain="wmrfast.com")
    view_url = task["href"] if task["href"].startswith("http") else f"{BASE_URL}{task['href'].lstrip('/')}"
    r_view = session.get(view_url, headers={"Referer": f"{BASE_URL}serfingnew.php"}, allow_redirects=False, timeout=30)

    hash_m = re.search(r'localStorage\.setItem\(\s*["\']hash["\']\s*,\s*["\']([^"\']+)["\']', r_view.text)
    sid_m = re.search(r'localStorage\.setItem\(\s*["\']sid["\']\s*,\s*["\']?([^"\'\)]+)["\']?', r_view.text)
    qs = parse_qs(urlparse(view_url).query)
    claim_hash = hash_m.group(1) if hash_m else qs.get("hh", qs.get("h", [""]))[0]
    claim_sid = sid_m.group(1) if sid_m else task["task_id"]

    if not claim_hash:
        return 0.0, f"Hash Error (HTTP {r_view.status_code})"

    jitter_duration = task["duration"] + random.randint(3, 8)
    timer(jitter_duration, "🌐 Viewing Site", True, HIJAU_MUDA)

    mt_token = generate_mt_token(jitter_duration)
    r_claim = session.post(
        f"{BASE_URL}check_serf_new.php",
        data={"hash": claim_hash, "sid": claim_sid, "mt": mt_token},
        headers=csrf_headers,
        timeout=30,
    )
    raw_resp = r_claim.text.strip()
    parts = raw_resp.split("|")

    if parts[0] == "ok" and len(parts) > 1:
        earned = float(parts[1].replace(",", "."))
        return earned, f"Оплата зачислена! + {earned:.3f} руб."
    elif parts[0] == "no4":
        return 0.0, f"Too fast: site requires at least {parts[1] if len(parts) > 1 else '?'}s."
    return 0.0, BeautifulSoup(raw_resp, "html.parser").get_text(" ", strip=True)[:120]


# ===================== RUNNERS & MENU =====================
def process_result(earned, resp_msg, current_balance, total_session_earned, label):
    short = short_msg(resp_msg)
    if earned > 0:
        if current_balance is not None:
            current_balance += earned
        total_session_earned += earned

        typewriter_print(f"SUKSES: {short}", HIJAU, delay=0.025)
        log_event(f"SUKSES: {short}")
        typewriter_print(f"💰 Jumlah  : +{earned:.4f} руб.", KUNING, delay=0.025)
        typewriter_print(f"💰 Balance : {fmt_balance(current_balance)}", HIJAU_NEON, delay=0.025)
        print(f"{PUTIH}{'-' * 52}{RESET}")
    else:
        print(f"{MERAH}{TEBAL}❌ Claim {label} GAGAL{RESET}")
        print(f"{PUTIH}💬 Pesan   : {RESET}{short}")
        log(f"Claim GAGAL: {short}")
        print(f"{PUTIH}{'-' * 52}{RESET}")
    return current_balance, total_session_earned


def run_youtube_only(session, username, password):
    clear()
    banner()
    yt_tasks, yt_csrf, yt_bal = fetch_youtube_tasks(session)
    if yt_tasks is None:
        log("Sesi expired. Login ulang...")
        if not login(session, username, password):
            return
        yt_tasks, yt_csrf, yt_bal = fetch_youtube_tasks(session)
        if yt_tasks is None:
            return

    if len(yt_tasks) == 0:
        tugas_habis()
        return

    current_balance = yt_bal
    total_earned = 0.0
    for idx, task in enumerate(yt_tasks, 1):
        print(f"{PUTIH}  [{idx}/{len(yt_tasks)}]{RESET}")
        try:
            earned, resp_msg = execute_youtube_task(session, task, yt_csrf)
        except Exception as e:
            earned, resp_msg = 0.0, str(e)
        current_balance, total_earned = process_result(
            earned, resp_msg, current_balance, total_earned, "YouTube"
        )
        time.sleep(random.uniform(*DELAY_BETWEEN_TASKS))

    tugas_habis()


def run_website_only(session, username, password):
    clear()
    banner()
    web_tasks, web_csrf, web_bal = fetch_website_tasks(session)
    if web_tasks is None:
        log("Sesi expired. Login ulang...")
        if not login(session, username, password):
            return
        web_tasks, web_csrf, web_bal = fetch_website_tasks(session)
        if web_tasks is None:
            return

    if len(web_tasks) == 0:
        tugas_habis()
        return

    current_balance = web_bal
    total_earned = 0.0
    for idx, task in enumerate(web_tasks, 1):
        print(f"{PUTIH}  [{idx}/{len(web_tasks)}]{RESET}")
        try:
            earned, resp_msg = execute_website_task(session, task, web_csrf)
        except Exception as e:
            earned, resp_msg = 0.0, str(e)
        current_balance, total_earned = process_result(
            earned, resp_msg, current_balance, total_earned, "Website"
        )
        time.sleep(random.uniform(*DELAY_BETWEEN_TASKS))

    tugas_habis()


def run_auto_loop(session, username, password):
    cycle = 0
    total_session_earned = 0.0

    try:
        while True:
            cycle += 1
            cycle_earned = 0.0
            current_balance = None
            clear()
            banner()

            yt_tasks, yt_csrf, yt_bal = fetch_youtube_tasks(session)
            if yt_tasks is None:
                log("Sesi expired. Login ulang...")
                if not login(session, username, password):
                    return
                continue

            if yt_bal is not None:
                current_balance = yt_bal

            web_tasks, web_csrf, web_bal = fetch_website_tasks(session)
            if web_tasks is None:
                log("Sesi expired. Login ulang...")
                if not login(session, username, password):
                    return
                continue

            if web_bal is not None:
                current_balance = web_bal

            if len(yt_tasks) == 0 and len(web_tasks) == 0:
                tugas_habis()
                return

            if yt_tasks:
                for idx, task in enumerate(yt_tasks, 1):
                    print(f"{PUTIH}  [{idx}/{len(yt_tasks)}]{RESET}")
                    try:
                        earned, resp_msg = execute_youtube_task(session, task, yt_csrf)
                    except Exception as e:
                        earned, resp_msg = 0.0, str(e)

                    before = total_session_earned
                    current_balance, total_session_earned = process_result(
                        earned, resp_msg, current_balance, total_session_earned, "YouTube"
                    )
                    cycle_earned += total_session_earned - before
                    time.sleep(random.uniform(*DELAY_BETWEEN_TASKS))

            if web_tasks:
                for idx, task in enumerate(web_tasks, 1):
                    print(f"{PUTIH}  [{idx}/{len(web_tasks)}]{RESET}")
                    try:
                        earned, resp_msg = execute_website_task(session, task, web_csrf)
                    except Exception as e:
                        earned, resp_msg = 0.0, str(e)

                    before = total_session_earned
                    current_balance, total_session_earned = process_result(
                        earned, resp_msg, current_balance, total_session_earned, "Website"
                    )
                    cycle_earned += total_session_earned - before
                    time.sleep(random.uniform(*DELAY_BETWEEN_TASKS))

            live_bal = fetch_live_balance(session)
            if live_bal is not None:
                current_balance = live_bal

            clear()
            banner()
            print(f"{CYAN}{'═' * 52}{RESET}")
            print(f"{CYAN}🔥 Cycle #{cycle} Summary | Cycle: +{cycle_earned:.4f} руб. | Total: +{total_session_earned:.4f} руб.{RESET}")
            print(f"{HIJAU_NEON}💰 Balance : {fmt_balance(current_balance)}{RESET}")
            print(f"{CYAN}{'═' * 52}{RESET}\n")
            log(f"Cycle #{cycle} Summary | Cycle: +{cycle_earned:.4f} руб. | Total: +{total_session_earned:.4f} руб.")

    except KeyboardInterrupt:
        print()
        log(f"Dihentikan. Total Pendapatan: +{total_session_earned:.4f} руб.")


def update_akun(session):
    clear()
    banner()
    print(f"{CYAN}  ─── Update Akun ───{RESET}\n")
    profile = load_profile()

    username = prompt_field("Username", required=True, default=profile.get("username", ""))
    password = prompt_field("Password", required=True, default=profile.get("password", ""))
    cookie_input = prompt_field("Cookie", required=False, default=profile.get("cookie", ""))
    ua_input = prompt_field("User Agent", required=False, default=profile.get("user_agent", ""))

    profile.update({
        "username": username,
        "password": password,
        "cookie": cookie_input,
        "user_agent": ua_input,
        "last_user_agent": ua_input if ua_input else ""
    })
    save_profile(profile)

    try:
        if os.path.exists(COOKIE_FILE):
            os.remove(COOKIE_FILE)
    except Exception:
        pass
    session.cookies.clear()

    apply_profile_to_session(session, profile)

    if check_session_logged_in(session):
        log("Login via COOKIE berhasil!")
        sync_after_login(profile, session)
        print(f"{HIJAU}✓ Akun berhasil diperbarui & login.{RESET}")
    else:
        log("Logging in dengan akun baru...")
        if login(session, username, password):
            sync_after_login(profile, session)
            print(f"{HIJAU}✓ Akun berhasil diperbarui & login.{RESET}")
        else:
            print(f"{MERAH}✗ Login gagal dengan akun baru.{RESET}")

    print(f"\n{CYAN}Tekan ENTER kembali ke Menu{RESET}", end="", flush=True)
    try:
        input()
    except EOFError:
        pass
    return username, password


def menu(session):
    clear()
    banner()

    yt_tasks, _, yt_bal = fetch_youtube_tasks(session, silent=True)
    web_tasks, _, web_bal = fetch_website_tasks(session, silent=True)

    is_online = (yt_tasks is not None) or (web_tasks is not None)
    yt_count = len(yt_tasks) if isinstance(yt_tasks, list) else 0
    web_count = len(web_tasks) if isinstance(web_tasks, list) else 0
    total_tasks = yt_count + web_count

    live_bal = yt_bal if yt_bal is not None else web_bal
    if live_bal is None:
        live_bal = fetch_live_balance(session)

    status = "AKTIF" if is_online else "OFFLINE"
    status_color = CYAN if is_online else MERAH

    print(f"\n{TEBAL}{PUTIH}STATUS AKUN : {RESET}{TEBAL}{status_color}{status}{RESET}")
    print(f"{TEBAL}{PUTIH}BALANCE     : {RESET}{TEBAL}{HIJAU_MUDA}{fmt_balance(live_bal)}{RESET}")
    print(
        f"{TEBAL}{PUTIH}TOTAL TUGAS : {RESET}"
        f"{TEBAL}{BIRU_PASTEL}{total_tasks} (YouTube: {yt_count} | Website: {web_count}){RESET}\n"
    )

    print(f"{CYAN}Pilihan Menu :{RESET}")
    print(f"{TEBAL}{PUTIH} 1. Claim YouTube{RESET}")
    print(f"{TEBAL}{PUTIH} 2. Claim Website{RESET}")
    print(f"{TEBAL}{PUTIH} 3. Auto Loop (YouTube + Website){RESET}")
    print(f"{TEBAL}{PUTIH} 4. Update Akun{RESET}")
    print(f"{TEBAL}{KUNING} 5. Exit{RESET}\n")
    print(f"{ORANGE_MUDA}  ➤ Pilih [1-5]: {RESET}", end="", flush=True)
    try:
        return input().strip()
    except EOFError:
        return "5"


# ===================== MAIN =====================
def main():
    clear()
    banner()

    profile = load_profile()
    session = requests.Session()
    session.headers.update(HEADERS)

    logged_in = False

    # ── 1. AUTO-LOGIN dari profil/cookies tersimpan ──
    if profile.get("username") or profile.get("cookie") or os.path.exists(COOKIE_FILE):
        clear()
        banner()
        log("Mencoba auto-login dari sesi tersimpan...")
        apply_profile_to_session(session, profile)

        if check_session_logged_in(session):
            logged_in = True
            log("Auto-login dari sesi tersimpan berhasil! Skip input.")
            sync_after_login(profile, session)
        elif profile.get("username") and profile.get("password"):
            log("Sesi tersimpan expired. Mencoba login ulang dengan akun tersimpan...")
            if login(session, profile["username"], profile["password"]):
                logged_in = True
                sync_after_login(profile, session)

    # ── 2. Prompt manual (kalau belum pernah simpan / gagal auto-login) ──
    if not logged_in:
        clear()
        banner()
        print(f"\n{CYAN}  ─── Setup Login ───{RESET}\n")

        username = prompt_field("Masukkan Username", required=True, default=profile.get("username", ""))
        password = prompt_field("Masukkan Password", required=True, default=profile.get("password", ""))
        cookie_input = prompt_field("Masukkan Cookie", required=False, default=profile.get("cookie", ""))
        ua_input = prompt_field("Masukkan User Agent", required=False, default=profile.get("user_agent", ""))

        profile.update({
            "username": username,
            "password": password,
            "cookie": cookie_input,
            "user_agent": ua_input,
            "last_user_agent": ua_input if ua_input else profile.get("last_user_agent", "")
        })
        save_profile(profile)

        clear()
        banner()
        apply_profile_to_session(session, profile)

        if check_session_logged_in(session):
            logged_in = True
            log("Login via COOKIE berhasil!")
            sync_after_login(profile, session)
        else:
            log("Belum login / COOKIE invalid. Melakukan login biasa...")
            if login(session, username, password):
                logged_in = True
                sync_after_login(profile, session)
            else:
                return

    # Pastikan cookies tersimpan setelah sukses
    save_cookies(session)
    profile["last_user_agent"] = session.headers.get("User-Agent", "")
    save_profile(profile)

    # ── 3. Menu loop ──
    while True:
        choice = menu(session)
        if choice == "1":
            run_youtube_only(session, profile.get("username", ""), profile.get("password", ""))
        elif choice == "2":
            run_website_only(session, profile.get("username", ""), profile.get("password", ""))
        elif choice == "3":
            run_auto_loop(session, profile.get("username", ""), profile.get("password", ""))
        elif choice == "4":
            u, p = update_akun(session)
            profile["username"] = u
            profile["password"] = p
        elif choice == "5" or choice == "0":
            clear()
            print(f"{HIJAU}\n  Bye! 👋\n\n{RESET}")
            break
        else:
            print(f"{MERAH}\n  Pilihan tidak valid!{RESET}")
            time.sleep(1)


if __name__ == "__main__":
    main()