"""
sensors/gps.py — NEO-6M GPS + Phantom-Prior Location Database
===============================================================

Simulates the u-blox NEO-6M GPS module and the fleet-level
phantom-prior lookup database.

How it works:
  1. The GPS provides a noisy lat/lon position.
  2. That position is checked against a local database of
     GPS zones where phantom braking has been historically
     reported by the fleet (via AWS IoT phantom heatmap).
  3. If the vehicle is inside a known phantom zone, a
     suppression prior P(phantom) is returned, which the
     Bayesian scorer uses to lower P(genuine) BEFORE any
     sensor fires.

This is Feature F9 — Location-Aware Phantom Priors:
  "GPS-zone phantom density from fleet history pre-loads a
   suppression prior before sensors fire."

Reference: EdgeAI_Guardian_Corrected.docx  §3, Feature F9
"""

import math
import random

from config import (
    GPS_COORD_NOISE,
    GPS_ZONE_RADIUS_DEG,
    GPS_BASE_LAT,
    GPS_BASE_LON,
    METERS_PER_DEG_LAT,
)


class GpsSensor:
    """
    Produces per-tick readings:
        lat, lon       : noisy GPS coordinates
        phantom_prior  : float 0–1, how likely this zone produces phantoms
        prior_type     : str or None, category of phantom at this location
    """

    def __init__(self, phantom_database: dict):
        """
        Parameters
        ----------
        phantom_database : dict mapping zone_name → {
            'lat': float,  'lon': float,
            'p_phantom': float (0–1),
            'type': str  e.g. 'toll_booth', 'shadow', 'speed_breaker'
        }
        """
        self.phantom_db = phantom_database
        self.lat = GPS_BASE_LAT
        self.lon = GPS_BASE_LON

    def read(self, vehicle, noise_sigma: float = GPS_COORD_NOISE):
        """
        Convert vehicle world-frame position to GPS coordinates,
        then look up the phantom-prior database.
        """
        # Convert x/y to lat/lon relative to origin
        cos_lat = math.cos(math.radians(GPS_BASE_LAT))
        self.lat = (
            GPS_BASE_LAT
            + (vehicle.y / METERS_PER_DEG_LAT)
            + random.gauss(0.0, noise_sigma)
        )
        self.lon = (
            GPS_BASE_LON
            + (vehicle.x / (METERS_PER_DEG_LAT * cos_lat))
            + random.gauss(0.0, noise_sigma)
        )

        # Search phantom-prior database for a matching zone
        phantom_prior = 0.0
        prior_type = None

        for zone_name, info in self.phantom_db.items():
            dlat = self.lat - info["lat"]
            dlon = self.lon - info["lon"]
            dist_sq = dlat ** 2 + dlon ** 2
            if dist_sq < GPS_ZONE_RADIUS_DEG ** 2:
                phantom_prior = info["p_phantom"]
                prior_type = info["type"]
                break

        return self.lat, self.lon, phantom_prior, prior_type
