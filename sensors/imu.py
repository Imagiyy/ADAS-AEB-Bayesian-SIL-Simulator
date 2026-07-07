"""
sensors/imu.py — ICM-42688-P  6-Axis IMU Model
================================================

Simulates the InvenSense ICM-42688-P low-noise IMU producing:
  • Longitudinal acceleration  (ax)  — includes gravity along pitch
  • Lateral acceleration       (ay)  — includes gravity along roll
  • Vertical acceleration      (az)  — detects speed-breaker spikes
  • Pitch-rate and yaw-rate gyroscope channels

Speed-Breaker Detection (Feature F6 — FFT Road-Context):
  A speed breaker produces a distinctive Z-axis signature:
      HIGH amplitude  +  SHORT duration  (~100–200 ms)
  This is modelled by injecting the `road_vibration` parameter.
  When az variance exceeds IMU_Z_SPIKE_THRESH, the scorer
  classifies the road event as a speed breaker and suppresses
  the phantom trigger.

Reference: EdgeAI_Guardian_Corrected.docx  §6, Feature F5–F6
"""

import math
import random

from config import G, IMU_ACCEL_NOISE, IMU_GYRO_NOISE


class ImuSensor:
    """
    Produces per-tick accelerometer and gyroscope readings.
    All outputs are in the vehicle body frame.
    """

    def __init__(self):
        self.ax = 0.0   # Longitudinal  [m/s²]
        self.ay = 0.0   # Lateral       [m/s²]
        self.az = G      # Vertical (1 g at rest) [m/s²]
        self.pitch_rate = 0.0   # [rad/s]
        self.yaw_rate = 0.0     # [rad/s]

    def read(
        self,
        vehicle,
        actual_decel: float,
        lateral_accel: float,
        road_vibration: float = 0.05,
    ) -> dict:
        """
        Compute IMU output from vehicle state + road disturbance.

        Parameters
        ----------
        vehicle        : Vehicle instance (provides pitch, roll, yaw_rate)
        actual_decel   : longitudinal deceleration actually applied [m/s²]
        lateral_accel  : centripetal acceleration from cornering    [m/s²]
        road_vibration : vertical disturbance amplitude             [m/s²]
                         (speed breakers inject values > 2.5 m/s²)

        Returns
        -------
        dict with ax, ay, az, pitch_rate, yaw_rate
        """
        noise_a = IMU_ACCEL_NOISE
        noise_g = IMU_GYRO_NOISE

        # Longitudinal: −decel + gravity component along chassis
        self.ax = (
            -actual_decel
            + G * math.sin(vehicle.pitch)
            + random.gauss(0.0, noise_a)
        )

        # Lateral: centripetal + gravity from banking
        self.ay = (
            lateral_accel
            + G * math.sin(vehicle.roll)
            + random.gauss(0.0, noise_a)
        )

        # Vertical: 1 g (normal) + road disturbance + noise
        self.az = (
            G * math.cos(vehicle.pitch)
            + road_vibration
            + random.gauss(0.0, noise_a * 2)
        )

        # Gyroscope channels
        self.pitch_rate = random.gauss(0.0, noise_g)
        self.yaw_rate = vehicle.yaw_rate + random.gauss(0.0, noise_g)

        return {
            "ax": round(self.ax, 4),
            "ay": round(self.ay, 4),
            "az": round(self.az, 4),
            "pitch_rate": round(self.pitch_rate, 4),
            "yaw_rate": round(self.yaw_rate, 4),
        }
