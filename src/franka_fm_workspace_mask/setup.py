from glob import glob
from setuptools import find_packages, setup


package_name = "franka_fm_workspace_mask"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.launch.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Franka FM maintainers",
    maintainer_email="iikka.ojanpera@outlook.com",
    description="Mask side-camera images to an ArUco-defined workspace polygon.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "aruco_workspace_mask = franka_fm_workspace_mask.aruco_workspace_mask:main",
        ],
    },
)
