"""Tests for 4+ anchor perspective-warp configuration validation."""

import pytest

from franka_fm_workspace_mask.aruco_workspace_mask import ArucoWorkspaceMaskNode


def test_warp_accepts_more_than_four_unique_marker_ids():
    """Warp mode accepts additional anchors while polygon mode remains four-tag."""
    ArucoWorkspaceMaskNode._validate_marker_ids([0, 1, 2, 3, 4], "warp")

    with pytest.raises(ValueError, match="mask mode requires exactly four"):
        ArucoWorkspaceMaskNode._validate_marker_ids([0, 1, 2, 3, 4], "mask")


def test_warp_requires_one_normalized_destination_pair_per_marker():
    """Validate destination correspondence count and normalized coordinates."""
    ArucoWorkspaceMaskNode._validate_anchor_points(
        [0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 0.5, 0.5],
        marker_count=5,
    )

    with pytest.raises(ValueError, match="one normalized"):
        ArucoWorkspaceMaskNode._validate_anchor_points(
            [0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 0.0, 1.0],
            marker_count=5,
        )

    with pytest.raises(ValueError, match="values from 0 to 1"):
        ArucoWorkspaceMaskNode._validate_anchor_points(
            [0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.5, 1.2],
            marker_count=5,
        )
