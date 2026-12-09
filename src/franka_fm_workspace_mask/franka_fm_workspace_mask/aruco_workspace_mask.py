"""Publish a side-camera image masked to a polygon defined by ArUco markers."""

from __future__ import annotations

from collections.abc import Callable

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge, CvBridgeError
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, Image

from franka_fm_workspace_mask.aruco_detector import (
    MarkerCenters,
    make_aruco_detector,
)


class ArucoWorkspaceMaskNode(Node):
    """Mask a raw RGB camera feed and publish raw and JPEG-compressed outputs."""

    def __init__(self) -> None:
        """Create image subscriptions and publishers from ROS parameters."""
        super().__init__("aruco_workspace_mask")
        input_topic = self.declare_parameter(
            "input_topic", "/camera/side_camera/color/image_raw"
        ).value
        output_topic = self.declare_parameter(
            "output_topic", "/workspace_mask/side_camera/color/image_raw"
        ).value
        marker_ids = list(self.declare_parameter("marker_ids", [0, 1, 2, 3]).value)
        dictionary_name = self.declare_parameter("dictionary_name", "DICT_4X4_50").value
        jpeg_quality = self.declare_parameter("jpeg_quality", 90).value
        mode = self.declare_parameter("mode", "mask").value
        output_size = self.declare_parameter("output_size", 224).value
        anchor_points = list(
            self.declare_parameter(
                "anchor_points",
                [0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0],
            ).value
        )

        if mode not in ("mask", "warp"):
            raise ValueError("mode must be either 'mask' or 'warp'.")
        self._validate_marker_ids(marker_ids, mode)
        if (
            not isinstance(input_topic, str)
            or not input_topic
            or not isinstance(output_topic, str)
            or not output_topic
        ):
            raise ValueError(
                "input_topic and output_topic must be non-empty ROS topic names."
            )
        if input_topic == output_topic:
            raise ValueError(
                "input_topic and output_topic must differ to prevent feedback."
            )
        if (
            isinstance(output_size, bool)
            or not isinstance(output_size, int)
            or output_size <= 0
        ):
            raise ValueError("output_size must be a positive integer.")
        if (
            isinstance(jpeg_quality, bool)
            or not isinstance(jpeg_quality, int)
            or not 1 <= jpeg_quality <= 100
        ):
            raise ValueError("jpeg_quality must be an integer from 1 through 100.")
        if mode == "warp":
            self._validate_anchor_points(anchor_points, len(marker_ids))

        self._mode = mode
        self._output_size = output_size
        self._marker_ids = tuple(marker_ids)
        self._anchor_points = np.asarray(anchor_points, dtype=np.float32).reshape(-1, 2)
        self._jpeg_quality = int(jpeg_quality)
        self._polygon: np.ndarray | None = None
        self._homography: np.ndarray | None = None
        self._bridge = CvBridge()
        self._invalid_polygon_reported = False
        self._detector: Callable[[np.ndarray], MarkerCenters] = make_aruco_detector(
            dictionary_name
        )

        self._raw_publisher = self.create_publisher(
            Image, output_topic, qos_profile_sensor_data
        )
        self._compressed_publisher = self.create_publisher(
            CompressedImage, f"{output_topic}/compressed", qos_profile_sensor_data
        )
        self._subscription = self.create_subscription(
            Image,
            input_topic,
            self._image_callback,
            qos_profile_sensor_data,
        )
        self.get_logger().info(
            f"Masking {input_topic} to {output_topic} using marker IDs "
            f"{list(self._marker_ids)} ({dictionary_name}), mode={self._mode}; "
            "waiting for all configured tags."
        )

    @staticmethod
    def _validate_marker_ids(marker_ids: list[int], mode: str) -> None:
        if (
            len(marker_ids) < 4
            or (mode == "mask" and len(marker_ids) != 4)
            or len(set(marker_ids)) != len(marker_ids)
            or any(
                isinstance(marker_id, bool)
                or not isinstance(marker_id, int)
                or marker_id < 0
                for marker_id in marker_ids
            )
        ):
            raise ValueError(
                "marker_ids must contain at least four unique non-negative integers; "
                "mask mode requires exactly four."
            )

    @staticmethod
    def _validate_anchor_points(anchor_points: list[float], marker_count: int) -> None:
        if len(anchor_points) != marker_count * 2:
            raise ValueError(
                "warp mode requires one normalized (x, y) anchor point for every marker ID."
            )
        if any(
            isinstance(coordinate, bool)
            or not isinstance(coordinate, (int, float))
            or not np.isfinite(coordinate)
            or not 0.0 <= coordinate <= 1.0
            for coordinate in anchor_points
        ):
            raise ValueError(
                "anchor_points coordinates must be finite normalized values from 0 to 1."
            )

    def _image_callback(self, message: Image) -> None:
        try:
            image = self._bridge.imgmsg_to_cv2(message, desired_encoding="rgb8")
        except CvBridgeError as error:
            self.get_logger().error(f"Could not convert camera image: {error}")
            return

        needs_calibration = (
            self._polygon is None if self._mode == "mask" else self._homography is None
        )
        if needs_calibration:
            self._calibrate(image)
        if self._mode == "warp" and self._homography is not None:
            masked = cv2.warpPerspective(
                image,
                self._homography,
                (self._output_size, self._output_size),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(0, 0, 0),
            )
        elif self._mode == "mask" and self._polygon is not None:
            mask = np.zeros(image.shape[:2], dtype=np.uint8)
            cv2.fillPoly(mask, [self._polygon], 255)
            masked = cv2.bitwise_and(image, image, mask=mask)
        else:
            masked = np.zeros_like(image)

        output = self._bridge.cv2_to_imgmsg(masked, encoding="rgb8")
        output.header = message.header
        self._raw_publisher.publish(output)
        self._publish_compressed(masked, message)

    def _calibrate(self, image: np.ndarray) -> None:
        centers = self._detector(image)
        if not all(marker_id in centers for marker_id in self._marker_ids):
            return

        source_points = np.asarray(
            [centers[marker_id] for marker_id in self._marker_ids], dtype=np.float32
        )
        if self._mode == "warp":
            self._calibrate_warp(source_points)
            return

        polygon = source_points
        if not np.all(np.isfinite(polygon)) or not self._is_convex(polygon):
            if not self._invalid_polygon_reported:
                self.get_logger().error(
                    "Detected marker centers do not form a valid convex polygon in the "
                    "configured order. Check marker IDs and clockwise ordering."
                )
                self._invalid_polygon_reported = True
            return

        self._polygon = np.rint(polygon).astype(np.int32)
        self.get_logger().info(
            f"Workspace mask calibrated from marker IDs {list(self._marker_ids)}."
        )

    def _calibrate_warp(self, source_points: np.ndarray) -> None:
        destination_points = self._anchor_points * (self._output_size - 1)
        homography, inliers = cv2.findHomography(
            source_points,
            destination_points,
            method=cv2.RANSAC,
            ransacReprojThreshold=3.0,
        )
        if (
            homography is None
            or inliers is None
            or int(inliers.sum()) < 4
            or not np.all(np.isfinite(homography))
        ):
            if not self._invalid_polygon_reported:
                self.get_logger().error(
                    "Could not estimate a valid workspace homography from the configured "
                    "ArUco anchors and anchor_points. Check their ordering and coordinates."
                )
                self._invalid_polygon_reported = True
            return

        self._homography = homography
        self.get_logger().info(
            f"Workspace warp calibrated from {len(self._marker_ids)} ArUco anchors; "
            f"publishing {self._output_size}x{self._output_size} images."
        )

    @staticmethod
    def _is_convex(polygon: np.ndarray) -> bool:
        edges = np.roll(polygon, -1, axis=0) - polygon
        following_edges = np.roll(edges, -1, axis=0)
        cross_products = (
            edges[:, 0] * following_edges[:, 1] - edges[:, 1] * following_edges[:, 0]
        )
        return bool(np.all(cross_products > 0) or np.all(cross_products < 0))

    def _publish_compressed(self, image: np.ndarray, source: Image) -> None:
        bgr_image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        success, encoded = cv2.imencode(
            ".jpg",
            bgr_image,
            [cv2.IMWRITE_JPEG_QUALITY, self._jpeg_quality],
        )
        if not success:
            self.get_logger().error("OpenCV failed to JPEG-encode a masked image.")
            return

        message = CompressedImage()
        message.header = source.header
        message.format = "jpeg"
        message.data = encoded.tobytes()
        self._compressed_publisher.publish(message)


def main(args: list[str] | None = None) -> None:
    """Run the ArUco workspace mask node."""
    rclpy.init(args=args)
    node: ArucoWorkspaceMaskNode | None = None
    try:
        node = ArucoWorkspaceMaskNode()
        rclpy.spin(node)
    except (RuntimeError, ValueError) as error:
        if node is not None:
            node.get_logger().fatal(str(error))
        else:
            print(f"Could not start ArUco workspace mask node: {error}")
        raise
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
