"""
HUSSEIN Smart Radar Guard — Single File Version for Replit
Just paste this entire file into main.py on Replit and click Run.
"""

import asyncio
import threading
import logging
from datetime import datetime
from collections import deque
from enum import Enum
from flask import Flask, request, jsonify
from telegram import BotCommand, Update
from telegram.ext import Application, CommandHandler, ContextTypes

# ═══════════════════════ CONFIG ════════════════════════════════════════════════
TELEGRAM_TOKEN   = "8722022335:AAEqmaY687sSfgw4_uWdPV2S8oNSC6wGYPs"
TELEGRAM_CHAT_ID = "8417970062"
API_KEY          = "hussein_radar_2024"
SYSTEM_NAME      = "HUSSEIN Smart Radar Guard"
CREATOR          = "ENG.HUSSEIN"

THRESHOLD_WARNING  = 150
THRESHOLD_DANGER   = 80
THRESHOLD_CRITICAL = 40
BEHAVIOR_WINDOW    = 8
APPROACH_DELTA     = 15

# ═══════════════════════ CLASSIFIER ════════════════════════════════════════════
class ThreatLevel(Enum):
    SAFE     = "SAFE"
    WARNING  = "WARNING"
    DANGER   = "DANGER"
    CRITICAL = "CRITICAL"

class BehaviorType(Enum):
    NONE        = "NONE"
    APPROACHING = "APPROACHING"
    LEAVING     = "LEAVING"
    STABLE      = "STABLE"

THREAT_EMOJI = {
    ThreatLevel.SAFE:     "✅",
    ThreatLevel.WARNING:  "⚠️",
    ThreatLevel.DANGER:   "🚨",
    ThreatLevel.CRITICAL: "🛑",
}

BEHAVIOR_TEXT = {
    BehaviorType.APPROACHING: "🔴 Object approaching!",
    BehaviorType.LEAVING:     "🟢 Object moving away",
    BehaviorType.STABLE:      "🟡 Stable presence",
    BehaviorType.NONE:        "",
}

class ThreatClassifier:
    def __init__(self):
        self._h = deque(maxlen=BEHAVIOR_WINDOW)

    def classify(self, d: int) -> ThreatLevel:
        if d > THRESHOLD_WARNING:  return ThreatLevel.SAFE
        if d > THRESHOLD_DANGER:   return ThreatLevel.WARNING
        if d > THRESHOLD_CRITICAL: return ThreatLevel.DANGER
        return ThreatLevel.CRITICAL

    def behavior(self, d: int) -> BehaviorType:
        self._h.append(d)
        if len(self._h) < 4: return BehaviorType.NONE
        delta = self._h[0] - self._h[-1]
        if delta >  APPROACH_DELTA: return BehaviorType.APPROACHING
        if delta < -APPROACH_DELTA: return BehaviorType.LEAVING
        return BehaviorType.STABLE

# ═══════════════════════ STATE ══════════════════════════════════════════════════
class SystemState:
    def __init__(self):
        self._lock      = threading.Lock()
        self.angle      = 0
        self.distance   = 400
        self.threat     = ThreatLevel.SAFE
        self.behavior   = BehaviorType.NONE
        self.events     = deque(maxlen=100)
        self.start_time = datetime.now()
        self.arduino    = False

    def update(self, angle, distance, threat, behavior) -> bool:
        with self._lock:
            changed       = threat != self.threat
            self.angle    = angle
            self.distance = distance
            self.threat   = threat
            self.behavior = behavior
            self.arduino  = True
            if threat != ThreatLevel.SAFE or changed:
                self.events.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "angle": angle, "distance": distance,
                    "threat": threat.value, "behavior": behavior.value,
                })
            return changed

    def snapshot(self):
        with self._lock:
            return dict(
                angle=self.angle, distance=self.distance,
                threat=self.threat, behavior=self.behavior,
                uptime=str(datetime.now() - self.start_time).split(".")[0],
                arduino=self.arduino,
            )

    def last_event(self):
        with self._lock:
            return self.events[-1] if self.events else None

    def recent_events(self, n=5):
        with self._lock:
            return list(self.events)[-n:]

# ═══════════════════════ SETUP ══════════════════════════════════════════════════
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log       = logging.getLogger(__name__)
flask_app = Flask(__name__)
state     = SystemState()
clf       = ThreatClassifier()

_tg_app   = None
_ev_loop  = asyncio.new_event_loop()

# ═══════════════════════ TELEGRAM HELPERS ══════════════════════════════════════
def _alert_text(angle, distance, threat, behavior):
    lines = [
        f"{THREAT_EMOJI[threat]} *{threat.value} ALERT* — {SYSTEM_NAME}",
        f"📡 Angle: `{angle}°`",
        f"📏 Distance: `{distance} cm`",
        f"🕒 Time: `{datetime.now().strftime('%H:%M:%S')}`",
    ]
    bt = BEHAVIOR_TEXT.get(behavior, "")
    if bt: lines.append(f"🎯 Behavior: {bt}")
    return "\n".join(lines)

def schedule_send(text):
    if not _tg_app: return
    async def _do():
        try:
            await _tg_app.bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=text, parse_mode="Markdown")
        except Exception as e:
            log.warning(f"TG error: {e}")
    asyncio.run_coroutine_threadsafe(_do(), _ev_loop)

# ═══════════════════════ FLASK API ═════════════════════════════════════════════
@flask_app.route("/radar", methods=["POST"])
def radar():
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

@flask_app.route("/health")
def health():
    s = state.snapshot()
    return jsonify({"status": "online", "system": SYSTEM_NAME, "threat": s["threat"].value})

# ═══════════════════════ TELEGRAM COMMANDS ═════════════════════════════════════
async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s = state.snapshot()
    e = THREAT_EMOJI.get(s["threat"], "❓")
    b = s["behavior"].value if isinstance(s["behavior"], BehaviorType) else s["behavior"]
    await update.message.reply_text(
        f"📊 *Status* — {SYSTEM_NAME}\n"
        f"{e} Threat: `{s['threat'].value}`\n"
        f"📡 Angle: `{s['angle']}°`  📏 Dist: `{s['distance']} cm`\n"
        f"🎯 Behavior: `{b}`\n"
        f"🔌 Arduino: `{'✅ Online' if s['arduino'] else '❌ Offline'}`\n"
        f"⏱ Uptime: `{s['uptime']}`",
        parse_mode="Markdown",
    )

async def cmd_distance(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s = state.snapshot()
    await update.message.reply_text(
        f"📏 *Latest Reading*\nDistance: `{s['distance']} cm`\nAngle: `{s['angle']}°`\n"
        f"Time: `{datetime.now().strftime('%H:%M:%S')}`", parse_mode="Markdown",
    )

async def cmd_last_alert(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ev = state.last_event()
    if not ev:
        await update.message.reply_text("ℹ️ No alerts recorded yet.")
        return
    emoji = THREAT_EMOJI.get(ThreatLevel(ev["threat"]), "❓")
    await update.message.reply_text(
        f"🕐 *Last Alert*\n{emoji} `{ev['threat']}`\n"
        f"📡 `{ev['angle']}°`  📏 `{ev['distance']} cm`\n"
        f"🎯 `{ev['behavior']}`\n📅 `{ev['date']}` 🕒 `{ev['time']}`",
        parse_mode="Markdown",
    )

async def cmd_system_info(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    s      = state.snapshot()
    events = state.recent_events(5)
    lines  = [
        f"  {THREAT_EMOJI.get(ThreatLevel(e['threat']), '❓')} [{e['time']}] "
        f"{e['threat']} @ {e['distance']}cm / {e['angle']}°"
        for e in reversed(events)
    ] or ["  No events yet"]
    await update.message.reply_text(
        f"🖥 *{SYSTEM_NAME}*\n👷 `{CREATOR}`\n──────────────\n"
        f"📡 `{s['angle']}°`  📏 `{s['distance']} cm`\n"
        f"⚡ `{s['threat'].value}`  ⏱ `{s['uptime']}`\n"
        f"🔌 `{'✅ Online' if s['arduino'] else '❌ Offline'}`\n"
        f"──────────────\n📋 *Recent:*\n" + "\n".join(lines),
        parse_mode="Markdown",
    )

# ═══════════════════════ BOT THREAD ════════════════════════════════════════════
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
    log.info(f"✅ {SYSTEM_NAME} — Bot started")
    await _tg_app.updater.start_polling(drop_pending_updates=True)
    await asyncio.Event().wait()

def _bot_thread():
    asyncio.set_event_loop(_ev_loop)
    _ev_loop.run_until_complete(_run_bot())

# ═══════════════════════ MAIN ═══════════════════════════════════════════════════
if __name__ == "__main__":
    threading.Thread(target=_bot_thread, daemon=True, name="TelegramBot").start()
    log.info("Flask starting on port 8080...")
    flask_app.run(host="0.0.0.0", port=8080)
