"""
HUSSEIN Smart Radar Guard — Local Arduino Reader
Reads serial data from Arduino, classifies threat, sends to Replit bot.

Run:  python reader.py
"""

import sys
import time
import serial
import requests
import logging
from collections import deque
from config_local import *

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

REPLIT_ENDPOINT = f"{REPLIT_URL.rstrip('/')}/radar"


# ── Threat Classification ──────────────────────────────────────────────────────

def classify(distance: int) -> str:
    if distance > THRESHOLD_WARNING:  return "SAFE"
    if distance > THRESHOLD_DANGER:   return "WARNING"
    if distance > THRESHOLD_CRITICAL: return "DANGER"
    return "CRITICAL"


_history: deque = deque(maxlen=BEHAVIOR_WINDOW)

def analyze_behavior(distance: int) -> str:
    _history.append(distance)
    if len(_history) < 4:
        return "NONE"
    delta = _history[0] - _history[-1]
    if delta > APPROACH_DELTA:  return "APPROACHING"
    if delta < -APPROACH_DELTA: return "LEAVING"
    return "STABLE"


# ── HTTP Send ─────────────────────────────────────────────────────────────────

def send_to_replit(angle: int, distance: int, threat: str, behavior: str) -> str | None:
    try:
        r = requests.post(
            REPLIT_ENDPOINT,
            json={
                "angle":    angle,
                "distance": distance,
                "threat":   threat,
                "behavior": behavior,
                "api_key":  API_KEY,
            },
            timeout=5,
        )
        if r.ok:
            return r.json().get("threat", threat)
    except requests.RequestException as e:
        log.warning(f"Replit unreachable: {e}")
    return None


# ── Main Loop ─────────────────────────────────────────────────────────────────

def main():
    log.info(f"Connecting to Arduino on {SERIAL_PORT}…")
    log.info(f"Replit endpoint: {REPLIT_ENDPOINT}")

    last_sent_threat = None

    while True:
        try:
            with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2) as ser:
                log.info(f"✅ Arduino connected on {SERIAL_PORT}")
                ser.reset_input_buffer()

                while True:
                    try:
                        raw = ser.readline().decode("utf-8", errors="ignore").strip()
                        if not raw or "," not in raw:
                            continue

                        parts = raw.split(",")
                        if len(parts) != 2:
                            continue

                        angle    = int(parts[0])
                        distance = int(parts[1])
                        threat   = classify(distance)
                        behavior = analyze_behavior(distance)

                        # Only send to Replit on threat change to reduce HTTP calls
                        if threat != last_sent_threat:
                            send_to_replit(angle, distance, threat, behavior)
                            last_sent_threat = threat
                            log.info(f"{threat} | {distance}cm | {angle}°")

                        # Send threat level back to Arduino for buzzer/LCD
                        ser.write(f"{threat}\n".encode())

                    except (ValueError, UnicodeDecodeError):
                        continue
                    except serial.SerialException as e:
                        log.warning(f"Serial error: {e}")
                        break

        except serial.SerialException as e:
            log.error(f"Cannot open {SERIAL_PORT}: {e}. Retrying in 5s…")
            time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Stopped.")
        sys.exit(0)
