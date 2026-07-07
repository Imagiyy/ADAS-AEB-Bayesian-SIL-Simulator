"""
sensors/radar.py — OPS243-C  24 GHz FMCW Doppler Radar Model
==============================================================

Simulates the OmniPreSense OPS243-C with:
  • 20° beam width  (±10° half-cone)
  • 50 m detection range for people / cars
  • Native Doppler velocity  (closing speed from frequency shift)
  • Static-vs-moving discrimination by physics
  • Full functionality in rain, dust, fog, darkness

Key behaviour:
  Shadows, road paint, and speed breakers are non-physical and
  produce ZERO radar return.  This is the primary mechanism by
  which the co-processor distinguishes phantoms from threats.

Reference: EdgeAI_Guardian_Corrected.docx  §6, Feature F3
"""

import math
import random

from config import RADAR_MAX_RANGE, RADAR_BEAM_WIDTH, RADAR_NOISE_SIGMA


class RadarSensor:
    """
    Produces per-tick readings:
        detected  : bool   — is there a reflecting target in beam?
        distance  : float  — range to target  [m]
        velocity  : float  — Doppler closing velocity  [m/s]
                             (negative = approaching)
    """

    def __init__(self):
        self.detected = False
        self.distance = 999.0
        self.velocity = 0.0

    def read(self, vehicle, obstacle, noise_sigma: float = RADAR_NOISE_SIGMA):
        """
        Ray-cast from the vehicle's front bumper along the heading.

        Only *physical* obstacles (vehicles, pedestrians) generate
        a radar return.  Non-physical phantom triggers (shadows,
        road-paint markings, bridge overpasses) produce nothing.
        """
        dx = obstacle.x - vehicle.x
        dy = obstacle.y - vehicle.y
        distance = math.sqrt(dx ** 2 + dy ** 2)

        # Angle from heading to target
        angle_to_obj = math.atan2(dy, dx) - vehicle.heading
        angle_to_obj = (angle_to_obj + math.pi) % (2 * math.pi) - math.pi

        in_beam = abs(angle_to_obj) <= (RADAR_BEAM_WIDTH / 2.0)
        in_range = distance <= RADAR_MAX_RANGE

        if in_beam and in_range and obstacle.is_physical:
            self.detected = True

            # Doppler velocity: projection of relative velocity
            # along the line-of-sight vector
            rel_vx = obstacle.vx - vehicle.speed * math.cos(vehicle.heading)
            rel_vy = obstacle.vy - vehicle.speed * math.sin(vehicle.heading)
            ux = dx / max(distance, 1e-6)
            uy = dy / max(distance, 1e-6)
            doppler = rel_vx * ux + rel_vy * uy

            self.distance = distance + random.gauss(0.0, noise_sigma)
            self.velocity = doppler + random.gauss(0.0, noise_sigma * 0.5)
        else:
            self.detected = False
            self.distance = 999.0
            self.velocity = 0.0

        return self.detected, self.distance, self.velocity
