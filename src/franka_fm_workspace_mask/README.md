# Franka FM ArUco workspace mask

This package subscribes to the raw side RealSense image, detects four configured
ArUco markers, and masks every pixel outside their polygon. It publishes both
raw and JPEG-compressed masked images. Until all four tags are detected together
for the first time, it publishes black frames. It retains the calibrated
polygon for the lifetime of the node, so a tag can be covered later without
moving the boundary.

The mask node does not control the robot and does not alter either RealSense
camera stream. It defaults to these topics:

| Purpose | Topic |
|---|---|
| Input side camera | `/camera/side_camera/color/image_raw` |
| Masked raw preview | `/workspace_mask/side_camera/color/image_raw` |
| Masked CRISP feed | `/workspace_mask/side_camera/color/image_raw/compressed` |

Set marker IDs in `config/workspace_mask.yaml` or override them at launch. IDs
must be in clockwise boundary order and use the same dictionary as the printed
tags.

The real camera launch in this repository uses RealSense names `wrist_camera`
and `side_camera` with serial suffixes `_051122073420` and `_845112071321`,
respectively, at `640x480x30`.

## Build and run

In the ROS 2 Jazzy workspace:

```bash
cd /ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-up-to franka_fm_workspace_mask
source install/setup.bash
ros2 launch franka_fm_workspace_mask workspace_mask.launch.py
```

To pass IDs directly:

```bash
ros2 launch franka_fm_workspace_mask workspace_mask.launch.py \
  'marker_ids:=[14, 3, 8, 21]'
```

Preview the output with `rqt_image_view` on
`/workspace_mask/side_camera/color/image_raw`. Check that the entire desired
workspace remains visible and the outside is black before recording.

The ROS node and the Pixi recorder must use the same `ROS_DOMAIN_ID`. This
repository configures both Docker and Pixi to use domain `100`.
