"""
dashboard/generator.py — Interactive HTML Telemetry Dashboard & Live SIL Simulator
==================================================================================

Generates a single self-contained HTML file containing:
  • Sidebar with static scenario playlists AND interactive Drive Mode
  • Interactive Control Panel for driving, obstacles, environment, and V2V
  • Real-time Bayesian Threat Scorer update loop (50 Hz)
  • Dynamic scrolling Chart.js telemetry visualization
  • Interactive 2-D parallax canvas simulator showing radar/LiDAR cones
  • Co-processor microsecond latency and V2V reputation status indicator
  • Real-time Action Log Terminal for security audits

The dashboard runs entirely client-side using vanilla HTML/CSS/JS.
"""

import json


def generate_dashboard(results: list, output_path: str):
    """
    Write the interactive HTML dashboard to disk.

    Parameters
    ----------
    results     : list of scenario result dicts from SimulatorEngine.run()
    output_path : absolute path for the output HTML file
    """
    results_json = json.dumps(results)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Edge AI Guardian — Real-Time SIL Simulation Dashboard</title>
    <meta name="description" content="Interactive Software-in-the-Loop simulation dashboard for the Edge AI Guardian co-processor.">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        /* ═══════════════════════════════════════════════════════════
           DESIGN SYSTEM — Dark mode with glassmorphism
           ═══════════════════════════════════════════════════════════ */
        :root {{
            --bg-base: #060A13;
            --bg-surface: rgba(12, 19, 35, 0.75);
            --bg-elevated: rgba(20, 30, 55, 0.6);
            --border: rgba(255, 255, 255, 0.06);
            --border-active: rgba(99, 152, 255, 0.4);
            --accent: #5B8DEF;
            --accent-glow: rgba(91, 141, 239, 0.25);
            --green: #34D399;
            --green-dim: rgba(52, 211, 153, 0.15);
            --orange: #FBBF24;
            --orange-dim: rgba(251, 191, 36, 0.15);
            --red: #F87171;
            --red-dim: rgba(248, 113, 113, 0.15);
            --purple: #A78BFA;
            --text: #E2E8F0;
            --text-dim: #8892A8;
            --text-faint: #5A6478;
            --mono: 'JetBrains Mono', monospace;
            --sans: 'Inter', system-ui, sans-serif;
        }}
        *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

        body {{
            background: var(--bg-base);
            color: var(--text);
            font-family: var(--sans);
            display: flex;
            height: 100vh;
            overflow: hidden;
        }}

        /* ── SIDEBAR ─────────────────────────────────────────────── */
        .sidebar {{
            width: 340px;
            min-width: 340px;
            background: var(--bg-surface);
            border-right: 1px solid var(--border);
            backdrop-filter: blur(16px);
            display: flex;
            flex-direction: column;
            padding: 28px 18px;
            gap: 20px;
            overflow-y: auto;
        }}
        .sidebar-brand {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border);
        }}
        .sidebar-brand .icon {{
            width: 40px; height: 40px;
            background: linear-gradient(135deg, #5B8DEF, #A78BFA);
            border-radius: 10px;
            display: flex; align-items: center; justify-content: center;
            font-size: 1.1rem; font-weight: 800; color: #fff;
        }}
        .sidebar-brand h2 {{
            font-size: 1.15rem;
            font-weight: 700;
            background: linear-gradient(135deg, #93B4F8, #C4B5FD);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            letter-spacing: -0.02em;
        }}
        .sidebar-brand p {{
            font-size: 0.72rem;
            color: var(--text-dim);
            margin-top: 2px;
        }}

        .scenario-list {{ display: flex; flex-direction: column; gap: 8px; }}
        .scenario-item {{
            padding: 12px 14px;
            border-radius: 8px;
            border: 1px solid transparent;
            background: rgba(255,255,255,0.02);
            cursor: pointer;
            font-size: 0.82rem;
            font-weight: 500;
            transition: all 0.18s ease;
            line-height: 1.35;
        }}
        .scenario-item:hover {{
            background: rgba(91, 141, 239, 0.06);
            border-color: rgba(91, 141, 239, 0.15);
        }}
        .scenario-item.active {{
            background: linear-gradient(135deg, rgba(91,141,239,0.18), rgba(167,139,250,0.1));
            border-color: var(--border-active);
            color: #fff;
            box-shadow: 0 2px 12px var(--accent-glow);
        }}
        .sidebar-footer {{
            margin-top: auto;
            border-top: 1px solid var(--border);
            padding-top: 14px;
            font-size: 0.72rem;
            color: var(--text-faint);
            line-height: 1.6;
        }}
        .sidebar-footer strong {{ color: var(--text-dim); }}

        /* ── MAIN CONTENT ────────────────────────────────────────── */
        @keyframes pulse-red-border {{
            0% {{ box-shadow: 0 0 0 0px rgba(248, 113, 113, 0.2); border-color: rgba(248, 113, 113, 0.4); }}
            100% {{ box-shadow: 0 0 12px 3px rgba(248, 113, 113, 0.55); border-color: rgba(248, 113, 113, 0.85); }}
        }}
        @keyframes pulse-green-border {{
            0% {{ box-shadow: 0 0 0 0px rgba(52, 211, 153, 0.2); border-color: rgba(52, 211, 153, 0.4); }}
            100% {{ box-shadow: 0 0 12px 3px rgba(52, 211, 153, 0.55); border-color: rgba(52, 211, 153, 0.85); }}
        }}

        .main {{
            flex: 1;
            overflow-y: auto;
            padding: 36px 40px;
            display: flex;
            flex-direction: column;
            gap: 28px;
        }}

        .header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 20px;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border);
        }}
        .header h1 {{
            font-size: 1.6rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            line-height: 1.3;
        }}
        .header .desc {{
            color: var(--text-dim);
            font-size: 0.88rem;
            margin-top: 6px;
            line-height: 1.5;
            max-width: 720px;
        }}
        .badges {{ display: flex; gap: 10px; flex-shrink: 0; }}
        .badge {{
            padding: 5px 12px;
            border-radius: 9999px;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            white-space: nowrap;
        }}
        .badge-blue {{ background: rgba(91,141,239,0.12); color: #93B4F8; border: 1px solid rgba(91,141,239,0.25); }}
        .badge-green {{ background: var(--green-dim); color: var(--green); border: 1px solid rgba(52,211,153,0.25); }}
        .badge-purple {{ background: rgba(167,139,250,0.12); color: #C4B5FD; border: 1px solid rgba(167,139,250,0.25); }}

        /* ── CONTROLS PANEL ──────────────────────────────────────── */
        .controls-card {{
            display: none;
            background: rgba(20, 32, 58, 0.45);
            border: 1px solid rgba(91, 141, 239, 0.25);
            border-radius: 12px;
            padding: 20px;
            backdrop-filter: blur(12px);
            margin-bottom: 8px;
        }}
        .controls-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 16px;
        }}
        .control-group {{
            display: flex;
            flex-direction: column;
            gap: 8px;
        }}
        .control-label {{
            font-size: 0.72rem;
            font-weight: 700;
            color: var(--text-dim);
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .control-row {{
            display: flex;
            gap: 8px;
            align-items: center;
        }}
        .btn {{
            background: var(--bg-elevated);
            color: var(--text);
            border: 1px solid var(--border);
            padding: 8px 12px;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s ease;
            text-align: center;
            flex: 1;
        }}
        .btn:hover {{
            background: rgba(91, 141, 239, 0.15);
            border-color: var(--accent);
        }}
        .btn-red {{
            border-color: rgba(248, 113, 113, 0.4);
        }}
        .btn-red:hover {{
            background: rgba(248, 113, 113, 0.2);
            border-color: var(--red);
        }}
        .btn-green {{
            border-color: rgba(52, 211, 153, 0.4);
        }}
        .btn-green:hover {{
            background: rgba(52, 211, 153, 0.2);
            border-color: var(--green);
        }}
        .slider {{
            -webkit-appearance: none;
            width: 100%;
            height: 6px;
            background: rgba(255,255,255,0.1);
            border-radius: 3px;
            outline: none;
            margin: 8px 0;
        }}
        .slider::-webkit-slider-thumb {{
            -webkit-appearance: none;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            background: var(--accent);
            cursor: pointer;
            box-shadow: 0 0 8px var(--accent-glow);
        }}
        .status-indicator {{
            font-family: var(--mono);
            font-size: 0.72rem;
            color: var(--text-dim);
            margin-top: 4px;
        }}

        /* ── METRICS ROW ─────────────────────────────────────────── */
        .metrics {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 16px; }}
        .metric {{
            background: var(--bg-elevated);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 16px;
            text-align: center;
            backdrop-filter: blur(8px);
        }}
        .metric-label {{
            font-size: 0.68rem;
            font-weight: 600;
            color: var(--text-faint);
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }}
        .metric-value {{
            font-size: 1.35rem;
            font-weight: 700;
            margin-top: 8px;
            font-family: var(--mono);
        }}

        /* ── DASHBOARD GRID ──────────────────────────────────────── */
        .grid {{ display: grid; grid-template-columns: 5fr 3fr; gap: 24px; }}
        .card {{
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 22px;
            backdrop-filter: blur(12px);
        }}
        .card h3 {{
            font-size: 0.95rem;
            font-weight: 600;
            color: #fff;
            margin-bottom: 18px;
            padding-left: 12px;
            border-left: 3px solid var(--accent);
        }}
        .chart-wrap {{ position: relative; height: 360px; }}

        /* ── P(GENUINE) CONFIDENCE BAR ───────────────────────────── */
        .p-bar-container {{
            background: rgba(0,0,0,0.3);
            border-radius: 6px;
            height: 28px;
            overflow: hidden;
            position: relative;
            margin-bottom: 6px;
        }}
        .p-bar {{
            width: 0%;
            height: 100%;
            border-radius: 6px;
            transition: width 0.1s linear, background 0.1s linear;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding-right: 10px;
            font-family: var(--mono);
            font-size: 0.75rem;
            font-weight: 700;
            color: #fff;
        }}
        .p-bar-labels {{
            display: flex;
            justify-content: space-between;
            font-size: 0.65rem;
            color: var(--text-faint);
            font-family: var(--mono);
            margin-bottom: 16px;
        }}

        /* ── BREAKDOWN BARS ──────────────────────────────────────── */
        .domain-row {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 10px;
            font-size: 0.8rem;
        }}
        .domain-name {{
            width: 100px;
            text-transform: capitalize;
            color: var(--text-dim);
            font-weight: 500;
            flex-shrink: 0;
        }}
        .domain-bar-bg {{
            flex: 1;
            height: 8px;
            background: rgba(255,255,255,0.05);
            border-radius: 4px;
            overflow: hidden;
        }}
        .domain-bar {{
            height: 100%;
            border-radius: 4px;
            transition: width 0.1s linear;
        }}
        .domain-val {{
            width: 55px;
            text-align: right;
            font-family: var(--mono);
            font-weight: 600;
            font-size: 0.75rem;
            flex-shrink: 0;
        }}

        /* ── CANVAS ──────────────────────────────────────────────── */
        .canvas-wrap {{
            background: #070c18;
            border: 1px solid var(--border);
            border-radius: 8px;
            height: 170px;
            overflow: hidden;
        }}
        .canvas-wrap canvas {{ width: 100%; height: 100%; }}

        /* ── LOG TERMINAL ────────────────────────────────────────── */
        .terminal {{
            background: #040710;
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 14px 16px;
            font-family: var(--mono);
            font-size: 0.78rem;
            height: 240px;
            overflow-y: auto;
            color: var(--green);
            line-height: 1.6;
        }}
        .log-line {{ margin-bottom: 3px; }}
        .log-suppress {{ color: var(--green); }}
        .log-brake {{ color: var(--red); }}
        .log-alert {{ color: var(--orange); }}
        .log-veto {{ color: var(--purple); }}

        /* ── LATENCY / V2V INFO CARDS ────────────────────────────── */
        .info-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
        .info-card {{
            background: var(--bg-elevated);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 14px 16px;
        }}
        .info-card h4 {{
            font-size: 0.75rem;
            font-weight: 600;
            color: var(--text-dim);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 8px;
        }}
        .info-card .val {{
            font-family: var(--mono);
            font-size: 1.1rem;
            font-weight: 700;
        }}
        .info-card .sub {{
            font-size: 0.72rem;
            color: var(--text-faint);
            margin-top: 4px;
        }}
    </style>
</head>
<body>

<div class="sidebar">
    <div class="sidebar-brand">
        <div class="icon">EG</div>
        <div>
            <h2>Edge AI Guardian</h2>
            <p>SIL Live Simulation</p>
        </div>
    </div>
    <div class="scenario-list" id="scenarioList">
        <div class="scenario-item active" id="driveModeBtn" onclick="selectDriveMode()">🚗 Continuous Drive Mode</div>
    </div>
    <div class="sidebar-footer">
        <strong>Target MCU:</strong> TI TMS570LC4357<br>
        <strong>Prototype:</strong> STM32F4 @ 168 MHz<br>
        <strong>Scorer:</strong> 7-Domain Bayesian Update<br>
        <strong>Veto Rule:</strong> Radar + LiDAR dual-clear required
    </div>
</div>

<div class="main">
    <div class="header">
        <div>
            <h1 id="scenName">Continuous Drive Mode</h1>
            <div class="desc" id="scenDesc">Drive the vehicle manually or trigger environment changes to observe the co-processor's threat scoring in real time.</div>
        </div>
        <div class="badges">
            <span class="badge badge-blue">Stage 1 SIL</span>
            <span class="badge badge-green">Real-Time Core</span>
            <span class="badge badge-purple">Hard-Veto Active</span>
        </div>
    </div>

    <!-- Collision / Braking Info Banner -->
    <div id="statusBanner" style="display:none; align-items:center; justify-content:space-between; padding: 14px 20px; border-radius: 8px; font-weight: 600; font-size: 0.9rem; margin-bottom: 20px; backdrop-filter: blur(8px); border: 1px solid rgba(255,255,255,0.08);">
        <span id="statusBannerText" style="display:flex; align-items:center; gap:8px;"></span>
        <button class="btn" style="padding: 4px 10px; font-size: 0.75rem; background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.2); color: var(--text); cursor:pointer;" onclick="clearObstacles()">Clear & Reset</button>
    </div>

    <!-- Live Control Panel -->
    <div class="controls-card" id="controlsPanel" style="display: block;">
        <div class="controls-grid">
            <div class="control-group">
                <span class="control-label">Vehicle Control</span>
                <div style="font-size:0.75rem;margin-bottom:2px;">Target Speed: <span id="ctrlSpeedVal" style="font-family:var(--mono);">60</span> km/h</div>
                <input type="range" class="slider" id="ctrlSpeed" min="0" max="100" value="60" oninput="updateTargetSpeed(this.value)">
            </div>
            
            <div class="control-group">
                <span class="control-label">Inject Obstacles</span>
                <div style="display:flex;flex-direction:column;gap:6px;">
                    <div style="display:flex;gap:6px;">
                        <button class="btn btn-red" onclick="spawnObstacle('pedestrian')">Pedestrian</button>
                        <button class="btn btn-red" onclick="spawnObstacle('vehicle')">Vehicle</button>
                    </div>
                    <div style="display:flex;gap:6px;">
                        <button class="btn" onclick="spawnObstacle('shadow')">Shadow</button>
                        <button class="btn" onclick="triggerSpeedBreakerEvent()">Speed Bump</button>
                    </div>
                    <div style="display:flex;gap:6px;">
                        <button class="btn" onclick="spawnObstacle('toll_booth')">Toll Canopy</button>
                        <button class="btn btn-green" onclick="clearObstacles()">Clear Target</button>
                    </div>
                </div>
            </div>

            <div class="control-group">
                <span class="control-label">Road & Environment</span>
                <div style="display:flex;flex-direction:column;gap:6px;">
                    <div class="control-row">
                        <span style="font-size:0.72rem;width:55px;">Weather:</span>
                        <select id="ctrlWeather" class="btn" style="padding:4px;text-align:left;" onchange="setWeather(this.value)">
                            <option value="sunny">Sunny / Dry Asphalt (μ=0.85)</option>
                            <option value="rainy">Rainy / Wet Asphalt (μ=0.45)</option>
                            <option value="hydroplaning">Heavy Rain / Hydroplaning (μ=0.30)</option>
                            <option value="foggy">Foggy / Damp Road (μ=0.60)</option>
                            <option value="snowy">Snowy / Slush (μ=0.20)</option>
                            <option value="black_ice">Black Ice / Freeze (μ=0.10)</option>
                            <option value="muddy">Muddy / Clay Road (μ=0.35)</option>
                            <option value="gravel">Loose Gravel / Sand (μ=0.55)</option>
                        </select>
                    </div>
                    <div style="font-size:0.72rem;margin-top:2px;">Tire Grip (μ): <span id="ctrlMuVal" style="font-family:var(--mono);color:var(--orange);">0.80</span></div>
                    <input type="range" class="slider" id="ctrlMu" min="0.10" max="1.00" step="0.05" value="0.80" oninput="updateMu(this.value)">
                    <div class="control-row">
                        <span style="font-size:0.72rem;width:55px;">Grade:</span>
                        <select id="ctrlSlope" class="btn" style="padding:4px;text-align:left;" onchange="setSlope(this.value)">
                            <option value="flat">Flat (0%)</option>
                            <option value="downhill">Downhill (-5%)</option>
                            <option value="uphill">Uphill (+5%)</option>
                        </select>
                    </div>
                    <button class="btn btn-red" id="manualAebBtn" onclick="triggerManualAeb()">Trigger Factory AEB</button>
                </div>
            </div>

            <div class="control-group">
                <span class="control-label">V2V Telemetry Attack</span>
                <div style="display:flex;flex-direction:column;gap:6px;">
                    <button class="btn" onclick="sendV2vAlert('genuine_brake')">Send Safe V2V Alert</button>
                    <button class="btn btn-red" onclick="sendV2vAlert('phantom_brake')">Inject Rogue Node Attack</button>
                    <div class="status-indicator">Active V2V Node: <span id="v2vNodeName" style="color:var(--accent);">None</span></div>
                </div>
            </div>
        </div>
    </div>

    <div class="metrics" id="metricsRow">
        <div class="metric"><div class="metric-label">Vehicle Speed</div><div class="metric-value" id="mSpeed">0.0 km/h</div></div>
        <div class="metric"><div class="metric-label" id="mDecelLabel">Deceleration</div><div class="metric-value" id="mDecel">0.00 m/s²</div></div>
        <div class="metric"><div class="metric-label">Target Distance</div><div class="metric-value" id="mDist">N/A</div></div>
        <div class="metric"><div class="metric-label">P(genuine) Confidence</div><div class="metric-value" id="mProb">0.000</div></div>
        <div class="metric"><div class="metric-label">Final Decision</div><div class="metric-value" id="mDecision">IDLE</div></div>
        <div class="metric"><div class="metric-label">Veto Invoked</div><div class="metric-value" id="mVeto">NO</div></div>
    </div>

    <div class="grid">
        <div class="card">
            <h3>System Telemetry</h3>
            <div class="chart-wrap"><canvas id="telChart"></canvas></div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:18px;">
            <div>
                <h3>P(genuine) Confidence</h3>
                <div class="p-bar-container"><div class="p-bar" id="pBar">0.000</div></div>
                <div class="p-bar-labels"><span>0.00 SUPPRESS</span><span>0.35 ALERT</span><span>0.60 GRAD</span><span>0.85 FULL</span><span>1.00</span></div>
            </div>
            <div>
                <h3>Domain Likelihood Ratios</h3>
                <div id="domainPanel"></div>
            </div>
            <div>
                <h3>Simulation Playback</h3>
                <div class="canvas-wrap"><canvas id="simCanvas"></canvas></div>
            </div>
        </div>
    </div>

    <div class="info-row">
        <div class="info-card">
            <h4>Co-Processor Latency</h4>
            <div class="val" id="latVal" style="color:var(--green);">101.5 µs</div>
            <div class="sub" id="latSub">STM32 compute + SSR relay switching (0.04% of brake chain)</div>
        </div>
        <div class="info-card">
            <h4>V2V Trust Status</h4>
            <div class="val" id="v2vVal" style="color:var(--accent);">No V2V broadcasts</div>
            <div class="sub" id="v2vSub">Fleet reputation score</div>
        </div>
    </div>

    <div class="card">
        <h3>Co-Processor Action Log</h3>
        <div class="terminal" id="logTerminal"></div>
    </div>
</div>

<script>
// Static results pre-loaded from python benchmark
const STATIC_DATA = {results_json};

// Physical Constants
const G = 9.81;
const WHEELBASE = 2.498;

// Config Scorer & Sensor Settings
const RADAR_MAX_RANGE = 50.0;
const RADAR_BEAM_WIDTH = 20 * Math.PI / 180;
const LIDAR_MAX_RANGE = 8.0;
const LIDAR_BEAM_ANGLES = [0.0, 12 * Math.PI / 180, -12 * Math.PI / 180];
const LIDAR_OBJ_RADIUS = 0.8;
const IMU_Z_SPIKE_THRESH = 2.5;
const PRIOR_P_GENUINE = 0.50;
const THRESHOLD_FULL_BRAKE = 0.85;
const THRESHOLD_GRADUATED_BRAKE = 0.60;
const THRESHOLD_ALERT_ONLY = 0.35;
const GRADUATED_FORCE_FRACTION = 0.50;

const BAYESIAN_WEIGHTS = {{
    "radar":        {{"confirm": 8.0,  "deny": 0.10}},
    "lidar":        {{"confirm": 6.0,  "deny": 0.15}},
    "inertial":     {{"confirm": 3.0,  "deny": 0.20}},
    "encoder":      {{"confirm": 2.0,  "deny": 0.30}},
    "gps_prior":    {{"confirm": 1.5,  "deny": 0.25}},
    "v2v":          {{"confirm": 4.0,  "deny": 0.35}},
    "camera_prior": {{"confirm": 1.2,  "deny": 0.60}},
}};

const GPS_BASE_LAT = 18.6812;
const GPS_BASE_LON = 73.8166;
const METERS_PER_DEG_LAT = 111000.0;
const GPS_ZONE_RADIUS_DEG = 0.00015;

const PHANTOM_DATABASE = {{
    "NH48_Dehu_Toll_Plaza": {{ "lat": 18.6814, "lon": 73.8168, "p_phantom": 0.85, "type": "toll_booth" }},
    "WGhats_Shadow_Band": {{ "lat": 18.6825, "lon": 73.8190, "p_phantom": 0.75, "type": "shadow" }},
    "Pune_Overpass_Bridge": {{ "lat": 18.6840, "lon": 73.8210, "p_phantom": 0.70, "type": "bridge" }}
}};

// Live Sim State
let simActive = true;
let isDriveMode = true;
let chart = null;
let animId = null;
let staticAnimId = null;
let simInterval = null;

function cancelAllAnimations() {{
    if (animId) {{
        cancelAnimationFrame(animId);
        animId = null;
    }}
    if (staticAnimId) {{
        cancelAnimationFrame(staticAnimId);
        staticAnimId = null;
    }}
}}

// Vehicle model variables
let ego = {{
    x: 0,
    y: 0,
    speed: 16.67, // m/s
    heading: 0,
    pitch: 0,
    roll: 0,
    yaw_rate: 0,
    steering_angle: 0,
    mu: 0.8,
    deceleration: 0
}};

let targetSpeed = 16.67; // default target speed

// Obstacle variables
let obstacle = null; // null if no obstacle

// Environmental/Context inputs
let ambientLux = 1000.0;
let vibrationZ = 0.05;
let aebTriggered = false;

// Braking performance metrics
let isBraking = false;
let brakeStartTime = 0.0;
let brakeStartSpeed = 0.0;
let brakeDistance = 0.0;
let hasCollided = false;
let collisionSpeed = 0.0;

// V2V reputations & active alerts
let v2vReputation = {{
    "Nexon_Fleet_012": 0.95,
    "Harrier_Fleet_004": 0.88,
    "Safari_Fleet_022": 0.92,
    "Unknown_Vehicle": 0.30,
    "Rogue_Node_X": 0.60
}};
let activeV2vMsg = null;
let v2vMsgTimer = 0;

// Rolling chart data (last 100 points, 2 seconds)
let liveChartData = {{
    labels: [],
    speed: [],
    prob: [],
    decel: [],
    mu: []
}};
let timeElapsed = 0.0;

// Render Sidebar Scenarios
const list = document.getElementById('scenarioList');
STATIC_DATA.forEach((s, i) => {{
    const el = document.createElement('div');
    el.className = 'scenario-item';
    el.textContent = s.name;
    el.onclick = () => selectStaticScenario(i, el);
    list.appendChild(el);
}});

function selectDriveMode() {{
    isDriveMode = true;
    simActive = true;
    cancelAllAnimations();
    
    document.querySelectorAll('.scenario-item').forEach(el => el.classList.remove('active'));
    document.getElementById('driveModeBtn').classList.add('active');
    
    document.getElementById('scenName').textContent = "Continuous Drive Mode";
    document.getElementById('scenDesc').textContent = "Drive the vehicle manually or trigger environment changes to observe the co-processor's threat scoring in real time.";
    document.getElementById('controlsPanel').style.display = "block";
    
    resetLiveSim();
    startLiveSimLoop();
}}

function selectStaticScenario(idx, element) {{
    isDriveMode = false;
    simActive = false;
    if (simInterval) clearInterval(simInterval);
    cancelAllAnimations();
    
    document.querySelectorAll('.scenario-item').forEach(el => el.classList.remove('active'));
    element.classList.add('active');
    
    document.getElementById('controlsPanel').style.display = "none";
    
    const scen = STATIC_DATA[idx];
    renderStaticScenario(scen);
}}

// ── SIMULATION PHYSICS ENGINE (JS PORT) ──────────────────────────
function resetLiveSim() {{
    ego = {{
        x: 0,
        y: 0,
        speed: 16.67,
        heading: 0,
        pitch: 0,
        roll: 0,
        yaw_rate: 0,
        steering_angle: 0,
        mu: 0.8,
        deceleration: 0
    }};
    targetSpeed = 16.67;
    obstacle = null;
    ambientLux = 1000.0;
    vibrationZ = 0.05;
    aebTriggered = false;
    activeV2vMsg = null;
    v2vMsgTimer = 0;
    timeElapsed = 0.0;
    
    isBraking = false;
    hasCollided = false;
    collisionSpeed = 0.0;
    hideStatusBanner();
    
    document.getElementById('ctrlSpeed').value = 60;
    document.getElementById('ctrlSpeedVal').textContent = "60";
    document.getElementById('ctrlWeather').value = "sunny";
    document.getElementById('ctrlSlope').value = "flat";
    document.getElementById('manualAebBtn').className = "btn btn-red";
    document.getElementById('manualAebBtn').textContent = "Trigger Factory AEB";
    document.getElementById('v2vNodeName').textContent = "None";
    document.getElementById('logTerminal').innerHTML = '<div class="log-line log-suppress">[t=0.000s] SIL Core Initialized. Drive Mode Active.</div>';
    
    liveChartData = {{ labels: [], speed: [], prob: [], decel: [], mu: [] }};
    initChart();
}}

function updateTargetSpeed(val) {{
    targetSpeed = val / 3.6; // convert km/h to m/s
    document.getElementById('ctrlSpeedVal').textContent = val;
}}

function spawnObstacle(type) {{
    let startX = 35.0;
    let speed = 0.0;
    if (type === 'pedestrian') {{
        startX = 25.0;
        speed = 1.0; // dynamic walk
    }} else if (type === 'vehicle') {{
        startX = 40.0;
        speed = 4.0; // driving at ~15km/h ahead
    }} else if (type === 'shadow' || type === 'toll_booth') {{
        startX = 30.0;
    }}
    
    obstacle = {{
        x: ego.x + startX,
        y: ego.y + (type === 'pedestrian' ? 1.0 : 0.0),
        vx: speed,
        vy: 0.0,
        type: type,
        is_physical: (type === 'pedestrian' || type === 'vehicle')
    }};
    
    // Automatically trigger AEB when obstacle spawned close
    aebTriggered = true;
    document.getElementById('manualAebBtn').className = "btn btn-red btn-green";
    document.getElementById('manualAebBtn').textContent = "AEB ACTIVE (Gate Open)";
    
    // GPS prior hotspot match
    if (type === 'toll_booth') {{
        ego.x = 22.2; // Match toll plaza location
    }}
    
    addLog(`Target injected: ${{type.toUpperCase()}} at distance ${{startX.toFixed(1)}}m. Factory AEB triggered.`);
}}

function triggerSpeedBreakerEvent() {{
    vibrationZ = 4.5; // Trigger instant Z-axis spike
    aebTriggered = true;
    document.getElementById('manualAebBtn').className = "btn btn-red btn-green";
    document.getElementById('manualAebBtn').textContent = "AEB ACTIVE (Gate Open)";
    addLog(`Speed breaker event registered. Z-axis acceleration spike.`);
    
    setTimeout(() => {{
        vibrationZ = 0.05;
    }}, 200); // 200ms duration
}}

function clearObstacles() {{
    obstacle = null;
    aebTriggered = false;
    hasCollided = false;
    collisionSpeed = 0.0;
    isBraking = false;
    document.getElementById('manualAebBtn').className = "btn btn-red";
    document.getElementById('manualAebBtn').textContent = "Trigger Factory AEB";
    hideStatusBanner();
    addLog("Obstacle registry cleared. AEB Gate closed. Collision states reset.");
}}

function triggerManualAeb() {{
    aebTriggered = !aebTriggered;
    const btn = document.getElementById('manualAebBtn');
    if (aebTriggered) {{
        btn.className = "btn btn-red btn-green";
        btn.textContent = "AEB ACTIVE (Gate Open)";
        addLog("Manual Factory AEB triggered.");
    }} else {{
        btn.className = "btn btn-red";
        btn.textContent = "Trigger Factory AEB";
        addLog("Manual Factory AEB deactivated.");
    }}
}}

function updateMu(val) {{
    ego.mu = parseFloat(val);
    document.getElementById('ctrlMuVal').textContent = parseFloat(val).toFixed(2);
    let col = 'var(--green)';
    if (ego.mu < 0.3) col = 'var(--red)';
    else if (ego.mu < 0.6) col = 'var(--orange)';
    document.getElementById('ctrlMuVal').style.color = col;
    addLog(`Tire Grip coefficient (μ) manual adjust: ${{ego.mu.toFixed(2)}}`);
}}

function setWeather(mode) {{
    let mu = 0.8;
    let name = "SUNNY & DRY";
    if (mode === 'sunny') {{ mu = 0.85; ambientLux = 1000.0; name = "SUNNY & DRY"; }}
    else if (mode === 'rainy') {{ mu = 0.45; ambientLux = 400.0; name = "WET & RAINY"; }}
    else if (mode === 'hydroplaning') {{ mu = 0.30; ambientLux = 200.0; name = "HEAVY RAIN & HYDROPLANING"; }}
    else if (mode === 'foggy') {{ mu = 0.60; ambientLux = 120.0; name = "HEAVY FOG"; }}
    else if (mode === 'snowy') {{ mu = 0.20; ambientLux = 300.0; name = "SNOWY & ICY"; }}
    else if (mode === 'black_ice') {{ mu = 0.10; ambientLux = 50.0; name = "BLACK ICE"; }}
    else if (mode === 'muddy') {{ mu = 0.35; ambientLux = 500.0; name = "MUDDY ROAD"; }}
    else if (mode === 'gravel') {{ mu = 0.55; ambientLux = 800.0; name = "LOOSE GRAVEL"; }}

    ego.mu = mu;
    document.getElementById('ctrlMu').value = mu;
    document.getElementById('ctrlMuVal').textContent = mu.toFixed(2);
    
    let col = 'var(--green)';
    if (mu < 0.3) col = 'var(--red)';
    else if (mu < 0.6) col = 'var(--orange)';
    document.getElementById('ctrlMuVal').style.color = col;
    
    addLog(`Weather updated to ${{name}}. Ambient Lux: ${{ambientLux}}. μ set to ${{mu.toFixed(2)}}`);
}}

function setSlope(grade) {{
    if (grade === 'flat') {{
        ego.pitch = 0.0;
        addLog("Road profile: FLAT (0%)");
    }} else if (grade === 'downhill') {{
        ego.pitch = -0.05; // -5% slope
        addLog("Road profile: DOWNHILL (-5% slope, gravity opposes deceleration)");
    }} else if (grade === 'uphill') {{
        ego.pitch = 0.05; // +5% slope
        addLog("Road profile: UPHILL (+5% slope, gravity assists deceleration)");
    }}
}}

function sendV2vAlert(type) {{
    let sender = type === 'genuine_brake' ? 'Harrier_Fleet_004' : 'Rogue_Node_X';
    activeV2vMsg = {{
        sender_id: sender,
        lat: 18.6812,
        lon: 73.8166,
        speed: type === 'genuine_brake' ? 0.0 : 15.0,
        decel: type === 'genuine_brake' ? 6.5 : 0.1,
        event_type: type,
        crc_valid: type === 'genuine_brake', // Rogue fails CRC
        timestamp_fresh: true
    }};
    v2vMsgTimer = 2.0; // Active for 2 seconds
    document.getElementById('v2vNodeName').textContent = sender;
    addLog(`V2V Broadcast received from [${{sender}}]: event_type=${{type}}`);
}}

function updateV2vDecay(dt) {{
    if (v2vMsgTimer > 0) {{
        v2vMsgTimer -= dt;
        if (v2vMsgTimer <= 0) {{
            activeV2vMsg = null;
            document.getElementById('v2vNodeName').textContent = "None";
        }}
    }}
}}

// ── JS SIMULATOR TIME-STEP STEPPING (50 Hz) ─────────────────────
function startLiveSimLoop() {{
    if (simInterval) clearInterval(simInterval);
    simInterval = setInterval(stepSim, 20); // 20ms = 50 Hz
    animateLiveCanvas();
}}

function stepSim() {{
    const dt = 0.020; // 20ms step
    timeElapsed += dt;

    // 1. V2V Timer Decay
    updateV2vDecay(dt);

    if (hasCollided) {{
        ego.speed = 0.0;
        ego.deceleration = 0.0;
        if (obstacle) {{
            obstacle.vx = 0.0;
            obstacle.vy = 0.0;
        }}
    }}

    // 2. Obstacle kinematics
    if (obstacle) {{
        obstacle.x += obstacle.vx * dt;
        obstacle.y += obstacle.vy * dt;
    }}

    // 3. Sensor evaluations against ego and obstacle
    let sensorInputs = evalSensors();

    // 4. Bayesian Threat Scorer Calculation
    let scorerResult = computeBayesianScore(sensorInputs);

    // 5. Vehicle Physics
    let maxBraking = ego.mu * G;
    let commandedDecel = scorerResult.commanded_force * maxBraking;
    
    // Autopilot cruise control (if not braking, drive towards targetSpeed)
    if (scorerResult.commanded_force === 0) {{
        let speedDiff = targetSpeed - ego.speed;
        if (speedDiff > 0.5) {{
            // Accelerate towards target speed
            ego.deceleration = -3.0; // Responsive acceleration
        }} else if (speedDiff < -0.5) {{
            // Coast down
            ego.deceleration = 1.5;
        }} else {{
            // Maintain speed
            ego.deceleration = 0.0;
        }}
    }} else {{
        // Apply Scorer commanded braking
        ego.deceleration = commandedDecel;
    }}

    // Friction cap (straight line, no lateral acceleration)
    let maxSafeDecel = ego.mu * G;
    let isFrictionLimited = false;
    if (ego.deceleration > maxSafeDecel) {{
        ego.deceleration = maxSafeDecel;
        isFrictionLimited = true;
    }}

    let gravityAlongSlope = G * Math.sin(ego.pitch);
    let effectiveDecel = ego.deceleration + gravityAlongSlope;
    
    if (!hasCollided) {{
        ego.speed = Math.max(0, ego.speed - effectiveDecel * dt);
        ego.x += ego.speed * dt; // Straight line progression
    }}

    // Track braking phase
    let isDecelActive = (scorerResult.commanded_force > 0);
    
    if (isDecelActive && ego.speed > 0.1 && !hasCollided) {{
        if (!isBraking) {{
            isBraking = true;
            brakeStartTime = timeElapsed;
            brakeStartSpeed = ego.speed;
            brakeDistance = 0.0;
        }}
        brakeDistance += ego.speed * dt;
    }}

    // Collision & Object Interaction check (prevent phasing through physical targets)
    if (obstacle && obstacle.is_physical && !hasCollided) {{
        let dx = obstacle.x - ego.x;
        let colDist = obstacle.type === 'pedestrian' ? 1.5 : 2.5;
        if (dx <= colDist && dx > -5.0) {{
            if (ego.speed > 0.1) {{
                let impactSpeedKmh = ego.speed * 3.6;
                let brakingDuration = isBraking ? (timeElapsed - brakeStartTime) : 0.0;
                
                hasCollided = true;
                collisionSpeed = impactSpeedKmh;
                ego.speed = 0.0; // Stop instantly due to impact
                ego.x = obstacle.x - colDist; // Lock position at collision boundary
                
                showStatusBanner(`⚠️ <strong>COLLISION DETECTED!</strong> Impact Speed: <strong>$${{impactSpeedKmh.toFixed(1)}} km/h</strong> (Braked for $${{brakingDuration.toFixed(2)}}s prior to impact).`, 'collision');
                addLog(`[COLLISION] Crashed into target at $${{impactSpeedKmh.toFixed(1)}} km/h. Braking duration: $${{brakingDuration.toFixed(2)}}s.`);
                isBraking = false;
            }} else {{
                ego.speed = 0.0;
                ego.x = obstacle.x - colDist;
            }}
        }}
    }}

    // Safe stop trigger
    if (isBraking && ego.speed <= 0.1 && !hasCollided) {{
        isBraking = false;
        let duration = timeElapsed - brakeStartTime;
        let startSpeedKmh = brakeStartSpeed * 3.6;
        
        showStatusBanner(`✅ <strong>SAFE STOP:</strong> Vehicle stopped successfully from <strong>$${{startSpeedKmh.toFixed(1)}} km/h</strong> in <strong>$${{duration.toFixed(2)}} seconds</strong> (Stopping Distance: <strong>$${{brakeDistance.toFixed(1)}} meters</strong>).`, 'safestop');
        addLog(`[SAFE STOP] AEB stopped vehicle safely from $${{startSpeedKmh.toFixed(1)}} km/h in $${{duration.toFixed(2)}} seconds over $${{brakeDistance.toFixed(1)}} meters. Avg Decel: $${{(brakeStartSpeed / Math.max(0.1, duration)).toFixed(2)}} m/s².`);
    }}

    // Output telemetry updates to metrics & chart
    updateDashboardUI(scorerResult, sensorInputs, isFrictionLimited, maxSafeDecel);
}}

function evalSensors() {{
    let inputs = {{
        radar_detected: false,
        radar_distance: 999.0,
        radar_velocity: 0.0,
        lidar_detected: [false, false, false],
        lidar_distances: [999.0, 999.0, 999.0],
        imu_ax: -ego.deceleration + G * Math.sin(ego.pitch),
        imu_az_vibration: vibrationZ,
        encoder_speed: Math.max(0, ego.speed + (Math.random() - 0.5) * 0.1),
        gps_phantom_prior: 0.0,
        camera_shadow_risk: 0.0,
        v2v_active: activeV2vMsg !== null,
        v2v_trust_weight: 0.0,
        v2v_event_type: null
    }};

    // Distance/Angle evaluation
    if (obstacle) {{
        let dx = obstacle.x - ego.x;
        let dy = obstacle.y - ego.y;
        let dist = Math.sqrt(dx*dx + dy*dy);
        
        let angleToObj = Math.atan2(dy, dx) - ego.heading;
        angleToObj = Math.atan2(Math.sin(angleToObj), Math.cos(angleToObj)); // normalize

        // Radar evaluation
        let inRadarBeam = Math.abs(angleToObj) <= (RADAR_BEAM_WIDTH / 2.0);
        if (inRadarBeam && dist <= RADAR_MAX_RANGE && obstacle.is_physical) {{
            inputs.radar_detected = true;
            inputs.radar_distance = dist + (Math.random() - 0.5) * 0.1;
            // closing speed
            let rel_vx = obstacle.vx - ego.speed * Math.cos(ego.heading);
            let rel_vy = obstacle.vy - ego.speed * Math.sin(ego.heading);
            let ux = dx / Math.max(dist, 1e-5);
            let uy = dy / Math.max(dist, 1e-5);
            inputs.radar_velocity = rel_vx * ux + rel_vy * uy;
        }}

        // LiDAR array evaluation (3 beams)
        if (obstacle.is_physical) {{
            for (let i = 0; i < 3; i++) {{
                let beamAngle = LIDAR_BEAM_ANGLES[i];
                let diffAngle = angleToObj - beamAngle;
                diffAngle = Math.atan2(Math.sin(diffAngle), Math.cos(diffAngle));
                
                let perpDist = dist * Math.sin(diffAngle);
                if (Math.abs(perpDist) <= LIDAR_OBJ_RADIUS) {{
                    let alongRay = dist * Math.cos(diffAngle);
                    if (alongRay > 0 && alongRay <= LIDAR_MAX_RANGE) {{
                        inputs.lidar_detected[i] = true;
                        inputs.lidar_distances[i] = alongRay + (Math.random() - 0.5) * 0.02;
                    }}
                }}
            }}
        }}
    }}

    // GPS Prior lookup (NH48 Toll Plaza lookup)
    let cosLat = Math.cos(GPS_BASE_LAT * Math.PI / 180);
    let lat = GPS_BASE_LAT + ego.y / METERS_PER_DEG_LAT;
    let lon = GPS_BASE_LON + ego.x / (METERS_PER_DEG_LAT * cosLat);
    
    for (let [name, info] of Object.entries(PHANTOM_DATABASE)) {{
        let dlat = lat - info.lat;
        let dlon = lon - info.lon;
        if (dlat*dlat + dlon*dlon < GPS_ZONE_RADIUS_DEG * GPS_ZONE_RADIUS_DEG) {{
            inputs.gps_phantom_prior = info.p_phantom;
            break;
        }}
    }}

    // Camera shadow classification
    if (ambientLux < 150.0) inputs.camera_shadow_risk = 0.8;
    else if (ambientLux < 500.0) inputs.camera_shadow_risk = 0.4;

    // V2V Processing Pipeline (with reputation decay)
    if (activeV2vMsg) {{
        let sender = activeV2vMsg.sender_id;
        let plausible = true;
        
        if (!activeV2vMsg.crc_valid || !activeV2vMsg.timestamp_fresh) {{
            plausible = false;
        }}
        
        if (activeV2vMsg.event_type === "genuine_brake") {{
            if (activeV2vMsg.decel < 3.0 && activeV2vMsg.speed > 1.0) {{
                plausible = false;
            }}
        }}

        // EMA update
        let alpha = 0.30;
        let oldRep = v2vReputation[sender] || 0.50;
        let observation = plausible ? 1.0 : 0.0;
        v2vReputation[sender] = alpha * observation + (1.0 - alpha) * oldRep;

        if (plausible) {{
            inputs.v2v_trust_weight = v2vReputation[sender];
            inputs.v2v_event_type = activeV2vMsg.event_type;
        }}
    }}

    return inputs;
}}

function computeBayesianScore(inputs) {{
    let result = {{
        p_genuine: 0.0,
        decision: "IDLE",
        commanded_force: 0.0,
        alert_state: "NONE",
        domain_lrs: {{}},
        veto_active: false
    }};

    if (!aebTriggered) return result;

    // Calculate per-domain LRs
    let lrs = {{
        radar: 1.0,
        lidar: 1.0,
        inertial: 1.0,
        encoder: 1.0,
        gps_prior: 1.0,
        v2v: 1.0,
        camera_prior: 1.0
    }};

    // Radar LR
    if (inputs.radar_detected) {{
        if (inputs.radar_velocity < -0.5 && inputs.radar_distance < 40.0) lrs.radar = BAYESIAN_WEIGHTS.radar.confirm;
        else if (inputs.radar_distance < 15.0) lrs.radar = BAYESIAN_WEIGHTS.radar.confirm * 0.7;
    }} else {{
        lrs.radar = BAYESIAN_WEIGHTS.radar.deny;
    }}

    // LiDAR LR
    let anyLidar = inputs.lidar_detected.some(v => v);
    if (inputs.radar_detected && inputs.radar_distance <= 8.0) {{
        lrs.lidar = anyLidar ? BAYESIAN_WEIGHTS.lidar.confirm : BAYESIAN_WEIGHTS.lidar.deny;
    }} else if (anyLidar) {{
        lrs.lidar = BAYESIAN_WEIGHTS.lidar.confirm * 0.8;
    }}

    // Inertial (Speed breaker trigger)
    if (inputs.imu_az_vibration > IMU_Z_SPIKE_THRESH) {{
        lrs.inertial = BAYESIAN_WEIGHTS.inertial.deny;
    }} else if (Math.abs(inputs.imu_ax) > 2.0) {{
        lrs.inertial = BAYESIAN_WEIGHTS.inertial.confirm * 0.8;
    }}

    // Encoder
    if (inputs.encoder_speed < 0.3) {{
        lrs.encoder = BAYESIAN_WEIGHTS.encoder.deny;
    }}

    // GPS Prior
    if (inputs.gps_phantom_prior > 0.6) lrs.gps_prior = BAYESIAN_WEIGHTS.gps_prior.deny;
    else if (inputs.gps_phantom_prior > 0.3) lrs.gps_prior = BAYESIAN_WEIGHTS.gps_prior.deny * 1.5;

    // V2V
    if (inputs.v2v_active && inputs.v2v_trust_weight >= 0.1) {{
        if (inputs.v2v_event_type === "genuine_brake") {{
            lrs.v2v = 1.0 + (BAYESIAN_WEIGHTS.v2v.confirm - 1.0) * inputs.v2v_trust_weight;
        }} else if (inputs.v2v_event_type === "phantom_brake") {{
            lrs.v2v = 1.0 - (1.0 - BAYESIAN_WEIGHTS.v2v.deny) * inputs.v2v_trust_weight;
        }}
    }}

    // Camera Prior
    if (inputs.camera_shadow_risk > 0.6) lrs.camera_prior = BAYESIAN_WEIGHTS.camera_prior.deny;
    else if (inputs.camera_shadow_risk > 0.2) lrs.camera_prior = BAYESIAN_WEIGHTS.camera_prior.deny * 1.3;

    // Iterative update
    let p = PRIOR_P_GENUINE;
    for (let lr of Object.values(lrs)) {{
        p = Math.max(1e-9, Math.min(1.0 - 1e-9, p));
        let odds = p / (1.0 - p);
        odds *= lr;
        p = odds / (1.0 + odds);
    }}

    // Hard-Veto rule
    let radarClear = !inputs.radar_detected;
    let lidarClear = !anyLidar;
    if (!(radarClear && lidarClear)) {{
        if (p < THRESHOLD_ALERT_ONLY) {{
            p = 1.0;
            result.veto_active = true;
        }}
    }}

    result.p_genuine = p;
    result.domain_lrs = lrs;

    // Decision boundaries
    if (p > THRESHOLD_FULL_BRAKE) {{
        result.decision = "FULL_BRAKE";
        result.commanded_force = 1.0;
        result.alert_state = "NONE";
    }} else if (p > THRESHOLD_GRADUATED_BRAKE) {{
        result.decision = "GRADUATED_BRAKE";
        result.commanded_force = GRADUATED_FORCE_FRACTION;
        result.alert_state = "AUDIBLE_WARNING";
    }} else if (p > THRESHOLD_ALERT_ONLY) {{
        result.decision = "ALERT_ONLY";
        result.commanded_force = 0.0;
        result.alert_state = "STRONG_HAPTIC_ALERT";
    }} else {{
        result.decision = "SUPPRESS_PHANTOM";
        result.commanded_force = 0.0;
        result.alert_state = "LOGGED_ONLY";
    }}

    return result;
}}

// ── REAL TIME DASHBOARD DRAW / UI UPDATES ────────────────────────
let lastLoggedDecision = "";
function updateDashboardUI(result, inputs, frictionLimited, maxSafeDecel) {{
    // Update Metrics
    document.getElementById('mSpeed').textContent = (ego.speed * 3.6).toFixed(1) + " km/h";
    const decelMetric = document.getElementById('mDecel');
    const decelLabel = document.getElementById('mDecelLabel');
    if (ego.deceleration < 0) {{
        decelLabel.textContent = "Acceleration";
        decelMetric.textContent = Math.abs(ego.deceleration).toFixed(2) + " m/s²";
    }} else {{
        decelLabel.textContent = "Deceleration";
        decelMetric.textContent = ego.deceleration.toFixed(2) + " m/s²";
    }}
    
    let distText = "N/A";
    if (obstacle) {{
        let dx = obstacle.x - ego.x;
        let dy = obstacle.y - ego.y;
        distText = Math.sqrt(dx*dx + dy*dy).toFixed(1) + " m";
    }}
    document.getElementById('mDist').textContent = distText;
    
    document.getElementById('mProb').textContent = result.p_genuine.toFixed(3);
    document.getElementById('mProb').style.color = result.p_genuine > 0.85 ? 'var(--red)' : result.p_genuine > 0.6 ? 'var(--orange)' : 'var(--green)';
    
    document.getElementById('mDecision').textContent = result.decision;
    document.getElementById('mDecision').style.color = result.decision.includes('SUPPRESS') ? 'var(--green)' : result.decision.includes('BRAKE') ? 'var(--red)' : 'var(--orange)';
    
    document.getElementById('mVeto').textContent = result.veto_active ? "YES" : "NO";
    document.getElementById('mVeto').style.color = result.veto_active ? "var(--purple)" : "var(--text-faint)";

    // Update P(genuine) confidence bar
    const pBar = document.getElementById('pBar');
    const pVal = result.p_genuine;
    pBar.style.width = (pVal * 100) + '%';
    pBar.textContent = pVal.toFixed(3);
    pBar.style.background = pVal > 0.85 ? 'linear-gradient(90deg,#DC2626,#EF4444)' : pVal > 0.6 ? 'linear-gradient(90deg,#D97706,#FBBF24)' : pVal > 0.35 ? 'linear-gradient(90deg,#2563EB,#60A5FA)' : 'linear-gradient(90deg,#059669,#34D399)';

    // Update V2V Info panel
    if (activeV2vMsg) {{
        let sender = activeV2vMsg.sender_id;
        let rep = v2vReputation[sender] || 0.0;
        document.getElementById('v2vVal').textContent = `Trust: ${{(inputs.v2v_trust_weight).toFixed(2)}} | Rep: ${{rep.toFixed(2)}}`;
        document.getElementById('v2vSub').textContent = `Sender ID: ${{sender}} | Msg Freshness: Fresh`;
    }} else {{
        document.getElementById('v2vVal').textContent = "No V2V broadcasts";
        document.getElementById('v2vSub').textContent = "No fleet alerts in this area";
    }}

    // Update Scorer domain panel
    const dp = document.getElementById('domainPanel');
    dp.innerHTML = '';
    if (aebTriggered) {{
        const maxLR = 10;
        Object.entries(result.domain_lrs).forEach(([name, lr]) => {{
            const row = document.createElement('div');
            row.className = 'domain-row';
            const pct = Math.min(lr / maxLR, 1.0) * 100;
            const col = lr > 1.0 ? 'var(--red)' : lr < 0.5 ? 'var(--green)' : 'var(--orange)';
            row.innerHTML = `<span class="domain-name">${{name.replace('_',' ')}}</span><div class="domain-bar-bg"><div class="domain-bar" style="width:${{pct}}%;background:${{col}}"></div></div><span class="domain-val" style="color:${{col}}">${{lr.toFixed(2)}}</span>`;
            dp.appendChild(row);
        }});
    }} else {{
        dp.innerHTML = '<div style="color:var(--text-faint);text-align:center;padding:20px;font-size:0.82rem;">AEB not triggered — scorer idle</div>';
    }}

    // Friction limit audit warnings
    if (frictionLimited) {{
        addLog(`[WARNING] Friction Circle Cap Active. Max safe decel clamped to ${{maxSafeDecel.toFixed(2)}} m/s² due to lateral forces.`);
    }}

    // Live terminal output on decision state changes
    if (aebTriggered && result.decision !== lastLoggedDecision) {{
        const term = document.getElementById('logTerminal');
        const line = document.createElement('div');
        let cls = 'log-suppress';
        if (result.decision.includes('BRAKE')) cls = 'log-brake';
        else if (result.decision === 'ALERT_ONLY') cls = 'log-alert';
        if (result.veto_active) cls = 'log-veto';
        
        const vetoTag = result.veto_active ? ' <strong>[VETO OVERRIDE]</strong>' : '';
        line.className = 'log-line ' + cls;
        line.innerHTML = `[t=${{timeElapsed.toFixed(3)}}s] AEB Gate | P=${{result.p_genuine.toFixed(4)}} → <strong>${{result.decision}}</strong> (Force: ${{(result.commanded_force*100).toFixed(0)}}%) Alert: ${{result.alert_state}}${{vetoTag}}`;
        term.appendChild(line);
        term.scrollTop = term.scrollHeight;
        lastLoggedDecision = result.decision;
    }} else if (!aebTriggered) {{
        lastLoggedDecision = "";
    }}

    // Update rolling Chart data
    liveChartData.labels.push(timeElapsed.toFixed(1));
    liveChartData.speed.push((ego.speed * 3.6).toFixed(1));
    liveChartData.prob.push(result.p_genuine);
    liveChartData.decel.push(ego.deceleration.toFixed(2));
    liveChartData.mu.push(ego.mu);

    if (liveChartData.labels.length > 100) {{
        liveChartData.labels.shift();
        liveChartData.speed.shift();
        liveChartData.prob.shift();
        liveChartData.decel.shift();
        liveChartData.mu.shift();
    }}

    chart.data.labels = liveChartData.labels;
    chart.data.datasets[0].data = liveChartData.speed;
    chart.data.datasets[1].data = liveChartData.prob;
    chart.data.datasets[2].data = liveChartData.decel;
    chart.data.datasets[3].data = liveChartData.mu;
    chart.update('none'); // silent update
}}

function showStatusBanner(text, type) {{
    const banner = document.getElementById('statusBanner');
    const textEl = document.getElementById('statusBannerText');
    if (!banner || !textEl) return;
    
    textEl.innerHTML = text;
    banner.style.display = 'flex';
    
    if (type === 'collision') {{
        banner.style.background = 'rgba(248, 113, 113, 0.12)';
        banner.style.borderColor = 'rgba(248, 113, 113, 0.4)';
        banner.style.color = '#F87171';
        banner.style.animation = 'pulse-red-border 1.5s infinite alternate';
    }} else if (type === 'safestop') {{
        banner.style.background = 'rgba(52, 211, 153, 0.12)';
        banner.style.borderColor = 'rgba(52, 211, 153, 0.4)';
        banner.style.color = '#34D399';
        banner.style.animation = 'pulse-green-border 1.5s infinite alternate';
    }}
}}

function hideStatusBanner() {{
    const banner = document.getElementById('statusBanner');
    if (banner) {{
        banner.style.display = 'none';
        banner.style.animation = 'none';
    }}
}}

function addLog(text) {{
    const term = document.getElementById('logTerminal');
    const line = document.createElement('div');
    line.className = 'log-line log-suppress';
    line.style.color = '#A78BFA';
    line.innerHTML = `[t=${{timeElapsed.toFixed(3)}}s] System Audit: ${{text}}`;
    term.appendChild(line);
    term.scrollTop = term.scrollHeight;
}}

// ── DYNAMIC CHART.JS INITIALIZATION ────────────────────────────
function initChart() {{
    if (chart) chart.destroy();
    const ctx = document.getElementById('telChart').getContext('2d');
    chart = new Chart(ctx, {{
        type: 'line',
        data: {{
            labels: liveChartData.labels,
            datasets: [
                {{ label: 'Speed (km/h)', data: liveChartData.speed, borderColor: '#5B8DEF', borderWidth: 2, fill: false, yAxisID: 'y', pointRadius: 0 }},
                {{ label: 'P(genuine)', data: liveChartData.prob, borderColor: '#A78BFA', borderWidth: 2.5, fill: false, yAxisID: 'y1', pointRadius: 0 }},
                {{ label: 'Decel (m/s²)', data: liveChartData.decel, borderColor: '#F87171', borderWidth: 1.5, borderDash: [4,4], fill: false, yAxisID: 'y', pointRadius: 0 }},
                {{ label: 'μ (friction)', data: liveChartData.mu, borderColor: '#FBBF24', borderWidth: 1.5, borderDash: [8,4], fill: false, yAxisID: 'y1', pointRadius: 0 }}
            ]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            interaction: {{ mode: 'index', intersect: false }},
            scales: {{
                y: {{ display: true, position: 'left', grid: {{ color: 'rgba(255,255,255,0.04)' }}, ticks: {{ color: '#8892A8', font: {{ family: "'JetBrains Mono'" }} }} }},
                y1: {{ display: true, position: 'right', min: 0, max: 1.05, grid: {{ drawOnChartArea: false }}, ticks: {{ color: '#8892A8', font: {{ family: "'JetBrains Mono'" }} }} }},
                x: {{ ticks: {{ color: '#5A6478', maxTicksLimit: 10, font: {{ family: "'JetBrains Mono'" }} }}, grid: {{ color: 'rgba(255,255,255,0.03)' }} }}
            }},
            plugins: {{ legend: {{ labels: {{ color: '#E2E8F0', font: {{ family: "'Inter'" }} }} }} }}
        }}
    }});
}}

// ── CANVAS LIVE RENDERING LOOP (requestAnimationFrame) ──────────
function animateLiveCanvas() {{
    const canvas = document.getElementById('simCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let offset = 0;

    function renderFrame() {{
        if (!simActive) return;
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = canvas.parentElement.clientHeight;
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        // Endless scrolling road markings
        offset = (offset - ego.speed * 1.5) % 40;
        ctx.strokeStyle = 'rgba(255,255,255,0.08)';
        ctx.lineWidth = 2;
        ctx.setLineDash([12, 12]);
        ctx.beginPath();
        ctx.moveTo(offset, canvas.height / 2);
        ctx.lineTo(canvas.width, canvas.height / 2);
        ctx.stroke();
        ctx.setLineDash([]);

        // Render sensor cones
        let carX = 55, carY = canvas.height / 2;
        if (aebTriggered) {{
            // Radar 20° cone (translucent purple)
            ctx.fillStyle = 'rgba(167,139,250,0.06)';
            ctx.beginPath();
            ctx.moveTo(carX + 22, carY);
            ctx.lineTo(canvas.width, carY - Math.tan(RADAR_BEAM_WIDTH/2) * (canvas.width - carX));
            ctx.lineTo(canvas.width, carY + Math.tan(RADAR_BEAM_WIDTH/2) * (canvas.width - carX));
            ctx.closePath();
            ctx.fill();

            // LiDAR 3 Rays (0° and ±12° lines)
            LIDAR_BEAM_ANGLES.forEach(beamAngle => {{
                ctx.strokeStyle = 'rgba(52, 211, 153, 0.25)';
                ctx.beginPath();
                ctx.moveTo(carX + 22, carY);
                let rayLen = LIDAR_MAX_RANGE * 3.5;
                ctx.lineTo(carX + 22 + Math.cos(beamAngle) * rayLen, carY + Math.sin(beamAngle) * rayLen);
                ctx.stroke();
            }});
        }}

        // Draw Ego Vehicle Chassis (always straight)
        ctx.fillStyle = '#5B8DEF';
        ctx.beginPath();
        if (ctx.roundRect) {{
            ctx.roundRect(carX - 22, carY - 11, 44, 22, 4);
        }} else {{
            ctx.rect(carX - 22, carY - 11, 44, 22);
        }}
        ctx.fill();
        ctx.fillStyle = '#1E3A8A';
        ctx.fillRect(carX - 8, carY - 8, 18, 16);

        // Draw target obstacle if present
        if (obstacle) {{
            let dx = obstacle.x - ego.x;
            let dy = obstacle.y - ego.y;
            let obsX = carX + 22 + dx * 3.5; // Scale distance for display
            let obsY = carY + dy * 3.5;
            
            if (obsX > carX + 22 && obsX < canvas.width + 50) {{
                if (obstacle.type === 'pedestrian') {{
                    ctx.fillStyle = '#EF4444';
                    ctx.beginPath();
                    ctx.arc(obsX, obsY, 6, 0, 2*Math.PI);
                    ctx.fill();
                }} else if (obstacle.type === 'vehicle') {{
                    ctx.fillStyle = '#A8A29E';
                    ctx.beginPath();
                    if (ctx.roundRect) {{
                        ctx.roundRect(obsX - 14, obsY - 9, 28, 18, 3);
                    }} else {{
                        ctx.rect(obsX - 14, obsY - 9, 28, 18);
                    }}
                    ctx.fill();
                    // Brake lights if decel
                    ctx.fillStyle = '#EF4444';
                    ctx.fillRect(obsX - 14, obsY - 8, 2, 3);
                    ctx.fillRect(obsX - 14, obsY + 5, 2, 3);
                }} else if (obstacle.type === 'shadow') {{
                    ctx.fillStyle = 'rgba(100,100,100,0.35)';
                    ctx.fillRect(obsX - 12, 0, 24, canvas.height);
                }} else if (obstacle.type === 'toll_booth') {{
                    ctx.fillStyle = 'rgba(200,150,50,0.2)';
                    ctx.fillRect(obsX - 20, 0, 40, canvas.height);
                    ctx.strokeStyle = '#FBBF24';
                    ctx.lineWidth = 2;
                    ctx.strokeRect(obsX - 20, 0, 40, canvas.height);
                }}
            }}
        }}

        // Canvas HUD Info overlay
        ctx.fillStyle = 'rgba(255,255,255,0.7)';
        ctx.font = 'bold 9px "JetBrains Mono"';
        ctx.fillText(`GPS Lat: ${{(GPS_BASE_LAT + ego.y/111000).toFixed(6)}} | Lon: ${{(GPS_BASE_LON + ego.x/111000).toFixed(6)}}`, 8, canvas.height - 10);

        animId = requestAnimationFrame(renderFrame);
    }}
    renderFrame();
}}

// ── STATIC PLAYBACK ENGINE (BACKWARDS COMPATIBLE) ───────────────
let staticFrame = 0;

function renderStaticScenario(scen) {{
    const d = scen.data;
    document.getElementById('scenName').textContent = scen.name;
    document.getElementById('scenDesc').textContent = scen.description;

    const speeds = d.map(s => s.vehicle_speed_kmh);
    const decels = d.map(s => s.vehicle_decel);
    const probs = d.map(s => s.p_genuine);
    const dists = d.filter(s => s.radar_distance).map(s => s.radar_distance);

    document.getElementById('mSpeed').textContent = Math.max(...speeds).toFixed(1) + ' km/h';
    document.getElementById('mDecel').textContent = Math.max(...decels).toFixed(2) + ' m/s²';
    document.getElementById('mDist').textContent = dists.length ? Math.min(...dists).toFixed(1) + ' m' : 'N/A';

    const pMax = Math.max(...probs);
    const mProbEl = document.getElementById('mProb');
    mProbEl.textContent = pMax.toFixed(3);
    mProbEl.style.color = pMax > 0.85 ? 'var(--red)' : pMax > 0.6 ? 'var(--orange)' : 'var(--green)';

    const last = d[d.length - 1];
    const mDecEl = document.getElementById('mDecision');
    mDecEl.textContent = last.decision;
    mDecEl.style.color = last.decision.includes('SUPPRESS') ? 'var(--green)' : last.decision.includes('BRAKE') ? 'var(--red)' : 'var(--orange)';

    const anyVeto = d.some(s => s.veto_active);
    const mVetoEl = document.getElementById('mVeto');
    mVetoEl.textContent = anyVeto ? 'YES' : 'NO';
    mVetoEl.style.color = anyVeto ? 'var(--purple)' : 'var(--text-faint)';

    document.getElementById('latVal').textContent = last.total_guardian_latency_us.toFixed(1) + ' µs';
    document.getElementById('latSub').textContent = `Compute: ${{last.compute_latency_us.toFixed(1)}} µs | Relay: ${{last.relay_latency_us.toFixed(1)}} µs | % of brake chain: ~0.04%`;

    const v2vStep = d.find(s => s.v2v_event);
    if (v2vStep) {{
        document.getElementById('v2vVal').textContent = `Trust: ${{v2vStep.v2v_trust.toFixed(3)}} | Rep: ${{v2vStep.v2v_sender_rep.toFixed(3)}}`;
        document.getElementById('v2vSub').textContent = `Status: ${{v2vStep.v2v_status}} | Event: ${{v2vStep.v2v_event}}`;
    }} else {{
        document.getElementById('v2vVal').textContent = 'No V2V broadcasts';
        document.getElementById('v2vSub').textContent = 'No fleet alerts in this scenario';
    }}

    const lastTriggered = [...d].reverse().find(s => s.aeb_triggered) || last;
    const pBar = document.getElementById('pBar');
    const pVal = lastTriggered.p_genuine;
    pBar.style.width = (pVal * 100) + '%';
    pBar.textContent = pVal.toFixed(3);
    pBar.style.background = pVal > 0.85 ? 'linear-gradient(90deg,#DC2626,#EF4444)' : pVal > 0.6 ? 'linear-gradient(90deg,#D97706,#FBBF24)' : pVal > 0.35 ? 'linear-gradient(90deg,#2563EB,#60A5FA)' : 'linear-gradient(90deg,#059669,#34D399)';

    const dp = document.getElementById('domainPanel');
    dp.innerHTML = '';
    if (lastTriggered.domain_lrs && Object.keys(lastTriggered.domain_lrs).length) {{
        const maxLR = 10;
        Object.entries(lastTriggered.domain_lrs).forEach(([name, lr]) => {{
            const row = document.createElement('div');
            row.className = 'domain-row';
            const pct = Math.min(lr / maxLR, 1.0) * 100;
            const col = lr > 1.0 ? 'var(--red)' : lr < 0.5 ? 'var(--green)' : 'var(--orange)';
            row.innerHTML = `<span class="domain-name">${{name.replace('_',' ')}}</span><div class="domain-bar-bg"><div class="domain-bar" style="width:${{pct}}%;background:${{col}}"></div></div><span class="domain-val" style="color:${{col}}">${{lr.toFixed(2)}}</span>`;
            dp.appendChild(row);
        }});
    }} else {{
        dp.innerHTML = '<div style="color:var(--text-faint);text-align:center;padding:20px;font-size:0.82rem;">AEB not triggered — scorer idle</div>';
    }}

    // Static Chart Update
    if (chart) chart.destroy();
    const times = d.map(s => s.time);
    const ctx = document.getElementById('telChart').getContext('2d');
    chart = new Chart(ctx, {{
        type: 'line',
        data: {{
            labels: times,
            datasets: [
                {{ label: 'Speed (km/h)', data: speeds, borderColor: '#5B8DEF', borderWidth: 2, fill: false, yAxisID: 'y', pointRadius: 0 }},
                {{ label: 'P(genuine)', data: probs, borderColor: '#A78BFA', borderWidth: 2.5, fill: false, yAxisID: 'y1', pointRadius: 0 }},
                {{ label: 'Decel (m/s²)', data: decels, borderColor: '#F87171', borderWidth: 1.5, borderDash: [4,4], fill: false, yAxisID: 'y', pointRadius: 0 }},
                {{ label: 'μ (friction)', data: d.map(s => s.current_mu), borderColor: '#FBBF24', borderWidth: 1.5, borderDash: [8,4], fill: false, yAxisID: 'y1', pointRadius: 0 }}
            ]
        }},
        options: {{
            responsive: true,
            maintainAspectRatio: false,
            interaction: {{ mode: 'index', intersect: false }},
            scales: {{
                y: {{ display: true, position: 'left', grid: {{ color: 'rgba(255,255,255,0.04)' }}, ticks: {{ color: '#8892A8', font: {{ family: "'JetBrains Mono'" }} }} }},
                y1: {{ display: true, position: 'right', min: 0, max: 1.05, grid: {{ drawOnChartArea: false }}, ticks: {{ color: '#8892A8', font: {{ family: "'JetBrains Mono'" }} }} }},
                x: {{ ticks: {{ color: '#5A6478', maxTicksLimit: 20, font: {{ family: "'JetBrains Mono'" }} }}, grid: {{ color: 'rgba(255,255,255,0.03)' }} }}
            }},
            plugins: {{ legend: {{ labels: {{ color: '#E2E8F0', font: {{ family: "'Inter'" }} }} }} }}
        }}
    }});

    // Log terminal static write
    const term = document.getElementById('logTerminal');
    term.innerHTML = '';
    d.forEach(s => {{
        if (!s.aeb_triggered) return;
        const line = document.createElement('div');
        line.className = 'log-line';
        let cls = 'log-suppress';
        if (s.decision.includes('BRAKE')) cls = 'log-brake';
        else if (s.decision === 'ALERT_ONLY') cls = 'log-alert';
        if (s.veto_active) cls = 'log-veto';
        const vetoTag = s.veto_active ? ' <strong>[VETO OVERRIDE]</strong>' : '';
        line.className = 'log-line ' + cls;
        line.innerHTML = `[t=${{s.time.toFixed(3)}}s] AEB Gate | P=${{s.p_genuine.toFixed(4)}} → <strong>${{s.decision}}</strong> (Force: ${{(s.commanded_force*100).toFixed(0)}}%) Alert: ${{s.alert_state}}${{vetoTag}}`;
        term.appendChild(line);
    }});
    term.scrollTop = term.scrollHeight;

    // Static Canvas Loop
    if (staticAnimId) cancelAnimationFrame(staticAnimId);
    staticFrame = 0;
    const canvas = document.getElementById('simCanvas');
    const sctx = canvas.getContext('2d');
    
    function drawStatic() {{
        if (isDriveMode) return;
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = canvas.parentElement.clientHeight;
        sctx.clearRect(0, 0, canvas.width, canvas.height);
        
        const step = d[Math.min(staticFrame, d.length - 1)];

        // Road
        sctx.strokeStyle = 'rgba(255,255,255,0.08)';
        sctx.setLineDash([12, 12]);
        sctx.lineWidth = 2;
        sctx.beginPath();
        sctx.moveTo(0, canvas.height / 2);
        sctx.lineTo(canvas.width, canvas.height / 2);
        sctx.stroke();
        sctx.setLineDash([]);

        // Vehicle
        const carX = 55, carY = canvas.height / 2;
        sctx.fillStyle = '#5B8DEF';
        sctx.beginPath();
        if (sctx.roundRect) {{
            sctx.roundRect(carX - 22, carY - 11, 44, 22, 4);
        }} else {{
            sctx.rect(carX - 22, carY - 11, 44, 22);
        }}
        sctx.fill();
        sctx.fillStyle = '#1E3A8A';
        sctx.fillRect(carX - 8, carY - 8, 18, 16);

        // Radar beam
        if (step.aeb_triggered) {{
            sctx.fillStyle = 'rgba(167,139,250,0.08)';
            sctx.beginPath();
            sctx.moveTo(carX + 22, carY);
            sctx.lineTo(canvas.width, carY - 35);
            sctx.lineTo(canvas.width, carY + 35);
            sctx.closePath();
            sctx.fill();
        }}

        // Obstacle
        let obsX = canvas.width - 60;
        if (step.radar_distance) obsX = Math.min(carX + 22 + step.radar_distance * 3.5, canvas.width - 20);

        if (scen.name.includes('Speed Breaker')) {{
            sctx.fillStyle = '#FBBF24';
            for (let i = -15; i <= 15; i += 6) sctx.fillRect(obsX - 3, carY + i, 6, 4);
        }} else if (scen.name.includes('Shadow') || scen.name.includes('Weather')) {{
            sctx.fillStyle = 'rgba(100,100,100,0.4)';
            sctx.fillRect(obsX - 25, 0, 50, canvas.height);
        }} else if (scen.name.includes('Toll')) {{
            sctx.fillStyle = 'rgba(200,150,50,0.3)';
            sctx.fillRect(obsX - 30, 0, 60, canvas.height);
            sctx.strokeStyle = '#FBBF24';
            sctx.lineWidth = 2;
            sctx.strokeRect(obsX - 30, 0, 60, canvas.height);
        }} else {{
            sctx.fillStyle = step.decision.includes('BRAKE') ? '#EF4444' : '#64748B';
            sctx.beginPath();
            if (sctx.roundRect) {{
                sctx.roundRect(obsX - 14, carY - 9, 28, 18, 3);
            }} else {{
                sctx.rect(obsX - 14, carY - 9, 28, 18);
            }}
            sctx.fill();
        }}

        sctx.fillStyle = '#fff';
        sctx.font = 'bold 10px "JetBrains Mono"';
        sctx.fillText(`${{step.vehicle_speed_kmh.toFixed(0)}} km/h | μ=${{step.current_mu.toFixed(2)}} | P=${{step.p_genuine.toFixed(2)}} | ${{step.decision}}`, 8, 14);

        staticFrame = (staticFrame + 1) % d.length;
        staticAnimId = requestAnimationFrame(drawStatic);
    }}
    drawStatic();
}}

// Initialize live drive mode on page load
selectDriveMode();
</script>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Dashboard written to: {output_path}")
