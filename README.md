## Smart Pantry Inventory Bot (ROS 2)

A beginner-friendly yet useful ROS 2 showcase that simulates a pantry robot keeping track of household supplies. Recruiters can clone, build, and launch everything in Gazebo/RViz to see detections, zone summaries, and a diff-drive robot model in action. The project layout takes cues from [`articubot_one`](https://github.com/joshnewans/articubot_one) but focuses on perception + inventory workflows instead of full navigation stacks.

### Why this project?
- **Practical story** – “Robot that scans shelves and produces live inventory dashboards.” Easy to explain in interviews.
- **ROS 2 fundamentals** – Custom interfaces, parameterized launch files, Gazebo world, RViz visualization, and Python nodes.
- **Extensible base** – Swap the synthetic detector for a real camera pipeline when you’re ready without redesigning the stack.

### Feature Highlights
- `inventory_manager` node aggregates `DetectedItem` messages per zone, publishes structured `InventoryEntry` data, JSON summaries, and RViz markers.
- `fake_detector` publishes configurable demo detections so the whole pipeline works without hardware.
- Clean URDF/Xacro model (`inventory_bot_description`) and Gazebo world that resembles a mini pantry with labeled shelves/bins.
- `inventory_bot_bringup` launch spins up Gazebo, robot_state_publisher, RViz dashboard, and the tracker nodes in one command.

### Package Breakdown
| Package | What it shows recruiters |
| --- | --- |
| `inventory_interfaces` | Ability to create/maintain custom ROS 2 message definitions. |
| `inventory_tracker` | Node composition, QoS choices, parameter handling, persistence, visualization markers. |
| `inventory_bot_description` | Working knowledge of URDF/Xacro and standard robot-state tooling. |
| `inventory_bot_bringup` | Launch architecture, Gazebo + RViz orchestration, reusable configuration. |

### Build & Run
```bash
cd <workspace>        # e.g. D:\projects\ros2
colcon build
call install\local_setup.ps1   # Windows PowerShell
# or: source install/setup.bash
ros2 launch inventory_bot_bringup sim_inventory_world.launch.py
```

Open another terminal if you’d like to teleoperate:
```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

While the launch is running:
- Watch `/inventory/entries` and `/inventory/report_json` in `rqt` or RViz’s panel.
- Observe colored spheres per item type rendered from `/detected_items_markers`.
- Use RViz config (`inventory_dashboard.rviz`) for a ready-made monitoring layout.

### Repository Map
| Path | Description |
| --- | --- |
| `src/inventory_interfaces/msg/DetectedItem.msg` | Pose+confidence detection format. |
| `src/inventory_interfaces/msg/InventoryEntry.msg` | Aggregated zone summary. |
| `src/inventory_tracker/config/*.yaml` | Shelf zones and demo item specs. |
| `src/inventory_tracker/launch/inventory_tracker.launch.py` | Parameters for manager + detector nodes. |
| `src/inventory_bot_description/description/urdf/inventory_bot.urdf.xacro` | Robot body, wheels, sensors. |
| `src/inventory_bot_bringup/worlds/mini_inventory_world.world` | Shelves/bin used in Gazebo simulation. |

### Stretch Ideas
- Replace `fake_detector` with YOLOv8, AprilTags, or a barcode node.
- Add Nav2 and teach fixed “scan routes” for autonomous patrols.
- Log `InventoryEntry` messages to SQLite/cloud and expose a small FastAPI dashboard.
- Introduce multi-robot coordination or battery-aware docking workflows.

Document improvements in GitHub Issues/PRs to show learning progress. Have fun building! 

