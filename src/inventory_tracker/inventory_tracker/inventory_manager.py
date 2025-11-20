"""Inventory manager node assigns detections to shelf zones and publishes reports."""
from __future__ import annotations

import json
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Deque, Dict, List, Optional

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from std_msgs.msg import String
from visualization_msgs.msg import Marker, MarkerArray

from inventory_interfaces.msg import DetectedItem, InventoryEntry


@dataclass
class DetectionSample:
    x: float
    y: float
    z: float
    confidence: float


class InventoryManager(Node):
    """Consumes DetectedItem messages and maintains per-zone inventory state."""

    def __init__(self) -> None:
        super().__init__("inventory_manager")

        default_share = Path(get_package_share_directory("inventory_tracker"))
        default_zones = str(default_share / "config" / "zones.yaml")
        default_persist = str(Path.home() / ".ros" / "inventory_state.yaml")

        self.declare_parameter("zones_config", default_zones)
        self.declare_parameter("persistence_path", default_persist)
        self.declare_parameter("history_limit", 50)
        self.declare_parameter("report_interval_sec", 5.0)
        self.declare_parameter("fixed_frame", "map")

        self.history_limit: int = self.get_parameter("history_limit").value
        persist_value = self.get_parameter("persistence_path").value
        self.persistence_path: Optional[Path] = Path(persist_value) if persist_value else None
        if self.persistence_path:
            self.persistence_path.parent.mkdir(parents=True, exist_ok=True)

        self.zone_bounds = self._load_zones(Path(self.get_parameter("zones_config").value))
        self.state: Dict[str, Dict[str, Deque[DetectionSample]]] = defaultdict(
            lambda: defaultdict(lambda: deque(maxlen=self.history_limit))
        )
        self.fixed_frame = str(self.get_parameter("fixed_frame").value)

        qos = rclpy.qos.QoSProfile(depth=10)
        self.entries_pub = self.create_publisher(InventoryEntry, "inventory/entries", qos)
        self.summary_pub = self.create_publisher(String, "inventory/report_json", qos)
        self.marker_pub = self.create_publisher(MarkerArray, "detected_items_markers", qos)

        self.create_subscription(
            DetectedItem,
            "detected_items",
            self._on_detection,
            qos,
        )

        timer_period = float(self.get_parameter("report_interval_sec").value)
        self.create_timer(timer_period, self._publish_summary)
        self.get_logger().info(
            f"Inventory Manager ready. Tracking zones: {list(self.zone_bounds.keys())}"
        )

    def _load_zones(self, path: Path) -> Dict[str, Dict[str, List[float]]]:
        if not path.exists():
            raise FileNotFoundError(f"Zone config not found: {path}")
        text = path.read_text()
        if path.suffix == ".json":
            data = json.loads(text)
        else:
            import yaml

            data = yaml.safe_load(text)
        zones = {}
        for zone_id, bounds in data.get("zones", {}).items():
            zones[zone_id] = {
                "min": bounds.get("min", [0.0, 0.0]),
                "max": bounds.get("max", [0.0, 0.0]),
            }
        if not zones:
            raise ValueError("Zone config is empty")
        return zones

    def _on_detection(self, msg: DetectedItem) -> None:
        position = msg.pose.position
        zone = msg.zone_hint or self._find_zone(position.x, position.y)
        zone = zone or "unknown"
        slot = self.state[zone][msg.label]
        slot.append(
            DetectionSample(
                x=position.x,
                y=position.y,
                z=position.z,
                confidence=msg.confidence,
            )
        )

        entry_msg = self._build_entry(zone, msg.label, slot, msg.zone_hint)
        self.entries_pub.publish(entry_msg)
        self._persist_state()

    def _build_entry(
        self,
        zone: str,
        label: str,
        samples: Deque[DetectionSample],
        source_hint: Optional[str],
    ) -> InventoryEntry:
        entry = InventoryEntry()
        entry.stamp = self.get_clock().now().to_msg()
        entry.zone_id = zone
        entry.label = label
        entry.count = len(samples)
        entry.confidence = sum(s.confidence for s in samples) / max(len(samples), 1)
        entry.mean_x = sum(s.x for s in samples) / max(len(samples), 1)
        entry.mean_y = sum(s.y for s in samples) / max(len(samples), 1)
        entry.mean_z = sum(s.z for s in samples) / max(len(samples), 1)
        entry.source = source_hint or "calculated"
        return entry

    def _persist_state(self) -> None:
        if not self.persistence_path:
            return
        payload = {zone: {} for zone in self.state}
        for zone, labels in self.state.items():
            for label, samples in labels.items():
                payload[zone][label] = {
                    "count": len(samples),
                    "average_confidence": sum(s.confidence for s in samples) / max(len(samples), 1),
                    "mean_position": {
                        "x": sum(s.x for s in samples) / max(len(samples), 1),
                        "y": sum(s.y for s in samples) / max(len(samples), 1),
                        "z": sum(s.z for s in samples) / max(len(samples), 1),
                    },
                }
        try:
            import yaml

            self.persistence_path.write_text(yaml.safe_dump({"zones": payload}, sort_keys=True))
        except Exception as exc:
            self.get_logger().warn(f"Failed to persist inventory state: {exc}")

    def _publish_summary(self) -> None:
        summary = {}
        for zone, labels in self.state.items():
            summary[zone] = {label: len(samples) for label, samples in labels.items()}
        msg = String()
        msg.data = json.dumps(summary)
        self.summary_pub.publish(msg)
        self.marker_pub.publish(self._build_markers())

    def _find_zone(self, x: float, y: float) -> Optional[str]:
        for zone_id, bounds in self.zone_bounds.items():
            if bounds["min"][0] <= x <= bounds["max"][0] and bounds["min"][1] <= y <= bounds["max"][1]:
                return zone_id
        return None

    def _build_markers(self) -> MarkerArray:
        markers = MarkerArray()
        stamp = self.get_clock().now().to_msg()
        marker_id = 0
        for zone, labels in self.state.items():
            for label, samples in labels.items():
                if not samples:
                    continue
                marker = Marker()
                marker.header.frame_id = self.fixed_frame
                marker.header.stamp = stamp
                marker.ns = zone
                marker.id = marker_id
                marker_id += 1
                marker.type = Marker.SPHERE
                marker.action = Marker.ADD
                marker.pose.position.x = sum(s.x for s in samples) / len(samples)
                marker.pose.position.y = sum(s.y for s in samples) / len(samples)
                marker.pose.position.z = sum(s.z for s in samples) / len(samples)
                marker.pose.orientation.w = 1.0
                scale = 0.08 + 0.02 * len(samples)
                marker.scale.x = scale
                marker.scale.y = scale
                marker.scale.z = scale
                color = hash(label) % 360 / 360.0
                marker.color.r = (0.5 + 0.5 * (color))
                marker.color.g = (0.5 + 0.5 * (1 - color))
                marker.color.b = 0.3
                marker.color.a = 0.8
                marker.lifetime.sec = 2
                markers.markers.append(marker)
        return markers


def main(args: Optional[List[str]] = None) -> None:
    rclpy.init(args=args)
    node = InventoryManager()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
