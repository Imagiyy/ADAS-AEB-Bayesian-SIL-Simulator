"""
sensors/camera.py — OV2640  Lighting-Context Camera Prior
==========================================================

The camera is used ONLY for shadow / glare / tunnel context
as a prior modifier — NOT for object detection.

This is a critical design distinction:
  The factory Mobileye EyeQ4 already does object detection.
  Adding another object-detection camera would be redundant
  and would fail on the same phantom triggers.  Instead,
  the OV2640 measures ambient light levels to detect
  conditions that commonly cause false positives:

    • Sudden lux drop    → tunnel entrance / shadow band
    • Rapid oscillation  → tree-shadow flicker on road
    • Glare spike        → setting sun / wet road reflection

When shadow risk is high, the scorer *reduces* confidence
in the factory AEB trigger, making suppression more likely.

Reference: EdgeAI_Guardian_Corrected.docx  §3, Feature F17
"""

from config import (
    CAMERA_SHADOW_LUX_DEEP,
    CAMERA_SHADOW_LUX_MODERATE,
    CAMERA_SHADOW_COEFF_DEEP,
    CAMERA_SHADOW_COEFF_MOD,
)


class CameraContextSensor:
    """
    Produces per-tick reading:
        shadow_risk : float 0–1, how likely the current lighting
                      environment is producing phantom triggers
    """

    def __init__(self):
        self.shadow_risk = 0.0
        self.ambient_lux = 1000.0

    def read(self, current_lux: float) -> float:
        """
        Classify ambient light level into a shadow-risk score.

        Parameters
        ----------
        current_lux : simulated ambient illuminance  [lux]
                      Normal daylight ≈ 1000–2000 lux
                      Heavy shade     ≈ 100–500 lux
                      Tunnel entrance ≈ 50–150 lux
        """
        self.ambient_lux = current_lux

        if current_lux < CAMERA_SHADOW_LUX_DEEP:
            self.shadow_risk = CAMERA_SHADOW_COEFF_DEEP
        elif current_lux < CAMERA_SHADOW_LUX_MODERATE:
            self.shadow_risk = CAMERA_SHADOW_COEFF_MOD
        else:
            self.shadow_risk = 0.0

        return self.shadow_risk
