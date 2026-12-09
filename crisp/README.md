# CRISP / Pixi setup

This guide prepares the host environment for CRISP. Run these steps **outside Docker**: Pixi provides its own RoboStack ROS 2 installation. For robot package configuration, see [Franka FM bringup](../src/franka_fm_bringup/README.md); for the launch and recording sequence, use the [root recording workflow](../README.md#dataset-recording-workflow-with-real-hw).

## 1. Configure networking

Complete the [shared Cyclone DDS configuration](../README.md#configure-the-shared-cyclone-dds-network-interface-before-starting-shells) before entering Pixi. The activation script [`scripts/set_env.sh`](scripts/set_env.sh) sets `ROS_DOMAIN_ID=100`, `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, and `CYCLONEDDS_URI` to the shared XML file. Docker must use the same domain and middleware.

## 2. Install Pixi and clone the dependency

Install Pixi on the host:

```bash
curl -fsSL https://pixi.sh/install.sh | sh
```

Open a new host terminal after installation. From the repository root:

```bash
cd crisp
git clone https://github.com/learnsyslab/crisp_gym.git
```

Skip the clone if `crisp/crisp_gym` already exists. The remaining setup commands start from `crisp/`.

## 3. Activate and verify the environment

```bash
pixi shell -e jazzy-lerobot
```

The first activation installs the dependencies, requiring approximately 13 GB. In the activated shell, verify both imports:

```bash
python -c "import crisp_gym"
python -c "import crisp_py"
```

Both commands should exit without errors. Activate this environment separately in every host terminal used for CRISP.

## 4. Apply the recording patch and install environment configs

From `crisp/`, copy the supplied recording patch and environment configurations:

```bash
cp patches/record_functions.py crisp_gym/crisp_gym/record/record_functions.py
cp patches/lerobot_features.py crisp_gym/crisp_gym/util/lerobot_features.py
cp src/config/envs/franka_fm_real.yaml crisp_gym/crisp_gym/config/envs/
cp src/config/envs/franka_fm_real_aruco.yaml crisp_gym/crisp_gym/config/envs/
cp src/config/envs/franka_fm_real_aruco_warp.yaml crisp_gym/crisp_gym/config/envs/
cp src/config/envs/franka_fm_sim.yaml crisp_gym/crisp_gym/config/envs/
cp src/config/envs/franka_fm_no_cameras.yaml crisp_gym/crisp_gym/config/envs/
```

The patch fixes streamed teleoperation's gripper access. These commands replace the corresponding files in the local `crisp_gym` checkout; repeat the relevant copy after changing a source configuration.

| Environment | Intended use |
|---|---|
| `franka_fm_real` | Real robot with wrist and side cameras; can also apply the inline CRISP mask when configured |
| `franka_fm_real_aruco` | Real robot with side camera sourced from the ArUco mask node |
| `franka_fm_real_aruco_warp` | Real robot with side camera rectified to a 224×224 square |
| `franka_fm_sim` | Simulation with cameras |
| `franka_fm_no_cameras` | Real robot without cameras |

### Side-camera workspace mask

The standalone ROS package
[`franka_fm_workspace_mask`](../src/franka_fm_workspace_mask/README.md) subscribes
to the side RealSense feed and publishes a separately masked feed. It needs all
four tags visible together once; after calibration it keeps that polygon even
when a tag is covered. Until calibration completes it publishes black frames.
The wrist feed is unchanged.

To detect the printed IDs and save them to both the real environment config
and ROS node parameters, start the cameras, activate the Pixi
`jazzy-lerobot` environment, and run from `crisp/`:

```bash
python src/scripts/calibrate_aruco_workspace.py --write-config
```

Click a tag in the preview and press `1` through `4` to assign positions
clockwise around the field boundary, starting at any corner. Press `s` to write
the four unique IDs; `r` resets and `q` quits. Review
`src/config/envs/franka_fm_real.yaml` and
`../src/franka_fm_workspace_mask/config/workspace_mask.yaml` after saving.

After calibration, rebuild `franka_fm_workspace_mask` in Docker so the updated
marker parameters are installed. Launch the mask node after the RealSense
cameras, and inspect `/workspace_mask/side_camera/color/image_raw` with
`rqt_image_view` before recording. Use the `franka_fm_real_aruco` environment
with `record_teleop.py --env-config franka_fm_real_aruco`; its side-camera
feature reads the node's compressed output while its wrist-camera feature
continues reading the original camera.

### Square warped workspace feed

The same ROS node can instead project the workspace onto a square 224×224
image using OpenCV's perspective transform. Start it with:

```bash
ros2 launch franka_fm_workspace_mask workspace_mask.launch.py \
  mode:=warp \
  output_topic:=/workspace_warp/side_camera/color/image_raw \
  output_size:=224
```

By default, the four configured marker IDs map to the four output corners.
For five or more anchors, set `marker_ids` in
`src/franka_fm_workspace_mask/config/workspace_mask.yaml` to the anchor IDs in
order, and set `anchor_points` to one flat list of normalized `x, y` pairs in
the same order. Coordinates range from `0.0` to `1.0`; for example, a point at
the output center is `(0.5, 0.5)`. Each physical anchor needs its corresponding
position on the desired square plane. The warp uses all detected
correspondences with RANSAC and is calibrated once per node start. Inspect the
224×224 output and tune the destination points before recording with
`--env-config franka_fm_real_aruco_warp`.

## 5. Build the teleoperation workspace

In the activated Pixi shell, from `crisp/`:

```bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

In every new Pixi shell that will launch `crisp_teleop`, source `crisp/ros2_ws/install/setup.bash` before launching the node. Configure the gamepad using the [teleoperation configuration](../src/franka_fm_bringup/README.md#teleoperation) before recording.

Setup is complete. Continue with the [dataset recording workflow](../README.md#dataset-recording-workflow-with-real-hw) or the separate [upload, inference, and training guide](docs/workflows.md).
