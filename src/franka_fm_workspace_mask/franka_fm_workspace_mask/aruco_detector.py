"""OpenCV ArUco helpers shared by the mask node and calibration preview."""

from collections.abc import Callable

import cv2
import numpy as np


MarkerCenters = dict[int, tuple[float, float]]


def make_aruco_detector(
    dictionary_name: str,
) -> Callable[[np.ndarray], MarkerCenters]:
    """Create a detector returning each visible marker ID and image center."""
    aruco = getattr(cv2, "aruco", None)
    if aruco is None:
        raise RuntimeError(
            "OpenCV ArUco is unavailable. Install an opencv-contrib build "
            "with the cv2.aruco module."
        )
    if not hasattr(aruco, dictionary_name):
        raise ValueError(f"Unknown ArUco dictionary: {dictionary_name}")

    dictionary = aruco.getPredefinedDictionary(getattr(aruco, dictionary_name))
    if hasattr(aruco, "ArucoDetector"):
        detector = aruco.ArucoDetector(dictionary, aruco.DetectorParameters())

        def detect(image: np.ndarray) -> MarkerCenters:
            corners, ids, _ = detector.detectMarkers(
                cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
            )
            return centers_by_id(corners, ids)

        return detect

    parameters = aruco.DetectorParameters_create()

    def detect_legacy(image: np.ndarray) -> MarkerCenters:
        corners, ids, _ = aruco.detectMarkers(
            cv2.cvtColor(image, cv2.COLOR_RGB2GRAY),
            dictionary,
            parameters=parameters,
        )
        return centers_by_id(corners, ids)

    return detect_legacy


def centers_by_id(corners: list[np.ndarray], ids: np.ndarray | None) -> MarkerCenters:
    """Return each detected tag's center in image pixel coordinates."""
    if ids is None:
        return {}
    return {
        int(marker_id): tuple(
            np.asarray(marker_corners).reshape(4, 2).mean(axis=0).tolist()
        )
        for marker_corners, marker_id in zip(corners, ids.flatten(), strict=True)
    }
