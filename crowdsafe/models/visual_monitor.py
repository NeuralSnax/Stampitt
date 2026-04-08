"""
CrowdSafe Engine v2.0 - Futuristic Visual CCTV Monitor
Advanced two-window HUD system:
  Window 1: Sci-fi video feed with HUD overlay, tracking IDs, threat indicators
  Window 2: Command center dashboard with radar charts, heat maps, predictive analytics
All data collected in background. PDF auto-generates on exit.
"""

import cv2
import numpy as np
import threading
import time
import os
import math
import winsound
from datetime import datetime
from collections import deque
from ultralytics import YOLO

from crowdsafe.models.incident_reporter import generate_report, export_report_to_pdf


def resolve_youtube_url(url):
    """Extract direct stream URL from YouTube using yt-dlp."""
    try:
        import yt_dlp
    except ImportError:
        print("[ERROR] pip install yt-dlp")
        return None

    ydl_opts = {"format": "best[ext=mp4]/best", "quiet": True, "no_warnings": True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            stream_url = info.get("url")
            if stream_url:
                print(f"[CrowdSafe] Resolved: {info.get('title', 'Unknown')}")
                return stream_url
            return None
    except Exception as e:
        print(f"[CrowdSafe] YouTube error: {e}")
        return None


def hex_to_bgr(hex_color):
    """Convert hex color string to BGR tuple."""
    h = hex_color.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)


class FuturisticMonitor:
    """
    Advanced visual monitor with sci-fi HUD overlay and command center dashboard.
    """

    C = {
        'bg': (12, 10, 20),
        'panel': (22, 18, 35),
        'panel_light': (30, 25, 50),
        'border': (50, 40, 80),
        'border_glow': (80, 60, 140),
        'text': (240, 240, 255),
        'text_dim': (140, 140, 170),
        'text_bright': (255, 255, 255),
        'cyan': (255, 200, 0),
        'neon_green': (0, 255, 100),
        'neon_red': (0, 0, 255),
        'neon_yellow': (0, 220, 255),
        'neon_orange': (0, 120, 255),
        'neon_pink': (200, 0, 255),
        'neon_purple': (180, 80, 255),
        'neon_blue': (255, 150, 0),
        'accent': (200, 180, 50),
        'accent2': (180, 100, 255),
        'grid': (35, 30, 55),
        'success': (0, 255, 100),
        'warning': (0, 200, 255),
        'danger': (0, 0, 255),
        'info': (255, 200, 0),
    }

    def __init__(
        self,
        source=0,
        zone_name="ZONE-ALPHA",
        area_sqm=500,
        event_name="OPERATION CROWDSAFE",
        venue_name="SECTOR-7",
        conf=0.4,
        simulation_mode=False,
    ):
        self.source = source
        self.zone_name = zone_name
        self.area_sqm = area_sqm
        self.event_name = event_name
        self.venue_name = venue_name
        self.conf = conf
        self.simulation_mode = simulation_mode

        self.detector = YOLO("yolov8n.pt")
        self.is_running = False
        self.current_count = 0
        self.current_density = 0.0
        self.frame_count = 0
        self.total_detected = 0
        self.start_time = None
        self.tick_count = 0
        self.peak_density = 0.0
        self.peak_zone = zone_name
        self.alert_history = []
        self.density_log = []
        self.critical_events = []

        self.density_history = deque(maxlen=120)
        self.count_history = deque(maxlen=120)
        self.time_history = deque(maxlen=120)
        self.tracking_ids = {}
        self.next_track_id = 1001
        self.scan_line_y = 0
        self.last_alert_time = 0
        self.threat_level = "NOMINAL"
        self.prediction_history = deque(maxlen=30)
        self._lock = threading.Lock()
        self._anim_phase = 0

    def _get_status(self, density):
        if density >= 7:
            return "CRITICAL"
        elif density >= 5:
            return "WARNING"
        elif density >= 4:
            return "CAUTION"
        elif density >= 2:
            return "COMFORTABLE"
        return "SAFE"

    def _get_threat_level(self, density):
        if density >= 7:
            return "EXTREME"
        elif density >= 5:
            return "ELEVATED"
        elif density >= 4:
            return "GUARDED"
        elif density >= 2:
            return "LOW"
        return "NOMINAL"

    def _play_alert(self, frequency=800, duration=200):
        try:
            winsound.Beep(frequency, duration)
        except:
            pass

    def _assign_tracking_ids(self, boxes):
        new_ids = {}
        for i, box in enumerate(boxes):
            cx = (box["x1"] + box["x2"]) / 2
            cy = (box["y1"] + box["y2"]) / 2
            best_id = None
            best_dist = float("inf")

            for tid, (px, py) in self.tracking_ids.items():
                dist = math.sqrt((cx - px) ** 2 + (cy - py) ** 2)
                if dist < 100 and dist < best_dist:
                    best_dist = dist
                    best_id = tid

            if best_id:
                new_ids[best_id] = (cx, cy)
                boxes[i]["track_id"] = best_id
            else:
                new_id = self.next_track_id
                self.next_track_id += 1
                new_ids[new_id] = (cx, cy)
                boxes[i]["track_id"] = new_id

        self.tracking_ids = new_ids
        return boxes

    def _draw_hud_video(self, frame, count, density, status, boxes):
        """Draw practical CCTV-style HUD overlay on video feed."""
        h, w = frame.shape[:2]

        dark_overlay = np.zeros_like(frame)
        cv2.rectangle(dark_overlay, (0, 0), (w, 36), (0, 0, 0), -1)
        cv2.rectangle(dark_overlay, (0, h - 28), (w, h), (0, 0, 0), -1)
        cv2.addWeighted(dark_overlay, 0.6, frame, 0.4, 0, frame)

        status_colors = {
            "SAFE": self.C['neon_green'],
            "COMFORTABLE": self.C['neon_green'],
            "CAUTION": self.C['neon_yellow'],
            "WARNING": self.C['neon_orange'],
            "CRITICAL": self.C['neon_red'],
        }
        sc = status_colors.get(status, self.C['neon_green'])

        cv2.putText(frame, self.zone_name, (10, 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, sc, 1)

        ts = datetime.now().strftime("%H:%M:%S")
        tw, _ = cv2.getTextSize(ts, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
        cv2.putText(frame, ts, (w - tw - 10, 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.C['text_dim'], 1)

        people_text = f"{count} people"
        den_text = f"{density:.2f}/m2"
        threat = self._get_threat_level(density)

        cv2.putText(frame, people_text, (10, h - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.C['text'], 1)

        den_tw, _ = cv2.getTextSize(den_text, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
        cv2.putText(frame, den_text, (100, h - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.C['text_dim'], 1)

        threat_tw, _ = cv2.getTextSize(threat, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
        cv2.putText(frame, threat, (w - threat_tw - 10, h - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, sc, 1)

        for box in boxes:
            x1, y1, x2, y2 = box["x1"], box["y1"], box["x2"], box["y2"]
            track_id = box.get("track_id", 0)

            cv2.rectangle(frame, (x1, y1), (x2, y2), sc, 2)

            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            cv2.circle(frame, (cx, cy), 2, sc, -1)

            label = f"{track_id}"
            lw, lh = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.35, 1)[0]
            cv2.rectangle(frame, (x1, y1 - lh - 4), (x1 + lw + 4, y1), sc, -1)
            cv2.putText(frame, label, (x1 + 2, y1 - 3),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)

        if status == "CRITICAL":
            pulse = int(255 * (0.5 + 0.5 * math.sin(time.time() * 4)))
            cv2.rectangle(frame, (0, 0), (w, h), (0, 0, pulse), 3)
            alert_text = "CRITICAL -- EMERGENCY PROTOCOL"
            aw, ah = cv2.getTextSize(alert_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            ax = (w - aw) // 2
            cv2.rectangle(frame, (ax - 8, 42), (ax + aw + 8, 42 + ah + 6), (0, 0, 0), -1)
            cv2.putText(frame, alert_text, (ax, 42 + ah),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, pulse), 2)

        return frame

    def _draw_rounded_rect(self, canvas, x, y, w, h, color, thickness=-1, radius=8):
        """Draw a rounded rectangle."""
        if thickness == -1:
            cv2.rectangle(canvas, (x + radius, y), (x + w - radius, y + h), color, -1)
            cv2.rectangle(canvas, (x, y + radius), (x + w, y + h - radius), color, -1)
            cv2.ellipse(canvas, (x + radius, y + radius), (radius, radius), 180, 0, 90, color, -1)
            cv2.ellipse(canvas, (x + w - radius, y + radius), (radius, radius), 270, 0, 90, color, -1)
            cv2.ellipse(canvas, (x + radius, y + h - radius), (radius, radius), 90, 0, 90, color, -1)
            cv2.ellipse(canvas, (x + w - radius, y + h - radius), (radius, radius), 0, 0, 90, color, -1)
        else:
            cv2.rectangle(canvas, (x + radius, y), (x + w - radius, y + h), color, thickness)
            cv2.rectangle(canvas, (x, y + radius), (x + w, y + h - radius), color, thickness)
            cv2.ellipse(canvas, (x + radius, y + radius), (radius, radius), 180, 0, 90, color, thickness)
            cv2.ellipse(canvas, (x + w - radius, y + radius), (radius, radius), 270, 0, 90, color, thickness)
            cv2.ellipse(canvas, (x + radius, y + h - radius), (radius, radius), 90, 0, 90, color, thickness)
            cv2.ellipse(canvas, (x + w - radius, y + h - radius), (radius, radius), 0, 0, 90, color, thickness)

    def _draw_panel(self, canvas, x, y, w, h, title=None, glow=False):
        """Draw a glass-morphism style panel."""
        self._draw_rounded_rect(canvas, x, y, w, h, self.C['panel'], -1, 10)
        border_color = self.C['border_glow'] if glow else self.C['border']
        self._draw_rounded_rect(canvas, x, y, w, h, border_color, 1, 10)

        if title:
            cv2.putText(canvas, title, (x + 12, y + 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.C['cyan'], 1)
            cv2.line(canvas, (x + 10, y + 24), (x + w - 10, y + 24), self.C['border'], 1)

    def _draw_progress_ring(self, canvas, cx, cy, radius, value, max_val, color, thickness=6, label="", sublabel=""):
        """Draw a beautiful circular progress ring."""
        start_angle = -90
        end_angle = 270
        sweep = end_angle - start_angle

        for i in range(3):
            cv2.circle(canvas, (cx, cy), radius + i, self.C['grid'], 1)

        cv2.circle(canvas, (cx, cy), radius, self.C['grid'], thickness)

        fill_angle = start_angle + (value / max(max_val, 1)) * sweep
        cv2.ellipse(canvas, (cx, cy), (radius, radius), 0,
                    start_angle, int(fill_angle), color, thickness)

        if value / max(max_val, 1) > 0.8:
            pulse = int(255 * (0.5 + 0.5 * math.sin(time.time() * 6)))
            cv2.circle(canvas, (cx, cy), radius + 3, (0, 0, pulse), 1)

        cv2.putText(canvas, f"{value:.0f}", (cx - 18, cy + 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        if label:
            cv2.putText(canvas, label, (cx - 25, cy + radius + 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.C['text'], 1)
        if sublabel:
            cv2.putText(canvas, sublabel, (cx - 30, cy + radius + 38),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.3, self.C['text_dim'], 1)

    def _draw_radar_chart(self, canvas, cx, cy, radius, values, labels, colors):
        """Draw a radar/spider chart with filled area."""
        n = len(values)
        angles = [2 * math.pi * i / n - math.pi / 2 for i in range(n)]

        for r in range(1, 5):
            pts = []
            for angle in angles:
                px = cx + (radius * r / 4) * math.cos(angle)
                py = cy + (radius * r / 4) * math.sin(angle)
                pts.append((int(px), int(py)))
            pts = np.array(pts, np.int32)
            cv2.polylines(canvas, [pts], True, self.C['grid'], 1)

        for i in range(n):
            angle = angles[i]
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            cv2.line(canvas, (cx, cy), (int(x), int(y)), self.C['grid'], 1)

        data_pts = []
        for i in range(n):
            val = min(values[i], 1.0)
            px = cx + radius * val * math.cos(angles[i])
            py = cy + radius * val * math.sin(angles[i])
            data_pts.append((int(px), int(py)))

        pts = np.array(data_pts, np.int32)
        cv2.fillPoly(canvas, [pts], (50, 40, 100))
        cv2.polylines(canvas, [pts], True, self.C['cyan'], 2)

        for pt, color in zip(data_pts, colors):
            cv2.circle(canvas, pt, 5, color, -1)
            cv2.circle(canvas, pt, 5, self.C['text'], 1)

        for i, label in enumerate(labels):
            angle = angles[i]
            lx = cx + (radius + 22) * math.cos(angle)
            ly = cy + (radius + 22) * math.sin(angle)
            cv2.putText(canvas, label, (int(lx) - 20, int(ly) + 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.32, self.C['text_dim'], 1)

    def _draw_waveform(self, canvas, x, y, w, h, values, color, max_val=None):
        """Draw a smooth waveform/graph."""
        if len(values) < 2:
            return

        if max_val is None:
            max_val = max(max(values), 1)

        pts = []
        for i, v in enumerate(values):
            px = x + int(i / (len(values) - 1) * w)
            py = y + h - int(min(v / max_val, 1.0) * h)
            pts.append((px, py))

        pts_arr = np.array(pts, np.int32)
        cv2.polylines(canvas, [pts_arr], False, color, 2)

        fill_pts = [(x, y + h)] + pts + [(x + w, y + h)]
        fill_arr = np.array(fill_pts, np.int32)
        overlay = canvas.copy()
        cv2.fillPoly(overlay, [fill_arr], (*color[:2], color[2] // 4))
        alpha = 0.3
        cv2.addWeighted(overlay, alpha, canvas, 1 - alpha, 0, canvas)

    def _draw_bar_chart(self, canvas, x, y, w, h, values, labels, colors, max_val=None):
        """Draw a vertical bar chart."""
        if not values:
            return

        if max_val is None:
            max_val = max(max(values), 1)

        n = len(values)
        bar_w = max(4, (w - (n - 1) * 4) // n)

        for i, (v, c) in enumerate(zip(values, colors)):
            bx = x + i * (bar_w + 4)
            bar_h = int(min(v / max_val, 1.0) * h)
            by = y + h - bar_h

            cv2.rectangle(canvas, (bx, by), (bx + bar_w, y + h), c, -1)

            if bar_h > 15:
                cv2.putText(canvas, f"{v:.0f}", (bx + 2, by + 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.25, self.C['text_bright'], 1)

            if i < len(labels):
                cv2.putText(canvas, labels[i][:6], (bx, y + h + 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.22, self.C['text_dim'], 1)

    def _draw_mini_sparkline(self, canvas, x, y, w, h, values, color):
        """Draw a mini sparkline."""
        if len(values) < 2:
            return

        max_val = max(max(values), 1)
        pts = []
        for i, v in enumerate(values):
            px = x + int(i / (len(values) - 1) * w)
            py = y + h - int(v / max_val * h)
            pts.append((px, py))

        pts_arr = np.array(pts, np.int32)
        cv2.polylines(canvas, [pts_arr], False, color, 1)

    def _draw_command_dashboard(self):
        """Build the stunning command center dashboard."""
        W, H = 900, 750
        canvas = np.zeros((H, W, 3), dtype=np.uint8)
        canvas[:] = self.C['bg']

        self._anim_phase += 0.05

        def panel(x, y, w, h, title, glow=False):
            self._draw_panel(canvas, x, y, w, h, title, glow)
            return x + 12, y + 30, w - 24, h - 38

        runtime = "00:00:00"
        if self.start_time:
            delta = datetime.now() - self.start_time
            runtime = str(delta).split(".")[0]

        status = self._get_status(self.current_density)
        threat = self._get_threat_level(self.current_density)
        threat_colors_map = {
            "NOMINAL": self.C['neon_green'],
            "LOW": self.C['neon_green'],
            "GUARDED": self.C['neon_yellow'],
            "ELEVATED": self.C['neon_orange'],
            "EXTREME": self.C['neon_red'],
        }
        tc = threat_colors_map.get(threat, self.C['neon_green'])

        cv2.putText(canvas, self.event_name, (15, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.C['accent2'], 1)
        cv2.putText(canvas, self.venue_name, (260, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.C['accent2'], 1)

        cv2.putText(canvas, f"RUNTIME: {runtime}", (480, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.C['text_dim'], 1)

        ts = datetime.now().strftime("%H:%M:%S")
        cv2.putText(canvas, ts, (770, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, self.C['text_dim'], 1)

        cv2.line(canvas, (10, 34), (W - 10, 34), self.C['border'], 1)

        stat_y = 48
        stat_items = [
            (f"STATUS: {status}", tc),
            (f"THREAT: {threat}", tc),
            (f"TRACK: {self.current_count:03d}", self.C['neon_green']),
            (f"DENSITY: {self.current_density:.2f}", self.C['text']),
        ]
        stat_x = 15
        for text, color in stat_items:
            tw, _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)[0]
            cv2.putText(canvas, text, (stat_x, stat_y),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
            stat_x += tw + 20

        cv2.line(canvas, (10, 54), (W - 10, 54), self.C['border'], 1)

        risk_score = min(100, int((self.current_density / 8.0) * 100))
        risk_color = self.C['neon_green'] if risk_score < 50 else self.C['neon_yellow'] if risk_score < 75 else self.C['neon_red']
        peak_risk = min(100, int((self.peak_density / 8.0) * 100))

        px, py, pw, ph = panel(10, 62, 280, 190, "RISK ASSESSMENT")
        self._draw_progress_ring(canvas, px + 55, py + 55, 42, risk_score, 100, risk_color, 6, "RISK", "")
        self._draw_progress_ring(canvas, px + 165, py + 55, 42, peak_risk, 100, self.C['neon_orange'], 6, "PEAK", "")

        if len(self.density_history) > 0:
            vals = list(self.density_history)[-30:]
            self._draw_mini_sparkline(canvas, px + 5, py + 115, pw - 10, 25, vals, self.C['cyan'])
            cv2.putText(canvas, "DENSITY TREND (30s)", (px + 5, py + 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.28, self.C['text_dim'], 1)

        px, py, pw, ph = panel(300, 62, 590, 190, "MULTI-DIMENSIONAL THREAT ANALYSIS")
        density_norm = min(self.current_density / 7.0, 1.0)
        crowd_norm = min(self.current_count / 100.0, 1.0)
        risk_norm = risk_score / 100.0
        alert_norm = min(len(self.alert_history) / 10.0, 1.0)
        peak_norm = min(self.peak_density / 7.0, 1.0)
        trend_norm = 0.5
        if len(self.density_history) >= 5:
            recent = list(self.density_history)[-5:]
            if recent[-1] > recent[0]:
                trend_norm = min((recent[-1] - recent[0]) / 3.0 + 0.5, 1.0)
            else:
                trend_norm = max(0.5 - (recent[0] - recent[-1]) / 3.0, 0.0)

        self._draw_radar_chart(
            canvas, px + 100, py + 75, 55,
            [density_norm, crowd_norm, risk_norm, alert_norm, peak_norm, trend_norm],
            ["DENSITY", "CROWD", "RISK", "ALERTS", "PEAK", "TREND"],
            [self.C['neon_green'], self.C['neon_blue'], self.C['neon_yellow'],
             self.C['neon_orange'], self.C['neon_red'], self.C['accent2']],
        )

        trend_vals = list(self.density_history)[-40:]
        if len(trend_vals) >= 5:
            coeffs = np.polyfit(range(len(trend_vals)), trend_vals, min(2, len(trend_vals) - 1))
            future_steps = 10
            future_x = range(len(trend_vals), len(trend_vals) + future_steps)
            future_y = list(np.polyval(coeffs, future_x))

            combined = trend_vals + [max(0, f) for f in future_y]
            self._draw_waveform(canvas, px + 230, py + 8, 340, 90, combined, self.C['cyan'], max(max(combined), 1))

            cv2.putText(canvas, "PREDICTIVE TREND", (px + 245, py + 115),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.32, self.C['cyan'], 1)

            div_x = px + 230 + int(40 / (40 + 10) * 340)
            cv2.line(canvas, (div_x, py + 8), (div_x, py + 98), self.C['neon_orange'], 1)
            cv2.putText(canvas, "FORECAST", (div_x + 5, py + 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.28, self.C['neon_orange'], 1)

        px, py, pw, ph = panel(10, 260, 440, 210, "DENSITY HEATMAP")
        if len(self.density_history) > 0:
            vals = list(self.density_history)
            max_val = max(max(vals), 1)
            bar_w = max(2, (pw - 10) // len(vals))

            for i, v in enumerate(vals):
                bar_h = int((v / max_val) * (ph - 50))
                bx = px + i * bar_w
                by = py + ph - 35 - bar_h

                if v >= 7:
                    c = self.C['neon_red']
                elif v >= 5:
                    c = self.C['neon_orange']
                elif v >= 4:
                    c = self.C['neon_yellow']
                else:
                    c = self.C['neon_green']

                cv2.rectangle(canvas, (bx, by), (bx + bar_w - 1, py + ph - 35), c, -1)

            cv2.line(canvas, (px, py + ph - 35), (px + pw, py + ph - 35), self.C['border'], 1)

            for thresh, label, c in [(2, "SAFE", self.C['neon_green']), (4, "CAUTION", self.C['neon_yellow']),
                                      (5, "WARN", self.C['neon_orange']), (7, "CRIT", self.C['neon_red'])]:
                ty = py + ph - 35 - int((thresh / max_val) * (ph - 50))
                cv2.line(canvas, (px, ty), (px + pw, ty), c, 1)
                cv2.putText(canvas, label, (px + 5, ty - 3),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.22, c, 1)

        px, py, pw, ph = panel(460, 260, 430, 210, "SYSTEM TELEMETRY")
        telemetry = [
            ("DENSITY", self.current_density, 10, self.C['neon_green']),
            ("PEOPLE", self.current_count, 100, self.C['neon_blue']),
            ("RISK", risk_score, 100, risk_color),
            ("PEAK DEN", self.peak_density, 10, self.C['neon_orange']),
            ("ALERTS", len(self.alert_history), 20, self.C['neon_yellow']),
            ("CRIT", len(self.critical_events), 10, self.C['neon_red']),
            ("FRAMES", self.frame_count, 1000, self.C['cyan']),
            ("TOTAL", self.total_detected, 5000, self.C['accent2']),
        ]

        bar_h = 14
        gap = 7
        for i, (label, val, max_v, color) in enumerate(telemetry):
            by = py + i * (bar_h + gap)
            ratio = min(val / max(max_v, 1), 1.0)
            fill_w = int((pw - 110) * ratio)

            cv2.putText(canvas, label, (px + 5, by + 11),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.28, self.C['text_dim'], 1)

            self._draw_rounded_rect(canvas, px + 75, by, pw - 110, bar_h, self.C['grid'], -1, 3)
            if fill_w > 0:
                self._draw_rounded_rect(canvas, px + 75, by, max(fill_w, 4), bar_h, color, -1, 3)

            val_text = f"{val:.0f}"
            vw, _ = cv2.getTextSize(val_text, cv2.FONT_HERSHEY_SIMPLEX, 0.3, 1)[0]
            cv2.putText(canvas, val_text, (px + pw - vw - 5, by + 11),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)

        px, py, pw, ph = panel(10, 478, 880, 255, "ALERT LOG")
        alerts = self.alert_history[-10:]
        if not alerts:
            cv2.putText(canvas, "ALL SYSTEMS NOMINAL -- NO ALERTS", (px + 20, py + 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, self.C['neon_green'], 1)
        else:
            for i, a in enumerate(reversed(alerts)):
                ac = self.C['neon_red'] if a.get("status") == "CRITICAL" else self.C['neon_orange']
                ts_short = a.get("timestamp", "")[-8:]
                msg = a.get("message", "")[:95]
                status_tag = a.get("status", "")
                y_pos = py + 22 + i * 22
                cv2.putText(canvas, f"[{ts_short}] [{status_tag}] {msg}", (px + 15, y_pos),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.32, ac, 1)

        cv2.putText(canvas, "PRESS 'Q' TO TERMINATE MONITORING", (W // 2 - 170, H - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, self.C['text_dim'], 1)

        return canvas

    def _generate_simulation_frame(self, frame_idx):
        """
        Generate a fake frame with simulated person detections.
        Progresses through: SAFE → COMFORTABLE → CAUTION → WARNING → CRITICAL
        Then gradually recovers. Uses realistic density values.
        """
        h, w = 480, 640
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        frame[:] = (20, 25, 30)

        grid_size = 40
        for y in range(0, h, grid_size):
            for x in range(0, w, grid_size):
                cv2.rectangle(frame, (x, y), (x + grid_size, y + grid_size), (30, 35, 45), 1)

        total_duration = 300
        cycle_pos = frame_idx % total_duration

        if cycle_pos < 50:
            target_density = 0.5 + (cycle_pos / 50) * 1.0
            phase = "SAFE"
            phase_color = self.C['neon_green']
        elif cycle_pos < 100:
            target_density = 1.5 + ((cycle_pos - 50) / 50) * 2.0
            phase = "COMFORTABLE"
            phase_color = self.C['neon_green']
        elif cycle_pos < 150:
            target_density = 3.5 + ((cycle_pos - 100) / 50) * 1.0
            phase = "CAUTION"
            phase_color = self.C['neon_yellow']
        elif cycle_pos < 200:
            target_density = 4.5 + ((cycle_pos - 150) / 50) * 2.0
            phase = "WARNING"
            phase_color = self.C['neon_orange']
        elif cycle_pos < 250:
            target_density = 6.5 + ((cycle_pos - 200) / 50) * 1.5
            phase = "CRITICAL"
            phase_color = self.C['neon_red']
        elif cycle_pos < 280:
            target_density = 8.0 - ((cycle_pos - 250) / 30) * 3.0
            phase = "RECOVERING"
            phase_color = self.C['neon_orange']
        else:
            target_density = max(0.5, 5.0 - ((cycle_pos - 280) / 20) * 4.5)
            phase = "RECOVERING"
            phase_color = self.C['neon_yellow']

        noise = np.random.normal(0, target_density * 0.05)
        density = max(0.1, target_density + noise)

        display_count = int(density * self.area_sqm)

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
            pw, ph = 20 + np.random.randint(-5, 15), 35 + np.random.randint(-5, 15)

            overlap = False
            for px, py, ppw, pph in positions:
                if abs(x - px) < (pw + ppw) // 2 + 5 and abs(y - py) < (ph + pph) // 2 + 5:
                    overlap = True
                    break

            if not overlap:
                positions.append((x, y, pw, ph))
                conf = 0.7 + np.random.random() * 0.29
                boxes.append({
                    "x1": x, "y1": y, "x2": x + pw, "y2": y + ph,
                    "confidence": round(conf, 2),
                })
            attempts += 1

        for box in boxes:
            x1, y1, x2, y2 = box["x1"], box["y1"], box["x2"], box["y2"]
            cv2.rectangle(frame, (x1, y1), (x2, y2), phase_color, 2)
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            cv2.circle(frame, (cx, cy), 3, (255, 255, 255), -1)

        return frame, boxes, display_count, density, phase, phase_color

    def _run_loop(self):
        """Main detection loop with futuristic HUD."""
        self.is_running = True
        self.start_time = datetime.now()

        if self.simulation_mode:
            self._run_simulation_loop()
            return

        source = self.source
        if isinstance(source, str) and ("youtube.com" in source or "youtu.be" in source):
            print(f"[CrowdSafe] Resolving YouTube URL...")
            resolved = resolve_youtube_url(source)
            if resolved:
                source = resolved
                print(f"[CrowdSafe] Stream obtained. Initializing...")
            else:
                print(f"[ERROR] Failed to resolve: {source}")
                self.is_running = False
                return

        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            print(f"[ERROR] Cannot open source: {self.source}")
            self.is_running = False
            return

        cv2.namedWindow("CROWDSAFE // VIDEO FEED", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("CROWDSAFE // VIDEO FEED", 800, 600)
        cv2.namedWindow("CROWDSAFE // COMMAND CENTER", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("CROWDSAFE // COMMAND CENTER", 900, 750)

        print(f"\n[CrowdSafe] Monitoring active. Press 'q' in any window to stop.\n")

        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                if isinstance(self.source, int):
                    break
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue

            results = self.detector(frame, conf=self.conf, iou=0.45, classes=[0], verbose=False)

            boxes = []
            annotated = frame.copy()
            for r in results:
                for box in r.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    conf = float(box.conf[0])
                    boxes.append({"x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2), "confidence": conf})
                    cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)), self.C['neon_green'], 2)

            count = len(boxes)
            density = count / self.area_sqm if self.area_sqm > 0 else 0
            status = self._get_status(density)
            boxes = self._assign_tracking_ids(boxes)

            with self._lock:
                self.current_count = count
                self.current_density = round(density, 2)
                self.frame_count += 1
                self.total_detected += count
                self.tick_count += 1

                self.density_history.append(density)
                self.count_history.append(count)
                self.time_history.append(datetime.now().strftime("%H:%M"))

                if density > self.peak_density:
                    self.peak_density = density
                    self.peak_zone = self.zone_name

                entry = {
                    "timestamp": datetime.now().isoformat(),
                    "tick": self.tick_count,
                    "zones": [{"zone_id": self.zone_name, "name": self.zone_name,
                               "count": count, "density": round(density, 2), "status": status}],
                }
                self.density_log.append(entry)

                if status in ("WARNING", "CRITICAL"):
                    now = time.time()
                    if now - self.last_alert_time > 3:
                        alert = {
                            "timestamp": entry["timestamp"],
                            "zone": self.zone_name,
                            "density": round(density, 2),
                            "count": count,
                            "status": status,
                            "message": f"{status}: {self.zone_name} at {density:.2f} ppl/m2 ({count} targets)",
                        }
                        self.alert_history.append(alert)
                        self.critical_events.append(alert)
                        self.last_alert_time = now
                        self._play_alert(1000 if status == "CRITICAL" else 600, 150)

                hud_frame = self._draw_hud_video(annotated, count, density, status, boxes)
                dashboard = self._draw_command_dashboard()
                self.latest_annotated = hud_frame
                self.latest_analytics = dashboard

            cv2.imshow("CROWDSAFE // VIDEO FEED", self.latest_annotated)
            cv2.imshow("CROWDSAFE // COMMAND CENTER", self.latest_analytics)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        cap.release()
        cv2.destroyWindow("CROWDSAFE // VIDEO FEED")
        cv2.destroyWindow("CROWDSAFE // COMMAND CENTER")
        self.is_running = False

    def _run_simulation_loop(self):
        """Simulation mode: fake detections that cycle through SAFE → CRITICAL → recover."""
        self.is_running = True
        self.start_time = datetime.now()

        cv2.namedWindow("CROWDSAFE // VIDEO FEED", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("CROWDSAFE // VIDEO FEED", 800, 600)
        cv2.namedWindow("CROWDSAFE // COMMAND CENTER", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("CROWDSAFE // COMMAND CENTER", 900, 750)

        print(f"\n[CrowdSafe] SIMULATION MODE -- Showing full threat cycle")
        print(f"[CrowdSafe] SAFE → COMFORTABLE → CAUTION → WARNING → CRITICAL → RECOVER")
        print(f"[CrowdSafe] Press 'q' in any window to stop.\n")

        frame_idx = 0
        fps = 10

        while self.is_running:
            frame, boxes, count, density, phase, phase_color = self._generate_simulation_frame(frame_idx)
            status = self._get_status(density)
            boxes = self._assign_tracking_ids(boxes)

            with self._lock:
                self.current_count = count
                self.current_density = round(density, 2)
                self.frame_count += 1
                self.total_detected += count
                self.tick_count += 1

                self.density_history.append(density)
                self.count_history.append(count)
                self.time_history.append(datetime.now().strftime("%H:%M"))

                if density > self.peak_density:
                    self.peak_density = density
                    self.peak_zone = self.zone_name

                entry = {
                    "timestamp": datetime.now().isoformat(),
                    "tick": self.tick_count,
                    "zones": [{"zone_id": self.zone_name, "name": self.zone_name,
                               "count": count, "density": round(density, 2), "status": status}],
                }
                self.density_log.append(entry)

                if status in ("WARNING", "CRITICAL"):
                    now = time.time()
                    if now - self.last_alert_time > 3:
                        alert = {
                            "timestamp": entry["timestamp"],
                            "zone": self.zone_name,
                            "density": round(density, 2),
                            "count": count,
                            "status": status,
                            "message": f"{status}: {self.zone_name} at {density:.2f} ppl/m2 ({count} targets)",
                        }
                        self.alert_history.append(alert)
                        self.critical_events.append(alert)
                        self.last_alert_time = now
                        self._play_alert(1000 if status == "CRITICAL" else 600, 150)

                hud_frame = self._draw_hud_video(frame, count, density, status, boxes)
                dashboard = self._draw_command_dashboard()
                self.latest_annotated = hud_frame
                self.latest_analytics = dashboard

            cv2.imshow("CROWDSAFE // VIDEO FEED", self.latest_annotated)
            cv2.imshow("CROWDSAFE // COMMAND CENTER", self.latest_analytics)

            if cv2.waitKey(int(1000 / fps)) & 0xFF == ord("q"):
                break

            frame_idx += 1

        cv2.destroyWindow("CROWDSAFE // VIDEO FEED")
        cv2.destroyWindow("CROWDSAFE // COMMAND CENTER")
        self.is_running = False

    def start(self):
        t = threading.Thread(target=self._run_loop, daemon=True)
        t.start()
        return t

    def stop(self):
        self.is_running = False

    def generate_pdf(self, output_path=None):
        audit_trail = [
            {"role": "SYSTEM", "action": "MONITOR_STARTED",
             "timestamp": self.start_time.isoformat() if self.start_time else "Unknown",
             "remarks": f"Source: {self.source} | Zone: {self.zone_name}"},
            {"role": "SYSTEM", "action": "MONITOR_STOPPED",
             "timestamp": datetime.now().isoformat(),
             "remarks": f"Frames: {self.frame_count} | Runtime: {self._get_runtime()}"},
        ]

        event_info = {
            "Event": self.event_name,
            "Venue": self.venue_name,
            "Date": datetime.now().strftime("%Y-%m-%d"),
            "Duration": self._get_runtime(),
            "Source": str(self.source),
            "Peak Density": f"{self.peak_density:.2f} ppl/m2 ({self.peak_zone})",
            "Frames": str(self.frame_count),
            "Alerts": str(len(self.alert_history)),
            "Critical": str(len(self.critical_events)),
        }

        risk_score = min(100, int((self.peak_density / 8.0) * 100))
        risk_level = "CRITICAL" if risk_score >= 76 else "HIGH" if risk_score >= 56 else "MEDIUM" if risk_score >= 31 else "LOW"

        report = generate_report(density_log=self.density_log, audit_trail=audit_trail, event_info=event_info)
        report["risk_score"] = risk_score
        report["risk_level"] = risk_level
        return export_report_to_pdf(report, output_path)

    def _get_runtime(self):
        if not self.start_time:
            return "00:00:00"
        return str((datetime.now() - self.start_time)).split(".")[0]

    def get_summary(self):
        return {
            "runtime": self._get_runtime(),
            "frames": self.frame_count,
            "peak_density": self.peak_density,
            "peak_zone": self.peak_zone,
            "alerts": len(self.alert_history),
            "critical": len(self.critical_events),
            "total_detected": self.total_detected,
        }


def run_visual_monitor(source=0, zone_name="ZONE-ALPHA", area_sqm=500,
                       event_name="OPERATION CROWDSAFE", venue_name="SECTOR-7",
                       conf=0.4, export_pdf=True, simulation_mode=False):
    """Main entry point. Opens two futuristic windows."""
    print(f"\n{'=' * 60}")
    print(f"  CROWDSAFE ENGINE v2.0 // ADVANCED CROWD ANALYTICS")
    print(f"{'=' * 60}")
    print(f"  Source:  {source}")
    print(f"  Zone:    {zone_name}")
    print(f"  Area:    {area_sqm} m2")
    print(f"  Event:   {event_name}")
    print(f"  Venue:   {venue_name}")
    print(f"{'=' * 60}")
    print(f"  TWO WINDOWS:")
    print(f"    [1] CROWDSAFE // VIDEO FEED -- HUD overlay + tracking")
    print(f"    [2] CROWDSAFE // COMMAND CENTER -- analytics dashboard")
    print(f"  Press 'q' in any window to stop + generate PDF")
    print(f"{'=' * 60}\n")

    monitor = FuturisticMonitor(
        source=source, zone_name=zone_name, area_sqm=area_sqm,
        event_name=event_name, venue_name=venue_name, conf=conf,
        simulation_mode=simulation_mode,
    )

    monitor.start()

    try:
        while monitor.is_running:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[CrowdSafe] Interrupted.")
    finally:
        monitor.stop()

    s = monitor.get_summary()
    print(f"\n{'=' * 60}")
    print(f"  MONITORING COMPLETE")
    print(f"{'=' * 60}")
    print(f"  Runtime:          {s['runtime']}")
    print(f"  Frames Processed: {s['frames']}")
    print(f"  Peak Density:     {s['peak_density']:.2f} ppl/m2 ({s['peak_zone']})")
    print(f"  Total Alerts:     {s['alerts']}")
    print(f"  Critical Events:  {s['critical']}")
    print(f"  Total Detected:   {s['total_detected']}")
    print(f"{'=' * 60}\n")

    if export_pdf:
        print("[CrowdSafe] Generating PDF report...")
        path = monitor.generate_pdf()
        print(f"[CrowdSafe] PDF -> {path}\n")

    return monitor
