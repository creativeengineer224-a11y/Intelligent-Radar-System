# ── Telegram ──────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN   = "8722022335:AAEqmaY687sSfgw4_uWdPV2S8oNSC6wGYPs"
TELEGRAM_CHAT_ID = "8417970062"

# ── Serial ────────────────────────────────────────────────────────────────────
SERIAL_PORT = "COM3"       # change to your Arduino port (e.g. COM5, /dev/ttyUSB0)
BAUD_RATE   = 9600

# ── Distance Thresholds (cm) ──────────────────────────────────────────────────
THRESHOLD_WARNING  = 150   # beyond this → SAFE
THRESHOLD_DANGER   = 80    # beyond this → WARNING
THRESHOLD_CRITICAL = 40    # beyond this → DANGER, below → CRITICAL

# ── Behavior Analysis ─────────────────────────────────────────────────────────
BEHAVIOR_WINDOW = 8    # number of readings to analyse
APPROACH_DELTA  = 15   # cm change required to count as approaching/leaving

# ── Identity ──────────────────────────────────────────────────────────────────
SYSTEM_NAME = "HUSSEIN Smart Radar Guard"
CREATOR     = "ENG.HUSSEIN"
