"""Mathematical models and vector displacement functions for 3D crochet and knitted surfaces.

Provides vectorized NumPy implementations for:
1. `jersey` (Ponto Meia / Stockinette V-Stitch)
2. `cable` (Trança Suíça / Braided Cable Knit)
3. `basketweave` (Cestaria / Wicker Over-and-Under Ribbon Weave)
Together with PCHIP spline evaluation and support-free FDM overhang clamping.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def pchip_monotone_spline(z_points: np.ndarray, r_points: np.ndarray, z_eval: np.ndarray) -> np.ndarray:
    """Evaluate a Piecewise Cubic Hermite Interpolating Polynomial (PCHIP) without overshoot."""
    n = len(z_points)
    if n < 2:
        return np.full_like(z_eval, r_points[0] if n == 1 else 40.0)
    if n == 2:
        return np.interp(z_eval, z_points, r_points)

    # Sort input by z
    order = np.argsort(z_points)
    x = z_points[order].astype(float)
    y = r_points[order].astype(float)

    h = np.diff(x)
    # Avoid zero division on duplicate z
    h = np.where(h == 0.0, 1e-6, h)
    delta = np.diff(y) / h

    d = np.zeros(n, dtype=float)
    # Standard PCHIP derivative weighting (Fritsch-Carlson / Brodlie formula)
    for i in range(1, n - 1):
        if delta[i - 1] * delta[i] > 0.0:
            w1 = 2.0 * h[i] + h[i - 1]
            w2 = h[i] + 2.0 * h[i - 1]
            d[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i])
        else:
            d[i] = 0.0

    # Endpoints slopes
    d[0] = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
    if d[0] * delta[0] <= 0.0:
        d[0] = 0.0
    elif (delta[0] * delta[1] < 0.0) and (abs(d[0]) > abs(3.0 * delta[0])):
        d[0] = 3.0 * delta[0]

    d[-1] = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
    if d[-1] * delta[-1] <= 0.0:
        d[-1] = 0.0
    elif (delta[-1] * delta[-2] < 0.0) and (abs(d[-1]) > abs(3.0 * delta[-1])):
        d[-1] = 3.0 * delta[-1]

    # Evaluate Hermite cubics
    idx = np.searchsorted(x, z_eval) - 1
    idx = np.clip(idx, 0, n - 2)

    x_l = x[idx]
    x_r = x[idx + 1]
    y_l = y[idx]
    y_r = y[idx + 1]
    d_l = d[idx]
    d_r = d[idx + 1]
    h_seg = x_r - x_l
    h_seg = np.where(h_seg == 0.0, 1e-6, h_seg)

    t = (z_eval - x_l) / h_seg
    t = np.clip(t, 0.0, 1.0)
    t2 = t * t
    t3 = t2 * t

    h00 = 2.0 * t3 - 3.0 * t2 + 1.0
    h10 = t3 - 2.0 * t2 + t
    h01 = -2.0 * t3 + 3.0 * t2
    h11 = t3 - t2

    return h00 * y_l + h10 * h_seg * d_l + h01 * y_r + h11 * h_seg * d_r


def jersey_displacement(
    theta: np.ndarray,
    z: np.ndarray,
    n_u: int,
    n_v: int,
    height: float,
    relief_depth: float,
) -> np.ndarray:
    """Compute Jersey (Stockinette / V-stitch) displacement map.
    
    Creates rows of interlocking V-shaped stitches with alternating loop overlap.
    """
    phase_u = theta * n_u
    wavelength_z = height / max(1, n_v)
    phase_v = (z / wavelength_z) * (2.0 * np.pi)

    # Offset every second horizontal row by half a stitch (brick layout)
    row_idx = np.floor(z / wavelength_z).astype(int)
    phase_u_offset = phase_u + (row_idx % 2) * np.pi

    # Characteristic V-stitch: primary V-trough + upper loop arch
    v_stitch = np.cos(phase_u_offset) * np.sin(phase_v) - 0.28 * np.cos(2.0 * phase_u_offset)

    # Add yarn strand roundness profile
    yarn_crest = 0.35 * np.cos(phase_v * 2.0)
    disp = (v_stitch + yarn_crest) * (relief_depth * 0.75)
    return disp


def cable_knit_displacement(
    theta: np.ndarray,
    z: np.ndarray,
    n_u: int,
    n_v: int,
    height: float,
    relief_depth: float,
) -> np.ndarray:
    """Compute Cable Knit (Trança Suíça) displacement map.
    
    Generates thick vertical rope cables that intertwine with prominent cast shadows and ribs.
    """
    n_cables = max(4, n_u // 2)
    cable_width_rad = (2.0 * np.pi) / n_cables
    wavelength_z = height / max(1, (n_v // 3))

    # Angle within current cable sector [-pi, pi]
    sector = (theta % cable_width_rad) / cable_width_rad  # [0, 1]
    rel_u = (sector - 0.5) * 2.0  # [-1, 1]

    phase_z = (z / wavelength_z) * (2.0 * np.pi)

    # Two intertwined strands oscillating in opposite horizontal directions
    strand1_u = 0.42 * np.sin(phase_z)
    strand2_u = -0.42 * np.sin(phase_z)

    # Which strand is on top (crossing in front)
    is_strand1_top = np.cos(phase_z)

    dist1 = np.abs(rel_u - strand1_u)
    dist2 = np.abs(rel_u - strand2_u)

    # Strand cross-section profiles (Gaussian bell curves)
    profile1 = np.exp(-((dist1 / 0.38) ** 2))
    profile2 = np.exp(-((dist2 / 0.38) ** 2))

    # Modulate vertical height based on strand crossing order
    depth1 = profile1 * (0.65 + 0.35 * is_strand1_top)
    depth2 = profile2 * (0.65 - 0.35 * is_strand1_top)

    # Between-cable recessed rib groove
    rib_groove = -0.35 * np.exp(-(((np.abs(rel_u) - 1.0) / 0.22) ** 2))

    cable_relief = np.maximum(depth1, depth2) + rib_groove
    return cable_relief * relief_depth


def basketweave_displacement(
    theta: np.ndarray,
    z: np.ndarray,
    n_u: int,
    n_v: int,
    height: float,
    relief_depth: float,
) -> np.ndarray:
    """Compute Basketweave (Cestaria) displacement map.
    
    Alternates horizontal and vertical woven ribbon patches with realistic over-and-under curvature.
    """
    block_u_rad = (2.0 * np.pi) / max(4, n_u)
    block_h_mm = height / max(4, n_v)

    u_idx = np.floor(theta / block_u_rad).astype(int)
    v_idx = np.floor(z / block_h_mm).astype(int)

    is_horizontal = ((u_idx + v_idx) % 2) == 0

    local_u = (theta % block_u_rad) / block_u_rad  # [0, 1]
    local_v = (z % block_h_mm) / block_h_mm      # [0, 1]

    # Arch profile across ribbon width
    u_arch = np.sin(local_u * np.pi)
    v_arch = np.sin(local_v * np.pi)

    # Over-and-under height modulation
    disp = np.where(
        is_horizontal,
        (u_arch ** 0.8) * 0.85 + 0.15 * np.cos(local_v * 4.0 * np.pi),
        (v_arch ** 0.8) * 0.85 + 0.15 * np.cos(local_u * 4.0 * np.pi),
    )

    # Subtle seam depression between adjacent blocks
    edge_gap_u = np.sin(local_u * np.pi)
    edge_gap_v = np.sin(local_v * np.pi)
    border_cut = np.minimum(edge_gap_u, edge_gap_v)
    border_factor = np.clip(border_cut / 0.12, 0.0, 1.0)

    return (disp * border_factor - 0.15) * relief_depth


def clamp_support_free_slopes(
    displacement_grid: np.ndarray,
    dz: float,
    max_slope_deg: float = 46.0,
) -> np.ndarray:
    """Clamp vertical gradient so overhangs never exceed the safe support-free FDM limit."""
    max_slope = math.tan(math.radians(max_slope_deg))
    max_dz_step = max_slope * max(1e-4, dz)

    clamped = displacement_grid.copy()
    rows, cols = clamped.shape

    # Forward vertical pass: limit slope relative to previous row
    for r in range(1, rows):
        diff = clamped[r, :] - clamped[r - 1, :]
        clamped[r, :] = clamped[r - 1, :] + np.clip(diff, -max_dz_step, max_dz_step)

    # Backward vertical pass: limit slope relative to next row
    for r in range(rows - 2, -1, -1):
        diff = clamped[r, :] - clamped[r + 1, :]
        clamped[r, :] = clamped[r + 1, :] + np.clip(diff, -max_dz_step, max_dz_step)

    return clamped


def _segment_dist_2d(
    px: np.ndarray,
    py: np.ndarray,
    ax: float,
    ay: float,
    bx: float,
    by: float,
) -> np.ndarray:
    """Vectorized Euclidean distance from 2D points (px, py) to segment (ax, ay)-(bx, by)."""
    vx = bx - ax
    vy = by - ay
    denom = vx * vx + vy * vy
    t = np.clip(((px - ax) * vx + (py - ay) * vy) / max(denom, 1e-9), 0.0, 1.0)
    dx = px - (ax + t * vx)
    dy = py - (ay + t * vy)
    return np.sqrt(dx * dx + dy * dy)


def amigurumi_cell_displacement(
    cu: np.ndarray,
    cv: np.ndarray,
    relief_depth: float,
) -> np.ndarray:
    """Open, rounded V strands, with depth measured in millimeters.

    Neighbouring cells participate in the distance field so wrapping a row
    cannot introduce a step. Narrow sections preserve the space between arms;
    broad Gaussian unions used to fill that space and read as swollen bumps.
    """
    left = np.full_like(cu, np.inf, dtype=np.float64)
    right = left.copy()
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1):
            left = np.minimum(left, _segment_dist_2d(cu + du, cv + dv, .18, .90, .48, .08))
            right = np.minimum(right, _segment_dist_2d(cu + du, cv + dv, .82, .90, .52, .08))
    a = np.exp(-0.5 * (left / .10) ** 2)
    b = np.exp(-0.5 * (right / .10) ** 2)
    ridge = 1.0 - (1.0 - a) * (1.0 - b)
    return (ridge - .2) * relief_depth


def amigurumi_displacement(
    theta: np.ndarray,
    z: np.ndarray,
    n_u: int,
    n_v: int,
    height: float,
    relief_depth: float,
) -> np.ndarray:
    """Compute Amigurumi V-knit displacement in cylindrical (theta, z) coordinates."""
    cu = ((theta / (2.0 * np.pi)) * max(1, n_u)) % 1.0
    wavelength_z = max(1e-4, height / max(1, n_v))
    cv = (z / wavelength_z) % 1.0
    return amigurumi_cell_displacement(cu, cv, relief_depth)


def evaluate_crochet_displacement(
    theta: np.ndarray,
    z: np.ndarray,
    params: dict[str, Any],
) -> np.ndarray:
    """Evaluate stitch displacement map according to configured stitch type."""
    st = params.get("stitch_type", "amigurumi")
    n_u = int(params.get("stitch_density_u", 20))
    n_v = int(params.get("stitch_density_v", 28))
    height = float(params.get("height_mm", 120.0))
    depth = float(params.get("relief_depth_mm", .5))

    if st == "amigurumi":
        return amigurumi_displacement(theta, z, n_u, n_v, height, depth)
    elif st == "jersey":
        return jersey_displacement(theta, z, n_u, n_v, height, depth)
    elif st == "basketweave":
        return basketweave_displacement(theta, z, n_u, n_v, height, depth)
    else:  # "cable" default
        return cable_knit_displacement(theta, z, n_u, n_v, height, depth)


def _metric_stitch_displacement(
    u_mm: np.ndarray,
    v_mm: np.ndarray,
    pitch_u: float,
    pitch_v: float,
    stitch_type: str,
    depth: float,
) -> np.ndarray:
    """Evaluate stitch displacement in physical millimeter coordinates (u_mm, v_mm)."""
    cu = (u_mm / pitch_u) % 1.0
    cv = (v_mm / pitch_v) % 1.0
    if stitch_type == "amigurumi":
        return amigurumi_cell_displacement(cu, cv, depth)
    if stitch_type == "jersey":
        row_idx = np.floor(v_mm / pitch_v).astype(int)
        pu = cu * (2.0 * np.pi) + (row_idx % 2) * np.pi
        pv = cv * (2.0 * np.pi)
        v_st = np.cos(pu) * np.sin(pv) - 0.28 * np.cos(2.0 * pu)
        return (v_st + 0.35 * np.cos(pv * 2.0)) * (depth * 0.75)
    if stitch_type == "basketweave":
        u_idx = np.floor(u_mm / pitch_u).astype(int)
        v_idx = np.floor(v_mm / pitch_v).astype(int)
        horiz = ((u_idx + v_idx) % 2) == 0
        u_arch = np.sin(cu * np.pi)
        v_arch = np.sin(cv * np.pi)
        disp = np.where(
            horiz,
            (u_arch ** 0.8) * 0.85 + 0.15 * np.cos(cv * 4.0 * np.pi),
            (v_arch ** 0.8) * 0.85 + 0.15 * np.cos(cu * 4.0 * np.pi),
        )
        border = np.clip(np.minimum(u_arch, v_arch) / 0.12, 0.0, 1.0)
        return (disp * border - 0.15) * depth
    # cable
    phase_u = cu * (2.0 * np.pi)
    phase_v = cv * (2.0 * np.pi)
    braid_a = 0.5 + 0.5 * np.cos(phase_u - np.sin(phase_v) * 0.95)
    braid_b = 0.5 + 0.5 * np.cos(phase_u + np.sin(phase_v) * 0.95 + np.pi)
    rib = 0.35 * np.cos(phase_u * 2.0)
    return (np.maximum(braid_a, braid_b) + rib * 0.45 - 0.3) * depth


def evaluate_organic_displacement(
    verts: np.ndarray,
    normals: np.ndarray,
    params: dict[str, Any],
) -> np.ndarray:
    """Triplanar normal-weighted stitch displacement for organic 3D characters and objects."""
    st = params.get("stitch_type", "amigurumi")
    yarn = float(params.get("yarn_diameter_mm", 2.0))
    density_scale = 20.0 / max(8.0, float(params.get("stitch_density_u", 20)))
    pitch_u = max(1.4, yarn * 1.15 * density_scale)
    # The supplied knitted reindeer has wider, shorter cells (about 3.2 x
    # 2.3 mm on a head patch). Keep our smaller pitch/low depth, use its aspect.
    row_aspect = .72 if st == "amigurumi" else 1.05
    min_pitch_v = 1. if st == "amigurumi" else 1.4
    pitch_v = max(min_pitch_v, pitch_u * row_aspect * (28.0 / max(8.0, float(params.get("stitch_density_v", 28)))))
    depth = float(params.get("relief_depth_mm", .5))

    nw = np.abs(normals.astype(np.float64)) ** 4
    w_sum = np.maximum(nw.sum(axis=1, keepdims=True), 1e-8)
    nw /= w_sum

    x, y, z = verts[:, 0].astype(np.float64), verts[:, 1].astype(np.float64), verts[:, 2].astype(np.float64)
    dx = _metric_stitch_displacement(y, z, pitch_u, pitch_v, st, depth)
    dy = _metric_stitch_displacement(x, z, pitch_u, pitch_v, st, depth)
    dz = _metric_stitch_displacement(x, y, pitch_u, pitch_v, st, depth)
    return nw[:, 0] * dx + nw[:, 1] * dy + nw[:, 2] * dz
