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
                "mode",
                default_value="mask",
                description="Output mode: mask or warp to a square image.",
            ),
            DeclareLaunchArgument(
                "output_size",
                default_value="224",
                description="Square output edge length in warp mode.",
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
                        "mode": LaunchConfiguration("mode"),
                        "output_size": ParameterValue(
                            LaunchConfiguration("output_size"),
                            value_type=int,
                        ),
                    },
                ],
            ),
        ]
    )
