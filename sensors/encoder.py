"""
sensors/encoder.py — AS5600  12-bit Magnetic Wheel Encoder Model
=================================================================

Simulates a contactless magnetic encoder mounted on one driven wheel.
Provides an independent ground-speed reading for Time-To-Collision
(TTC) cross-validation against the radar's Doppler velocity.

If the encoder reads near-zero speed but the factory AEB fires,
the trigger is almost certainly a phantom (the vehicle is stationary
and cannot collide with anything).

Reference: EdgeAI_Guardian_Corrected.docx  §6, Feature F8
"""

import random
from config import ENCODER_NOISE


class EncoderSensor:
    """
    Produces per-tick wheel-speed reading.
    """

    def __init__(self):
        self.wheel_speed = 0.0  # [m/s]

    def read(self, vehicle, noise_sigma: float = ENCODER_NOISE) -> float:
        """
        Return the ground speed with sensor noise and tyre-slip model.

        A small Gaussian noise simulates measurement jitter.
        Negative speeds are clamped to zero (encoder is unsigned).
        """
        self.wheel_speed = max(
            0.0,
            vehicle.speed + random.gauss(0.0, noise_sigma),
        )
        return self.wheel_speed
