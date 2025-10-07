# simulation_all_in_one.launch.py
import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    OpaqueFunction,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
    ExecuteProcess,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import (
    LaunchConfiguration,
    PathJoinSubstitution,
    Command,
    FindExecutable,
    EnvironmentVariable,
)
from launch_ros.actions import Node, PushRosNamespace
from launch_ros.parameter_descriptions import ParameterValue


# -----------------------
# Arguments (combined)
# -----------------------
ARGUMENTS = [
    # Gazebo
    DeclareLaunchArgument(
        'world', default_value='new',
        description='Gazebo world name (without .sdf)'
    ),
    DeclareLaunchArgument(
        'auto_start', default_value='true',
        choices=['true', 'false'],
        description='Auto-start Gazebo simulation (-r)'
    ),
    DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        choices=['true', 'false'], description='Use simulation time'
    ),

    # Robot/xacro/config
    DeclareLaunchArgument(
        'setup_path',
        default_value=[EnvironmentVariable('HOME'), '/scout_ws/src/scout'],
        description='Root path to the Clearpath/Scout setup (contains urdf/ and config/)'
    ),
    DeclareLaunchArgument(
        'namespace', default_value='',
        description='Robot namespace used by xacro/URDF (keep empty to keep /tf global)'
    ),
    DeclareLaunchArgument('use_fake_hardware', default_value='false'),
    DeclareLaunchArgument('use_platform_controllers', default_value='true'),
    DeclareLaunchArgument('use_manipulation_controllers', default_value='true'),

    # Pose
    DeclareLaunchArgument('x',   default_value='0.0'),
    DeclareLaunchArgument('y',   default_value='0.0'),
    DeclareLaunchArgument('z',   default_value='0.3'),   # matches simulation.launch.py default
    DeclareLaunchArgument('yaw', default_value='0.0'),

    # (kept for parity, not used here)
    DeclareLaunchArgument('rviz', default_value='false'),
]


# -----------------------
# Gazebo include (ros_gz_sim)
# -----------------------
def _make_gz_sim(context, *args, **kwargs):
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')
    gz_sim_launch = PathJoinSubstitution([pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py'])

    auto_start_option = ''
    if LaunchConfiguration('auto_start').perform(context) == 'true':
        auto_start_option = ' -r'

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([gz_sim_launch]),
        launch_arguments=[
            (
                'gz_args',
                [
                    LaunchConfiguration('world'),
                    '.sdf',
                    auto_start_option,
                    ' -v 4'
                ]
            ),
        ]
    )
    return [gz_sim]


# -----------------------
# Robot spawn & control
# -----------------------
def _robot_setup(context, *args, **kwargs):
    lc = lambda name: LaunchConfiguration(name)
    use_sim = lc('use_sim_time')
    ns = lc('namespace')
    setup = lc('setup_path')

    # Build robot_description from xacro (as a single string)
    xacro_file = PathJoinSubstitution([setup, 'urdf/robot.urdf.xacro'])
    raw_robot_desc = Command([
        FindExecutable(name='xacro'), ' ', xacro_file,
        ' is_sim:=', use_sim,
        ' gazebo_controllers:=', PathJoinSubstitution([setup, 'config/control.yaml']),
        ' namespace:=', ns,
        ' use_fake_hardware:=', lc('use_fake_hardware'),
        ' use_manipulation_controllers:=', lc('use_manipulation_controllers'),
        ' use_platform_controllers:=', lc('use_platform_controllers'),
    ])
    robot_desc = ParameterValue(raw_robot_desc, value_type=str)

    # ros_gz_sim spawn (namespaced)
    ns_value = lc('namespace').perform(context) or ''
    robot_name = (ns_value or 'husky') + '/robot'
    spawn = Node(
        package='ros_gz_sim', executable='create', namespace=ns,
        arguments=[
            '-name', robot_name,
            '-x', lc('x'), '-y', lc('y'), '-z', lc('z'), '-Y', lc('yaw'),
            '-topic', 'robot_description'
        ],
        output='screen'
    )

    # State publisher (uses the same robot_description)
    state_pub = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[{'robot_description': robot_desc, 'use_sim_time': use_sim}],
        output='screen'
    )

    # Remappings for controller manager (do not remap /tf or /tf_static)
    CTRL_REMAPPINGS = [
        ('platform_velocity_controller/odom', 'platform/odom'),
        ('platform_velocity_controller/cmd_vel_unstamped', 'platform/cmd_vel_unstamped'),
        ('platform_velocity_controller/reference', 'platform/cmd_vel_unstamped'),
        ('~/robot_description', 'robot_description'),
    ]

    # controller_manager (ros2_control)
    ros2_control = Node(
        package='controller_manager',
        executable='ros2_control_node',
        parameters=[
            {'robot_description': robot_desc},
            PathJoinSubstitution([setup, 'config/control.yaml']),
        ],
        remappings=CTRL_REMAPPINGS,
        condition=IfCondition(lc('use_platform_controllers')),
        output='screen'
    )

    # Spawners
    spawner_jsb = Node(
        package='controller_manager', executable='spawner',
        arguments=['--controller-manager-timeout', '60', 'joint_state_broadcaster'],
        additional_env={'ROS_SUPER_CLIENT': 'True'},
        output='screen'
    )

    spawner_platform = Node(
        package='controller_manager', executable='spawner',
        arguments=['--controller-manager-timeout', '60', 'platform_velocity_controller'],
        additional_env={'ROS_SUPER_CLIENT': 'True'},
        output='screen'
    )

    return [
        spawn,
        PushRosNamespace(ns),
        state_pub,
        ros2_control,
        spawner_jsb,
        spawner_platform,
    ]


def generate_launch_description():
    # Directories
    pkg_scout = get_package_share_directory('scout')

    # Expand AMENT paths to help Gazebo find resources (worlds, meshes, etc.)
    packages_paths = [os.path.join(p, 'share') for p in os.getenv('AMENT_PREFIX_PATH', '').split(':') if p]
    gz_sim_resource_path = SetEnvironmentVariable(
        name='IGN_GAZEBO_RESOURCE_PATH',
        value=[
            os.path.join(pkg_scout, 'worlds'),
            ':' + ':'.join(packages_paths) if packages_paths else ''
        ]
    )

    # Bridges
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='clock_bridge',
        output='screen',
        arguments=['/clock@rosgraph_msgs/msg/Clock[ignition.msgs.Clock']
    )

    lidar_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            'lidar_2d@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan',
            '/lidar/points@sensor_msgs/msg/PointCloud2@gz.msgs.PointCloudPacked'
        ],
        parameters=[{'qos_overrides./lidar_2d.publisher.reliability': 'best_effort'}],
        output='screen'
    )
    
    # Static transform to fix lidar frame_id issue
    lidar_frame_fix = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='lidar_frame_broadcaster',
        arguments=['0', '0', '0', '0', '0', '0', 'lidar_frame', 'husky/robot/base_link/gpu_lidar_2d']
    )

    bridge_gt_pose = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/model/tugbot/pose@geometry_msgs/msg/PoseStamped@gz.msgs.Pose'],
        output='screen'
    )

    bridge_husky = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/model/husky/robot/pose@geometry_msgs/msg/PoseArray@ignition.msgs.Pose_V'],
        output='screen'
    )

    # External script (tugbot random move)
    tugbot_rndmove = PathJoinSubstitution([pkg_scout, 'scripts', 'tugbot_rndmove.py'])
    tugbot_proc = ExecuteProcess(cmd=['python3', tugbot_rndmove], output='screen')

    # Build LD
    ld = LaunchDescription(ARGUMENTS)
    ld.add_action(gz_sim_resource_path)
    ld.add_action(OpaqueFunction(function=_make_gz_sim))
    ld.add_action(clock_bridge)
    ld.add_action(lidar_bridge)
    ld.add_action(lidar_frame_fix)
    ld.add_action(bridge_gt_pose)
    ld.add_action(bridge_husky)
    ld.add_action(OpaqueFunction(function=_robot_setup))
    ld.add_action(tugbot_proc)
    return ld

