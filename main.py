"""
HUSSEIN Smart Radar Guard — Desktop Intelligence Layer
Reads Arduino serial data, classifies threats, and controls a Telegram bot.

Run:
    python main.py

Stop:
    Ctrl+C  (sends ⛔ Offline message before exiting)
"""

import asyncio
import threading
import logging
import time
from datetime import datetime
from collections import deque

import serial
from telegram import BotCommand, Update
from telegram.ext import Application, CommandHandler, ContextTypes

import config
from classifier import ThreatClassifier, ThreatLevel, BehaviorType, THREAT_EMOJI, BEHAVIOR_TEXT

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("radar_events.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
#  Shared State
# ═══════════════════════════════════════════════════════════════════════════════

class SystemState:
    def __init__(self):
        self._lock        = threading.Lock()
        self.angle        = 0
        self.distance     = 400
        self.threat       = ThreatLevel.SAFE
        self.behavior     = BehaviorType.NONE
        self.events: deque = deque(maxlen=100)
        self.start_time   = datetime.now()
        self.running      = True
        self.serial_ok    = False

    def update(self, angle: int, distance: int,
               threat: ThreatLevel, behavior: BehaviorType) -> bool:
        """Update state; returns True when threat level changed."""
        with self._lock:
            changed        = threat != self.threat
            self.angle     = angle
            self.distance  = distance
            self.threat    = threat
            self.behavior  = behavior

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

    def snapshot(self) -> dict:
        with self._lock:
            uptime = str(datetime.now() - self.start_time).split(".")[0]
            return {
                "angle":     self.angle,
                "distance":  self.distance,
                "threat":    self.threat,
                "behavior":  self.behavior,
                "uptime":    uptime,
                "connected": self.serial_ok,
            }

    def last_event(self) -> dict | None:
        with self._lock:
            return self.events[-1] if self.events else None

    def recent_events(self, n: int = 5) -> list:
        with self._lock:
            return list(self.events)[-n:]


state      = SystemState()
classifier = ThreatClassifier()

_loop: asyncio.AbstractEventLoop | None = None
_bot = None


# ═══════════════════════════════════════════════════════════════════════════════
#  Telegram Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _alert_message(angle: int, distance: int,
                   threat: ThreatLevel, behavior: BehaviorType) -> str:
    emoji    = THREAT_EMOJI.get(threat, "❓")
    beh_text = BEHAVIOR_TEXT.get(behavior, "")
    lines = [
        f"{emoji} *{threat.value} ALERT* — {config.SYSTEM_NAME}",
        f"📡 Angle: `{angle}°`",
        f"📏 Distance: `{distance} cm`",
        f"🕒 Time: `{datetime.now().strftime('%H:%M:%S')}`",
    ]
    if beh_text:
        lines.append(f"🎯 Behavior: {beh_text}")
    return "\n".join(lines)


async def _send(text: str) -> None:
    if not _bot:
        return
    try:
        await _bot.send_message(
            chat_id=config.TELEGRAM_CHAT_ID,
            text=text,
            parse_mode="Markdown",
        )
    except Exception as exc:
        log.warning(f"Telegram send failed: {exc}")


def schedule_send(text: str) -> None:
    """Thread-safe: enqueue a Telegram message from a non-async context."""
    if _loop and _loop.is_running():
        asyncio.run_coroutine_threadsafe(_send(text), _loop)


# ═══════════════════════════════════════════════════════════════════════════════
#  Serial Reader  (runs in its own thread)
# ═══════════════════════════════════════════════════════════════════════════════

def serial_reader() -> None:
    last_sent_threat: ThreatLevel | None = None

    while state.running:
        try:
            with serial.Serial(config.SERIAL_PORT, config.BAUD_RATE, timeout=2) as ser:
                state.serial_ok = True
                log.info(f"✅ Serial connected on {config.SERIAL_PORT}")
                ser.reset_input_buffer()

                while state.running:
                    try:
                        raw = ser.readline().decode("utf-8", errors="ignore").strip()
                        if not raw or "," not in raw:
                            continue

                        parts = raw.split(",")
                        if len(parts) != 2:
                            continue

                        angle    = int(parts[0])
                        distance = int(parts[1])

                        threat   = classifier.classify(distance)
                        behavior = classifier.analyze_behavior(distance)
                        changed  = state.update(angle, distance, threat, behavior)

                        # Send threat level back to Arduino only on change
                        if threat != last_sent_threat:
                            ser.write(f"{threat.value}\n".encode())
                            last_sent_threat = threat

                        # Telegram alert on threat change (not for SAFE transitions)
                        if changed and threat != ThreatLevel.SAFE:
                            msg = _alert_message(angle, distance, threat, behavior)
                            schedule_send(msg)
                            log.info(
                                f"ALERT | {threat.value} | {distance}cm | {angle}°"
                                f" | {behavior.value}"
                            )

                    except (ValueError, UnicodeDecodeError):
                        continue
                    except serial.SerialException as exc:
                        log.warning(f"Serial read error: {exc}")
                        break

        except serial.SerialException as exc:
            state.serial_ok = False
            log.error(f"Cannot open {config.SERIAL_PORT}: {exc}. Retrying in 5 s…")
            time.sleep(5)

    state.serial_ok = False


# ═══════════════════════════════════════════════════════════════════════════════
#  Telegram Command Handlers
# ═══════════════════════════════════════════════════════════════════════════════

async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    snap   = state.snapshot()
    threat = snap["threat"]
    emoji  = THREAT_EMOJI.get(threat, "❓")
    beh    = snap["behavior"].value if isinstance(snap["behavior"], BehaviorType) else snap["behavior"]
    conn   = "✅ Connected" if snap["connected"] else "❌ Disconnected"

    await update.message.reply_text(
        f"📊 *System Status* — {config.SYSTEM_NAME}\n"
        f"{emoji} Threat: `{threat.value}`\n"
        f"📡 Angle: `{snap['angle']}°`\n"
        f"📏 Distance: `{snap['distance']} cm`\n"
        f"🎯 Behavior: `{beh}`\n"
        f"🔌 Serial: `{conn}`\n"
        f"⏱ Uptime: `{snap['uptime']}`",
        parse_mode="Markdown",
    )


async def cmd_distance(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    snap = state.snapshot()
    await update.message.reply_text(
        f"📏 *Latest Reading*\n"
        f"Distance: `{snap['distance']} cm`\n"
        f"Angle: `{snap['angle']}°`\n"
        f"Time: `{datetime.now().strftime('%H:%M:%S')}`",
        parse_mode="Markdown",
    )


async def cmd_last_alert(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    ev = state.last_event()
    if not ev:
        await update.message.reply_text("ℹ️ No alerts recorded yet.")
        return

    threat = ThreatLevel(ev["threat"])
    emoji  = THREAT_EMOJI.get(threat, "❓")
    await update.message.reply_text(
        f"🕐 *Last Alert*\n"
        f"{emoji} Threat: `{ev['threat']}`\n"
        f"📡 Angle: `{ev['angle']}°`\n"
        f"📏 Distance: `{ev['distance']} cm`\n"
        f"🎯 Behavior: `{ev['behavior']}`\n"
        f"📅 Date: `{ev['date']}`\n"
        f"🕒 Time: `{ev['time']}`",
        parse_mode="Markdown",
    )


async def cmd_system_info(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    snap   = state.snapshot()
    events = state.recent_events(5)

    event_lines = []
    for ev in reversed(events):
        lvl   = ThreatLevel(ev["threat"])
        emoji = THREAT_EMOJI.get(lvl, "❓")
        event_lines.append(
            f"  {emoji} [{ev['time']}] {ev['threat']} @ {ev['distance']}cm / {ev['angle']}°"
        )
    events_str = "\n".join(event_lines) if event_lines else "  No events yet"

    conn = "✅ Connected" if snap["connected"] else "❌ Disconnected"
    await update.message.reply_text(
        f"🖥 *{config.SYSTEM_NAME}*\n"
        f"👷 Creator: `{config.CREATOR}`\n"
        f"──────────────────\n"
        f"📡 Angle: `{snap['angle']}°`   📏 Dist: `{snap['distance']} cm`\n"
        f"⚡ Threat: `{snap['threat'].value}`\n"
        f"🔌 Serial: `{conn}`\n"
        f"⏱ Uptime: `{snap['uptime']}`\n"
        f"──────────────────\n"
        f"📋 *Recent Events:*\n{events_str}",
        parse_mode="Markdown",
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Application Lifecycle
# ═══════════════════════════════════════════════════════════════════════════════

async def _post_init(app: Application) -> None:
    """Called after bot initialises — capture event loop, start serial thread."""
    global _loop, _bot
    _loop = asyncio.get_running_loop()
    _bot  = app.bot

    await app.bot.set_my_commands([
        BotCommand("status",      "Current system status"),
        BotCommand("distance",    "Latest sensor reading"),
        BotCommand("last_alert",  "Last recorded alert"),
        BotCommand("system_info", "Full system information"),
    ])

    t = threading.Thread(target=serial_reader, daemon=True, name="SerialReader")
    t.start()

    log.info(f"🚀 {config.SYSTEM_NAME} — online")
    await _send(
        f"✅ *{config.SYSTEM_NAME}* — System Online\n"
        f"🕒 `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`"
    )


async def _post_shutdown(app: Application) -> None:
    """Send offline notice and stop serial thread."""
    state.running = False
    log.info(f"⛔ {config.SYSTEM_NAME} — shutting down")
    await _send(
        f"⛔ *{config.SYSTEM_NAME}* — System Offline\n"
        f"🕒 `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`"
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  Entry Point
# ═══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    app = (
        Application.builder()
        .token(config.TELEGRAM_TOKEN)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )

    app.add_handler(CommandHandler("status",      cmd_status))
    app.add_handler(CommandHandler("distance",    cmd_distance))
    app.add_handler(CommandHandler("last_alert",  cmd_last_alert))
    app.add_handler(CommandHandler("system_info", cmd_system_info))

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
