"""
sensors/v2v.py — ESP32 V2V Receiver with Trust Scoring & EMA Reputation Decay
===============================================================================

Simulates the bidirectional V2V communication link using
ESP32 WiFi-UDP broadcasts (prototype C-V2X stand-in).

Trust-Weighted Processing Pipeline:
  1. CRC-32 validation    → reject corrupt packets
  2. Timestamp freshness  → reject stale broadcasts (> 500 ms)
  3. Range check          → ignore vehicles > 100 m away
  4. Kinematic plausibility → does the sender's reported decel
                              match a genuine emergency stop?
  5. Reputation EMA       → each sender has a rolling trust score.
                              Credible broadcasts increase it;
                              implausible ones decay it.

Cyber-Physical Attack Simulation:
  A "rogue node" injects unauthenticated, kinematically
  implausible telemetry.  The EMA filter drives the rogue's
  reputation toward zero, preventing it from influencing
  the threat scorer.

Reference: EdgeAI_Guardian_Corrected.docx  §3, Feature F10, §4 N6
"""

import math
import random

from config import (
    V2V_RANGE_LIMIT,
    V2V_EMA_ALPHA,
    V2V_MIN_DECEL_GENUINE,
    V2V_FLEET_REPUTATION,
    GPS_BASE_LAT,
    METERS_PER_DEG_LAT,
)


class V2vReceiver:
    """
    Processes incoming V2V broadcast messages and returns a
    trust-weighted score that the Bayesian scorer can use.
    """

    def __init__(self):
        # Deep-copy the fleet reputation database so mutations
        # (EMA decay) stay local to this simulation run
        self.reputation = dict(V2V_FLEET_REPUTATION)

    # ────────────────────────────────────────────────────────────
    #  EMA Reputation Update
    # ────────────────────────────────────────────────────────────
    def _update_reputation(self, sender_id: str, was_plausible: bool):
        """
        Exponential Moving Average update on the sender's trust score.

            R_new = α · observation + (1 − α) · R_old

        where observation = 1.0 if plausible, 0.0 if not.
        This means a single implausible broadcast causes a 30 % drop
        (α = 0.30), and sustained implausibility drives R → 0.
        """
        alpha = V2V_EMA_ALPHA
        old_r = self.reputation.get(sender_id, 0.5)
        observation = 1.0 if was_plausible else 0.0
        new_r = alpha * observation + (1.0 - alpha) * old_r
        self.reputation[sender_id] = round(new_r, 4)

    # ────────────────────────────────────────────────────────────
    #  Message Processing
    # ────────────────────────────────────────────────────────────
    def process_broadcast(self, vehicle, message: dict) -> dict:
        """
        Validate and score an incoming V2V broadcast.

        Parameters
        ----------
        vehicle  : ego-vehicle instance (for range computation)
        message  : dict with keys:
            sender_id        : str
            lat, lon         : float  — sender's GPS position
            speed            : float  — sender's reported speed  [m/s]
            decel            : float  — sender's reported decel  [m/s²]
            event_type       : str    — "genuine_brake" or "phantom_brake"
            crc_valid        : bool   — was CRC-32 check OK?
            timestamp_fresh  : bool   — is the message < 500 ms old?

        Returns
        -------
        dict with:
            trust_weight  : float 0–1
            status        : str   — "ACCEPTED", "REJECTED_*"
            sender_rep    : float — updated reputation after this message
        """
        if not message:
            return {"trust_weight": 0.0, "status": "NO_MESSAGE", "sender_rep": 0.0}

        sender_id = message.get("sender_id", "Unknown")

        # ── Step 1: CRC validation ──────────────────────────────
        if not message.get("crc_valid", True):
            self._update_reputation(sender_id, False)
            return {
                "trust_weight": 0.0,
                "status": "REJECTED_CRC_FAILURE",
                "sender_rep": self.reputation.get(sender_id, 0.0),
            }

        # ── Step 2: Timestamp freshness ─────────────────────────
        if not message.get("timestamp_fresh", True):
            self._update_reputation(sender_id, False)
            return {
                "trust_weight": 0.0,
                "status": "REJECTED_STALE_TIMESTAMP",
                "sender_rep": self.reputation.get(sender_id, 0.0),
            }

        # ── Step 3: Range check ─────────────────────────────────
        cos_lat = math.cos(math.radians(GPS_BASE_LAT))
        ego_lat = GPS_BASE_LAT + vehicle.y / METERS_PER_DEG_LAT
        ego_lon = GPS_BASE_LAT + vehicle.x / (METERS_PER_DEG_LAT * cos_lat)
        dx = (message["lon"] - ego_lon) * METERS_PER_DEG_LAT * cos_lat
        dy = (message["lat"] - ego_lat) * METERS_PER_DEG_LAT
        distance = math.sqrt(dx ** 2 + dy ** 2)

        if distance > V2V_RANGE_LIMIT:
            return {
                "trust_weight": 0.0,
                "status": "REJECTED_OUT_OF_RANGE",
                "sender_rep": self.reputation.get(sender_id, 0.0),
            }

        # ── Step 4: Kinematic plausibility ──────────────────────
        reported_decel = message.get("decel", 0.0)
        reported_speed = message.get("speed", 0.0)
        event_type = message.get("event_type", "")

        plausible = True
        if event_type == "genuine_brake":
            # A genuine emergency stop should show high decel or near-zero speed
            if reported_decel < V2V_MIN_DECEL_GENUINE and reported_speed > 1.0:
                plausible = False

        # ── Step 5: EMA reputation update ───────────────────────
        self._update_reputation(sender_id, plausible)
        sender_rep = self.reputation[sender_id]

        if not plausible:
            return {
                "trust_weight": 0.0,
                "status": "REJECTED_KINEMATIC_IMPLAUSIBLE",
                "sender_rep": sender_rep,
            }

        # ── Compute trust weight ────────────────────────────────
        trust_weight = sender_rep  # Directly use updated reputation

        return {
            "trust_weight": round(trust_weight, 4),
            "status": "ACCEPTED",
            "sender_rep": round(sender_rep, 4),
        }
