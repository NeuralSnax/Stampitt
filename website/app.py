"""
CrowdSafe Engine - FastAPI Backend
Serves simulation data and real camera detection via streaming endpoints.
"""

import cv2
import math
import time
import asyncio
import numpy as np
from datetime import datetime
from collections import deque
from dataclasses import dataclass, field, asdict
from typing import Optional

from fastapi import FastAPI, Query
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from ultralytics import YOLO

app = FastAPI(title="CrowdSafe Engine", version="3.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


class SimulationState:
    def __init__(self):
        self.frame_idx = 0
        self.count = 0
        self.density = 0.0
        self.status = "SAFE"
        self.threat_level = "NOMINAL"
        self.phase = "SAFE"
        self.boxes: list = []
        self.risk_score = 0
        self.peak_density = 0.0
        self.total_detected = 0
        self.frames = 0
        self.runtime = "00:00:00"
        self.alerts: list = []
        self.density_log: list = []
        self.density_history: list = []
        self.start_time = time.time()
        self.area_sqm = 500.0
        self.zone_name = "ZONE-ALPHA"
        self.event_name = "OPERATION CROWDSAFE"
        self.running = False
        self.source_type = "simulation"
        self.alert_history: list = []
        self.last_alert_time = 0.0
        self.detector: Optional["YOLO"] = None
        self.current_density = 0.0

    def to_dict(self):
        return {
            "frame_idx": self.frame_idx,
            "count": self.count,
            "density": self.density,
            "status": self.status,
            "threat_level": self.threat_level,
            "phase": self.phase,
            "risk_score": self.risk_score,
            "peak_density": self.peak_density,
            "total_detected": self.total_detected,
            "frames": self.frames,
            "runtime": self.runtime,
            "alerts": self.alerts,
            "density_log": self.density_log,
            "density_history": self.density_history,
            "start_time": self.start_time,
            "area_sqm": self.area_sqm,
            "zone_name": self.zone_name,
            "event_name": self.event_name,
            "running": self.running,
            "source_type": self.source_type,
        }


sim = SimulationState()

STATUS_THRESHOLDS = {
    "SAFE": (0, 2),
    "COMFORTABLE": (2, 4),
    "CAUTION": (4, 5),
    "WARNING": (5, 7),
    "CRITICAL": (7, float("inf")),
}

THREAT_MAP = {
    "NOMINAL": "NOMINAL",
    "LOW": "LOW",
    "COMFORTABLE": "LOW",
    "CAUTION": "GUARDED",
    "WARNING": "ELEVATED",
    "CRITICAL": "EXTREME",
}

STATUS_COLORS = {
    "SAFE": "#00ff64",
    "COMFORTABLE": "#00ff64",
    "CAUTION": "#ffdc00",
    "WARNING": "#ff8c00",
    "CRITICAL": "#ff0040",
}

THREAT_COLORS = {
    "NOMINAL": "#00ff64",
    "LOW": "#00ff64",
    "GUARDED": "#ffdc00",
    "ELEVATED": "#ff8c00",
    "EXTREME": "#ff0040",
}


def get_status(density: float) -> str:
    for s, (lo, hi) in STATUS_THRESHOLDS.items():
        if lo <= density < hi:
            return s
    return "CRITICAL"


def get_threat(density: float) -> str:
    return THREAT_MAP.get(get_status(density), "NOMINAL")


def compute_risk(density: float) -> int:
    return min(100, int((density / 8.0) * 100))


def generate_simulation_frame(frame_idx: int) -> tuple:
    """Generate a fake frame with simulated detections cycling through threat levels."""
    h, w = 480, 640
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:] = (20, 25, 30)

    grid_size = 40
    for gy in range(0, h, grid_size):
        for gx in range(0, w, grid_size):
            cv2.rectangle(frame, (gx, gy), (gx + grid_size, gy + grid_size), (30, 35, 45), 1)

    total_duration = 300
    cycle_pos = frame_idx % total_duration

    if cycle_pos < 50:
        target_density = 0.5 + (cycle_pos / 50) * 1.0
        phase = "SAFE"
        phase_color = (0, 255, 100)
    elif cycle_pos < 100:
        target_density = 1.5 + ((cycle_pos - 50) / 50) * 2.0
        phase = "COMFORTABLE"
        phase_color = (0, 255, 100)
    elif cycle_pos < 150:
        target_density = 3.5 + ((cycle_pos - 100) / 50) * 1.0
        phase = "CAUTION"
        phase_color = (0, 220, 255)
    elif cycle_pos < 200:
        target_density = 4.5 + ((cycle_pos - 150) / 50) * 2.0
        phase = "WARNING"
        phase_color = (0, 120, 255)
    elif cycle_pos < 250:
        target_density = 6.5 + ((cycle_pos - 200) / 50) * 1.5
        phase = "CRITICAL"
        phase_color = (0, 0, 255)
    elif cycle_pos < 280:
        target_density = 8.0 - ((cycle_pos - 250) / 30) * 3.0
        phase = "RECOVERING"
        phase_color = (0, 120, 255)
    else:
        target_density = max(0.5, 5.0 - ((cycle_pos - 280) / 20) * 4.5)
        phase = "RECOVERING"
        phase_color = (0, 220, 255)

    noise = np.random.normal(0, target_density * 0.05)
    density = max(0.1, target_density + noise)

    display_count = int(density * sim.area_sqm)

    max_boxes = min(display_count, 60)
    boxes = []
    margin = 50
    usable_w = w - 2 * margin
    usable_h = h - 2 * margin

    positions = []
    attempts = 0
    while len(positions) < max_boxes and attempts < max_boxes * 10:
        x = margin + np.random.randint(0, usable_w - 30)
        y = margin + np.random.randint(0, usable_h - 50)
        pw = 20 + np.random.randint(-5, 15)
        ph = 35 + np.random.randint(-5, 15)

        overlap = False
        for px, py, ppw, pph in positions:
            if abs(x - px) < (pw + ppw) // 2 + 5 and abs(y - py) < (ph + pph) // 2 + 5:
                overlap = True
                break

        if not overlap:
            positions.append((x, y, pw, ph))
            boxes.append({"x1": x, "y1": y, "x2": x + pw, "y2": y + ph})

        attempts += 1

    for box in boxes:
        x1, y1, x2, y2 = box["x1"], box["y1"], box["x2"], box["y2"]
        cv2.rectangle(frame, (x1, y1), (x2, y2), phase_color, 2)
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        cv2.circle(frame, (cx, cy), 3, (255, 255, 255), -1)

    _, buffer = cv2.imencode('.jpg', frame)
    return buffer.tobytes(), boxes, display_count, density, phase


def generate_video_frame(frame, boxes, status):
    """Draw HUD overlay on a real camera frame."""
    h, w = frame.shape[:2]

    dark_overlay = np.zeros_like(frame)
    cv2.rectangle(dark_overlay, (0, 0), (w, 36), (0, 0, 0), -1)
    cv2.rectangle(dark_overlay, (0, h - 28), (w, h), (0, 0, 0), -1)
    cv2.addWeighted(dark_overlay, 0.6, frame, 0.4, 0, frame)

    status_colors = {
        "SAFE": (0, 255, 100),
        "COMFORTABLE": (0, 255, 100),
        "CAUTION": (0, 220, 255),
        "WARNING": (0, 120, 255),
        "CRITICAL": (0, 0, 255),
    }
    sc = status_colors.get(status, (0, 255, 100))

    cv2.putText(frame, sim.zone_name, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, sc, 1)

    ts = datetime.now().strftime("%H:%M:%S")
    tw, _ = cv2.getTextSize(ts, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
    cv2.putText(frame, ts, (w - tw - 10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (140, 140, 170), 1)

    cv2.putText(frame, f"{len(boxes)} people", (10, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (240, 240, 255), 1)

    threat = get_threat(sim.current_density if hasattr(sim, 'current_density') else 0)
    threat_tw, _ = cv2.getTextSize(threat, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
    cv2.putText(frame, threat, (w - threat_tw - 10, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.4, sc, 1)

    for box in boxes:
        x1, y1, x2, y2 = int(box["x1"]), int(box["y1"]), int(box["x2"]), int(box["y2"])
        cv2.rectangle(frame, (x1, y1), (x2, y2), sc, 2)
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        cv2.circle(frame, (cx, cy), 2, sc, -1)

    if status == "CRITICAL":
        pulse = int(255 * (0.5 + 0.5 * math.sin(time.time() * 4)))
        cv2.rectangle(frame, (0, 0), (w, h), (0, 0, pulse), 3)
        alert_text = "CRITICAL -- EMERGENCY PROTOCOL"
        aw, ah = cv2.getTextSize(alert_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
        ax = (w - aw) // 2
        cv2.rectangle(frame, (ax - 8, 42), (ax + aw + 8, 42 + ah + 6), (0, 0, 0), -1)
        cv2.putText(frame, alert_text, (ax, 42 + ah), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, pulse), 2)

    return frame


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("templates/index.html", "r") as f:
        return f.read()


@app.get("/api/status")
async def get_status_endpoint():
    """Return current simulation/detection state."""
    if sim.start_time:
        elapsed = time.time() - sim.start_time
        hours = int(elapsed // 3600)
        mins = int((elapsed % 3600) // 60)
        secs = int(elapsed % 60)
        sim.runtime = f"{hours:02d}:{mins:02d}:{secs:02d}"

    return {
        "running": sim.running,
        "frame_idx": sim.frame_idx,
        "count": sim.count,
        "density": round(sim.density, 2),
        "status": sim.status,
        "threat_level": sim.threat_level,
        "phase": getattr(sim, 'phase', 'SAFE'),
        "risk_score": sim.risk_score,
        "peak_density": round(sim.peak_density, 2),
        "total_detected": sim.total_detected,
        "frames": sim.frames,
        "runtime": sim.runtime,
        "zone_name": sim.zone_name,
        "event_name": sim.event_name,
        "area_sqm": sim.area_sqm,
        "source_type": sim.source_type,
        "status_color": STATUS_COLORS.get(sim.status, "#00ff64"),
        "threat_color": THREAT_COLORS.get(sim.threat_level, "#00ff64"),
        "density_history": list(sim.density_history),
        "alerts": list(sim.alert_history)[-10:],
    }


@app.post("/api/start")
async def start_simulation(
    source: str = Query("simulation"),
    zone_name: str = Query("ZONE-ALPHA"),
    area_sqm: float = Query(500.0),
    event_name: str = Query("OPERATION CROWDSAFE"),
):
    """Start monitoring: simulation mode or real camera."""
    sim.source_type = source
    sim.zone_name = zone_name
    sim.area_sqm = area_sqm
    sim.event_name = event_name
    sim.running = True
    sim.start_time = time.time()
    sim.frame_idx = 0
    sim.count = 0
    sim.density = 0.0
    sim.status = "SAFE"
    sim.threat_level = "NOMINAL"
    sim.risk_score = 0
    sim.peak_density = 0.0
    sim.total_detected = 0
    sim.frames = 0
    sim.density_history.clear()
    sim.alert_history.clear()
    sim.density_log.clear()
    sim.phase = "SAFE"

    if source != "simulation":
        sim.detector = YOLO("../yolov8n.pt")

    return {"status": "started", "source": source}


@app.post("/api/stop")
async def stop_monitoring():
    """Stop monitoring."""
    sim.running = False
    return {"status": "stopped"}


@app.get("/api/video_feed")
async def video_feed():
    """Streaming video feed (simulation or real camera)."""
    async def generate():
        while sim.running:
            if sim.source_type == "simulation":
                frame_bytes, boxes, count, density, phase = generate_simulation_frame(sim.frame_idx)
                sim.frame_idx += 1
                sim.frames += 1
                sim.count = count
                sim.density = round(density, 2)
                sim.status = get_status(density)
                sim.threat_level = get_threat(density)
                sim.phase = phase
                sim.risk_score = compute_risk(density)

                if density > sim.peak_density:
                    sim.peak_density = density

                sim.total_detected += count
                sim.density_history.append(density)

                entry = {
                    "timestamp": datetime.now().isoformat(),
                    "tick": sim.frame_idx,
                    "count": count,
                    "density": round(density, 2),
                    "status": sim.status,
                }
                sim.density_log.append(entry)

                if sim.status in ("WARNING", "CRITICAL"):
                    now = time.time()
                    last_alert = getattr(sim, 'last_alert_time', 0)
                    if now - last_alert > 3:
                        alert = {
                            "timestamp": entry["timestamp"],
                            "zone": sim.zone_name,
                            "density": round(density, 2),
                            "count": count,
                            "status": sim.status,
                            "message": f"{sim.status}: {sim.zone_name} at {density:.2f} ppl/m2",
                        }
                        sim.alert_history.append(alert)
                        sim.last_alert_time = now

                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")
                await asyncio.sleep(0.1)
            else:
                cap = cv2.VideoCapture(0 if sim.source_type == "webcam" else sim.source_type)
                if not cap.isOpened():
                    break

                ret, frame = cap.read()
                if not ret:
                    break

                results = sim.detector(frame, conf=0.4, iou=0.45, classes=[0], verbose=False)  # type: ignore
                boxes = []
                for r in results:
                    for box in r.boxes:
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        boxes.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2})

                count = len(boxes)
                density = count / sim.area_sqm if sim.area_sqm > 0 else 0
                sim.count = count
                sim.density = round(density, 2)
                sim.status = get_status(density)
                sim.threat_level = get_threat(density)
                sim.risk_score = compute_risk(density)
                sim.frames += 1
                sim.total_detected += count

                if density > sim.peak_density:
                    sim.peak_density = density

                sim.density_history.append(density)

                annotated = generate_video_frame(frame, boxes, sim.status)
                _, buffer = cv2.imencode('.jpg', annotated)
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + buffer.tobytes() + b"\r\n")
                await asyncio.sleep(0.033)
                cap.release()

    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")


@app.get("/api/alerts")
async def get_alerts():
    """Return alert history."""
    return {"alerts": list(sim.alert_history)[-20:]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
