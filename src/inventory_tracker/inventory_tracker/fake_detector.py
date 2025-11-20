"""Synthetic detector publishes DetectedItem samples for demos."""
from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Pose
from rclpy.node import Node

from inventory_interfaces.msg import DetectedItem


@dataclass
class ItemSpec:
    label: str
    confidence: float
    zone_hint: Optional[str]
    x_range: List[float]
    y_range: List[float]
    z_range: List[float]
    period_sec: float
    jitter: float
    next_pub: float


class SyntheticDetector(Node):
    def __init__(self) -> None:
        super().__init__("synthetic_detector")

        default_config = Path(get_package_share_directory("inventory_tracker")) / "config" / "demo_items.yaml"
        self.declare_parameter("config_file", str(default_config))
        self.declare_parameter("topic", "detected_items")

        config_path = Path(self.get_parameter("config_file").value)
        self.items = self._load_items(config_path)

        qos = rclpy.qos.QoSProfile(depth=10)
        topic = self.get_parameter("topic").value
        self.publisher = self.create_publisher(DetectedItem, topic, qos)
        self.timer = self.create_timer(0.2, self._tick)
        self.get_logger().info(f"Synthetic detector loaded {len(self.items)} demo items from {config_path}.")

    def _load_items(self, path: Path) -> List[ItemSpec]:
        if not path.exists():
            raise FileNotFoundError(path)
        data = yaml.safe_load(path.read_text())
        specs: List[ItemSpec] = []
        for entry in data.get("items", []):
            specs.append(
                ItemSpec(
                    label=entry["label"],
                    confidence=float(entry.get("confidence", 0.85)),
                    zone_hint=entry.get("zone_hint"),
                    x_range=entry.get("x_range", [0.0, 0.1]),
                    y_range=entry.get("y_range", [0.0, 0.1]),
                    z_range=entry.get("z_range", [0.8, 1.0]),
                    period_sec=float(entry.get("period_sec", 2.0)),
                    jitter=float(entry.get("jitter_sec", 0.2)),
                    next_pub=0.0,
                )
            )
        if not specs:
            raise ValueError("No demo items defined in config file")
        now = self.get_clock().now().nanoseconds / 1e9
        for spec in specs:
            spec.next_pub = now + random.uniform(0.0, spec.period_sec)
        return specs

    def _tick(self) -> None:
        now = self.get_clock().now().nanoseconds / 1e9
        for spec in self.items:
            if now >= spec.next_pub:
                self.publisher.publish(self._build_msg(spec))
                delay = spec.period_sec + random.uniform(-spec.jitter, spec.jitter)
                spec.next_pub = now + max(0.1, delay)

    def _build_msg(self, spec: ItemSpec) -> DetectedItem:
        msg = DetectedItem()
        msg.stamp = self.get_clock().now().to_msg()
        msg.label = spec.label
        msg.confidence = spec.confidence + random.uniform(-0.05, 0.05)
        msg.zone_hint = spec.zone_hint or ""
        msg.size_x = 0.1
        msg.size_y = 0.05
        msg.size_z = 0.2
        msg.pose = self._random_pose(spec)
        return msg

    def _random_pose(self, spec: ItemSpec) -> Pose:
        pose = Pose()
        pose.position.x = random.uniform(*spec.x_range)
        pose.position.y = random.uniform(*spec.y_range)
        pose.position.z = random.uniform(*spec.z_range)
        pose.orientation.w = 1.0
        return pose


def main(args: Optional[List[str]] = None) -> None:
    rclpy.init(args=args)
    node = SyntheticDetector()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
