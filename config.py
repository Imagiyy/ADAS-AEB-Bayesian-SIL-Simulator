"""
config.py — Central Configuration for Edge AI Guardian SIL Simulator
=====================================================================

All physical constants, sensor specifications, scorer weights, and
decision thresholds live here.  Changing a value in this file
propagates everywhere — no magic numbers buried in logic files.

Reference documents:
  • EdgeAI_Guardian_Corrected.docx  — Sections 2-8
  • EdgeAI_Guardian_InnoVent.pptx   — Slides 5-9
"""

import math

# ──────────────────────────────────────────────────────────────────────
# 1.  PHYSICAL CONSTANTS
# ──────────────────────────────────────────────────────────────────────
G = 9.81                          # Gravitational acceleration  [m/s²]
WHEELBASE = 2.498                 # Tata Nexon wheelbase        [m]

# ──────────────────────────────────────────────────────────────────────
# 2.  VEHICLE DEFAULTS  (Tata Nexon 1.2T as reference platform)
# ──────────────────────────────────────────────────────────────────────
DEFAULT_MASS        = 1280.0      # Kerb weight                 [kg]
DEFAULT_SPEED       = 16.67       # ~60 km/h                    [m/s]
DEFAULT_MU          = 0.80        # Dry Indian asphalt          [–]
DEFAULT_MU_WET      = 0.40        # Wet / gravel shoulder       [–]

# ──────────────────────────────────────────────────────────────────────
# 3.  SENSOR SPECIFICATIONS  (from datasheets cited in document §6)
# ──────────────────────────────────────────────────────────────────────

# OPS243-C  24 GHz FMCW Doppler Radar
RADAR_MAX_RANGE     = 50.0        # Detection range (people/cars)  [m]
RADAR_BEAM_WIDTH    = math.radians(20.0)   # ±10° half-cone        [rad]
RADAR_NOISE_SIGMA   = 0.10        # Gaussian noise on distance     [m]

# TF-Luna  LiDAR ×3 array
LIDAR_MAX_RANGE     = 8.0         # Rated range                    [m]
LIDAR_BEAM_ANGLES   = [           # Mounting angles relative to heading
    math.radians(0.0),            # Centre beam
    math.radians(12.0),           # +12° starboard beam
    math.radians(-12.0),          # –12° port beam
]
LIDAR_NOISE_SIGMA   = 0.02        # Distance measurement noise     [m]
LIDAR_OBJ_RADIUS    = 0.80        # Approximate obstacle half-width[m]

# ICM-42688-P  6-axis IMU
IMU_ACCEL_NOISE     = 0.05        # Accelerometer noise σ          [m/s²]
IMU_GYRO_NOISE      = 0.01        # Gyroscope noise σ              [rad/s]
IMU_Z_SPIKE_THRESH  = 2.50        # Z-axis variance threshold for
                                  # speed-breaker classification   [m/s²]

# AS5600  magnetic encoder
ENCODER_NOISE       = 0.05        # Wheel-speed noise σ            [m/s]

# NEO-6M  GPS
GPS_COORD_NOISE     = 0.00002     # Lat/Lon noise σ                [°]
GPS_ZONE_RADIUS_DEG = 0.00015     # ~15 m lookup radius            [°]
GPS_BASE_LAT        = 18.6812     # Origin: Tata Motors Pune plant
GPS_BASE_LON        = 73.8166
METERS_PER_DEG_LAT  = 111_000.0   # At equator, close enough for Pune

# OV2640  lighting-context camera
CAMERA_SHADOW_LUX_DEEP    = 150.0   # Deep shadow / tunnel entrance [lux]
CAMERA_SHADOW_LUX_MODERATE = 500.0  # Tree-shadow bands             [lux]
CAMERA_SHADOW_COEFF_DEEP   = 0.80   # Shadow-risk coefficient
CAMERA_SHADOW_COEFF_MOD    = 0.40

# ──────────────────────────────────────────────────────────────────────
# 4.  V2V  ESP32 TRUST SCORING PARAMETERS
# ──────────────────────────────────────────────────────────────────────
V2V_RANGE_LIMIT       = 100.0     # Discard broadcasts > 100 m     [m]
V2V_EMA_ALPHA         = 0.30      # EMA decay factor for reputation
V2V_MIN_DECEL_GENUINE = 3.0       # Min decel for "genuine brake"  [m/s²]
V2V_CRC_REQUIRED      = True
V2V_TIMESTAMP_MAX_AGE = 0.500     # 500 ms freshness               [s]

# Pre-loaded fleet reputation database
V2V_FLEET_REPUTATION = {
    "Nexon_Fleet_012":   0.95,
    "Harrier_Fleet_004": 0.88,
    "Safari_Fleet_022":  0.92,
    "Unknown_Vehicle":   0.30,
    "Rogue_Node_X":      0.60,    # Starts plausible, will decay
}

# ──────────────────────────────────────────────────────────────────────
# 5.  BAYESIAN SCORER CONFIGURATION
# ──────────────────────────────────────────────────────────────────────

# Prior probability of a genuine threat given that factory AEB triggered
PRIOR_P_GENUINE = 0.50

# Likelihood ratios:  P(sensor_evidence | genuine) / P(sensor_evidence | phantom)
# These are calibrated per the document's 7-domain architecture.
BAYESIAN_WEIGHTS = {
    "radar":        {"weight": 0.25, "lr_confirm": 8.0,  "lr_deny": 0.10},
    "lidar":        {"weight": 0.20, "lr_confirm": 6.0,  "lr_deny": 0.15},
    "inertial":     {"weight": 0.15, "lr_confirm": 3.0,  "lr_deny": 0.20},
    "encoder":      {"weight": 0.10, "lr_confirm": 2.0,  "lr_deny": 0.30},
    "gps_prior":    {"weight": 0.15, "lr_confirm": 1.5,  "lr_deny": 0.25},
    "v2v":          {"weight": 0.10, "lr_confirm": 4.0,  "lr_deny": 0.35},
    "camera_prior": {"weight": 0.05, "lr_confirm": 1.2,  "lr_deny": 0.60},
}

# ──────────────────────────────────────────────────────────────────────
# 6.  GRADUATED BRAKING DECISION THRESHOLDS  (document §2 table)
# ──────────────────────────────────────────────────────────────────────
THRESHOLD_FULL_BRAKE     = 0.85   # P(genuine) > 0.85 → full brake
THRESHOLD_GRADUATED_BRAKE = 0.60  # 0.60 – 0.85       → 50 % force
THRESHOLD_ALERT_ONLY     = 0.35   # 0.35 – 0.60       → alert, no brake
# Below 0.35                     → suppress phantom

GRADUATED_FORCE_FRACTION = 0.50   # 50 % of max braking force

# ──────────────────────────────────────────────────────────────────────
# 7.  SIMULATION TIMING
# ──────────────────────────────────────────────────────────────────────
SIM_DT               = 0.020      # Time-step  20 ms (50 Hz)      [s]
SIM_DEFAULT_DURATION  = 4.0       # Default scenario length        [s]
STM32_COMPUTE_CYCLES  = 256       # Instruction cycles per decision
STM32_CLOCK_HZ        = 168e6     # 168 MHz
STM32_LATENCY_US      = (STM32_COMPUTE_CYCLES / STM32_CLOCK_HZ) * 1e6
SSR_LATENCY_US        = 100.0     # Solid-state relay switching    [µs]
