#!/usr/bin/env python3
"""
main.py — Edge AI Guardian  SIL Simulator Entry Point
======================================================

Usage:
    python3 main.py

This script:
  1. Loads the 7 standardised scenario profiles
  2. Runs each through the simulation engine (50 Hz, 4 s each)
  3. Generates an interactive HTML dashboard at ./report.html
  4. Prints a summary table to the terminal

No external dependencies required (Python 3.8+ standard library only).
Chart.js is loaded via CDN inside the generated HTML.

Project structure:
    edge-ai-guardian/
    ├── main.py                  ← you are here
    ├── config.py                ← all constants, thresholds, sensor specs
    ├── models/
    │   ├── vehicle.py           ← 2-D vehicle dynamics + friction circle
    │   └── obstacle.py          ← obstacle entity
    ├── sensors/
    │   ├── radar.py             ← OPS243-C  24 GHz FMCW Doppler
    │   ├── lidar.py             ← 3× TF-Luna LiDAR array
    │   ├── imu.py               ← ICM-42688-P  6-axis IMU
    │   ├── encoder.py           ← AS5600  magnetic wheel encoder
    │   ├── gps.py               ← NEO-6M GPS + phantom-prior DB
    │   ├── camera.py            ← OV2640 lighting-context camera
    │   └── v2v.py               ← ESP32 V2V + EMA trust scoring
    ├── scorer/
    │   └── bayesian_scorer.py   ← 7-domain Bayesian threat scorer
    ├── scenarios/
    │   └── definitions.py       ← 7 scenario profiles
    ├── engine/
    │   └── simulator.py         ← core simulation loop
    └── dashboard/
        └── generator.py         ← interactive HTML dashboard builder
"""

import os
import sys

# Ensure imports resolve from this directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scenarios.definitions import ALL_SCENARIOS, PHANTOM_DATABASE
from engine.simulator import SimulatorEngine
from dashboard.generator import generate_dashboard
from config import STM32_LATENCY_US, SSR_LATENCY_US


def main():
    print("=" * 68)
    print("  EDGE AI GUARDIAN  —  Software-in-the-Loop Simulator")
    print("  7-Domain Bayesian Threat Scorer  |  Hard-Veto Rule Active")
    print("=" * 68)
    print()

    # ── 1. Run all scenarios ───────────────────────────────────
    engine = SimulatorEngine(phantom_database=PHANTOM_DATABASE, seed=42)
    results = []

    for i, scenario in enumerate(ALL_SCENARIOS):
        print(f"  [{i+1}/{len(ALL_SCENARIOS)}]  Running: {scenario['name']} ...", end="  ")
        result = engine.run(scenario)
        results.append(result)

        # Extract the PEAK decision — the step with the highest P(genuine)
        # during the AEB-active window.  This is what matters for the
        # co-processor's actual braking decision.
        triggered_steps = [s for s in result["data"] if s["aeb_triggered"]]
        if triggered_steps:
            final = max(triggered_steps, key=lambda s: s["p_genuine"])
            print(
                f"P={final['p_genuine']:.4f}  →  {final['decision']}"
                f"{'  [VETO]' if final['veto_active'] else ''}"
            )
        else:
            print("AEB not triggered")

    # ── 2. Generate HTML dashboard ─────────────────────────────
    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "report.html"
    )
    generate_dashboard(results, output_path)

    # ── 3. Print summary table ─────────────────────────────────
    print()
    print("─" * 68)
    print(f"  {'SCENARIO':<52} {'DECISION':<20}")
    print("─" * 68)

    for result in results:
        triggered = [s for s in result["data"] if s["aeb_triggered"]]
        if triggered:
            final = max(triggered, key=lambda s: s["p_genuine"])
            dec = final["decision"]
            veto = " [VETO]" if final["veto_active"] else ""
            p = final["p_genuine"]
            name = result["name"][:50]
            print(f"  {name:<52} {dec}{veto}")
        else:
            print(f"  {result['name'][:50]:<52} IDLE")

    print("─" * 68)
    print()
    print(f"  Co-processor latency:  {STM32_LATENCY_US:.1f} µs compute"
          f"  +  {SSR_LATENCY_US:.1f} µs relay"
          f"  =  {STM32_LATENCY_US + SSR_LATENCY_US:.1f} µs total")
    print()
    print(f"  Dashboard:  file://{output_path}")
    print()


if __name__ == "__main__":
    main()
