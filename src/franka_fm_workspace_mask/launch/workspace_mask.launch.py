"""Launch the side-camera ArUco workspace mask node."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    """Launch a configured ArUco workspace mask node."""
    package_share = get_package_share_directory("franka_fm_workspace_mask")
    parameters_file = os.path.join(package_share, "config", "workspace_mask.yaml")
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "input_topic",
                default_value="/camera/side_camera/color/image_raw",
                description="Raw side-camera image topic.",
            ),
            DeclareLaunchArgument(
                "output_topic",
                default_value="/workspace_mask/side_camera/color/image_raw",
                description="Base topic for masked raw and compressed image outputs.",
            ),
            DeclareLaunchArgument(
                "marker_ids",
                default_value="[0, 1, 2, 3]",
                description="Four marker IDs, clockwise around the workspace polygon.",
            ),
            Node(
                package="franka_fm_workspace_mask",
                executable="aruco_workspace_mask",
                name="aruco_workspace_mask",
                output="screen",
                parameters=[
                    parameters_file,
                    {
                        "input_topic": LaunchConfiguration("input_topic"),
                        "output_topic": LaunchConfiguration("output_topic"),
                        "marker_ids": ParameterValue(
                            LaunchConfiguration("marker_ids"),
                            value_type=list,
                        ),
                    },
                ],
            ),
        ]
    )
