from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    zones_config = LaunchConfiguration("zones_config")
    demo_items = LaunchConfiguration("demo_items")
    persistence_path = LaunchConfiguration("persistence_path")
    history_limit = LaunchConfiguration("history_limit")
    report_interval = LaunchConfiguration("report_interval_sec")
    detector_topic = LaunchConfiguration("detector_topic")

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "zones_config",
                default_value="package://inventory_tracker/config/zones.yaml",
                description="Zone bounding boxes used by the inventory manager.",
            ),
            DeclareLaunchArgument(
                "demo_items",
                default_value="package://inventory_tracker/config/demo_items.yaml",
                description="Demo item definitions for the synthetic detector.",
            ),
            DeclareLaunchArgument(
                "persistence_path",
                default_value="",
                description="Optional path to persist YAML inventory snapshots.",
            ),
            DeclareLaunchArgument(
                "history_limit",
                default_value="50",
                description="Detection history per label+zone.",
            ),
            DeclareLaunchArgument(
                "report_interval_sec",
                default_value="5.0",
                description="Summary publish period.",
            ),
            DeclareLaunchArgument(
                "detector_topic",
                default_value="detected_items",
                description="Topic for DetectedItem messages.",
            ),
            Node(
                package="inventory_tracker",
                executable="inventory_manager",
                name="inventory_manager",
                parameters=[
                    {
                        "zones_config": zones_config,
                        "persistence_path": persistence_path,
                        "history_limit": history_limit,
                        "report_interval_sec": report_interval,
                    }
                ],
                output="screen",
            ),
            Node(
                package="inventory_tracker",
                executable="fake_detector",
                name="fake_detector",
                parameters=[
                    {
                        "config_file": demo_items,
                        "topic": detector_topic,
                    }
                ],
                output="screen",
            ),
        ]
    )

