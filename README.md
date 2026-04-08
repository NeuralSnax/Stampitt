# CrowdSafe Engine

**Crowd risk analysis system** — monitors crowd density in real-time, predicts incidents, and provides actionable safety recommendations.

## Live Demo

**GitHub Pages:** `https://<username>.github.io/<repo>/`

Open `index.html` directly in any browser — no server, no dependencies, no installation needed.

## Features

### Monitor Tab
- **Live simulation** — animated canvas rendering of crowd density (cycles through SAFE → COMFORTABLE → CAUTION → WARNING → CRITICAL → RECOVER)
- **Real-time video feed** — rendered with HUD overlay (zone, count, density, threat level)
- **Risk ring** — circular gauge showing current risk score 0-100
- **Density trend chart** — last 120 data points with color-coded threshold lines
- **Alert log** — auto-triggered warnings when density crosses thresholds

### Analysis Tab
- **Session summary** — average, max, std deviation, phase breakdown bar
- **Key output insights** — crowd flow rate, congestion level, time to clear, peak forecast, safety index, zone capacity, pressure index
- **Risk trend analysis** — rising/falling/stable, rate of change, trajectory, momentum
- **Threshold analysis** — distance to each danger level, capacity utilization, margin status
- **30-second forecast** — linear regression prediction with historical + forecast chart
- **Incident probability** — weighted score from density, velocity, trend, and alert history
- **Safety recommendations** — context-aware action items based on current threat level

## How It Works

### Simulation Engine
The threat cycle runs entirely in browser JavaScript:

| Phase | Density (ppl/m2) | Status |
|-------|-------------------|--------|
| SAFE | 0.5 – 1.5 | NOMINAL |
| COMFORTABLE | 1.5 – 3.5 | LOW |
| CAUTION | 3.5 – 4.5 | GUARDED |
| WARNING | 4.5 – 6.5 | ELEVATED |
| CRITICAL | 6.5 – 8.0 | EXTREME |
| RECOVER | 8.0 → 0.5 | → NOMINAL |

### Key Formulas
- **Risk Score** = `(density / 8.0) * 100`
- **Crowd Count** = `density * area_sqm`
- **Incident Probability** = `density × 0.3 + velocity × 0.2 + trend × 0.2 + alerts × 0.3`
- **Safety Index** = `100 - risk_score`

### Threshold Levels
| Level | Density | Color |
|-------|---------|-------|
| SAFE | < 2/m2 | Green |
| CAUTION | 4-5/m2 | Yellow |
| WARNING | 5-7/m2 | Orange |
| CRITICAL | ≥ 7/m2 | Red |

## Customization

Edit `index.html` to change:
- **`areaSqm`** (default: 500) — virtual zone area in square meters
- **`zoneName`** (default: ZONE-ALPHA) — monitoring zone identifier
- **`TOTAL_DURATION`** (default: 300 frames) — full threat cycle length

## For Real Camera Support

The full version with YOLO person detection requires the Python backend:

```bash
cd crowdsafe
pip install -r requirements.txt
python main.py   # option 7 = CCTV monitoring
```

This requires:
- Python 3.8+
- OpenCV (`opencv-python`)
- Ultralytics YOLO (`yolov8n.pt` model)
- Webcam or RTSP/CCTV stream

## Architecture

```
CrowdSafe Engine v3.0 (Browser)
├── Monitor Tab
│   ├── Canvas video simulation
│   ├── Risk ring gauge
│   ├── Density trend chart
│   └── Alert log
└── Analysis Tab
    ├── Session summary + phase bar
    ├── Key output insights (9 metrics)
    ├── Trend analysis
    ├── Threshold analysis
    ├── 30s forecast + chart
    ├── Incident probability
    ├── Recommendations
    └── Critical events log
```

## License

MIT
