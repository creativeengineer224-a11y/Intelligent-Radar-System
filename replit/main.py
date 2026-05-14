"""
HUSSEIN Smart Radar Guard — Replit Cloud Bot
Receives radar data from local reader via HTTP, sends Telegram alerts.

Deploy on Replit → copy this folder → Run.
"""

import asyncio
import threading
import logging
from datetime import datetime
from collections import deque

from flask import Flask, request, jsonify
from telegram import BotCommand, Update
from telegram.ext import Application, CommandHandler, ContextTypes

from config import *
from classifier import ThreatClassifier, ThreatLevel, BehaviorType, THREAT_EMOJI, BEHAVIOR_TEXT

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

flask_app = Flask(__name__)

# Telegram app and event loop shared between threads
_tg_app: Application | None = None
_event_loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()


# ═══════════════════════════════════════════════════════════════════════════════
#  Shared State
# ═══════════════════════════════════════════════════════════════════════════════

class SystemState:
    def __init__(self):
        self._lock     = threading.Lock()
        self.angle     = 0
        self.distance  = 400
        self.threat    = ThreatLevel.SAFE
        self.behavior  = BehaviorType.NONE
        self.events: deque = deque(maxlen=100)
        self.start_time = datetime.now()
        self.arduino_online = False

    def update(self, angle, distance, threat, behavior) -> bool:
        with self._lock:
            changed       = threat != self.threat
            self.angle    = angle
            self.distance = distance
            self.threat   = threat
            self.behavior = behavior
            self.arduino_online = True
            if threat != ThreatLevel.SAFE or changed:
                self.events.append({
                    "time":     datetime.now().strftime("%H:%M:%S"),
                    "date":     datetime.now().strftime("%Y-%m-%d"),
                    "angle":    angle,
                    "distance": distance,
                    "threat":   threat.value,
                    "behavior": behavior.value,
                })
            return changed

    def snapshot(self):
        with self._lock:
            uptime = str(datetime.now() - self.start_time).split(".")[0]
            return dict(
                angle=self.angle, distance=self.distance,
                threat=self.threat, behavior=self.behavior,
                uptime=uptime, arduino=self.arduino_online,
            )

    def last_event(self):
        with self._lock:
            return self.events[-1] if self.events else None

    def recent_events(self, n=5):
        with self._lock:
            return list(self.events)[-n:]


state      = SystemState()
classifier = ThreatClassifier()


# ═══════════════════════════════════════════════════════════════════════════════
#  Telegram Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _alert_text(angle, distance, threat, behavior) -> str:
    emoji    = THREAT_EMOJI.get(threat, "❓")
    beh_text = BEHAVIOR_TEXT.get(behavior, "")
    lines = [
        f"{emoji} *{threat.value} ALERT* — {SYSTEM_NAME}",
        f"📡 Angle: `{angle}°`",
        f"📏 Distance: `{distance} cm`",
        f"🕒 Time: `{datetime.now().strftime('%H:%M:%S')}`",
    ]
    if beh_text:
        lines.append(f"🎯 Behavior: {beh_text}")
    return "\n".join(lines)


def schedule_send(text: str):
    if _tg_app is None:
        return
    async def _do():
        try:
            await _tg_app.bot.send_message(
                chat_id=TELEGRAM_CHAT_ID, text=text, parse_mode="Markdown"
            )
        except Exception as e:
            log.warning(f"Telegram error: {e}")
    asyncio.run_coroutine_threadsafe(_do(), _event_loop)


# ═══════════════════════════════════════════════════════════════════════════════
#  Flask API  (receives data from local reader)
# ═══════════════════════════════════════════════════════════════════════════════

@flask_app.route("/radar", methods=["POST"])
def radar_endpoint():
    data = request.get_json(silent=True)
    if not data or data.get("api_key") != API_KEY:
        return jsonify({"error": "unauthorized"}), 401

    try:
        angle    = int(data["angle"])
        distance = int(data["distance"])
        threat   = ThreatLevel(data["threat"])
        behavior = BehaviorType(data["behavior"])
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400

    changed = state.update(angle, distance, threat, behavior)

    if changed and threat != ThreatLevel.SAFE:
        schedule_send(_alert_text(angle, distance, threat, behavior))
        log.info(f"ALERT | {threat.value} | {distance}cm | {angle}°")

    return jsonify({"ok": True, "threat": threat.value})


@flask_app.route("/health", methods=["GET"])
def health():
    snap = state.snapshot()
    return jsonify({
        "status": "online",
        "system": SYSTEM_NAME,
        "threat": snap["threat"].value,
        "uptime": snap["uptime"],
    })


# ═══════════════════════════════════════════════════════════════════════════════
#  Telegram Command Handlers
# ═══════════════════════════════════════════════════════════════════════════════

async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    snap   = state.snapshot()
    threat = snap["threat"]
    emoji  = THREAT_EMOJI.get(threat, "❓")
    beh    = snap["behavior"].value if isinstance(snap["behavior"], BehaviorType) else snap["behavior"]
    ard    = "✅ Online" if snap["arduino"] else "❌ Offline"
    await update.message.reply_text(
        f"📊 *System Status* — {SYSTEM_NAME}\n"
        f"{emoji} Threat: `{threat.value}`\n"
        f"📡 Angle: `{snap['angle']}°`\n"
        f"📏 Distance: `{snap['distance']} cm`\n"
        f"🎯 Behavior: `{beh}`\n"
        f"🔌 Arduino: `{ard}`\n"
        f"⏱ Uptime: `{snap['uptime']}`",
        parse_mode="Markdown",
    )


async def cmd_distance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    snap = state.snapshot()
    await update.message.reply_text(
        f"📏 *Latest Reading*\n"
        f"Distance: `{snap['distance']} cm`\n"
        f"Angle: `{snap['angle']}°`\n"
        f"Time: `{datetime.now().strftime('%H:%M:%S')}`",
        parse_mode="Markdown",
    )


async def cmd_last_alert(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ev = state.last_event()
    if not ev:
        await update.message.reply_text("ℹ️ No alerts recorded yet.")
        return
    emoji = THREAT_EMOJI.get(ThreatLevel(ev["threat"]), "❓")
    await update.message.reply_text(
        f"🕐 *Last Alert*\n"
        f"{emoji} Threat: `{ev['threat']}`\n"
        f"📡 Angle: `{ev['angle']}°`\n"
        f"📏 Distance: `{ev['distance']} cm`\n"
        f"🎯 Behavior: `{ev['behavior']}`\n"
        f"📅 `{ev['date']}` 🕒 `{ev['time']}`",
        parse_mode="Markdown",
    )


async def cmd_system_info(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    snap   = state.snapshot()
    events = state.recent_events(5)
    lines  = []
    for ev in reversed(events):
        emoji = THREAT_EMOJI.get(ThreatLevel(ev["threat"]), "❓")
        lines.append(f"  {emoji} [{ev['time']}] {ev['threat']} @ {ev['distance']}cm / {ev['angle']}°")
    events_str = "\n".join(lines) if lines else "  No events yet"
    ard = "✅ Online" if snap["arduino"] else "❌ Offline"
    await update.message.reply_text(
        f"🖥 *{SYSTEM_NAME}*\n"
        f"👷 Creator: `{CREATOR}`\n"
        f"──────────────────\n"
        f"📡 `{snap['angle']}°`  📏 `{snap['distance']} cm`\n"
        f"⚡ Threat: `{snap['threat'].value}`\n"
        f"🔌 Arduino: `{ard}`\n"
        f"⏱ Uptime: `{snap['uptime']}`\n"
        f"──────────────────\n"
        f"📋 *Recent Events:*\n{events_str}",
        parse_mode="Markdown",
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Telegram Thread
# ═══════════════════════════════════════════════════════════════════════════════

async def _run_bot():
    global _tg_app
    _tg_app = Application.builder().token(TELEGRAM_TOKEN).build()

    _tg_app.add_handler(CommandHandler("status",      cmd_status))
    _tg_app.add_handler(CommandHandler("distance",    cmd_distance))
    _tg_app.add_handler(CommandHandler("last_alert",  cmd_last_alert))
    _tg_app.add_handler(CommandHandler("system_info", cmd_system_info))

    await _tg_app.bot.set_my_commands([
        BotCommand("status",      "Current system status"),
        BotCommand("distance",    "Latest sensor reading"),
        BotCommand("last_alert",  "Last recorded alert"),
        BotCommand("system_info", "Full system information"),
    ])

    await _tg_app.initialize()
    await _tg_app.start()

    await _tg_app.bot.send_message(
        chat_id=TELEGRAM_CHAT_ID,
        text=f"✅ *{SYSTEM_NAME}* — System Online\n🕒 `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`",
        parse_mode="Markdown",
    )
    log.info(f"✅ {SYSTEM_NAME} — Telegram bot started")

    await _tg_app.updater.start_polling(drop_pending_updates=True)
    await asyncio.Event().wait()   # run forever


def _telegram_thread():
    asyncio.set_event_loop(_event_loop)
    _event_loop.run_until_complete(_run_bot())


# ═══════════════════════════════════════════════════════════════════════════════
#  Entry Point
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    threading.Thread(target=_telegram_thread, daemon=True, name="TelegramBot").start()
    log.info("🚀 Flask API starting on port 8080…")
    flask_app.run(host="0.0.0.0", port=8080)
