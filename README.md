# 🛡️ Edge AI Guardian: Multi-Domain AEB Co-Processor SIL Simulator

Zero-dependency Python Software-in-the-Loop (SIL) simulator and HTML telemetry dashboard for evaluating an inline ADAS co-processor that suppresses phantom Automatic Emergency Braking (AEB) false triggers via a 7-domain Bayesian threat scorer.

[![Python](https://img.shields.io/badge/Python-3.8%2B%20(Zero%20Deps)-2563eb?style=for-the-badge&logo=python&logoColor=white)](main.py)
[![Latency](https://img.shields.io/badge/Compute-1.5%20%C2%B5s%20%7C%20101.5%20%C2%B5s%20Total-0f766e?style=for-the-badge)](#co-processor-benchmarks)
[![Scenarios](https://img.shields.io/badge/SIL%20Profiles-7%20Road%20Scenarios-15803d?style=for-the-badge)](#simulation-scenarios)
[![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-475569?style=for-the-badge)](#license--contact)

```mermaid
graph LR
    ECU["Primary ADAS ECU<br/>(Brake Request)"] --> Guard["Edge AI Guardian<br/>7-Domain Bayesian Scorer"]
    Sensors["Radar · 3x LiDAR · IMU<br/>Encoder · GPS · Camera · V2V"] --> Guard
    Guard --> Veto{"Hard-Veto Gate"}
    Veto -->|"Genuine Target"| Brake["Brake Actuator"]
    Veto -->|"Phantom Target"| Suppress["AEB Suppressed"]
```

---

## ⚡ Quickstart

Prerequisites: **Python 3.8+** (standard library only; no external `pip` packages required).

```bash
git clone https://github.com/Imagiyy/Edge-AI-Guardian--Multi-Domain-AEB-Co-Processor-SIL-Simulator.git
cd Edge-AI-Guardian--Multi-Domain-AEB-Co-Processor-SIL-Simulator

python3 main.py       # Runs all 7 scenarios @ 50 Hz and compiles ./report.html
xdg-open report.html  # View interactive telemetry & Continuous Drive Mode (macOS: open report.html)
```

---

## 🛣️ Simulation Scenarios

| ID | Scenario Profile | Speed | Expected Decision | Domain Focus |
| :---: | :--- | :---: | :--- | :--- |
| **S1** | Toll Booth Canopy | 50 km/h | `SUPPRESS_PHANTOM` | Overhead structure & lighting camera context |
| **S2** | Speed Breaker | 40 km/h | `SUPPRESS_PHANTOM` | IMU Z-axis vertical impulse profile |
| **S3** | Tree Shadow Bands | 60 km/h | `SUPPRESS_PHANTOM` | 5 Hz periodic shadow-band modulation |
| **S4** | Adverse Weather | 45 km/h | `SUPPRESS_PHANTOM` | High camera noise index handling |
| **S5** | Genuine Collision | 60 km/h | `FULL_BRAKE` | Hard-veto opens on corroborating Radar + LiDAR |
| **S6** | Ghat Cornering | 50 km/h | `FULL_BRAKE` | Wet-asphalt lateral friction circle cap |
| **S7** | Rogue V2V Attack | 55 km/h | `FULL_BRAKE` | EMA reputation decay suppresses forged alerts |

- **Interactive Dashboard (`report.html`):** Toggle weather surfaces (`Sunny` → `Black Ice`), trigger synthetic speed bumps or rogue V2V alerts, and inspect stopping distance vs crash speed live.

<details>
<summary>📐 Mathematical models, 7-sensor array &amp; directory layout</summary>

### Governing Formulations
- **Iterative Bayesian Update:** $\text{Odds}_{\text{post}} = \text{Odds}_{\text{prior}} \times \text{LR}_i$ from $P(\text{genuine}) = 0.50$, gated by a **Hard-Veto** unless both FMCW Radar (`OPS243-C`) and the 3× LiDAR array (`TF-Luna`) confirm zero target presence.
- **Friction Circle Limit:** Caps longitudinal braking at $a_{\text{long,max}} = \sqrt{(\mu g)^2 - a_{\text{lat}}^2}$ (`a_lat = v * ω`).
- **Grade Compensation:** $a_{\text{eff}} = a_{\text{applied}} + g \sin(\theta)$.
- **V2V Trust Decay:** Exponential Moving Average $R_t = \alpha R_{t-1} + (1 - \alpha)\Delta R$ drops kinematically implausible or CRC-invalid peers.

### Project Structure
```text
.
├── main.py                  # Entry point compiling report.html & CLI summary
├── config.py                # Thresholds, sensor noise specs & constants
├── engine/simulator.py      # 50 Hz simulation time-stepper
├── models/                  # Vehicle bicycle/longitudinal dynamics & obstacles
├── sensors/                 # radar, lidar, imu, encoder, gps, camera, v2v
├── scorer/bayesian_scorer.py# 7-domain likelihood ratio evaluator
├── scenarios/definitions.py # Scenarios S1–S7
└── dashboard/generator.py   # Self-contained HTML telemetry builder
```

</details>

---

## 📉 Co-Processor Benchmarks

- **MCU Compute Latency:** `1.5 µs` (`256` cycles @ `168 MHz`) · **Solid-State Relay:** `100.0 µs` · **Total Inline Envelope:** **`101.5 µs`** (`~0.04%` of a `250 ms` brake chain).

---

## 📄 License & Contact

**All Rights Reserved © 2026 [Imagiyy](https://github.com/Imagiyy).**

- **Issues & Feedback:** [GitHub Issues](https://github.com/Imagiyy/Edge-AI-Guardian--Multi-Domain-AEB-Co-Processor-SIL-Simulator/issues)
- **Direct Contact:** [zuwiabrar@gmail.com](mailto:zuwiabrar@gmail.com)
