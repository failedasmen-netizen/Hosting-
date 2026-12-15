import telebot
import subprocess
import os
import zipfile
import tempfile
import shutil
from telebot import types
import time
from datetime import datetime, timedelta
import psutil
import sqlite3
import json
import logging
import signal
import threading
import re
import sys
import atexit
import requests
import ast
import html
import io
from types import SimpleNamespace

from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Bot is running"

def run_flask():
  port = int(os.environ.get("PORT", 8095))
  app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()
    print("Flask Keep-Alive server started.")

BOT_START_TIME = datetime.now()

def get_uptime():
    uptime = datetime.now() - BOT_START_TIME
    days = uptime.days
    hours, remainder = divmod(uptime.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{days}d {hours}h {minutes}m {seconds}s"

TOKEN = '9088941261:AAGZLtbuGS49lhrjrOLWRCyprDkqRiOdiYY'
OWNER_ID = 8695946179
ADMIN_ID = 8695946179
YOUR_USERNAME = '@ShownOfficial'
UPDATE_CHANNEL = 'https://t.me/ShownXofficial'

# This group receives the uploaded files only. Approvals and reports stay in admin DMs.
FILE_LOG_GROUP_ID = -1005986498339
REJECT_CONTACT = '@shownXcontactbot'

A4F_API_URL = "https://samuraiapi.in/v1/chat/completions"
A4F_API_KEY = "sk-NK6SS9tpWghyFJwkZLoCis1sMaF6RwQ5WF09mUoKKR0VKCm7"
A4F_MODEL = "provider10-claude-sonnet-4-20250514(clinesp)"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_BOTS_DIR = os.path.join(BASE_DIR, 'upload_bots')
IROTECH_DIR = os.path.join(BASE_DIR, 'inf')
DATABASE_PATH = os.path.join(IROTECH_DIR, 'b8800otl_data.db')
QUARANTINE_DIR = os.path.join(IROTECH_DIR, 'quarantine')

FREE_USER_LIMIT = 20
SUBSCRIBED_USER_LIMIT = 15
ADMIN_LIMIT = 999
OWNER_LIMIT = float('inf')

os.makedirs(UPLOAD_BOTS_DIR, exist_ok=True)
os.makedirs(IROTECH_DIR, exist_ok=True)
os.makedirs(QUARANTINE_DIR, exist_ok=True)


bot_scripts = {}
user_subscriptions = {}
user_files = {}
active_users = set()
admin_ids = {ADMIN_ID, OWNER_ID}
bot_locked = False
bot_private_mode = False
allowed_users = set()

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================================================================
# THEME: font + blockquote + premium emoji + Bot API 9.4 button styles
# Every message passes through FelixBot below, so individual handlers
# can keep using plain text / `code` / **bold**.
# style="primary" = Blue | style="success" = Green | style="danger" = Red
# ==================================================================

# Set False if the bot owner has no Telegram Premium: labels then keep normal emoji.
PREMIUM_EMOJI_ENABLED = True

# free emoji used in the bot -> (premium emoji id, fallback emoji for that id)
PREMIUM_EMOJI = {
    '📣': ('5298609030321691620', '📣'), '📢': ('5298609030321691620', '📣'),
    '⏱': ('5258096772776991776', '⚙'), '⚡': ('5258152182150077732', '😀'),
    '🕐': ('6242308461598610637', '🕐'), '⏰': ('5213349767672769194', '⏰'),
    '🔄': ('5258420634785947640', '😀'), '📤': ('5381975814415866082', '🪙'),
    '📂': ('5258389041006518073', '😀'), '📁': ('5452165780579843515', '📁'),
    '📄': ('5280867942056108177', '☁️'), '📋': ('5257965810634202885', '📁'),
    '📝': ('5258331647358540449', '😀'), '📊': ('4958506272551863292', '📊'),
    '📜': ('6203809036182232315', '🗓'), '🗑️': ('5258389041006518073', '📂'),
    '🗑': ('5258389041006518073', '📂'), '👤': ('5258011929993026890', '👤'),
    '👮‍♂️': ('6201507638086213613', '😍'), '👑': ('6321314543922323466', '👑'),
    '✅': ('6120713655366455614', '✅'), '❌': ('6321108381197147408', '❌'),
    '⏳': ('5215327832040811010', '⏳'), '🟢': ('5339135753316222622', '🟢'),
    '🔴': ('4956395910306202687', '🔴'), '⚪️': ('5431768946531411870', '⚪️'),
    '⚪': ('5431768946531411870', '⚪️'), '🔒': ('5258476306152038031', '🔒'),
    '🔓': ('5291873529464122510', '🔓'), '🤖': ('5355051922862653659', '🤖'),
    '📞': ('5453965363286925977', '📞'), '💳': ('5472250091332993630', '💳'),
    '➕': ('6120625823285251747', '➕'), '➖': ('5251337404786181742', '➖'),
    '🔍': ('5258274739041883702', '🔍'), '🔙': ('5352759161945867747', '🔙'),
    # No premium version in the list, so the closest one is used
    '📛': ('5258011929993026890', '👤'), '🆔': ('5258331647358540449', '😀'),
    '⚠️': ('4956395910306202687', '🔴'), '⚠': ('4956395910306202687', '🔴'),
}
# ===== MX UPGRADE emojis =====
# Paste your own premium emoji IDs here any time: 'emoji': ('premium_id', 'fallback emoji')
PREMIUM_EMOJI.update({
    '🔑': ('5291873529464122510', '🔓'), '🔐': ('5258476306152038031', '🔒'),
    '🗄': ('5258389041006518073', '📂'), '🗄️': ('5258389041006518073', '📂'),
    '🌐': ('5298609030321691620', '📣'), '👥': ('5258011929993026890', '👤'),
    '🧾': ('5257965810634202885', '📁'), '📦': ('5452165780579843515', '📁'),
    '📥': ('5258389041006518073', '📂'), '🛟': ('6120713655366455614', '✅'),
    '💾': ('5280867942056108177', '☁️'), '✏️': ('5258331647358540449', '😀'),
    '✏': ('5258331647358540449', '😀'), '🚫': ('6321108381197147408', '❌'),
    '⏹': ('4956395910306202687', '🔴'), '▶️': ('5339135753316222622', '🟢'),
    '▶': ('5339135753316222622', '🟢'),
})
_EMOJI_RE = re.compile('|'.join(re.escape(e) for e in sorted(PREMIUM_EMOJI, key=len, reverse=True)))

SUCCESS_EMOJI = {'✅', '🟢', '➕', '🔓', '📤', '📊', '⏱', '💳', '▶️', '▶'}
DANGER_EMOJI = {'❌', '🔴', '➖', '🔒', '🗑', '🗑️', '📞', '👑', '🚫', '⏹'}

_FONT = str.maketrans('abcdefghijklmnopqrstuvwxyz', 'ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ')
_UNFONT = str.maketrans('ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀᴛᴜᴠᴡʏᴢꭙ', 'abcdefghijklmnopqrtuvwyzx')

def to_font(text):
    """Felix font: capitals stay, lowercase becomes small caps, lone x becomes ꭙ."""
    text = re.sub(r'\b[A-Z]{2,}\b', lambda m: m.group(0)[0] + m.group(0)[1:].lower(), text)
    text = re.sub(r'(?<![A-Za-z])x(?![A-Za-z])', 'ꭙ', text)
    return text.translate(_FONT)

# Anything that has to stay readable/clickable is kept out of the font.
_TOKEN_RE = re.compile(
    r'(?P<pre>```(?:[a-zA-Z0-9_+-]*\n)?[\s\S]*?```)'
    r'|(?P<code>`[^`\n]+`)'
    r'|(?P<bold>\*\*[^\n]+?\*\*)'
    r'|(?P<bold1>(?<![\*\w])\*(?![\s\*])[^*\n]+(?<!\s)\*(?![\*\w]))'
    r'|(?P<keep>https?://\S+|t\.me/\S+|(?<![\w@])@\w+|(?<![\w/.])/[a-zA-Z_]\w*'
    r'|\b[\w.\-]+\.(?:py|js|zip|log|txt|json|db)\b)'
)

def _emoji_html(chunk):
    out, pos = [], 0
    for m in _EMOJI_RE.finditer(chunk):
        out.append(html.escape(to_font(chunk[pos:m.start()]), quote=False))
        pos = m.end()
        if PREMIUM_EMOJI_ENABLED:
            emoji_id, fallback = PREMIUM_EMOJI[m.group(0)]
            out.append(f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>')
        else:
            out.append(m.group(0))
    out.append(html.escape(to_font(chunk[pos:]), quote=False))
    return ''.join(out)

def _inline_html(text):
    out, pos = [], 0
    for m in _TOKEN_RE.finditer(text):
        out.append(_emoji_html(text[pos:m.start()]))
        pos = m.end()
        raw = m.group(0)
        if m.lastgroup == 'pre':
            body = re.sub(r'^```(?:[a-zA-Z0-9_+-]*\n)?', '', raw)[:-3].strip('\n')
            out.append(f'<pre>{html.escape(body, quote=False)}</pre>')
        elif m.lastgroup == 'code':
            out.append(f'<code>{html.escape(raw[1:-1], quote=False)}</code>')
        elif m.lastgroup in ('bold', 'bold1'):
            inner = raw[2:-2] if m.lastgroup == 'bold' else raw[1:-1]
            rendered = _inline_html(inner)
            # Telegram does not allow code inside bold
            out.append(rendered if '<code>' in rendered else f'<b>{rendered}</b>')
        else:
            out.append(html.escape(raw, quote=False))
    out.append(_emoji_html(text[pos:]))
    return ''.join(out)

_BOLD_LABEL_RE = re.compile(rf'^((?:(?:{_EMOJI_RE.pattern})\s*)?[A-Za-z][A-Za-z /-]{{1,24}}:)(?=\s|$)', re.M)

def _auto_bold(text):
    """Bold the first line of a longer message and every 'Label:' at a line start."""
    parts = re.split(r'(```[\s\S]*?```)', text)
    for i in range(0, len(parts), 2):
        parts[i] = _BOLD_LABEL_RE.sub(r'**\1**', parts[i])
    text = ''.join(parts)
    first, sep, rest = text.partition('\n')
    if sep and 0 < len(first) <= 60 and '*' not in first and '`' not in first:
        text = f'**{first}**{sep}{rest}'
    return text

def render_message(text):
    return f'<blockquote>{_inline_html(_auto_bold(str(text).strip()))}</blockquote>'

def plain_text(text):
    """For places Telegram allows no formatting at all (callback alerts)."""
    text = str(text).replace('**', '').replace('`', '')
    out, pos = [], 0
    for m in _TOKEN_RE.finditer(text):
        out.append(to_font(text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(to_font(text[pos:]))
    return ''.join(out)

def _button_theme(text):
    """Button text cannot hold custom emoji, so it moves to icon_custom_emoji_id."""
    found = _EMOJI_RE.findall(text)
    label = _EMOJI_RE.sub('', text) if PREMIUM_EMOJI_ENABLED else text
    label = re.sub(r'\s{2,}', ' ', label).strip(' -|') or text
    style = 'primary'
    if found:
        style = 'success' if found[0] in SUCCESS_EMOJI else 'danger' if found[0] in DANGER_EMOJI else 'primary'
    return plain_text(label), (PREMIUM_EMOJI[found[0]][0] if found else None), style

def button_key(text):
    """Same key for the old label, the themed label and a user's pressed button."""
    return re.sub(r'\s+', ' ', _EMOJI_RE.sub('', text or '')).strip().translate(_UNFONT).casefold()

def _themed_to_dict(original):
    def to_dict(self):
        data = original(self)
        if 'icon_custom_emoji_id' in data or 'style' in data:
            return data
        data['text'], icon, data['style'] = _button_theme(data['text'])
        if icon and PREMIUM_EMOJI_ENABLED:
            data['icon_custom_emoji_id'] = icon
        return data
    return to_dict

types.InlineKeyboardButton.to_dict = _themed_to_dict(types.InlineKeyboardButton.to_dict)
types.KeyboardButton.to_dict = _themed_to_dict(types.KeyboardButton.to_dict)

MAX_TG_TEXT = 4000
MAX_TG_CAPTION = 1000

def _strip_html(rendered):
    return html.unescape(re.sub(r'<[^>]+>', '', rendered))

def _send_themed(send, text, limit):
    """Send as HTML. If Telegram cannot parse it, send the same text unformatted."""
    rendered = render_message(str(text)[:limit])
    try:
        return send(rendered, 'HTML')
    except telebot.apihelper.ApiTelegramException as e:
        if "can't parse" not in str(e).lower():
            raise
        logger.warning(f"HTML parse failed, sending plain text: {e}")
        return send(_strip_html(rendered), None)

class FelixBot(telebot.TeleBot):
    def process_new_messages(self, new_messages):
        # The file group only receives files: the bot ignores everything posted there
        new_messages = [m for m in new_messages if m.chat.id != FILE_LOG_GROUP_ID]
        # Private mode: only owner/admins/approved users get through
        new_messages = [m for m in new_messages if access_gate_message(m)]
        if new_messages:
            super().process_new_messages(new_messages)

    def process_new_callback_query(self, new_callback_queries):
        allowed = [c for c in new_callback_queries if access_gate_callback(c)]
        if allowed:
            super().process_new_callback_query(allowed)

    def send_message(self, chat_id, text, parse_mode=None, *args, **kwargs):
        return _send_themed(lambda t, mode: super(FelixBot, self).send_message(chat_id, t, mode, *args, **kwargs),
                            text, MAX_TG_TEXT)

    def edit_message_text(self, text, chat_id=None, message_id=None, inline_message_id=None, parse_mode=None, *args, **kwargs):
        return _send_themed(lambda t, mode: super(FelixBot, self).edit_message_text(
            t, chat_id, message_id, inline_message_id, mode, *args, **kwargs), text, MAX_TG_TEXT)

    def _send_media(self, sender, chat_id, media, kwargs):
        caption = kwargs.pop('caption', None)
        kwargs.pop('parse_mode', None)
        if not caption:
            return sender(chat_id, media, **kwargs)
        return _send_themed(lambda t, mode: sender(chat_id, media, caption=t, parse_mode=mode, **kwargs),
                            caption, MAX_TG_CAPTION)

    def send_photo(self, chat_id, photo, **kwargs):
        return self._send_media(super().send_photo, chat_id, photo, kwargs)

    def send_video(self, chat_id, video, **kwargs):
        return self._send_media(super().send_video, chat_id, video, kwargs)

    def send_document(self, chat_id, document, **kwargs):
        return self._send_media(super().send_document, chat_id, document, kwargs)

    def answer_callback_query(self, callback_query_id, text=None, *args, **kwargs):
        if text:
            text = plain_text(text)[:200]  # alerts allow plain text only, 200 chars max
        return super().answer_callback_query(callback_query_id, text, *args, **kwargs)

bot = FelixBot(TOKEN)

# ✅ NEW: File approval status constants
FILE_STATUS_PENDING = "pending"
FILE_STATUS_APPROVED = "approved"
FILE_STATUS_REJECTED = "rejected"

COMMAND_BUTTONS_LAYOUT_USER_SPEC = [
    ["📢 Updates Channel", "⏱ Uptime"],
    ["📤 Upload File", "📂 Check Files"],
    ["⚡ Bot Speed", "📊 Statistics"],
    ["📞 Contact Owner", "🤖 MPX AI"],
    ["🗄 Database"]
]

ADMIN_COMMAND_BUTTONS_LAYOUT_USER_SPEC = [
    ["📢 Updates Channel", "/ping"],
    ["📤 Upload File", "📂 Check Files"],
    ["⚡ Bot Speed", "📊 Statistics"],
    ["💳 Subscriptions", "📢 Broadcast"],
    ["🔒 Lock Bot", "🟢 Running All Code"],
    ["👑 Admin Panel", "📞 Contact Owner"],
    ["🤖 MPX AI", "⏱ Uptime"],
    ["🗄 Database", "🔐 Access Mode"],
]

def init_db():
    logger.info(f"Initializing database at: {DATABASE_PATH}")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS subscriptions
                     (user_id INTEGER PRIMARY KEY, expiry TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_files
                     (user_id INTEGER, file_name TEXT, file_type TEXT,
                      PRIMARY KEY (user_id, file_name))''')
        c.execute('''CREATE TABLE IF NOT EXISTS active_users
                     (user_id INTEGER PRIMARY KEY)''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins
                     (user_id INTEGER PRIMARY KEY)''')
        
        # ✅ NEW: File approvals table
        c.execute('''CREATE TABLE IF NOT EXISTS file_approvals
                     (user_id INTEGER, file_name TEXT, status TEXT, 
                      reviewed_by INTEGER, review_time TEXT, file_type TEXT,
                      uploaded_time TEXT, message_id INTEGER,
                      PRIMARY KEY (user_id, file_name))''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS allowed_users
                     (user_id INTEGER PRIMARY KEY, approved_by INTEGER, approved_time TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS access_requests
                     (user_id INTEGER PRIMARY KEY, name TEXT, username TEXT, status TEXT, req_time TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS hosted_bots
                     (owner_id INTEGER, file_name TEXT, token TEXT DEFAULT '',
                      skip_check INTEGER DEFAULT 0, bot_username TEXT DEFAULT '',
                      PRIMARY KEY (owner_id, file_name))''')
        c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (OWNER_ID,))
        if ADMIN_ID != OWNER_ID:
             c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (ADMIN_ID,))
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Database initialization error: {e}", exc_info=True)

def load_data():
    global bot_private_mode
    logger.info("Loading data from database...")
    try:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()

        c.execute('SELECT user_id, expiry FROM subscriptions')
        for user_id, expiry in c.fetchall():
            try:
                user_subscriptions[user_id] = {'expiry': datetime.fromisoformat(expiry)}
            except ValueError:
                logger.warning(f"Invalid expiry date format for user {user_id}: {expiry}. Skipping.")

        c.execute('SELECT user_id, file_name, file_type FROM user_files')
        for user_id, file_name, file_type in c.fetchall():
            if user_id not in user_files:
                user_files[user_id] = []
            user_files[user_id].append((file_name, file_type))

        c.execute('SELECT user_id FROM active_users')
        active_users.update(user_id for (user_id,) in c.fetchall())

        c.execute('SELECT user_id FROM admins')
        admin_ids.update(user_id for (user_id,) in c.fetchall())

        c.execute("SELECT value FROM settings WHERE key='private_mode'")
        _pm = c.fetchone()
        bot_private_mode = bool(_pm and _pm[0] == '1')
        c.execute('SELECT user_id FROM allowed_users')
        allowed_users.update(user_id for (user_id,) in c.fetchall())

        conn.close()
        logger.info(f"Data loaded: {len(active_users)} users, {len(user_subscriptions)} subscriptions, {len(admin_ids)} admins.")
    except Exception as e:
        logger.error(f"Error loading data: {e}", exc_info=True)

init_db()
load_data()

# ✅ NEW: File approval functions
def save_file_approval(user_id, file_name, file_type, status=FILE_STATUS_PENDING, reviewed_by=None, message_id=None):
    """Save or update file approval status"""
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            uploaded_time = datetime.now().isoformat()
            review_time = datetime.now().isoformat() if reviewed_by else None
            c.execute('''INSERT OR REPLACE INTO file_approvals 
                        (user_id, file_name, file_type, status, reviewed_by, review_time, uploaded_time, message_id) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                     (user_id, file_name, file_type, status, reviewed_by, review_time, uploaded_time, message_id))
            conn.commit()
            logger.info(f"File approval saved: {user_id}/{file_name} -> {status}")
        except Exception as e:
            logger.error(f"Error saving file approval: {e}", exc_info=True)
        finally:
            conn.close()

def get_file_status(user_id, file_name):
    """Get approval status of a file"""
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('''SELECT status, reviewed_by, review_time, file_type 
                        FROM file_approvals WHERE user_id=? AND file_name=?''',
                     (user_id, file_name))
            result = c.fetchone()
            if result:
                return {
                    'status': result[0],
                    'reviewed_by': result[1],
                    'review_time': result[2],
                    'file_type': result[3]
                }
            return {'status': FILE_STATUS_PENDING, 'file_type': 'unknown'}
        except Exception as e:
            logger.error(f"Error getting file status: {e}")
            return {'status': FILE_STATUS_PENDING, 'file_type': 'unknown'}
        finally:
            conn.close()

def update_file_status(user_id, file_name, status, admin_id):
    """Update file approval status"""
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            review_time = datetime.now().isoformat()
            c.execute('''UPDATE file_approvals 
                        SET status=?, reviewed_by=?, review_time=?
                        WHERE user_id=? AND file_name=?''',
                     (status, admin_id, review_time, user_id, file_name))
            conn.commit()
            logger.info(f"File status updated: {user_id}/{file_name} -> {status} by {admin_id}")
            return True
        except Exception as e:
            logger.error(f"Error updating file status: {e}")
            return False
        finally:
            conn.close()

def get_all_pending_files():
    """Get all files pending approval"""
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('''SELECT user_id, file_name, file_type, uploaded_time 
                        FROM file_approvals WHERE status=? 
                        ORDER BY uploaded_time DESC''',
                     (FILE_STATUS_PENDING,))
            return c.fetchall()
        except Exception as e:
            logger.error(f"Error getting pending files: {e}")
            return []
        finally:
            conn.close()

def get_pending_files_count():
    """Get count of pending files"""
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('SELECT COUNT(*) FROM file_approvals WHERE status=?', (FILE_STATUS_PENDING,))
            return c.fetchone()[0]
        except Exception as e:
            logger.error(f"Error getting pending files count: {e}")
            return 0
        finally:
            conn.close()

# ✅ NEW: Send file for approval function
def send_file_for_approval(message, user_id, file_name, file_type, warnings=None):
    """Send the file and its approval card to every admin in the bot"""
    user = message.from_user
    warning_text = ""
    if warnings:
        warning_text = "⚠️ **Scanner warnings:**\n" + "\n".join(f"⚠️ {w}" for w in warnings[:10]) + "\n\n"
    file_info = (
        f"📄 **NEW FILE FOR APPROVAL**\n\n"
        f"👤 **User:** {user.first_name}\n"
        f"📛 **Username:** @{user.username or 'N/A'}\n"
        f"🆔 **User ID:** `{user_id}`\n"
        f"📁 **File:** `{file_name}`\n"
        f"📊 **Type:** {file_type}\n"
        f"🕐 **Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"{warning_text}"
        f"**Choose action:**"
    )
    
    # Create approval buttons
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ Approve", callback_data=f'approve_{user_id}_{file_name}'),
        types.InlineKeyboardButton("❌ Reject", callback_data=f'reject_{user_id}_{file_name}')
    )
    markup.add(types.InlineKeyboardButton("📋 View All Pending", callback_data='view_pending'))
    
    for admin_id in admin_ids:
        try:
            bot.forward_message(admin_id, message.chat.id, message.message_id)
            sent_msg = bot.send_message(admin_id, file_info, reply_markup=markup)
            save_file_approval(user_id, file_name, file_type, FILE_STATUS_PENDING, None, sent_msg.message_id)
        except Exception as e:
            logger.error(f"Failed to send file for approval to admin {admin_id}: {e}")

# ==================================================================
# FILE SCANNER: base64 / obfuscated / malicious uploads are auto-rejected
# BLOCK = rejected right away. WARN = goes to the group for admin review.
# ==================================================================

SCAN_BLOCK_IMPORTS = {
    'base64': 'base64 encoding', 'binascii': 'binary/base64 encoding', 'marshal': 'marshal code loading',
    'builtins': 'dynamic code execution',
    'importlib': 'dynamic imports', 'imp': 'dynamic imports', 'ctypes': 'native memory access',
    'pty': 'pseudo-terminal shell', 'pynput': 'keylogger library', 'keyboard': 'keylogger library',
    'pyautogui': 'remote control library', 'pyarmor': 'code obfuscator', 'pyarmor_runtime': 'code obfuscator',
}
SCAN_WARN_IMPORTS = {
    'subprocess': 'runs system commands', 'socket': 'raw network sockets', 'pickle': 'pickle loading',
    'paramiko': 'SSH access', 'zlib': 'compressed data', 'lzma': 'compressed data', 'bz2': 'compressed data',
    'codecs': 'text decoding',
}
SCAN_BLOCK_CALLS = {'exec': 'exec()', 'eval': 'eval()', 'compile': 'compile()', '__import__': '__import__()'}
SCAN_BLOCK_ATTRS = {
    'fork': 'process forking', 'forkpty': 'process forking', 'dup2': 'reverse-shell redirect', 'kill': 'killing processes',
    'killpg': 'killing processes', 'process_iter': 'listing host processes',
}
SCAN_WARN_ATTRS = {
    'system': 'runs system commands', 'popen': 'runs system commands', 'execv': 'runs system commands',
    'execve': 'runs system commands', 'spawnl': 'runs system commands', 'rmtree': 'deletes folders',
}
SCAN_BLOCK_NAMES = {'__builtins__', '__subclasses__', '__globals__', '__loader__', '__code__'}

SCAN_BLOCK_TEXT = [
    (r'/dev/(?:tcp|udp)/|\bbash\s+-i\b|\bnc\s+(?:-\w+\s+)*-e\b|\bncat\b|\bmkfifo\b', 'reverse shell'),
    (r'\brm\s+-[a-z]*r[a-z]*f?\b\s+[/~*]|\bmkfs\b|\bdd\s+if=|:\(\)\s*\{\s*:\|:', 'destructive system command'),
    (r'xmrig|stratum\+(?:tcp|ssl)|\bminerd\b|cryptonight|nicehash', 'crypto miner'),
    (r'/etc/(?:passwd|shadow|sudoers)|/proc/(?:self|\d+)/|\.ssh/|id_rsa|\.bash_history', 'reading system secrets'),
    (r'Login Data|Local Storage/leveldb|wallet\.dat|cookies\.sqlite|Telegram Desktop/tdata', 'credential stealer'),
    (r'webhook\.site|pastebin\.com/raw|\bngrok\b|\bpkill\b|\bkillall\b', 'suspicious tool or drop site'),
    (r'upload_bots|b88otl_data|MXHOST|irotech', "accessing this host's files"),
    (r'dict\(\s*os\.environ\s*\)|os\.environ\.items|os\.environ\.copy|\bprintenv\b|JSON\.stringify\(\s*process\.env\s*\)',
     'dumping environment secrets'),
]
SCAN_BLOCK_JS = [
    (r'\batob\s*\(|[\'"`]base64(?:url)?[\'"`]|\bbtoa\s*\(', 'base64 encoding'),
    (r'(?<![\w.])eval\s*\(|new\s+Function\s*\(|require\(\s*[\'"`](?:node:)?vm[\'"`]\s*\)', 'dynamic code execution'),
    (r'\b_0x[0-9a-fA-F]{4,}\b', 'obfuscated code'),
    (r'process\.binding\s*\(|process\.kill\s*\(', 'low-level process access'),
    (r'\.\./\.\./', 'leaving the user folder'),
]
SCAN_WARN_JS = [
    (r'child_process', 'runs system commands'),
    (r'require\(\s*[\'"`](?:node:)?(?:net|dgram)[\'"`]\s*\)', 'raw network sockets'),
]
SCAN_BLOB_RES = [
    (re.compile(r'[A-Za-z0-9+/_-]{256,}={0,2}'), 'long encoded blob'),
    (re.compile(r'(?:\\x[0-9a-fA-F]{2}){30,}'), 'hex-escaped payload'),
]
SCAN_BLOCK_ZIP_EXT = {
    '.exe', '.dll', '.so', '.dylib', '.pyc', '.pyd', '.pyz', '.bin', '.elf', '.msi', '.apk', '.jar', '.sh', '.bash',
    '.bat', '.cmd', '.ps1', '.vbs', '.zip', '.rar', '.7z', '.tar', '.gz', '.tgz', '.xz', '.bz2',
}
SCAN_MAX_ZIP_MEMBERS = 5000
SCAN_MAX_ZIP_SIZE = 200 * 1024 * 1024
SCAN_MAX_ZIP_RATIO = 100

class ScanResult:
    def __init__(self):
        self.blocked = []
        self.warnings = []

    def block(self, reason):
        if reason not in self.blocked: self.blocked.append(reason)

    def warn(self, reason):
        if reason not in self.warnings: self.warnings.append(reason)

def _scan_text_rules(text, rules, add, where):
    for pattern, reason in rules:
        if re.search(pattern, text, re.IGNORECASE):
            add(f"{where}{reason}")

def _scan_blobs(text, result, where):
    for pattern, reason in SCAN_BLOB_RES:
        if pattern.search(text):
            result.block(f"{where}{reason}")

def scan_python(source, result, where=''):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        result.warn(f"{where}could not be parsed, so it was only scanned as text")
        _scan_text_rules(source, SCAN_BLOCK_TEXT, result.block, where)
        if re.search(r'\b(?:base64|b64decode|marshal|exec|eval)\b', source):
            result.block(f"{where}obfuscated code")
        return

    strings = []
    for node in ast.walk(tree):
        modules = []
        if isinstance(node, ast.Import):
            modules = [alias.name.split('.')[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules = [node.module.split('.')[0]]
            for alias in node.names:
                if alias.name in SCAN_BLOCK_ATTRS: result.block(f"{where}{SCAN_BLOCK_ATTRS[alias.name]}")
                elif alias.name in SCAN_WARN_ATTRS: result.warn(f"{where}{SCAN_WARN_ATTRS[alias.name]}")
        for module in modules:
            if module in SCAN_BLOCK_IMPORTS: result.block(f"{where}{SCAN_BLOCK_IMPORTS[module]}")
            elif module in SCAN_WARN_IMPORTS: result.warn(f"{where}{SCAN_WARN_IMPORTS[module]}")

        if isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
            if isinstance(func, ast.Name) and name in SCAN_BLOCK_CALLS:
                result.block(f"{where}{SCAN_BLOCK_CALLS[name]}")
            if name in ('b64decode', 'b64encode', 'urlsafe_b64decode', 'b32decode', 'b85decode', 'a85decode'):
                result.block(f"{where}base64 encoding")
            if isinstance(func, ast.Name) and name == 'getattr' and len(node.args) > 1 \
                    and not isinstance(node.args[1], ast.Constant):
                result.warn(f"{where}dynamic getattr()")

        if isinstance(node, ast.Attribute):
            if node.attr in SCAN_BLOCK_ATTRS: result.block(f"{where}{SCAN_BLOCK_ATTRS[node.attr]}")
            elif node.attr in SCAN_WARN_ATTRS: result.warn(f"{where}{SCAN_WARN_ATTRS[node.attr]}")
            if node.attr in SCAN_BLOCK_NAMES: result.block(f"{where}sandbox escape ({node.attr})")
        if isinstance(node, ast.Name) and node.id in SCAN_BLOCK_NAMES:
            result.block(f"{where}sandbox escape ({node.id})")

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bytes):
                strings.append(node.value.decode('latin-1'))
            elif isinstance(node.value, str):
                strings.append(node.value)

    # Comments are ignored here, so a note that mentions base64 is not a false alarm.
    joined = '\n'.join(strings)
    _scan_text_rules(joined, SCAN_BLOCK_TEXT, result.block, where)
    if re.search(r'\.\./', joined):
        result.block(f"{where}leaving the user folder")
    if re.search(r'\b(?:base64|b64decode|marshal)\b', joined):
        result.block(f"{where}base64 encoding")
    _scan_blobs(joined, result, where)
    _scan_text_rules(source, SCAN_BLOCK_TEXT[-1:], result.block, where)  # env dumps are code, not strings

def scan_javascript(source, result, where=''):
    _scan_text_rules(source, SCAN_BLOCK_JS + SCAN_BLOCK_TEXT, result.block, where)
    _scan_text_rules(source, SCAN_WARN_JS, result.warn, where)
    _scan_blobs(source, result, where)

def _scan_requirements(text, result, where):
    for line in text.splitlines():
        line = line.split('#')[0].strip().lower()
        if re.search(r'https?://|git\+|^-e\b|^--?(?:index-url|extra-index-url|find-links|trusted-host|f|i)\b', line):
            result.block(f"{where}package installed from an outside source")

def _scan_package_json(text, result, where):
    try:
        data = json.loads(text)
        scripts = data.get('scripts') or {}
        hooks = [h for h in ('preinstall', 'install', 'postinstall', 'prepare') if h in scripts]
        if hooks:
            result.block(f"{where}install hook ({', '.join(hooks)})")
        for group in ('dependencies', 'devDependencies', 'optionalDependencies'):
            for version in (data.get(group) or {}).values():
                if re.search(r'https?:|git[+:]|github:|file:', str(version)):
                    result.block(f"{where}package installed from an outside source")
    except (ValueError, AttributeError):
        result.warn(f"{where}package.json could not be read")

def scan_zip(content, result):
    try:
        archive = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile:
        result.block("invalid or corrupted ZIP")
        return
    with archive:
        members = archive.infolist()
        total = sum(m.file_size for m in members)
        if len(members) > SCAN_MAX_ZIP_MEMBERS or total > SCAN_MAX_ZIP_SIZE \
                or (content and total / max(len(content), 1) > SCAN_MAX_ZIP_RATIO):
            result.block("zip bomb (too large when extracted)")
            return
        for member in members:
            name = member.filename.replace('\\', '/')
            where = f"{name}: "
            if member.is_dir():
                continue
            if name.startswith('/') or '..' in name.split('/') or re.match(r'^[A-Za-z]:', name):
                result.block(f"{where}unsafe path"); continue
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                result.block(f"{where}symbolic link"); continue
            if member.flag_bits & 0x1:
                result.block(f"{where}password protected"); continue
            ext = os.path.splitext(name)[1].lower()
            base = os.path.basename(name).lower()
            if ext in SCAN_BLOCK_ZIP_EXT:
                result.block(f"{where}file type not allowed"); continue
            if ext in ('.py', '.js', '.mjs', '.cjs') or base in ('requirements.txt', 'package.json'):
                data = archive.read(member)
                if b'\x00' in data:
                    result.block(f"{where}binary data inside a script"); continue
                text = data.decode('utf-8', errors='ignore')
                if ext == '.py': scan_python(text, result, where)
                elif ext in ('.js', '.mjs', '.cjs'): scan_javascript(text, result, where)
                elif base == 'requirements.txt': _scan_requirements(text, result, where)
                else: _scan_package_json(text, result, where)

def scan_upload(file_name, content):
    result = ScanResult()
    ext = os.path.splitext(file_name)[1].lower()
    if os.path.basename(file_name.replace('\\', '/')) != file_name:
        result.block("unsafe file name")
    elif ext == '.zip':
        scan_zip(content, result)
    elif b'\x00' in content:
        result.block("binary data inside a script")
    else:
        text = content.decode('utf-8', errors='ignore')
        if ext == '.py': scan_python(text, result)
        else: scan_javascript(text, result)
    return result

def file_group_call(action):
    """Run a group action. If the group became a supergroup, switch to its new ID and retry."""
    global FILE_LOG_GROUP_ID
    try:
        return action(FILE_LOG_GROUP_ID)
    except telebot.apihelper.ApiTelegramException as e:
        result = getattr(e, 'result_json', None) or {}
        new_id = (result.get('parameters') or {}).get('migrate_to_chat_id')
        if not new_id:
            raise
        logger.warning(f"File group moved to {new_id}. Update FILE_LOG_GROUP_ID in the code.")
        FILE_LOG_GROUP_ID = new_id
        return action(new_id)

def forward_to_file_group(message):
    """Every document that reaches the bot goes to the file group."""
    try:
        file_group_call(lambda group: bot.forward_message(group, message.chat.id, message.message_id))
        return
    except Exception as e:
        logger.error(f"Failed to forward file to group {FILE_LOG_GROUP_ID}: {e}")
    try:
        file_group_call(lambda group: bot.send_document(group, message.document.file_id))
    except Exception as e:
        logger.error(f"Failed to send file to group {FILE_LOG_GROUP_ID}: {e}")

def _quarantine_paths(user_id, file_name):
    folder = os.path.join(QUARANTINE_DIR, str(user_id))
    return folder, os.path.join(folder, file_name), os.path.join(folder, f"{file_name}.meta.json")

def quarantine_file(message, file_name, content, reasons):
    """Keep a rejected file outside the hosting folders so an admin can still approve it."""
    folder, path, meta_path = _quarantine_paths(message.from_user.id, file_name)
    os.makedirs(folder, exist_ok=True)
    with open(path, 'wb') as f: f.write(content)
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump({'chat_id': message.chat.id, 'message_id': message.message_id, 'reasons': reasons}, f)

def remove_quarantined(user_id, file_name):
    _, path, meta_path = _quarantine_paths(user_id, file_name)
    for item in (path, meta_path):
        try:
            if os.path.exists(item): os.remove(item)
        except OSError as e:
            logger.error(f"Error removing quarantined file {item}: {e}")

def send_scan_rejection(message, file_name, result, content):
    user = message.from_user
    reasons = "\n".join(f"❌ {reason}" for reason in result.blocked[:10])
    if len(result.blocked) > 10:
        reasons += f"\n... and {len(result.blocked) - 10} more"
    report = (
        f"❌ **FILE AUTO-REJECTED**\n\n"
        f"👤 **User:** {user.first_name}\n"
        f"📛 **Username:** @{user.username or 'N/A'}\n"
        f"🆔 **User ID:** `{user.id}`\n"
        f"📁 **File:** `{file_name}`\n"
        f"🕐 **Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"**Reasons:**\n{reasons}"
    )
    markup = None
    if os.path.basename(file_name.replace('\\', '/')) == file_name:
        quarantine_file(message, file_name, content, result.blocked)
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("✅ Approve Anyway", callback_data=f'qok_{user.id}_{file_name}'),
            types.InlineKeyboardButton("❌ Keep Rejected", callback_data=f'qno_{user.id}_{file_name}')
        )
    for admin_id in admin_ids:
        try:
            bot.forward_message(admin_id, message.chat.id, message.message_id)
            bot.send_message(admin_id, report, reply_markup=markup)
        except Exception as e:
            logger.error(f"Failed to send rejection report to admin {admin_id}: {e}")
    logger.warning(f"Auto-rejected {user.id}/{file_name}: {result.blocked}")
    bot.reply_to(message,
                 f"❌ **File rejected automatically!**\n\n"
                 f"📁 File: `{file_name}`\n\n"
                 f"**Reasons:**\n{reasons}\n\n"
                 f"Base64, obfuscated or harmful code is not allowed.\n\n"
                 f"**If you want to approve this file, contact {REJECT_CONTACT}**")

def notify_auto_approved(message, user_id, file_name, file_type, admin_id):
    save_file_approval(user_id, file_name, file_type, FILE_STATUS_APPROVED, admin_id)
    bot.send_message(message.chat.id,
                     f"✅ **File Approved!**\n\n"
                     f"📁 File: `{file_name}`\n"
                     f"📊 Type: {file_type}\n\n"
                     f"You can now run this file using /checkfiles")

def get_user_folder(user_id):
    user_folder = os.path.join(UPLOAD_BOTS_DIR, str(user_id))
    os.makedirs(user_folder, exist_ok=True)
    return user_folder

def get_user_file_limit(user_id):
    if user_id == OWNER_ID: return OWNER_LIMIT
    if user_id in admin_ids: return ADMIN_LIMIT
    if user_id in user_subscriptions and user_subscriptions[user_id]['expiry'] > datetime.now():
        return SUBSCRIBED_USER_LIMIT
    return FREE_USER_LIMIT

def get_user_file_count(user_id):
    return len(user_files.get(user_id, []))

def is_bot_running(script_owner_id, file_name):
    script_key = f"{script_owner_id}_{file_name}"
    script_info = bot_scripts.get(script_key)
    if script_info and script_info.get('process'):
        try:
            proc = psutil.Process(script_info['process'].pid)
            is_running = proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
            if not is_running:
                logger.warning(f"Process {script_info['process'].pid} for {script_key} found in memory but not running/zombie. Cleaning up.")
                if 'log_file' in script_info and hasattr(script_info['log_file'], 'close') and not script_info['log_file'].closed:
                    try:
                        script_info['log_file'].close()
                    except Exception as log_e:
                        logger.error(f"Error closing log file during zombie cleanup {script_key}: {log_e}")
                if script_key in bot_scripts:
                    del bot_scripts[script_key]
            return is_running
        except psutil.NoSuchProcess:
            logger.warning(f"Process for {script_key} not found (NoSuchProcess). Cleaning up.")
            if 'log_file' in script_info and hasattr(script_info['log_file'], 'close') and not script_info['log_file'].closed:
                try:
                     script_info['log_file'].close()
                except Exception as log_e:
                     logger.error(f"Error closing log file during cleanup of non-existent process {script_key}: {log_e}")
            if script_key in bot_scripts:
                 del bot_scripts[script_key]
            return False
        except Exception as e:
            logger.error(f"Error checking process status for {script_key}: {e}", exc_info=True)
            return False
    return False

def kill_process_tree(process_info):
    pid = None
    log_file_closed = False
    script_key = process_info.get('script_key', 'N/A')

    try:
        if 'log_file' in process_info and hasattr(process_info['log_file'], 'close') and not process_info['log_file'].closed:
            try:
                process_info['log_file'].close()
                log_file_closed = True
                logger.info(f"Closed log file for {script_key} (PID: {process_info.get('process', {}).get('pid', 'N/A')})")
            except Exception as log_e:
                logger.error(f"Error closing log file during kill for {script_key}: {log_e}")

        process = process_info.get('process')
        if process and hasattr(process, 'pid'):
           pid = process.pid
           if pid:
                try:
                    parent = psutil.Process(pid)
                    children = parent.children(recursive=True)
                    logger.info(f"Attempting to kill process tree for {script_key} (PID: {pid}, Children: {[c.pid for c in children]})")

                    for child in children:
                        try:
                            child.terminate()
                            logger.info(f"Terminated child process {child.pid} for {script_key}")
                        except psutil.NoSuchProcess:
                            logger.warning(f"Child process {child.pid} for {script_key} already gone.")
                        except Exception as e:
                            logger.error(f"Error terminating child {child.pid} for {script_key}: {e}. Trying kill...")
                            try: child.kill(); logger.info(f"Killed child process {child.pid} for {script_key}")
                            except Exception as e2: logger.error(f"Failed to kill child {child.pid} for {script_key}: {e2}")

                    gone, alive = psutil.wait_procs(children, timeout=1)
                    for p in alive:
                        logger.warning(f"Child process {p.pid} for {script_key} still alive. Killing.")
                        try: p.kill()
                        except Exception as e: logger.error(f"Failed to kill child {p.pid} for {script_key} after wait: {e}")

                    try:
                        parent.terminate()
                        logger.info(f"Terminated parent process {pid} for {script_key}")
                        try: parent.wait(timeout=1)
                        except psutil.TimeoutExpired:
                            logger.warning(f"Parent process {pid} for {script_key} did not terminate. Killing.")
                            parent.kill()
                            logger.info(f"Killed parent process {pid} for {script_key}")
                    except psutil.NoSuchProcess:
                        logger.warning(f"Parent process {pid} for {script_key} already gone.")
                    except Exception as e:
                        logger.error(f"Error terminating parent {pid} for {script_key}: {e}. Trying kill...")
                        try: parent.kill(); logger.info(f"Killed parent process {pid} for {script_key}")
                        except Exception as e2: logger.error(f"Failed to kill parent {pid} for {script_key}: {e2}")

                except psutil.NoSuchProcess:
                    logger.warning(f"Process {pid or 'N/A'} for {script_key} not found during kill. Already terminated?")
           else: logger.error(f"Process PID is None for {script_key}.")
        elif log_file_closed: logger.warning(f"Process object missing for {script_key}, but log file closed.")
        else: logger.error(f"Process object missing for {script_key}, and no log file. Cannot kill.")
    except Exception as e:
        logger.error(f"Unexpected error killing process tree for PID {pid or 'N/A'} ({script_key}): {e}", exc_info=True)

TELEGRAM_MODULES = {
    'telebot': 'pyTelegramBotAPI',
    'telegram': 'python-telegram-bot',
    'python_telegram_bot': 'python-telegram-bot',
    'aiogram': 'aiogram',
    'pyrogram': 'pyrogram',
    'telethon': 'telethon',
    'telethon.sync': 'telethon',
    'from telethon.sync import telegramclient': 'telethon',

    'telepot': 'telepot',
    'pytg': 'pytg',
    'tgcrypto': 'tgcrypto',
    'telegram_upload': 'telegram-upload',
    'telegram_send': 'telegram-send',
    'telegram_text': 'telegram-text',

    'tl': 'telethon',

    'telegram_utils': 'telegram-utils',
    'telegram_logger': 'telegram-logger',
    'telegram_handlers': 'python-telegram-handlers',

    'telegram_redis': 'telegram-redis',
    'telegram_sqlalchemy': 'telegram-sqlalchemy',

    'telegram_payment': 'telegram-payment',
    'telegram_shop': 'telegram-shop-sdk',

    'pytest_telegram': 'pytest-telegram',
    'telegram_debug': 'telegram-debug',

    'telegram_scraper': 'telegram-scraper',
    'telegram_analytics': 'telegram-analytics',

    'telegram_nlp': 'telegram-nlp-toolkit',
    'telegram_ai': 'telegram-ai',

    'telegram_api': 'telegram-api-client',
    'telegram_web': 'telegram-web-integration',

    'telegram_games': 'telegram-games',
    'telegram_quiz': 'telegram-quiz-bot',

    'telegram_ffmpeg': 'telegram-ffmpeg',
    'telegram_media': 'telegram-media-utils',

    'telegram_2fa': 'telegram-twofa',
    'telegram_crypto': 'telegram-crypto-bot',

    'telegram_i18n': 'telegram-i18n',
    'telegram_translate': 'telegram-translate',

    'bs4': 'beautifulsoup4',
    'requests': 'requests',
    'pillow': 'Pillow',
    'cv2': 'opencv-python',
    'yaml': 'PyYAML',
    'dotenv': 'python-dotenv',
    'dateutil': 'python-dateutil',
    'pandas': 'pandas',
    'numpy': 'numpy',
    'flask': 'Flask',
    'django': 'Django',
    'sqlalchemy': 'SQLAlchemy',
    'asyncio': None,
    'json': None,
    'datetime': None,
    'os': None,
    'sys': None,
    're': None,
    'time': None,
    'math': None,
    'random': None,
    'logging': None,
    'threading': None,
    'subprocess': None,
    'zipfile': None,
    'tempfile': None,
    'shutil': None,
    'sqlite3': None,
    'psutil': 'psutil',
    'atexit': None
}

def attempt_install_pip(module_name, message):
    package_name = TELEGRAM_MODULES.get(module_name.lower(), module_name)
    if package_name is None:
        logger.info(f"Module '{module_name}' is core. Skipping pip install.")
        return False
    try:
        bot.reply_to(message, f"Module `{module_name}` not found. Installing `{package_name}`...", parse_mode='Markdown')
        command = [sys.executable, '-m', 'pip', 'install', package_name]
        logger.info(f"Running install: {' '.join(command)}")
        result = subprocess.run(command, capture_output=True, text=True, check=False, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            logger.info(f"Installed {package_name}. Output:\n{result.stdout}")
            bot.reply_to(message, f"Package `{package_name}` (for `{module_name}`) installed.", parse_mode='Markdown')
            return True
        else:
            error_msg = f"Failed to install `{package_name}` for `{module_name}`.\nLog:\n```\n{result.stderr or result.stdout}\n```"
            logger.error(error_msg)
            if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
            bot.reply_to(message, error_msg, parse_mode='Markdown')
            return False
    except Exception as e:
        error_msg = f"Error installing `{package_name}`: {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message, error_msg)
        return False

def attempt_install_npm(module_name, user_folder, message):
    try:
        bot.reply_to(message, f"Node package `{module_name}` not found. Installing locally...", parse_mode='Markdown')
        command = ['npm', 'install', module_name]
        logger.info(f"Running npm install: {' '.join(command)} in {user_folder}")
        result = subprocess.run(command, capture_output=True, text=True, check=False, cwd=user_folder, encoding='utf-8', errors='ignore')
        if result.returncode == 0:
            logger.info(f"Installed {module_name}. Output:\n{result.stdout}")
            bot.reply_to(message, f"Node package `{module_name}` installed locally.", parse_mode='Markdown')
            return True
        else:
            error_msg = f"Failed to install Node package `{module_name}`.\nLog:\n```\n{result.stderr or result.stdout}\n```"
            logger.error(error_msg)
            if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
            bot.reply_to(message, error_msg, parse_mode='Markdown')
            return False
    except FileNotFoundError:
         error_msg = "Error: 'npm' not found. Ensure Node.js/npm are installed and in PATH."
         logger.error(error_msg)
         bot.reply_to(message, error_msg)
         return False
    except Exception as e:
        error_msg = f"Error installing Node package `{module_name}`: {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message, error_msg)
        return False

def run_script(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt=1):
    # ✅ NEW: Check if file is approved before running
    file_status = get_file_status(script_owner_id, file_name)
    if file_status['status'] != FILE_STATUS_APPROVED:
        bot.reply_to(message_obj_for_reply,
                    f"❌ File `{file_name}` is not approved yet!\n"
                    f"📋 Status: **{file_status['status'].upper()}**\n"
                    f"⏳ Please wait for admin approval.",
                    parse_mode='Markdown')
        return
    
    max_attempts = 2
    if attempt > max_attempts:
        bot.reply_to(message_obj_for_reply, f"Failed to run '{file_name}' after {max_attempts} attempts. Check logs.")
        return

    script_key = f"{script_owner_id}_{file_name}"
    logger.info(f"Attempt {attempt} to run Python script: {script_path} (Key: {script_key}) for user {script_owner_id}")

    try:
        if not os.path.exists(script_path):
             bot.reply_to(message_obj_for_reply, f"Error: Script '{file_name}' not found at '{script_path}'!")
             logger.error(f"Script not found: {script_path} for user {script_owner_id}")
             if script_owner_id in user_files:
                 user_files[script_owner_id] = [f for f in user_files.get(script_owner_id, []) if f[0] != file_name]
             remove_user_file_db(script_owner_id, file_name)
             return

        workdir = prepare_workdir(script_owner_id, file_name, user_folder)
        bot_env = build_bot_env(script_owner_id, file_name)
        if attempt == 1:
            check_command = build_py_command(script_owner_id, file_name, script_path)
            logger.info(f"Running Python pre-check: {' '.join(check_command)}")
            check_proc = None
            try:
                check_proc = subprocess.Popen(check_command, cwd=workdir, env=bot_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
                stdout, stderr = check_proc.communicate(timeout=5)
                return_code = check_proc.returncode
                logger.info(f"Python Pre-check early. RC: {return_code}. Stderr: {stderr[:200]}...")
                if return_code != 0 and stderr:
                    match_py = re.search(r"ModuleNotFoundError: No module named '(.+?)'", stderr)
                    if match_py:
                        module_name = match_py.group(1).strip().strip("'\"")
                        logger.info(f"Detected missing Python module: {module_name}")
                        if attempt_install_pip(module_name, message_obj_for_reply):
                            logger.info(f"Install OK for {module_name}. Retrying run_script...")
                            bot.reply_to(message_obj_for_reply, f"Install successful. Retrying '{file_name}'...")
                            time.sleep(2)
                            threading.Thread(target=run_script, args=(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt + 1)).start()
                            return
                        else:
                            bot.reply_to(message_obj_for_reply, f"Install failed. Cannot run '{file_name}'.")
                            return
                    else:
                         error_summary = stderr[:500]
                         bot.reply_to(message_obj_for_reply, f"Error in script pre-check for '{file_name}':\n```\n{error_summary}\n```\nFix the script.", parse_mode='Markdown')
                         return
            except subprocess.TimeoutExpired:
                logger.info("Python Pre-check timed out (>5s), imports likely OK. Killing check process.")
                if check_proc and check_proc.poll() is None: check_proc.kill(); check_proc.communicate()
                logger.info("Python Check process killed. Proceeding to long run.")
            except FileNotFoundError:
                 logger.error(f"Python interpreter not found: {sys.executable}")
                 bot.reply_to(message_obj_for_reply, f"Error: Python interpreter '{sys.executable}' not found.")
                 return
            except Exception as e:
                 logger.error(f"Error in Python pre-check for {script_key}: {e}", exc_info=True)
                 bot.reply_to(message_obj_for_reply, f"Unexpected error in script pre-check for '{file_name}': {e}")
                 return
            finally:
                 if check_proc and check_proc.poll() is None:
                     logger.warning(f"Python Check process {check_proc.pid} still running. Killing.")
                     check_proc.kill(); check_proc.communicate()

        logger.info(f"Starting long-running Python process for {script_key}")
        log_file_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        log_file = None; process = None
        try: log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        except Exception as e:
             logger.error(f"Failed to open log file '{log_file_path}' for {script_key}: {e}", exc_info=True)
             bot.reply_to(message_obj_for_reply, f"Failed to open log file '{log_file_path}': {e}")
             return
        try:
            startupinfo = None; creationflags = 0
            if os.name == 'nt':
                 startupinfo = subprocess.STARTUPINFO(); startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                 startupinfo.wShowWindow = subprocess.SW_HIDE
            process = subprocess.Popen(
                build_py_command(script_owner_id, file_name, script_path), cwd=workdir, env=bot_env, stdout=log_file, stderr=log_file,
                stdin=subprocess.PIPE, startupinfo=startupinfo, creationflags=creationflags,
                encoding='utf-8', errors='ignore'
            )
            logger.info(f"Started Python process {process.pid} for {script_key}")
            bot_scripts[script_key] = {
                'process': process, 'log_file': log_file, 'file_name': file_name,
                'chat_id': message_obj_for_reply.chat.id,
                'script_owner_id': script_owner_id,
                'start_time': datetime.now(), 'user_folder': user_folder, 'type': 'py', 'script_key': script_key
            }
            bot.reply_to(message_obj_for_reply, f"Python script '{file_name}' started! (PID: {process.pid}) (For User: {script_owner_id})")
        except FileNotFoundError:
             logger.error(f"Python interpreter {sys.executable} not found for long run {script_key}")
             bot.reply_to(message_obj_for_reply, f"Error: Python interpreter '{sys.executable}' not found.")
             if log_file and not log_file.closed: log_file.close()
             if script_key in bot_scripts: del bot_scripts[script_key]
        except Exception as e:
            if log_file and not log_file.closed: log_file.close()
            error_msg = f"Error starting Python script '{file_name}': {str(e)}"
            logger.error(error_msg, exc_info=True)
            bot.reply_to(message_obj_for_reply, error_msg)
            if process and process.poll() is None:
                 logger.warning(f"Killing potentially started Python process {process.pid} for {script_key}")
                 kill_process_tree({'process': process, 'log_file': log_file, 'script_key': script_key})
            if script_key in bot_scripts: del bot_scripts[script_key]
    except Exception as e:
        error_msg = f"Unexpected error running Python script '{file_name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message_obj_for_reply, error_msg)
        if script_key in bot_scripts:
             logger.warning(f"Cleaning up {script_key} due to error in run_script.")
             kill_process_tree(bot_scripts[script_key])
             del bot_scripts[script_key]

def run_js_script(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt=1):
    # ✅ NEW: Check if file is approved before running
    file_status = get_file_status(script_owner_id, file_name)
    if file_status['status'] != FILE_STATUS_APPROVED:
        bot.reply_to(message_obj_for_reply,
                    f"❌ File `{file_name}` is not approved yet!\n"
                    f"📋 Status: **{file_status['status'].upper()}**\n"
                    f"⏳ Please wait for admin approval.",
                    parse_mode='Markdown')
        return
    
    max_attempts = 2
    if attempt > max_attempts:
        bot.reply_to(message_obj_for_reply, f"Failed to run '{file_name}' after {max_attempts} attempts. Check logs.")
        return

    script_key = f"{script_owner_id}_{file_name}"
    logger.info(f"Attempt {attempt} to run JS script: {script_path} (Key: {script_key}) for user {script_owner_id}")

    try:
        if not os.path.exists(script_path):
             bot.reply_to(message_obj_for_reply, f"Error: Script '{file_name}' not found at '{script_path}'!")
             logger.error(f"JS Script not found: {script_path} for user {script_owner_id}")
             if script_owner_id in user_files:
                 user_files[script_owner_id] = [f for f in user_files.get(script_owner_id, []) if f[0] != file_name]
             remove_user_file_db(script_owner_id, file_name)
             return

        workdir = prepare_workdir(script_owner_id, file_name, user_folder)
        bot_env = build_bot_env(script_owner_id, file_name)
        if attempt == 1:
            check_command = ['node', script_path]
            logger.info(f"Running JS pre-check: {' '.join(check_command)}")
            check_proc = None
            try:
                check_proc = subprocess.Popen(check_command, cwd=workdir, env=bot_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
                stdout, stderr = check_proc.communicate(timeout=5)
                return_code = check_proc.returncode
                logger.info(f"JS Pre-check early. RC: {return_code}. Stderr: {stderr[:200]}...")
                if return_code != 0 and stderr:
                    match_js = re.search(r"Cannot find module '(.+?)'", stderr)
                    if match_js:
                        module_name = match_js.group(1).strip().strip("'\"")
                        if not module_name.startswith('.') and not module_name.startswith('/'):
                             logger.info(f"Detected missing Node module: {module_name}")
                             if attempt_install_npm(module_name, user_folder, message_obj_for_reply):
                                 logger.info(f"NPM Install OK for {module_name}. Retrying run_js_script...")
                                 bot.reply_to(message_obj_for_reply, f"NPM Install successful. Retrying '{file_name}'...")
                                 time.sleep(2)
                                 threading.Thread(target=run_js_script, args=(script_path, script_owner_id, user_folder, file_name, message_obj_for_reply, attempt + 1)).start()
                                 return
                             else:
                                 bot.reply_to(message_obj_for_reply, f"NPM Install failed. Cannot run '{file_name}'.")
                                 return
                        else: logger.info(f"Skipping npm install for relative/core: {module_name}")
                    error_summary = stderr[:500]
                    bot.reply_to(message_obj_for_reply, f"Error in JS script pre-check for '{file_name}':\n```\n{error_summary}\n```\nFix script or install manually.", parse_mode='Markdown')
                    return
            except subprocess.TimeoutExpired:
                logger.info("JS Pre-check timed out (>5s), imports likely OK. Killing check process.")
                if check_proc and check_proc.poll() is None: check_proc.kill(); check_proc.communicate()
                logger.info("JS Check process killed. Proceeding to long run.")
            except FileNotFoundError:
                 error_msg = "Error: 'node' not found. Ensure Node.js is installed for JS files."
                 logger.error(error_msg)
                 bot.reply_to(message_obj_for_reply, error_msg)
                 return
            except Exception as e:
                 logger.error(f"Error in JS pre-check for {script_key}: {e}", exc_info=True)
                 bot.reply_to(message_obj_for_reply, f"Unexpected error in JS pre-check for '{file_name}': {e}")
                 return
            finally:
                 if check_proc and check_proc.poll() is None:
                     logger.warning(f"JS Check process {check_proc.pid} still running. Killing.")
                     check_proc.kill(); check_proc.communicate()

        logger.info(f"Starting long-running JS process for {script_key}")
        log_file_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        log_file = None; process = None
        try: log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        except Exception as e:
            logger.error(f"Failed to open log file '{log_file_path}' for JS script {script_key}: {e}", exc_info=True)
            bot.reply_to(message_obj_for_reply, f"Failed to open log file '{log_file_path}': {e}")
            return
        try:
            startupinfo = None; creationflags = 0
            if os.name == 'nt':
                 startupinfo = subprocess.STARTUPINFO(); startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                 startupinfo.wShowWindow = subprocess.SW_HIDE
            process = subprocess.Popen(
                ['node', script_path], cwd=workdir, env=bot_env, stdout=log_file, stderr=log_file,
                stdin=subprocess.PIPE, startupinfo=startupinfo, creationflags=creationflags,
                encoding='utf-8', errors='ignore'
            )
            logger.info(f"Started JS process {process.pid} for {script_key}")
            bot_scripts[script_key] = {
                'process': process, 'log_file': log_file, 'file_name': file_name,
                'chat_id': message_obj_for_reply.chat.id,
                'script_owner_id': script_owner_id,
                'start_time': datetime.now(), 'user_folder': user_folder, 'type': 'js', 'script_key': script_key
            }
            bot.reply_to(message_obj_for_reply, f"JS script '{file_name}' started! (PID: {process.pid}) (For User: {script_owner_id})")
        except FileNotFoundError:
             error_msg = "Error: 'node' not found for long run. Ensure Node.js is installed."
             logger.error(error_msg)
             if log_file and not log_file.closed: log_file.close()
             bot.reply_to(message_obj_for_reply, error_msg)
             if script_key in bot_scripts: del bot_scripts[script_key]
        except Exception as e:
            if log_file and not log_file.closed: log_file.close()
            error_msg = f"Error starting JS script '{file_name}': {str(e)}"
            logger.error(error_msg, exc_info=True)
            bot.reply_to(message_obj_for_reply, error_msg)
            if process and process.poll() is None:
                 logger.warning(f"Killing potentially started JS process {process.pid} for {script_key}")
                 kill_process_tree({'process': process, 'log_file': log_file, 'script_key': script_key})
            if script_key in bot_scripts: del bot_scripts[script_key]
    except Exception as e:
        error_msg = f"Unexpected error running JS script '{file_name}': {str(e)}"
        logger.error(error_msg, exc_info=True)
        bot.reply_to(message_obj_for_reply, error_msg)
        if script_key in bot_scripts:
             logger.warning(f"Cleaning up {script_key} due to error in run_js_script.")
             kill_process_tree(bot_scripts[script_key])
             del bot_scripts[script_key]

DB_LOCK = threading.Lock()

def save_user_file(user_id, file_name, file_type='py'):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR REPLACE INTO user_files (user_id, file_name, file_type) VALUES (?, ?, ?)',
                      (user_id, file_name, file_type))
            conn.commit()
            if user_id not in user_files: user_files[user_id] = []
            user_files[user_id] = [(fn, ft) for fn, ft in user_files[user_id] if fn != file_name]
            user_files[user_id].append((file_name, file_type))
            logger.info(f"Saved file '{file_name}' ({file_type}) for user {user_id}")
        except sqlite3.Error as e: logger.error(f"SQLite error saving file for user {user_id}, {file_name}: {e}")
        except Exception as e: logger.error(f"Unexpected error saving file for {user_id}, {file_name}: {e}", exc_info=True)
        finally: conn.close()

def remove_user_file_db(user_id, file_name):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('DELETE FROM user_files WHERE user_id = ? AND file_name = ?', (user_id, file_name))
            conn.commit()
            if user_id in user_files:
                user_files[user_id] = [f for f in user_files[user_id] if f[0] != file_name]
                if not user_files[user_id]: del user_files[user_id]
            logger.info(f"Removed file '{file_name}' for user {user_id} from DB")
        except sqlite3.Error as e: logger.error(f"SQLite error removing file for {user_id}, {file_name}: {e}")
        except Exception as e: logger.error(f"Unexpected error removing file for {user_id}, {file_name}: {e}", exc_info=True)
        finally: conn.close()

def add_active_user(user_id):
    active_users.add(user_id)
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR IGNORE INTO active_users (user_id) VALUES (?)', (user_id,))
            conn.commit()
            logger.info(f"Added/Confirmed active user {user_id} in DB")
        except sqlite3.Error as e: logger.error(f"SQLite error adding active user {user_id}: {e}")
        except Exception as e: logger.error(f"Unexpected error adding active user {user_id}: {e}", exc_info=True)
        finally: conn.close()

def save_subscription(user_id, expiry):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            expiry_str = expiry.isoformat()
            c.execute('INSERT OR REPLACE INTO subscriptions (user_id, expiry) VALUES (?, ?)', (user_id, expiry_str))
            conn.commit()
            user_subscriptions[user_id] = {'expiry': expiry}
            logger.info(f"Saved subscription for {user_id}, expiry {expiry_str}")
        except sqlite3.Error as e: logger.error(f"SQLite error saving subscription for {user_id}: {e}")
        except Exception as e: logger.error(f"Unexpected error saving subscription for {user_id}: {e}", exc_info=True)
        finally: conn.close()

def remove_subscription_db(user_id):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('DELETE FROM subscriptions WHERE user_id = ?', (user_id,))
            conn.commit()
            if user_id in user_subscriptions: del user_subscriptions[user_id]
            logger.info(f"Removed subscription for {user_id} from DB")
        except sqlite3.Error as e: logger.error(f"SQLite error removing subscription for {user_id}: {e}")
        except Exception as e: logger.error(f"Unexpected error removing subscription for {user_id}: {e}", exc_info=True)
        finally: conn.close()

def add_admin_db(admin_id):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        try:
            c.execute('INSERT OR IGNORE INTO admins (user_id) VALUES (?)', (admin_id,))
            conn.commit()
            admin_ids.add(admin_id)
            logger.info(f"Added admin {admin_id} to DB")
        except sqlite3.Error as e: logger.error(f"SQLite error adding admin {admin_id}: {e}")
        except Exception as e: logger.error(f"Unexpected error adding admin {admin_id}: {e}", exc_info=True)
        finally: conn.close()

def remove_admin_db(admin_id):
    if admin_id == OWNER_ID:
        logger.warning("Attempted to remove OWNER_ID from admins.")
        return False
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        c = conn.cursor()
        removed = False
        try:
            c.execute('SELECT 1 FROM admins WHERE user_id = ?', (admin_id,))
            if c.fetchone():
                c.execute('DELETE FROM admins WHERE user_id = ?', (admin_id,))
                conn.commit()
                removed = c.rowcount > 0
                if removed: admin_ids.discard(admin_id); logger.info(f"Removed admin {admin_id} from DB")
                else: logger.warning(f"Admin {admin_id} found but delete affected 0 rows.")
            else:
                logger.warning(f"Admin {admin_id} not found in DB.")
                admin_ids.discard(admin_id)
            return removed
        except sqlite3.Error as e: logger.error(f"SQLite error removing admin {admin_id}: {e}"); return False
        except Exception as e: logger.error(f"Unexpected error removing admin {admin_id}: {e}", exc_info=True); return False
        finally: conn.close()

def create_main_menu_inline(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton('📢 Updates Channel', url=UPDATE_CHANNEL),
        types.InlineKeyboardButton('📤 Upload File', callback_data='upload'),
        types.InlineKeyboardButton('📂 Check Files', callback_data='check_files'),
        types.InlineKeyboardButton('⚡ Bot Speed', callback_data='speed'),
        types.InlineKeyboardButton('📊 Statistics', callback_data='stats'),
        types.InlineKeyboardButton('📞 Contact Owner', url=f'https://t.me/{YOUR_USERNAME.replace("@", "")}'),
        types.InlineKeyboardButton('🤖 MPX AI', callback_data='mpx_ai')
    ]

    if user_id in admin_ids:
        # ✅ NEW: Add pending files count for admins
        pending_count = get_pending_files_count()
        pending_text = f"📋 Pending Files ({pending_count})" if pending_count > 0 else "📋 Pending Files"
        
        admin_buttons = [
            types.InlineKeyboardButton(pending_text, callback_data='view_pending'),
            types.InlineKeyboardButton('💳 Subscriptions', callback_data='subscription'),
            types.InlineKeyboardButton('📢 Broadcast', callback_data='broadcast'),
            types.InlineKeyboardButton('🔒 Lock Bot' if not bot_locked else '🔓 Unlock Bot',
                                     callback_data='lock_bot' if not bot_locked else 'unlock_bot'),
            types.InlineKeyboardButton('👑 Admin Panel', callback_data='admin_panel'),
            types.InlineKeyboardButton('🟢 Run All User Scripts', callback_data='run_all_scripts')
        ]
        markup.add(buttons[0])
        markup.add(buttons[1], buttons[2])
        markup.add(buttons[3], admin_buttons[0])  # Pending files button
        markup.add(buttons[4], admin_buttons[1])
        markup.add(admin_buttons[2], admin_buttons[4])
        markup.add(admin_buttons[3])
        markup.add(buttons[5], buttons[6])
    else:
        markup.add(buttons[0])
        markup.add(buttons[1], buttons[2])
        markup.add(buttons[3])
        markup.add(buttons[4])
        markup.add(buttons[5], buttons[6])

    markup.add(types.InlineKeyboardButton('⏱ Uptime', callback_data='uptime'))
    markup.add(types.InlineKeyboardButton('🗄 Database', callback_data='dbm_h'))
    if user_id in admin_ids:
        markup.row(types.InlineKeyboardButton('🔐 Mode: Private' if bot_private_mode else '🌐 Mode: Public',
                                              callback_data='acc_toggle'),
                   types.InlineKeyboardButton('👥 Access', callback_data='acc_panel'))
    return markup

def create_reply_keyboard_main_menu(user_id):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    layout_to_use = ADMIN_COMMAND_BUTTONS_LAYOUT_USER_SPEC if user_id in admin_ids else COMMAND_BUTTONS_LAYOUT_USER_SPEC
    for row_buttons_text in layout_to_use:
        markup.add(*[types.KeyboardButton(text) for text in row_buttons_text])
    return markup

def create_control_buttons(script_owner_id, file_name, is_running=True):
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # ✅ NEW: Show approval status
    file_status = get_file_status(script_owner_id, file_name)
    status_text = "✅ Approved" if file_status['status'] == FILE_STATUS_APPROVED else \
                 "⏳ Pending" if file_status['status'] == FILE_STATUS_PENDING else \
                 "❌ Rejected"
    
    if is_running:
        markup.row(
            types.InlineKeyboardButton("🔴 Stop", callback_data=f'stop_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("🔄 Restart", callback_data=f'restart_{script_owner_id}_{file_name}')
        )
        markup.row(
            types.InlineKeyboardButton("🗑️ Delete", callback_data=f'delete_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("📜 Logs", callback_data=f'logs_{script_owner_id}_{file_name}')
        )
    else:
        markup.row(
            types.InlineKeyboardButton("🟢 Start", callback_data=f'start_{script_owner_id}_{file_name}'),
            types.InlineKeyboardButton("🗑️ Delete", callback_data=f'delete_{script_owner_id}_{file_name}')
        )
        markup.row(
            types.InlineKeyboardButton("📜 View Logs", callback_data=f'logs_{script_owner_id}_{file_name}')
        )
    
    markup.row(
        types.InlineKeyboardButton("🔑 Token", callback_data=f'tok_m_{script_owner_id}_{file_name}'),
        types.InlineKeyboardButton("🗄 Database", callback_data=f'dbm_b_{script_owner_id}_{file_name}')
    )
    # ✅ NEW: Add approval status info
    markup.add(types.InlineKeyboardButton(f"Status: {status_text}", callback_data=f'status_{script_owner_id}_{file_name}'))
    markup.add(types.InlineKeyboardButton("🔙 Back to Files", callback_data='check_files'))
    return markup

def create_admin_panel():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('➕ Add Admin', callback_data='add_admin'),
        types.InlineKeyboardButton('➖ Remove Admin', callback_data='remove_admin')
    )
    markup.row(
        types.InlineKeyboardButton('📋 List Admins', callback_data='list_admins'),
        types.InlineKeyboardButton('📋 Pending Files', callback_data='view_pending')
    )
    markup.row(types.InlineKeyboardButton('🔙 Back to Main', callback_data='back_to_main'))
    return markup

def create_subscription_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(
        types.InlineKeyboardButton('➕ Add Subscription', callback_data='add_subscription'),
        types.InlineKeyboardButton('➖ Remove Subscription', callback_data='remove_subscription')
    )
    markup.row(types.InlineKeyboardButton('🔍 Check Subscription', callback_data='check_subscription'))
    markup.row(types.InlineKeyboardButton('🔙 Back to Main', callback_data='back_to_main'))
    return markup

# ✅ NEW: Create pending files list
def create_pending_files_list():
    markup = types.InlineKeyboardMarkup(row_width=1)
    pending_files = get_all_pending_files()
    
    if not pending_files:
        return None
    
    for user_id, file_name, file_type, uploaded_time in pending_files:
        try:
            uploaded_dt = datetime.fromisoformat(uploaded_time)
            time_ago = datetime.now() - uploaded_dt
            minutes = int(time_ago.total_seconds() / 60)
            time_text = f"{minutes}m ago" if minutes < 60 else f"{int(minutes/60)}h ago"
            
            btn_text = f"👤 {user_id} | 📁 {file_name} | ⏰ {time_text}"
            callback_data = f'review_{user_id}_{file_name}'
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback_data))
        except:
            btn_text = f"👤 {user_id} | 📁 {file_name}"
            callback_data = f'review_{user_id}_{file_name}'
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback_data))
    
    markup.add(types.InlineKeyboardButton("🔄 Refresh", callback_data='view_pending'))
    markup.add(types.InlineKeyboardButton("🔙 Back to Main", callback_data='back_to_main'))
    return markup

def handle_zip_file(downloaded_file_content, file_name_zip, message, warnings=None, auto_approved_by=None):
    user_id = message.from_user.id
    user_folder = get_user_folder(user_id)
    temp_dir = None
    try:
        temp_dir = tempfile.mkdtemp(prefix=f"user_{user_id}_zip_")
        logger.info(f"Temp dir for zip: {temp_dir}")
        zip_path = os.path.join(temp_dir, file_name_zip)
        with open(zip_path, 'wb') as new_file: new_file.write(downloaded_file_content)
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for member in zip_ref.infolist():
                member_path = os.path.abspath(os.path.join(temp_dir, member.filename))
                if not member_path.startswith(os.path.abspath(temp_dir)):
                    raise zipfile.BadZipFile(f"Zip has unsafe path: {member.filename}")
            zip_ref.extractall(temp_dir)
            logger.info(f"Extracted zip to {temp_dir}")

        extracted_items = os.listdir(temp_dir)
        py_files = [f for f in extracted_items if f.endswith('.py')]
        js_files = [f for f in extracted_items if f.endswith('.js')]
        req_file = 'requirements.txt' if 'requirements.txt' in extracted_items else None
        pkg_json = 'package.json' if 'package.json' in extracted_items else None

        if req_file:
            req_path = os.path.join(temp_dir, req_file)
            logger.info(f"requirements.txt found, installing: {req_path}")
            bot.reply_to(message, f"Installing Python deps from `{req_file}`...")
            try:
                command = [sys.executable, '-m', 'pip', 'install', '-r', req_path]
                result = subprocess.run(command, capture_output=True, text=True, check=True, encoding='utf-8', errors='ignore')
                logger.info(f"pip install from requirements.txt OK. Output:\n{result.stdout}")
                bot.reply_to(message, f"Python deps from `{req_file}` installed.")
            except subprocess.CalledProcessError as e:
                error_msg = f"Failed to install Python deps from `{req_file}`.\nLog:\n```\n{e.stderr or e.stdout}\n```"
                logger.error(error_msg)
                if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
                bot.reply_to(message, error_msg, parse_mode='Markdown'); return
            except Exception as e:
                 error_msg = f"Unexpected error installing Python deps: {e}"
                 logger.error(error_msg, exc_info=True); bot.reply_to(message, error_msg); return

        if pkg_json:
            logger.info(f"package.json found, npm install in: {temp_dir}")
            bot.reply_to(message, f"Installing Node deps from `{pkg_json}`...")
            try:
                command = ['npm', 'install']
                result = subprocess.run(command, capture_output=True, text=True, check=True, cwd=temp_dir, encoding='utf-8', errors='ignore')
                logger.info(f"npm install OK. Output:\n{result.stdout}")
                bot.reply_to(message, f"Node deps from `{pkg_json}` installed.")
            except FileNotFoundError:
                bot.reply_to(message, "'npm' not found. Cannot install Node deps."); return
            except subprocess.CalledProcessError as e:
                error_msg = f"Failed to install Node deps from `{pkg_json}`.\nLog:\n```\n{e.stderr or e.stdout}\n```"
                logger.error(error_msg)
                if len(error_msg) > 4000: error_msg = error_msg[:4000] + "\n... (Log truncated)"
                bot.reply_to(message, error_msg, parse_mode='Markdown'); return
            except Exception as e:
                 error_msg = f"Unexpected error installing Node deps: {e}"
                 logger.error(error_msg, exc_info=True); bot.reply_to(message, error_msg); return

        main_script_name = None; file_type = None
        preferred_py = ['main.py', 'bot.py', 'app.py']; preferred_js = ['index.js', 'main.js', 'bot.js', 'app.js']
        for p in preferred_py:
            if p in py_files: main_script_name = p; file_type = 'py'; break
        if not main_script_name:
             for p in preferred_js:
                 if p in js_files: main_script_name = p; file_type = 'js'; break
        if not main_script_name:
            if py_files: main_script_name = py_files[0]; file_type = 'py'
            elif js_files: main_script_name = js_files[0]; file_type = 'js'
        if not main_script_name:
            bot.reply_to(message, "No `.py` or `.js` script found in archive!"); return

        logger.info(f"Moving extracted files from {temp_dir} to {user_folder}")
        moved_count = 0
        for item_name in os.listdir(temp_dir):
            src_path = os.path.join(temp_dir, item_name)
            dest_path = os.path.join(user_folder, item_name)
            if os.path.isdir(dest_path): shutil.rmtree(dest_path)
            elif os.path.exists(dest_path): os.remove(dest_path)
            shutil.move(src_path, dest_path); moved_count +=1
        logger.info(f"Moved {moved_count} items to {user_folder}")

        save_user_file(user_id, main_script_name, file_type)
        
        if auto_approved_by:
            notify_auto_approved(message, user_id, main_script_name, file_type, auto_approved_by)
            return True
        
        # ✅ NEW: Save file approval status
        save_file_approval(user_id, main_script_name, file_type, FILE_STATUS_PENDING)
        
        # ✅ NEW: Send file for approval
        send_file_for_approval(message, user_id, main_script_name, file_type, warnings)
        
        logger.info(f"Saved main script '{main_script_name}' ({file_type}) for {user_id} from zip.")
        bot.reply_to(message, 
                    f"✅ Files extracted successfully!\n"
                    f"📁 Main script: `{main_script_name}`\n"
                    f"📋 Status: **PENDING APPROVAL**\n"
                    f"👮‍♂️ Admins have been notified.\n"
                    f"You'll receive a notification when approved.",
                    parse_mode='Markdown')
        return True

    except zipfile.BadZipFile as e:
        logger.error(f"Bad zip file from {user_id}: {e}")
        bot.reply_to(message, f"Error: Invalid/corrupted ZIP. {e}")
    except Exception as e:
        logger.error(f"Error processing zip for {user_id}: {e}", exc_info=True)
        bot.reply_to(message, f"Error processing zip: {str(e)}")
    finally:
        if temp_dir and os.path.exists(temp_dir):
            try: shutil.rmtree(temp_dir); logger.info(f"Cleaned temp dir: {temp_dir}")
            except Exception as e: logger.error(f"Failed to clean temp dir {temp_dir}: {e}", exc_info=True)

def handle_js_file(file_path, script_owner_id, user_folder, file_name, message, warnings=None, auto_approved_by=None):
    try:
        save_user_file(script_owner_id, file_name, 'js')
        
        if auto_approved_by:
            notify_auto_approved(message, script_owner_id, file_name, 'js', auto_approved_by)
            return True
        
        # ✅ NEW: Save file approval status
        save_file_approval(script_owner_id, file_name, 'js', FILE_STATUS_PENDING)
        
        # ✅ NEW: Send file for approval
        send_file_for_approval(message, script_owner_id, file_name, 'js', warnings)
        
        bot.reply_to(message,
                    f"✅ JS file `{file_name}` uploaded successfully!\n"
                    f"📋 Status: **PENDING APPROVAL**\n"
                    f"👮‍♂️ Admins have been notified.\n"
                    f"You'll receive a notification when approved.",
                    parse_mode='Markdown')
                    
    except Exception as e:
        logger.error(f"Error processing JS file {file_name} for {script_owner_id}: {e}", exc_info=True)
        bot.reply_to(message, f"Error processing JS file: {str(e)}")

def handle_py_file(file_path, script_owner_id, user_folder, file_name, message, warnings=None, auto_approved_by=None):
    try:
        save_user_file(script_owner_id, file_name, 'py')
        
        if auto_approved_by:
            notify_auto_approved(message, script_owner_id, file_name, 'py', auto_approved_by)
            return True
        
        # ✅ NEW: Save file approval status
        save_file_approval(script_owner_id, file_name, 'py', FILE_STATUS_PENDING)
        
        # ✅ NEW: Send file for approval
        send_file_for_approval(message, script_owner_id, file_name, 'py', warnings)
        
        bot.reply_to(message,
                    f"✅ Python file `{file_name}` uploaded successfully!\n"
                    f"📋 Status: **PENDING APPROVAL**\n"
                    f"👮‍♂️ Admins have been notified.\n"
                    f"You'll receive a notification when approved.",
                    parse_mode='Markdown')
                    
    except Exception as e:
        logger.error(f"Error processing Python file {file_name} for {script_owner_id}: {e}", exc_info=True)
        bot.reply_to(message, f"Error processing Python file: {str(e)}")

def _logic_send_welcome(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    user_name = message.from_user.first_name
    user_username = message.from_user.username

    logger.info(f"Welcome request from user_id: {user_id}, username: @{user_username}")

    if bot_locked and user_id not in admin_ids:
        bot.send_message(chat_id, "Bot locked by admin. Try later.")
        return

    user_bio = "Could not fetch bio"; photo_file_id = None
    try: user_bio = bot.get_chat(user_id).bio or "No bio"
    except Exception: pass
    try:
        user_profile_photos = bot.get_user_profile_photos(user_id, limit=1)
        if user_profile_photos.photos: photo_file_id = user_profile_photos.photos[0][-1].file_id
    except Exception: pass

    if user_id not in active_users:
        add_active_user(user_id)
        try:
            owner_notification = (f"New user!\nName: {user_name}\nUser: @{user_username or 'N/A'}\n"
                                  f"ID: `{user_id}`\nBio: {user_bio}")
            bot.send_message(OWNER_ID, owner_notification, parse_mode='Markdown')
            if photo_file_id: bot.send_photo(OWNER_ID, photo_file_id, caption=f"Pic of new user {user_id}")
        except Exception as e: logger.error(f"Failed to notify owner about new user {user_id}: {e}")

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
    expiry_info = ""
    if user_id == OWNER_ID: user_status = "Owner"
    elif user_id in admin_ids: user_status = "Admin"
    elif user_id in user_subscriptions:
        expiry_date = user_subscriptions[user_id].get('expiry')
        if expiry_date and expiry_date > datetime.now():
            user_status = "Premium"; days_left = (expiry_date - datetime.now()).days
            expiry_info = f"\nSubscription expires in: {days_left} days"
        else: user_status = "Free User (Expired Sub)"; remove_subscription_db(user_id)
    else: user_status = "Free User"

    welcome_msg_text = (f"Welcome, {user_name}!\n\nYour User ID: `{user_id}`\n"
                        f"Username: `@{user_username or 'Not set'}`\n"
                        f"Your Status: {user_status}{expiry_info}\n"
                        f"Files Uploaded: {current_files} / {limit_str}\n\n"
                        f"✅ **IMPORTANT:** All files require admin approval.\n"
                        f"📋 Files will be reviewed before running.\n\n"
                        f"Host & run Python (`.py`) or JS (`.js`) scripts.\n"
                        f"Upload single scripts or `.zip` archives.\n\n"
                        f"Use buttons or type commands.")
    main_reply_markup = create_reply_keyboard_main_menu(user_id)
    try:
        if photo_file_id: bot.send_photo(chat_id, photo_file_id)
        bot.send_message(chat_id, welcome_msg_text, reply_markup=main_reply_markup, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Error sending welcome to {user_id}: {e}", exc_info=True)
        try: bot.send_message(chat_id, welcome_msg_text, reply_markup=main_reply_markup, parse_mode='Markdown')
        except Exception as fallback_e: logger.error(f"Fallback send_message failed for {user_id}: {fallback_e}")

def _logic_updates_channel(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton('📢 Updates Channel', url=UPDATE_CHANNEL))
    bot.reply_to(message, "Visit our Updates Channel:", reply_markup=markup)

def _logic_upload_file(message):
    user_id = message.from_user.id
    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "Bot locked by admin, cannot accept files.")
        return

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
        bot.reply_to(message, f"File limit ({current_files}/{limit_str}) reached. Delete files first.")
        return
    bot.reply_to(message, 
                "Send your Python (`.py`), JS (`.js`), or ZIP (`.zip`) file.\n\n"
                "⚠️ **Note:** All files require admin approval before running.")

def _logic_check_files(message):
    user_id = message.from_user.id
    user_files_list = user_files.get(user_id, [])
    if not user_files_list:
        bot.reply_to(message, "Your files:\n\n(No files uploaded yet)")
        return
    
    response = "📁 **Your Files:**\n\n"
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    for file_name, file_type in sorted(user_files_list):
        is_running = is_bot_running(user_id, file_name)
        file_status = get_file_status(user_id, file_name)
        
        status_icon = "🟢" if is_running else "⚪"
        approval_icon = "✅" if file_status['status'] == FILE_STATUS_APPROVED else \
                       "⏳" if file_status['status'] == FILE_STATUS_PENDING else "❌"
        
        btn_text = f"{approval_icon} {file_name} ({file_type}) - {'Running' if is_running else 'Stopped'}"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f'file_{user_id}_{file_name}'))
        
        # Add to response text
        approval_text = "Approved" if file_status['status'] == FILE_STATUS_APPROVED else \
                       "Pending" if file_status['status'] == FILE_STATUS_PENDING else "Rejected"
        response += f"{approval_icon} `{file_name}` - {approval_text}\n"
    
    bot.reply_to(message, response, reply_markup=markup, parse_mode='Markdown')

# ✅ NEW: Show pending files for admin
def _logic_view_pending(message, user_id=None):
    user_id = user_id or message.from_user.id
    if user_id not in admin_ids:
        bot.reply_to(message, "Admin permissions required.")
        return
    
    pending_files = get_all_pending_files()
    if not pending_files:
        bot.reply_to(message, "✅ No pending files for approval.")
        return
    
    response = "📋 **Pending Files for Approval:**\n\n"
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    for idx, (user_id_file, file_name, file_type, uploaded_time) in enumerate(pending_files[:20], 1):  # Limit to 20
        try:
            uploaded_dt = datetime.fromisoformat(uploaded_time)
            time_ago = datetime.now() - uploaded_dt
            minutes = int(time_ago.total_seconds() / 60)
            time_text = f"{minutes}m ago" if minutes < 60 else f"{int(minutes/60)}h ago"
            
            btn_text = f"{idx}. 👤 {user_id_file} | 📁 {file_name} | ⏰ {time_text}"
            response += f"{idx}. `{file_name}` (User: {user_id_file}, Type: {file_type}) - {time_text}\n"
        except:
            btn_text = f"{idx}. 👤 {user_id_file} | 📁 {file_name}"
            response += f"{idx}. `{file_name}` (User: {user_id_file}, Type: {file_type})\n"
        
        callback_data = f'review_{user_id_file}_{file_name}'
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=callback_data))
    
    if len(pending_files) > 20:
        response += f"\n... and {len(pending_files) - 20} more files."
    
    markup.add(types.InlineKeyboardButton("🔄 Refresh", callback_data='view_pending'))
    markup.add(types.InlineKeyboardButton("🔙 Back to Main", callback_data='back_to_main'))
    
    bot.reply_to(message, response, reply_markup=markup, parse_mode='Markdown')

def _logic_bot_speed(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    start_time_ping = time.time()
    wait_msg = bot.reply_to(message, "Testing speed...")
    try:
        bot.send_chat_action(chat_id, 'typing')
        response_time = round((time.time() - start_time_ping) * 1000, 2)
        status = "Unlocked" if not bot_locked else "Locked"
        if user_id == OWNER_ID: user_level = "Owner"
        elif user_id in admin_ids: user_level = "Admin"
        elif user_id in user_subscriptions and user_subscriptions[user_id].get('expiry', datetime.min) > datetime.now(): user_level = "Premium"
        else: user_level = "Free User"
        
        # ✅ NEW: Add pending files count for admins
        speed_msg = (f"Bot Speed & Status:\n\nAPI Response Time: {response_time} ms\n"
                     f"Bot Status: {status}\n"
                     f"Your Level: {user_level}")
        
        if user_id in admin_ids:
            pending_count = get_pending_files_count()
            speed_msg += f"\n📋 Pending Files: {pending_count}"
            
        bot.edit_message_text(speed_msg, chat_id, wait_msg.message_id)
    except Exception as e:
        logger.error(f"Error during speed test (cmd): {e}", exc_info=True)
        bot.edit_message_text("Error during speed test.", chat_id, wait_msg.message_id)

def _logic_contact_owner(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton('📞 Contact Owner', url=f'https://t.me/{YOUR_USERNAME.replace("@", "")}'))
    bot.reply_to(message, "Click to contact Owner:", reply_markup=markup)

def _logic_uptime(message):
    uptime_str = get_uptime()
    bot.reply_to(message, f"Bot Uptime: `{uptime_str}`", parse_mode='Markdown')

def _logic_subscriptions_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "Admin permissions required.")
        return
    bot.reply_to(message, "Subscription Management\nUse inline buttons from /start or admin command menu.", reply_markup=create_subscription_menu())

def _logic_statistics(message, user_id=None):
    user_id = user_id or message.from_user.id
    total_users = len(active_users)
    total_files_records = sum(len(files) for files in user_files.values())

    running_bots_count = 0
    user_running_bots = 0

    for script_key_iter, script_info_iter in list(bot_scripts.items()):
        s_owner_id, _ = script_key_iter.split('_', 1)
        if is_bot_running(int(s_owner_id), script_info_iter['file_name']):
            running_bots_count += 1
            if int(s_owner_id) == user_id:
                user_running_bots +=1

    stats_msg_base = (f"Bot Statistics:\n\n"
                      f"Total Users: {total_users}\n"
                      f"Total File Records: {total_files_records}\n"
                      f"Total Active Bots: {running_bots_count}\n")

    if user_id in admin_ids:
        # ✅ NEW: Add approval stats
        pending_count = get_pending_files_count()
        approved_count = sum(1 for uid in user_files for fn, _ in user_files[uid] 
                           if get_file_status(uid, fn)['status'] == FILE_STATUS_APPROVED)
        
        stats_msg_admin = (f"Bot Status: {'Locked' if bot_locked else 'Unlocked'}\n"
                           f"Your Running Bots: {user_running_bots}\n"
                           f"📊 **Approval Stats:**\n"
                           f"   ✅ Approved Files: {approved_count}\n"
                           f"   ⏳ Pending Files: {pending_count}")
        stats_msg = stats_msg_base + stats_msg_admin
    else:
        stats_msg = stats_msg_base + f"Your Running Bots: {user_running_bots}"

    bot.reply_to(message, stats_msg)

def _logic_broadcast_init(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "Admin permissions required.")
        return
    msg = bot.reply_to(message, "Send message to broadcast to all active users.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_broadcast_message)

def _logic_toggle_lock_bot(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "Admin permissions required.")
        return
    global bot_locked
    bot_locked = not bot_locked
    status = "locked" if bot_locked else "unlocked"
    logger.warning(f"Bot {status} by Admin {message.from_user.id} via command/button.")
    bot.reply_to(message, f"Bot has been {status}.")

def _logic_admin_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "Admin permissions required.")
        return
    bot.reply_to(message, "Admin Panel\nManage admins. Use inline buttons from /start or admin menu.",
                 reply_markup=create_admin_panel())

def _logic_run_all_scripts(message_or_call):
    if isinstance(message_or_call, telebot.types.Message):
        admin_user_id = message_or_call.from_user.id
        admin_chat_id = message_or_call.chat.id
        reply_func = lambda text, **kwargs: bot.reply_to(message_or_call, text, **kwargs)
        admin_message_obj_for_script_runner = message_or_call
    elif isinstance(message_or_call, telebot.types.CallbackQuery):
        admin_user_id = message_or_call.from_user.id
        admin_chat_id = message_or_call.message.chat.id
        bot.answer_callback_query(message_or_call.id)
        reply_func = lambda text, **kwargs: bot.send_message(admin_chat_id, text, **kwargs)
        admin_message_obj_for_script_runner = message_or_call.message
    else:
        logger.error("Invalid argument for _logic_run_all_scripts")
        return

    if admin_user_id not in admin_ids:
        reply_func("Admin permissions required.")
        return

    reply_func("Starting process to run all user scripts. This may take a while...")
    logger.info(f"Admin {admin_user_id} initiated 'run all scripts' from chat {admin_chat_id}.")

    started_count = 0; attempted_users = 0; skipped_files = 0; error_files_details = []

    all_user_files_snapshot = dict(user_files)

    for target_user_id, files_for_user in all_user_files_snapshot.items():
        if not files_for_user: continue
        attempted_users += 1
        logger.info(f"Processing scripts for user {target_user_id}...")
        user_folder = get_user_folder(target_user_id)

        for file_name, file_type in files_for_user:
            # ✅ NEW: Check if file is approved
            file_status = get_file_status(target_user_id, file_name)
            if file_status['status'] != FILE_STATUS_APPROVED:
                logger.info(f"Skipping '{file_name}' for user {target_user_id} - Status: {file_status['status']}")
                error_files_details.append(f"`{file_name}` (User {target_user_id}) - Not approved ({file_status['status']})")
                skipped_files += 1
                continue
                
            if not is_bot_running(target_user_id, file_name):
                file_path = os.path.join(user_folder, file_name)
                if os.path.exists(file_path):
                    logger.info(f"Admin {admin_user_id} attempting to start '{file_name}' ({file_type}) for user {target_user_id}.")
                    try:
                        if file_type == 'py':
                            threading.Thread(target=run_script, args=(file_path, target_user_id, user_folder, file_name, admin_message_obj_for_script_runner)).start()
                            started_count += 1
                        elif file_type == 'js':
                            threading.Thread(target=run_js_script, args=(file_path, target_user_id, user_folder, file_name, admin_message_obj_for_script_runner)).start()
                            started_count += 1
                        else:
                            logger.warning(f"Unknown file type '{file_type}' for {file_name} (user {target_user_id}). Skipping.")
                            error_files_details.append(f"`{file_name}` (User {target_user_id}) - Unknown type")
                            skipped_files += 1
                        time.sleep(0.7)
                    except Exception as e:
                        logger.error(f"Error queueing start for '{file_name}' (user {target_user_id}): {e}")
                        error_files_details.append(f"`{file_name}` (User {target_user_id}) - Start error")
                        skipped_files += 1
                else:
                    logger.warning(f"File '{file_name}' for user {target_user_id} not found at '{file_path}'. Skipping.")
                    error_files_details.append(f"`{file_name}` (User {target_user_id}) - File not found")
                    skipped_files += 1

    summary_msg = (f"All Users' Scripts - Processing Complete:\n\n"
                   f"Attempted to start: {started_count} scripts.\n"
                   f"Users processed: {attempted_users}.\n")
    if skipped_files > 0:
        summary_msg += f"Skipped/Error files: {skipped_files}\n"
        if error_files_details:
             summary_msg += "Details (first 5):\n" + "\n".join([f"  - {err}" for err in error_files_details[:5]])
             if len(error_files_details) > 5: summary_msg += "\n  ... and more (check logs)."

    reply_func(summary_msg, parse_mode='Markdown')
    logger.info(f"Run all scripts finished. Admin: {admin_user_id}. Started: {started_count}. Skipped/Errors: {skipped_files}")

@bot.message_handler(commands=['mpx'])
def handle_mpx_command(message):
    user_id = message.from_user.id
    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "Bot is currently locked. Try again later.")
        return

    if not message.text or len(message.text.split()) < 2:
        bot.reply_to(message, "Please provide a query after /mpx command.\nExample: `/mpx What is AI?`", parse_mode='Markdown')
        return

    query = message.text.split(' ', 1)[1]
    bot.send_chat_action(message.chat.id, 'typing')

    try:
        headers = {
            "Authorization": f"Bearer {A4F_API_KEY}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": A4F_MODEL,
            "messages": [{"role": "user", "content": query}],
            "temperature": 0.7
        }

        response = requests.post(A4F_API_URL, headers=headers, json=payload)
        response.raise_for_status()

        result = response.json()
        answer = result.get('choices', [{}])[0].get('message', {}).get('content', 'No response from API')

        if len(answer) > 3900:
            for x in range(0, len(answer), 3900):
                bot.reply_to(message, answer[x:x+3900], parse_mode='Markdown')
        else:
            bot.reply_to(message, answer, parse_mode='Markdown')

    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        bot.reply_to(message, "Error connecting to the API. Please try again later.")
    except Exception as e:
        logger.error(f"Error in /mpx command: {e}")
        bot.reply_to(message, "An error occurred while processing your request.")

# ✅ NEW: Add pending files command for admins
@bot.message_handler(commands=['pending'])
def handle_pending_command(message):
    _logic_view_pending(message)

@bot.message_handler(commands=['start', 'help'])
def command_send_welcome(message): _logic_send_welcome(message)

@bot.message_handler(commands=['status'])
def command_show_status(message): _logic_statistics(message)

@bot.message_handler(commands=['uptime'])
def command_uptime(message):
    _logic_uptime(message)

@bot.message_handler(commands=['ping'])
def ping(message):
    start_ping_time = time.time()
    msg = bot.reply_to(message, "Pong!")
    latency = round((time.time() - start_ping_time) * 1000, 2)
    uptime_str = get_uptime()
    bot.edit_message_text(f"Pong!\nLatency: {latency} ms\nUptime: {uptime_str}",
                          message.chat.id, msg.message_id)

def _logic_mpx_help(message):
    bot.reply_to(message, "Please send your query using the /mpx command followed by your question.\nExample: `/mpx What is AI?`")

# ==================================================================
# MX UPGRADE
#  1) Public / Private access mode with owner approval
#  2) Per-bot persistent data vault (own DB for every hosted src)
#  3) Database Manager: export / import (sqlite, json, csv, sql, zip)
#  4) Token Manager: set / change token without editing the source
# ==================================================================
import base64
import csv

DATA_ROOT = os.path.join(IROTECH_DIR, 'bot_data')
BACKUP_ROOT = os.path.join(IROTECH_DIR, 'bot_backups')
LAUNCHER_PATH = os.path.join(IROTECH_DIR, 'mx_launcher.py')
os.makedirs(DATA_ROOT, exist_ok=True)
os.makedirs(BACKUP_ROOT, exist_ok=True)

SQLITE_EXTS = ('.db', '.sqlite', '.sqlite3', '.db3')
SQLITE_EXTS_JSON = tuple(e + '.json' for e in SQLITE_EXTS)
SEED_EXTS = SQLITE_EXTS + ('.json', '.csv', '.sql', '.txt', '.yaml', '.yml', '.pkl', '.pickle',
                           '.dat', '.jsonl', '.session')
IGNORE_SUFFIXES = ('.log', '.pyc', '-wal', '-shm', '-journal', '.tmp', '.lock')
IGNORE_DIRS = {'__pycache__', 'node_modules', '.git', '.cache'}
IGNORE_NAMES = {'requirements.txt', 'package.json', 'package-lock.json', 'tsconfig.json'}
MAX_SEND_BYTES = 49 * 1024 * 1024
MAX_IMPORT_BYTES = 20 * 1024 * 1024
JSON_FORMAT_TAG = 'mx-sqlite-json-v1'

TOKEN_RE = re.compile(r'\d{8,10}:[A-Za-z0-9_-]{35}')
TOKEN_INPUT_RE = re.compile(r'^\d{6,12}:[A-Za-z0-9_-]{30,50}$')
TOKEN_ENV_NAMES = ('BOT_TOKEN', 'TOKEN', 'TELEGRAM_BOT_TOKEN', 'TELEGRAM_TOKEN', 'TG_BOT_TOKEN',
                   'TG_TOKEN', 'API_TOKEN', 'BOT_API_TOKEN', 'MX_BOT_TOKEN')

# ------------------------------------------------------------------
# small helpers
# ------------------------------------------------------------------
def db_exec(sql, params=(), fetch=False):
    with DB_LOCK:
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        try:
            cur = conn.execute(sql, params)
            rows = cur.fetchall() if fetch else None
            conn.commit()
            return rows
        finally:
            conn.close()

def fmt_size(n):
    n = float(n)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return f"{int(n)} {unit}" if unit == 'B' else f"{n:.1f} {unit}"
        n /= 1024

def clean_text(s):
    return re.sub(r'[*_`\[\]<>]', '', str(s or '')).strip()

def mask_token(tok):
    return f"{tok[:6]}...{tok[-4:]}" if tok and len(tok) > 12 else '***'

def safe_edit(call, text, markup=None):
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                              reply_markup=markup, parse_mode='Markdown')
    except telebot.apihelper.ApiTelegramException as e:
        if 'not modified' in str(e).lower():
            return
        bot.send_message(call.message.chat.id, text, reply_markup=markup, parse_mode='Markdown')

def show_screen(target, text, markup=None):
    """target is a CallbackQuery (edit the card) or a Message (send a new one)."""
    if isinstance(target, telebot.types.CallbackQuery):
        safe_edit(target, text, markup)
    else:
        bot.send_message(target.chat.id, text, reply_markup=markup, parse_mode='Markdown')

def stop_bot_if_running(owner, file_name):
    key = f"{owner}_{file_name}"
    if is_bot_running(owner, file_name):
        info = bot_scripts.get(key)
        if info:
            kill_process_tree(info)
        bot_scripts.pop(key, None)
        time.sleep(0.5)
        return True
    return False

def can_manage(uid, owner):
    return uid == owner or uid in admin_ids

def bot_exists(owner, file_name):
    return any(f[0] == file_name for f in user_files.get(owner, []))

# ==================================================================
# 1) PUBLIC / PRIVATE MODE
# ==================================================================
_gate_last = {}

def access_allowed(uid):
    return (not bot_private_mode) or uid in admin_ids or uid in allowed_users

def set_private_mode(value):
    global bot_private_mode
    bot_private_mode = bool(value)
    db_exec("INSERT OR REPLACE INTO settings (key, value) VALUES ('private_mode', ?)",
            ('1' if bot_private_mode else '0',))

def allow_user(uid, by):
    allowed_users.add(uid)
    db_exec('INSERT OR REPLACE INTO allowed_users (user_id, approved_by, approved_time) VALUES (?, ?, ?)',
            (uid, by, datetime.now().isoformat()))
    db_exec("UPDATE access_requests SET status='approved' WHERE user_id=?", (uid,))

def revoke_user(uid):
    allowed_users.discard(uid)
    db_exec('DELETE FROM allowed_users WHERE user_id=?', (uid,))
    db_exec("UPDATE access_requests SET status='revoked' WHERE user_id=?", (uid,))

def get_request_status(uid):
    rows = db_exec('SELECT status FROM access_requests WHERE user_id=?', (uid,), fetch=True)
    return rows[0][0] if rows else None

def submit_access_request(user):
    """Returns 'already' if a request is pending, else 'sent'."""
    if get_request_status(user.id) == 'pending':
        return 'already'
    name = clean_text(f"{user.first_name or ''} {user.last_name or ''}") or 'User'
    db_exec('INSERT OR REPLACE INTO access_requests (user_id, name, username, status, req_time) VALUES (?, ?, ?, ?, ?)',
            (user.id, name, user.username or '', 'pending', datetime.now().isoformat()))
    markup = types.InlineKeyboardMarkup()
    markup.row(types.InlineKeyboardButton('✅ Approve', callback_data=f'acc_ok_{user.id}'),
               types.InlineKeyboardButton('❌ Reject', callback_data=f'acc_no_{user.id}'))
    uname = f"@{user.username}" if user.username else 'no username'
    text = (f"🔑 **Access Request**\n\n👤 Name: {name}\n📛 Username: {uname}\n🆔 ID: `{user.id}`\n\n"
            f"This user wants to use the bot (private mode is ON).")
    for aid in list(admin_ids):
        try:
            bot.send_message(aid, text, reply_markup=markup, parse_mode='Markdown')
        except Exception as e:
            logger.warning(f"Could not send access request to admin {aid}: {e}")
    return 'sent'

def send_private_notice(chat_id, uid):
    status = get_request_status(uid)
    markup = types.InlineKeyboardMarkup()
    if status == 'pending':
        text = "🔒 **Private Bot**\n\n⏳ Your access request is pending. You'll get a message once the owner approves it."
    else:
        text = "🔒 **Private Bot**\n\nThis bot is private right now. Send an access request and wait for the owner's approval."
        if status == 'rejected':
            text += "\n\n❌ Your previous request was rejected. You can request again."
        markup.add(types.InlineKeyboardButton('🔑 Request Access', callback_data='acc_req'))
    try:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        logger.warning(f"Private notice failed for {uid}: {e}")

def _handle_request_callback(call):
    try:
        result = submit_access_request(call.from_user)
        if result == 'already':
            bot.answer_callback_query(call.id, "Your request is already pending.", show_alert=True)
        else:
            bot.answer_callback_query(call.id, "Request sent to the owner.", show_alert=True)
            try:
                bot.edit_message_text("🔒 **Private Bot**\n\n⏳ Request sent. You'll be notified after approval.",
                                      call.message.chat.id, call.message.message_id, parse_mode='Markdown')
            except Exception:
                pass
    except Exception as e:
        logger.error(f"Access request error: {e}", exc_info=True)

def access_gate_message(m):
    """True = let the message through, False = drop it."""
    try:
        u = m.from_user
        if u is None or access_allowed(u.id):
            return True
        if m.chat.type == 'private':
            now = time.time()
            if now - _gate_last.get(u.id, 0) > 8:
                _gate_last[u.id] = now
                threading.Thread(target=send_private_notice, args=(m.chat.id, u.id), daemon=True).start()
        return False
    except Exception as e:
        logger.error(f"Access gate error: {e}", exc_info=True)
        return not bot_private_mode

def access_gate_callback(c):
    try:
        u = c.from_user
        if access_allowed(u.id):
            return True
        if c.data == 'acc_req':
            threading.Thread(target=_handle_request_callback, args=(c,), daemon=True).start()
        else:
            threading.Thread(target=lambda: bot.answer_callback_query(
                c.id, "Private bot. Send /start to request access.", show_alert=True), daemon=True).start()
        return False
    except Exception as e:
        logger.error(f"Access gate (callback) error: {e}", exc_info=True)
        return not bot_private_mode

def build_access_panel():
    pending = db_exec("SELECT user_id, name, username FROM access_requests WHERE status='pending' ORDER BY req_time LIMIT 8", fetch=True)
    mode = '🔐 PRIVATE' if bot_private_mode else '🌐 PUBLIC'
    text = (f"🔐 **Access Control**\n\n"
            f"Mode: **{mode}**\n"
            f"✅ Allowed users: {len(allowed_users)}\n"
            f"⏳ Pending requests: {len(pending)}\n\n"
            + ("Only the owner/admins and approved users can use the bot."
               if bot_private_mode else "Everyone can use the bot."))
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton('🌐 Switch to Public' if bot_private_mode else '🔐 Switch to Private',
                                          callback_data='acc_tgp'))
    for uid, name, uname in pending:
        label = f"{name}" + (f" @{uname}" if uname else '') + f" ({uid})"
        markup.add(types.InlineKeyboardButton(f"👤 {label}"[:60], callback_data='acc_panel'))
        markup.row(types.InlineKeyboardButton('✅ Approve', callback_data=f'acc_ok_{uid}'),
                   types.InlineKeyboardButton('❌ Reject', callback_data=f'acc_no_{uid}'))
    markup.add(types.InlineKeyboardButton(f'👥 Allowed Users ({len(allowed_users)})', callback_data='acc_list'))
    markup.add(types.InlineKeyboardButton('✅ Allow All Current Users', callback_data='acc_all'))
    markup.add(types.InlineKeyboardButton('🔙 Back to Main', callback_data='back_to_main'))
    return text, markup

def build_allowed_list():
    markup = types.InlineKeyboardMarkup(row_width=1)
    if not allowed_users:
        text = "👥 **Allowed Users**\n\nNo approved users yet."
    else:
        text = "👥 **Allowed Users**\n\nTap a user to revoke access."
        for uid in sorted(allowed_users)[:40]:
            rows = db_exec('SELECT name, username FROM access_requests WHERE user_id=?', (uid,), fetch=True)
            label = str(uid)
            if rows:
                label = f"{rows[0][0]}" + (f" @{rows[0][1]}" if rows[0][1] else '') + f" ({uid})"
            markup.add(types.InlineKeyboardButton(f"🚫 {label}"[:60], callback_data=f'acc_rv_{uid}'))
    markup.add(types.InlineKeyboardButton('🔙 Back', callback_data='acc_panel'))
    return text, markup

def _logic_access_panel(message):
    if message.from_user.id not in admin_ids:
        bot.reply_to(message, "Admin permissions required.")
        return
    text, markup = build_access_panel()
    bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode='Markdown')

def access_callback(call):
    uid = call.from_user.id
    data = call.data
    if uid not in admin_ids:
        bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
        return

    if data in ('acc_toggle', 'acc_tgp'):
        if uid != OWNER_ID:
            bot.answer_callback_query(call.id, "Only the owner can change the mode.", show_alert=True)
            return
        set_private_mode(not bot_private_mode)
        bot.answer_callback_query(call.id, "Private mode ON" if bot_private_mode else "Public mode ON")
        if data == 'acc_toggle':
            try:
                bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id,
                                              reply_markup=create_main_menu_inline(uid))
            except Exception as e:
                logger.warning(f"Menu refresh after toggle failed: {e}")
        else:
            text, markup = build_access_panel()
            safe_edit(call, text, markup)
    elif data == 'acc_panel':
        bot.answer_callback_query(call.id)
        text, markup = build_access_panel()
        safe_edit(call, text, markup)
    elif data == 'acc_list':
        bot.answer_callback_query(call.id)
        text, markup = build_allowed_list()
        safe_edit(call, text, markup)
    elif data == 'acc_all':
        for u in list(active_users):
            allow_user(u, uid)
        bot.answer_callback_query(call.id, f"Allowed {len(active_users)} current users.", show_alert=True)
        text, markup = build_access_panel()
        safe_edit(call, text, markup)
    elif data.startswith(('acc_ok_', 'acc_no_', 'acc_rv_')):
        try:
            target = int(data.rsplit('_', 1)[1])
        except ValueError:
            bot.answer_callback_query(call.id, "Invalid data.", show_alert=True)
            return
        if data.startswith('acc_ok_'):
            allow_user(target, uid)
            bot.answer_callback_query(call.id, "Approved.")
            try: bot.send_message(target, "✅ **Access approved!** You can use the bot now. Send /start.", parse_mode='Markdown')
            except Exception: pass
            note = f"✅ User `{target}` approved by `{uid}`."
        elif data.startswith('acc_no_'):
            db_exec("UPDATE access_requests SET status='rejected' WHERE user_id=?", (target,))
            bot.answer_callback_query(call.id, "Rejected.")
            try: bot.send_message(target, "❌ Your access request was rejected by the owner.")
            except Exception: pass
            note = f"❌ User `{target}` rejected by `{uid}`."
        else:
            revoke_user(target)
            bot.answer_callback_query(call.id, "Access revoked.")
            try: bot.send_message(target, "🔒 Your access to this bot was revoked.")
            except Exception: pass
            text, markup = build_allowed_list()
            safe_edit(call, text, markup)
            return
        # request cards sent to admins turn into a result line; panel keeps working
        if call.message and call.message.text and 'Access Request' in call.message.text:
            safe_edit(call, note, None)
        else:
            text, markup = build_access_panel()
            safe_edit(call, text, markup)
    else:
        bot.answer_callback_query(call.id, "Unknown action.")

# ==================================================================
# 2) PER-BOT DATA VAULT  (own persistent folder for every hosted src)
# ==================================================================
def safe_name(s):
    return re.sub(r'[^A-Za-z0-9._-]', '_', str(s)) or 'bot'

def bot_data_dir(owner, file_name, create=True):
    d = os.path.join(DATA_ROOT, str(int(owner)), safe_name(file_name))
    if create:
        os.makedirs(d, exist_ok=True)
    return d

def _link_or_copy(src, dst):
    try:
        os.symlink(src, dst, target_is_directory=os.path.isdir(src))
    except (OSError, NotImplementedError):
        if os.path.isdir(src):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)

def prepare_workdir(owner, file_name, user_folder):
    """Persistent per-bot working folder.
    Project files from the upload folder are linked in, data files are seeded as real copies
    so every bot writes its own database inside its own folder."""
    wd = bot_data_dir(owner, file_name)
    try:
        for entry in os.scandir(wd):
            if entry.is_symlink() and not os.path.exists(entry.path):
                os.unlink(entry.path)
        for item in os.listdir(user_folder):
            if item.endswith('.log') or item in IGNORE_DIRS:
                continue
            src = os.path.join(user_folder, item)
            dst = os.path.join(wd, item)
            if os.path.lexists(dst):
                continue
            if (os.path.isfile(src) and item.lower().endswith(SEED_EXTS)
                    and item.lower() not in IGNORE_NAMES):
                shutil.copy2(src, dst)
            else:
                _link_or_copy(src, dst)
    except Exception as e:
        logger.error(f"prepare_workdir error for {owner}/{file_name}: {e}", exc_info=True)
    return wd

def list_data_files(wd):
    out = []
    if not os.path.isdir(wd):
        return out
    for root, dirs, files in os.walk(wd, followlinks=False):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not os.path.islink(os.path.join(root, d))]
        for f in files:
            p = os.path.join(root, f)
            if os.path.islink(p) or f.lower().endswith(IGNORE_SUFFIXES) or f.lower() in IGNORE_NAMES:
                continue
            try:
                out.append((os.path.relpath(p, wd).replace(os.sep, '/'), os.path.getsize(p)))
            except OSError:
                pass
    return sorted(out)

def is_sqlite_file(path):
    try:
        with open(path, 'rb') as f:
            return f.read(16) == b'SQLite format 3\x00'
    except OSError:
        return False

def snapshot_sqlite(src, dst):
    """Consistent copy of a (possibly live) database."""
    s = sqlite3.connect(src, timeout=15)
    d = sqlite3.connect(dst)
    try:
        s.backup(d)
    finally:
        d.close()
        s.close()

def _q(name):
    return '"' + str(name).replace('"', '""') + '"'

def _jenc(v):
    return {'__b64__': base64.b64encode(v).decode()} if isinstance(v, (bytes, bytearray)) else v

def _jdec(v):
    if isinstance(v, dict) and '__b64__' in v:
        return base64.b64decode(v['__b64__'])
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v

def sqlite_to_dict(path):
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        tables = {}
        for name, sql in conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            rows = [{k: _jenc(r[k]) for k in r.keys()} for r in conn.execute(f'SELECT * FROM {_q(name)}')]
            tables[name] = {'schema': sql, 'rows': rows}
        extra = [r[0] for r in conn.execute(
            "SELECT sql FROM sqlite_master WHERE type IN ('index','trigger','view') AND sql IS NOT NULL")]
        return {'__format__': JSON_FORMAT_TAG, 'tables': tables, 'extra_schema': extra}
    finally:
        conn.close()

def dict_to_sqlite(data, target):
    conn = sqlite3.connect(target, timeout=15)
    try:
        count = 0
        for name, t in data.get('tables', {}).items():
            rows = t.get('rows', [])
            exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()
            if exists:
                conn.execute(f'DELETE FROM {_q(name)}')
            elif t.get('schema'):
                conn.execute(t['schema'])
            elif rows:
                conn.execute(f"CREATE TABLE {_q(name)} ({', '.join(_q(c) for c in rows[0].keys())})")
            for r in rows:
                cols = list(r.keys())
                conn.execute(f"INSERT INTO {_q(name)} ({', '.join(_q(c) for c in cols)}) VALUES ({', '.join('?' * len(cols))})",
                             [_jdec(r[c]) for c in cols])
                count += 1
        for sql in data.get('extra_schema', []):
            try: conn.execute(sql)
            except sqlite3.Error: pass
        conn.commit()
        return len(data.get('tables', {})), count
    finally:
        conn.close()

def csv_into_sqlite(csv_text, table, target):
    reader = csv.reader(io.StringIO(csv_text))
    header = next(reader, None)
    if not header:
        raise ValueError("CSV is empty.")
    header = [h.strip() or f'col{i}' for i, h in enumerate(header)]
    conn = sqlite3.connect(target, timeout=15)
    try:
        conn.execute(f"CREATE TABLE IF NOT EXISTS {_q(table)} ({', '.join(_q(h) + ' TEXT' for h in header)})")
        n = 0
        for row in reader:
            row = (row + [None] * len(header))[:len(header)]
            conn.execute(f"INSERT INTO {_q(table)} ({', '.join(_q(h) for h in header)}) VALUES ({', '.join('?' * len(header))})", row)
            n += 1
        conn.commit()
        return n
    finally:
        conn.close()

def _table_csv(conn, table):
    cur = conn.execute(f'SELECT * FROM {_q(table)}')
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([d[0] for d in cur.description])
    for row in cur:
        w.writerow(['' if v is None else (base64.b64encode(v).decode() if isinstance(v, bytes) else v) for v in row])
    return buf.getvalue().encode('utf-8')

def build_export(owner, file_name, fmt):
    """fmt: orig | json | csv | sql  ->  (filename, bytes, error)"""
    wd = bot_data_dir(owner, file_name, create=False)
    files = list_data_files(wd)
    if not files:
        return None, None, "No data files for this bot yet. Start the bot once so it creates its database."
    if sum(s for _, s in files) > 150 * 1024 * 1024:
        return None, None, "Data is too large to export from Telegram."
    tmp = tempfile.mkdtemp(prefix='mx_exp_')
    entries = []
    try:
        for rel, _ in files:
            path = os.path.join(wd, rel)
            sq = is_sqlite_file(path)
            snap = None
            if sq:
                snap = os.path.join(tmp, safe_name(rel))
                try:
                    snapshot_sqlite(path, snap)
                except sqlite3.Error as e:
                    logger.warning(f"Snapshot failed for {rel}: {e}")
                    sq = False
            if fmt == 'orig':
                src = snap if sq else path
                with open(src, 'rb') as f:
                    entries.append((rel, f.read()))
            elif fmt == 'json':
                if sq:
                    entries.append((rel + '.json', json.dumps(sqlite_to_dict(snap), ensure_ascii=False, indent=1, default=str).encode('utf-8')))
                elif rel.lower().endswith('.json'):
                    with open(path, 'rb') as f:
                        entries.append((rel, f.read()))
            elif fmt == 'csv':
                if sq:
                    conn = sqlite3.connect(snap)
                    try:
                        for (t,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
                            entries.append((f"{rel}/{t}.csv", _table_csv(conn, t)))
                    finally:
                        conn.close()
                elif rel.lower().endswith('.csv'):
                    with open(path, 'rb') as f:
                        entries.append((rel, f.read()))
            elif fmt == 'sql':
                if sq:
                    conn = sqlite3.connect(snap)
                    try:
                        entries.append((rel + '.sql', '\n'.join(conn.iterdump()).encode('utf-8')))
                    finally:
                        conn.close()
        if not entries:
            return None, None, "Nothing to export in this format (no SQLite/JSON/CSV data found)."
        if len(entries) == 1:
            name, payload = entries[0]
            name = name.replace('/', '_')
        else:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
                for n, payload_ in entries:
                    z.writestr(n, payload_)
            name = f"{safe_name(file_name)}_{fmt}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
            payload = buf.getvalue()
        if len(payload) > MAX_SEND_BYTES:
            return None, None, f"Export is {fmt_size(len(payload))}, above Telegram's 50 MB bot limit."
        return name, payload, None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def build_export_all():
    buf = io.BytesIO()
    tmp = tempfile.mkdtemp(prefix='mx_expall_')
    n = 0
    try:
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for owner_dir in sorted(os.listdir(DATA_ROOT)):
                od = os.path.join(DATA_ROOT, owner_dir)
                if not (owner_dir.isdigit() and os.path.isdir(od)):
                    continue
                for bot_dir in sorted(os.listdir(od)):
                    wd = os.path.join(od, bot_dir)
                    for rel, _ in list_data_files(wd):
                        path = os.path.join(wd, rel)
                        src = path
                        if is_sqlite_file(path):
                            snap = os.path.join(tmp, f"{n}.snap")
                            try:
                                snapshot_sqlite(path, snap); src = snap
                            except sqlite3.Error:
                                pass
                        z.write(src, f"{owner_dir}/{bot_dir}/{rel}")
                        n += 1
        if not n:
            return None, None, "No hosted-bot data yet."
        if buf.tell() > MAX_SEND_BYTES:
            return None, None, "Backup is above Telegram's 50 MB bot limit."
        return f"mx_all_bots_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip", buf.getvalue(), None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def backup_bot_data(owner, file_name, reason):
    """Safety zip kept on the server before anything destructive. Keeps the last 5."""
    wd = bot_data_dir(owner, file_name, create=False)
    files = list_data_files(wd)
    if not files:
        return None
    bdir = os.path.join(BACKUP_ROOT, str(int(owner)), safe_name(file_name))
    os.makedirs(bdir, exist_ok=True)
    path = os.path.join(bdir, f"{reason}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip")
    tmp = tempfile.mkdtemp(prefix='mx_bak_')
    try:
        with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
            for i, (rel, _) in enumerate(files):
                p = os.path.join(wd, rel)
                src = p
                if is_sqlite_file(p):
                    snap = os.path.join(tmp, f"{i}.snap")
                    try:
                        snapshot_sqlite(p, snap); src = snap
                    except sqlite3.Error:
                        pass
                z.write(src, rel)
        old = sorted(f for f in os.listdir(bdir) if f.endswith('.zip'))
        for f in old[:-5]:
            try: os.remove(os.path.join(bdir, f))
            except OSError: pass
        return path
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def _safe_extract(zf, base_dir, strip_depth=0, skip=()):
    """Zip-slip / symlink safe extraction. Returns number of files written."""
    total = sum(i.file_size for i in zf.infolist())
    if total > 200 * 1024 * 1024:
        raise ValueError("Archive is too large (over 200 MB unpacked).")
    base_abs = os.path.abspath(base_dir)
    written = 0
    for info in zf.infolist():
        if info.is_dir() or info.filename in skip:
            continue
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            continue
        parts = [p for p in info.filename.replace('\\', '/').split('/') if p not in ('', '.')]
        if not parts or any(p == '..' for p in parts) or re.match(r'^[A-Za-z]:', parts[0]):
            continue
        parts = parts[strip_depth:]
        if not parts:
            continue
        dest = os.path.abspath(os.path.join(base_abs, *parts))
        if not dest.startswith(base_abs + os.sep):
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with zf.open(info) as src, open(dest, 'wb') as out:
            shutil.copyfileobj(src, out)
        written += 1
    return written

def _convert_zip_members(zf, wd):
    """JSON (mx format) and .sql members of a zip are rebuilt as SQLite databases."""
    handled, notes = set(), []
    for info in zf.infolist():
        low = info.filename.lower()
        if info.is_dir() or '..' in info.filename.replace('\\', '/').split('/'):
            continue
        rel = info.filename.replace('\\', '/').lstrip('/')
        try:
            if low.endswith('.json') and info.file_size < MAX_IMPORT_BYTES * 3:
                parsed = json.loads(zf.read(info).decode('utf-8-sig'))
                if isinstance(parsed, dict) and parsed.get('__format__') == JSON_FORMAT_TAG:
                    name = rel[:-5] if rel.lower().endswith(SQLITE_EXTS_JSON) else os.path.splitext(rel)[0] + '.db'
                    dest = os.path.abspath(os.path.join(wd, name))
                    if dest.startswith(os.path.abspath(wd) + os.sep):
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        _clear_sidecars(dest)
                        t, r = dict_to_sqlite(parsed, dest)
                        notes.append(f"🧾 `{name}` rebuilt from JSON ({t} tables, {r} rows).")
                        handled.add(info.filename)
            elif low.endswith('.sql') and info.file_size < MAX_IMPORT_BYTES * 3:
                name = rel[:-4] if rel.lower()[:-4].endswith(SQLITE_EXTS) else rel[:-4] + '.db'
                dest = os.path.abspath(os.path.join(wd, name))
                if dest.startswith(os.path.abspath(wd) + os.sep):
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    tmp_db = dest + '.mxtmp'
                    conn = sqlite3.connect(tmp_db)
                    try:
                        conn.executescript(zf.read(info).decode('utf-8', errors='replace')); conn.commit()
                    finally:
                        conn.close()
                    _clear_sidecars(dest)
                    shutil.move(tmp_db, dest)
                    notes.append(f"📜 `{name}` restored from SQL dump.")
                    handled.add(info.filename)
        except Exception as e:
            logger.warning(f"Zip member {info.filename} kept as plain file: {e}")
    return handled, notes

def _clear_sidecars(path):
    for suf in ('-wal', '-shm', '-journal'):
        try: os.remove(path + suf)
        except OSError: pass

def _db_name_from(base):
    """'bot.db.json' -> 'bot.db', 'users.sql' -> 'users.db'"""
    inner = os.path.splitext(base)[0]
    return inner if inner.lower().endswith(SQLITE_EXTS) else safe_name(inner) + '.db'

def _pick_sqlite_target(wd, upload_base):
    existing = [rel for rel, _ in list_data_files(wd) if '/' not in rel and is_sqlite_file(os.path.join(wd, rel))]
    if upload_base in existing:
        return upload_base
    if len(existing) == 1:
        return existing[0]
    if not upload_base.lower().endswith(SQLITE_EXTS):
        return os.path.splitext(upload_base)[0] + '.db'
    return upload_base

def _install_sqlite(tmp_db, wd, target_name):
    check = sqlite3.connect(tmp_db)
    try:
        res = check.execute('PRAGMA quick_check').fetchone()
        if not res or res[0] != 'ok':
            raise ValueError("SQLite integrity check failed - the file looks corrupted.")
    finally:
        check.close()
    dest = os.path.join(wd, target_name)
    _clear_sidecars(dest)
    shutil.move(tmp_db, dest)
    return dest

def import_data_file(owner, file_name, upload_name, content):
    """Import any supported file into the bot's own data folder. Returns list of result lines."""
    wd = bot_data_dir(owner, file_name)
    base = os.path.basename(upload_name.replace('\\', '/'))
    if not base or base.startswith('.'):
        raise ValueError("Invalid file name.")
    ext = os.path.splitext(base)[1].lower()
    stem = safe_name(os.path.splitext(base)[0])
    backup_bot_data(owner, file_name, 'pre_import')
    tmp = tempfile.mkdtemp(prefix='mx_imp_')
    notes = []
    try:
        if ext == '.zip':
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                handled, conv_notes = _convert_zip_members(zf, wd)
                n = _safe_extract(zf, wd, skip=handled)
            notes.append(f"📦 Extracted {n} file(s) into the bot's data folder.")
            notes.extend(conv_notes)
        elif ext in SQLITE_EXTS or content[:16] == b'SQLite format 3\x00':
            tmp_db = os.path.join(tmp, 'in.db')
            with open(tmp_db, 'wb') as f: f.write(content)
            if not is_sqlite_file(tmp_db):
                raise ValueError("This is not a valid SQLite database.")
            target = _pick_sqlite_target(wd, base)
            _install_sqlite(tmp_db, wd, target)
            notes.append(f"🗄 SQLite database imported as `{target}`.")
        elif ext == '.sql':
            tmp_db = os.path.join(tmp, 'in.db')
            conn = sqlite3.connect(tmp_db)
            try:
                conn.executescript(content.decode('utf-8', errors='replace'))
                conn.commit()
            finally:
                conn.close()
            target = _pick_sqlite_target(wd, _db_name_from(base))
            _install_sqlite(tmp_db, wd, target)
            notes.append(f"🗄 SQL dump restored as `{target}`.")
        elif ext == '.json':
            try:
                parsed = json.loads(content.decode('utf-8-sig'))
            except ValueError:
                raise ValueError("Invalid JSON file.")
            if isinstance(parsed, dict) and parsed.get('__format__') == JSON_FORMAT_TAG:
                target = _pick_sqlite_target(wd, _db_name_from(base))
                dest = os.path.join(wd, target)
                _clear_sidecars(dest)
                t, r = dict_to_sqlite(parsed, dest)
                notes.append(f"🧾 JSON imported into `{target}`: {t} table(s), {r} row(s).")
            else:
                with open(os.path.join(wd, base), 'wb') as f: f.write(content)
                notes.append(f"📄 JSON data file saved as `{base}`.")
        elif ext == '.csv':
            dest_file = os.path.join(wd, base)
            sqlites = [rel for rel, _ in list_data_files(wd) if '/' not in rel and is_sqlite_file(os.path.join(wd, rel))]
            if os.path.exists(dest_file) or not sqlites:
                with open(dest_file, 'wb') as f: f.write(content)
                notes.append(f"📄 CSV saved as `{base}`.")
            else:
                target = sqlites[0]
                n = csv_into_sqlite(content.decode('utf-8-sig', errors='replace'), stem, os.path.join(wd, target))
                notes.append(f"📊 CSV imported into table `{stem}` of `{target}` ({n} rows).")
        else:
            with open(os.path.join(wd, base), 'wb') as f: f.write(content)
            notes.append(f"📄 File saved as `{base}`.")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return notes

def import_all_data(content):
    """Restore a full 'Export All' archive: <owner_id>/<bot_folder>/<files>."""
    stopped = 0
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        seen = set()
        for info in zf.infolist():
            parts = info.filename.replace('\\', '/').split('/')
            if len(parts) >= 3 and parts[0].isdigit():
                seen.add((int(parts[0]), parts[1]))
        if not seen:
            raise ValueError("This zip is not an 'Export All' backup (expected <owner_id>/<bot>/files).")
        for owner, folder in seen:
            for fn, _ft in user_files.get(owner, []):
                if safe_name(fn) == folder and stop_bot_if_running(owner, fn):
                    stopped += 1
        n = _safe_extract(zf, DATA_ROOT)
    return n, len(seen), stopped

# ------------------------------------------------------------------
# Database Manager UI
# ------------------------------------------------------------------
def show_db_home(target):
    uid = target.from_user.id
    markup = types.InlineKeyboardMarkup(row_width=1)
    if uid in admin_ids:
        items = [(o, f) for o, lst in sorted(user_files.items()) for f, _t in lst]
    else:
        items = [(uid, f) for f, _t in user_files.get(uid, [])]
    if not items:
        text = "🗄 **Database Manager**\n\nNo hosted files yet. Upload a bot first."
    else:
        text = "🗄 **Database Manager**\n\nEvery hosted bot has its own database folder. Pick a bot:"
        for owner, fn in items[:40]:
            label = f"📁 {fn}" + (f" · {owner}" if uid in admin_ids else '')
            markup.add(types.InlineKeyboardButton(label[:60], callback_data=f'dbm_b_{owner}_{fn}'))
    if uid == OWNER_ID:
        markup.row(types.InlineKeyboardButton('📤 Export All', callback_data='dbm_ea'),
                   types.InlineKeyboardButton('📥 Import All', callback_data='dbm_ia'))
    markup.add(types.InlineKeyboardButton('🔙 Back to Main', callback_data='back_to_main'))
    show_screen(target, text, markup)

def show_db_bot(call, owner, file_name):
    wd = bot_data_dir(owner, file_name, create=False)
    files = list_data_files(wd)
    running = is_bot_running(owner, file_name)
    lines = []
    for rel, size in files[:15]:
        kind = 'SQLite' if is_sqlite_file(os.path.join(wd, rel)) else 'file'
        lines.append(f"• `{rel}` - {fmt_size(size)} ({kind})")
    if len(files) > 15:
        lines.append(f"... and {len(files) - 15} more")
    text = (f"🗄 **Database - `{file_name}`**\n\n👤 Owner: `{owner}`\n"
            f"🔄 Status: {'Running' if running else 'Stopped'}\n"
            f"📂 Data files: {len(files)} ({fmt_size(sum(s for _, s in files))})\n\n"
            + ("\n".join(lines) if lines else "No data yet. It is created automatically when the bot runs.")
            + "\n\nThis folder is kept even if you delete the bot, so a re-host restores the same database.")
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(types.InlineKeyboardButton('📤 Export', callback_data=f'dbm_x_{owner}_{file_name}'),
               types.InlineKeyboardButton('📥 Import', callback_data=f'dbm_i_{owner}_{file_name}'))
    markup.row(types.InlineKeyboardButton('🗑 Delete Data', callback_data=f'dbm_d_{owner}_{file_name}'),
               types.InlineKeyboardButton('🔑 Token', callback_data=f'tok_m_{owner}_{file_name}'))
    markup.add(types.InlineKeyboardButton('🔙 Back', callback_data=f'file_{owner}_{file_name}'))
    safe_edit(call, text, markup)

def _send_export(chat_id, owner, file_name, fmt):
    name, payload, err = build_export(owner, file_name, fmt)
    if err:
        bot.send_message(chat_id, f"❌ {err}")
        return
    buf = io.BytesIO(payload)
    buf.name = name
    label = {'orig': 'Original files', 'json': 'JSON', 'csv': 'CSV', 'sql': 'SQL dump'}[fmt]
    bot.send_document(chat_id, buf, caption=f"🗄 {file_name} - {label} ({fmt_size(len(payload))})")

def _send_export_all(chat_id):
    name, payload, err = build_export_all()
    if err:
        bot.send_message(chat_id, f"❌ {err}")
        return
    buf = io.BytesIO(payload)
    buf.name = name
    bot.send_document(chat_id, buf, caption=f"📦 All hosted-bot data ({fmt_size(len(payload))})")

def _read_import_document(message):
    doc = message.document
    if doc.file_size and doc.file_size > MAX_IMPORT_BYTES:
        raise ValueError(f"File is too large (max {MAX_IMPORT_BYTES // 1024 // 1024} MB).")
    info = bot.get_file(doc.file_id)
    return doc.file_name or 'import.bin', bot.download_file(info.file_path)

def process_db_import(message, owner, file_name, requester):
    if message.from_user.id != requester:
        return
    if not message.document:
        bot.reply_to(message, "Import cancelled (no file received).")
        return
    if not can_manage(requester, owner):
        return
    try:
        up_name, content = _read_import_document(message)
        was_running = stop_bot_if_running(owner, file_name)
        notes = import_data_file(owner, file_name, up_name, content)
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton('🟢 Start Bot', callback_data=f'start_{owner}_{file_name}'),
                   types.InlineKeyboardButton('🗄 Database', callback_data=f'dbm_b_{owner}_{file_name}'))
        extra = "\n⏹ The bot was running, so it was stopped for a safe import. Start it again." if was_running else ""
        bot.send_message(message.chat.id,
                         "✅ **Import complete**\n\n" + "\n".join(notes) +
                         "\n\n🛟 A safety backup of the old data was saved on the server." + extra,
                         reply_markup=markup, parse_mode='Markdown')
    except Exception as e:
        logger.error(f"DB import error for {owner}/{file_name}: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Import failed: {clean_text(e)}")

def process_import_all(message, requester):
    if message.from_user.id != requester or requester != OWNER_ID:
        return
    if not message.document:
        bot.reply_to(message, "Import cancelled (no file received).")
        return
    try:
        _name, content = _read_import_document(message)
        n, bots, stopped = import_all_data(content)
        bot.send_message(message.chat.id,
                         f"✅ **Import All complete**\n\n📦 {n} file(s) restored for {bots} bot folder(s)."
                         + (f"\n⏹ {stopped} running bot(s) were stopped - start them again." if stopped else ""),
                         parse_mode='Markdown')
    except Exception as e:
        logger.error(f"Import-all error: {e}", exc_info=True)
        bot.reply_to(message, f"❌ Import failed: {clean_text(e)}")

def dbm_callback(call):
    uid = call.from_user.id
    data = call.data
    if data == 'dbm_h':
        bot.answer_callback_query(call.id)
        show_db_home(call)
        return
    if data in ('dbm_ea', 'dbm_ia'):
        if uid != OWNER_ID:
            bot.answer_callback_query(call.id, "Owner only.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        if data == 'dbm_ea':
            threading.Thread(target=_send_export_all, args=(call.message.chat.id,), daemon=True).start()
        else:
            msg = bot.send_message(call.message.chat.id,
                                   "📥 Send the **Export All** `.zip` backup to restore every bot's data.\nSend /cancel to abort.",
                                   parse_mode='Markdown')
            bot.register_next_step_handler(msg, process_import_all, uid)
        return
    try:
        _, kind, rest = data.split('_', 2)
        owner_s, file_name = rest.split('_', 1)
        owner = int(owner_s)
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "Invalid action data.", show_alert=True)
        return
    if not can_manage(uid, owner):
        bot.answer_callback_query(call.id, "You can only manage your own bots.", show_alert=True)
        return
    if not bot_exists(owner, file_name):
        bot.answer_callback_query(call.id, "File not found.", show_alert=True)
        return

    if kind == 'b':
        bot.answer_callback_query(call.id)
        show_db_bot(call, owner, file_name)
    elif kind == 'x':
        bot.answer_callback_query(call.id)
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.row(types.InlineKeyboardButton('📦 Original Files', callback_data=f'dbm_o_{owner}_{file_name}'),
                   types.InlineKeyboardButton('🧾 JSON', callback_data=f'dbm_j_{owner}_{file_name}'))
        markup.row(types.InlineKeyboardButton('📊 CSV (per table)', callback_data=f'dbm_c_{owner}_{file_name}'),
                   types.InlineKeyboardButton('📜 SQL Dump', callback_data=f'dbm_s_{owner}_{file_name}'))
        markup.add(types.InlineKeyboardButton('🔙 Back', callback_data=f'dbm_b_{owner}_{file_name}'))
        safe_edit(call, f"📤 **Export - `{file_name}`**\n\nChoose a format:", markup)
    elif kind in ('o', 'j', 'c', 's'):
        fmt = {'o': 'orig', 'j': 'json', 'c': 'csv', 's': 'sql'}[kind]
        bot.answer_callback_query(call.id, "Preparing export...")
        threading.Thread(target=_send_export, args=(call.message.chat.id, owner, file_name, fmt), daemon=True).start()
    elif kind == 'i':
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            f"📥 **Import into `{file_name}`**\n\nSend one file:\n"
            "• `.db` `.sqlite` `.sqlite3` - replaces the bot's database\n"
            "• `.sql` - SQL dump, restored as a database\n"
            "• `.json` - export from this bot (or any JSON data file)\n"
            "• `.csv` - imported as a table (or saved as a file)\n"
            "• `.zip` - restores all files inside\n\n"
            "If the bot is running it will be stopped first. Send /cancel to abort.",
            parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_db_import, owner, file_name, uid)
    elif kind == 'd':
        bot.answer_callback_query(call.id)
        markup = types.InlineKeyboardMarkup()
        markup.row(types.InlineKeyboardButton('🗑 Yes, delete data', callback_data=f'dbm_y_{owner}_{file_name}'),
                   types.InlineKeyboardButton('🔙 Cancel', callback_data=f'dbm_b_{owner}_{file_name}'))
        safe_edit(call, f"⚠️ Delete **all data** of `{file_name}`?\nA safety backup is kept on the server.", markup)
    elif kind == 'y':
        stop_bot_if_running(owner, file_name)
        backup_bot_data(owner, file_name, 'pre_delete')
        shutil.rmtree(bot_data_dir(owner, file_name, create=False), ignore_errors=True)
        bot.answer_callback_query(call.id, "Data deleted.")
        show_db_bot(call, owner, file_name)
    else:
        bot.answer_callback_query(call.id, "Unknown action.")

def _logic_db_manager(message):
    show_db_home(message)

# ==================================================================
# 4) TOKEN MANAGER  (no source edits needed)
# ==================================================================
LAUNCHER_CODE = r'''
# MX launcher: runs a hosted script with the saved bot token applied in memory.
# The uploaded source file is never modified.
import os, re, sys

TOKEN = os.environ.get("MX_BOT_TOKEN", "").strip()
SCRIPT = os.path.abspath(sys.argv[1])
SCRIPT_DIR = os.path.dirname(SCRIPT)
TOKEN_RE = re.compile(r"\d{8,10}:[A-Za-z0-9_-]{35}")
EMPTY_RE = re.compile(r"(?im)^(\s*[A-Za-z_]*token[A-Za-z_]*\s*=\s*)(?:[\'\"]{2}|None)(\s*(?:#.*)?)$")

with open(SCRIPT, encoding="utf-8", errors="ignore") as fh:
    src = fh.read()

found = TOKEN_RE.findall(src)
PRIMARY = found[0] if found else None

def pick(t):
    if not TOKEN:
        return t
    s = "" if t is None else str(t)
    if (not s) or (not TOKEN_RE.fullmatch(s)) or PRIMARY is None or s == PRIMARY:
        return TOKEN
    return t

if TOKEN:
    if PRIMARY:
        src = src.replace(PRIMARY, TOKEN)
    src = EMPTY_RE.sub(lambda m: m.group(1) + repr(TOKEN) + m.group(2), src)

corpus = src
try:
    for name in sorted(os.listdir(SCRIPT_DIR))[:60]:
        p = os.path.join(SCRIPT_DIR, name)
        if name.endswith(".py") and os.path.abspath(p) != SCRIPT and os.path.isfile(p):
            with open(p, encoding="utf-8", errors="ignore") as fh:
                corpus += fh.read(200000)
except Exception:
    pass

def wrap_init(cls, kw="token"):
    orig = cls.__init__
    def init(self, *a, **k):
        if kw in k:
            k[kw] = pick(k[kw])
        elif a:
            a = (pick(a[0]),) + tuple(a[1:])
        orig(self, *a, **k)
    cls.__init__ = init

def patch_telebot():
    import telebot
    wrap_init(telebot.TeleBot)
    try:
        from telebot import async_telebot
        wrap_init(async_telebot.AsyncTeleBot)
    except Exception:
        pass

def patch_aiogram():
    import aiogram
    wrap_init(aiogram.Bot)

def patch_ptb():
    import telegram
    wrap_init(telegram.Bot)
    try:
        from telegram.ext import ApplicationBuilder
        orig = ApplicationBuilder.token
        def token(self, t):
            return orig(self, pick(t))
        ApplicationBuilder.token = token
    except Exception:
        pass
    try:
        from telegram.ext import Updater
        wrap_init(Updater)
    except Exception:
        pass

def patch_pyrogram():
    import pyrogram
    orig = pyrogram.Client.__init__
    def init(self, *a, **k):
        if k.get("bot_token"):
            k["bot_token"] = pick(k["bot_token"])
        orig(self, *a, **k)
    pyrogram.Client.__init__ = init

def patch_requests():
    import requests
    orig = requests.sessions.Session.request
    pat = re.compile(r"/bot(\d{6,12}:[A-Za-z0-9_-]{30,50})/")
    def req(self, method, url, *a, **k):
        if isinstance(url, str):
            url = pat.sub(lambda m: "/bot" + pick(m.group(1)) + "/", url)
        return orig(self, method, url, *a, **k)
    requests.sessions.Session.request = req

if TOKEN:
    for needle, fn in (("telebot", patch_telebot), ("aiogram", patch_aiogram), ("telegram", patch_ptb),
                       ("pyrogram", patch_pyrogram), ("api.telegram.org", patch_requests)):
        if needle in corpus:
            try:
                fn()
            except Exception:
                pass

sys.argv = [SCRIPT] + sys.argv[2:]
sys.path.insert(0, SCRIPT_DIR)
g = {"__name__": "__main__", "__file__": SCRIPT, "__builtins__": __builtins__, "__package__": None, "__spec__": None}
exec(compile(src, SCRIPT, "exec"), g)
'''

def write_launcher():
    try:
        with open(LAUNCHER_PATH, 'w', encoding='utf-8') as f:
            f.write(LAUNCHER_CODE)
    except OSError as e:
        logger.error(f"Could not write launcher: {e}")

write_launcher()

def get_token_row(owner, file_name):
    rows = db_exec('SELECT token, skip_check, bot_username FROM hosted_bots WHERE owner_id=? AND file_name=?',
                   (owner, file_name), fetch=True)
    return rows[0] if rows else ('', 0, '')

def get_saved_token(owner, file_name):
    return get_token_row(owner, file_name)[0] or ''

def save_token(owner, file_name, token, username=''):
    db_exec('INSERT OR IGNORE INTO hosted_bots (owner_id, file_name, token, skip_check, bot_username) VALUES (?, ?, ?, 0, ?)',
            (owner, file_name, token, username or ''))
    db_exec('UPDATE hosted_bots SET token=?, bot_username=? WHERE owner_id=? AND file_name=?',
            (token, username or '', owner, file_name))

def clear_token(owner, file_name):
    db_exec("UPDATE hosted_bots SET token='', bot_username='' WHERE owner_id=? AND file_name=?", (owner, file_name))

def set_skip_check(owner, file_name):
    db_exec('INSERT OR IGNORE INTO hosted_bots (owner_id, file_name, token, skip_check, bot_username) VALUES (?, ?, ?, 1, ?)',
            (owner, file_name, '', ''))
    db_exec('UPDATE hosted_bots SET skip_check=1 WHERE owner_id=? AND file_name=?', (owner, file_name))

def detect_source_token(file_name, user_folder):
    names = [file_name, '.env', 'config.py', 'config.json', 'settings.py', 'secrets.py', 'config.env']
    for n in names:
        p = os.path.join(user_folder, n)
        try:
            with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                m = TOKEN_RE.search(f.read(1024 * 1024))
            if m:
                return m.group(0)
        except OSError:
            continue
    return None

def token_ready(owner, file_name, user_folder):
    tok, skip, _ = get_token_row(owner, file_name)
    return bool(tok) or bool(skip) or detect_source_token(file_name, user_folder) is not None

def build_bot_env(owner, file_name):
    env = os.environ.copy()
    for n in TOKEN_ENV_NAMES:      # never leak the hosting bot's own token vars into hosted code
        env.pop(n, None)
    env['BOT_DATA_DIR'] = bot_data_dir(owner, file_name)
    tok = get_saved_token(owner, file_name)
    if tok:
        for n in TOKEN_ENV_NAMES:
            env[n] = tok
    return env

def build_py_command(owner, file_name, script_path):
    if get_saved_token(owner, file_name):
        return [sys.executable, LAUNCHER_PATH, script_path]
    return [sys.executable, script_path]

def verify_token(tok):
    try:
        r = requests.get(f'https://api.telegram.org/bot{tok}/getMe', timeout=10)
        j = r.json()
        if j.get('ok'):
            return 'ok', j['result'].get('username', '')
        if r.status_code in (401, 404):
            return 'bad', None
        return 'unknown', None
    except Exception:
        return 'unknown', None

def send_token_missing_prompt(chat_id, owner, file_name):
    markup = types.InlineKeyboardMarkup()
    markup.row(types.InlineKeyboardButton('🔑 Set Token', callback_data=f'tok_s_{owner}_{file_name}'),
               types.InlineKeyboardButton('🟢 Run Anyway', callback_data=f'tok_g_{owner}_{file_name}'))
    bot.send_message(chat_id,
                     f"⚠️ No bot token found in `{file_name}`.\n\nSet a token here (no source edit needed), "
                     f"or run anyway if this script doesn't need one.",
                     reply_markup=markup, parse_mode='Markdown')

def show_token_menu(call, owner, file_name):
    tok, skip, uname = get_token_row(owner, file_name)
    src_tok = detect_source_token(file_name, get_user_folder(owner))
    text = (f"🔑 **Bot Token - `{file_name}`**\n\n"
            f"📄 In source: " + (f"✅ `{mask_token(src_tok)}`" if src_tok else "❌ not found") + "\n"
            f"💾 Saved here: " + (f"✅ `{mask_token(tok)}`" + (f" (@{uname})" if uname else '') if tok else "❌ none") + "\n\n"
            "A saved token overrides the one in the source, so you never have to edit the file. "
            "Use it for missing tokens, or to set a new token after a revoke.")
    if skip and not tok:
        text += "\n\n▶️ Marked as 'no token needed'."
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton('✏️ Change Token' if tok else '✏️ Set Token', callback_data=f'tok_s_{owner}_{file_name}'))
    if tok:
        markup.add(types.InlineKeyboardButton('🗑 Remove Saved Token', callback_data=f'tok_r_{owner}_{file_name}'))
    markup.add(types.InlineKeyboardButton('🔙 Back', callback_data=f'file_{owner}_{file_name}'))
    safe_edit(call, text, markup)

def _restart_after_token(chat_id, owner, file_name):
    info = next((f for f in user_files.get(owner, []) if f[0] == file_name), None)
    if not info:
        return
    folder = get_user_folder(owner)
    path = os.path.join(folder, file_name)
    st = bot.send_message(chat_id, f"🔄 Restarting `{file_name}` with the new token...", parse_mode='Markdown')
    runner = run_script if info[1] == 'py' else run_js_script
    threading.Thread(target=runner, args=(path, owner, folder, file_name, st)).start()

def process_token_input(message, owner, file_name, requester):
    if message.from_user.id != requester or not can_manage(requester, owner):
        return
    chat_id = message.chat.id
    txt = (message.text or '').strip()
    if txt:
        try: bot.delete_message(chat_id, message.message_id)   # keep the token out of the chat history
        except Exception: pass
    if txt.startswith('/'):
        bot.send_message(chat_id, "Token update cancelled.")
        return

    def ask_again(reason):
        msg = bot.send_message(chat_id, f"{reason}\nSend the token again or /cancel.")
        bot.register_next_step_handler(msg, process_token_input, owner, file_name, requester)

    if not TOKEN_INPUT_RE.match(txt):
        ask_again("❌ That doesn't look like a bot token (format `123456:ABC...`).")
        return
    state, username = verify_token(txt)
    if state == 'bad':
        ask_again("❌ Telegram rejected this token (wrong or revoked).")
        return
    save_token(owner, file_name, txt, username or '')
    note = f"✅ Token saved for `{file_name}`" + (f" (@{username})" if username else " (could not verify online)") + "."
    bot.send_message(chat_id, note, parse_mode='Markdown')
    if stop_bot_if_running(owner, file_name):
        _restart_after_token(chat_id, owner, file_name)
    else:
        bot.send_message(chat_id, "Start the bot from its file controls to use the new token.")

def tok_callback(call):
    uid = call.from_user.id
    data = call.data
    try:
        _, kind, rest = data.split('_', 2)
        owner_s, file_name = rest.split('_', 1)
        owner = int(owner_s)
    except (ValueError, IndexError):
        bot.answer_callback_query(call.id, "Invalid action data.", show_alert=True)
        return
    if not can_manage(uid, owner):
        bot.answer_callback_query(call.id, "You can only manage your own bots.", show_alert=True)
        return
    if not bot_exists(owner, file_name):
        bot.answer_callback_query(call.id, "File not found.", show_alert=True)
        return
    if kind == 'm':
        bot.answer_callback_query(call.id)
        show_token_menu(call, owner, file_name)
    elif kind == 's':
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id,
                               f"🔑 Send the bot token for `{file_name}`.\n"
                               "Your message is deleted right after it is read. Send /cancel to abort.",
                               parse_mode='Markdown')
        bot.register_next_step_handler(msg, process_token_input, owner, file_name, uid)
    elif kind == 'r':
        clear_token(owner, file_name)
        bot.answer_callback_query(call.id, "Saved token removed.")
        show_token_menu(call, owner, file_name)
    elif kind == 'g':
        set_skip_check(owner, file_name)
        call.data = f'start_{owner}_{file_name}'
        start_bot_callback(call)
    else:
        bot.answer_callback_query(call.id, "Unknown action.")

@bot.message_handler(commands=['access'])
def command_access(message): _logic_access_panel(message)

@bot.message_handler(commands=['database', 'db'])
def command_database(message): _logic_db_manager(message)


BUTTON_TEXT_TO_LOGIC = {
    "📢 Updates Channel": _logic_updates_channel,
    "📤 Upload File": _logic_upload_file,
    "📂 Check Files": _logic_check_files,
    "⚡ Bot Speed": _logic_bot_speed,
    "📞 Contact Owner": _logic_contact_owner,
    "📊 Statistics": _logic_statistics,
    "⏱ Uptime": _logic_uptime,
    "💳 Subscriptions": _logic_subscriptions_panel,
    "📢 Broadcast": _logic_broadcast_init,
    "🔒 Lock Bot": _logic_toggle_lock_bot,
    "🟢 Running All Code": _logic_run_all_scripts,
    "👑 Admin Panel": _logic_admin_panel,
    "🤖 MPX AI": _logic_mpx_help,
    "🗄 Database": _logic_db_manager,
    "🔐 Access Mode": _logic_access_panel
}
# Pressed buttons send the themed label, so they are matched by a normalized key
BUTTON_KEY_TO_LOGIC = {button_key(label): func for label, func in BUTTON_TEXT_TO_LOGIC.items()}

@bot.message_handler(func=lambda message: bool(message.text) and button_key(message.text) in BUTTON_KEY_TO_LOGIC)
def handle_button_text(message):
    logic_func = BUTTON_KEY_TO_LOGIC.get(button_key(message.text))
    if logic_func: logic_func(message)
    else: logger.warning(f"Button text '{message.text}' matched but no logic func.")

@bot.message_handler(commands=['updateschannel'])
def command_updates_channel(message): _logic_updates_channel(message)
@bot.message_handler(commands=['uploadfile'])
def command_upload_file(message): _logic_upload_file(message)
@bot.message_handler(commands=['checkfiles'])
def command_check_files(message): _logic_check_files(message)
@bot.message_handler(commands=['botspeed'])
def command_bot_speed(message): _logic_bot_speed(message)
@bot.message_handler(commands=['contactowner'])
def command_contact_owner(message): _logic_contact_owner(message)
@bot.message_handler(commands=['subscriptions'])
def command_subscriptions(message): _logic_subscriptions_panel(message)
@bot.message_handler(commands=['statistics'])
def command_statistics(message): _logic_statistics(message)
@bot.message_handler(commands=['broadcast'])
def command_broadcast(message): _logic_broadcast_init(message)
@bot.message_handler(commands=['lockbot'])
def command_lock_bot(message): _logic_toggle_lock_bot(message)
@bot.message_handler(commands=['adminpanel'])
def command_admin_panel(message): _logic_admin_panel(message)
@bot.message_handler(commands=['runningallcode'])
def command_run_all_code(message): _logic_run_all_scripts(message)

@bot.message_handler(content_types=['document'])
def handle_file_upload_doc(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    doc = message.document
    logger.info(f"Doc from {user_id}: {doc.file_name} ({doc.mime_type}), Size: {doc.file_size}")

    # Files posted inside the group itself are not uploads
    if chat_id == FILE_LOG_GROUP_ID:
        return

    forward_to_file_group(message)

    if bot_locked and user_id not in admin_ids:
        bot.reply_to(message, "Bot locked, cannot accept files.")
        return

    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
        bot.reply_to(message, f"File limit ({current_files}/{limit_str}) reached. Delete files via /checkfiles.")
        return

    file_name = doc.file_name
    if not file_name: bot.reply_to(message, "No file name. Ensure file has a name."); return
    file_ext = os.path.splitext(file_name)[1].lower()
    if file_ext not in ['.py', '.js', '.zip']:
        bot.reply_to(message, "Unsupported type! Only `.py`, `.js`, `.zip` allowed.")
        return
    if len(file_name.encode('utf-8')) > 40:
        bot.reply_to(message, "File name too long. Rename it to 40 characters or less."); return
    max_file_size = 20 * 1024 * 1024
    if doc.file_size > max_file_size:
        bot.reply_to(message, f"File too large (Max: {max_file_size // 1024 // 1024} MB)."); return

    try:
        download_wait_msg = bot.reply_to(message, f"Downloading `{file_name}`...")
        file_info_tg_doc = bot.get_file(doc.file_id)
        downloaded_file_content = bot.download_file(file_info_tg_doc.file_path)
        bot.edit_message_text(f"Downloaded `{file_name}`. Processing...", chat_id, download_wait_msg.message_id)
        logger.info(f"Downloaded {file_name} for user {user_id}")

        # Admins can host anything: no scan and no approval needed
        admin_upload = user_id if user_id in admin_ids else None
        scan_result = ScanResult()

        # Scan before anything is saved, extracted or installed
        if not admin_upload:
            scan_result = scan_upload(file_name, downloaded_file_content)
            if scan_result.blocked:
                send_scan_rejection(message, file_name, scan_result, downloaded_file_content)
                return

        user_folder = get_user_folder(user_id)

        if file_ext == '.zip':
            handle_zip_file(downloaded_file_content, file_name, message, scan_result.warnings, admin_upload)
        else:
            file_path = os.path.join(user_folder, file_name)
            with open(file_path, 'wb') as f: f.write(downloaded_file_content)
            logger.info(f"Saved single file to {file_path}")
            if file_ext == '.js': handle_js_file(file_path, user_id, user_folder, file_name, message, scan_result.warnings, admin_upload)
            elif file_ext == '.py': handle_py_file(file_path, user_id, user_folder, file_name, message, scan_result.warnings, admin_upload)
    except telebot.apihelper.ApiTelegramException as e:
         logger.error(f"Telegram API Error handling file for {user_id}: {e}", exc_info=True)
         if "file is too big" in str(e).lower():
              bot.reply_to(message, f"Telegram API Error: File too large to download (~20MB limit).")
         else: bot.reply_to(message, f"Telegram API Error: {str(e)}. Try later.")
    except Exception as e:
        logger.error(f"General error handling file for {user_id}: {e}", exc_info=True)
        bot.reply_to(message, f"Unexpected error: {str(e)}")

# ✅ NEW: Approval callback handlers
def handle_approve_callback(call):
    """Handle approve file callback"""
    try:
        admin_id = call.from_user.id
        if admin_id not in admin_ids:
            bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
            return
        
        # Extract user_id and file_name from callback data
        _, user_id_str, file_name = call.data.split('_', 2)
        user_id = int(user_id_str)
        
        # Update file status
        if update_file_status(user_id, file_name, FILE_STATUS_APPROVED, admin_id):
            # Notify user
            try:
                bot.send_message(user_id,
                               f"✅ **File Approved!**\n\n"
                               f"📁 File: `{file_name}`\n"
                               f"👮‍♂️ Approved by: Admin\n"
                               f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                               f"You can now run this file using /checkfiles",
                               parse_mode='Markdown')
            except Exception as e:
                logger.error(f"Failed to notify user {user_id} about approval: {e}")
            
            # Update admin message
            bot.answer_callback_query(call.id, f"✅ File approved!")
            
            # Edit the original approval message
            try:
                bot.edit_message_text(f"✅ **APPROVED**\n\nFile: `{file_name}`\nUser: `{user_id}`\nBy: Admin `{admin_id}`",
                                    call.message.chat.id, call.message.message_id,
                                    parse_mode='Markdown')
            except:
                pass
                
            logger.info(f"File approved: {user_id}/{file_name} by {admin_id}")
        else:
            bot.answer_callback_query(call.id, "Error updating file status.", show_alert=True)
            
    except Exception as e:
        logger.error(f"Error in handle_approve_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error processing approval.", show_alert=True)

def handle_reject_callback(call):
    """Handle reject file callback"""
    try:
        admin_id = call.from_user.id
        if admin_id not in admin_ids:
            bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
            return
        
        # Extract user_id and file_name from callback data
        _, user_id_str, file_name = call.data.split('_', 2)
        user_id = int(user_id_str)
        
        # Update file status
        if update_file_status(user_id, file_name, FILE_STATUS_REJECTED, admin_id):
            # Notify user
            try:
                bot.send_message(user_id,
                               f"❌ **File Rejected!**\n\n"
                               f"📁 File: `{file_name}`\n"
                               f"👮‍♂️ Rejected by: Admin\n"
                               f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                               f"Reason: File rejected by admin. Please upload a valid file.",
                               parse_mode='Markdown')
            except Exception as e:
                logger.error(f"Failed to notify user {user_id} about rejection: {e}")
            
            # Update admin message
            bot.answer_callback_query(call.id, f"❌ File rejected!")
            
            # Edit the original approval message
            try:
                bot.edit_message_text(f"❌ **REJECTED**\n\nFile: `{file_name}`\nUser: `{user_id}`\nBy: Admin `{admin_id}`",
                                    call.message.chat.id, call.message.message_id,
                                    parse_mode='Markdown')
            except:
                pass
                
            logger.info(f"File rejected: {user_id}/{file_name} by {admin_id}")
        else:
            bot.answer_callback_query(call.id, "Error updating file status.", show_alert=True)
            
    except Exception as e:
        logger.error(f"Error in handle_reject_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error processing rejection.", show_alert=True)

def handle_quarantine_callback(call):
    """Admin decision on an auto-rejected file"""
    try:
        admin_id = call.from_user.id
        if admin_id not in admin_ids:
            bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
            return
        action, user_id_str, file_name = call.data.split('_', 2)
        user_id = int(user_id_str)
        _, path, meta_path = _quarantine_paths(user_id, file_name)
        if not os.path.exists(path):
            bot.answer_callback_query(call.id, "File is no longer available.", show_alert=True)
            return

        if action == 'qno':
            remove_quarantined(user_id, file_name)
            bot.answer_callback_query(call.id, "File kept rejected.")
            bot.edit_message_text(f"❌ **KEPT REJECTED**\n\nFile: `{file_name}`\nUser: `{user_id}`\nBy: Admin `{admin_id}`",
                                  call.message.chat.id, call.message.message_id)
            return

        bot.answer_callback_query(call.id, "Approving file...")
        with open(path, 'rb') as f: content = f.read()
        meta = {}
        if os.path.exists(meta_path):
            with open(meta_path, encoding='utf-8') as f: meta = json.load(f)
        origin = SimpleNamespace(
            from_user=SimpleNamespace(id=user_id),
            chat=SimpleNamespace(id=meta.get('chat_id', user_id)),
            message_id=meta.get('message_id')
        )
        file_ext = os.path.splitext(file_name)[1].lower()
        user_folder = get_user_folder(user_id)
        if file_ext == '.zip':
            done = handle_zip_file(content, file_name, origin, None, admin_id)
        else:
            target = os.path.join(user_folder, file_name)
            with open(target, 'wb') as f: f.write(content)
            handler = handle_js_file if file_ext == '.js' else handle_py_file
            done = handler(target, user_id, user_folder, file_name, origin, None, admin_id)

        if done:
            remove_quarantined(user_id, file_name)
            logger.warning(f"Quarantined file approved: {user_id}/{file_name} by {admin_id}")
            bot.edit_message_text(f"✅ **APPROVED BY ADMIN**\n\nFile: `{file_name}`\nUser: `{user_id}`\nBy: Admin `{admin_id}`",
                                  call.message.chat.id, call.message.message_id)
        else:
            bot.send_message(call.message.chat.id, f"❌ Could not approve `{file_name}`. Check logs.")
    except Exception as e:
        logger.error(f"Error in handle_quarantine_callback: {e}", exc_info=True)
        bot.send_message(call.message.chat.id, "❌ Error processing this file. Check logs.")

def handle_review_callback(call):
    """Handle review file callback (from pending list)"""
    try:
        admin_id = call.from_user.id
        if admin_id not in admin_ids:
            bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
            return
        
        # Extract user_id and file_name from callback data
        _, user_id_str, file_name = call.data.split('_', 2)
        user_id = int(user_id_str)
        
        # Get file info
        file_status = get_file_status(user_id, file_name)
        file_type = file_status.get('file_type', 'unknown')
        
        # Create review message with approve/reject buttons
        review_text = (
            f"📋 **File Review**\n\n"
            f"👤 **User ID:** `{user_id}`\n"
            f"📁 **File:** `{file_name}`\n"
            f"📊 **Type:** {file_type}\n"
            f"📋 **Status:** {file_status['status'].upper()}\n\n"
            f"**Choose action:**"
        )
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("✅ Approve", callback_data=f'approve_{user_id}_{file_name}'),
            types.InlineKeyboardButton("❌ Reject", callback_data=f'reject_{user_id}_{file_name}')
        )
        markup.add(types.InlineKeyboardButton("🔙 Back to Pending", callback_data='view_pending'))
        
        bot.answer_callback_query(call.id)
        bot.edit_message_text(review_text, call.message.chat.id, call.message.message_id,
                            reply_markup=markup, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Error in handle_review_callback: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error loading file review.", show_alert=True)

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user_id = call.from_user.id
    data = call.data
    logger.info(f"Callback: User={user_id}, Data='{data}'")

    if bot_locked and user_id not in admin_ids and data not in ['back_to_main', 'speed', 'stats', 'mpx_ai', 'uptime']:
        bot.answer_callback_query(call.id, "Bot locked by admin.", show_alert=True)
        return
    try:
        if data == 'upload':
            upload_callback(call)
        elif data == 'check_files':
            check_files_callback(call)
        elif data.startswith('file_'):
            file_control_callback(call)
        elif data.startswith('start_'):
            start_bot_callback(call)
        elif data.startswith('stop_'):
            stop_bot_callback(call)
        elif data.startswith('restart_'):
            restart_bot_callback(call)
        elif data.startswith('delete_'):
            delete_bot_callback(call)
        elif data.startswith('logs_'):
            logs_bot_callback(call)
        elif data.startswith('status_'):
            # ✅ NEW: Show file status details
            _, script_owner_id_str, file_name = data.split('_', 2)
            script_owner_id = int(script_owner_id_str)
            file_status = get_file_status(script_owner_id, file_name)
            
            status_text = "✅ **APPROVED**" if file_status['status'] == FILE_STATUS_APPROVED else \
                         "⏳ **PENDING**" if file_status['status'] == FILE_STATUS_PENDING else "❌ **REJECTED**"
            
            response = f"📋 **File Status:** {status_text}\n\n"
            response += f"📁 File: `{file_name}`\n"
            response += f"👤 User: `{script_owner_id}`\n"
            response += f"📊 Type: {file_status.get('file_type', 'unknown')}\n"
            
            if file_status['reviewed_by']:
                response += f"👮‍♂️ Reviewed by: Admin `{file_status['reviewed_by']}`\n"
                if file_status['review_time']:
                    try:
                        review_dt = datetime.fromisoformat(file_status['review_time'])
                        response += f"⏰ Review time: {review_dt.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    except:
                        response += f"⏰ Review time: {file_status['review_time']}\n"
            
            bot.answer_callback_query(call.id, response, show_alert=True)
            
        elif data == 'speed':
            speed_callback(call)
        elif data == 'back_to_main':
            back_to_main_callback(call)
        elif data.startswith('confirm_broadcast_'):
            handle_confirm_broadcast(call)
        elif data == 'cancel_broadcast':
            handle_cancel_broadcast(call)
        elif data == 'subscription':
            admin_required_callback(call, subscription_management_callback)
        elif data == 'stats':
            stats_callback(call)
        elif data == 'lock_bot':
            admin_required_callback(call, lock_bot_callback)
        elif data == 'unlock_bot':
            admin_required_callback(call, unlock_bot_callback)
        elif data == 'run_all_scripts':
            admin_required_callback(call, run_all_scripts_callback)
        elif data == 'broadcast':
            admin_required_callback(call, broadcast_init_callback)
        elif data == 'admin_panel':
            admin_required_callback(call, admin_panel_callback)
        elif data == 'add_admin':
            owner_required_callback(call, add_admin_init_callback)
        elif data == 'remove_admin':
            owner_required_callback(call, remove_admin_init_callback)
        elif data == 'list_admins':
            admin_required_callback(call, list_admins_callback)
        elif data == 'add_subscription':
            admin_required_callback(call, add_subscription_init_callback)
        elif data == 'remove_subscription':
            admin_required_callback(call, remove_subscription_init_callback)
        elif data == 'check_subscription':
            admin_required_callback(call, check_subscription_init_callback)
        elif data.startswith('acc_'):
            access_callback(call)
        elif data.startswith('dbm_'):
            dbm_callback(call)
        elif data.startswith('tok_'):
            tok_callback(call)
        elif data == 'mpx_ai':
            bot.answer_callback_query(call.id)
            bot.send_message(call.message.chat.id, "Please send your query using the /mpx command followed by your question.\nExample: `/mpx What is AI?`", parse_mode='Markdown')
        elif data == 'uptime':
            bot.answer_callback_query(call.id)
            uptime_str = get_uptime()
            bot.send_message(call.message.chat.id, f"Bot Uptime: `{uptime_str}`", parse_mode='Markdown')
            
        # ✅ NEW: File approval callbacks
        elif data.startswith('approve_'):
            handle_approve_callback(call)
        elif data.startswith('reject_'):
            handle_reject_callback(call)
        elif data.startswith('review_'):
            handle_review_callback(call)
        elif data.startswith('qok_') or data.startswith('qno_'):
            handle_quarantine_callback(call)
        elif data == 'view_pending':
            if user_id in admin_ids:
                _logic_view_pending(call.message, user_id)
                bot.answer_callback_query(call.id)
            else:
                bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
            
        else:
            bot.answer_callback_query(call.id, "Unknown action.")
            logger.warning(f"Unhandled callback data: {data} from user {user_id}")
    except Exception as e:
        logger.error(f"Error handling callback '{data}' for {user_id}: {e}", exc_info=True)
        try:
            bot.answer_callback_query(call.id, "Error processing request.", show_alert=True)
        except Exception as e_ans:
            logger.error(f"Failed to answer callback after error: {e_ans}")

def admin_required_callback(call, func_to_run):
    if call.from_user.id not in admin_ids:
        bot.answer_callback_query(call.id, "Admin permissions required.", show_alert=True)
        return
    func_to_run(call)

def owner_required_callback(call, func_to_run):
    if call.from_user.id != OWNER_ID:
        bot.answer_callback_query(call.id, "Owner permissions required.", show_alert=True)
        return
    func_to_run(call)

def upload_callback(call):
    user_id = call.from_user.id
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    if current_files >= file_limit:
        limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
        bot.answer_callback_query(call.id, f"File limit ({current_files}/{limit_str}) reached.", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, 
                    "Send your Python (`.py`), JS (`.js`), or ZIP (`.zip`) file.\n\n"
                    "⚠️ **Note:** All files require admin approval before running.")

def check_files_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    user_files_list = user_files.get(user_id, [])
    if not user_files_list:
        bot.answer_callback_query(call.id, "No files uploaded.", show_alert=True)
        try:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔙 Back to Main", callback_data='back_to_main'))
            bot.edit_message_text("Your files:\n\n(No files uploaded)", chat_id, call.message.message_id, reply_markup=markup)
        except Exception as e: logger.error(f"Error editing msg for empty file list: {e}")
        return
    bot.answer_callback_query(call.id)
    
    response = "📁 **Your Files:**\n\n"
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    for file_name, file_type in sorted(user_files_list):
        is_running = is_bot_running(user_id, file_name)
        file_status = get_file_status(user_id, file_name)
        
        status_icon = "🟢" if is_running else "⚪"
        approval_icon = "✅" if file_status['status'] == FILE_STATUS_APPROVED else \
                       "⏳" if file_status['status'] == FILE_STATUS_PENDING else "❌"
        
        btn_text = f"{approval_icon} {file_name} ({file_type}) - {'Running' if is_running else 'Stopped'}"
        markup.add(types.InlineKeyboardButton(btn_text, callback_data=f'file_{user_id}_{file_name}'))
        
        # Add to response text
        approval_text = "Approved" if file_status['status'] == FILE_STATUS_APPROVED else \
                       "Pending" if file_status['status'] == FILE_STATUS_PENDING else "Rejected"
        response += f"{approval_icon} `{file_name}` - {approval_text}\n"
    
    markup.add(types.InlineKeyboardButton("🔙 Back to Main", callback_data='back_to_main'))
    try:
        bot.edit_message_text(response, chat_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
    except telebot.apihelper.ApiTelegramException as e:
         if "message is not modified" in str(e): logger.warning("Msg not modified (files).")
         else: logger.error(f"Error editing msg for file list: {e}")
    except Exception as e: logger.error(f"Unexpected error editing msg for file list: {e}", exc_info=True)

def file_control_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            logger.warning(f"User {requesting_user_id} tried to access file '{file_name}' of user {script_owner_id} without permission.")
            bot.answer_callback_query(call.id, "You can only manage your own files.", show_alert=True)
            check_files_callback(call)
            return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "File not found.", show_alert=True)
            check_files_callback(call)
            return

        bot.answer_callback_query(call.id)
        is_running = is_bot_running(script_owner_id, file_name)
        file_status = get_file_status(script_owner_id, file_name)
        status_text = 'Running' if is_running else 'Stopped'
        file_type = next((f[1] for f in user_files_list if f[0] == file_name), '?')
        
        approval_status = f"✅ Approved" if file_status['status'] == FILE_STATUS_APPROVED else \
                         f"⏳ Pending" if file_status['status'] == FILE_STATUS_PENDING else f"❌ Rejected"
        
        try:
            bot.edit_message_text(
                f"📋 **File Controls**\n\n"
                f"📁 File: `{file_name}`\n"
                f"📊 Type: {file_type}\n"
                f"👤 User: `{script_owner_id}`\n"
                f"🔄 Status: {status_text}\n"
                f"📝 Approval: {approval_status}\n",
                call.message.chat.id, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_running),
                parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified (controls for {file_name})")
             else: raise
    except (ValueError, IndexError) as ve:
        logger.error(f"Error parsing file control callback: {ve}. Data: '{call.data}'")
        bot.answer_callback_query(call.id, "Error: Invalid action data.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in file_control_callback for data '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "An error occurred.", show_alert=True)

def start_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Start request: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")

        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "Permission denied to start this script.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "File not found.", show_alert=True); check_files_callback(call); return

        file_type = file_info[1]
        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)

        if not os.path.exists(file_path):
            bot.answer_callback_query(call.id, f"Error: File `{file_name}` missing! Re-upload.", show_alert=True)
            remove_user_file_db(script_owner_id, file_name); check_files_callback(call); return
        
        # ✅ NEW: Check if file is approved
        file_status = get_file_status(script_owner_id, file_name)
        if file_status['status'] != FILE_STATUS_APPROVED:
            bot.answer_callback_query(call.id, 
                                    f"File not approved yet! Status: {file_status['status']}", 
                                    show_alert=True)
            return

        if is_bot_running(script_owner_id, file_name):
            bot.answer_callback_query(call.id, f"Script '{file_name}' already running.", show_alert=True)
            try: bot.edit_message_reply_markup(chat_id_for_reply, call.message.message_id, reply_markup=create_control_buttons(script_owner_id, file_name, True))
            except Exception as e: logger.error(f"Error updating buttons (already running): {e}")
            return

        if not token_ready(script_owner_id, file_name, user_folder):
            bot.answer_callback_query(call.id)
            send_token_missing_prompt(chat_id_for_reply, script_owner_id, file_name)
            return

        bot.answer_callback_query(call.id, f"Attempting to start {file_name} for user {script_owner_id}...")

        if file_type == 'py':
            threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        else:
             bot.send_message(chat_id_for_reply, f"Error: Unknown file type '{file_type}' for '{file_name}'."); return

        time.sleep(1.5)
        is_now_running = is_bot_running(script_owner_id, file_name)
        status_text = 'Running' if is_now_running else 'Starting (or failed, check logs/replies)'
        try:
            bot.edit_message_text(
                f"Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: {status_text}",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_now_running), parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified after starting {file_name}")
             else: raise
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing start callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid start command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in start_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error starting script.", show_alert=True)
        try:
            _, script_owner_id_err_str, file_name_err = call.data.split('_', 2)
            script_owner_id_err = int(script_owner_id_err_str)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_control_buttons(script_owner_id_err, file_name_err, False))
        except Exception as e_btn: logger.error(f"Failed to update buttons after start error: {e_btn}")

def stop_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Stop request: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "File not found.", show_alert=True); check_files_callback(call); return

        file_type = file_info[1]
        script_key = f"{script_owner_id}_{file_name}"

        if not is_bot_running(script_owner_id, file_name):
            bot.answer_callback_query(call.id, f"Script '{file_name}' already stopped.", show_alert=True)
            try:
                 bot.edit_message_text(
                     f"Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: Stopped",
                     chat_id_for_reply, call.message.message_id,
                     reply_markup=create_control_buttons(script_owner_id, file_name, False), parse_mode='Markdown')
            except Exception as e: logger.error(f"Error updating buttons (already stopped): {e}")
            return

        bot.answer_callback_query(call.id, f"Stopping {file_name} for user {script_owner_id}...")
        process_info = bot_scripts.get(script_key)
        if process_info:
            kill_process_tree(process_info)
            if script_key in bot_scripts: del bot_scripts[script_key]; logger.info(f"Removed {script_key} from running after stop.")
        else: logger.warning(f"Script {script_key} running by psutil but not in bot_scripts dict.")

        try:
            bot.edit_message_text(
                f"Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: Stopped",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, False), parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified after stopping {file_name}")
             else: raise
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing stop callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid stop command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in stop_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error stopping script.", show_alert=True)

def restart_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Restart: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        file_info = next((f for f in user_files_list if f[0] == file_name), None)
        if not file_info:
            bot.answer_callback_query(call.id, "File not found.", show_alert=True); check_files_callback(call); return

        file_type = file_info[1]; user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name); script_key = f"{script_owner_id}_{file_name}"

        if not os.path.exists(file_path):
            bot.answer_callback_query(call.id, f"Error: File `{file_name}` missing! Re-upload.", show_alert=True)
            remove_user_file_db(script_owner_id, file_name)
            if script_key in bot_scripts: del bot_scripts[script_key]
            check_files_callback(call); return
        
        # ✅ NEW: Check if file is approved
        file_status = get_file_status(script_owner_id, file_name)
        if file_status['status'] != FILE_STATUS_APPROVED:
            bot.answer_callback_query(call.id, 
                                    f"File not approved yet! Status: {file_status['status']}", 
                                    show_alert=True)
            return

        bot.answer_callback_query(call.id, f"Restarting {file_name} for user {script_owner_id}...")
        if is_bot_running(script_owner_id, file_name):
            logger.info(f"Restart: Stopping existing {script_key}...")
            process_info = bot_scripts.get(script_key)
            if process_info: kill_process_tree(process_info)
            if script_key in bot_scripts: del bot_scripts[script_key]
            time.sleep(1.5)

        logger.info(f"Restart: Starting script {script_key}...")
        if file_type == 'py':
            threading.Thread(target=run_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        elif file_type == 'js':
            threading.Thread(target=run_js_script, args=(file_path, script_owner_id, user_folder, file_name, call.message)).start()
        else:
             bot.send_message(chat_id_for_reply, f"Unknown type '{file_type}' for '{file_name}'."); return

        time.sleep(1.5)
        is_now_running = is_bot_running(script_owner_id, file_name)
        status_text = 'Running' if is_now_running else 'Starting (or failed)'
        try:
            bot.edit_message_text(
                f"Controls for: `{file_name}` ({file_type}) of User `{script_owner_id}`\nStatus: {status_text}",
                chat_id_for_reply, call.message.message_id,
                reply_markup=create_control_buttons(script_owner_id, file_name, is_now_running), parse_mode='Markdown'
            )
        except telebot.apihelper.ApiTelegramException as e:
             if "message is not modified" in str(e): logger.warning(f"Msg not modified (restart {file_name})")
             else: raise
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing restart callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid restart command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in restart_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error restarting.", show_alert=True)
        try:
            _, script_owner_id_err_str, file_name_err = call.data.split('_', 2)
            script_owner_id_err = int(script_owner_id_err_str)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_control_buttons(script_owner_id_err, file_name_err, False))
        except Exception as e_btn: logger.error(f"Failed to update buttons after restart error: {e_btn}")

def delete_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Delete: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "File not found.", show_alert=True); check_files_callback(call); return

        bot.answer_callback_query(call.id, f"Deleting {file_name} for user {script_owner_id}...")
        script_key = f"{script_owner_id}_{file_name}"
        if is_bot_running(script_owner_id, file_name):
            logger.info(f"Delete: Stopping {script_key}...")
            process_info = bot_scripts.get(script_key)
            if process_info: kill_process_tree(process_info)
            if script_key in bot_scripts: del bot_scripts[script_key]
            time.sleep(0.5)

        user_folder = get_user_folder(script_owner_id)
        file_path = os.path.join(user_folder, file_name)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        deleted_disk = []
        if os.path.exists(file_path):
            try: os.remove(file_path); deleted_disk.append(file_name); logger.info(f"Deleted file: {file_path}")
            except OSError as e: logger.error(f"Error deleting {file_path}: {e}")
        if os.path.exists(log_path):
            try: os.remove(log_path); deleted_disk.append(os.path.basename(log_path)); logger.info(f"Deleted log: {log_path}")
            except OSError as e: logger.error(f"Error deleting log {log_path}: {e}")

        remove_user_file_db(script_owner_id, file_name)
        
        # ✅ NEW: Also remove from approvals table
        with DB_LOCK:
            conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
            c = conn.cursor()
            try:
                c.execute('DELETE FROM file_approvals WHERE user_id=? AND file_name=?', (script_owner_id, file_name))
                conn.commit()
                logger.info(f"Removed file approval record: {script_owner_id}/{file_name}")
            except Exception as e:
                logger.error(f"Error removing file approval: {e}")
            finally:
                conn.close()
        
        deleted_str = ", ".join(f"`{f}`" for f in deleted_disk) if deleted_disk else "associated files"
        try:
            bot.edit_message_text(
                f"Record `{file_name}` (User `{script_owner_id}`) and {deleted_str} deleted!\n"
                f"🗄 Its database is kept - re-host the same file name and it is restored automatically.",
                chat_id_for_reply, call.message.message_id, reply_markup=None, parse_mode='Markdown'
            )
        except Exception as e:
            logger.error(f"Error editing msg after delete: {e}")
            bot.send_message(chat_id_for_reply, f"Record `{file_name}` deleted.", parse_mode='Markdown')
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing delete callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid delete command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in delete_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error deleting.", show_alert=True)

def logs_bot_callback(call):
    try:
        _, script_owner_id_str, file_name = call.data.split('_', 2)
        script_owner_id = int(script_owner_id_str)
        requesting_user_id = call.from_user.id
        chat_id_for_reply = call.message.chat.id

        logger.info(f"Logs: Requester={requesting_user_id}, Owner={script_owner_id}, File='{file_name}'")
        if not (requesting_user_id == script_owner_id or requesting_user_id in admin_ids):
            bot.answer_callback_query(call.id, "Permission denied.", show_alert=True); return

        user_files_list = user_files.get(script_owner_id, [])
        if not any(f[0] == file_name for f in user_files_list):
            bot.answer_callback_query(call.id, "File not found.", show_alert=True); check_files_callback(call); return

        user_folder = get_user_folder(script_owner_id)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        if not os.path.exists(log_path):
            bot.answer_callback_query(call.id, f"No logs for '{file_name}'.", show_alert=True); return

        bot.answer_callback_query(call.id)
        try:
            log_content = ""; file_size = os.path.getsize(log_path)
            max_log_kb = 100; max_tg_msg = 3800
            if file_size == 0: log_content = "(Log empty)"
            elif file_size > max_log_kb * 1024:
                 with open(log_path, 'rb') as f: f.seek(-max_log_kb * 1024, os.SEEK_END); log_bytes = f.read()
                 log_content = log_bytes.decode('utf-8', errors='ignore')
                 log_content = f"(Last {max_log_kb} KB)\n...\n" + log_content
            else:
                 with open(log_path, 'r', encoding='utf-8', errors='ignore') as f: log_content = f.read()

            if len(log_content) > max_tg_msg:
                log_content = log_content[-max_tg_msg:]
                first_nl = log_content.find('\n')
                if first_nl != -1: log_content = "...\n" + log_content[first_nl+1:]
                else: log_content = "...\n" + log_content
            if not log_content.strip(): log_content = "(No visible content)"

            bot.send_message(chat_id_for_reply, f"Logs for `{file_name}` (User `{script_owner_id}`):\n```\n{log_content}\n```", parse_mode='Markdown')
        except Exception as e:
            logger.error(f"Error reading/sending log {log_path}: {e}", exc_info=True)
            bot.send_message(chat_id_for_reply, f"Error reading log for `{file_name}`.")
    except (ValueError, IndexError) as e:
        logger.error(f"Error parsing logs callback '{call.data}': {e}")
        bot.answer_callback_query(call.id, "Error: Invalid logs command.", show_alert=True)
    except Exception as e:
        logger.error(f"Error in logs_bot_callback for '{call.data}': {e}", exc_info=True)
        bot.answer_callback_query(call.id, "Error fetching logs.", show_alert=True)

def speed_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    start_cb_ping_time = time.time()
    try:
        bot.edit_message_text("Testing speed...", chat_id, call.message.message_id)
        bot.send_chat_action(chat_id, 'typing')
        response_time = round((time.time() - start_cb_ping_time) * 1000, 2)
        status = "Unlocked" if not bot_locked else "Locked"
        if user_id == OWNER_ID: user_level = "Owner"
        elif user_id in admin_ids: user_level = "Admin"
        elif user_id in user_subscriptions and user_subscriptions[user_id].get('expiry', datetime.min) > datetime.now(): user_level = "Premium"
        else: user_level = "Free User"
        
        speed_msg = (f"Bot Speed & Status:\n\nAPI Response Time: {response_time} ms\n"
                     f"Bot Status: {status}\n"
                     f"Your Level: {user_level}")
        
        # ✅ NEW: Add pending files count for admins
        if user_id in admin_ids:
            pending_count = get_pending_files_count()
            speed_msg += f"\n📋 Pending Files: {pending_count}"
            
        bot.answer_callback_query(call.id)
        bot.edit_message_text(speed_msg, chat_id, call.message.message_id, reply_markup=create_main_menu_inline(user_id))
    except Exception as e:
         logger.error(f"Error during speed test (cb): {e}", exc_info=True)
         bot.answer_callback_query(call.id, "Error in speed test.", show_alert=True)
         try: bot.edit_message_text("Main Menu", chat_id, call.message.message_id, reply_markup=create_main_menu_inline(user_id))
         except Exception: pass

def back_to_main_callback(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    file_limit = get_user_file_limit(user_id)
    current_files = get_user_file_count(user_id)
    limit_str = str(file_limit) if file_limit != float('inf') else "Unlimited"
    expiry_info = ""
    if user_id == OWNER_ID: user_status = "Owner"
    elif user_id in admin_ids: user_status = "Admin"
    elif user_id in user_subscriptions:
        expiry_date = user_subscriptions[user_id].get('expiry')
        if expiry_date and expiry_date > datetime.now():
            user_status = "Premium"; days_left = (expiry_date - datetime.now()).days
            expiry_info = f"\nSubscription expires in: {days_left} days"
        else: user_status = "Free User (Expired Sub)"
    else: user_status = "Free User"
    
    # ✅ NEW: Add pending files count for admins
    admin_info = ""
    if user_id in admin_ids:
        pending_count = get_pending_files_count()
        if pending_count > 0:
            admin_info = f"\n📋 Pending Files: {pending_count}"
    
    main_menu_text = (f"Welcome back, {call.from_user.first_name}!\n\nID: `{user_id}`\n"
                      f"Status: {user_status}{expiry_info}{admin_info}\nFiles: {current_files} / {limit_str}\n\n"
                      f"Use buttons or type commands.")
    try:
        bot.answer_callback_query(call.id)
        bot.edit_message_text(main_menu_text, chat_id, call.message.message_id,
                              reply_markup=create_main_menu_inline(user_id), parse_mode='Markdown')
    except telebot.apihelper.ApiTelegramException as e:
         if "message is not modified" in str(e): logger.warning("Msg not modified (back_to_main).")
         else: logger.error(f"API error on back_to_main: {e}")
    except Exception as e: logger.error(f"Error handling back_to_main: {e}", exc_info=True)

def subscription_management_callback(call):
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text("Subscription Management\nSelect action:",
                              call.message.chat.id, call.message.message_id, reply_markup=create_subscription_menu())
    except Exception as e: logger.error(f"Error showing sub menu: {e}")

def stats_callback(call):
    bot.answer_callback_query(call.id)
    _logic_statistics(call.message, call.from_user.id)
    try:
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id,
                                      reply_markup=create_main_menu_inline(call.from_user.id))
    except Exception as e:
        logger.error(f"Error updating menu after stats_callback: {e}")

def lock_bot_callback(call):
    global bot_locked; bot_locked = True
    logger.warning(f"Bot locked by Admin {call.from_user.id}")
    bot.answer_callback_query(call.id, "Bot locked.")
    try: bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_main_menu_inline(call.from_user.id))
    except Exception as e: logger.error(f"Error updating menu (lock): {e}")

def unlock_bot_callback(call):
    global bot_locked; bot_locked = False
    logger.warning(f"Bot unlocked by Admin {call.from_user.id}")
    bot.answer_callback_query(call.id, "Bot unlocked.")
    try: bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=create_main_menu_inline(call.from_user.id))
    except Exception as e: logger.error(f"Error updating menu (unlock): {e}")

def run_all_scripts_callback(call):
    _logic_run_all_scripts(call)

def broadcast_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Send message to broadcast.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_broadcast_message)

def process_broadcast_message(message):
    user_id = message.from_user.id
    if user_id not in admin_ids: bot.reply_to(message, "Not authorized."); return
    if message.text and message.text.lower() == '/cancel': bot.reply_to(message, "Broadcast cancelled."); return

    broadcast_content = message.text
    if not broadcast_content and not (message.photo or message.video or message.document or message.sticker or message.voice or message.audio):
         bot.reply_to(message, "Cannot broadcast empty message. Send text or media, or /cancel.")
         msg = bot.send_message(message.chat.id, "Send broadcast message or /cancel.")
         bot.register_next_step_handler(msg, process_broadcast_message)
         return

    target_count = len(active_users)
    markup = types.InlineKeyboardMarkup()
    markup.row(types.InlineKeyboardButton("✅ Confirm & Send", callback_data=f"confirm_broadcast_{message.message_id}"),
               types.InlineKeyboardButton("❌ Cancel", callback_data="cancel_broadcast"))

    preview_text = broadcast_content[:1000].strip() if broadcast_content else "(Media message)"
    bot.reply_to(message, f"Confirm Broadcast:\n\n```\n{preview_text}\n```\n"
                          f"To **{target_count}** users. Sure?", reply_markup=markup, parse_mode='Markdown')

def handle_confirm_broadcast(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    if user_id not in admin_ids: bot.answer_callback_query(call.id, "Admin only.", show_alert=True); return
    try:
        original_message = call.message.reply_to_message
        if not original_message: raise ValueError("Could not retrieve original message.")

        broadcast_text = None
        broadcast_photo_id = None
        broadcast_video_id = None

        if original_message.text:
            broadcast_text = original_message.text
        elif original_message.photo:
            broadcast_photo_id = original_message.photo[-1].file_id
        elif original_message.video:
            broadcast_video_id = original_message.video.file_id
        else:
            raise ValueError("Message has no text or supported media for broadcast.")

        bot.answer_callback_query(call.id, "Starting broadcast...")
        bot.edit_message_text(f"Broadcasting to {len(active_users)} users...",
                              chat_id, call.message.message_id, reply_markup=None)
        thread = threading.Thread(target=execute_broadcast, args=(
            broadcast_text, broadcast_photo_id, broadcast_video_id,
            original_message.caption if (broadcast_photo_id or broadcast_video_id) else None,
            chat_id))
        thread.start()
    except ValueError as ve:
        logger.error(f"Error retrieving msg for broadcast confirm: {ve}")
        bot.edit_message_text(f"Error starting broadcast: {ve}", chat_id, call.message.message_id, reply_markup=None)
    except Exception as e:
        logger.error(f"Error in handle_confirm_broadcast: {e}", exc_info=True)
        bot.edit_message_text("Unexpected error during broadcast confirm.", chat_id, call.message.message_id, reply_markup=None)

def handle_cancel_broadcast(call):
    bot.answer_callback_query(call.id, "Broadcast cancelled.")
    bot.delete_message(call.message.chat.id, call.message.message_id)
    if call.message.reply_to_message:
        try: bot.delete_message(call.message.chat.id, call.message.reply_to_message.message_id)
        except: pass

def execute_broadcast(broadcast_text, photo_id, video_id, caption, admin_chat_id):
    sent_count = 0; failed_count = 0; blocked_count = 0
    start_exec_time = time.time()
    users_to_broadcast = list(active_users); total_users = len(users_to_broadcast)
    logger.info(f"Executing broadcast to {total_users} users.")
    batch_size = 25; delay_batches = 1.5

    for i, user_id_bc in enumerate(users_to_broadcast):
        try:
            if broadcast_text:
                bot.send_message(user_id_bc, broadcast_text, parse_mode='Markdown')
            elif photo_id:
                bot.send_photo(user_id_bc, photo_id, caption=caption, parse_mode='Markdown' if caption else None)
            elif video_id:
                bot.send_video(user_id_bc, video_id, caption=caption, parse_mode='Markdown' if caption else None)
            sent_count += 1
        except telebot.apihelper.ApiTelegramException as e:
            err_desc = str(e).lower()
            if any(s in err_desc for s in ["bot was blocked", "user is deactivated", "chat not found", "kicked from", "restricted"]):
                logger.warning(f"Broadcast failed to {user_id_bc}: User blocked/inactive.")
                blocked_count += 1
            elif "flood control" in err_desc or "too many requests" in err_desc:
                retry_after = 5; match = re.search(r"retry after (\d+)", err_desc)
                if match: retry_after = int(match.group(1)) + 1
                logger.warning(f"Flood control. Sleeping {retry_after}s...")
                time.sleep(retry_after)
                try:
                    if broadcast_text: bot.send_message(user_id_bc, broadcast_text, parse_mode='Markdown')
                    elif photo_id: bot.send_photo(user_id_bc, photo_id, caption=caption, parse_mode='Markdown' if caption else None)
                    elif video_id: bot.send_video(user_id_bc, video_id, caption=caption, parse_mode='Markdown' if caption else None)
                    sent_count += 1
                except Exception as e_retry: logger.error(f"Broadcast retry failed to {user_id_bc}: {e_retry}"); failed_count +=1
            else: logger.error(f"Broadcast failed to {user_id_bc}: {e}"); failed_count += 1
        except Exception as e: logger.error(f"Unexpected error broadcasting to {user_id_bc}: {e}"); failed_count += 1

        if (i + 1) % batch_size == 0 and i < total_users - 1:
            logger.info(f"Broadcast batch {i//batch_size + 1} sent. Sleeping {delay_batches}s...")
            time.sleep(delay_batches)
        elif i % 5 == 0: time.sleep(0.2)

    duration = round(time.time() - start_exec_time, 2)
    result_msg = (f"Broadcast Complete!\n\nSent: {sent_count}\nFailed: {failed_count}\n"
                  f"Blocked/Inactive: {blocked_count}\nTargets: {total_users}\nDuration: {duration}s")
    logger.info(result_msg)
    try: bot.send_message(admin_chat_id, result_msg)
    except Exception as e: logger.error(f"Failed to send broadcast result to admin {admin_chat_id}: {e}")

def admin_panel_callback(call):
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_text("Admin Panel\nManage admins (Owner actions may be restricted).",
                              call.message.chat.id, call.message.message_id, reply_markup=create_admin_panel())
    except Exception as e: logger.error(f"Error showing admin panel: {e}")

def add_admin_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Enter User ID to promote to Admin.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_add_admin_id)

def process_add_admin_id(message):
    owner_id_check = message.from_user.id
    if owner_id_check != OWNER_ID: bot.reply_to(message, "Owner only."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Admin promotion cancelled."); return
    try:
        new_admin_id = int(message.text.strip())
        if new_admin_id <= 0: raise ValueError("ID must be positive")
        if new_admin_id == OWNER_ID: bot.reply_to(message, "Owner is already Owner."); return
        if new_admin_id in admin_ids: bot.reply_to(message, f"User `{new_admin_id}` already Admin."); return
        add_admin_db(new_admin_id)
        logger.warning(f"Admin {new_admin_id} added by Owner {owner_id_check}.")
        bot.reply_to(message, f"User `{new_admin_id}` promoted to Admin.")
        try: bot.send_message(new_admin_id, "Congrats! You are now an Admin.")
        except Exception as e: logger.error(f"Failed to notify new admin {new_admin_id}: {e}")
    except ValueError:
        bot.reply_to(message, "Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "Enter User ID to promote or /cancel.")
        bot.register_next_step_handler(msg, process_add_admin_id)
    except Exception as e: logger.error(f"Error processing add admin: {e}", exc_info=True); bot.reply_to(message, "Error.")

def remove_admin_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Enter User ID of Admin to remove.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_remove_admin_id)

def process_remove_admin_id(message):
    owner_id_check = message.from_user.id
    if owner_id_check != OWNER_ID: bot.reply_to(message, "Owner only."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Admin removal cancelled."); return
    try:
        admin_id_remove = int(message.text.strip())
        if admin_id_remove <= 0: raise ValueError("ID must be positive")
        if admin_id_remove == OWNER_ID: bot.reply_to(message, "Owner cannot remove self."); return
        if admin_id_remove not in admin_ids: bot.reply_to(message, f"User `{admin_id_remove}` not Admin."); return
        if remove_admin_db(admin_id_remove):
            logger.warning(f"Admin {admin_id_remove} removed by Owner {owner_id_check}.")
            bot.reply_to(message, f"Admin `{admin_id_remove}` removed.")
            try: bot.send_message(admin_id_remove, "You are no longer an Admin.")
            except Exception as e: logger.error(f"Failed to notify removed admin {admin_id_remove}: {e}")
        else: bot.reply_to(message, f"Failed to remove admin `{admin_id_remove}`. Check logs.")
    except ValueError:
        bot.reply_to(message, "Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "Enter Admin ID to remove or /cancel.")
        bot.register_next_step_handler(msg, process_remove_admin_id)
    except Exception as e: logger.error(f"Error processing remove admin: {e}", exc_info=True); bot.reply_to(message, "Error.")

def list_admins_callback(call):
    bot.answer_callback_query(call.id)
    try:
        admin_list_str = "\n".join(f"- `{aid}` {'(Owner)' if aid == OWNER_ID else ''}" for aid in sorted(list(admin_ids)))
        if not admin_list_str: admin_list_str = "(No Owner/Admins configured!)"
        bot.edit_message_text(f"Current Admins:\n\n{admin_list_str}", call.message.chat.id,
                              call.message.message_id, reply_markup=create_admin_panel(), parse_mode='Markdown')
    except Exception as e: logger.error(f"Error listing admins: {e}")

def add_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Enter User ID & days (e.g., `12345678 30`).\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_add_subscription_details)

def process_add_subscription_details(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids: bot.reply_to(message, "Not authorized."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Sub add cancelled."); return
    try:
        parts = message.text.split();
        if len(parts) != 2: raise ValueError("Incorrect format")
        sub_user_id = int(parts[0].strip()); days = int(parts[1].strip())
        if sub_user_id <= 0 or days <= 0: raise ValueError("User ID/days must be positive")

        current_expiry = user_subscriptions.get(sub_user_id, {}).get('expiry')
        start_date_new_sub = datetime.now()
        if current_expiry and current_expiry > start_date_new_sub: start_date_new_sub = current_expiry
        new_expiry = start_date_new_sub + timedelta(days=days)
        save_subscription(sub_user_id, new_expiry)

        logger.info(f"Sub for {sub_user_id} by admin {admin_id_check}. Expiry: {new_expiry:%Y-%m-%d}")
        bot.reply_to(message, f"Sub for `{sub_user_id}` by {days} days.\nNew expiry: {new_expiry:%Y-%m-%d}")
        try: bot.send_message(sub_user_id, f"Sub activated/extended by {days} days! Expires: {new_expiry:%Y-%m-%d}.")
        except Exception as e: logger.error(f"Failed to notify {sub_user_id} of new sub: {e}")
    except ValueError as e:
        bot.reply_to(message, f"Invalid: {e}. Format: `ID days` or /cancel.")
        msg = bot.send_message(message.chat.id, "Enter User ID & days, or /cancel.")
        bot.register_next_step_handler(msg, process_add_subscription_details)
    except Exception as e: logger.error(f"Error processing add sub: {e}", exc_info=True); bot.reply_to(message, "Error.")

def remove_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Enter User ID to remove sub.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_remove_subscription_id)

def process_remove_subscription_id(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids: bot.reply_to(message, "Not authorized."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Sub removal cancelled."); return
    try:
        sub_user_id_remove = int(message.text.strip())
        if sub_user_id_remove <= 0: raise ValueError("ID must be positive")
        if sub_user_id_remove not in user_subscriptions:
            bot.reply_to(message, f"User `{sub_user_id_remove}` no active sub in memory."); return
        remove_subscription_db(sub_user_id_remove)
        logger.warning(f"Sub removed for {sub_user_id_remove} by admin {admin_id_check}.")
        bot.reply_to(message, f"Sub for `{sub_user_id_remove}` removed.")
        try: bot.send_message(sub_user_id_remove, "Your subscription removed by admin.")
        except Exception as e: logger.error(f"Failed to notify {sub_user_id_remove} of sub removal: {e}")
    except ValueError:
        bot.reply_to(message, "Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "Enter User ID to remove sub from, or /cancel.")
        bot.register_next_step_handler(msg, process_remove_subscription_id)
    except Exception as e: logger.error(f"Error processing remove sub: {e}", exc_info=True); bot.reply_to(message, "Error.")

def check_subscription_init_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Enter User ID to check sub.\n/cancel to abort.")
    bot.register_next_step_handler(msg, process_check_subscription_id)

def process_check_subscription_id(message):
    admin_id_check = message.from_user.id
    if admin_id_check not in admin_ids: bot.reply_to(message, "Not authorized."); return
    if message.text.lower() == '/cancel': bot.reply_to(message, "Sub check cancelled."); return
    try:
        sub_user_id_check = int(message.text.strip())
        if sub_user_id_check <= 0: raise ValueError("ID must be positive")
        if sub_user_id_check in user_subscriptions:
            expiry_dt = user_subscriptions[sub_user_id_check].get('expiry')
            if expiry_dt:
                if expiry_dt > datetime.now():
                    days_left = (expiry_dt - datetime.now()).days
                    bot.reply_to(message, f"User `{sub_user_id_check}` active sub.\nExpires: {expiry_dt:%Y-%m-%d %H:%M:%S} ({days_left} days left).")
                else:
                    bot.reply_to(message, f"User `{sub_user_id_check}` expired sub (On: {expiry_dt:%Y-%m-%d %H:%M:%S}).")
                    remove_subscription_db(sub_user_id_check)
            else: bot.reply_to(message, f"User `{sub_user_id_check}` in sub list, but expiry missing. Re-add if needed.")
        else: bot.reply_to(message, f"User `{sub_user_id_check}` no active sub record.")
    except ValueError:
        bot.reply_to(message, "Invalid ID. Send numerical ID or /cancel.")
        msg = bot.send_message(message.chat.id, "Enter User ID to check, or /cancel.")
        bot.register_next_step_handler(msg, process_check_subscription_id)
    except Exception as e: logger.error(f"Error processing check sub: {e}", exc_info=True); bot.reply_to(message, "Error.")

def cleanup():
    logger.warning("Shutdown. Cleaning up processes...")
    script_keys_to_stop = list(bot_scripts.keys())
    if not script_keys_to_stop: logger.info("No scripts running. Exiting."); return
    logger.info(f"Stopping {len(script_keys_to_stop)} scripts...")
    for key in script_keys_to_stop:
        if key in bot_scripts: logger.info(f"Stopping: {key}"); kill_process_tree(bot_scripts[key])
        else: logger.info(f"Script {key} already removed.")
    logger.warning("Cleanup finished.")
atexit.register(cleanup)

if __name__ == '__main__':
    logger.info("="*40 + "\nBot Starting Up...\n" + f"Python: {sys.version.split()[0]}\n" +
                f"Base Dir: {BASE_DIR}\nUpload Dir: {UPLOAD_BOTS_DIR}\n" +
                f"Data Dir: {IROTECH_DIR}\nOwner ID: {OWNER_ID}\nAdmins: {admin_ids}\n" +
                f"Start Time: {BOT_START_TIME}" + "="*40)
    keep_alive()
    logger.info("Starting polling...")
    while True:
        try:
            bot.infinity_polling(logger_level=logging.INFO, timeout=60, long_polling_timeout=30)
        except requests.exceptions.ReadTimeout: logger.warning("Polling ReadTimeout. Restarting in 5s..."); time.sleep(5)
        except requests.exceptions.ConnectionError as ce: logger.error(f"Polling ConnectionError: {ce}. Retrying in 15s..."); time.sleep(15)
        except Exception as e:
            logger.critical(f"Unrecoverable polling error: {e}", exc_info=True)
            logger.info("Restarting polling in 30s due to critical error..."); time.sleep(30)
        finally: logger.warning("Polling attempt finished. Will restart if in loop."); time.sleep(1)
