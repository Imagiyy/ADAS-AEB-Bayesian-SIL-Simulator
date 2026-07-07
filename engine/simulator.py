"""
engine/simulator.py — Core Simulation Loop
============================================

This is the main simulation engine.  It:
  1. Instantiates a Vehicle, Obstacle, and all 7 sensor models
  2. Runs a time-stepping loop at 50 Hz (20 ms per tick)
  3. At each tick:
     a. Reads dynamic environment profiles (light, vibration, μ, steering)
     b. Queries all sensors against the current vehicle + obstacle state
     c. Feeds sensor evidence into the Bayesian threat scorer
     d. Applies the graduated braking decision to the vehicle physics
     e. Records the full telemetry snapshot for the dashboard
  4. Returns a structured result dict for each scenario

The simulation is deterministic for a given random seed, enabling
reproducible benchmark runs.

Reference: EdgeAI_Guardian_Corrected.docx  §2 (System Flow), §7 (Latency)
"""

import random

from config import SIM_DT, SIM_DEFAULT_DURATION, STM32_LATENCY_US, SSR_LATENCY_US, G
from models.vehicle import Vehicle
from models.obstacle import Obstacle
from sensors.radar import RadarSensor
from sensors.lidar import LidarArraySensor
from sensors.imu import ImuSensor
from sensors.encoder import EncoderSensor
from sensors.gps import GpsSensor
from sensors.camera import CameraContextSensor
from sensors.v2v import V2vReceiver
from scorer.bayesian_scorer import BayesianThreatScorer


class SimulatorEngine:
    """
    Runs a single scenario and produces a time-series telemetry log.
    """

    def __init__(self, phantom_database: dict, seed: int = 42):
        self.phantom_db = phantom_database
        self.seed = seed

    def run(self, scenario: dict) -> dict:
        """
        Execute a complete scenario simulation.

        Parameters
        ----------
        scenario : dict from scenarios/definitions.py

        Returns
        -------
        dict with:
            name        : str
            description : str
            data        : list[dict]  — one entry per time-step
        """
        # Deterministic random seed for reproducibility
        random.seed(self.seed)

        # ── 1. Instantiate models ──────────────────────────────
        duration = scenario.get("duration", SIM_DEFAULT_DURATION)
        dt = SIM_DT
        total_steps = int(duration / dt)

        vehicle = Vehicle(
            speed=scenario["initial_speed"],
            mu=scenario["mu_profile"](0.0),
        )

        obs_cfg = scenario["obstacle"]
        obstacle = Obstacle(
            x=obs_cfg["x"],
            y=obs_cfg["y"],
            vx=obs_cfg["vx"],
            vy=obs_cfg["vy"],
            obstacle_type=obs_cfg["type"],
        )

        # ── 2. Instantiate all sensors ─────────────────────────
        radar = RadarSensor()
        lidar = LidarArraySensor()
        imu = ImuSensor()
        encoder = EncoderSensor()
        gps = GpsSensor(self.phantom_db)
        camera = CameraContextSensor()
        v2v = V2vReceiver()

        # ── 3. Instantiate scorer ──────────────────────────────
        scorer = BayesianThreatScorer()

        # ── 4. Get profile functions ───────────────────────────
        light_fn = scenario.get("light_profile", lambda t: 1000.0)
        vibration_fn = scenario.get("vibration_profile", lambda t: 0.05)
        steering_fn = scenario.get("steering_profile", lambda t: 0.0)
        mu_fn = scenario.get("mu_profile", lambda t: 0.80)
        road_slope = scenario.get("road_slope", 0.0)
        road_banking = scenario.get("road_banking", 0.0)
        aeb_trigger_time = scenario.get("aeb_trigger_time", 1.0)
        v2v_messages = scenario.get("v2v_messages", [])

        # ── 5. Simulation loop ─────────────────────────────────
        history = []

        for step in range(total_steps):
            t = step * dt

            # ─── 5a. Read dynamic environment profiles ─────────
            vehicle.steering_angle = steering_fn(t)
            vehicle.mu = mu_fn(t)
            current_lux = light_fn(t)
            vibration = vibration_fn(t)

            # ─── 5b. Query all sensors ─────────────────────────
            rad_det, rad_dist, rad_vel = radar.read(vehicle, obstacle)
            lid_det, lid_dist = lidar.read(vehicle, obstacle)
            enc_speed = encoder.read(vehicle)
            gps_lat, gps_lon, gps_prior, prior_type = gps.read(vehicle)
            shadow_risk = camera.read(current_lux)

            # Process V2V broadcasts (check if any are active at this time)
            v2v_trust = 0.0
            v2v_event = None
            v2v_status = "NO_MESSAGE"
            v2v_sender_rep = 0.0

            for msg in v2v_messages:
                if t >= msg.get("time_active", 999.0):
                    result = v2v.process_broadcast(vehicle, msg)
                    if result["status"] == "ACCEPTED":
                        v2v_trust = result["trust_weight"]
                        v2v_event = msg["event_type"]
                        v2v_status = result["status"]
                        v2v_sender_rep = result["sender_rep"]
                    elif "REJECTED" in result["status"]:
                        # Log the rejection but don't use the data
                        v2v_status = result["status"]
                        v2v_sender_rep = result["sender_rep"]

            # ─── 5c. Has the factory AEB triggered? ────────────
            aeb_triggered = t >= aeb_trigger_time

            # ─── 5d. Compile sensor inputs for the scorer ──────
            sensor_inputs = {
                "radar_detected": rad_det,
                "radar_distance": rad_dist,
                "radar_velocity": rad_vel,
                "lidar_detected": lid_det,
                "lidar_distances": lid_dist,
                "imu_ax": 0.0,              # Updated after physics step
                "imu_az_vibration": vibration,
                "encoder_speed": enc_speed,
                "gps_phantom_prior": gps_prior,
                "v2v_active": v2v_event is not None,
                "v2v_trust_weight": v2v_trust,
                "v2v_event_type": v2v_event,
                "camera_shadow_risk": shadow_risk,
            }

            # ─── 5e. Run the Bayesian threat scorer ────────────
            score_result = scorer.compute(sensor_inputs, aeb_triggered)

            # ─── 5f. Apply braking decision to vehicle physics ─
            max_braking = vehicle.mu * G
            commanded_decel = score_result["commanded_force"] * max_braking

            dynamics = vehicle.update(
                dt,
                commanded_decel,
                road_slope=road_slope,
                road_banking=road_banking,
            )

            # Read IMU after physics update (captures actual decel)
            imu_data = imu.read(
                vehicle,
                vehicle.deceleration,
                dynamics["lateral_accel"],
                vibration,
            )

            # ─── 5g. Advance obstacle ──────────────────────────
            obstacle.update(dt)

            # ─── 5h. Record telemetry snapshot ─────────────────
            snapshot = {
                "time": round(t, 3),
                "vehicle_speed_kmh": round(vehicle.speed * 3.6, 2),
                "vehicle_speed_ms": round(vehicle.speed, 3),
                "vehicle_x": round(vehicle.x, 2),
                "vehicle_decel": round(vehicle.deceleration, 3),
                "lateral_accel": dynamics["lateral_accel"],
                "max_safe_decel": dynamics["max_safe_decel"],
                "effective_decel": dynamics["effective_decel"],
                "friction_limited": dynamics["friction_limited"],
                "current_mu": round(vehicle.mu, 3),
                "aeb_triggered": aeb_triggered,
                "p_genuine": score_result["p_genuine"],
                "decision": score_result["decision"],
                "commanded_force": score_result["commanded_force"],
                "alert_state": score_result["alert_state"],
                "veto_active": score_result["veto_active"],
                "domain_lrs": score_result["domain_lrs"],
                "radar_detected": rad_det,
                "radar_distance": round(rad_dist, 2) if rad_dist < 200 else None,
                "radar_velocity": round(rad_vel, 3) if rad_dist < 200 else 0.0,
                "lidar_detected": lid_det,
                "lidar_min_dist": round(min(lid_dist), 2) if min(lid_dist) < 200 else None,
                "encoder_speed": round(enc_speed, 3),
                "imu_ax": imu_data["ax"],
                "imu_az": imu_data["az"],
                "vibration_input": round(vibration, 3),
                "gps_phantom_prior": round(gps_prior, 3),
                "gps_prior_type": prior_type,
                "camera_shadow_risk": round(shadow_risk, 3),
                "camera_lux": round(current_lux, 1),
                "v2v_trust": round(v2v_trust, 4),
                "v2v_event": v2v_event,
                "v2v_status": v2v_status,
                "v2v_sender_rep": round(v2v_sender_rep, 4),
                "compute_latency_us": STM32_LATENCY_US,
                "relay_latency_us": SSR_LATENCY_US,
                "total_guardian_latency_us": STM32_LATENCY_US + SSR_LATENCY_US,
            }
            history.append(snapshot)

        return {
            "name": scenario["name"],
            "description": scenario["description"],
            "data": history,
        }
