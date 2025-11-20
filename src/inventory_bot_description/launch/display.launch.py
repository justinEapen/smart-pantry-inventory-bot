from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch.conditions import IfCondition, UnlessCondition
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    description_pkg = get_package_share_directory("inventory_bot_description")
    default_xacro = str(Path(description_pkg) / "description" / "urdf" / "inventory_bot.urdf.xacro")

    model_arg = DeclareLaunchArgument(
        "model",
        default_value=default_xacro,
        description="Absolute path to the inventory bot xacro file",
    )
    use_gui = DeclareLaunchArgument(
        "use_gui",
        default_value="false",
        description="Launch joint_state_publisher_gui",
    )

    model_path = LaunchConfiguration("model")
    use_gui_config = LaunchConfiguration("use_gui")

    robot_description = Command(["xacro ", model_path])

    nodes = [
        Node(
            package="joint_state_publisher",
            executable="joint_state_publisher",
            name="joint_state_publisher",
            condition=UnlessCondition(use_gui_config),
        ),
        Node(
            package="joint_state_publisher_gui",
            executable="joint_state_publisher_gui",
            name="joint_state_publisher_gui",
            condition=IfCondition(use_gui_config),
        ),
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            name="robot_state_publisher",
            parameters=[{"robot_description": robot_description}],
        ),
    ]

    return LaunchDescription([model_arg, use_gui, *nodes])

