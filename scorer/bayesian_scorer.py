"""
scorer/bayesian_scorer.py — 7-Domain Bayesian Threat Scorer
=============================================================

This is the brain of the Edge AI Guardian co-processor.

Architecture:
  Instead of a weighted linear sum, this scorer uses a
  multi-variate Bayesian update loop.  Each sensor domain
  is treated as an independent evidence source that updates
  the posterior probability P(genuine | evidence).

  Starting from a prior P(genuine) = 0.50, each domain
  multiplies the odds ratio by its likelihood ratio:

      odds = P / (1 − P)
      odds *= LR_domain
      P = odds / (1 + odds)

  This preserves strict auditability:  every decision can
  be traced back to exactly which sensor domain shifted the
  probability and by how much.

Hard-Veto Rule  (SAFETY CRITICAL):
  Suppression (P < 0.35) is ONLY permitted if BOTH the
  OPS243-C radar AND the TF-Luna LiDAR array simultaneously
  confirm ABSOLUTE ABSENCE of any target.

  If either sensor detects anything, or if either sensor is
  uncertain, P(genuine) is forced to 1.0 and the factory
  brake is allowed through.

  Rationale:  "Suppression requires active confirmation of
  absence, not merely failure to confirm presence."
  — EdgeAI_Guardian_Corrected.docx  §9, Limitation #1

Reference: EdgeAI_Guardian_Corrected.docx  §2-3, Features F11-F12
"""

import math

from config import (
    PRIOR_P_GENUINE,
    BAYESIAN_WEIGHTS,
    THRESHOLD_FULL_BRAKE,
    THRESHOLD_GRADUATED_BRAKE,
    THRESHOLD_ALERT_ONLY,
    GRADUATED_FORCE_FRACTION,
    IMU_Z_SPIKE_THRESH,
    G,
)


class BayesianThreatScorer:
    """
    Computes P(genuine | all_sensor_evidence) via iterative
    Bayesian updating, then maps to a graduated braking decision.
    """

    def __init__(self):
        self.prior = PRIOR_P_GENUINE
        self.domain_config = BAYESIAN_WEIGHTS

    # ────────────────────────────────────────────────────────────
    #  Internal: Bayesian odds-ratio update
    # ────────────────────────────────────────────────────────────
    @staticmethod
    def _bayesian_update(p_current: float, likelihood_ratio: float) -> float:
        """
        Update a probability using the odds-ratio form of Bayes' theorem.

            odds_posterior = odds_prior × LR
            P_posterior = odds_posterior / (1 + odds_posterior)

        Parameters
        ----------
        p_current         : current probability  [0, 1]
        likelihood_ratio  : P(evidence | genuine) / P(evidence | phantom)
                            > 1 means evidence supports "genuine"
                            < 1 means evidence supports "phantom"
        """
        # Clamp to avoid division-by-zero at extremes
        p = max(1e-9, min(1.0 - 1e-9, p_current))
        odds = p / (1.0 - p)
        odds *= likelihood_ratio
        return odds / (1.0 + odds)

    # ────────────────────────────────────────────────────────────
    #  Per-domain evidence evaluation
    # ────────────────────────────────────────────────────────────
    def _eval_radar(self, inputs: dict) -> float:
        """
        Evaluate radar evidence.

        Radar detecting a closing physical target is strong evidence
        of a genuine threat.  Radar seeing NOTHING when the factory
        AEB triggered is strong evidence of a phantom.
        """
        cfg = self.domain_config["radar"]
        if inputs["radar_detected"]:
            if inputs["radar_velocity"] < -0.5 and inputs["radar_distance"] < 40.0:
                return cfg["lr_confirm"]         # Strong genuine evidence
            elif inputs["radar_distance"] < 15.0:
                return cfg["lr_confirm"] * 0.7   # Moderate — static close object
            else:
                return 1.0                       # Neutral
        else:
            return cfg["lr_deny"]                # Nothing there → phantom evidence

    def _eval_lidar(self, inputs: dict) -> float:
        """
        Evaluate LiDAR array evidence.

        If the radar says a threat is within 8 m (LiDAR range) but
        LiDAR sees nothing, this is a STRONG phantom indicator.
        If LiDAR confirms the object, it corroborates the radar.
        """
        cfg = self.domain_config["lidar"]
        any_lidar_hit = any(inputs["lidar_detected"])

        if inputs["radar_detected"] and inputs["radar_distance"] <= 8.0:
            # In LiDAR range — cross-validation is critical
            if any_lidar_hit:
                return cfg["lr_confirm"]         # Corroborated
            else:
                return cfg["lr_deny"]            # Radar says close, LiDAR empty → suspicious
        elif any_lidar_hit:
            return cfg["lr_confirm"] * 0.8       # LiDAR sees something independently
        else:
            return 1.0                           # Object is beyond LiDAR range, neutral

    def _eval_inertial(self, inputs: dict) -> float:
        """
        Evaluate inertial (IMU) evidence.

        Speed-breaker detection:  if the Z-axis vibration exceeds
        the threshold, the road event is classified as a speed
        breaker, which is strong phantom evidence.
        """
        cfg = self.domain_config["inertial"]

        # Speed-breaker signature: high-amplitude, short-duration Z-spike
        if inputs["imu_az_vibration"] > IMU_Z_SPIKE_THRESH:
            return cfg["lr_deny"]                # Speed breaker → phantom

        # If vehicle is decelerating hard, consistent with genuine stop
        if abs(inputs["imu_ax"]) > 2.0:
            return cfg["lr_confirm"] * 0.8
        return 1.0                               # Neutral

    def _eval_encoder(self, inputs: dict) -> float:
        """
        Evaluate encoder evidence.

        If the wheel-speed encoder reads near-zero, the vehicle is
        stationary.  A stationary vehicle cannot collide with anything,
        so any AEB trigger is certainly a phantom.
        """
        cfg = self.domain_config["encoder"]
        if inputs["encoder_speed"] < 0.3:
            return cfg["lr_deny"]                # Stationary → phantom
        return 1.0                               # Neutral

    def _eval_gps_prior(self, inputs: dict) -> float:
        """
        Evaluate GPS location prior.

        If the fleet phantom database has a high historical phantom
        density at this GPS coordinate, the likelihood of a genuine
        threat decreases proportionally.
        """
        cfg = self.domain_config["gps_prior"]
        p_phantom = inputs["gps_phantom_prior"]

        if p_phantom > 0.6:
            return cfg["lr_deny"]                # Known phantom hotspot
        elif p_phantom > 0.3:
            return cfg["lr_deny"] * 1.5          # Moderate phantom history
        return 1.0                               # Clean location

    def _eval_v2v(self, inputs: dict) -> float:
        """
        Evaluate V2V fleet corroboration.

        A trusted fleet vehicle reporting a genuine brake nearby
        increases P(genuine).  A trusted vehicle reporting a phantom
        zone decreases it.  Untrusted or rejected broadcasts are
        ignored (LR = 1.0, no effect).
        """
        cfg = self.domain_config["v2v"]

        if not inputs["v2v_active"]:
            return 1.0                           # No V2V data → neutral

        trust = inputs["v2v_trust_weight"]
        if trust < 0.1:
            return 1.0                           # Rejected or untrusted

        if inputs["v2v_event_type"] == "genuine_brake":
            return 1.0 + (cfg["lr_confirm"] - 1.0) * trust  # Scale by trust
        elif inputs["v2v_event_type"] == "phantom_brake":
            return 1.0 - (1.0 - cfg["lr_deny"]) * trust     # Scale by trust
        return 1.0

    def _eval_camera(self, inputs: dict) -> float:
        """
        Evaluate camera lighting-context prior.

        High shadow risk means the factory AEB was probably triggered
        by a shadow / glare event, slightly favouring phantom.
        """
        cfg = self.domain_config["camera_prior"]
        shadow_risk = inputs["camera_shadow_risk"]

        if shadow_risk > 0.6:
            return cfg["lr_deny"]                # Deep shadow → phantom evidence
        elif shadow_risk > 0.2:
            return cfg["lr_deny"] * 1.3          # Moderate shadow
        return 1.0                               # Clear lighting

    # ────────────────────────────────────────────────────────────
    #  Main scoring entry point
    # ────────────────────────────────────────────────────────────
    def compute(self, inputs: dict, aeb_triggered: bool) -> dict:
        """
        Run the full 7-domain Bayesian update loop.

        Parameters
        ----------
        inputs        : dict of sensor readings (see engine/simulator.py)
        aeb_triggered : bool — has the factory AEB fired?

        Returns
        -------
        dict with:
            p_genuine        : float  — posterior probability
            decision         : str    — "FULL_BRAKE" / "GRADUATED_BRAKE" /
                                        "ALERT_ONLY" / "SUPPRESS_PHANTOM" / "IDLE"
            commanded_force  : float  — fraction of max braking (0.0–1.0)
            alert_state      : str    — driver alert level
            domain_lrs       : dict   — per-domain likelihood ratios (audit trail)
            veto_active      : bool   — was the hard-veto rule invoked?
        """
        # If factory AEB has not triggered, the co-processor is idle
        if not aeb_triggered:
            return {
                "p_genuine": 0.0,
                "decision": "IDLE",
                "commanded_force": 0.0,
                "alert_state": "NONE",
                "domain_lrs": {},
                "veto_active": False,
            }

        # ── Step 1: Compute likelihood ratios for each domain ───
        domain_lrs = {
            "radar":        self._eval_radar(inputs),
            "lidar":        self._eval_lidar(inputs),
            "inertial":     self._eval_inertial(inputs),
            "encoder":      self._eval_encoder(inputs),
            "gps_prior":    self._eval_gps_prior(inputs),
            "v2v":          self._eval_v2v(inputs),
            "camera_prior": self._eval_camera(inputs),
        }

        # ── Step 2: Iterative Bayesian update ───────────────────
        p = self.prior
        for domain_name, lr in domain_lrs.items():
            p = self._bayesian_update(p, lr)

        # ── Step 3: HARD-VETO RULE  (safety-critical) ──────────
        #
        #   Suppression is BLOCKED unless BOTH radar AND LiDAR
        #   confirm absolute absence of a target.
        #
        #   "Suppression requires active confirmation of absence,
        #    not merely failure to confirm presence."
        #
        radar_clear = not inputs["radar_detected"]
        lidar_clear = not any(inputs["lidar_detected"])
        veto_active = False

        if not (radar_clear and lidar_clear):
            # At least one range-finding sensor sees something.
            # Override: force P(genuine) = 1.0, do NOT suppress.
            if p < THRESHOLD_ALERT_ONLY:
                p = 1.0
                veto_active = True

        # ── Step 4: Map P(genuine) → graduated decision ────────
        if p > THRESHOLD_FULL_BRAKE:
            decision = "FULL_BRAKE"
            commanded_force = 1.0
            alert_state = "NONE"
        elif p > THRESHOLD_GRADUATED_BRAKE:
            decision = "GRADUATED_BRAKE"
            commanded_force = GRADUATED_FORCE_FRACTION
            alert_state = "AUDIBLE_WARNING"
        elif p > THRESHOLD_ALERT_ONLY:
            decision = "ALERT_ONLY"
            commanded_force = 0.0
            alert_state = "STRONG_HAPTIC_ALERT"
        else:
            decision = "SUPPRESS_PHANTOM"
            commanded_force = 0.0
            alert_state = "LOGGED_ONLY"

        # Round LRs for readability in logs
        domain_lrs = {k: round(v, 4) for k, v in domain_lrs.items()}

        return {
            "p_genuine": round(p, 6),
            "decision": decision,
            "commanded_force": commanded_force,
            "alert_state": alert_state,
            "domain_lrs": domain_lrs,
            "veto_active": veto_active,
        }
