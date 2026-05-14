from enum import Enum
from collections import deque
from config import (
    THRESHOLD_WARNING, THRESHOLD_DANGER, THRESHOLD_CRITICAL,
    BEHAVIOR_WINDOW, APPROACH_DELTA,
)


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
    BehaviorType.STABLE:      "🟡 Stable presence detected",
    BehaviorType.NONE:        "",
}


class ThreatClassifier:
    def __init__(self):
        self._history: deque[int] = deque(maxlen=BEHAVIOR_WINDOW)

    def classify(self, distance: int) -> ThreatLevel:
        if distance > THRESHOLD_WARNING:
            return ThreatLevel.SAFE
        elif distance > THRESHOLD_DANGER:
            return ThreatLevel.WARNING
        elif distance > THRESHOLD_CRITICAL:
            return ThreatLevel.DANGER
        else:
            return ThreatLevel.CRITICAL

    def analyze_behavior(self, distance: int) -> BehaviorType:
        self._history.append(distance)
        if len(self._history) < 4:
            return BehaviorType.NONE
        first = self._history[0]
        last  = self._history[-1]
        if last < first - APPROACH_DELTA:
            return BehaviorType.APPROACHING
        elif last > first + APPROACH_DELTA:
            return BehaviorType.LEAVING
        else:
            return BehaviorType.STABLE
