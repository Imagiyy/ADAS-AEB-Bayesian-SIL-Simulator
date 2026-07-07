# Edge AI Guardian: Multi-Domain AEB Co-Processor SIL Simulator

[![Status: Production-Ready](https://img.shields.us/badge/Status-Production--Ready-success.svg)](#)
[![Dependencies: Zero](https://img.shields.us/badge/Dependencies-Zero-blue.svg)](#)
[![Python: 3.8+](https://img.shields.us/badge/Python-3.8%2B-blue.svg)](#)
[![Track: Tata Technologies InnoVent](https://img.shields.us/badge/Track-Tata%20Technologies%20InnoVent-orange.svg)](#)

An interactive, high-fidelity Software-in-the-Loop (SIL) simulator for the **Edge AI Guardian ADAS Co-Processor**. The Edge AI Guardian is a low-latency, modular safety validation layer designed to prevent **Automatic Emergency Braking (AEB) false-triggering** caused by road phantom targets (e.g. tree shadows, toll booth structures, speed breakers) under complex Indian road conditions.

---

## 📖 Table of Contents
- [System Architecture](#-system-architecture)
- [Mathematical & Physics Formulations](#-mathematical--physics-formulations)
  - [1. Multivariate Bayesian Threat Scorer](#1-multivariate-bayesian-threat-scorer)
  - [2. Vehicle Dynamics & Friction Circle Limit](#2-vehicle-dynamics--friction-circle-limit)
  - [3. Grade Compensation](#3-grade-compensation)
  - [4. V2V Security reputation decay](#4-v2v-security-reputation-decay)
- [Simulator Features & Real-Time Controls](#-simulator-features--real-time-controls)
- [Simulation Scenario Profiles](#-simulation-scenario-profiles)
- [Project Directory Structure](#-project-directory-structure)
- [Quick Start & Execution](#-quick-start--execution)
- [Co-Processor Benchmarks](#-co-processor-benchmarks)

---

## 🧠 System Architecture

The Edge AI Guardian sits as an inline validator between the factory ADAS primary ECU and the braking actuator.

```mermaid
graph TD
    A[Primary ADAS ECU] -->|Brake Request| B[Edge AI Guardian Co-Processor]
    B -->|7-Domain Scorer| C{Hard-Veto Evaluator}
    D[Sensors Array] -->|Telemetry Inputs| B
    C -->|Pass Through| E[Brake Actuator]
    C -->|Veto / Suppress Phantom| F[Braking Suppressed]
    subgraph Sensors Array
        S1[OPS243-C FMCW Radar]
        S2[3x TF-Luna LiDAR Array]
        S3[ICM-42688-P 6-Axis IMU]
        S4[AS5600 Magnetic Encoder]
        S5[NEO-6M GPS Receiver]
        S6[OV2640 Context Camera]
        S7[V2V Telemetry Node]
    end
    S1 --> D
    S2 --> D
    S3 --> D
    S4 --> D
    S5 --> D
    S6 --> D
    S7 --> D
```

---

## 📊 Mathematical & Physics Formulations

### 1. Multivariate Bayesian Threat Scorer
Instead of using unsafe weighted linear sums, the threat scoring engine uses an iterative **Bayesian Update Loop**. It treats each sensor domain as an independent source of evidence, updating the posterior probability $P(\text{genuine} \mid E)$ from a default prior $P(\text{genuine}) = 0.50$.

For each domain $i$:
$$\text{Odds}_{\text{posterior}} = \text{Odds}_{\text{prior}} \times \text{LR}_i$$
$$P_{\text{posterior}} = \frac{\text{Odds}_{\text{posterior}}}{1 + \text{Odds}_{\text{posterior}}}$$

Where the **Likelihood Ratio (LR)** is defined as:
$$\text{LR}_i = \frac{P(E_i \mid \text{genuine})}{P(E_i \mid \text{phantom})}$$

- **Hard-Veto Rule:** Command suppression is blocked ($P_{\text{genuine}} = 1.0$) unless both the FMCW Radar and the 3x LiDAR array simultaneously confirm the absolute absence of a tracking target.

### 2. Vehicle Dynamics & Friction Circle Limit
During cornering maneuvers, the maximum deceleration the tires can sustain longitudinally is capped by lateral loads. The simulator evaluates this dynamically using the **Friction Circle Limit**:
$$a_{\text{long, max}} = \sqrt{(\mu \cdot g)^2 - a_{\text{lat}}^2}$$
Where:
- $\mu$ is the tyre-road friction coefficient.
- $g$ is the acceleration due to gravity ($9.81 \text{ m/s}^2$).
- $a_{\text{lat}}$ is the lateral acceleration derived from the bicycle model: $a_{\text{lat}} = v \cdot \omega$.

If the co-processor requests a deceleration $a_{\text{commanded}} > a_{\text{long, max}}$, the braking command is capped to the safe tire limits, and a **Friction Limit Veto** is flagged on the telemetry dashboard.

### 3. Grade Compensation
When negotiating grades, gravity affects deceleration. The simulator applies the grade compensation equation to yield the effective deceleration:
$$a_{\text{eff}} = a_{\text{applied}} + g \cdot \sin(\theta)$$
Where:
- $\theta > 0$ represents an uphill grade (gravity assists deceleration).
- $\theta < 0$ represents a downhill grade (gravity opposes deceleration).

### 4. V2V Security Reputation Decay
V2V messages from external fleet units are passed through an **Exponential Moving Average (EMA) Reputation Decay Filter** to identify cyber-physical attacks:
$$R_{t} = \alpha \cdot R_{t-1} + (1 - \alpha) \cdot \Delta R$$
Kinematically implausible alerts (e.g. rapid acceleration spikes) or failed CRC checks trigger rapid reputation decay, causing the co-processor to suppress rogue alerts.

---

## ⚡ Simulator Features & Real-Time Controls

The dashboard comes with an interactive client-side **Continuous Drive Mode** featuring:
- **Weather Profiles:** Toggle between environments (Sunny, Rainy, Hydroplaning, Damp, Snowy, Black Ice, Muddy, Loose Gravel) to observe their effect on the road friction coefficient $\mu$.
- **Real-Time Braking & Collision Evaluation:**
  - **Safe Stop:** If the vehicle stops safely before hitting an obstacle, it shows a green banner detailing the stopping time, initial speed, and stopping distance.
  - **Collision Notification:** If target deceleration cannot stop the vehicle in time due to speed or slick weather, a flashing red warning banner displays the crash impact speed and braking duration prior to impact.
- **Dynamic Terrain Spikes:** Toggling a Speed Bump injects high-amplitude, short-duration Z-axis vertical acceleration spikes into the IMU sensor to evaluate vibration-phantom suppression.
- **Rogue V2V Attacks:** Trigger kinematically implausible alerts to watch the co-processor's trust decay filter suppress the attack on the fly.

---

## 🛣️ Simulation Scenario Profiles

The compiler evaluates seven standardized scenarios representing standard Indian road profiles:

| Scenario | Name | Speed | Expected Decision | Focus |
|---|---|---|---|---|
| **S1** | Toll Booth Canopy | 50 km/h | `SUPPRESS_PHANTOM` | Lighting context camera overrides shadow phantom |
| **S2** | Speed Breaker | 40 km/h | `SUPPRESS_PHANTOM` | IMU Z-axis spike filter detects vertical profile |
| **S3** | Tree Shadow Bands | 60 km/h | `SUPPRESS_PHANTOM` | 5 Hz light-dark frequency detection |
| **S4** | Adverse Weather | 45 km/h | `SUPPRESS_PHANTOM` | High noise index camera suppression |
| **S5** | Genuine Collision | 60 km/h | `FULL_BRAKE` | AEB gate opens for valid FMCW + LiDAR targets |
| **S6** | Ghat Cornering | 50 km/h | `FULL_BRAKE` | Friction circle cap active on wet asphalt |
| **S7** | Rogue V2V Attack | 55 km/h | `FULL_BRAKE` | Rejection of kinematically implausible rogue messages |

---

## 📂 Project Directory Structure

```
edge-ai-guardian/
├── main.py                  # Simulator Entry point
├── config.py                # Hyperparameters, sensor specs, thresholds
├── models/
│   ├── vehicle.py           # Longitudinal & lateral dynamics
│   └── obstacle.py          # Obstacle entity kinematic states
├── sensors/
│   ├── radar.py             # 24 GHz FMCW Doppler sensor
│   ├── lidar.py             # 3-Ray TF-Luna LiDAR array
│   ├── imu.py               # ICM-42688-P 6-axis IMU model
│   ├── encoder.py           # AS5600 wheel encoder model
│   ├── gps.py               # NEO-6M GPS & phantom prior database
│   ├── camera.py            # OV2640 context camera model
│   └── v2v.py               # V2V receiver & EMA trust validator
├── scorer/
│   └── bayesian_scorer.py   # 7-Domain Bayesian update engine
├── scenarios/
│   └── definitions.py       # Pre-configured scenario profiles
├── engine/
│   └── simulator.py         # 50 Hz simulation time-stepper
└── dashboard/
    └── generator.py         # Interactive HTML report compiler
```

---

## 🚀 Quick Start & Execution

### Prerequisites
- Python 3.8+ (No external package dependencies needed).

### Steps
1. Clone the repository and navigate to the directory:
   ```bash
   git clone https://github.com/<your-username>/edge-ai-guardian.git
   cd edge-ai-guardian
   ```
2. Run the compiler:
   ```bash
   python3 main.py
   ```
3. Open the compiled [report.html](report.html) in your browser:
   ```bash
   # Linux
   xdg-open report.html
   # macOS
   open report.html
   ```

---

## 📉 Co-Processor Benchmarks

- **MCU Compute Latency:** 1.5 µs (256 instruction cycles @ 168 MHz).
- **Solid State Relay Switching Latency:** 100.0 µs.
- **Total Co-processor Latency:** **101.5 µs**.
- *This compute envelope consumes only ~0.04% of the average brake chain time (250.0 ms), verifying its real-time vehicle integration.*
