# Franka FM ArUco workspace mask

This package subscribes to the raw side RealSense image and publishes raw and
JPEG-compressed output. In `mask` mode, it detects four configured ArUco
markers and blacks out pixels outside their polygon. In `warp` mode, it
rectifies the workspace to a square using four or more marker correspondences.
Either mode waits for all configured tags to be visible together, publishing
black frames until calibration succeeds, and retains its calibration for the
life of the node.

The mask node does not control the robot and does not alter either RealSense
camera stream. It defaults to these topics:

| Purpose | Topic |
|---|---|
| Input side camera | `/camera/side_camera/color/image_raw` |
| Masked raw preview | `/workspace_mask/side_camera/color/image_raw` |
| Masked CRISP feed | `/workspace_mask/side_camera/color/image_raw/compressed` |

Set marker IDs in `config/workspace_mask.yaml` and use the same dictionary as
the printed tags. In mask mode, IDs must be in clockwise boundary order. In
warp mode, each ID corresponds positionally to one pair in `anchor_points`.

## 224x224 perspective warp

Select warp mode to publish a square, rectified workspace image:

```bash
ros2 launch franka_fm_workspace_mask workspace_mask.launch.py \
  mode:=warp \
  output_topic:=/workspace_warp/side_camera/color/image_raw \
  output_size:=224
```

The default four marker IDs map to the four output corners. To use more than
four anchors, configure `marker_ids` and the matching flat `anchor_points`
array in `config/workspace_mask.yaml`. Each pair is a normalized `(x, y)`
location on the desired square output, in the same order as its marker ID.
Coordinates must be in the range 0–1. For example, an anchor at the center is
`0.5, 0.5`. Ensure each tag is placed at the corresponding known position on
the workspace plane. The node estimates a homography using RANSAC once all
configured tags are visible together, then publishes 224×224 images.

For recording, use the matching CRISP environment
`franka_fm_real_aruco_warp`, which subscribes to
`/workspace_warp/side_camera/color/image_raw` and leaves the wrist feed alone.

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

Preview the output with `rqt_image_view` on
`/workspace_mask/side_camera/color/image_raw`. Check that the entire desired
workspace remains visible and the outside is black before recording.

The ROS node and the Pixi recorder must use the same `ROS_DOMAIN_ID`. This
repository configures both Docker and Pixi to use domain `100`.
