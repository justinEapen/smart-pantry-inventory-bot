from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    bringup_share = Path(get_package_share_directory("inventory_bot_bringup"))
    description_share = Path(get_package_share_directory("inventory_bot_description"))
    tracker_share = Path(get_package_share_directory("inventory_tracker"))

    default_world = bringup_share / "worlds" / "mini_inventory_world.world"
    rviz_config = bringup_share / "config" / "inventory_dashboard.rviz"
    xacro_path = description_share / "description" / "urdf" / "inventory_bot.urdf.xacro"

    world_arg = DeclareLaunchArgument(
        "world",
        default_value=str(default_world),
        description="Gazebo world file",
    )
    use_rviz_arg = DeclareLaunchArgument(
        "use_rviz",
        default_value="true",
        description="Launch RViz with dashboard config.",
    )

    world = LaunchConfiguration("world")
    use_rviz = LaunchConfiguration("use_rviz")

    robot_description = Command(["xacro ", str(xacro_path)])

    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(Path(get_package_share_directory("gazebo_ros")) / "launch" / "gazebo.launch.py")
        ),
        launch_arguments={"world": world}.items(),
    )

    spawn_robot = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-topic",
            "robot_description",
            "-entity",
            "inventory_bot",
        ],
        output="screen",
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"robot_description": robot_description}],
        output="screen",
    )

    tracker_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(str(tracker_share / "launch" / "inventory_tracker.launch.py")),
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        arguments=["-d", str(rviz_config)],
        condition=IfCondition(use_rviz),
    )

    return LaunchDescription(
        [
            world_arg,
            use_rviz_arg,
            gazebo_launch,
            robot_state_publisher,
            spawn_robot,
            tracker_launch,
            rviz,
        ]
    )

