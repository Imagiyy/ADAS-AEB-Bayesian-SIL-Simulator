"""
sensors/lidar.py — 3× TF-Luna LiDAR Array Model
==================================================

Simulates three TF-Luna ToF LiDAR modules mounted at
    0°, +12°, −12°  relative to the vehicle heading.

Purpose:
  Supplements the OPS243-C radar's narrow 20° beam by providing
  wide-angle close-range coverage (≤ 8 m).  This is critical for
  detecting side-approaching pedestrians and cyclists that fall
  outside the radar cone.

Each beam is modelled as a simple ray-cast.  An intersection
is reported if the ray passes within `LIDAR_OBJ_RADIUS` of the
obstacle centre and the object is physically reflective.

Reference: EdgeAI_Guardian_Corrected.docx  §6, Feature F4
"""

import math
import random

from config import (
    LIDAR_MAX_RANGE,
    LIDAR_BEAM_ANGLES,
    LIDAR_NOISE_SIGMA,
    LIDAR_OBJ_RADIUS,
)


class LidarArraySensor:
    """
    Produces per-tick readings for each of the three beams:
        detected  : list[bool]   — hit / miss for each beam
        distances : list[float]  — range per beam  [m]
    """

    def __init__(self):
        self.detected = [False, False, False]
        self.distances = [999.0, 999.0, 999.0]

    def read(self, vehicle, obstacle, noise_sigma: float = LIDAR_NOISE_SIGMA):
        """
        Cast three rays and check for intersection with the obstacle.
        Non-physical targets (shadows, paint, etc.) are invisible.
        """
        self.detected = [False, False, False]
        self.distances = [999.0, 999.0, 999.0]

        if not obstacle.is_physical:
            return self.detected, self.distances

        dx = obstacle.x - vehicle.x
        dy = obstacle.y - vehicle.y
        dist_to_centre = math.sqrt(dx ** 2 + dy ** 2)

        # Angle from vehicle heading to obstacle centre
        angle_to_obj = math.atan2(dy, dx) - vehicle.heading
        angle_to_obj = (angle_to_obj + math.pi) % (2 * math.pi) - math.pi

        for i, beam_angle in enumerate(LIDAR_BEAM_ANGLES):
            # Angular offset between beam direction and vector to object
            diff_angle = angle_to_obj - beam_angle
            diff_angle = (diff_angle + math.pi) % (2 * math.pi) - math.pi

            # Perpendicular miss-distance from obstacle centre to beam ray
            perp_dist = dist_to_centre * math.sin(diff_angle)

            # Does the ray graze the obstacle's physical extent?
            if abs(perp_dist) <= LIDAR_OBJ_RADIUS:
                along_ray = dist_to_centre * math.cos(diff_angle)
                if 0 < along_ray <= LIDAR_MAX_RANGE:
                    self.detected[i] = True
                    self.distances[i] = along_ray + random.gauss(
                        0.0, noise_sigma
                    )

        return self.detected, self.distances
