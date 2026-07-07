"""
scenarios/definitions.py — Standardised Simulation Scenario Profiles
=====================================================================

Each scenario is a dictionary specifying:
  • name / description   — what is being tested
  • initial conditions   — vehicle speed, obstacle type/position
  • time profiles        — dynamic functions for steering, lux, vibration, mu
  • V2V messages         — fleet broadcasts active during the scenario
  • AEB trigger time     — when the factory Mobileye system fires

The five documented profiles:
  S1: Infrastructure entry at 50 km/h  (toll booth canopy)
  S2: Speed-breaker impact at 40 km/h  (Z-axis spike)
  S3: Rapid shadow transitions         (tree shadow bands)
  S4: Adverse weather variance          (sensor noise injection)
  S5: Genuine forward-collision threat  (vehicle + V2V corroboration)

Plus two additional scenarios exercising:
  S6: Ghat road cornering with dynamic μ transition  (friction circle)
  S7: Cyber-physical V2V attack by a rogue node

Reference: EdgeAI_Guardian_Corrected.docx  §1, §8, §9
"""

import math

# ──────────────────────────────────────────────────────────────────
# GPS Phantom-Prior Database  (shared across all scenarios)
# ──────────────────────────────────────────────────────────────────
PHANTOM_DATABASE = {
    "NH48_Dehu_Toll_Plaza": {
        "lat": 18.6814,
        "lon": 73.8168,
        "p_phantom": 0.85,
        "type": "toll_booth",
    },
    "WGhats_Shadow_Band": {
        "lat": 18.6825,
        "lon": 73.8190,
        "p_phantom": 0.75,
        "type": "shadow",
    },
    "Pune_Overpass_Bridge": {
        "lat": 18.6840,
        "lon": 73.8210,
        "p_phantom": 0.70,
        "type": "bridge",
    },
}

# ──────────────────────────────────────────────────────────────────
# Helper: convert km/h → m/s
# ──────────────────────────────────────────────────────────────────
def kmh(speed_kmh: float) -> float:
    return speed_kmh / 3.6


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S1 — Toll Booth Canopy  (Infrastructure Phantom)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
S1_TOLL_BOOTH = {
    "name": "S1 — Toll Booth Canopy (Infrastructure Phantom)",
    "description": (
        "Vehicle enters a toll plaza at 50 km/h.  The overhead canopy "
        "causes a sudden drop in ambient light, triggering the factory "
        "camera-AEB.  Radar and LiDAR confirm NO physical obstacle.  "
        "GPS phantom-prior confirms this is a known phantom zone."
    ),
    "duration": 4.0,
    "initial_speed": kmh(50),
    "obstacle": {
        "x": 120.0,       # Far away — no physical threat
        "y": 0.0,
        "vx": 0.0,
        "vy": 0.0,
        "type": "bridge",  # Non-physical: radar/LiDAR won't detect
    },
    "aeb_trigger_time": 1.0,
    # Light drops sharply on canopy entry at t=1.0s
    "light_profile": lambda t: 1200.0 if t < 1.0 else 80.0,
    "vibration_profile": lambda t: 0.05,  # Normal road
    "steering_profile": lambda t: 0.0,     # Straight
    "mu_profile": lambda t: 0.80,          # Dry road
    "road_slope": 0.0,
    "road_banking": 0.0,
    "v2v_messages": [],
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S2 — Speed Breaker  (Vibration Phantom)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _vibration_s2(t):
    """
    Speed-breaker Z-axis signature:
      Normal vibration (~0.05 m/s²) with a sharp high-amplitude
      spike (4.5 m/s²) lasting ~200 ms at the moment the factory
      AEB triggers.
    """
    if 1.0 <= t <= 1.2:
        return 4.5  # High amplitude, short duration
    return 0.05

S2_SPEED_BREAKER = {
    "name": "S2 — Speed Breaker (Vibration Phantom)",
    "description": (
        "Vehicle hits an unmarked speed breaker at 40 km/h.  The IMU "
        "Z-axis spikes with a distinctive high-amplitude, short-duration "
        "signature.  The factory AEB misreads this as a collision event.  "
        "The scorer classifies the vibration profile and suppresses."
    ),
    "duration": 4.0,
    "initial_speed": kmh(40),
    "obstacle": {
        "x": 100.0,
        "y": 0.0,
        "vx": 0.0,
        "vy": 0.0,
        "type": "speed_breaker",
    },
    "aeb_trigger_time": 1.0,
    "light_profile": lambda t: 1000.0,     # Normal daylight
    "vibration_profile": _vibration_s2,
    "steering_profile": lambda t: 0.0,
    "mu_profile": lambda t: 0.80,
    "road_slope": 0.0,
    "road_banking": 0.0,
    "v2v_messages": [],
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S3 — Tree Shadow Bands  (Shadow Phantom)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _light_s3(t):
    """
    Rapid light oscillation simulating tree-shadow bands:
    alternates between full sunlight (1000 lux) and deep
    shadow (120 lux) at ~5 Hz.
    """
    cycle = math.sin(2 * math.pi * 5.0 * t)  # 5 Hz oscillation
    return 560 + 440 * cycle  # Range: ~120 to ~1000 lux

S3_TREE_SHADOWS = {
    "name": "S3 — Tree Shadow Bands (Shadow Phantom)",
    "description": (
        "Vehicle at 60 km/h passes under dense roadside trees.  "
        "Rapid light-dark transitions at ~5 Hz fool the factory "
        "camera-AEB.  Radar and LiDAR see a completely empty road.  "
        "Camera context sensor detects the shadow pattern and the "
        "scorer suppresses."
    ),
    "duration": 4.0,
    "initial_speed": kmh(60),
    "obstacle": {
        "x": 150.0,
        "y": 0.0,
        "vx": 0.0,
        "vy": 0.0,
        "type": "shadow",
    },
    "aeb_trigger_time": 1.0,
    "light_profile": _light_s3,
    "vibration_profile": lambda t: 0.05,
    "steering_profile": lambda t: 0.0,
    "mu_profile": lambda t: 0.80,
    "road_slope": 0.0,
    "road_banking": 0.0,
    "v2v_messages": [],
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S4 — Adverse Weather  (Noise Variance Injection)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
S4_ADVERSE_WEATHER = {
    "name": "S4 — Adverse Weather (Sensor Noise Phantom)",
    "description": (
        "Heavy fog and rain at 45 km/h.  Camera visibility is severely "
        "degraded, causing the factory AEB to trigger on fog scatter.  "
        "However, the 24 GHz FMCW radar functions through fog/rain by "
        "physics and confirms empty road.  The scorer suppresses the "
        "weather-induced phantom."
    ),
    "duration": 4.0,
    "initial_speed": kmh(45),
    "obstacle": {
        "x": 100.0,
        "y": 0.0,
        "vx": 0.0,
        "vy": 0.0,
        "type": "shadow",  # Weather glare/scatter = non-physical
    },
    "aeb_trigger_time": 1.0,
    # Fog/rain: very low ambient light, heavy scatter
    "light_profile": lambda t: 200.0 if t >= 0.5 else 800.0,
    "vibration_profile": lambda t: 0.15,  # Slightly rougher road in rain
    "steering_profile": lambda t: 0.0,
    "mu_profile": lambda t: 0.45 if t >= 0.5 else 0.80,  # Wet road
    "road_slope": 0.0,
    "road_banking": 0.0,
    "v2v_messages": [],
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S5 — Genuine Forward Collision  (Brake Allowed)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
S5_GENUINE_COLLISION = {
    "name": "S5 — Genuine Forward Collision (Full Brake Allowed)",
    "description": (
        "A vehicle ahead stops abruptly at 60 km/h approach speed.  "
        "Radar detects negative closing velocity, LiDAR confirms the "
        "object within 8 m, and V2V broadcast from the lead vehicle "
        "corroborates the emergency stop.  The scorer validates the "
        "threat and allows full factory AEB braking."
    ),
    "duration": 4.0,
    "initial_speed": kmh(60),
    "obstacle": {
        "x": 30.0,  # Stopped vehicle 30 m ahead
        "y": 0.0,
        "vx": 0.0,  # Stationary
        "vy": 0.0,
        "type": "vehicle",  # Physical: radar + LiDAR will detect
    },
    "aeb_trigger_time": 1.0,
    "light_profile": lambda t: 1000.0,
    "vibration_profile": lambda t: 0.05,
    "steering_profile": lambda t: 0.0,
    "mu_profile": lambda t: 0.80,
    "road_slope": 0.0,
    "road_banking": 0.0,
    "v2v_messages": [
        {
            "time_active": 0.8,
            "sender_id": "Harrier_Fleet_004",
            "lat": 18.6812,
            "lon": 73.8166,
            "speed": 0.0,
            "decel": 6.5,
            "event_type": "genuine_brake",
            "crc_valid": True,
            "timestamp_fresh": True,
        }
    ],
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S6 — Ghat Road Cornering with Dynamic μ
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
def _mu_s6(t):
    """
    Dynamic friction coefficient transition:
    Starts at μ = 0.80 (dry asphalt), drops to μ = 0.40 (wet gravel)
    mid-corner at t = 1.5 s.  Tests real-time friction-circle adaptation.
    """
    if t < 1.5:
        return 0.80
    else:
        # Linear ramp down over 0.5 seconds
        return max(0.40, 0.80 - (t - 1.5) * 0.80)

S6_GHAT_CORNERING = {
    "name": "S6 — Ghat Cornering + Dynamic μ Transition (Friction Circle)",
    "description": (
        "Emergency braking while cornering a Western Ghats hairpin at "
        "50 km/h.  Road surface transitions from dry (μ=0.8) to wet "
        "(μ=0.4) mid-corner.  The friction-circle model proactively caps "
        "longitudinal braking force to prevent understeer / wheel slip."
    ),
    "duration": 4.0,
    "initial_speed": kmh(50),
    "obstacle": {
        "x": 20.0,       # Vehicle ahead on the curve
        "y": 0.0,
        "vx": 0.0,
        "vy": 0.0,
        "type": "vehicle",
    },
    "aeb_trigger_time": 1.0,
    "light_profile": lambda t: 900.0,
    "vibration_profile": lambda t: 0.10,    # Rougher ghat road
    # Vehicle approaches straight, then enters the corner at t=0.8s.
    # This ensures radar acquires the target before the turn begins,
    # and the cornering during braking exercises the friction circle.
    # 0.06 rad ≈ 3.4° produces ~4.6 m/s² lateral at 50 km/h.
    "steering_profile": lambda t: 0.0 if t < 0.8 else 0.06,
    "mu_profile": _mu_s6,
    "road_slope": -0.05,                    # Slight downhill grade
    "road_banking": 0.03,                   # Banked curve
    "v2v_messages": [],
}

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#  SCENARIO S7 — Rogue V2V Node  (Cyber-Physical Attack)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
S7_ROGUE_V2V = {
    "name": "S7 — Rogue V2V Node (Cyber-Physical Attack)",
    "description": (
        "A genuine collision threat exists at 55 km/h.  Simultaneously, "
        "a rogue V2V node injects a fake 'phantom_brake' broadcast to "
        "trick the scorer into suppressing the genuine braking event.  "
        "The EMA reputation filter detects the kinematically implausible "
        "message and drives the rogue's trust score to zero."
    ),
    "duration": 4.0,
    "initial_speed": kmh(55),
    "obstacle": {
        "x": 28.0,
        "y": 0.0,
        "vx": 0.0,
        "vy": 0.0,
        "type": "vehicle",  # REAL threat
    },
    "aeb_trigger_time": 1.0,
    "light_profile": lambda t: 1000.0,
    "vibration_profile": lambda t: 0.05,
    "steering_profile": lambda t: 0.0,
    "mu_profile": lambda t: 0.80,
    "road_slope": 0.0,
    "road_banking": 0.0,
    "v2v_messages": [
        # Legitimate fleet vehicle corroborating the brake
        {
            "time_active": 0.8,
            "sender_id": "Safari_Fleet_022",
            "lat": 18.6812,
            "lon": 73.8166,
            "speed": 0.5,
            "decel": 5.8,
            "event_type": "genuine_brake",
            "crc_valid": True,
            "timestamp_fresh": True,
        },
        # ROGUE NODE: Fake phantom report to suppress braking
        {
            "time_active": 0.9,
            "sender_id": "Rogue_Node_X",
            "lat": 18.6812,
            "lon": 73.8166,
            "speed": 15.0,       # Implausible: reporting 15 m/s but
            "decel": 0.1,        # near-zero decel during "phantom"
            "event_type": "phantom_brake",
            "crc_valid": False,   # Fails CRC validation
            "timestamp_fresh": True,
        },
    ],
}

# ──────────────────────────────────────────────────────────────────
# Master scenario list for the simulation runner
# ──────────────────────────────────────────────────────────────────
ALL_SCENARIOS = [
    S1_TOLL_BOOTH,
    S2_SPEED_BREAKER,
    S3_TREE_SHADOWS,
    S4_ADVERSE_WEATHER,
    S5_GENUINE_COLLISION,
    S6_GHAT_CORNERING,
    S7_ROGUE_V2V,
]
