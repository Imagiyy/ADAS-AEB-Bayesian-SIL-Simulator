"""
models/vehicle.py — Dynamic Vehicle Kinematics Model
=====================================================

Simulates a 2-D rigid-body vehicle with:
  • Longitudinal dynamics   (speed, deceleration, grade compensation)
  • Lateral dynamics        (steering → yaw rate → lateral acceleration)
  • Terrain-adaptive limits (friction-circle cap on braking force)

The physics here directly implement the formulas from
EdgeAI_Guardian_Corrected.docx  §7 (latency) and §8 (terrain braking).

Key equation — Friction Circle:
    a_long_max = sqrt( (μ·g)² − a_lat² )

Key equation — Grade Compensation:
    a_eff = a_applied − g·sin(θ_pitch)
"""

import math
from config import G, WHEELBASE, DEFAULT_MASS, DEFAULT_SPEED, DEFAULT_MU


class Vehicle:
    """
    Represents the ego-vehicle (Tata Nexon reference platform).

    All state is in SI units:
        position    → metres
        speed       → m/s
        angles      → radians
        accel/decel → m/s²
    """

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        speed: float = DEFAULT_SPEED,
        heading: float = 0.0,
        mass: float = DEFAULT_MASS,
        mu: float = DEFAULT_MU,
    ):
        # ── Translational state ─────────────────────────────────────
        self.x = x                      # Position along road axis  [m]
        self.y = y                      # Lateral offset            [m]
        self.speed = speed              # Forward speed             [m/s]
        self.heading = heading          # Heading angle             [rad]
        self.mass = mass                # Vehicle mass              [kg]

        # ── Rotational / orientation state ──────────────────────────
        self.pitch = 0.0                # Road grade angle          [rad]
        self.roll = 0.0                 # Road banking angle        [rad]
        self.yaw_rate = 0.0             # Instantaneous yaw rate    [rad/s]
        self.steering_angle = 0.0       # Driver steering input     [rad]

        # ── Dynamics ────────────────────────────────────────────────
        self.mu = mu                    # Current tyre–road friction [–]
        self.deceleration = 0.0         # Applied deceleration      [m/s²]

    # ────────────────────────────────────────────────────────────────
    #  Core physics step
    # ────────────────────────────────────────────────────────────────
    def update(
        self,
        dt: float,
        commanded_decel: float,
        road_slope: float = 0.0,
        road_banking: float = 0.0,
    ) -> dict:
        """
        Advance the vehicle state by one time-step.

        Parameters
        ----------
        dt              : simulation time-step  [s]
        commanded_decel : deceleration requested by the co-processor  [m/s²]
        road_slope      : pitch angle of the road surface  [rad]
        road_banking    : roll/banking angle  [rad]

        Returns
        -------
        dict with computed dynamics for logging:
            lateral_accel      [m/s²]
            max_safe_decel     [m/s²]  (friction-circle cap)
            effective_decel    [m/s²]  (slope-compensated)
            friction_limited   bool    (whether cap was active)
        """
        # 1. Update orientation from road geometry
        self.pitch = road_slope
        self.roll = road_banking

        # 2. Bicycle-model yaw rate:  ω = v · tan(δ) / L
        if abs(self.steering_angle) > 1e-6:
            self.yaw_rate = (
                self.speed * math.tan(self.steering_angle) / WHEELBASE
            )
        else:
            self.yaw_rate = 0.0

        # 3. Lateral acceleration: a_lat = v · ω
        lateral_accel = self.speed * self.yaw_rate

        # 4. ── FRICTION-CIRCLE LIMIT  (Feature F7/F19) ──────────────
        #    The maximum longitudinal deceleration the tyres can sustain
        #    given the current lateral load.
        #
        #       a_long_max = sqrt( (μ·g)² − a_lat² )
        #
        #    If lateral Gs exceed total grip, max_safe_decel = 0.
        max_grip = self.mu * G
        grip_sq = max_grip ** 2 - lateral_accel ** 2

        if grip_sq > 0.0:
            max_safe_decel = math.sqrt(grip_sq)
        else:
            max_safe_decel = 0.0

        # Cap the commanded deceleration to what the tyres can deliver
        friction_limited = commanded_decel > max_safe_decel
        self.deceleration = min(commanded_decel, max_safe_decel)

        # 5. ── GRADE COMPENSATION ────────────────────────────────────
        #    Effective deceleration accounts for gravity component
        #    along the slope:
        #       a_eff = a_applied − g·sin(θ)
        #    Uphill: sin(θ) > 0  → gravity assists braking
        #    Downhill: sin(θ) < 0 → gravity opposes braking
        gravity_along_slope = G * math.sin(self.pitch)
        effective_decel = self.deceleration + gravity_along_slope

        # 6. Integrate speed (cannot go negative)
        self.speed = max(0.0, self.speed - effective_decel * dt)

        # 7. Integrate position
        self.heading += self.yaw_rate * dt
        self.x += self.speed * math.cos(self.heading) * dt
        self.y += self.speed * math.sin(self.heading) * dt

        return {
            "lateral_accel":  round(lateral_accel, 4),
            "max_safe_decel": round(max_safe_decel, 4),
            "effective_decel": round(effective_decel, 4),
            "friction_limited": friction_limited,
        }
