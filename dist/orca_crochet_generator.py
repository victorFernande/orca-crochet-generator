# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy>=1.26"]
#
# [tool.orcaslicer.plugin]
# name = "Orca Crochet Studio"
# description = "Apply a crochet-inspired relief to selected surfaces of an active-plate object, with explicit preview and preserved material colors."
# author = "Orca Crochet Studio"
# version = "1.5.0"
# ///

from __future__ import annotations

import sys as _orca_init_sys
import types as _orca_init_types
if __name__ not in _orca_init_sys.modules:
    _orca_init_sys.modules[__name__] = _orca_init_types.ModuleType(__name__)

# ===========================================================================
# MODULE: crochet_studio.schema
# ===========================================================================

"""Parametric schema and validation definitions for Orca Crochet Studio.

Enforces watertight 2-manifold geometric bounds, support-free slope limits,
multi-material AMS slot bindings, and slicer mechanical presets for 3D printed
crochet, knit, and woven models.
"""

pass  # [bundled] hoisted __future__ import

import copy
import math
from typing import Any

SCHEMA_VERSION: str = "1.5.0"

VALID_STUDIO_MODES: frozenset[str] = frozenset({"generator", "modifier"})
VALID_STITCH_TYPES: frozenset[str] = frozenset({"amigurumi", "jersey", "cable", "basketweave"})
VALID_MAPPING_MODES: frozenset[str] = frozenset({"organic", "cylindrical"})
VALID_SHAPE_TYPES: frozenset[str] = frozenset({"cylinder", "vase_pchip", "cone_planter"})
VALID_RIM_STYLES: frozenset[str] = frozenset({"rolled", "ribbed", "plain"})
VALID_EXPORT_TARGETS: frozenset[str] = frozenset({"model_only", "model_with_saucer", "saucer_only"})

DEFAULT_PARAMS: dict[str, Any] = {
    "name": "Modelo_Importado",
    "studio_mode": "modifier",
    "stitch_type": "amigurumi",
    "mapping_mode": "organic",
    "shape_type": "vase_pchip",
    "diameter_bottom_mm": 75.0,
    "diameter_waist_mm": 105.0,
    "diameter_top_mm": 90.0,
    "height_mm": 120.0,
    "wall_thickness_mm": 1.6,
    "base_thickness_mm": 2.4,
    "yarn_diameter_mm": 2.0,
    "stitch_density_u": 20,
    "stitch_density_v": 28,
    "relief_depth_mm": 0.5,
    "crochet_intensity": 100,
    "rim_style": "rolled",
    "has_drainage_holes": False,
    "drainage_hole_dia_mm": 6.0,
    "has_saucer_tray": False,
    "saucer_clearance_mm": 1.2,
    "active_color_slots": [1],
    "disabled_part_indices": [],
    "selected_surface_ids": None,
    "feathering_radius_mm": 1.5,
    "auto_configure_slicer": True,
    "export_target": "model_only",
    "pchip_points": [],
    "mask_z_min_mm": None,
    "mask_z_max_mm": None,
}


def _clamp(val: float, min_val: float, max_val: float) -> float:
    if math.isnan(val) or math.isinf(val):
        return min_val
    return max(min_val, min(max_val, val))


def _clamp_int(val: int, min_val: int, max_val: int) -> int:
    return int(_clamp(float(val), float(min_val), float(max_val)))


def _normalize_intensity(value: Any) -> int:
    default = DEFAULT_PARAMS['crochet_intensity']
    if isinstance(value, bool):
        return default
    # Clamp arbitrary-size JSON integers before the general float conversion.
    if isinstance(value, int):
        return max(0, min(100, value))
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return int(max(0., min(100., number))) if math.isfinite(number) else default


def normalize_params(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    """Sanitize and clamp parameters against strict 3D printing invariants."""
    p = copy.deepcopy(DEFAULT_PARAMS)
    if not isinstance(raw, dict):
        return p

    raw = dict(raw)
    raw['crochet_intensity'] = _normalize_intensity(raw.get('crochet_intensity', p['crochet_intensity']))
    for key, default in p.items():
        if isinstance(default, (int, float)) and not isinstance(default, bool):
            try:
                value = float(raw.get(key, default))
                raw[key] = value if math.isfinite(value) else default
            except (TypeError, ValueError):
                raw[key] = default
        elif isinstance(default, bool) and isinstance(raw.get(key), str):
            raw[key] = raw[key].strip().lower() in ("true", "1", "yes", "sim")
    name_str = str(raw.get("name", p["name"])).strip()
    if name_str:
        p["name"] = name_str[:48]

    mode = str(raw.get("studio_mode", p["studio_mode"])).lower().strip()
    p["studio_mode"] = mode if mode in VALID_STUDIO_MODES else "modifier"

    st = str(raw.get("stitch_type", p["stitch_type"])).lower().strip()
    p["stitch_type"] = st if st in VALID_STITCH_TYPES else "amigurumi"

    mm = str(raw.get("mapping_mode", p["mapping_mode"])).lower().strip()
    p["mapping_mode"] = mm if mm in VALID_MAPPING_MODES else "organic"

    shp = str(raw.get("shape_type", p["shape_type"])).lower().strip()
    p["shape_type"] = shp if shp in VALID_SHAPE_TYPES else "vase_pchip"

    rim = str(raw.get("rim_style", p["rim_style"])).lower().strip()
    p["rim_style"] = rim if rim in VALID_RIM_STYLES else "rolled"

    tgt = str(raw.get("export_target", p["export_target"])).lower().strip()
    p["export_target"] = tgt if tgt in VALID_EXPORT_TARGETS else "model_only"

    p["diameter_bottom_mm"] = round(_clamp(float(raw.get("diameter_bottom_mm", p["diameter_bottom_mm"])), 25.0, 260.0), 2)
    p["diameter_waist_mm"] = round(_clamp(float(raw.get("diameter_waist_mm", p["diameter_waist_mm"])), 25.0, 280.0), 2)
    p["diameter_top_mm"] = round(_clamp(float(raw.get("diameter_top_mm", p["diameter_top_mm"])), 25.0, 260.0), 2)
    p["height_mm"] = round(_clamp(float(raw.get("height_mm", p["height_mm"])), 25.0, 360.0), 2)

    p["wall_thickness_mm"] = round(_clamp(float(raw.get("wall_thickness_mm", p["wall_thickness_mm"])), 0.8, 4.0), 2)
    p["base_thickness_mm"] = round(_clamp(float(raw.get("base_thickness_mm", p["base_thickness_mm"])), 1.2, 6.0), 2)
    p["yarn_diameter_mm"] = round(_clamp(float(raw.get("yarn_diameter_mm", p["yarn_diameter_mm"])), 1.2, 8.0), 2)

    p["stitch_density_u"] = _clamp_int(int(raw.get("stitch_density_u", p["stitch_density_u"])), 8, 72)
    p["stitch_density_v"] = _clamp_int(int(raw.get("stitch_density_v", p["stitch_density_v"])), 8, 96)
    p["relief_depth_mm"] = round(_clamp(float(raw.get("relief_depth_mm", p["relief_depth_mm"])), 0.1, 5.0), 2)
    p["crochet_intensity"] = _clamp_int(int(raw.get("crochet_intensity", p["crochet_intensity"])), 0, 100)

    p["has_drainage_holes"] = bool(raw.get("has_drainage_holes", p["has_drainage_holes"]))
    p["drainage_hole_dia_mm"] = round(_clamp(float(raw.get("drainage_hole_dia_mm", p["drainage_hole_dia_mm"])), 2.5, 14.0), 2)
    p["has_saucer_tray"] = bool(raw.get("has_saucer_tray", p["has_saucer_tray"]))
    p["saucer_clearance_mm"] = round(_clamp(float(raw.get("saucer_clearance_mm", p["saucer_clearance_mm"])), 0.5, 3.0), 2)

    p["feathering_radius_mm"] = round(_clamp(float(raw.get("feathering_radius_mm", p["feathering_radius_mm"])), 0.0, 10.0), 2)
    p["auto_configure_slicer"] = bool(raw.get("auto_configure_slicer", p["auto_configure_slicer"]))

    slots_raw = raw.get("active_color_slots", p["active_color_slots"])
    if isinstance(slots_raw, list):
        cleaned_slots = []
        for s in slots_raw:
            try:
                s_int = int(s)
                if 1 <= s_int <= 16 and s_int not in cleaned_slots:
                    cleaned_slots.append(s_int)
            except (ValueError, TypeError):
                continue
        p["active_color_slots"] = cleaned_slots if cleaned_slots else [1]

    disabled_raw = raw.get("disabled_part_indices", p["disabled_part_indices"])
    if isinstance(disabled_raw, list):
        cleaned_disabled = []
        for idx in disabled_raw:
            try:
                idx_int = int(idx)
                if 0 <= idx_int <= 256 and idx_int not in cleaned_disabled:
                    cleaned_disabled.append(idx_int)
            except (ValueError, TypeError):
                continue
        p["disabled_part_indices"] = cleaned_disabled

    surfaces = raw.get("selected_surface_ids")
    if isinstance(surfaces, list):
        p["selected_surface_ids"] = sorted({int(i) for i in surfaces
                                             if isinstance(i, int) and not isinstance(i, bool) and 1 <= i <= 1_000_000})

    for key in ("mask_z_min_mm", "mask_z_max_mm"):
        value = raw.get(key)
        if value is not None and value != "":
            try:
                numeric = float(value)
                p[key] = numeric if math.isfinite(numeric) else None
            except (TypeError, ValueError):
                p[key] = None
    if p["mask_z_min_mm"] is not None and p["mask_z_max_mm"] is not None and p["mask_z_min_mm"] > p["mask_z_max_mm"]:
        p["mask_z_min_mm"], p["mask_z_max_mm"] = p["mask_z_max_mm"], p["mask_z_min_mm"]

    # Validate PCHIP points if present
    pts_raw = raw.get("pchip_points")
    if isinstance(pts_raw, list) and len(pts_raw) >= 2:
        valid_pts = []
        for pt in pts_raw:
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                try:
                    z = float(pt[0])
                    d = float(pt[1])
                    valid_pts.append([max(0.0, z), max(10.0, min(300.0, d))])
                except (ValueError, TypeError):
                    continue
        if len(valid_pts) >= 2:
            valid_pts.sort(key=lambda item: item[0])
            valid_pts = [pt for pt in valid_pts if math.isfinite(pt[0]) and math.isfinite(pt[1])]
            valid_pts = list({pt[0]: pt for pt in valid_pts}.values())
            p["pchip_points"] = valid_pts if len(valid_pts) >= 2 else []

    return p

# ===========================================================================
# MODULE: crochet_studio.crochet_math
# ===========================================================================

"""Mathematical models and vector displacement functions for 3D crochet and knitted surfaces.

Provides vectorized NumPy implementations for:
1. `jersey` (Ponto Meia / Stockinette V-Stitch)
2. `cable` (Trança Suíça / Braided Cable Knit)
3. `basketweave` (Cestaria / Wicker Over-and-Under Ribbon Weave)
Together with PCHIP spline evaluation and support-free FDM overhang clamping.
"""

pass  # [bundled] hoisted __future__ import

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

# ===========================================================================
# MODULE: crochet_studio.color_masking
# ===========================================================================

"""3MF XML parser, multi-material AMS color slot extractor, and vertex masking engine.

Enables selective displacement texturing:
- Automatic filtering by OrcaSlicer/Bambu Studio 3MF filament slots (e.g., Santa Claus' red clothes).
- 3D vertex brush & height-range mask generation with smooth Laplacian feathering.
"""

pass  # [bundled] hoisted __future__ import

import io
import heapq
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import numpy as np


class ModelPartInfo:
    """Represents an extracted component, volume, or color group from a 3MF/STL model."""

    def __init__(self, slot_id: int, name: str, hex_color: str, triangle_count: int) -> None:
        self.slot_id = slot_id
        self.name = name
        self.hex_color = hex_color
        self.triangle_count = triangle_count

    def to_dict(self) -> dict[str, Any]:
        return {
            "slot_id": self.slot_id,
            "name": self.name,
            "hex_color": self.hex_color,
            "triangle_count": self.triangle_count,
        }


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_3mf_color_slots(model_path: Path | str) -> list[ModelPartInfo]:
    """Inspect a `.3mf` archive and discover all material/color slots or sub-volumes."""
    path = Path(model_path)
    if not path.is_file() or path.suffix.lower() != ".3mf":
        # Monochromatic fallback for STL or unknown files
        return [ModelPartInfo(1, "Cor Primária / Objeto Completo", "#00a896", 0)]

    try:
        with zipfile.ZipFile(path, "r") as zf:
            model_entry = None
            for cand in ("3D/3dmodel.model", "3d/3dmodel.model", "3D/3Dmodel.model"):
                if cand in zf.namelist():
                    model_entry = cand
                    break
            if not model_entry:
                for name in zf.namelist():
                    if name.lower().endswith(".model"):
                        model_entry = name
                        break
            if not model_entry:
                return [ModelPartInfo(1, "Objeto Padrão", "#00a896", 0)]

            xml_data = zf.read(model_entry)
            root = ET.fromstring(xml_data)

            # Palette lookup: <m:colorgroup id="..."> or <basematerials id="...">
            color_lookup: dict[int, str] = {}
            for elem in root.iter():
                tag_local = _strip_ns(elem.tag)
                if tag_local in ("color", "displaycolor"):
                    c_hex = elem.get("color") or elem.get("displaycolor") or "#00a896"
                    color_lookup[len(color_lookup) + 1] = c_hex[:7]

            # Enumerate <object> elements
            parts: list[ModelPartInfo] = []
            slot_counter = 1

            for obj in root.iter():
                if _strip_ns(obj.tag) == "object":
                    obj_name = obj.get("name") or f"Parte {slot_counter}"
                    mesh = None
                    for child in obj:
                        if _strip_ns(child.tag) == "mesh":
                            mesh = child
                            break
                    tri_count = 0
                    if mesh is not None:
                        for sub in mesh:
                            if _strip_ns(sub.tag) == "triangles":
                                tri_count = len(sub)
                                break

                    c_hex = color_lookup.get(slot_counter, "#00a896" if slot_counter == 1 else "#f59e0b")
                    parts.append(ModelPartInfo(slot_counter, obj_name, c_hex, tri_count))
                    slot_counter += 1

            if not parts:
                parts.append(ModelPartInfo(1, "Modelo 3MF Unificado", "#00a896", 0))

            return parts
    except Exception:
        return [ModelPartInfo(1, "Objeto Padrão", "#00a896", 0)]


def compute_vertex_mask(
    vertices: np.ndarray,
    triangles: np.ndarray,
    triangle_slot_ids: np.ndarray | None,
    active_slots: set[int],
    z_min: float | None = None,
    z_max: float | None = None,
    feather_radius: float = 1.5,
) -> np.ndarray:
    """Compute per-vertex blend weights w in [0.0, 1.0] with smooth boundary feathering.
    
    Vertices inside active slots/Z-range receive 1.0, outside receive 0.0,
    with a continuous cosine ease-in-out transition within feather_radius.
    """
    n_verts = len(vertices)
    mask = np.zeros(n_verts, dtype=np.float32)

    if triangle_slot_ids is not None and len(triangle_slot_ids) == len(triangles):
        # Mark vertices linked to active slot triangles
        active_tri_mask = np.isin(triangle_slot_ids, list(active_slots))
        active_tris = triangles[active_tri_mask]
        if len(active_tris) > 0:
            active_vert_indices = np.unique(active_tris)
            mask[active_vert_indices] = 1.0
        # Shared material boundaries stay fixed so unselected faces cannot move.
        inactive_tris = triangles[~active_tri_mask]
        if len(inactive_tris):
            mask[np.unique(inactive_tris)] = 0.0
    else:
        # Default: all active unless constrained by Z
        mask.fill(1.0)

    # Optional Z-range clipping
    z_coords = vertices[:, 2]
    if z_min is not None:
        below = z_coords < z_min
        mask[below] = 0.0
    if z_max is not None:
        above = z_coords > z_max
        mask[above] = 0.0

    # If feathering is disabled or mask is uniform, return directly
    if feather_radius <= 0.01 or np.all(mask == 0.0) or np.all(mask == 1.0):
        return mask

    # Compute boundary distances for smooth transition
    is_active = mask > 0.5
    active_pts = vertices[is_active]
    inactive_pts = vertices[~is_active]

    if len(active_pts) == 0 or len(inactive_pts) == 0:
        return mask

    # Approximate feathering near boundary using adjacent mesh edges
    feathered = mask.copy()
    edge_neighbors: dict[int, list[int]] = {i: [] for i in range(n_verts)}
    for tri in triangles:
        for i in range(3):
            u = tri[i]
            v = tri[(i + 1) % 3]
            edge_neighbors[u].append(v)
            edge_neighbors[v].append(u)

    # Boundary vertices: active vertices with at least one inactive neighbor
    boundary_verts = []
    for u in range(n_verts):
        if is_active[u]:
            if any(not is_active[v] for v in edge_neighbors[u]):
                boundary_verts.append(u)

    if not boundary_verts:
        return mask

    # Multi-source graph distance avoids an O(active × boundary) all-pairs scan.
    distance = np.full(n_verts, np.inf)
    queue = []
    for idx in boundary_verts:
        distance[idx] = 0.0
        heapq.heappush(queue, (0.0, int(idx)))
    while queue:
        dist, idx = heapq.heappop(queue)
        if dist != distance[idx] or dist >= feather_radius:
            continue
        for neighbor in edge_neighbors[idx]:
            if not is_active[neighbor]:
                continue
            candidate = dist + float(np.linalg.norm(vertices[idx] - vertices[neighbor]))
            if candidate < feather_radius and candidate < distance[neighbor]:
                distance[neighbor] = candidate
                heapq.heappush(queue, (candidate, int(neighbor)))
    blend = is_active & (distance < feather_radius)
    feathered[blend] = .5 * (1.0 - np.cos(distance[blend] / feather_radius * np.pi))

    return feathered

# ===========================================================================
# MODULE: crochet_studio.mesh_generator
# ===========================================================================

"""Watertight 2-manifold mesh generation engine for Orca Crochet Studio.

Produces 100% manifold, support-free printable meshes for:
- Parametric vases, planters, and baskets (solid base, impermeable inner wall, rounded rim).
- Complementary water collection saucer trays.
- Selective normal displacement for imported 3MF/STL meshes with AMS color mask blending.
"""

pass  # [bundled] hoisted __future__ import

import math
from typing import Any

import numpy as np

pass  # [bundled] resolved intra-package import


class MeshData:
    """Container for 3D triangle mesh geometry with outward CCW normals."""

    def __init__(self, vertices: np.ndarray, faces: np.ndarray, name: str = "crochet_mesh") -> None:
        self.vertices = np.ascontiguousarray(vertices, dtype=np.float32)
        self.faces = np.ascontiguousarray(faces, dtype=np.int32)
        self.name = name
        if self.vertices.ndim != 2 or self.vertices.shape[1] != 3 or not len(self.vertices):
            raise ValueError("Malha sem vértices válidos.")
        if self.faces.ndim != 2 or self.faces.shape[1] != 3 or not len(self.faces):
            raise ValueError("Malha sem triângulos válidos.")
        if not np.all(np.isfinite(self.vertices)) or np.min(self.faces) < 0 or np.max(self.faces) >= len(self.vertices):
            raise ValueError("Malha com coordenadas ou índices inválidos.")
        self.triangle_slots = np.ones(len(self.faces), dtype=np.int32)
        self.slot_colors = {1: "#00BFA5"}

    @property
    def vertex_count(self) -> int:
        return len(self.vertices)

    @property
    def face_count(self) -> int:
        return len(self.faces)

    def compute_face_normals(self) -> np.ndarray:
        v0 = self.vertices[self.faces[:, 0]]
        v1 = self.vertices[self.faces[:, 1]]
        v2 = self.vertices[self.faces[:, 2]]
        cross = np.cross(v1 - v0, v2 - v0)
        norm = np.linalg.norm(cross, axis=1, keepdims=True)
        norm = np.where(norm == 0.0, 1.0, norm)
        return cross / norm

    def compute_vertex_normals(self) -> np.ndarray:
        v_norms = np.zeros_like(self.vertices, dtype=np.float32)
        f_norms = self.compute_face_normals()
        for i in range(3):
            np.add.at(v_norms, self.faces[:, i], f_norms)
        norm = np.linalg.norm(v_norms, axis=1, keepdims=True)
        norm = np.where(norm == 0.0, 1.0, norm)
        return v_norms / norm


def _generate_cylinder_base_profile(
    height: float,
    dia_bottom: float,
    dia_top: float,
    z_grid: np.ndarray,
) -> np.ndarray:
    """Linear conical/cylindrical radius profile."""
    r_bottom = dia_bottom * 0.5
    r_top = dia_top * 0.5
    t = z_grid / max(1.0, height)
    return r_bottom + (r_top - r_bottom) * t


def _generate_pchip_vase_profile(
    height: float,
    pchip_points: list[list[float]],
    z_grid: np.ndarray,
) -> np.ndarray:
    """Smooth PCHIP Hermite spline radius profile through control points."""
    pts = sorted(pchip_points, key=lambda p: p[0])
    z_pts = np.array([p[0] for p in pts], dtype=float)
    r_pts = np.array([p[1] * 0.5 for p in pts], dtype=float)
    # Rescale z_pts to match total height if endpoint differs
    if z_pts[-1] > 0.0 and abs(z_pts[-1] - height) > 1.0:
        z_pts = z_pts * (height / z_pts[-1])
    return pchip_monotone_spline(z_pts, r_pts, z_grid)


def generate_crochet_vase(params: dict[str, Any]) -> MeshData:
    """Generate a 100% watertight, 2-manifold crochet vessel."""
    height = float(params.get("height_mm", 120.0))
    dia_bottom = float(params.get("diameter_bottom_mm", 75.0))
    dia_waist = float(params.get("diameter_waist_mm", 105.0))
    dia_top = float(params.get("diameter_top_mm", 90.0))
    wall_t = float(params.get("wall_thickness_mm", 1.6))
    base_t = float(params.get("base_thickness_mm", 2.4))
    shape = str(params.get("shape_type", "vase_pchip"))

    # Resolution grid
    n_theta = max(36, int(params.get("stitch_density_u", 20)) * 4)
    n_z = max(40, int(params.get("stitch_density_v", 28)) * 3)

    theta_1d = np.linspace(0.0, 2.0 * np.pi, n_theta, endpoint=False)
    z_1d = np.linspace(0.0, height, n_z)

    theta_grid, z_grid = np.meshgrid(theta_1d, z_1d)

    # Base profile R(z)
    if shape == "cylinder":
        r_base = np.full_like(z_grid, dia_bottom * 0.5)
    elif shape == "cone_planter":
        r_base = _generate_cylinder_base_profile(height, dia_bottom, dia_top, z_grid)
    else:  # vase_pchip
        pchip_pts = params.get("pchip_points") or [
            [0.0, dia_bottom],
            [height * 0.35, dia_waist],
            [height * 0.75, (dia_waist + dia_top) * 0.5],
            [height, dia_top],
        ]
        r_base = _generate_pchip_vase_profile(height, pchip_pts, z_grid)

    # Crochet radial displacement
    disp_raw = evaluate_crochet_displacement(theta_grid, z_grid, params)
    dz = height / max(1, n_z - 1)
    disp = clamp_support_free_slopes(disp_raw, dz, max_slope_deg=46.0)

    # Fade out displacement near bottom base (0 - 4mm) and top rim (height - 3mm) for clean adhesion
    fade_bot = np.clip(z_grid / max(1.0, base_t + 2.0), 0.0, 1.0)
    fade_top = np.clip((height - z_grid) / 3.0, 0.0, 1.0)
    fade = fade_bot * fade_top

    r_outer = r_base + np.maximum(0.0, disp + float(params.get("relief_depth_mm", 2.2))) * fade

    # Coordinates for Outer Wall
    x_outer = r_outer * np.cos(theta_grid)
    y_outer = r_outer * np.sin(theta_grid)
    z_outer = z_grid

    # Coordinates for Inner Wall (smooth, offset inwards by wall_thickness_mm)
    z_inner = np.broadcast_to(np.linspace(base_t, height, n_z)[:, None], z_grid.shape)
    r_inner = np.maximum(4.0, np.interp(z_inner, z_1d, r_base[:, 0]) - wall_t)
    x_inner = r_inner * np.cos(theta_grid)
    y_inner = r_inner * np.sin(theta_grid)

    verts: list[list[float]] = []
    faces: list[list[int]] = []

    # 1. Outer Wall Vertices
    outer_start_idx = len(verts)
    for r in range(n_z):
        for c in range(n_theta):
            verts.append([float(x_outer[r, c]), float(y_outer[r, c]), float(z_outer[r, c])])

    # Outer Wall Triangles (CCW facing out)
    for r in range(n_z - 1):
        for c in range(n_theta):
            next_c = (c + 1) % n_theta
            v0 = outer_start_idx + r * n_theta + c
            v1 = outer_start_idx + r * n_theta + next_c
            v2 = outer_start_idx + (r + 1) * n_theta + next_c
            v3 = outer_start_idx + (r + 1) * n_theta + c
            faces.append([v0, v1, v2])
            faces.append([v0, v2, v3])

    # 2. Solid Bottom Disc (Z = 0)
    center_bot_idx = len(verts)
    drain = bool(params.get("has_drainage_holes", False))
    hole_r = min(float(params.get("drainage_hole_dia_mm", 6.0)) * .5, dia_bottom * .2)
    verts.append([0.0, 0.0, 0.0])
    if drain:
        hole_bottom = len(verts)
        verts.extend([[hole_r * float(np.cos(t)), hole_r * float(np.sin(t)), 0.] for t in theta_1d])
    for c in range(n_theta):
        next_c = (c + 1) % n_theta
        v0 = outer_start_idx + c
        v1 = outer_start_idx + next_c
        if drain:
            h0, h1 = hole_bottom + c, hole_bottom + next_c
            faces.extend([[h0, v1, v0], [h0, h1, v1]])
        else:
            faces.append([center_bot_idx, v1, v0])

    # 3. Inner Wall Vertices
    inner_start_idx = len(verts)
    for r in range(n_z):
        for c in range(n_theta):
            verts.append([float(x_inner[r, c]), float(y_inner[r, c]), float(z_inner[r, c])])

    # Inner Wall Triangles (CCW facing inward / upward)
    for r in range(n_z - 1):
        for c in range(n_theta):
            next_c = (c + 1) % n_theta
            v0 = inner_start_idx + r * n_theta + c
            v1 = inner_start_idx + r * n_theta + next_c
            v2 = inner_start_idx + (r + 1) * n_theta + next_c
            v3 = inner_start_idx + (r + 1) * n_theta + c
            # Flipped winding so normal points into the vessel interior cavity
            faces.append([v0, v2, v1])
            faces.append([v0, v3, v2])

    # 4. Interior Floor Disc (at Z = base_t)
    center_floor_idx = len(verts)
    verts.append([0.0, 0.0, base_t])
    if drain:
        hole_top = len(verts)
        verts.extend([[hole_r * float(np.cos(t)), hole_r * float(np.sin(t)), base_t] for t in theta_1d])
    for c in range(n_theta):
        next_c = (c + 1) % n_theta
        v0 = inner_start_idx + c
        v1 = inner_start_idx + next_c
        if drain:
            h0, h1 = hole_top + c, hole_top + next_c
            b0, b1 = hole_bottom + c, hole_bottom + next_c
            faces.extend([[h0, v0, v1], [h0, v1, h1], [b0, h1, b1], [b0, h0, h1]])
        else:
            faces.append([center_floor_idx, v0, v1])

    # 5. Top Rim Cap (connecting outer wall top row to inner wall top row)
    top_outer_row = outer_start_idx + (n_z - 1) * n_theta
    top_inner_row = inner_start_idx + (n_z - 1) * n_theta
    for c in range(n_theta):
        next_c = (c + 1) % n_theta
        o0 = top_outer_row + c
        o1 = top_outer_row + next_c
        i0 = top_inner_row + c
        i1 = top_inner_row + next_c
        faces.append([o0, o1, i0])
        faces.append([o1, i1, i0])

    mesh_name = str(params.get("name", "Vaso_Croche")).replace(" ", "_")
    return MeshData(np.array(verts, dtype=np.float32), np.array(faces, dtype=np.int32), name=mesh_name)


def generate_saucer_tray(params: dict[str, Any]) -> MeshData:
    """Generate matching water collection drainage tray with bevel rim."""
    dia_bottom = float(params.get("diameter_bottom_mm", 75.0))
    clearance = float(params.get("saucer_clearance_mm", 1.2))

    tray_inner_r = (dia_bottom * 0.5) + clearance
    tray_outer_r = tray_inner_r + 8.0
    floor_t = 2.0
    rim_h = 14.0

    n_theta = 48
    theta = np.linspace(0.0, 2.0 * np.pi, n_theta, endpoint=False)

    verts: list[list[float]] = []
    faces: list[list[int]] = []

    # Bottom center & outer ring
    c_bot = len(verts)
    verts.append([0.0, 0.0, 0.0])
    ring_bot_start = len(verts)
    for t in theta:
        verts.append([float(tray_outer_r * math.cos(t)), float(tray_outer_r * math.sin(t)), 0.0])

    for i in range(n_theta):
        nxt = (i + 1) % n_theta
        faces.append([c_bot, ring_bot_start + nxt, ring_bot_start + i])

    # Outer wall top ring
    ring_top_start = len(verts)
    for t in theta:
        verts.append([float(tray_outer_r * math.cos(t)), float(tray_outer_r * math.sin(t)), rim_h])

    for i in range(n_theta):
        nxt = (i + 1) % n_theta
        v0 = ring_bot_start + i
        v1 = ring_bot_start + nxt
        v2 = ring_top_start + nxt
        v3 = ring_top_start + i
        faces.append([v0, v1, v2])
        faces.append([v0, v2, v3])

    # Inner cavity top rim & floor
    ring_inner_top = len(verts)
    for t in theta:
        verts.append([float(tray_inner_r * math.cos(t)), float(tray_inner_r * math.sin(t)), rim_h])

    for i in range(n_theta):
        nxt = (i + 1) % n_theta
        o0 = ring_top_start + i
        o1 = ring_top_start + nxt
        i0 = ring_inner_top + i
        i1 = ring_inner_top + nxt
        faces.append([o0, o1, i0])
        faces.append([o1, i1, i0])

    ring_inner_floor = len(verts)
    for t in theta:
        verts.append([float(tray_inner_r * math.cos(t)), float(tray_inner_r * math.sin(t)), floor_t])

    for i in range(n_theta):
        nxt = (i + 1) % n_theta
        v0 = ring_inner_top + i
        v1 = ring_inner_top + nxt
        v2 = ring_inner_floor + nxt
        v3 = ring_inner_floor + i
        faces.append([v0, v1, v2])
        faces.append([v0, v2, v3])

    c_floor = len(verts)
    verts.append([0.0, 0.0, floor_t])
    for i in range(n_theta):
        nxt = (i + 1) % n_theta
        faces.append([c_floor, ring_inner_floor + i, ring_inner_floor + nxt])

    return MeshData(np.array(verts, dtype=np.float32), np.array(faces, dtype=np.int32), name="Prato_Drenagem")


def modify_imported_mesh(
    source_mesh: MeshData,
    params: dict[str, Any],
    vertex_mask: np.ndarray,
) -> MeshData:
    """Apply normal crochet displacement selectively to an imported mesh based on vertex weights."""
    verts = source_mesh.vertices.copy()
    # Interpolate the original surface field through refinement. Recomputing it
    # from thin new triangles creates artificial creases in a low relief.
    normals = getattr(source_mesh, 'surface_normals', None)
    if normals is None:
        normals = source_mesh.compute_vertex_normals()

    if params.get("mapping_mode", "organic") == "cylindrical":
        x, y, z = verts[:, 0], verts[:, 1], verts[:, 2]
        theta = np.arctan2(y, x) % (2.0 * np.pi)
        z_min = float(np.min(z))
        rel_z = z - z_min
        disp = evaluate_crochet_displacement(theta, rel_z, params)
    else:
        disp = evaluate_organic_displacement(verts, normals, params)

    # Displace vertices along normal vector modulated by mask weight w in [0.0, 1.0]
    mask_weight = vertex_mask[:, np.newaxis]
    disp_expanded = disp[:, np.newaxis]

    modified_verts = verts + (normals * disp_expanded * mask_weight).astype(np.float32)
    return MeshData(modified_verts, source_mesh.faces.copy(), name=f"{source_mesh.name}_crochet")


def collect_target_meshes(params: dict[str, Any]) -> list[MeshData]:
    """Return mesh list based on `export_target` configuration."""
    target = params.get("export_target", "model_only")
    if params.get("has_saucer_tray") and target == "model_only":
        target = "model_with_saucer"
    vessel = generate_crochet_vase(params)
    if target == "model_only":
        return [vessel]
    elif target == "saucer_only":
        return [generate_saucer_tray(params)]
    else:  # "model_with_saucer"
        saucer = generate_saucer_tray(params)
        # A bulging profile and its relief can extend beyond the base diameter.
        # Keep a 10 mm gap between the actual meshes when exporting both parts.
        saucer.vertices[:, 0] += (float(vessel.vertices[:, 0].max()) + 10.0
                                 - float(saucer.vertices[:, 0].min()))
        return [vessel, saucer]

# ===========================================================================
# MODULE: crochet_studio.model_import
# ===========================================================================

"""Importação STL/3MF em memória; componentes, unidades e materiais explícitos."""
pass  # [bundled] hoisted __future__ import

import io
import json
import posixpath
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

import numpy as np

pass  # [bundled] resolved intra-package import

MAX_IMPORT_BYTES = 64 * 1024 * 1024
MAX_IMPORT_FACES = 2_000_000


def _whole_face_paint(attributes: dict[str, str]) -> int | None:
    """Read an unsplit Orca/Prusa paint leaf (low nibble first).

    TriangleSelector/FacetsAnnotation, Orca build f92a7c06. A nonzero
    split count needs a subdivision tree, which must not be flattened.
    """
    values = {v.upper() for k, v in attributes.items() if _local(k) in ('paint_color', 'mmu_segmentation') and v}
    if not values:
        return None
    if len(values) != 1:
        raise ValueError('3MF com anotações de pintura conflitantes.')
    code = values.pop()
    if not re.fullmatch(r'[0-9A-F]{1,3}', code):
        raise ValueError('Dados de pintura 3MF inválidos.')
    first = int(code[-1], 16)
    if first & 3:
        raise ValueError('Este modelo contém pintura subdividida ainda não compatível. O original foi preservado.')
    state = first >> 2
    if state == 3:
        if len(code) != 2:
            raise ValueError('Pintura 3MF fora do intervalo de 16 materiais suportados.')
        state = int(code[0], 16) + 3
    elif len(code) != 1:
        raise ValueError('Dados de pintura 3MF inválidos.')
    if state > 16:
        raise ValueError('Pintura 3MF fora do intervalo de 16 materiais suportados.')
    return state or None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _matrix(value: str | None) -> np.ndarray:
    if not value:
        return np.eye(4)
    a = np.asarray([float(x) for x in value.split()], dtype=float)
    if a.size != 12 or not np.all(np.isfinite(a)):
        raise ValueError("Transformação 3MF inválida.")
    out = np.eye(4)
    out[:3, :3] = a[:9].reshape(3, 3).T
    out[:3, 3] = a[9:]
    return out


def _weld(triangles: np.ndarray, name: str) -> MeshData:
    vertices, inverse = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    return MeshData(vertices, inverse.reshape(-1, 3), name)


def split_connected_components(mesh: MeshData, max_parts: int = 32) -> list[MeshData]:
    """Split disconnected shells in a mesh into separate selectable MeshData parts."""
    n_verts = len(mesh.vertices)
    faces = mesh.faces
    if len(faces) == 0 or n_verts == 0:
        return [mesh]

    parent = list(range(n_verts))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, c in faces.tolist():
        ra, rb, rc = find(a), find(b), find(c)
        if ra != rb:
            parent[rb] = ra
        if ra != rc:
            parent[rc] = ra

    face_roots = [find(int(a)) for a in faces[:, 0]]
    groups: dict[int, list[int]] = {}
    for idx, root in enumerate(face_roots):
        groups.setdefault(root, []).append(idx)

    if len(groups) <= 1:
        return [mesh]

    ordered = sorted(groups.values(), key=len, reverse=True)
    if len(ordered) > max_parts:
        merged_tail = [fi for grp in ordered[max_parts - 1:] for fi in grp]
        ordered = ordered[: max_parts - 1] + [merged_tail]

    parts: list[MeshData] = []
    for i, f_indices in enumerate(ordered, start=1):
        sub_faces = faces[f_indices]
        used, inverse = np.unique(sub_faces, return_inverse=True)
        part = MeshData(mesh.vertices[used], inverse.reshape(-1, 3), f"{mesh.name}_Parte_{i}")
        part.triangle_slots = mesh.triangle_slots[f_indices].copy()
        used_slots = set(int(s) for s in np.unique(part.triangle_slots))
        part.slot_colors = {s: col for s, col in mesh.slot_colors.items() if s in used_slots}
        if not part.slot_colors and mesh.slot_colors:
            first_slot = int(part.triangle_slots[0])
            part.slot_colors = {first_slot: next(iter(mesh.slot_colors.values()))}
        parts.append(part)
    return parts


def import_stl(data: bytes, name: str) -> list[MeshData]:
    count = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else 0
    if count and 84 + count * 50 == len(data):
        if count > MAX_IMPORT_FACES:
            raise ValueError("STL excede 2 milhões de triângulos; simplifique a malha.")
        record = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attr", "<u2")])
        triangles = np.frombuffer(data, dtype=record, count=count, offset=84)["vertices"]
    else:
        try:
            text = data.decode("ascii")
            coords = re.findall(r"\bvertex\s+([^\s]+)\s+([^\s]+)\s+([^\s]+)", text, re.I)
            if not text.lstrip().lower().startswith("solid") or not coords or len(coords) % 3:
                raise ValueError()
            if len(coords) // 3 > MAX_IMPORT_FACES:
                raise ValueError()
            triangles = np.asarray(coords, dtype=np.float32).reshape(-1, 3, 3)
        except (UnicodeError, ValueError):
            raise ValueError("STL inválido, truncado ou acima do limite de triângulos.") from None
    result = _weld(triangles, name)
    result.triangle_slots = np.ones(result.face_count, dtype=np.int32)
    result.slot_colors = {1: "#00BFA5"}
    return split_connected_components(result)


def import_3mf(data: bytes) -> list[MeshData]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Arquivo 3MF inválido.") from None
    with archive:
        infos = archive.infolist()
        if len(infos) > 2048 or sum(x.file_size for x in infos) > 256 * 1024 * 1024:
            raise ValueError("3MF excede o limite de conteúdo descompactado.")
        names = {x.filename.lower(): x.filename for x in infos}
        roots: dict[str, ET.Element] = {}
        for key, entry in names.items():
            if key.endswith(".model"):
                raw = archive.read(entry)
                if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                    raise ValueError("XML com DTD não é suportado.")
                roots[key] = ET.fromstring(raw)
        main = "3d/3dmodel.model"
        # OPC package relationship is authoritative when present.
        if "_rels/.rels" in names:
            rels = ET.fromstring(archive.read(names["_rels/.rels"]))
            for rel in rels:
                if rel.get("Type", "").endswith("/3dmodel"):
                    main = posixpath.normpath(rel.get("Target", "").lstrip("/")).lower()
        if main not in roots:
            raise ValueError("3MF sem modelo principal válido.")
        objects: dict[tuple[str, str], ET.Element] = {}
        palettes: dict[tuple[str, str], list[str]] = {}
        for path, root in roots.items():
            for child in root:
                if _local(child.tag) != "resources":
                    continue
                for resource in child:
                    if _local(resource.tag) == "object":
                        objects[path, resource.get("id", "")] = resource
                    elif _local(resource.tag) in ("basematerials", "colorgroup"):
                        palettes[path, resource.get("id", "")] = [
                            (c.get("displaycolor") or c.get("color") or "#00BFA5")[:7] for c in resource
                        ]
        # Orca/Bambu assigns extruders to volumes in model_settings.config.
        volume_slots: dict[str, int] = {}
        volume_names: dict[str, str] = {}
        for config in ("metadata/model_settings.config", "metadata/slic3r_pe_model.config"):
            if config in names:
                settings = ET.fromstring(archive.read(names[config]))
                for obj in settings.iter("object"):
                    for part in [obj, *obj.findall("part"), *obj.findall("volume")]:
                        for meta in part.findall("metadata"):
                            if meta.get("key") == "name" and meta.get("value"):
                                volume_names[part.get("id", obj.get("id", ""))] = meta.get("value", "")
                            if meta.get("key") == "extruder":
                                slot = int(meta.get("value", "1"))
                                if 1 <= slot <= 16:
                                    volume_slots[part.get("id", obj.get("id", ""))] = slot
                                else:
                                    raise ValueError("3MF com slot de material fora do intervalo 1–16.")
        filament_colors: list[str] = []
        config = names.get("metadata/project_settings.config")
        if config:
            try:
                settings = json.loads(archive.read(config))
                colors = settings.get("filament_colour", []) if isinstance(settings, dict) else []
                if isinstance(colors, list):
                    filament_colors = [c[:7] if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?", c)
                                       else "" for c in colors[:16]]
            except (ValueError, UnicodeError):
                pass  # Optional slicer palette; core geometry/materials remain authoritative.
        parts: list[MeshData] = []
        material_ids: dict[tuple[str, str, int], int] = {}
        total_faces = 0

        def visit(path: str, oid: str, transform: np.ndarray, chain: set[tuple[str, str]],
                  inherited_slot: int = 1, inherited_name: str = "") -> None:
            nonlocal total_faces
            key = (path, oid)
            if key in chain or len(chain) > 32:
                raise ValueError("3MF com componentes cíclicos ou profundidade excessiva.")
            obj = objects.get(key)
            if obj is None:
                raise ValueError("Componente 3MF não encontrado.")
            object_slot = volume_slots.get(oid, inherited_slot)
            object_name = obj.get("name") or volume_names.get(oid) or inherited_name
            mesh_node = next((c for c in obj if _local(c.tag) == "mesh"), None)
            if mesh_node is not None:
                v_node = next((c for c in mesh_node if _local(c.tag) == "vertices"), None)
                f_node = next((c for c in mesh_node if _local(c.tag) == "triangles"), None)
                if v_node is None or f_node is None:
                    raise ValueError("Malha 3MF sem vértices ou triângulos.")
                total_faces += len(f_node)
                if total_faces > MAX_IMPORT_FACES or len(v_node) > MAX_IMPORT_FACES * 3:
                    raise ValueError("3MF excede 2 milhões de triângulos.")
                vertices = np.asarray([[float(v.get(a, "nan")) for a in ("x", "y", "z")] for v in v_node])
                vertices = vertices @ transform[:3, :3].T + transform[:3, 3]
                faces = np.asarray([[int(f.get(a, "-1")) for a in ("v1", "v2", "v3")] for f in f_node])
                if np.linalg.det(transform[:3, :3]) < 0:
                    faces = faces[:, [0, 2, 1]]
                part = MeshData(vertices, faces, object_name or f"Parte_{len(parts) + 1}")
                colors: dict[int, str] = {}
                slots: list[int] = []
                for f in f_node:
                    painted_slot = _whole_face_paint(f.attrib)
                    pid = f.get("pid", obj.get("pid", ""))
                    pi = int(f.get("p1", obj.get("pindex", "0")))
                    if any(f.get(p, str(pi)) != str(pi) for p in ("p2", "p3")):
                        raise ValueError("Gradientes por vértice não são suportados; use partes por material.")
                    material_key = (path, pid, pi)
                    palette = palettes.get((path, pid), [])
                    if pid and not palette:
                        raise ValueError("Propriedade de material 3MF não suportada.")
                    if palette and not 0 <= pi < len(palette):
                        raise ValueError("Índice de material 3MF inválido.")
                    if painted_slot is not None:
                        native_color = filament_colors[painted_slot - 1] if painted_slot <= len(filament_colors) else ''
                        core_color = palette[pi] if palette else ''
                        if native_color and core_color and native_color.upper() != core_color.upper():
                            raise ValueError('3MF com cores conflitantes entre pintura e paleta core.')
                        color = native_color or core_color
                        if not color:
                            raise ValueError('3MF pintado sem uma paleta de filamentos válida.')
                        slot = painted_slot
                        if slot in colors and colors[slot].upper() != color.upper():
                            raise ValueError('3MF com cores conflitantes no mesmo slot de pintura.')
                        colors[slot] = color
                    elif palette:
                        if not 0 <= pi < len(palette):
                            raise ValueError("Índice de material 3MF inválido.")
                        if material_key not in material_ids:
                            material_ids[material_key] = len(material_ids) + 1
                        slot = material_ids[material_key]
                        if slot > 16:
                            raise ValueError("3MF com mais de 16 materiais explícitos.")
                        colors[slot] = palette[pi]
                    else:
                        slot = object_slot
                        color = filament_colors[slot - 1] if slot <= len(filament_colors) else ""
                        colors[slot] = color or ("#00BFA5" if slot == 1 else "#FFB74D")
                    slots.append(slot)
                part.triangle_slots = np.asarray(slots, dtype=np.int32)
                part.slot_colors = colors
                parts.append(part)
            for node in obj:
                if _local(node.tag) != "components":
                    continue
                for c in node:
                    ref = next((v for k, v in c.attrib.items() if _local(k) == "path"), "")
                    child_path = (posixpath.normpath(ref.lstrip("/")) if ref.startswith("/")
                                  else posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))) if ref else path
                    visit(child_path.lower(), c.get("objectid", ""), transform @ _matrix(c.get("transform")),
                          chain | {key}, object_slot, object_name)

        root = roots[main]
        units = {"micron": .001, "millimeter": 1., "centimeter": 10., "inch": 25.4, "foot": 304.8, "meter": 1000.}
        if root.get("unit", "millimeter") not in units:
            raise ValueError("Unidade 3MF não suportada.")
        scale = np.diag([units[root.get("unit", "millimeter")]] * 3 + [1.])
        build = next((c for c in root if _local(c.tag) == "build"), None)
        if build is None:
            raise ValueError("3MF sem build.")
        for item in build:
            if item.get("printable", "1") != "0":
                visit(main, item.get("objectid", ""), scale @ _matrix(item.get("transform")), set())
        if not parts:
            raise ValueError("3MF não contém objetos imprimíveis.")
        # Each 3MF object can contain several disconnected shells, including when
        # the document already has other objects. Keep every shell selectable.
        selectable = [component for part in parts for component in split_connected_components(part)]
        if len(selectable) > 256:
            raise ValueError("3MF excede 256 partes selecionáveis; simplifique os componentes.")
        return selectable


def import_model(data: bytes, filename: str) -> list[MeshData]:
    if len(data) > MAX_IMPORT_BYTES:
        raise ValueError("Arquivo excede o limite de 64 MiB.")
    suffix = filename.rsplit(".", 1)[-1].lower()
    if suffix == "3mf":
        return import_3mf(data)
    if suffix == "stl":
        return import_stl(data, filename.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0])
    raise ValueError("Selecione um arquivo STL ou 3MF.")

# ===========================================================================
# MODULE: crochet_studio.plate_import
# ===========================================================================

"""Catalog and import one logical instance from the active Orca plate."""
pass  # [bundled] hoisted __future__ import
import hashlib
import io
import json
import posixpath
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET
import zipfile
pass  # [bundled] resolved intra-package import

PLATE_ERROR = 'Não foi possível identificar a bandeja ativa na cópia do projeto.'
OBJECT_ERROR = 'O objeto escolhido mudou ou não está mais disponível. Atualize a lista de objetos.'


def _tag(element):
    return element.tag.rsplit('}', 1)[-1]


def _children(node, tag):
    return [c for c in node if _tag(c) == tag]


def _metadata(node):
    return {m.get('key'): m.get('value') for m in _children(node, 'metadata')}


def _model_xml(raw, *, index_only=False, keep_ids=None):
    """Scan wrappers without retaining triangles, or retain chosen resources only."""
    stack, object_id = [], None
    for event, node in ET.iterparse(io.BytesIO(raw), events=('start', 'end')):
        tag = _tag(node)
        if event == 'start':
            stack.append(node)
            if tag == 'object':
                object_id = node.get('id', '')
        else:
            if tag in ('vertex', 'triangle') and (index_only or (keep_ids is not None and object_id not in keep_ids)):
                stack[-2].remove(node)
            if tag == 'object':
                if keep_ids is not None and object_id not in keep_ids:
                    stack[-2].remove(node)
                object_id = None
            stack.pop()
    return node


class _PlateArchive:
    def __init__(self, archive, plate_index, require_plate_mapping):
        if not isinstance(plate_index, int) or plate_index < 0:
            raise ValueError(PLATE_ERROR)
        self.archive = archive
        infos = archive.infolist()
        if len(infos) > 2048:
            raise ValueError('O projeto é grande demais para importar esta bandeja.')
        self.names = {i.filename.lower(): i.filename for i in infos}
        if len(self.names) != len(infos):
            raise ValueError(PLATE_ERROR)
        self.visited_bytes, self.read_paths = 0, set()
        self.roots, self.objects = {}, {}
        self.main = '3d/3dmodel.model'
        if '_rels/.rels' in self.names:
            for rel in ET.fromstring(self.read('_rels/.rels')):
                if rel.get('Type', '').endswith('/3dmodel'):
                    self.main = posixpath.normpath(rel.get('Target', '').lstrip('/')).lower()
        settings = ET.fromstring(self.read('metadata/model_settings.config')) if 'metadata/model_settings.config' in self.names else None
        plates = [p for p in settings.iter() if _tag(p) == 'plate'] if settings is not None else []
        if require_plate_mapping and not plates:
            raise ValueError(PLATE_ERROR)
        wanted, identities = None, {}
        if plates:
            selected = [p for p in plates if _metadata(p).get('plater_id') == str(plate_index + 1)]
            if len(selected) != 1:
                raise ValueError(PLATE_ERROR)
            wanted = set()
            for instance in _children(selected[0], 'model_instance'):
                values = _metadata(instance)
                if not values.get('object_id') or not str(values.get('instance_id', '0')).isdigit():
                    raise ValueError(PLATE_ERROR)
                key = values['object_id'] + ':' + str(int(values.get('instance_id', '0')))
                if key in wanted:
                    raise ValueError(PLATE_ERROR)
                wanted.add(key)
                identities[key] = values.get('identify_id', '')
        elif plate_index != 0:
            raise ValueError('A cópia do projeto não informa a distribuição entre bandejas.')
        self.settings_names = {_obj.get('id', ''): _metadata(_obj).get('name', '') for _obj in _children(settings, 'object')} if settings is not None else {}
        root = self.index(self.main)
        build = next((c for c in root if _tag(c) == 'build'), None)
        if build is None:
            raise ValueError('A bandeja não contém objetos.')
        self.entries, matched, occurrences = [], set(), {}
        for item in _children(build, 'item'):
            oid = item.get('objectid', '')
            instance = occurrences.get(oid, 0)
            occurrences[oid] = instance + 1
            key = oid + ':' + str(instance)
            if wanted is not None and key not in wanted:
                continue
            matched.add(key)
            if item.get('printable', '1') == '0':
                continue
            obj = self.objects.get((self.main, oid))
            if obj is None:
                raise ValueError(PLATE_ERROR)
            self.entries.append({'key': key, 'name': self.settings_names.get(oid) or obj.get('name', ''),
                                 'number': len(self.entries) + 1, 'identity': identities.get(key, '')})
        if wanted is not None and matched != wanted:
            raise ValueError(PLATE_ERROR)
        if not self.entries:
            raise ValueError('A bandeja ativa está vazia. Adicione um modelo no OrcaSlicer.')

    def read(self, path):
        if path not in self.names:
            raise ValueError('O projeto contém um componente inválido.')
        if path not in self.read_paths:
            self.visited_bytes += self.archive.getinfo(self.names[path]).file_size
            if self.visited_bytes > 256 * 1024 * 1024:
                raise ValueError('O objeto é grande demais para importar.')
            self.read_paths.add(path)
        raw = self.archive.read(self.names[path])
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
            raise ValueError('XML com DTD não é suportado.')
        return raw

    def index(self, path):
        if path not in self.roots:
            if not path.endswith('.model'):
                raise ValueError('O projeto contém um componente inválido.')
            root = self.roots[path] = _model_xml(self.read(path), index_only=True)
            for resource in _children(root, 'resources'):
                self.objects.update({(path, obj.get('id', '')): obj for obj in _children(resource, 'object')})
        return self.roots[path]


def list_plate_objects(capture):
    """Never import meshes or open geometry dependencies to build the catalog."""
    with zipfile.ZipFile(capture['snapshot']) as archive:
        return _PlateArchive(archive, capture['plate_index'], True).entries


def resolve_plate_object(capture, origin):
    entries = list_plate_objects(capture)
    identity = origin.get('object_identity')
    if identity and identity != '0':
        candidates = [e for e in entries if e['identity'] == identity]
    else:
        # A resource key alone can be reassigned by the native exporter.
        signature = [(e['key'], e['name'], e['identity']) for e in entries]
        candidates = [e for e in entries if e['key'] == origin['object_key']] if signature == origin.get('object_catalog') else []
    if len(candidates) != 1:
        raise ValueError(OBJECT_ERROR)
    return candidates[0]['key']


def isolate_plate(data: bytes, plate_index: int, *, require_plate_mapping=False, object_key=None) -> bytes:
    """Keep chosen build instances and all reachable parts and material metadata."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        source = _PlateArchive(archive, plate_index, require_plate_mapping)
        wanted = {e['key'] for e in source.entries}
        if object_key is not None:
            if object_key not in wanted:
                raise ValueError(OBJECT_ERROR)
            wanted = {object_key}
        reachable = set()
        def visit(path, oid, depth=0):
            key = (path, oid)
            if key in reachable:
                return
            source.index(path)
            if depth > 32 or key not in source.objects:
                raise ValueError('O projeto contém um componente inválido.')
            reachable.add(key)
            for components in _children(source.objects[key], 'components'):
                for child in _children(components, 'component'):
                    ref = next((v for k, v in child.attrib.items() if k.rsplit('}', 1)[-1] == 'path'), '')
                    child_path = (posixpath.normpath(ref.lstrip('/')) if ref.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))) if ref else path
                    visit(child_path.lower(), child.get('objectid', ''), depth + 1)
        for entry in source.entries:
            if entry['key'] in wanted:
                visit(source.main, entry['key'].split(':')[0])
        result = io.BytesIO()
        with zipfile.ZipFile(result, 'w', zipfile.ZIP_DEFLATED) as output:
            for path in source.roots:
                keep = {oid for p, oid in reachable if p == path}
                model = _model_xml(source.read(path), keep_ids=keep)
                if path == source.main:
                    build = next(c for c in model if _tag(c) == 'build')
                    occurrences = {}
                    for item in list(_children(build, 'item')):
                        oid = item.get('objectid', '')
                        index = occurrences.get(oid, 0)
                        occurrences[oid] = index + 1
                        if oid + ':' + str(index) not in wanted:
                            build.remove(item)
                output.writestr(source.names[path], ET.tostring(model, encoding='utf-8', xml_declaration=True))
            for name in ('_rels/.rels', '[content_types].xml', 'metadata/model_settings.config', 'metadata/project_settings.config'):
                if name in source.names:
                    output.writestr(source.names[name], source.read(name))
        return result.getvalue()


def plate_geometry_digest(meshes) -> str:
    digest = hashlib.sha256()
    for mesh in meshes:
        digest.update(mesh.vertices.tobytes())
        digest.update(mesh.faces.tobytes())
        digest.update(mesh.triangle_slots.tobytes())
        digest.update(json.dumps(mesh.slot_colors, sort_keys=True).encode())
    return digest.hexdigest()


def capture_plate_snapshot(host, storage: Path):
    """Only the native project-copy call runs here, on Orca's UI thread."""
    plater_getter, model_getter = getattr(host, 'plater', None), getattr(host, 'model', None)
    if not callable(plater_getter) or not callable(model_getter):
        raise ValueError('Abra o Crochê Studio dentro do OrcaSlicer para importar da bandeja.')
    plater, model = plater_getter(), model_getter()
    plate_index = int(model.current_plate_index())
    folder = storage / 'captures'
    folder.mkdir(parents=True, exist_ok=True)
    snapshot = folder / ('bandeja-' + uuid.uuid4().hex + '.3mf')
    plater.export_3mf_copy(str(snapshot))
    if int(model.current_plate_index()) != plate_index:
        raise ValueError('A bandeja mudou durante a captura. Importe novamente a bandeja ativa.')
    if not snapshot.is_file():
        raise ValueError('O OrcaSlicer não gerou a cópia da bandeja.')
    if snapshot.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('O projeto é grande demais para importar da bandeja.')
    project_path = str(plater.project_path()) if callable(getattr(plater, 'project_path', None)) else ''
    name = Path(project_path).stem if project_path else 'Modelo_da_bandeja'
    return {'snapshot': snapshot, 'filename': name + '.3mf', 'plate_index': plate_index}


def read_plate_snapshot(capture, check=None, *, object_key=None):
    if check:
        check()
    data = isolate_plate(Path(capture['snapshot']).read_bytes(), capture['plate_index'], require_plate_mapping=True, object_key=object_key)
    if len(data) > MAX_IMPORT_BYTES:
        raise ValueError('O objeto excede 64 MiB; reduza a malha antes de importar.')
    if check:
        check()
    meshes = import_model(data, capture['filename'])
    if check:
        check()
    return meshes, plate_geometry_digest(meshes)


def capture_active_plate(host, storage: Path):
    """Legacy analysis API. Product imports always choose a logical object."""
    capture = capture_plate_snapshot(host, storage)
    meshes, digest = read_plate_snapshot(capture)
    return meshes, capture['filename'], capture['snapshot'], digest, capture['plate_index']

# ===========================================================================
# MODULE: crochet_studio.surface_selection
# ===========================================================================

"""Selectable smooth surfaces, separated at sharp edges and material boundaries."""
pass  # [bundled] hoisted __future__ import

import numpy as np


def assign_surface_regions(meshes) -> list[dict]:
    catalog = []
    next_id = 1
    for part_index, mesh in enumerate(meshes):
        faces = mesh.faces
        edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        _, inverse, counts = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
        order = np.argsort(inverse, kind='stable')
        starts = np.cumsum(counts) - counts
        start = starts[counts == 2]
        owners = np.tile(np.arange(len(faces)), 3)
        a, b = owners[order[start]], owners[order[start + 1]]
        normals = mesh.compute_face_normals()
        smooth = ((normals[a] * normals[b]).sum(axis=1) >= np.cos(np.deg2rad(50.)))
        smooth &= mesh.triangle_slots[a] == mesh.triangle_slots[b]
        parent = list(range(len(faces)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for left, right in zip(a[smooth].tolist(), b[smooth].tolist()):
            left, right = find(left), find(right)
            if left != right:
                parent[right] = left
        roots = np.fromiter((find(i) for i in range(len(faces))), dtype=np.int32, count=len(faces))
        unique, labels, sizes = np.unique(roots, return_inverse=True, return_counts=True)
        # Largest surface first, for a useful selector on triangulated models.
        rank = np.argsort(-sizes, kind='stable')
        ids = np.empty(len(unique), dtype=np.uint32)
        ids[rank] = np.arange(next_id, next_id + len(unique), dtype=np.uint32)
        mesh.surface_ids = ids[labels]
        for local_index, group in enumerate(rank):
            sid = int(ids[group])
            suffix = f' · superfície {local_index + 1}' if len(unique) > 1 else ''
            catalog.append({'id': sid, 'part_index': part_index, 'name': mesh.name + suffix,
                            'part_name':mesh.name,'region_index':local_index+1,'region_count':len(unique),
                            'faces': int(sizes[group])})
        next_id += len(unique)
    return catalog

# ===========================================================================
# MODULE: crochet_studio.presets_catalog
# ===========================================================================

"""Factory presets catalog and user presets CRUD for Orca Crochet Studio.

Includes 10 built-in curated presets covering planters, vases, baskets, and multi-color modifiers,
plus persistent JSON storage in OrcaSlicer's user plugin directory.
"""

pass  # [bundled] hoisted __future__ import

import copy
import json
import random
import re
import time
from pathlib import Path
from typing import Any

pass  # [bundled] resolved intra-package import

BUILTIN_PRESETS: list[dict[str, Any]] = [
    {
        "id": "builtin_cable_nordic",
        "name": "Cachepô Trança Nórdica",
        "category": "Planters",
        "author": "Orca Crochet Studio",
        "description": "Cachepot bojudo aconchegante com tranças grossas em alto relevo e canaletas profundas.",
        "params": {
            "name": "Cachepo_Tranca_Nordica",
            "studio_mode": "generator",
            "stitch_type": "cable",
            "shape_type": "vase_pchip",
            "diameter_bottom_mm": 80.0,
            "diameter_waist_mm": 115.0,
            "diameter_top_mm": 95.0,
            "height_mm": 110.0,
            "wall_thickness_mm": 1.8,
            "base_thickness_mm": 2.5,
            "yarn_diameter_mm": 4.2,
            "stitch_density_u": 18,
            "stitch_density_v": 24,
            "relief_depth_mm": 2.6,
        },
    },
    {
        "id": "builtin_jersey_minimal",
        "name": "Vaso Ponto Meia Minimalista",
        "category": "Vases",
        "author": "Orca Crochet Studio",
        "description": "Malha clássica de suéter com pontos em V uniformes sobre vaso cilíndrico elegante.",
        "params": {
            "name": "Vaso_Ponto_Meia",
            "studio_mode": "generator",
            "stitch_type": "jersey",
            "shape_type": "cylinder",
            "diameter_bottom_mm": 70.0,
            "diameter_waist_mm": 70.0,
            "diameter_top_mm": 70.0,
            "height_mm": 135.0,
            "wall_thickness_mm": 1.6,
            "base_thickness_mm": 2.2,
            "yarn_diameter_mm": 2.8,
            "stitch_density_u": 28,
            "stitch_density_v": 40,
            "relief_depth_mm": 1.8,
        },
    },
    {
        "id": "builtin_basket_rustic",
        "name": "Cesto Cestaria Rústica",
        "category": "Baskets",
        "author": "Orca Crochet Studio",
        "description": "Cesto cônico com padrão xadrez de fitas sobrepostas simulando palha e vime natural.",
        "params": {
            "name": "Cesto_Cestaria_Rustica",
            "studio_mode": "generator",
            "stitch_type": "basketweave",
            "shape_type": "cone_planter",
            "diameter_bottom_mm": 85.0,
            "diameter_waist_mm": 110.0,
            "diameter_top_mm": 130.0,
            "height_mm": 95.0,
            "wall_thickness_mm": 2.0,
            "base_thickness_mm": 2.8,
            "yarn_diameter_mm": 5.0,
            "stitch_density_u": 16,
            "stitch_density_v": 16,
            "relief_depth_mm": 2.2,
        },
    },
    {
        "id": "builtin_maxi_yarn_cup",
        "name": "Porta-Canetas Fio de Malha Maxi",
        "category": "Desk",
        "author": "Orca Crochet Studio",
        "description": "Ponto de tricô espesso maxi-crochê com toque tátil pronunciado para escritório.",
        "params": {
            "name": "Porta_Canetas_Maxi",
            "studio_mode": "generator",
            "stitch_type": "jersey",
            "shape_type": "cylinder",
            "diameter_bottom_mm": 75.0,
            "diameter_waist_mm": 75.0,
            "diameter_top_mm": 75.0,
            "height_mm": 105.0,
            "wall_thickness_mm": 2.2,
            "base_thickness_mm": 2.6,
            "yarn_diameter_mm": 5.5,
            "stitch_density_u": 14,
            "stitch_density_v": 20,
            "relief_depth_mm": 2.5,
        },
    },
    {
        "id": "builtin_cable_succulent",
        "name": "Mini Cachepô de Suculenta",
        "category": "Planters",
        "author": "Orca Crochet Studio",
        "description": "Modelo compacto perfeito para impressão rápida de suculentas em 1 hora.",
        "params": {
            "name": "Mini_Cachepo_Suculenta",
            "studio_mode": "generator",
            "stitch_type": "cable",
            "shape_type": "cone_planter",
            "diameter_bottom_mm": 55.0,
            "diameter_waist_mm": 70.0,
            "diameter_top_mm": 75.0,
            "height_mm": 65.0,
            "wall_thickness_mm": 1.4,
            "base_thickness_mm": 2.0,
            "yarn_diameter_mm": 3.0,
            "stitch_density_u": 16,
            "stitch_density_v": 16,
            "relief_depth_mm": 1.8,
        },
    },
    {
        "id": "builtin_planter_with_saucer",
        "name": "Cachepô Cestaria com Pratinho",
        "category": "Planters",
        "author": "Orca Crochet Studio",
        "description": "Conjunto completo com vaso de cestaria e prato coletor de água perfeitamente ajustado.",
        "params": {
            "name": "Cachepo_Com_Pratinho",
            "studio_mode": "generator",
            "stitch_type": "basketweave",
            "shape_type": "cone_planter",
            "diameter_bottom_mm": 80.0,
            "diameter_waist_mm": 100.0,
            "diameter_top_mm": 115.0,
            "height_mm": 100.0,
            "has_saucer_tray": True,
            "export_target": "model_with_saucer",
            "wall_thickness_mm": 1.8,
            "base_thickness_mm": 2.4,
            "relief_depth_mm": 2.0,
        },
    },
    {
        "id": "builtin_tulip_fine_knit",
        "name": "Vaso Tulipa Crochê Fino",
        "category": "Vases",
        "author": "Orca Crochet Studio",
        "description": "Vaso curvilíneo alto com textura de ponto meia denso e acabamento premium.",
        "params": {
            "name": "Vaso_Tulipa_Croche",
            "studio_mode": "generator",
            "stitch_type": "jersey",
            "shape_type": "vase_pchip",
            "diameter_bottom_mm": 65.0,
            "diameter_waist_mm": 120.0,
            "diameter_top_mm": 85.0,
            "height_mm": 180.0,
            "wall_thickness_mm": 1.6,
            "base_thickness_mm": 2.5,
            "stitch_density_u": 32,
            "stitch_density_v": 56,
            "relief_depth_mm": 1.5,
        },
    },
    {
        "id": "builtin_santa_modifier_example",
        "name": "Modificador: Papai Noel Tricô",
        "category": "Modifier",
        "author": "Orca Crochet Studio",
        "description": "Preset exemplo para aplicar ponto de trança na roupa vermelha mantendo pele e cinto lisos.",
        "params": {
            "name": "Papai_Noel_Trico",
            "studio_mode": "modifier",
            "stitch_type": "cable",
            "active_color_slots": [1, 3],
            "feathering_radius_mm": 1.8,
            "yarn_diameter_mm": 3.8,
            "relief_depth_mm": 2.0,
        },
    },
    {
        "id": "builtin_double_cable_pot",
        "name": "Cachepô Trança Dupla Barroca",
        "category": "Planters",
        "author": "Orca Crochet Studio",
        "description": "Tranças em espiral cruzada com relevo profundo e estética escandinava.",
        "params": {
            "name": "Cachepo_Tranca_Dupla",
            "studio_mode": "generator",
            "stitch_type": "cable",
            "shape_type": "vase_pchip",
            "diameter_bottom_mm": 90.0,
            "diameter_waist_mm": 130.0,
            "diameter_top_mm": 110.0,
            "height_mm": 125.0,
            "wall_thickness_mm": 2.0,
            "base_thickness_mm": 2.8,
            "relief_depth_mm": 3.0,
            "stitch_density_u": 24,
            "stitch_density_v": 32,
        },
    },
    {
        "id": "builtin_wicker_fruit_bowl",
        "name": "Fruteira Cestaria Rasa",
        "category": "Home",
        "author": "Orca Crochet Studio",
        "description": "Tigela de abertura larga com padrão de vime trançado e base estável.",
        "params": {
            "name": "Fruteira_Cestaria",
            "studio_mode": "generator",
            "stitch_type": "basketweave",
            "shape_type": "cone_planter",
            "diameter_bottom_mm": 110.0,
            "diameter_waist_mm": 160.0,
            "diameter_top_mm": 190.0,
            "height_mm": 70.0,
            "wall_thickness_mm": 2.2,
            "base_thickness_mm": 3.0,
            "relief_depth_mm": 2.4,
            "stitch_density_u": 28,
            "stitch_density_v": 14,
        },
    },
]


def _resolve_presets_dir(storage_dir: Path | str | None = None) -> Path:
    if storage_dir:
        p = Path(storage_dir) / "presets"
    else:
        p = Path.home() / "AppData" / "Roaming" / "OrcaSlicer" / "orca_plugins" / "plugin_data" / "orca_crochet_generator" / "presets"
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_user_presets(storage_dir: Path | str | None = None) -> list[dict[str, Any]]:
    pdir = _resolve_presets_dir(storage_dir)
    user_presets: list[dict[str, Any]] = []
    if not pdir.is_dir():
        return user_presets

    for fpath in sorted(pdir.glob("*.json")):
        try:
            data = json.loads(fpath.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "id" in data and "name" in data and "params" in data:
                data["params"] = normalize_params(data["params"])
                user_presets.append(data)
        except Exception:
            continue
    return user_presets


def save_user_preset(name: str, params: dict[str, Any], storage_dir: Path | str | None = None) -> dict[str, Any]:
    pdir = _resolve_presets_dir(storage_dir)
    clean_name = name.strip() or "Meu Preset Croche"
    preset_id = f"user_{int(time.time())}_{random.randint(100, 999)}"
    record = {
        "id": preset_id,
        "name": clean_name,
        "category": "User",
        "author": "Usuario",
        "description": "Preset personalizado criado no Orca Crochet Studio",
        "params": normalize_params(params),
    }
    fpath = pdir / f"{preset_id}.json"
    fpath.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    return record


def delete_user_preset(preset_id: str, storage_dir: Path | str | None = None) -> bool:
    if not re.fullmatch(r"user_\d+_\d+", preset_id):
        return False
    pdir = _resolve_presets_dir(storage_dir)
    target = pdir / f"{preset_id}.json"
    if target.is_file():
        target.unlink()
        return True
    return False


def generate_random_printable_params(base_params: dict[str, Any] | None = None, seed: int | None = None) -> dict[str, Any]:
    rng = random.Random(seed)
    p = copy.deepcopy(base_params or DEFAULT_PARAMS)

    p["stitch_type"] = rng.choice(["amigurumi", "jersey", "cable", "basketweave"])
    p["shape_type"] = rng.choice(["cylinder", "vase_pchip", "cone_planter"])

    p["height_mm"] = round(rng.uniform(70.0, 160.0), 1)
    p["diameter_bottom_mm"] = round(rng.uniform(50.0, 95.0), 1)
    p["diameter_top_mm"] = round(rng.uniform(60.0, 120.0), 1)
    p["diameter_waist_mm"] = round(rng.uniform(p["diameter_bottom_mm"], p["diameter_bottom_mm"] + 40.0), 1)

    p["stitch_density_u"] = rng.choice([16, 20, 24, 28, 32])
    p["stitch_density_v"] = rng.choice([18, 24, 30, 36, 42])
    p["relief_depth_mm"] = round(rng.uniform(1.4, 2.8), 2)
    p["yarn_diameter_mm"] = round(rng.uniform(2.5, 5.0), 2)

    return normalize_params(p)

# ===========================================================================
# MODULE: crochet_studio.exporters
# ===========================================================================

"""Binary STL and multi-object OrcaSlicer 3MF exporters for Orca Crochet Studio.

Guarantees:
- Fast vectorized binary STL output (NumPy struct buffer packing).
- Standard-compliant `.3mf` multi-part project archives with separate mesh objects.
- Case-insensitive sanitization of reserved audit path keywords (`secret`, `cert`, `conf`).
"""

pass  # [bundled] hoisted __future__ import

import io
import re
import struct
import zipfile
from xml.sax.saxutils import escape
from pathlib import Path
from typing import Sequence

import numpy as np

pass  # [bundled] resolved intra-package import

FORBIDDEN_AUDIT_KEYWORDS: tuple[str, ...] = ("secret", "cert", "conf")


def sanitize_filename(base_name: str) -> str:
    """Sanitize string for safe filesystem usage and remove OrcaSlicer audit denied keywords."""
    clean = re.sub(r"[^\w\-_.]", "_", base_name.strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    lower_s = clean.lower()
    for kw in FORBIDDEN_AUDIT_KEYWORDS:
        if kw in lower_s:
            clean = re.sub(re.escape(kw), "item", clean, flags=re.IGNORECASE)
    return clean or "crochet_export"


def write_binary_stl(filepath: Path | str, meshes: MeshData | Sequence[MeshData]) -> Path:
    """Export one or multiple MeshData objects as an ultra-fast binary STL."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    mesh_list: list[MeshData] = [meshes] if isinstance(meshes, MeshData) else list(meshes)
    total_triangles = sum(m.face_count for m in mesh_list)

    # 80-byte header
    header_str = f"Orca Crochet Studio Binary STL (v1.5.0, {total_triangles} triangles)"
    header_bytes = header_str.encode("ascii", errors="replace")[:80].ljust(80, b"\x00")

    dtype_record = np.dtype(
        [
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )

    records = np.zeros(total_triangles, dtype=dtype_record)
    offset = 0

    for m in mesh_list:
        n_tris = m.face_count
        if n_tris == 0:
            continue
        f_norms = m.compute_face_normals()
        f_verts = m.vertices[m.faces]  # Shape: (n_tris, 3, 3)

        records["normal"][offset : offset + n_tris] = f_norms
        records["v0"][offset : offset + n_tris] = f_verts[:, 0, :]
        records["v1"][offset : offset + n_tris] = f_verts[:, 1, :]
        records["v2"][offset : offset + n_tris] = f_verts[:, 2, :]
        records["attr"][offset : offset + n_tris] = 0
        offset += n_tris

    with open(out_path, "wb") as fh:
        fh.write(header_bytes)
        fh.write(struct.pack("<I", total_triangles))
        fh.write(records.tobytes())

    return out_path


def write_orca_3mf(
    filepath: Path | str,
    meshes: Sequence[MeshData],
    plate_name: str = "Placa_Orca_Croche",
) -> Path:
    """Package MeshData geometries into an OrcaSlicer-native multi-object `.3mf` archive."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    mesh_list = list(meshes)
    if not mesh_list:
        raise ValueError("Cannot write empty 3MF archive (zero meshes provided).")

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodelxml"/>\n'
        '  <Default Extension="config" ContentType="application/xml"/>\n'
        "</Types>\n"
    )

    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        "</Relationships>\n"
    )

    # Build 3D/3dmodel.model
    model_lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="pt-BR" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">',
        "  <metadata name=\"Application\">Orca Crochet Studio</metadata>",
        f"  <metadata name=\"Title\">{escape(plate_name)}</metadata>",
        "  <resources>",
    ]

    # Filament numbers are global in Orca. Keep sparse IDs and equal RGBs in
    # different slots; silently renumbering them would repaint the print.
    slot_palette = {}
    for m in mesh_list:
        if len(m.triangle_slots) != m.face_count:
            raise ValueError('A quantidade de materiais não corresponde às faces da malha.')
        for raw_slot in np.unique(m.triangle_slots):
            slot = int(raw_slot)
            color = m.slot_colors.get(slot)
            if slot != raw_slot or not 1 <= slot <= 16:
                raise ValueError('Slot de material fora do intervalo 1–16.')
            if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
                raise ValueError('A malha contém uma cor de material ausente ou inválida.')
            if slot in slot_palette and slot_palette[slot].upper() != color.upper():
                raise ValueError('O mesmo slot de filamento possui cores conflitantes entre as partes.')
            slot_palette[slot] = color
    palette = {(slot, color):index for index,(slot,color) in enumerate(sorted(slot_palette.items()))}
    material_id = len(mesh_list) + 1
    model_lines.append(f'    <basematerials id="{material_id}">')
    for (slot, color), index in palette.items():
        model_lines.append(f'      <base name="Material {slot}" displaycolor="{color}FF"/>')
    model_lines.append('    </basematerials>')
    build_items: list[str] = []
    settings_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']
    paint_codes = {slot: (f'{slot << 2:X}' if slot < 3 else f'{slot - 3:X}C') for slot in slot_palette}

    for obj_id, m in enumerate(mesh_list, start=1):
        clean_name = sanitize_filename(m.name)
        slots, counts = np.unique(m.triangle_slots, return_counts=True)
        default_slot = int(slots[np.argmax(counts)])
        settings_lines.extend([
            f'  <object id="{obj_id}">',
            f'    <metadata key="name" value="{clean_name}"/>',
            f'    <metadata key="extruder" value="{default_slot}"/>',
            f'    <part id="{obj_id}" subtype="normal_part">',
            f'      <metadata key="name" value="{clean_name}"/>',
            f'      <metadata key="extruder" value="{default_slot}"/>',
            '    </part>', '  </object>',
        ])
        model_lines.append(f'    <object id="{obj_id}" type="model" name="{clean_name}">')
        model_lines.append("      <mesh>")
        model_lines.append("        <vertices>")
        # Nine significant digits round-trip every float32 coordinate, including
        # tiny features that fixed decimal rounding can collapse into one point.
        for v in m.vertices:
            model_lines.append(f'          <vertex x="{v[0]:.9g}" y="{v[1]:.9g}" z="{v[2]:.9g}"/>')
        model_lines.append("        </vertices>")
        model_lines.append("        <triangles>")
        for face_index, f in enumerate(m.faces):
            slot = int(m.triangle_slots[face_index])
            material_index = palette[(slot, slot_palette[slot])]
            # Orca reads paint_color into mmu_segmentation_facets; core p1
            # alone is insufficient. Keep core RGB too for other 3MF readers.
            model_lines.append(f'          <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}" pid="{material_id}" p1="{material_index}" paint_color="{paint_codes[slot]}"/>')
        model_lines.append("        </triangles>")
        model_lines.append("      </mesh>")
        model_lines.append("    </object>")

        build_items.append(f'    <item objectid="{obj_id}"/>')

    model_lines.append("  </resources>")
    model_lines.append("  <build>")
    model_lines.extend(build_items)
    model_lines.append("  </build>")
    model_lines.append("</model>\n")

    model_xml = "\n".join(model_lines)
    settings_lines.append('</config>')

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr('Metadata/model_settings.config', '\n'.join(settings_lines))
        # No project_settings.config: import into the user's existing plate
        # with its original palette, without replacing printer/process presets.

    return out_path

# ===========================================================================
# MODULE: crochet_studio.studio_engine
# ===========================================================================

"""Mesmo caminho de geometria para prévia, exportação e envio para a mesa."""
pass  # [bundled] hoisted __future__ import

from typing import Any
import base64
import numpy as np

pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import


def subdivide_mesh(mesh: MeshData, edge_target: float, max_faces: int = 160_000, progress=None) -> MeshData:
    """Split long shared edges conformingly, within a strict triangle budget.

    Splitting every face wastes the budget on already dense details. Each
    selected edge is split on all adjacent faces, avoiding open T junctions.
    """
    vertices, faces = mesh.vertices.copy(), mesh.faces.copy()
    slots = mesh.triangle_slots.copy()
    surfaces = getattr(mesh, 'surface_ids', None)
    if surfaces is not None:
        surfaces = surfaces.copy()
    surface_normals = mesh.compute_vertex_normals()
    for _ in range(8):
        if progress:
            progress('refining')
        if len(faces) >= max_faces:
            break
        edge_rows = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
        unique, inverse, incidence = np.unique(np.sort(edge_rows, axis=1), axis=0,
                                               return_inverse=True, return_counts=True)
        lengths = np.linalg.norm(vertices[unique[:, 0]] - vertices[unique[:, 1]], axis=1)
        candidates = np.flatnonzero(lengths > edge_target)
        if not len(candidates):
            break
        # Each edge adds one triangle on each incident face.
        order = candidates[np.argsort(-lengths[candidates], kind='stable')]
        chosen = order[np.cumsum(incidence[order]) <= max_faces - len(faces)]
        if not len(chosen):
            break
        midpoint = np.full(len(unique), -1, dtype=np.int64)
        midpoint[chosen] = len(vertices) + np.arange(len(chosen))
        vertices = np.concatenate([vertices, vertices[unique[chosen]].mean(axis=1)])
        interpolated = surface_normals[unique[chosen]].sum(axis=1)
        interpolated /= np.maximum(np.linalg.norm(interpolated, axis=1, keepdims=True), 1e-8)
        surface_normals = np.concatenate([surface_normals, interpolated])
        ab, bc, ca = midpoint[inverse.reshape(3, -1)]
        code = (ab >= 0).astype(np.int8) + 2 * (bc >= 0) + 4 * (ca >= 0)
        new_faces, new_slots, new_surfaces = [], [], []
        for pattern in range(8):
            take = code == pattern
            if not np.any(take):
                continue
            a, b, c = faces[take].T
            x, y, z = ab[take], bc[take], ca[take]
            triangles = {
                0: ((a,b,c),),
                1: ((a,x,c),(x,b,c)),
                2: ((b,y,a),(y,c,a)),
                4: ((c,z,b),(z,a,b)),
                3: ((b,y,x),(c,a,y),(a,x,y)),
                6: ((c,z,y),(a,b,z),(b,y,z)),
                5: ((a,x,z),(b,c,x),(c,z,x)),
                7: ((a,x,z),(x,b,y),(z,y,c),(x,y,z)),
            }[pattern]
            for triangle in triangles:
                new_faces.append(np.column_stack(triangle))
                new_slots.append(slots[take])
                if surfaces is not None:
                    new_surfaces.append(surfaces[take])
        faces = np.concatenate(new_faces)
        slots = np.concatenate(new_slots)
        if surfaces is not None:
            surfaces = np.concatenate(new_surfaces)
    out = MeshData(vertices, faces, mesh.name)
    out.triangle_slots, out.slot_colors = slots, dict(mesh.slot_colors)
    out.surface_normals = surface_normals
    if surfaces is not None:
        out.surface_ids = surfaces
    return out


def build_studio_meshes(params: dict[str, Any], imported: list[MeshData] | None = None, apply_crochet: bool = True, progress=None) -> list[MeshData]:
    p = normalize_params(params)
    if p["studio_mode"] != "modifier":
        return collect_target_meshes(p)
    if not imported:
        raise ValueError("Importe um STL ou 3MF antes de aplicar a textura.")
    if not apply_crochet or p['crochet_intensity'] == 0:
        return list(imported)
    selected_surfaces = p.get('selected_surface_ids')
    if selected_surfaces is not None:
        if not selected_surfaces:
            return list(imported)
        if any(not hasattr(m, 'surface_ids') for m in imported):
            assign_surface_regions(imported)
    output = []
    active = set(p["active_color_slots"])
    disabled_parts = set(p.get("disabled_part_indices", []))
    lo = min(float(m.vertices[:, 2].min()) for m in imported)
    hi = max(float(m.vertices[:, 2].max()) for m in imported)
    texture_params = dict(p, height_mm=max(hi - lo, 1.),
                          relief_depth_mm=p['relief_depth_mm'] * p['crochet_intensity'] / 100.)
    edge_target = max(.18, min(p["yarn_diameter_mm"] * .12, .5))
    selected = [i for i,m in enumerate(imported)
                if i not in disabled_parts and np.any(np.isin(m.triangle_slots, list(active)) &
                    (np.isin(m.surface_ids, selected_surfaces) if selected_surfaces is not None else True))]
    selected_faces = sum(imported[i].face_count for i in selected)
    # A plate may contain the original plus an earlier crochet result. Accept
    # their existing geometry without growing the refinement budget past it.
    refinement_budget = max(1_000_000, sum(m.face_count for m in imported))
    selected_budget = refinement_budget - sum(m.face_count for i,m in enumerate(imported) if i not in selected)
    for part_idx, original in enumerate(imported):
        if part_idx not in selected:
            output.append(original)
            continue
        part_budget = max(original.face_count, int(selected_budget * original.face_count / max(1, selected_faces)))
        source = subdivide_mesh(original, edge_target, max_faces=part_budget, progress=progress)
        slot_ids, active_ids = source.triangle_slots, active
        if selected_surfaces is not None:
            slot_ids = (np.isin(source.triangle_slots, list(active)) &
                        np.isin(source.surface_ids, selected_surfaces)).astype(np.int32)
            active_ids = {1}
        if progress:
            progress('masking')
        mask = compute_vertex_mask(source.vertices, source.faces, slot_ids, active_ids,
                                   z_min=p["mask_z_min_mm"], z_max=p["mask_z_max_mm"],
                                   feather_radius=p["feathering_radius_mm"])
        # Keep the original contact plane flat, instead of embossing below it.
        base_fade = np.clip((source.vertices[:, 2] - lo) / max(.3, p["yarn_diameter_mm"] * .5), 0., 1.)
        mask *= base_fade * base_fade * (3. - 2. * base_fade)
        if progress:
            progress('texturing')
        modified = modify_imported_mesh(source, texture_params, mask)
        modified.triangle_slots, modified.slot_colors = source.triangle_slots, dict(source.slot_colors)
        if hasattr(source, 'surface_ids'):
            modified.surface_ids = source.surface_ids
        output.append(modified)
    if sum(m.face_count for m in output) > 2_000_000:
        raise ValueError("Resultado excede 2 milhões de triângulos; simplifique o arquivo de entrada.")
    return output


def mesh_preview(meshes: list[MeshData], request_id: int = 0) -> dict[str, Any]:
    """Geometria e dimensões reais, sem estimativas fictícias de filamento ou suporte."""
    all_vertices = np.concatenate([m.vertices for m in meshes])
    bounds = [all_vertices.min(axis=0).tolist(), all_vertices.max(axis=0).tolist()]
    total = sum(m.face_count for m in meshes)
    # Transfer large meshes as typed buffers, without dropping surface faces.
    # This avoids millions of Python/JS scalar objects and keeps float32 bits.
    packed = total > 100_000
    parts = []
    for m in meshes:
        used, inverse = np.unique(m.faces, return_inverse=True)
        vertices = m.vertices[used]
        faces = inverse.reshape(-1, 3)
        normals = m.compute_vertex_normals()[used]
        item = {"name": m.name, "colors": m.slot_colors,
                "face_count": len(faces), "vertex_count": len(used)}
        if packed:
            item["encoding"] = "base64-le"
            for key, value, dtype in (("vertices", vertices, "<f4"), ("faces", faces, "<u4"),
                                      ("normals", normals, "<f4"), ("slots", m.triangle_slots, "<u4")):
                item[key] = base64.b64encode(np.asarray(value, dtype=dtype).tobytes()).decode("ascii")
            if hasattr(m, 'surface_ids'):
                item['surface_ids'] = base64.b64encode(np.asarray(m.surface_ids, dtype='<u4').tobytes()).decode('ascii')
        else:
            item.update(vertices=vertices.tolist(), faces=faces.tolist(),
                        normals=np.round(normals, 5).tolist(), slots=m.triangle_slots.tolist())
            if hasattr(m, 'surface_ids'):
                item['surface_ids'] = m.surface_ids.tolist()
        parts.append(item)

    return {"type": "mesh_preview", "request_id": request_id, "meshes": parts,
            "bounds": bounds, "triangles": total, "sampled": False}

# ===========================================================================
# MODULE: crochet_studio.background_jobs
# ===========================================================================

"""Serialized pure-data work; SDK calls and result delivery stay on the UI thread."""
pass  # [bundled] hoisted __future__ import
import threading

GEOMETRY_LOCK = threading.Lock()


class OperationCancelled(Exception):
    pass


class BackgroundJobs:
    def __init__(self):
        self._lock = threading.Lock()
        self._generation = 0
        self._job = None

    def busy(self):
        with self._lock:
            return self._job is not None

    def cancel(self):
        with self._lock:
            self._generation += 1
            self._job = None

    def start(self, action, operation_id, worker):
        with self._lock:
            if self._job is not None:
                raise ValueError('Aguarde a operação em andamento.')
            self._generation += 1
            generation = self._generation
            job = {'action':action,'operation_id':operation_id,'state':'running'}
            self._job = job

        def check():
            with self._lock:
                if generation != self._generation:
                    raise OperationCancelled()

        def work():
            try:
                with GEOMETRY_LOCK:
                    check()
                    result = worker(check)
                    check()
                    with self._lock:
                        if generation == self._generation:
                            job.update(state='complete',result=result)
            except OperationCancelled:
                pass
            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        job.update(state='error',message=str(exc))

        threading.Thread(target=work,name='CrochetPlateOperation',daemon=True).start()

    def poll(self, operation_id):
        with self._lock:
            job = self._job
            if job is None or job['operation_id'] != operation_id:
                return {'type':'operation_progress','operation_id':operation_id,'state':'cancelled'}
            if job['state'] == 'running':
                return {'type':'operation_progress','action':job['action'],'operation_id':operation_id,'state':'running'}
            self._job = None
            if job['state'] == 'error':
                return {'type':'action_result','action':job['action'],'operation_id':operation_id,'ok':False,'message':job['message']}
            return dict(job,type='operation_complete')

# ===========================================================================
# MODULE: crochet_studio.preview_jobs
# ===========================================================================

"""Pure geometry workers; the main host thread polls and posts UI messages."""
pass  # [bundled] hoisted __future__ import

import threading
from copy import deepcopy
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import


class PreviewCancelled(Exception):
    pass


class PreviewJobs:
    def __init__(self, builder=None, packer=None):
        self._builder = builder or build_studio_meshes
        self._packer = packer or mesh_preview
        self._lock = threading.Lock()
        self._compute_lock = GEOMETRY_LOCK
        self._generation = 0
        self._job = None

    def cancel(self):
        with self._lock:
            self._generation += 1
            self._job = None

    def start(self, request_id, params, meshes, apply_crochet):
        params, meshes = deepcopy(params), list(meshes) if meshes is not None else None
        params['crochet_intensity'] = normalize_params(params)['crochet_intensity']
        with self._lock:
            self._generation += 1
            generation = self._generation
            job = {'request_id':request_id,'phase':'preparing','state':'running',
                   'params':dict(params),'apply_crochet':bool(apply_crochet),'payload':None,'meshes':None}
            self._job = job

        def progress(phase):
            with self._lock:
                if generation != self._generation:
                    raise PreviewCancelled()
                job['phase'] = phase

        def work():
            try:
                # Serialize heavy workers: rapid selection changes cannot multiply memory use.
                with self._compute_lock:
                    progress('preparing')
                    result = self._builder(params, meshes, apply_crochet=apply_crochet, progress=progress)
                    progress('packing')
                    payload = self._packer(result, request_id)
                    payload['apply_crochet'] = bool(apply_crochet)
                    progress('ready')
                    with self._lock:
                        if generation == self._generation:
                            job.update(state='complete',payload=payload,meshes=result if apply_crochet else None)
            except PreviewCancelled:
                return
            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        job.update(state='error',error=str(exc))

        threading.Thread(target=work, name='CrochetPreview', daemon=True).start()

    def poll(self, request_id):
        with self._lock:
            job = self._job
            if job is None or job['request_id'] != request_id:
                return {'type':'preview_progress','request_id':request_id,'state':'cancelled'}
            if job['state'] == 'error':
                return {'type':'action_result','action':'preview','ok':False,
                        'request_id':request_id,'message':job['error']}
            if job['state'] == 'complete' and job['payload'] is not None:
                payload, job['payload'] = job['payload'], None
                return payload
            return {'type':'preview_progress','request_id':request_id,'state':job['state'],'phase':job['phase']}

    def completed_meshes(self, request_id, surface_ids, crochet_intensity=100):
        intensity = normalize_params({'crochet_intensity': crochet_intensity})['crochet_intensity']
        with self._lock:
            job = self._job
            if (job is None or job['request_id'] != request_id or job['state'] != 'complete' or
                    not job['apply_crochet'] or
                    job['params']['crochet_intensity'] != intensity or
                    sorted(job['params'].get('selected_surface_ids') or []) != sorted(surface_ids)):
                return None
            return job['meshes']

# ===========================================================================
# MODULE: crochet_studio.i18n
# ===========================================================================

"""Data-only offline language packs, embedded in the standalone distribution."""
pass  # [bundled] hoisted __future__ import
import json
from pathlib import Path

_BUNDLED_LANGUAGE_PACKS = {'cs': {'schema_version': 1, 'code': 'cs', 'native_name': 'Čeština', 'direction': 'ltr', 'order': 8, 'translations': {'support_project': 'Podpořit tento projekt', 'tagline': 'Váš model přímo z tiskové podložky.', 'language_label': 'Jazyk', 'step_model': 'Model z OrcaSliceru', 'step_surface': 'Kam použít', 'surface_question': 'Na kterou plochu použít háčkování?', 'import_button': 'Načíst z podložky', 'refresh_button': 'Aktualizovat z podložky', 'surface_placeholder': 'Vyberte na modelu', 'surface_all': 'Celý povrch', 'surface_number': 'Plocha {number}', 'surface_pick_help': 'Klikněte na plochu modelu nebo ji vyberte ze seznamu.', 'selected_one': 'Plocha je vybrána.', 'selected_all': 'Je vybrán celý povrch.', 'preview_button': 'Náhled', 'preview_working': 'Načítání…', 'apply_button': 'Použít háčkování', 'apply_working': 'Používání…', 'applied_button': 'Háčkování použito', 'apply_note': 'Na podložku bude přidána verze s háčkováním. Originál zůstane zachován.', 'viewer_name': 'Váš model', 'empty_title': 'Začněte s tiskovou podložkou', 'empty_help': 'Vyberte podložku v OrcaSliceru a klikněte na „Načíst z podložky“.', 'viewer_hint': 'Kliknutí vybere · tažení otáčí · kolečko přibližuje', 'original': 'Originál', 'crochet_preview': 'Náhled háčkování', 'selection_ready': 'Výběr je připraven. Kliknutím na Náhled vypočítáte háčkování.', 'preview_ready': 'Zkontrolujte náhled a klikněte na Použít háčkování.', 'choose_surface': 'Vyberte plochu, na kterou se použije háčkování.', 'loading_model': 'Načítání modelu…', 'importing': 'Načítání modelu z podložky…', 'applying': 'Přidávání verze s háčkováním na podložku…', 'host_required': 'Pro načtení podložky otevřete tento panel v OrcaSliceru.', 'progress_label': 'Načítání náhledu', 'phase_preparing': 'Příprava modelu…', 'phase_refining': 'Zjemňování povrchu…', 'phase_masking': 'Příprava výběru…', 'phase_texturing': 'Výpočet háčkování…', 'phase_packing': 'Vytváření náhledu…', 'phase_ready': 'Náhled je připraven', 'apply_success': 'Verze s háčkováním byla odeslána na podložku. Originál byl zachován.', 'previous_preserved': 'Předchozí model byl zachován.', 'error_generic': 'Operaci se nepodařilo dokončit. Originál byl zachován.', 'error_preview_required': 'Před použitím klikněte na Náhled a počkejte na dokončení výpočtu.', 'error_select_surface': 'Vyberte plochu, na kterou se použije háčkování.', 'error_plate_changed': 'Podložka se změnila. Aktualizujte model a vytvořte nový náhled.', 'error_empty_plate': 'Aktivní podložka je prázdná. Přidejte model v OrcaSliceru.', 'error_host': 'Pro práci s podložkou otevřete Crochê Studio v OrcaSliceru.', 'error_too_large': 'Model překračuje velikostní limit. Snižte počet objektů na podložce.', 'error_split_paint': 'Model obsahuje dosud nepodporované barvení podtrojúhelníků. Originál byl zachován.', 'error_materials': 'Nepodařilo se načíst materiály nebo paletu modelu.', 'error_invalid_model': 'Nepodařilo se načíst model z podložky. Originál byl zachován.', 'error_webgl': 'Náhled vyžaduje WebGL2. Zkontrolujte grafickou akceleraci OrcaSliceru.', 'status_ready': 'Připraveno k načtení modelu z podložky.', 'canvas_label': 'Kliknutím vyberete plochu; tažením model otočíte', 'viewer_label': 'Model a výběr plochy', 'controls_label': 'Příprava a použití háčkování', 'plate_import_help': 'Načte se pouze aktivní podložka v OrcaSliceru.', 'plate_label': 'Podložka {number}', 'error_plate_mapping': 'Aktivní podložku se nepodařilo určit. Nebyly načteny žádné objekty.', 'object_question': 'Který objekt importovat?', 'object_placeholder': 'Vyberte objekt', 'object_help': 'Načte se pouze vybraný objekt.', 'choose_object': 'Vyberte objekt z podložky {number} k importu.', 'object_number': 'Objekt {number}', 'refresh_objects': 'Obnovit objekty', 'error_object_changed': 'Objekt nebo podložka se změnily. Obnovte seznam a vyberte znovu.', 'error_choose_object': 'Před importem vyberte objekt ze seznamu.', 'intensity_label': 'Intenzita háčkování', 'intensity_subtle': 'Jemná', 'intensity_strong': 'Výrazná', 'intensity_help': '0 % zachová původní tvar. Změňte intenzitu a klikněte na Náhled.'}}, 'de': {'schema_version': 1, 'code': 'de', 'native_name': 'Deutsch', 'direction': 'ltr', 'order': 5, 'translations': {'support_project': 'Dieses Projekt unterstützen', 'tagline': 'Ihr Modell, direkt von der Druckplatte.', 'language_label': 'Sprache', 'step_model': 'OrcaSlicer-Modell', 'step_surface': 'Anwendungsbereich', 'surface_question': 'Welche Oberfläche erhält das Häkelmuster?', 'import_button': 'Von Druckplatte laden', 'refresh_button': 'Druckplatte aktualisieren', 'surface_placeholder': 'Am Modell auswählen', 'surface_all': 'Gesamte Oberfläche', 'surface_number': 'Oberfläche {number}', 'surface_pick_help': 'Klicken Sie auf eine Oberfläche oder wählen Sie aus der Liste.', 'selected_one': 'Oberfläche ausgewählt.', 'selected_all': 'Gesamte Oberfläche ausgewählt.', 'preview_button': 'Vorschau', 'preview_working': 'Wird geladen…', 'apply_button': 'Häkelmuster anwenden', 'apply_working': 'Wird angewendet…', 'applied_button': 'Häkelmuster angewendet', 'apply_note': 'Eine Version mit Häkelmuster wird zur Druckplatte hinzugefügt. Ihr Original bleibt erhalten.', 'viewer_name': 'Ihr Modell', 'empty_title': 'Beginnen Sie mit der Druckplatte', 'empty_help': 'Wählen Sie die Druckplatte in OrcaSlicer und klicken Sie auf „Von Druckplatte laden“.', 'viewer_hint': 'Klicken zum Auswählen · Ziehen zum Drehen · Scrollen zum Zoomen', 'original': 'Original', 'crochet_preview': 'Häkelvorschau', 'selection_ready': 'Auswahl bereit. Klicken Sie auf Vorschau, um das Häkelmuster zu berechnen.', 'preview_ready': 'Prüfen Sie die Vorschau und klicken Sie auf Häkelmuster anwenden.', 'choose_surface': 'Wählen Sie die Oberfläche für das Häkelmuster.', 'loading_model': 'Modell wird geladen…', 'importing': 'Modell wird von der Druckplatte importiert…', 'applying': 'Version mit Häkelmuster wird zur Druckplatte hinzugefügt…', 'host_required': 'Öffnen Sie dieses Fenster in OrcaSlicer, um die Druckplatte zu importieren.', 'progress_label': 'Vorschau wird geladen', 'phase_preparing': 'Modell wird vorbereitet…', 'phase_refining': 'Oberfläche wird verfeinert…', 'phase_masking': 'Auswahl wird vorbereitet…', 'phase_texturing': 'Häkelmuster wird berechnet…', 'phase_packing': 'Vorschau wird erstellt…', 'phase_ready': 'Vorschau bereit', 'apply_success': 'Version mit Häkelmuster an die Druckplatte gesendet. Das Original blieb erhalten.', 'previous_preserved': 'Das vorherige Modell blieb erhalten.', 'error_generic': 'Der Vorgang konnte nicht abgeschlossen werden. Ihr Original blieb erhalten.', 'error_preview_required': 'Klicken Sie auf Vorschau und warten Sie vor dem Anwenden auf die Berechnung.', 'error_select_surface': 'Wählen Sie die Oberfläche für das Häkelmuster.', 'error_plate_changed': 'Die Druckplatte wurde geändert. Aktualisieren Sie das Modell und erstellen Sie eine neue Vorschau.', 'error_empty_plate': 'Die aktive Druckplatte ist leer. Fügen Sie in OrcaSlicer ein Modell hinzu.', 'error_host': 'Öffnen Sie Crochê Studio in OrcaSlicer, um die Druckplatte zu verwenden.', 'error_too_large': 'Das Modell überschreitet die Größenbeschränkung. Reduzieren Sie die Objekte auf der Druckplatte.', 'error_split_paint': 'Dieses Modell enthält noch nicht unterstützte unterteilte Bemalung. Das Original blieb erhalten.', 'error_materials': 'Materialien oder Farbpalette des Modells konnten nicht gelesen werden.', 'error_invalid_model': 'Das Modell auf der Druckplatte konnte nicht gelesen werden. Das Original blieb erhalten.', 'error_webgl': 'Die Vorschau benötigt WebGL2. Prüfen Sie die Grafikbeschleunigung von OrcaSlicer.', 'status_ready': 'Bereit zum Importieren des Modells von der Druckplatte.', 'canvas_label': 'Oberfläche anklicken zum Auswählen; ziehen zum Drehen', 'viewer_label': 'Modell und Oberflächenauswahl', 'controls_label': 'Häkelmuster vorbereiten und anwenden', 'plate_import_help': 'Importiert nur die aktive Druckplatte in OrcaSlicer.', 'plate_label': 'Druckplatte {number}', 'error_plate_mapping': 'Die aktive Druckplatte konnte nicht ermittelt werden. Es wurden keine Objekte importiert.', 'object_question': 'Welches Objekt importieren?', 'object_placeholder': 'Objekt auswählen', 'object_help': 'Nur das gewählte Objekt wird geladen.', 'choose_object': 'Wähle ein Objekt von Druckplatte {number} zum Importieren.', 'object_number': 'Objekt {number}', 'refresh_objects': 'Objekte aktualisieren', 'error_object_changed': 'Objekt oder Druckplatte geändert. Liste aktualisieren und erneut wählen.', 'error_choose_object': 'Wähle vor dem Import ein Objekt aus der Liste.', 'intensity_label': 'Häkelintensität', 'intensity_subtle': 'Dezent', 'intensity_strong': 'Ausgeprägt', 'intensity_help': '0 % erhält die ursprüngliche Form. Intensität ändern, dann auf Vorschau klicken.'}}, 'en': {'schema_version': 1, 'code': 'en', 'native_name': 'English', 'direction': 'ltr', 'order': 1, 'translations': {'support_project': 'Support this project', 'tagline': 'From your model, straight from the plate.', 'language_label': 'Language', 'step_model': 'OrcaSlicer model', 'step_surface': 'Where to apply', 'surface_question': 'Which surface gets the crochet?', 'import_button': 'Import from plate', 'refresh_button': 'Refresh from plate', 'surface_placeholder': 'Select on the model', 'surface_all': 'Entire surface', 'surface_number': 'Surface {number}', 'surface_pick_help': 'Click a surface on the model or choose from the list.', 'selected_one': 'Surface selected.', 'selected_all': 'Entire surface selected.', 'preview_button': 'Preview', 'preview_working': 'Loading…', 'apply_button': 'Apply crochet', 'apply_working': 'Applying…', 'applied_button': 'Crochet applied', 'apply_note': 'A crochet version will be added to the plate, preserving your original.', 'viewer_name': 'Your model', 'empty_title': 'Start with your plate', 'empty_help': 'Choose a plate in OrcaSlicer, then click “Import from plate”.', 'viewer_hint': 'Click to select · drag to rotate · scroll to zoom', 'original': 'Original', 'crochet_preview': 'Crochet preview', 'selection_ready': 'Selection ready. Click Preview to calculate the crochet.', 'preview_ready': 'Check the preview, then click Apply crochet.', 'choose_surface': 'Choose the surface that will receive the crochet.', 'loading_model': 'Loading model…', 'importing': 'Importing the model from the plate…', 'applying': 'Adding the crochet version to the plate…', 'host_required': 'Open this panel inside OrcaSlicer to import the plate.', 'progress_label': 'Loading preview', 'phase_preparing': 'Preparing the model…', 'phase_refining': 'Refining the surface…', 'phase_masking': 'Preparing the selection…', 'phase_texturing': 'Calculating the crochet…', 'phase_packing': 'Building the preview…', 'phase_ready': 'Preview ready', 'apply_success': 'Crochet version sent to the plate. The original was preserved.', 'previous_preserved': 'The previous model was preserved.', 'error_generic': 'The operation could not be completed. Your original was preserved.', 'error_preview_required': 'Click Preview and wait for the calculation before applying.', 'error_select_surface': 'Choose the surface that will receive the crochet.', 'error_plate_changed': 'The plate changed. Refresh the model and create another preview.', 'error_empty_plate': 'The active plate is empty. Add a model in OrcaSlicer.', 'error_host': 'Open Crochê Studio inside OrcaSlicer to use the plate.', 'error_too_large': 'The model exceeds the size limit. Reduce the number of objects on the plate.', 'error_split_paint': 'This model contains subdivided painting that is not yet supported. The original was preserved.', 'error_materials': "The model's materials or palette could not be read.", 'error_invalid_model': 'The model on the plate could not be read. The original was preserved.', 'error_webgl': "The preview requires WebGL2. Check OrcaSlicer's graphics acceleration.", 'status_ready': 'Ready to import the model from the plate.', 'canvas_label': 'Click a surface to select; drag to rotate', 'viewer_label': 'Model and surface selection', 'controls_label': 'Prepare and apply crochet', 'plate_import_help': 'Imports only the active plate in OrcaSlicer.', 'plate_label': 'Plate {number}', 'error_plate_mapping': 'The active plate could not be identified. No objects were imported.', 'object_question': 'Which object to import?', 'object_placeholder': 'Choose an object', 'object_help': 'Choosing an object loads only that object.', 'choose_object': 'Choose an object from Plate {number} to import.', 'object_number': 'Object {number}', 'refresh_objects': 'Refresh objects', 'error_object_changed': 'The object or plate changed. Refresh the list and choose again.', 'error_choose_object': 'Choose an object from the list before importing.', 'intensity_label': 'Crochet intensity', 'intensity_subtle': 'Subtle', 'intensity_strong': 'Pronounced', 'intensity_help': '0% keeps the original shape. Change the intensity, then click Preview.'}}, 'es': {'schema_version': 1, 'code': 'es', 'native_name': 'Español', 'direction': 'ltr', 'order': 2, 'translations': {'support_project': 'Apoyar este proyecto', 'tagline': 'De tu modelo, directamente desde la bandeja.', 'language_label': 'Idioma', 'step_model': 'Modelo de OrcaSlicer', 'step_surface': 'Dónde aplicar', 'surface_question': '¿Qué superficie recibirá el crochet?', 'import_button': 'Importar de la bandeja', 'refresh_button': 'Actualizar de la bandeja', 'surface_placeholder': 'Selecciona en el modelo', 'surface_all': 'Toda la superficie', 'surface_number': 'Superficie {number}', 'surface_pick_help': 'Haz clic en una superficie del modelo o elige en la lista.', 'selected_one': 'Superficie seleccionada.', 'selected_all': 'Toda la superficie seleccionada.', 'preview_button': 'Vista previa', 'preview_working': 'Cargando…', 'apply_button': 'Aplicar crochet', 'apply_working': 'Aplicando…', 'applied_button': 'Crochet aplicado', 'apply_note': 'Se añadirá una versión con crochet a la bandeja, conservando el original.', 'viewer_name': 'Tu modelo', 'empty_title': 'Empieza con tu bandeja', 'empty_help': 'Elige la bandeja en OrcaSlicer y haz clic en «Importar de la bandeja».', 'viewer_hint': 'Clic para seleccionar · arrastra para girar · rueda para ampliar', 'original': 'Original', 'crochet_preview': 'Vista previa del crochet', 'selection_ready': 'Selección lista. Haz clic en Vista previa para calcular el crochet.', 'preview_ready': 'Revisa la vista previa y haz clic en Aplicar crochet.', 'choose_surface': 'Elige la superficie que recibirá el crochet.', 'loading_model': 'Cargando modelo…', 'importing': 'Importando el modelo de la bandeja…', 'applying': 'Añadiendo la versión con crochet a la bandeja…', 'host_required': 'Abre este panel dentro de OrcaSlicer para importar la bandeja.', 'progress_label': 'Cargando vista previa', 'phase_preparing': 'Preparando el modelo…', 'phase_refining': 'Refinando la superficie…', 'phase_masking': 'Preparando la selección…', 'phase_texturing': 'Calculando el crochet…', 'phase_packing': 'Generando la vista previa…', 'phase_ready': 'Vista previa lista', 'apply_success': 'Versión con crochet enviada a la bandeja. Se conservó el original.', 'previous_preserved': 'Se conservó el modelo anterior.', 'error_generic': 'No se pudo completar la operación. Se conservó el original.', 'error_preview_required': 'Haz clic en Vista previa y espera al cálculo antes de aplicar.', 'error_select_surface': 'Elige la superficie que recibirá el crochet.', 'error_plate_changed': 'La bandeja ha cambiado. Actualiza el modelo y genera otra vista previa.', 'error_empty_plate': 'La bandeja activa está vacía. Añade un modelo en OrcaSlicer.', 'error_host': 'Abre Crochê Studio dentro de OrcaSlicer para usar la bandeja.', 'error_too_large': 'El modelo supera el límite de tamaño. Reduce los objetos de la bandeja.', 'error_split_paint': 'Este modelo tiene pintura subdividida aún no compatible. Se conservó el original.', 'error_materials': 'No se pudieron leer los materiales o la paleta del modelo.', 'error_invalid_model': 'No se pudo leer el modelo de la bandeja. Se conservó el original.', 'error_webgl': 'La vista previa requiere WebGL2. Revisa la aceleración gráfica de OrcaSlicer.', 'status_ready': 'Listo para importar el modelo de la bandeja.', 'canvas_label': 'Haz clic en una superficie para seleccionarla; arrastra para girar', 'viewer_label': 'Modelo y selección de superficie', 'controls_label': 'Preparar y aplicar crochet', 'plate_import_help': 'Importa solo la bandeja activa de OrcaSlicer.', 'plate_label': 'Bandeja {number}', 'error_plate_mapping': 'No se pudo identificar la bandeja activa. No se importó ningún objeto.', 'object_question': '¿Qué objeto importar?', 'object_placeholder': 'Elige un objeto', 'object_help': 'Al elegir, solo se cargará ese objeto.', 'choose_object': 'Elige un objeto de la bandeja {number} para importar.', 'object_number': 'Objeto {number}', 'refresh_objects': 'Actualizar objetos', 'error_object_changed': 'El objeto o la bandeja cambió. Actualiza la lista y vuelve a elegir.', 'error_choose_object': 'Elige un objeto de la lista antes de importar.', 'intensity_label': 'Intensidad del crochet', 'intensity_subtle': 'Sutil', 'intensity_strong': 'Marcado', 'intensity_help': 'El 0% conserva la forma original. Cambia la intensidad y pulsa Vista previa.'}}, 'fr': {'schema_version': 1, 'code': 'fr', 'native_name': 'Français', 'direction': 'ltr', 'order': 4, 'translations': {'support_project': 'Soutenir ce projet', 'tagline': 'Votre modèle, directement depuis le plateau.', 'language_label': 'Langue', 'step_model': 'Modèle OrcaSlicer', 'step_surface': "Zone d'application", 'surface_question': 'Quelle surface recevra le crochet ?', 'import_button': 'Importer du plateau', 'refresh_button': 'Actualiser du plateau', 'surface_placeholder': 'Sélectionnez sur le modèle', 'surface_all': 'Toute la surface', 'surface_number': 'Surface {number}', 'surface_pick_help': 'Cliquez sur une surface du modèle ou choisissez dans la liste.', 'selected_one': 'Surface sélectionnée.', 'selected_all': 'Toute la surface est sélectionnée.', 'preview_button': 'Aperçu', 'preview_working': 'Chargement…', 'apply_button': 'Appliquer le crochet', 'apply_working': 'Application…', 'applied_button': 'Crochet appliqué', 'apply_note': "Une version avec crochet sera ajoutée au plateau en conservant l'original.", 'viewer_name': 'Votre modèle', 'empty_title': 'Commencez par votre plateau', 'empty_help': 'Choisissez le plateau dans OrcaSlicer, puis cliquez sur « Importer du plateau ».', 'viewer_hint': 'Cliquer pour sélectionner · glisser pour tourner · défiler pour zoomer', 'original': 'Original', 'crochet_preview': 'Aperçu du crochet', 'selection_ready': 'Sélection prête. Cliquez sur Aperçu pour calculer le crochet.', 'preview_ready': "Vérifiez l'aperçu, puis cliquez sur Appliquer le crochet.", 'choose_surface': 'Choisissez la surface qui recevra le crochet.', 'loading_model': 'Chargement du modèle…', 'importing': 'Importation du modèle du plateau…', 'applying': 'Ajout de la version avec crochet au plateau…', 'host_required': 'Ouvrez ce panneau dans OrcaSlicer pour importer le plateau.', 'progress_label': "Chargement de l'aperçu", 'phase_preparing': 'Préparation du modèle…', 'phase_refining': 'Affinage de la surface…', 'phase_masking': 'Préparation de la sélection…', 'phase_texturing': 'Calcul du crochet…', 'phase_packing': "Création de l'aperçu…", 'phase_ready': 'Aperçu prêt', 'apply_success': "Version avec crochet envoyée au plateau. L'original a été conservé.", 'previous_preserved': 'Le modèle précédent a été conservé.', 'error_generic': "L'opération n'a pas pu être terminée. L'original a été conservé.", 'error_preview_required': "Cliquez sur Aperçu et attendez le calcul avant d'appliquer.", 'error_select_surface': 'Choisissez la surface qui recevra le crochet.', 'error_plate_changed': 'Le plateau a changé. Actualisez le modèle et créez un nouvel aperçu.', 'error_empty_plate': 'Le plateau actif est vide. Ajoutez un modèle dans OrcaSlicer.', 'error_host': 'Ouvrez Crochê Studio dans OrcaSlicer pour utiliser le plateau.', 'error_too_large': 'Le modèle dépasse la taille limite. Réduisez les objets sur le plateau.', 'error_split_paint': "Ce modèle contient une peinture subdivisée encore non prise en charge. L'original a été conservé.", 'error_materials': 'Impossible de lire les matériaux ou la palette du modèle.', 'error_invalid_model': "Impossible de lire le modèle du plateau. L'original a été conservé.", 'error_webgl': "L'aperçu nécessite WebGL2. Vérifiez l'accélération graphique d'OrcaSlicer.", 'status_ready': 'Prêt à importer le modèle du plateau.', 'canvas_label': 'Cliquez sur une surface pour la sélectionner ; glissez pour tourner', 'viewer_label': 'Modèle et sélection de surface', 'controls_label': 'Préparer et appliquer le crochet', 'plate_import_help': 'Importe uniquement le plateau actif dans OrcaSlicer.', 'plate_label': 'Plateau {number}', 'error_plate_mapping': 'Impossible d’identifier le plateau actif. Aucun objet n’a été importé.', 'object_question': 'Quel objet importer ?', 'object_placeholder': 'Choisir un objet', 'object_help': 'Seul l’objet choisi sera chargé.', 'choose_object': 'Choisissez un objet du plateau {number} à importer.', 'object_number': 'Objet {number}', 'refresh_objects': 'Actualiser les objets', 'error_object_changed': 'L’objet ou le plateau a changé. Actualisez la liste et choisissez à nouveau.', 'error_choose_object': 'Choisissez un objet dans la liste avant l’importation.', 'intensity_label': 'Intensité du crochet', 'intensity_subtle': 'Discret', 'intensity_strong': 'Prononcé', 'intensity_help': '0 % conserve la forme originale. Modifiez l’intensité, puis cliquez sur Aperçu.'}}, 'it': {'schema_version': 1, 'code': 'it', 'native_name': 'Italiano', 'direction': 'ltr', 'order': 3, 'translations': {'support_project': 'Sostieni questo progetto', 'tagline': 'Dal tuo modello, direttamente dal piatto.', 'language_label': 'Lingua', 'step_model': 'Modello di OrcaSlicer', 'step_surface': 'Dove applicare', 'surface_question': "Quale superficie riceve l'uncinetto?", 'import_button': 'Importa dal piatto', 'refresh_button': 'Aggiorna dal piatto', 'surface_placeholder': 'Seleziona sul modello', 'surface_all': 'Intera superficie', 'surface_number': 'Superficie {number}', 'surface_pick_help': "Fai clic su una superficie del modello o scegli dall'elenco.", 'selected_one': 'Superficie selezionata.', 'selected_all': 'Intera superficie selezionata.', 'preview_button': 'Anteprima', 'preview_working': 'Caricamento…', 'apply_button': 'Applica uncinetto', 'apply_working': 'Applicazione…', 'applied_button': 'Uncinetto applicato', 'apply_note': "Una versione con effetto uncinetto verrà aggiunta al piatto, conservando l'originale.", 'viewer_name': 'Il tuo modello', 'empty_title': 'Inizia dal tuo piatto', 'empty_help': 'Scegli il piatto in OrcaSlicer e fai clic su «Importa dal piatto».', 'viewer_hint': 'Clic per selezionare · trascina per ruotare · scorri per ingrandire', 'original': 'Originale', 'crochet_preview': 'Anteprima uncinetto', 'selection_ready': "Selezione pronta. Fai clic su Anteprima per calcolare l'uncinetto.", 'preview_ready': "Controlla l'anteprima, poi fai clic su Applica uncinetto.", 'choose_surface': "Scegli la superficie che riceverà l'uncinetto.", 'loading_model': 'Caricamento modello…', 'importing': 'Importazione del modello dal piatto…', 'applying': 'Aggiunta della versione con uncinetto al piatto…', 'host_required': 'Apri questo pannello in OrcaSlicer per importare il piatto.', 'progress_label': 'Caricamento anteprima', 'phase_preparing': 'Preparazione del modello…', 'phase_refining': 'Rifinitura della superficie…', 'phase_masking': 'Preparazione della selezione…', 'phase_texturing': "Calcolo dell'uncinetto…", 'phase_packing': "Creazione dell'anteprima…", 'phase_ready': 'Anteprima pronta', 'apply_success': "Versione con uncinetto inviata al piatto. L'originale è stato conservato.", 'previous_preserved': 'Il modello precedente è stato conservato.', 'error_generic': "Impossibile completare l'operazione. L'originale è stato conservato.", 'error_preview_required': 'Fai clic su Anteprima e attendi il calcolo prima di applicare.', 'error_select_surface': "Scegli la superficie che riceverà l'uncinetto.", 'error_plate_changed': 'Il piatto è cambiato. Aggiorna il modello e crea una nuova anteprima.', 'error_empty_plate': 'Il piatto attivo è vuoto. Aggiungi un modello in OrcaSlicer.', 'error_host': 'Apri Crochê Studio in OrcaSlicer per usare il piatto.', 'error_too_large': 'Il modello supera il limite di dimensione. Riduci gli oggetti sul piatto.', 'error_split_paint': "Il modello contiene una pittura suddivisa non ancora supportata. L'originale è stato conservato.", 'error_materials': 'Impossibile leggere i materiali o la tavolozza del modello.', 'error_invalid_model': "Impossibile leggere il modello sul piatto. L'originale è stato conservato.", 'error_webgl': "L'anteprima richiede WebGL2. Controlla l'accelerazione grafica di OrcaSlicer.", 'status_ready': 'Pronto a importare il modello dal piatto.', 'canvas_label': 'Fai clic su una superficie per selezionarla; trascina per ruotare', 'viewer_label': 'Modello e selezione della superficie', 'controls_label': 'Prepara e applica uncinetto', 'plate_import_help': 'Importa solo il piatto attivo in OrcaSlicer.', 'plate_label': 'Piatto {number}', 'error_plate_mapping': 'Impossibile identificare il piatto attivo. Nessun oggetto è stato importato.', 'object_question': 'Quale oggetto importare?', 'object_placeholder': 'Scegli un oggetto', 'object_help': 'Verrà caricato solo l’oggetto scelto.', 'choose_object': 'Scegli un oggetto dal piatto {number} da importare.', 'object_number': 'Oggetto {number}', 'refresh_objects': 'Aggiorna oggetti', 'error_object_changed': 'L’oggetto o il piatto è cambiato. Aggiorna l’elenco e scegli di nuovo.', 'error_choose_object': 'Scegli un oggetto dall’elenco prima di importare.', 'intensity_label': 'Intensità del crochet', 'intensity_subtle': 'Delicato', 'intensity_strong': 'Marcato', 'intensity_help': 'Lo 0% conserva la forma originale. Cambia l’intensità e premi Anteprima.'}}, 'ja': {'schema_version': 1, 'code': 'ja', 'native_name': '日本語', 'direction': 'ltr', 'order': 6, 'translations': {'support_project': 'このプロジェクトを支援', 'tagline': 'プレート上のモデルから、そのままかぎ針編みへ。', 'language_label': '言語', 'step_model': 'OrcaSlicerのモデル', 'step_surface': '適用する場所', 'surface_question': 'どの面に編み目を付けますか？', 'import_button': 'プレートから読み込む', 'refresh_button': 'プレートから更新', 'surface_placeholder': 'モデル上で選択', 'surface_all': '表面全体', 'surface_number': '面 {number}', 'surface_pick_help': 'モデルの面をクリックするか、一覧から選んでください。', 'selected_one': '面を選択しました。', 'selected_all': '表面全体を選択しました。', 'preview_button': 'プレビュー', 'preview_working': '読み込み中…', 'apply_button': '編み目を適用', 'apply_working': '適用中…', 'applied_button': '適用しました', 'apply_note': '元のモデルを残したまま、編み目付きのモデルをプレートに追加します。', 'viewer_name': 'モデル', 'empty_title': 'プレートから始めましょう', 'empty_help': 'OrcaSlicerでプレートを選び、「プレートから読み込む」をクリックしてください。', 'viewer_hint': 'クリックで選択 · ドラッグで回転 · スクロールで拡大縮小', 'original': '元のモデル', 'crochet_preview': '編み目のプレビュー', 'selection_ready': '選択できました。プレビューを押すと編み目を計算します。', 'preview_ready': 'プレビューを確認して「編み目を適用」を押してください。', 'choose_surface': '編み目を付ける面を選択してください。', 'loading_model': 'モデルを読み込み中…', 'importing': 'プレートからモデルを読み込み中…', 'applying': '編み目付きのモデルをプレートに追加中…', 'host_required': 'プレートを読み込むには、OrcaSlicer内でこのパネルを開いてください。', 'progress_label': 'プレビューを読み込み中', 'phase_preparing': 'モデルを準備中…', 'phase_refining': '表面を細分化中…', 'phase_masking': '選択範囲を準備中…', 'phase_texturing': '編み目を計算中…', 'phase_packing': 'プレビューを作成中…', 'phase_ready': 'プレビューの準備ができました', 'apply_success': '編み目付きのモデルをプレートに送りました。元のモデルは保持されています。', 'previous_preserved': '前のモデルは保持されています。', 'error_generic': '操作を完了できませんでした。元のモデルは保持されています。', 'error_preview_required': '適用前にプレビューを押し、計算が終わるまでお待ちください。', 'error_select_surface': '編み目を付ける面を選択してください。', 'error_plate_changed': 'プレートが変更されました。モデルを更新してプレビューを作り直してください。', 'error_empty_plate': '選択中のプレートは空です。OrcaSlicerでモデルを追加してください。', 'error_host': 'プレートを使うには、OrcaSlicer内でCrochê Studioを開いてください。', 'error_too_large': 'モデルがサイズ制限を超えています。プレート上のオブジェクト数を減らしてください。', 'error_split_paint': 'このモデルの細分化された色塗りにはまだ対応していません。元のモデルは保持されています。', 'error_materials': 'モデルの材料またはパレットを読み取れませんでした。', 'error_invalid_model': 'プレート上のモデルを読み取れませんでした。元のモデルは保持されています。', 'error_webgl': 'プレビューにはWebGL2が必要です。OrcaSlicerのグラフィックアクセラレーションを確認してください。', 'status_ready': 'プレートからモデルを読み込む準備ができました。', 'canvas_label': '面をクリックして選択、ドラッグで回転', 'viewer_label': 'モデルと面の選択', 'controls_label': '編み目の準備と適用', 'plate_import_help': 'OrcaSlicerで現在選択中のプレートのみを読み込みます。', 'plate_label': 'プレート {number}', 'error_plate_mapping': '選択中のプレートを特定できませんでした。オブジェクトは読み込まれていません。', 'object_question': 'どのオブジェクトを読み込みますか？', 'object_placeholder': 'オブジェクトを選択', 'object_help': '選択したオブジェクトだけを読み込みます。', 'choose_object': 'プレート {number} から読み込むオブジェクトを選択してください。', 'object_number': 'オブジェクト {number}', 'refresh_objects': '一覧を更新', 'error_object_changed': 'オブジェクトまたはプレートが変更されました。一覧を更新して再選択してください。', 'error_choose_object': '読み込む前に一覧からオブジェクトを選択してください。', 'intensity_label': 'かぎ針編みの強さ', 'intensity_subtle': '控えめ', 'intensity_strong': '強め', 'intensity_help': '0%では元の形状を保持します。強さを変更してからプレビューを押してください。'}}, 'pt': {'schema_version': 1, 'code': 'pt', 'native_name': 'Português', 'direction': 'ltr', 'order': 0, 'translations': {'support_project': 'Apoiar este projeto', 'tagline': 'Do seu modelo, direto da bandeja.', 'language_label': 'Idioma', 'step_model': 'Modelo do OrcaSlicer', 'step_surface': 'Onde aplicar', 'surface_question': 'Qual superfície recebe o crochê?', 'import_button': 'Importar da bandeja', 'refresh_button': 'Atualizar da bandeja', 'surface_placeholder': 'Selecione no modelo', 'surface_all': 'Toda a superfície', 'surface_number': 'Superfície {number}', 'surface_pick_help': 'Clique na superfície do modelo ou escolha na lista.', 'selected_one': 'Superfície selecionada.', 'selected_all': 'Toda a superfície selecionada.', 'preview_button': 'Preview', 'preview_working': 'Carregando…', 'apply_button': 'Aplicar crochê', 'apply_working': 'Aplicando…', 'applied_button': 'Crochê aplicado', 'apply_note': 'Uma versão com crochê será adicionada à bandeja, preservando seu original.', 'viewer_name': 'Seu modelo', 'empty_title': 'Comece com a sua bandeja', 'empty_help': 'Escolha a bandeja no OrcaSlicer e clique em “Importar da bandeja”.', 'viewer_hint': 'Clique para selecionar · arraste para girar · role para aproximar', 'original': 'Original', 'crochet_preview': 'Prévia do crochê', 'selection_ready': 'Seleção pronta. Clique em Preview para calcular o crochê.', 'preview_ready': 'Confira a prévia e clique em Aplicar crochê.', 'choose_surface': 'Escolha a superfície que receberá o crochê.', 'loading_model': 'Carregando modelo…', 'importing': 'Importando o modelo da bandeja…', 'applying': 'Adicionando a versão com crochê à bandeja…', 'host_required': 'Abra este painel dentro do OrcaSlicer para importar a bandeja.', 'progress_label': 'Carregando prévia', 'phase_preparing': 'Preparando o modelo…', 'phase_refining': 'Refinando a superfície…', 'phase_masking': 'Preparando a seleção…', 'phase_texturing': 'Calculando o crochê…', 'phase_packing': 'Montando a prévia…', 'phase_ready': 'Prévia pronta', 'apply_success': 'Versão com crochê enviada à bandeja. O original foi preservado.', 'previous_preserved': 'O modelo anterior foi preservado.', 'error_generic': 'Não foi possível concluir a operação. Seu original foi preservado.', 'error_preview_required': 'Clique em Preview e aguarde o cálculo antes de aplicar.', 'error_select_surface': 'Escolha a superfície que receberá o crochê.', 'error_plate_changed': 'A bandeja mudou. Atualize o modelo e gere outro Preview.', 'error_empty_plate': 'A bandeja ativa está vazia. Adicione um modelo no OrcaSlicer.', 'error_host': 'Abra o Crochê Studio dentro do OrcaSlicer para usar a bandeja.', 'error_too_large': 'O modelo excede o limite de tamanho. Reduza a quantidade de objetos da bandeja.', 'error_split_paint': 'Este modelo contém pintura subdividida ainda não compatível. O original foi preservado.', 'error_materials': 'Não foi possível ler os materiais ou a paleta deste modelo.', 'error_invalid_model': 'Não foi possível ler o modelo da bandeja. O original foi preservado.', 'error_webgl': 'A prévia precisa de WebGL2. Confira a aceleração gráfica do OrcaSlicer.', 'status_ready': 'Pronto para importar o modelo da bandeja.', 'canvas_label': 'Clique em uma superfície para selecionar; arraste para girar', 'viewer_label': 'Modelo e seleção da superfície', 'controls_label': 'Preparar e aplicar crochê', 'plate_import_help': 'Importa somente a bandeja ativa no OrcaSlicer.', 'plate_label': 'Bandeja {number}', 'error_plate_mapping': 'Não foi possível identificar a bandeja ativa. Nenhum objeto foi importado.', 'object_question': 'Qual objeto importar?', 'object_placeholder': 'Escolha um objeto', 'object_help': 'Ao escolher, só esse objeto será carregado.', 'choose_object': 'Escolha um objeto da Bandeja {number} para importar.', 'object_number': 'Objeto {number}', 'refresh_objects': 'Atualizar objetos', 'error_object_changed': 'O objeto ou a bandeja mudou. Atualize a lista e escolha novamente.', 'error_choose_object': 'Escolha um objeto da lista antes de importar.', 'intensity_label': 'Intensidade do crochê', 'intensity_subtle': 'Sutil', 'intensity_strong': 'Marcado', 'intensity_help': '0% preserva a forma original. Altere a intensidade e clique em Preview.'}}, 'ru': {'schema_version': 1, 'code': 'ru', 'native_name': 'Русский', 'direction': 'ltr', 'order': 7, 'translations': {'support_project': 'Поддержать проект', 'tagline': 'Ваша модель — прямо с печатного стола.', 'language_label': 'Язык', 'step_model': 'Модель OrcaSlicer', 'step_surface': 'Область применения', 'surface_question': 'На какую поверхность нанести узор?', 'import_button': 'Загрузить со стола', 'refresh_button': 'Обновить со стола', 'surface_placeholder': 'Выберите на модели', 'surface_all': 'Вся поверхность', 'surface_number': 'Поверхность {number}', 'surface_pick_help': 'Нажмите на поверхность модели или выберите её из списка.', 'selected_one': 'Поверхность выбрана.', 'selected_all': 'Выбрана вся поверхность.', 'preview_button': 'Предпросмотр', 'preview_working': 'Загрузка…', 'apply_button': 'Применить узор', 'apply_working': 'Применение…', 'applied_button': 'Узор применён', 'apply_note': 'На стол будет добавлена версия с вязаным узором. Оригинал сохранится.', 'viewer_name': 'Ваша модель', 'empty_title': 'Начните с печатного стола', 'empty_help': 'Выберите стол в OrcaSlicer и нажмите «Загрузить со стола».', 'viewer_hint': 'Щелчок — выбор · перетаскивание — вращение · прокрутка — масштаб', 'original': 'Оригинал', 'crochet_preview': 'Предпросмотр узора', 'selection_ready': 'Выбор готов. Нажмите «Предпросмотр», чтобы рассчитать узор.', 'preview_ready': 'Проверьте предпросмотр и нажмите «Применить узор».', 'choose_surface': 'Выберите поверхность для вязаного узора.', 'loading_model': 'Загрузка модели…', 'importing': 'Импорт модели с печатного стола…', 'applying': 'Добавление версии с узором на печатный стол…', 'host_required': 'Откройте эту панель в OrcaSlicer для импорта со стола.', 'progress_label': 'Загрузка предпросмотра', 'phase_preparing': 'Подготовка модели…', 'phase_refining': 'Уточнение поверхности…', 'phase_masking': 'Подготовка выделения…', 'phase_texturing': 'Расчёт вязаного узора…', 'phase_packing': 'Создание предпросмотра…', 'phase_ready': 'Предпросмотр готов', 'apply_success': 'Версия с узором отправлена на стол. Оригинал сохранён.', 'previous_preserved': 'Предыдущая модель сохранена.', 'error_generic': 'Не удалось завершить операцию. Оригинал сохранён.', 'error_preview_required': 'Нажмите «Предпросмотр» и дождитесь расчёта перед применением.', 'error_select_surface': 'Выберите поверхность для вязаного узора.', 'error_plate_changed': 'Печатный стол изменился. Обновите модель и создайте новый предпросмотр.', 'error_empty_plate': 'Активный стол пуст. Добавьте модель в OrcaSlicer.', 'error_host': 'Откройте Crochê Studio в OrcaSlicer для работы со столом.', 'error_too_large': 'Модель превышает ограничение размера. Уменьшите количество объектов на столе.', 'error_split_paint': 'Эта модель содержит пока не поддерживаемую покраску подграней. Оригинал сохранён.', 'error_materials': 'Не удалось прочитать материалы или палитру модели.', 'error_invalid_model': 'Не удалось прочитать модель на столе. Оригинал сохранён.', 'error_webgl': 'Для предпросмотра требуется WebGL2. Проверьте графическое ускорение OrcaSlicer.', 'status_ready': 'Всё готово для импорта модели со стола.', 'canvas_label': 'Нажмите на поверхность для выбора; перетаскивайте для вращения', 'viewer_label': 'Модель и выбор поверхности', 'controls_label': 'Подготовка и применение вязаного узора', 'plate_import_help': 'Импортируется только активный стол OrcaSlicer.', 'plate_label': 'Стол {number}', 'error_plate_mapping': 'Не удалось определить активный стол. Объекты не были импортированы.', 'object_question': 'Какой объект импортировать?', 'object_placeholder': 'Выберите объект', 'object_help': 'Загрузится только выбранный объект.', 'choose_object': 'Выберите объект со стола {number} для импорта.', 'object_number': 'Объект {number}', 'refresh_objects': 'Обновить объекты', 'error_object_changed': 'Объект или стол изменился. Обновите список и выберите снова.', 'error_choose_object': 'Перед импортом выберите объект из списка.', 'intensity_label': 'Интенсивность вязания', 'intensity_subtle': 'Слабая', 'intensity_strong': 'Выраженная', 'intensity_help': 'При 0% сохраняется исходная форма. Измените интенсивность и нажмите «Предпросмотр».'}}, 'zh': {'schema_version': 1, 'code': 'zh', 'native_name': '简体中文', 'direction': 'ltr', 'order': 9, 'translations': {'support_project': '支持这个项目', 'tagline': '直接使用打印板上的模型。', 'language_label': '语言', 'step_model': 'OrcaSlicer 模型', 'step_surface': '应用位置', 'surface_question': '在哪个表面添加钩针纹理？', 'import_button': '从打印板导入', 'refresh_button': '从打印板更新', 'surface_placeholder': '在模型上选择', 'surface_all': '整个表面', 'surface_number': '表面 {number}', 'surface_pick_help': '点击模型表面，或从列表中选择。', 'selected_one': '已选择表面。', 'selected_all': '已选择整个表面。', 'preview_button': '预览', 'preview_working': '加载中…', 'apply_button': '应用钩针纹理', 'apply_working': '应用中…', 'applied_button': '已应用钩针纹理', 'apply_note': '带钩针纹理的版本将添加到打印板，原始模型会保留。', 'viewer_name': '您的模型', 'empty_title': '从打印板开始', 'empty_help': '先在 OrcaSlicer 中选择打印板，再点击“从打印板导入”。', 'viewer_hint': '点击选择 · 拖动旋转 · 滚动缩放', 'original': '原始模型', 'crochet_preview': '钩针纹理预览', 'selection_ready': '选择已就绪。点击“预览”以计算钩针纹理。', 'preview_ready': '检查预览，然后点击“应用钩针纹理”。', 'choose_surface': '选择要添加钩针纹理的表面。', 'loading_model': '正在加载模型…', 'importing': '正在从打印板导入模型…', 'applying': '正在将带钩针纹理的版本添加到打印板…', 'host_required': '请在 OrcaSlicer 内打开此面板以导入打印板。', 'progress_label': '正在加载预览', 'phase_preparing': '正在准备模型…', 'phase_refining': '正在细化表面…', 'phase_masking': '正在准备选区…', 'phase_texturing': '正在计算钩针纹理…', 'phase_packing': '正在生成预览…', 'phase_ready': '预览已就绪', 'apply_success': '带钩针纹理的版本已发送到打印板。原始模型已保留。', 'previous_preserved': '之前的模型已保留。', 'error_generic': '无法完成操作。原始模型已保留。', 'error_preview_required': '应用前请点击“预览”，并等待计算完成。', 'error_select_surface': '选择要添加钩针纹理的表面。', 'error_plate_changed': '打印板已更改。请更新模型并重新生成预览。', 'error_empty_plate': '当前打印板为空。请在 OrcaSlicer 中添加模型。', 'error_host': '请在 OrcaSlicer 内打开 Crochê Studio 以使用打印板。', 'error_too_large': '模型超出大小限制。请减少打印板上的对象数量。', 'error_split_paint': '此模型包含尚不支持的细分涂色。原始模型已保留。', 'error_materials': '无法读取模型的材料或调色板。', 'error_invalid_model': '无法读取打印板上的模型。原始模型已保留。', 'error_webgl': '预览需要 WebGL2。请检查 OrcaSlicer 的图形加速设置。', 'status_ready': '已准备好从打印板导入模型。', 'canvas_label': '点击表面以选择；拖动以旋转', 'viewer_label': '模型与表面选择', 'controls_label': '准备并应用钩针纹理', 'plate_import_help': '仅导入 OrcaSlicer 中当前选中的打印板。', 'plate_label': '打印板 {number}', 'error_plate_mapping': '无法确定当前打印板，未导入任何对象。', 'object_question': '要导入哪个对象？', 'object_placeholder': '选择一个对象', 'object_help': '仅加载所选对象。', 'choose_object': '请选择打印板 {number} 上要导入的对象。', 'object_number': '对象 {number}', 'refresh_objects': '刷新对象列表', 'error_object_changed': '对象或打印板已更改。请刷新列表并重新选择。', 'error_choose_object': '导入前请从列表中选择一个对象。', 'intensity_label': '钩织强度', 'intensity_subtle': '轻微', 'intensity_strong': '明显', 'intensity_help': '0% 保留原始形状。更改强度后，请点击预览。'}}}


def _load_packs():
    raw = _BUNDLED_LANGUAGE_PACKS or {p.stem:json.loads(p.read_text(encoding='utf-8'))
                                     for p in Path(__file__).with_name('locales').glob('*.json')}
    packs = {}
    for code, pack in raw.items():
        if (pack.get('code') != code or pack.get('schema_version') != 1 or
                not isinstance(pack.get('translations'), dict) or
                not all(isinstance(k,str) and isinstance(v,str) for k,v in pack['translations'].items())):
            raise ValueError('Invalid offline language pack: ' + code)
        packs[code] = pack
    return dict(sorted(packs.items(), key=lambda item:item[1]['order']))


LANGUAGE_PACKS = _load_packs()
LANGUAGE_METADATA = [{k:p[k] for k in ('code','native_name','direction')} for p in LANGUAGE_PACKS.values()]
TRANSLATIONS = {code:p['translations'] for code,p in LANGUAGE_PACKS.items()}


def normalize_language(value, default='pt'):
    code = str(value or '').strip().lower().replace('_','-')
    if not code:
        return default if default in LANGUAGE_PACKS else 'en'
    return code.split('-')[0] if code.split('-')[0] in LANGUAGE_PACKS else 'en'


def translate(key, language='pt', **values):
    code = normalize_language(language)
    text = TRANSLATIONS.get(code, {}).get(key, TRANSLATIONS['en'].get(key, key))
    for name,value in values.items():
        text = text.replace('{' + name + '}', str(value))
    return text


def error_key(message):
    text = str(message).lower()
    aliases = (
        ('objeto escolhido mudou','error_object_changed'), ('escolha um objeto','error_choose_object'),
        ('identificar a bandeja ativa','error_plate_mapping'), ('distribuição entre bandejas','error_plate_mapping'),
        ('preview', 'error_preview_required'), ('prévia','error_preview_required'), ('bandeja mudou','error_plate_changed'),
        ('escolha a superfície','error_select_surface'), ('vazia','error_empty_plate'),
        ('não contém objetos','error_empty_plate'), ('dentro do orcaslicer','error_host'),
        ('subdividida','error_split_paint'), ('subtriângulos','error_split_paint'), ('16 materiais','error_materials'),
        ('paleta','error_materials'), ('milhão','error_too_large'), ('milhões','error_too_large'), ('mib','error_too_large'),
        ('grande demais','error_too_large'), ('3mf','error_invalid_model'), ('stl','error_invalid_model'),
    )
    key = next((key for term,key in aliases if term in text),'error_generic')
    return key


def localize_error(message, language):
    return message if normalize_language(language) == 'pt' else translate(error_key(message), language)

# ===========================================================================
# MODULE: crochet_studio.studio_renderer
# ===========================================================================

"""Offline WebGL2 preview with GPU surface picking and no secondary controls."""
RENDERER_JS = r"""
const canvas=document.getElementById('gl-canvas'),gl=canvas.getContext('webgl2',{antialias:true,alpha:true});
let rotX=.32,rotY=-.5,zoom=1.2,requestId=0,vertexCount=0,lastGeometry=null;
let bounds=[[0,0,0],[1,1,1]],vertexData=null,maxSurfaceId=0;
let program,pickProgram,buffer,selectionTexture,selectionWidth=1,pickTarget,pickTexture,pickDepth;
const transformSource=`in vec3 aPosition;in float aSurface;uniform vec3 uCenter;uniform float uYaw,uPitch,uSpan,uAspect;flat out float vSurface;
void position(){vec3 p=aPosition-uCenter;float c=cos(uYaw),s=sin(uYaw);float x=c*p.x-s*p.y,d=s*p.x+c*p.y;
float y=cos(uPitch)*p.z-sin(uPitch)*d,z=sin(uPitch)*p.z+cos(uPitch)*d;
gl_Position=vec4(x/(uSpan*uAspect),y/uSpan,-z/(uSpan*8.0),1.0);vSurface=aSurface;}`;
function makeProgram(vertex,fragment){function shader(type,code){const s=gl.createShader(type);gl.shaderSource(s,code);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
 const p=gl.createProgram();gl.attachShader(p,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(p,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
if(gl){
 program=makeProgram('#version 300 es\n'+transformSource+`in vec3 aNormal,aColor;out vec3 vColor;void main(){position();float light=.4+.6*max(0.,dot(normalize(aNormal),normalize(vec3(-.4,-.6,.9))));vColor=aColor*light;}`,
 `#version 300 es
 precision highp float;precision highp int;in vec3 vColor;flat in float vSurface;out vec4 frag;uniform sampler2D uSelection;uniform int uSelectionWidth;
 void main(){int id=int(vSurface+.5);float selected=texelFetch(uSelection,ivec2(id%uSelectionWidth,id/uSelectionWidth),0).r;frag=vec4(mix(vColor,vec3(.14,.84,.69),selected*.48),1.);}`);
 pickProgram=makeProgram('#version 300 es\n'+transformSource+'void main(){position();}',`#version 300 es
 precision highp float;precision highp int;flat in float vSurface;out vec4 frag;void main(){uint id=uint(vSurface+.5);frag=vec4(float(id&255u),float((id>>8u)&255u),float((id>>16u)&255u),255.)/255.;}`);
 buffer=gl.createBuffer();selectionTexture=gl.createTexture();pickTarget=gl.createFramebuffer();pickTexture=gl.createTexture();pickDepth=gl.createRenderbuffer();
}else showStatus('error_webgl',{},true);
function typedBuffer(value,Type){const binary=atob(value),bytes=new Uint8Array(binary.length);for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);return new Type(bytes.buffer);}
function setGeometry(msg){if(msg.request_id!==requestId||!previewPending||!!msg.apply_crochet!==pendingCrochet)return;
 stopPolling();previewPending=false;crochetCalculated=!!msg.apply_crochet;previewSignature=crochetCalculated?selectionSignature():'';
 if(!msg.apply_crochet)originalGeometry=msg;
 pendingCrochet=false;loadGeometry(msg);showStatus(crochetCalculated?'preview_ready':'choose_surface');refreshActionButtons();renderCanvas();}
function loadGeometry(msg){bounds=msg.bounds;lastGeometry=msg;
 const count=msg.meshes.reduce((sum,p)=>sum+(p.face_count||p.faces.length),0);vertexData=new Float32Array(count*30);let offset=0;maxSurfaceId=0;
 for(const part of msg.meshes){const palette={};for(const [slot,hex]of Object.entries(part.colors))palette[slot]=[1,3,5].map(k=>parseInt(hex.slice(k,k+2),16)/255);
  const packed=part.encoding==='base64-le',positions=packed?typedBuffer(part.vertices,Float32Array):part.vertices.flat(),normals=packed?typedBuffer(part.normals,Float32Array):part.normals.flat();
  const faces=packed?typedBuffer(part.faces,Uint32Array):part.faces.flat(),slots=packed?typedBuffer(part.slots,Uint32Array):part.slots;
  const surfaces=part.surface_ids?(packed?typedBuffer(part.surface_ids,Uint32Array):part.surface_ids):null;
  for(let i=0;i<faces.length;i++){const j=faces[i]*3,fi=Math.floor(i/3),color=palette[String(slots[fi])]||[.7,.55,.35],sid=surfaces?surfaces[fi]:0;
   for(let k=0;k<3;k++){vertexData[offset+k]=positions[j+k];vertexData[offset+3+k]=normals[j+k];vertexData[offset+6+k]=color[k];}
   vertexData[offset+9]=sid;maxSurfaceId=Math.max(maxSurfaceId,sid);offset+=10;}}
 vertexCount=count*3;
 if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,vertexData,gl.STATIC_DRAW);updateSelectionTexture();}
 document.getElementById('preview-empty').hidden=true;document.getElementById('viewer-hint').hidden=false;}
function updateSelectionTexture(){if(!gl)return;selectionWidth=Math.max(1,Math.ceil(Math.sqrt(maxSurfaceId+1)));const data=new Uint8Array(selectionWidth*selectionWidth);if(!lastGeometry?.apply_crochet)for(const id of selectedSurfaceIds)if(id<=maxSurfaceId)data[id]=255;
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,selectionTexture);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,selectionWidth,selectionWidth,0,gl.RED,gl.UNSIGNED_BYTE,data);
 for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);}
function prepareProgram(p){gl.useProgram(p);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
 for(const [name,size,offset]of [['aPosition',3,0],['aNormal',3,12],['aColor',3,24],['aSurface',1,36]]){const loc=gl.getAttribLocation(p,name);if(loc<0)continue;gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,size,gl.FLOAT,false,40,offset);}
 const center=bounds[0].map((v,k)=>(v+bounds[1][k])/2),diagonal=Math.hypot(...bounds[1].map((v,k)=>v-bounds[0][k]));gl.uniform3fv(gl.getUniformLocation(p,'uCenter'),center);gl.uniform1f(gl.getUniformLocation(p,'uYaw'),rotY);gl.uniform1f(gl.getUniformLocation(p,'uPitch'),rotX);
 gl.uniform1f(gl.getUniformLocation(p,'uSpan'),Math.max(1,diagonal*.58)/Math.min(1,canvas.width/canvas.height)/zoom);gl.uniform1f(gl.getUniformLocation(p,'uAspect'),canvas.width/canvas.height);}
function renderCanvas(){if(!gl)return;const ratio=Math.min(2,window.devicePixelRatio||1),w=Math.max(1,Math.round(canvas.clientWidth*ratio)),h=Math.max(1,Math.round(canvas.clientHeight*ratio));if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);if(!vertexCount)return;gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.DITHER);prepareProgram(program);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,selectionTexture);gl.uniform1i(gl.getUniformLocation(program,'uSelection'),0);gl.uniform1i(gl.getUniformLocation(program,'uSelectionWidth'),selectionWidth);gl.drawArrays(gl.TRIANGLES,0,vertexCount);}
function pickSurface(clientX,clientY){if(!gl||!vertexCount||importPending||actionPending||applied)return 0;
 const rect=canvas.getBoundingClientRect(),x=Math.floor((clientX-rect.left)*canvas.width/rect.width),y=canvas.height-1-Math.floor((clientY-rect.top)*canvas.height/rect.height);if(x<0||y<0||x>=canvas.width||y>=canvas.height)return 0;
 gl.bindTexture(gl.TEXTURE_2D,pickTexture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,canvas.width,canvas.height,0,gl.RGBA,gl.UNSIGNED_BYTE,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.bindRenderbuffer(gl.RENDERBUFFER,pickDepth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,canvas.width,canvas.height);gl.bindFramebuffer(gl.FRAMEBUFFER,pickTarget);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,pickTexture,0);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,pickDepth);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE){renderCanvas();return 0;}gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.DITHER);prepareProgram(pickProgram);gl.drawArrays(gl.TRIANGLES,0,vertexCount);
 const pixel=new Uint8Array(4);gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);const id=pixel[0]+256*pixel[1]+65536*pixel[2];renderCanvas();return id;}
let pointer=null;
canvas.addEventListener('pointerdown',e=>{pointer={id:e.pointerId,x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,drag:false};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!pointer||pointer.id!==e.pointerId)return;if(Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>5)pointer.drag=true;if(pointer.drag){rotY+=(e.clientX-pointer.lastX)*.012;rotX=Math.max(-1.5,Math.min(1.5,rotX+(e.clientY-pointer.lastY)*.012));renderCanvas();}pointer.lastX=e.clientX;pointer.lastY=e.clientY;});
canvas.addEventListener('pointerup',e=>{if(pointer&&!pointer.drag){const id=pickSurface(e.clientX,e.clientY);if(id)selectSurfaceAt(id);}pointer=null;});canvas.addEventListener('pointercancel',()=>pointer=null);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.25,Math.min(5,zoom*Math.exp(-e.deltaY*.001)));renderCanvas();},{passive:false});
"""

# ===========================================================================
# MODULE: crochet_studio.studio_workflow
# ===========================================================================

"""Explicit preview workflow; selecting surfaces never starts geometry work."""
WORKFLOW_JS = r"""
let importPending=false,previewPending=false,actionPending=false,applied=false,lastImportedSummary=null;
let originalGeometry=null,previewSignature='',pendingCrochet=false,pollTimer=null,progressPhase='preparing';
let operationId=0,operationTimer=null,operationAction='';
let plateObjects=[],objectCatalogId=null,objectPlateIndex=null,selectedObjectKey='';
function objectName(item){const name=item.name||t('object_number',{number:item.number});return plateObjects.filter(o=>o.name===item.name).length>1?name+' ('+item.number+')':name;}
function refreshObjectOptions(){
 const select=document.getElementById('object-select');select.replaceChildren();
 const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent=t('object_placeholder');placeholder.disabled=true;select.appendChild(placeholder);
 for(const item of plateObjects){const option=document.createElement('option');option.value=item.key;option.textContent=objectName(item);select.appendChild(option);}
 select.value=selectedObjectKey;document.getElementById('object-picker').hidden=plateObjects.length<2;
 const help=document.getElementById('empty-help');help.dataset.i18n=plateObjects.length>1&&!importReady?'object_help':'empty_help';help.textContent=t(help.dataset.i18n);
}
function onPlateObjects(msg){if(msg.operation_id!=null&&msg.operation_id!==operationId)return;
 stopOperationPolling();invalidatePreview();importPending=false;actionPending=false;applied=false;importReady=false;lastImportedSummary=null;
 plateObjects=msg.objects||[];objectCatalogId=msg.catalog_id;objectPlateIndex=msg.plate_index;selectedObjectKey='';
 originalGeometry=null;lastGeometry=null;vertexCount=0;surfaceCatalog=[];selectedSurfaceIds=new Set();
 document.getElementById('preview-empty').hidden=false;document.getElementById('viewer-hint').hidden=true;
 refreshModelName();refreshObjectOptions();refreshSurfaceOptions();renderCanvas();showStatus('choose_object',{number:objectPlateIndex+1});refreshActionButtons();
}
function chooseObject(key){if(importPending||actionPending||!objectCatalogId||!plateObjects.some(o=>o.key===key))return;
 invalidatePreview();if(originalGeometry&&lastGeometry!==originalGeometry){loadGeometry(originalGeometry);updateSelectionTexture();renderCanvas();}
 stopOperationPolling();operationId++;operationAction='import_plate_object';importPending=true;showStatus('importing');refreshActionButtons();
 sendToHost({type:'import_plate_object',async:true,operation_id:operationId,catalog_id:objectCatalogId,object_key:key});
}
function stopOperationPolling(){clearTimeout(operationTimer);operationTimer=null;}
function onOperationProgress(msg){if(msg.operation_id!==operationId||(!importPending&&!actionPending))return;
 stopOperationPolling();if(msg.state==='cancelled'){if(importPending)finishImportError('error_generic');else{actionPending=false;showStatus('error_generic',{},true);refreshActionButtons();}return;}
 const id=operationId;operationTimer=setTimeout(()=>{if(id===operationId&&(importPending||actionPending))sendToHost({type:'operation_status',operation_id:id});},200);
}
function currentIntensity(){const value=Number(currentParams.crochet_intensity??100);return Number.isFinite(value)?Math.max(0,Math.min(100,Math.round(value))):100;}
function selectionSignature(){return [...selectedSurfaceIds].sort((a,b)=>a-b).join(',')+':'+currentIntensity();}
function setIntensity(value){if(!originalGeometry||importPending||actionPending||applied)return;
 const number=Number(value);if(!Number.isFinite(number))return;
 const intensity=Math.max(0,Math.min(100,Math.round(number)));if(intensity===currentIntensity())return;
 const wasCrochet=!!lastGeometry?.apply_crochet;currentParams.crochet_intensity=intensity;invalidatePreview();
 if(wasCrochet)loadGeometry(originalGeometry);
 updateSelectionTexture();renderCanvas();showStatus(selectedSurfaceIds.size?'selection_ready':'choose_surface');refreshActionButtons();
}
function currentApplyCrochet(){return crochetCalculated&&selectedSurfaceIds.size>0&&previewSignature===selectionSignature();}
function refreshActionButtons(){
 document.getElementById('btn-import-plate').disabled=!plateAvailable||importPending||actionPending;
 document.getElementById('object-select').disabled=importPending||actionPending;
 document.getElementById('surface-select').disabled=!originalGeometry||importPending||actionPending||applied;
 document.getElementById('crochet-intensity').disabled=!originalGeometry||importPending||actionPending||applied;
 document.getElementById('crochet-intensity').value=String(currentIntensity());
 document.getElementById('intensity-value').textContent=currentIntensity()+'%';
 document.getElementById('btn-preview').disabled=!originalGeometry||!selectedSurfaceIds.size||importPending||previewPending||actionPending||applied;
 document.getElementById('btn-preview').textContent=t(previewPending&&pendingCrochet?'preview_working':'preview_button');
 document.getElementById('btn-apply').disabled=!currentApplyCrochet()||importPending||previewPending||actionPending||applied;
 document.getElementById('btn-apply').textContent=t(actionPending?'apply_working':applied?'applied_button':'apply_button');
 document.getElementById('import-label').textContent=t(plateObjects.length>1?'refresh_objects':importReady?'refresh_button':'import_button');
 document.getElementById('preview-progress').hidden=!(previewPending&&pendingCrochet);
 document.getElementById('preview-phase').textContent=t('phase_'+progressPhase);
 document.getElementById('viewer-state').textContent=t(importPending?'importing':previewPending?'loading_model':lastGeometry?(currentApplyCrochet()?'crochet_preview':'original'):plateObjects.length>1?'object_placeholder':'viewer_name');
}
function stopPolling(){clearTimeout(pollTimer);pollTimer=null;}
function invalidatePreview(){stopPolling();requestId++;previewPending=false;pendingCrochet=false;crochetCalculated=false;previewSignature='';sendToHost({type:'cancel_preview'});}
function startGeometryRequest(applyCrochet){
 stopPolling();requestId++;previewPending=true;pendingCrochet=applyCrochet;crochetCalculated=false;progressPhase='preparing';
 showStatus(applyCrochet?'phase_preparing':'loading_model');refreshActionButtons();
 sendToHost({type:'preview',async:true,params:{...currentParams,selected_surface_ids:[...selectedSurfaceIds]},apply_crochet:applyCrochet,request_id:requestId});
}
function onPreviewProgress(msg){if(msg.request_id!==requestId||!previewPending)return;
 if(msg.state==='cancelled'){finishPreviewError('error_generic');return;}
 progressPhase=msg.phase||'preparing';refreshActionButtons();stopPolling();const id=requestId;
 pollTimer=setTimeout(()=>{if(previewPending&&id===requestId)sendToHost({type:'preview_status',request_id:id});},200);
}
function generatePreview(){refreshActionButtons();if(document.getElementById('btn-preview').disabled)return;startGeometryRequest(true);}
function finishPreviewError(key,message){stopPolling();previewPending=false;pendingCrochet=false;crochetCalculated=false;previewSignature='';showStatus(key||'error_generic',{},true,message);refreshActionButtons();}
function importFromPlate(){if(!plateAvailable||importPending||actionPending)return;
 invalidatePreview();if(originalGeometry&&lastGeometry!==originalGeometry){loadGeometry(originalGeometry);updateSelectionTexture();renderCanvas();}
 stopOperationPolling();operationId++;operationAction='import_from_plate';
 importPending=true;showStatus('importing');refreshActionButtons();sendToHost({type:'import_from_plate',async:true,operation_id:operationId});
}
function finishImportError(key,message){stopOperationPolling();importPending=false;refreshObjectOptions();showStatus(key||'error_generic',{},true,message);refreshActionButtons();}
function surfaceName(surface){return surface.region_count>1?surface.part_name+' · '+t('surface_number',{number:surface.region_index}):(surface.part_name||surface.name);}
function refreshModelName(){const plate=lastImportedSummary?.plate_index;document.getElementById('model-name').textContent=importReady?currentParams.name+(Number.isInteger(plate)?' · '+t('plate_label',{number:plate+1}):''):t('viewer_name');}
function refreshSurfaceOptions(){
 const select=document.getElementById('surface-select'),value=select.value;select.replaceChildren();
 function option(value,label){const el=document.createElement('option');el.value=value;el.textContent=label;select.appendChild(el);}
 option('',t('surface_placeholder'));if(importReady)option('all',t('surface_all'));
 const largest=new Map();for(const surface of surfaceCatalog)largest.set(surface.part_index,Math.max(largest.get(surface.part_index)||0,surface.faces));
 const choices=surfaceCatalog.filter(s=>s.faces>=Math.max(1,(largest.get(s.part_index)||0)*.001)).slice(0,256);
 for(const surface of choices)option(String(surface.id),surfaceName(surface));
 for(const id of selectedSurfaceIds)if(!choices.some(s=>s.id===id)){const surface=surfaceCatalog.find(s=>s.id===id);if(surface)option(String(id),surfaceName(surface));}
 select.value=value;
 document.getElementById('selection-note').textContent=selectedSurfaceIds.size?t(value==='all'?'selected_all':'selected_one'):'';
}
function onModelImported(msg){
 if(msg.operation_id!==undefined&&msg.operation_id!==operationId)return;stopOperationPolling();
 invalidatePreview();importPending=false;actionPending=false;applied=false;importReady=true;lastImportedSummary=msg;
 surfaceCatalog=msg.surface_items||[];selectedSurfaceIds=new Set();originalGeometry=null;lastGeometry=null;vertexCount=0;
 plateObjects=msg.objects||[];objectCatalogId=msg.catalog_id||null;objectPlateIndex=msg.plate_index;selectedObjectKey=msg.selected_object?.key||'';
 const name=msg.selected_object?(msg.selected_object.name||t('object_number',{number:msg.selected_object.number})):msg.filename;
 currentParams={...currentParams,studio_mode:'modifier',name:name.replace(/\.(3mf|stl)$/i,''),active_color_slots:(msg.slots||[]).map(s=>s.slot_id),disabled_part_indices:[],selected_surface_ids:[],auto_configure_slicer:false};
 refreshModelName();refreshObjectOptions();document.getElementById('surface-select').value='';refreshSurfaceOptions();renderCanvas();startGeometryRequest(false);
}
function chooseSurface(value){if(!originalGeometry||importPending||actionPending||applied)return;
 if(value&&value!=='all'&&!surfaceCatalog.some(s=>s.id===Number(value)))return;
 const wasCrochet=!!lastGeometry?.apply_crochet;invalidatePreview();
 selectedSurfaceIds=value==='all'?new Set(surfaceCatalog.map(s=>s.id)):new Set(value?[Number(value)]:[]);
 currentParams.selected_surface_ids=[...selectedSurfaceIds];
 if(wasCrochet)loadGeometry(originalGeometry);
 const select=document.getElementById('surface-select');
 if(value&&!Array.from(select.options).some(o=>o.value===String(value))){const option=document.createElement('option');option.value=String(value);option.textContent=surfaceName(surfaceCatalog.find(s=>s.id===Number(value)));select.appendChild(option);}
 select.value=String(value);refreshSurfaceOptions();updateSelectionTexture();renderCanvas();showStatus(selectedSurfaceIds.size?'selection_ready':'choose_surface');refreshActionButtons();
}
function selectSurfaceAt(id){if(surfaceCatalog.some(s=>s.id===id))chooseSurface(selectedSurfaceIds.size===1&&selectedSurfaceIds.has(id)?'':String(id));}
function applyToPlate(){refreshActionButtons();if(document.getElementById('btn-apply').disabled)return;
 stopOperationPolling();operationId++;operationAction='apply_to_plate';
 actionPending=true;showStatus('applying');refreshActionButtons();sendToHost({type:'apply_to_plate',async:true,operation_id:operationId,name:currentParams.name,surface_ids:[...selectedSurfaceIds],crochet_intensity:currentIntensity(),preview_request_id:requestId});
}
"""

# ===========================================================================
# MODULE: crochet_studio.branding
# ===========================================================================

"""Approved teal/gold icon shared by native registration and the minimal UI."""

ICON_SVG_CONTENT = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="64" height="64" viewBox="0 0 64 64" fill="none">\n  <title>Croche Studio</title>\n  <desc>Seated teal crochet teddy bear with gold accents on a CAD build plate.</desc>\n  <defs>\n    <linearGradient id="teal" x1="14" y1="8" x2="48" y2="56" gradientUnits="userSpaceOnUse">\n      <stop stop-color="#5EFFE0"/><stop offset=".4" stop-color="#00BFA5"/><stop offset="1" stop-color="#00695C"/>\n    </linearGradient>\n    <linearGradient id="gold" x1="22" y1="17" x2="43" y2="51" gradientUnits="userSpaceOnUse">\n      <stop stop-color="#FFE8A1"/><stop offset=".5" stop-color="#FFBE48"/><stop offset="1" stop-color="#D88014"/>\n    </linearGradient>\n    <pattern id="stitches" width="5" height="4" patternUnits="userSpaceOnUse">\n      <path d="M.8 .8 Q1.2 2.7 2.5 3.1 Q3.8 2.7 4.2 .8" stroke="#003F37" stroke-opacity=".32" stroke-width=".8" stroke-linecap="round"/>\n      <path d="M1.2 .7 Q1.5 1.8 2.5 2.2" stroke="#A4FFE9" stroke-opacity=".48" stroke-width=".65" stroke-linecap="round"/>\n    </pattern>\n    <g id="bear">\n      <circle cx="20" cy="13.5" r="7"/>\n      <circle cx="44" cy="13.5" r="7"/>\n      <ellipse cx="32" cy="41" rx="13" ry="15"/>\n      <ellipse cx="18.5" cy="39.5" rx="5.6" ry="10" transform="rotate(18 18.5 39.5)"/>\n      <ellipse cx="45.5" cy="39.5" rx="5.6" ry="10" transform="rotate(-18 45.5 39.5)"/>\n      <ellipse cx="22" cy="52" rx="8" ry="7.3" transform="rotate(-12 22 52)"/>\n      <ellipse cx="42" cy="52" rx="8" ry="7.3" transform="rotate(12 42 52)"/>\n      <ellipse cx="32" cy="23" rx="17" ry="14.5"/>\n    </g>\n  </defs>\n  <!-- Transparent background for native tabs, matching the Studio icon family. -->\n  <ellipse cx="32" cy="55.8" rx="25" ry="6" stroke="#00BFA5" stroke-width="1.2" stroke-opacity=".65"/>\n  <path d="M9 55.8H55M16 52L46 60M48 52L18 60" stroke="#00E5FF" stroke-width=".65" stroke-opacity=".3"/>\n  <use xlink:href="#bear" fill="url(#teal)" stroke="#007B6B" stroke-width="1"/>\n  <use xlink:href="#bear" fill="url(#stitches)"/>\n  <g fill="url(#gold)" stroke="#CF8A25" stroke-width=".6">\n    <circle cx="19.8" cy="13.5" r="3.6"/>\n    <circle cx="44.2" cy="13.5" r="3.6"/>\n    <ellipse cx="32" cy="43.7" rx="6.7" ry="8.4"/>\n    <ellipse cx="21.3" cy="52.4" rx="4.6" ry="4.3" transform="rotate(-12 21.3 52.4)"/>\n    <ellipse cx="42.7" cy="52.4" rx="4.6" ry="4.3" transform="rotate(12 42.7 52.4)"/>\n    <ellipse cx="32" cy="27.6" rx="9" ry="6.3"/>\n  </g>\n  <g stroke="#A75B10" stroke-width=".75" stroke-opacity=".45" stroke-linecap="round">\n    <path d="M28 39l1 1.5 1-1.5m2 0 1 1.5 1-1.5m-7 4 1 1.5 1-1.5m2 0 1 1.5 1-1.5m-6 4 1 1.5 1-1.5m2 0 1 1.5 1-1.5"/>\n    <path d="M19 51l1 1.5 1-1.5m2 0 1 1.5 1-1.5m14 0 1 1.5 1-1.5m2 0 1 1.5 1-1.5"/>\n  </g>\n  <g fill="#122725">\n    <circle cx="24" cy="22.7" r="2.4"/><circle cx="40" cy="22.7" r="2.4"/>\n    <path d="M29 25.4Q32 24 35 25.4Q35.2 27.3 32 28.6Q28.8 27.3 29 25.4Z"/>\n  </g>\n  <g fill="#F4FFF9"><circle cx="23.3" cy="21.9" r=".7"/><circle cx="39.3" cy="21.9" r=".7"/></g>\n  <path d="M32 28.3v2.3m-4.1-1.1q1.2 2.9 4.1 1.1q2.9 1.8 4.1-1.1" stroke="#49331A" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"/>\n</svg>\n'

# ===========================================================================
# MODULE: crochet_studio.studio_i18n
# ===========================================================================

"""Client localization without model reload or geometry side effects."""
I18N_JS = r"""
let language='pt',statusState={key:'status_ready',values:{},error:false};
function t(key,values={}){let text=translations[language]?.[key]||translations.en[key]||key;for(const [name,value]of Object.entries(values))text=text.replaceAll('{'+name+'}',String(value));return text;}
function showStatus(key,values={},error=false,raw=''){statusState={key,values,error,raw};const el=document.getElementById('status-message');el.textContent=key?t(key,values):raw;el.dataset.kind=error?'error':'';}
function setLanguage(code){language=translations[code]?code:'en';document.documentElement.lang=language;document.getElementById('language-select').value=language;
 for(const el of document.querySelectorAll('[data-i18n]'))el.textContent=t(el.dataset.i18n);
 for(const el of document.querySelectorAll('[data-i18n-aria]'))el.setAttribute('aria-label',t(el.dataset.i18nAria));
 refreshModelName();
 refreshObjectOptions();refreshSurfaceOptions();refreshActionButtons();showStatus(statusState.key,statusState.values,statusState.error,statusState.raw);
}
function initLanguages(){const select=document.getElementById('language-select');for(const item of languageMetadata){const option=document.createElement('option');option.value=item.code;option.textContent=item.native_name;select.appendChild(option);}
 select.addEventListener('change',e=>{setLanguage(e.target.value);sendToHost({type:'set_language',language});});setLanguage(language);
}
"""

# ===========================================================================
# MODULE: crochet_studio.studio_ui
# ===========================================================================

"""Minimal, offline plate → surface → crochet UI, shared by page and dock."""
import json
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import


def _safe_json(payload):
    return json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def get_studio_html(mode='page'):
    mode = 'dock' if mode == 'dock' else 'page'
    return '''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Crochê Studio</title><style>
:root{color-scheme:dark;--bg:#16191e;--panel:#1e232a;--line:#37414c;--text:#f3f1e9;--muted:#b0bac5;--teal:#56e1c3;--gold:#e4ba72}
html body[data-mode],body[data-mode] .app{background:#16191e!important;color:#f3f1e9!important}#surface-select,#object-select,#language-select{background:#202831!important;color:#f3f1e9!important;border-color:#52616e!important}#status-message[data-kind="error"]{color:#ffb2a7!important}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 "Segoe UI",sans-serif}button,select{font:inherit;border-radius:10px;min-height:48px}button{cursor:pointer;transition:background .15s}button:focus-visible,select:focus-visible{outline:3px solid var(--gold);outline-offset:3px}button:disabled,select:disabled{cursor:default;opacity:.48}
.app{max-width:1800px;margin:auto;padding:28px 32px;display:flex;flex-direction:column;min-height:100vh;gap:24px}.brand{display:flex;gap:14px;align-items:center}.brand-icon{width:58px;height:58px;flex:none}.brand-icon svg{width:100%;height:100%}.brand h1{font-size:23px;letter-spacing:-.5px;margin:0;color:var(--text)!important;font-weight:650}.brand p{margin:1px 0 0;color:var(--muted);font-size:13px}.header-tools{margin-left:auto;display:flex;align-items:center;gap:16px}#language-select{width:auto;max-width:148px;min-height:36px;font-size:12px;padding:6px 25px 6px 10px}.version{color:var(--muted);font-size:12px}
.workspace{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:24px;flex:1;min-height:520px}.viewer{position:relative;min-height:500px;background:radial-gradient(ellipse at 45% 32%,#29323b,#1b2027 66%);border:1px solid var(--line);border-radius:18px;overflow:hidden}#gl-canvas{width:100%;height:100%;position:absolute;inset:0;display:block;touch-action:none;cursor:crosshair}.viewer-head{position:absolute;left:22px;right:22px;top:18px;display:flex;justify-content:space-between;gap:12px;pointer-events:none}.model-name{font-size:13px;color:var(--text);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:75%}.viewer-state{color:var(--teal);font-size:12px;white-space:nowrap}.viewer-hint{position:absolute;bottom:16px;left:16px;right:16px;text-align:center;color:#bdc7d0;font-size:12px;pointer-events:none}
.empty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;flex-direction:column;text-align:center;padding:40px;pointer-events:none}.empty svg{width:116px;height:90px;color:#80a99e;margin-bottom:18px}.empty h2{font-size:19px;font-weight:500;margin:0 0 8px;color:var(--text)!important}.empty p{max-width:290px;color:var(--muted);margin:0}.controls{display:flex;flex-direction:column;padding:12px 0 0;gap:28px}.step-label{display:flex;align-items:center;gap:9px;color:var(--muted);font-size:12px;letter-spacing:.06em;text-transform:uppercase;margin:0 0 13px}.step-number{color:var(--gold);font-weight:650}.import-button{width:100%;background:var(--panel);color:var(--text);border:1px solid #4b5865;text-align:left;padding:11px 15px;display:flex;align-items:center;gap:11px}.import-button:hover:not(:disabled){background:#2a343d;border-color:var(--teal)}.import-button svg{width:21px;height:21px;stroke:var(--teal);flex:none}
.intensity-control{margin-top:18px}.intensity-heading{display:flex;align-items:center;justify-content:space-between;gap:12px}.intensity-heading label{font-size:14px;letter-spacing:0;margin:0}.intensity-heading output{color:var(--teal);font-size:13px;white-space:nowrap}#crochet-intensity{display:block;width:100%;min-height:32px;margin:8px 0 0;accent-color:var(--teal);cursor:pointer}#crochet-intensity:focus-visible{outline:3px solid var(--gold);outline-offset:3px}#crochet-intensity:disabled{cursor:default;opacity:.48}.intensity-extremes{display:flex;justify-content:space-between;color:var(--muted);font-size:12px}.intensity-control .help{font-size:12px;margin-top:8px}
.object-picker{margin-top:18px}.object-picker label{font-size:14px;letter-spacing:0;margin-bottom:8px}.object-picker select{font-size:13px}
label{display:block;color:var(--text)!important;font-size:21px;line-height:1.25;font-weight:500;margin:0 0 15px;letter-spacing:-.35px}select{width:100%;padding:10px 34px 10px 12px;border:1px solid #52616e;background:#202831;color:var(--text)}.help{color:var(--muted);font-size:13px;margin:12px 0 0}.selection-note{color:var(--teal);font-size:13px;min-height:20px;margin-top:12px}.apply-block{margin-top:auto;padding-top:32px;border-top:1px solid var(--line)}.apply-button{width:100%;background:var(--teal);border:1px solid var(--teal);color:#102a25;font-weight:700;min-height:52px}.apply-button:hover:not(:disabled){background:#82f1d9}.apply-note{font-size:12px;color:var(--muted);margin:12px 0 0;line-height:1.55}.preview-button{width:100%;margin-top:12px;background:transparent;border:1px solid var(--teal);color:var(--teal);font-weight:600}.preview-button:hover:not(:disabled){background:#234238}.preview-progress{margin-top:14px;color:var(--muted);font-size:12px}.preview-progress progress{display:block;width:100%;height:6px;margin:8px 0;accent-color:var(--teal)}.preview-progress p{margin:0}.status{min-height:24px;color:var(--muted);font-size:13px}.status[data-kind="error"]{color:#ffb2a7}[hidden]{display:none!important}
@media(max-width:760px){.app{padding:20px;gap:18px}.workspace{grid-template-columns:1fr;gap:20px;min-height:0}.viewer{min-height:400px}.controls{padding:0;gap:20px}.apply-block{padding-top:20px;margin-top:0}.brand-icon{width:46px;height:46px}.brand h1{font-size:21px}.brand{flex-wrap:wrap}.header-tools{gap:8px}.version{display:none}}body[data-mode="dock"] .app{padding:16px;gap:18px}body[data-mode="dock"] .workspace{grid-template-columns:1fr;gap:18px}body[data-mode="dock"] .viewer{min-height:340px}body[data-mode="dock"] .controls{padding:0;gap:18px}body[data-mode="dock"] .apply-block{padding-top:18px}body[data-mode="dock"] .version{display:none}@media(prefers-reduced-motion:reduce){*{transition:none!important}}

/* Optional project support stays below the working controls. */
.project-support{flex-shrink:0;margin:0;padding:3px 0 0;text-align:center;line-height:1.5}
.project-support a{display:inline-block;padding:3px 6px;color:var(--text-muted,var(--muted,#b0bac5));font-size:11px;font-weight:400;text-decoration:none;background:none;border:0}
.project-support a:hover{text-decoration:underline}
.project-support a:focus-visible{outline:2px solid currentColor;outline-offset:2px;border-radius:2px}
</style></head><body data-mode="''' + mode + '''"><main class="app"><header class="brand"><div class="brand-icon" aria-hidden="true">''' + ICON_SVG_CONTENT + '''</div><div><h1>Crochê Studio</h1><p data-i18n="tagline">Do seu modelo, direto da bandeja.</p></div><div class="header-tools"><select id="language-select" data-i18n-aria="language_label" aria-label="Idioma"></select><span class="version">1.5.0</span></div></header>
<div class="workspace"><section class="viewer" data-i18n-aria="viewer_label" aria-label="Prévia e seleção da superfície"><canvas id="gl-canvas" data-i18n-aria="canvas_label" aria-label="Clique em uma superfície para selecionar; arraste para girar" tabindex="0"></canvas><div class="viewer-head"><span class="model-name" id="model-name">Seu modelo</span><span class="viewer-state" id="viewer-state"></span></div><div class="empty" id="preview-empty"><svg viewBox="0 0 120 90" fill="none" aria-hidden="true"><path d="M12 58 60 32l48 26-48 26-48-26Z" stroke="currentColor" stroke-width="1.5"/><path d="m29 57 31 17 31-17M60 8v34m-10-10 10 10 10-10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg><h2 data-i18n="empty_title">Comece com a sua bandeja</h2><p id="empty-help" data-i18n="empty_help">O modelo aberto no OrcaSlicer aparecerá aqui para você escolher a superfície.</p></div><div class="viewer-hint" id="viewer-hint" data-i18n="viewer_hint" hidden>Clique para selecionar · arraste para girar · role para aproximar</div></section>
<aside class="controls" data-i18n-aria="controls_label" aria-label="Aplicar crochê"><div><p class="step-label"><span class="step-number">01</span><span data-i18n="step_model">Modelo do OrcaSlicer</span></p><button class="import-button" id="btn-import-plate" type="button"><svg viewBox="0 0 24 24" fill="none" stroke-width="1.6" aria-hidden="true"><path d="m3 15 9 5 9-5-9-5-9 5ZM12 2v10m-4-4 4 4 4-4" stroke-linecap="round" stroke-linejoin="round"/></svg><span id="import-label">Importar da bandeja</span></button><p class="help" data-i18n="plate_import_help">Importa somente a bandeja ativa do OrcaSlicer.</p><div id="object-picker" class="object-picker" hidden><label for="object-select" data-i18n="object_question">Qual objeto importar?</label><select id="object-select"><option value="" disabled>Escolha um objeto</option></select><p class="help" data-i18n="object_help">Ao escolher, só esse objeto será carregado.</p></div></div><div><p class="step-label"><span class="step-number">02</span><span data-i18n="step_surface">Onde aplicar</span></p><label for="surface-select" data-i18n="surface_question">Qual superfície recebe o crochê?</label><select id="surface-select" disabled><option value="">Selecione no modelo</option></select><p class="help" data-i18n="surface_pick_help">Clique na superfície da prévia ou escolha na lista.</p><div id="selection-note" class="selection-note"></div><div class="intensity-control"><div class="intensity-heading"><label for="crochet-intensity" data-i18n="intensity_label">Intensidade do crochê</label><output id="intensity-value" for="crochet-intensity">100%</output></div><input id="crochet-intensity" type="range" min="0" max="100" step="1" value="100" aria-describedby="intensity-help"><div class="intensity-extremes"><span data-i18n="intensity_subtle">Sutil</span><span data-i18n="intensity_strong">Marcado</span></div><p class="help" id="intensity-help" data-i18n="intensity_help">0% preserva a forma original. Altere a intensidade e clique em Preview.</p></div><button class="preview-button" id="btn-preview" type="button" disabled>Preview</button><div id="preview-progress" class="preview-progress" role="status" aria-live="polite" hidden><span data-i18n="progress_label">Carregando prévia</span><progress data-i18n-aria="progress_label" aria-label="Carregando prévia"></progress><p id="preview-phase"></p></div></div><div class="apply-block"><button class="apply-button" id="btn-apply" type="button" disabled>Aplicar crochê</button><p class="apply-note" data-i18n="apply_note">Uma versão com crochê será adicionada à bandeja, preservando seu original.</p></div><footer class="project-support"><a href="https://buymeacoffee.com/victorfernande" target="_blank" rel="noopener noreferrer" data-i18n="support_project" onclick="if(window.orca?.postMessage){event.preventDefault();window.orca.postMessage({type:'open_support',action:'open_support'});}else if(window.chrome?.webview?.postMessage){event.preventDefault();window.chrome.webview.postMessage({type:'open_support',action:'open_support'});}else if(window.wx?.postMessage){event.preventDefault();window.wx.postMessage(JSON.stringify({type:'open_support',action:'open_support'}));}">Apoiar este projeto</a></footer></aside></div><div class="status" id="status-message" role="status" aria-live="polite">Pronto para importar o modelo da bandeja.</div></main><script>
let currentParams = ''' + _safe_json(DEFAULT_PARAMS) + ''';
currentParams.auto_configure_slicer=false;
let initReceived=false,importReady=false,crochetCalculated=false,plateAvailable=false;
let surfaceCatalog=[],selectedSurfaceIds=new Set(),shadingMode='solid';
function sendToHost(message){if(window.orca?.postMessage)window.orca.postMessage(message);else if(window.chrome?.webview)window.chrome.webview.postMessage(message);else if(window.wx?.postMessage)window.wx.postMessage(JSON.stringify(message));}
const translations = ''' + _safe_json(TRANSLATIONS) + ''';
const languageMetadata = ''' + _safe_json(LANGUAGE_METADATA) + ''';
''' + I18N_JS + '\n' + '''
''' + WORKFLOW_JS + '\n' + RENDERER_JS + '''
document.getElementById('btn-import-plate').addEventListener('click',importFromPlate);
document.getElementById('object-select').addEventListener('change',e=>chooseObject(e.target.value));
document.getElementById('surface-select').addEventListener('change',e=>chooseSurface(e.target.value));
document.getElementById('btn-apply').addEventListener('click',applyToPlate);
document.getElementById('btn-preview').addEventListener('click',generatePreview);
document.getElementById('crochet-intensity').addEventListener('input',e=>setIntensity(e.target.value));
function handleHostMessage(raw){let msg;try{msg=typeof raw==='string'?JSON.parse(raw):raw;}catch{return;}
 switch(msg.type){
 case 'support_result':if(!msg.ok)document.querySelectorAll('.project-support a').forEach(a=>{a.textContent='https://buymeacoffee.com/victorfernande';});break;
 case 'init_state':if(initReceived)return;initReceived=true;plateAvailable=!!msg.plate_import_available;currentParams={...msg.params,studio_mode:'modifier',stitch_type:'amigurumi',mapping_mode:'organic',auto_configure_slicer:false,selected_surface_ids:[]};setLanguage(msg.language||'pt');showStatus(plateAvailable?'status_ready':'host_required');refreshActionButtons();break;
 case 'language_changed':setLanguage(msg.language);break;
 case 'plate_objects':onPlateObjects(msg);break;
 case 'model_imported':onModelImported(msg);break;
 case 'operation_progress':onOperationProgress(msg);break;
 case 'preview_progress':onPreviewProgress(msg);break;
 case 'mesh_preview':setGeometry(msg);break;
 case 'action_result':if(msg.operation_id!=null&&msg.operation_id!==operationId)break;if(msg.action==='operation_status')msg.action=operationAction;if(msg.action==='import_from_plate'||msg.action==='import_plate_object'||msg.action==='import_model'){finishImportError(msg.message_key,msg.message);break;}if(msg.action==='preview'||msg.action==='preview_status'){if(msg.request_id===requestId)finishPreviewError(msg.message_key,msg.message);break;}stopOperationPolling();actionPending=false;if(msg.ok&&msg.action==='apply_to_plate')applied=true;showStatus(msg.message_key||'error_generic',{},!msg.ok,msg.message);refreshActionButtons();break;
 }}
if(window.orca?.onMessage)window.orca.onMessage(handleHostMessage);else if(window.chrome?.webview)window.chrome.webview.addEventListener('message',e=>handleHostMessage(e.data));else if(window.wx)window.wx.onMessage=handleHostMessage;
window.addEventListener('resize',renderCanvas);initLanguages();sendToHost({type:'ready'});
</script></body></html>'''

# ===========================================================================
# MODULE: crochet_studio.plugin_main
# ===========================================================================

"""Orca Crochet Studio — Main Plugin Capability Controller and Plater Bridge.

Implements:
- Official `@orca.plugin` lifecycle.
- `CrochetStudioPageCapability` (Full Studio Tab) & `CrochetStudioDockCapability` (Compact Side Panel).
- In-process Plater injection on the Main UI Thread (Win32 WM_COPYDATA on Windows, Cocoa GCD on macOS).
- Off-UI-thread asynchronous slicer preset configuration via `orca.host.preset.process`.
- Strict OrcaSlicer audit permission compliance (zero wildcards, zero process spawning).
"""

pass  # [bundled] hoisted __future__ import

import ctypes
import base64
import binascii
import json
import os
import sys
import tempfile
import threading
import weakref
from pathlib import Path
from typing import Any

# The host owns its SDK. Offline checks inject their test double explicitly.
import orca  # type: ignore[import-untyped]

pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import
pass  # [bundled] resolved intra-package import

pass  # [bundled] resolved intra-package import



def _open_support_requested(data, notify):
    """Open only the fixed support URL, only after an explicit link click.

    Keep navigation out of the plugin WebView so its current work stays visible.
    The host's normal audit/permission checks still apply to the browser launch.
    """
    try:
        message = json.loads(data) if isinstance(data, str) else data
    except (TypeError, ValueError):
        return False
    if not isinstance(message, dict) or message.get('type') != 'open_support':
        return False
    try:
        import webbrowser
        opened = bool(webbrowser.open('https://buymeacoffee.com/victorfernande', new=2))
    except Exception:
        opened = False
    notify({'type': 'support_result', 'ok': opened, 'url': 'https://buymeacoffee.com/victorfernande'})
    return True


def _orca_user_config_root(platform_name: str | None = None) -> Path:
    plat = platform_name or sys.platform
    if plat == "win32":
        appdata = os.environ.get("APPDATA", "").strip()
        if appdata:
            return Path(appdata) / "OrcaSlicer"
        return Path.home() / "AppData" / "Roaming" / "OrcaSlicer"
    if plat == "darwin":
        return Path.home() / "Library" / "Application Support" / "OrcaSlicer"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return (Path(xdg) if xdg else Path.home() / ".config") / "OrcaSlicer"


def _format_other_instance_payload(file_paths: list[Path]) -> str:
    """Match the host's semicolon-separated, C-style escaped argument list."""
    tokens = ['orca-slicer.exe', *(str(p.resolve()) for p in file_paths)]
    escaped = []
    for token in tokens:
        token = (token.replace('\\', '\\\\').replace('"', '\\"')
                 .replace('\r', '\\r').replace('\n', '\\n'))
        escaped.append(f'"{token}"')
    return ';'.join(escaped)


def _find_orca_mainframe_hwnd() -> int | None:
    if sys.platform != "win32":
        return None
    try:
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        cur_pid = os.getpid()
        found_hwnds: list[int] = []
        preferred_hwnds: list[int] = []

        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
        user32.EnumWindows.restype = wintypes.BOOL
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetPropW.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
        user32.GetPropW.restype = wintypes.HANDLE

        def enum_cb(hwnd: int, lparam: int) -> bool:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == cur_pid and user32.IsWindowVisible(hwnd):
                class_name = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, class_name, len(class_name))
                if class_name.value != 'wxWindowNR':
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value
                if "OrcaSlicer" in title or "Orca" in title:
                    found_hwnds.append(hwnd)
                    if (user32.GetPropW(hwnd, 'Instance_Hash_Minor') or
                            user32.GetPropW(hwnd, 'Instance_Hash_Major')):
                        preferred_hwnds.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        candidates = preferred_hwnds or found_hwnds
        return candidates[0] if len(candidates) == 1 else None
    except Exception:
        return None


def _dispatch_copydata_to_hwnd(hwnd: int, payload_str: str) -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "Not on Windows platform"
    try:
        from ctypes import wintypes

        class COPYDATASTRUCT(ctypes.Structure):
            _fields_ = [
                ("dwData", ctypes.c_size_t),
                ("cbData", ctypes.c_uint32),
                ("lpData", ctypes.c_void_p),
            ]

        user32 = ctypes.windll.user32
        # The Windows host reads wchar_t data, including the terminating NUL.
        payload_buffer = ctypes.create_unicode_buffer(payload_str)
        cds = COPYDATASTRUCT()
        cds.dwData = 1
        cds.cbData = ctypes.sizeof(payload_buffer)
        cds.lpData = ctypes.cast(payload_buffer, ctypes.c_void_p)
        result = ctypes.c_size_t()
        send = user32.SendMessageTimeoutW
        send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                         ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                         ctypes.POINTER(ctypes.c_size_t)]
        send.restype = ctypes.c_size_t
        sent = send(hwnd, 0x004A, 0, ctypes.byref(cds), 0x0002, 5000,
                    ctypes.byref(result))
        if not sent:
            error = ctypes.windll.kernel32.GetLastError()
            return False, f"SendMessageTimeoutW failed (GetLastError={error})"
        return True, "Solicitação de abertura recebida pelo OrcaSlicer."
    except Exception as exc:
        return False, f"WM_COPYDATA dispatch error: {exc}"


def _dispatch_macos_open_files(file_paths: list[Path]) -> tuple[bool, str]:
    if sys.platform != "darwin":
        return False, "Not on macOS platform"
    try:
        from Foundation import NSArray, NSBundle, NSString  # type: ignore[import-untyped]
        from AppKit import NSApp, NSApplication  # type: ignore[import-untyped]

        app = NSApp() or NSApplication.sharedApplication()
        delegate = app.delegate()
        if not delegate:
            return False, "NSApp delegate is not available on macOS"

        path_strs = [str(p.resolve()) for p in file_paths]
        ns_paths = NSArray.arrayWithArray_([NSString.stringWithString_(p) for p in path_strs])

        if hasattr(delegate, "application_openFiles_"):
            delegate.application_openFiles_(app, ns_paths)
            return True, "openFiles: sent via Cocoa delegate"
        return False, "Cocoa delegate missing application:openFiles:"
    except Exception as exc:
        return False, f"macOS Cocoa dispatch error: {exc}"


def dispatch_files_to_plater(file_paths: list[Path]) -> tuple[bool, str]:
    """Dispatch generated files directly to OrcaSlicer's active Plater."""
    if not file_paths:
        return False, "Zero files provided to dispatch."

    if sys.platform == "win32":
        hwnd = _find_orca_mainframe_hwnd()
        if hwnd:
            payload = _format_other_instance_payload(file_paths)
            return _dispatch_copydata_to_hwnd(hwnd, payload)
        return False, "Could not locate OrcaSlicer MainFrame window handle."
    elif sys.platform == "darwin":
        return _dispatch_macos_open_files(file_paths)
    return False, f"Platform {sys.platform} not supported for direct plater dispatch."


def _apply_slicer_mechanical_presets_async(params: dict[str, Any]) -> None:
    """Update slicer process settings off the main UI thread to prevent deadlock."""
    def _worker() -> None:
        try:
            preset_mgr = getattr(orca.host, "preset", None)
            process_obj = getattr(preset_mgr, "process", None) if preset_mgr else None
            if not process_obj or not hasattr(process_obj, "update"):
                return
            updates = {
                "spiral_mode": "0",
                "wall_loops": "3",
                "top_shell_layers": "4",
                "bottom_shell_layers": "4",
                "sparse_infill_density": "15%",
            }
            process_obj.update(updates)
        except Exception:
            pass

    th = threading.Thread(target=_worker, name="OrcaCrochetPresetWorker", daemon=True)
    th.start()


_STUDIO_CONTROLLERS = weakref.WeakSet()


class CrochetStudioPageCapability(orca.pages.PagesPluginCapabilityBase):
    """Full studio page capability tab in OrcaSlicer."""

    def __init__(self) -> None:
        super().__init__()
        self._storage_dir: Path | None = None
        self._imported_parts = None
        self._surface_catalog = []
        self._plate_origin = None
        self._object_catalog = None
        self._preview_jobs = PreviewJobs()
        self._background_jobs = BackgroundJobs()
        self._language = None
        _STUDIO_CONTROLLERS.add(self)

    def _data_dir(self) -> Path:
        return _orca_user_config_root() / 'orca_plugins' / 'plugin_data' / 'orca_crochet_generator'

    def _get_language(self):
        if self._language is not None:
            return self._language
        try:
            saved = json.loads((self._data_dir() / 'language.json').read_text(encoding='utf-8'))
            self._language = normalize_language(saved['language'])
        except (OSError, ValueError, KeyError, TypeError):
            locale = None
            try:
                language = getattr(orca.host, 'app_language', None)
                locale = language() if callable(language) else language
                if not locale:
                    info = getattr(orca.host, 'app_info', None)
                    info = info() if callable(info) else info
                    if isinstance(info, dict):
                        locale = info.get('language') or info.get('locale')
            except Exception:
                pass
            self._language = normalize_language(locale)
        return self._language

    def _reply(self, payload):
        if payload.get('type') == 'action_result':
            payload = dict(payload)
            if not payload.get('ok'):
                payload['message_key'] = error_key(payload.get('message', ''))
                payload['message'] = localize_error(payload.get('message', ''), self._get_language())
            elif payload.get('action') == 'apply_to_plate':
                payload['message_key'] = 'apply_success'
                payload['message'] = translate('apply_success', self._get_language())
        self.post_message(payload)

    def _accept_import(self, imported, filename: str, source: str = 'file', catalog=None, operation_id=None, plate_index=None, selected_object=None) -> None:
        if catalog is None:
            catalog = assign_surface_regions(imported)
        self._preview_jobs.cancel()
        self._imported_parts, self._surface_catalog = imported, catalog
        summary = self._build_import_summary(imported, filename)
        summary.update(surface_items=catalog, source=source)
        if operation_id is not None:
            summary['operation_id'] = operation_id
        if plate_index is not None:
            summary['plate_index'] = plate_index
        if selected_object is not None:
            summary['selected_object'] = {k:selected_object[k] for k in ('key','name','number')}
            summary.update(self._public_object_catalog())
        self._reply(summary)

    def on_unload(self):
        self._preview_jobs.cancel()
        self._background_jobs.cancel()
        self._object_catalog = None

    def _public_object_catalog(self):
        scope = self._object_catalog
        return {'catalog_id':scope['id'], 'objects':[{k:e[k] for k in ('key','name','number')} for e in scope['entries']]}

    @staticmethod
    def _load_selected_object(capture, entries, selected, check=None):
        meshes, digest = read_plate_snapshot(capture, check, object_key=selected['key'])
        catalog = assign_surface_regions(meshes)
        if check:
            check()
        return {'meshes':meshes,'catalog':catalog,'digest':digest,'capture':capture,
                'entries':entries,'selected':selected}

    def _finish_plate_import(self, result, operation_id=None):
        capture, entries = result['capture'], result['entries']
        self._object_catalog = {'id':Path(capture['snapshot']).stem,'capture':capture,'entries':entries}
        if 'selected' not in result:
            self._preview_jobs.cancel()
            self._imported_parts, self._surface_catalog, self._plate_origin = None, [], None
            self._reply(dict(self._public_object_catalog(), type='plate_objects',
                             plate_index=capture['plate_index'], operation_id=operation_id))
            return
        selected = result['selected']
        self._plate_origin = {'digest':result['digest'],'plate_index':capture['plate_index'],
                              'snapshot':str(capture['snapshot']),'object_key':selected['key'],
                              'object_identity':selected['identity'],
                              'object_catalog':[(e['key'],e['name'],e['identity']) for e in entries]}
        self._accept_import(result['meshes'], capture['filename'], 'plate', result['catalog'],
                            operation_id, capture['plate_index'], selected)

    def _choose_plate_object(self, msg):
        scope = self._object_catalog
        if not scope or msg.get('catalog_id') != scope['id']:
            raise ValueError(OBJECT_ERROR)
        selected = next((e for e in scope['entries'] if e['key'] == msg.get('object_key')), None)
        if selected is None:
            raise ValueError('Escolha um objeto da lista antes de importar.')
        if int(orca.host.model().current_plate_index()) != scope['capture']['plate_index']:
            self._object_catalog = None
            raise ValueError(OBJECT_ERROR)
        def load(check):
            return self._load_selected_object(scope['capture'], scope['entries'], selected, check)
        operation_id = int(msg.get('operation_id', 0))
        self._preview_jobs.cancel()
        if msg.get('async'):
            self._background_jobs.start('import_plate_object', operation_id, load)
            self._poll_operation(operation_id)
        else:
            self._finish_plate_import(load(None), operation_id)

    def _start_plate_import(self, operation_id, asynchronous=True):
        capture = capture_plate_snapshot(orca.host, self._data_dir())
        self._preview_jobs.cancel()

        def load(check):
            entries = list_plate_objects(capture)
            if check:
                check()
            if len(entries) > 1:
                return {'capture':capture,'entries':entries}
            return self._load_selected_object(capture, entries, entries[0], check)

        if asynchronous:
            self._background_jobs.start('import_from_plate', operation_id, load)
            self._poll_operation(operation_id)
        else:
            self._finish_plate_import(load(None))

    @staticmethod
    def _validate_plate_origin(capture, origin, check=None):
        if capture['plate_index'] != origin['plate_index']:
            raise ValueError('A bandeja mudou. Atualize o modelo antes de aplicar o crochê.')
        key = resolve_plate_object(capture, origin) if 'object_key' in origin else None
        current, digest = (read_plate_snapshot(capture, check, object_key=key) if key is not None
                           else read_plate_snapshot(capture, check))
        del current
        if digest != origin['digest']:
            raise ValueError('A bandeja mudou. Atualize o modelo antes de aplicar o crochê.')

    def _start_plate_apply(self, msg, selected):
        meshes = self._preview_jobs.completed_meshes(msg.get('preview_request_id'), selected,
                                                    msg.get('crochet_intensity', 100))
        if meshes is None:
            raise ValueError('Clique em Preview e aguarde o cálculo antes de aplicar.')
        capture = capture_plate_snapshot(orca.host, self._data_dir())
        origin = dict(self._plate_origin)
        name = sanitize_filename(str(msg.get('name') or self._imported_parts[0].name))
        target = self._data_dir() / 'exports' / (name + '_croche.3mf')

        def prepare(check):
            self._validate_plate_origin(capture, origin, check)
            check()
            target.parent.mkdir(parents=True, exist_ok=True)
            write_orca_3mf(target, meshes, plate_name=name)
            check()
            return {'path':str(target),'source_backup':str(capture['snapshot'])}

        self._background_jobs.start('apply_to_plate', int(msg.get('operation_id', 0)), prepare)
        self._poll_operation(int(msg.get('operation_id', 0)))

    def _poll_operation(self, operation_id):
        message = self._background_jobs.poll(operation_id)
        if message['type'] == 'operation_complete':
            result = message['result']
            if message['action'] in ('import_from_plate','import_plate_object'):
                self._finish_plate_import(result, operation_id)
            else:
                ok, status = dispatch_files_to_plater([Path(result['path'])])
                self._reply(dict(result,type='action_result',action='apply_to_plate',operation_id=operation_id,ok=ok,
                                 message='Versão com crochê enviada à bandeja. O original foi preservado.' if ok else status))
        else:
            self._reply(message)

    def get_name(self) -> str:
        return "Croche Studio"

    def get_icon(self) -> str:
        try:
            s_fn = getattr(orca.host.plugin, "storage", None)
            s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
            s_dir.mkdir(parents=True, exist_ok=True)
            icon_file = s_dir / "icon.svg"
            if not icon_file.is_file() or icon_file.read_text(encoding="utf-8") != ICON_SVG_CONTENT:
                icon_file.write_text(ICON_SVG_CONTENT, encoding="utf-8")
            return str(icon_file)
        except Exception:
            return ""

    def get_ui(self) -> str:
        return get_studio_html(mode="page")

    def get_default_config(self) -> dict[str, Any]:
        return {"version": "1.5.0"}

    @staticmethod
    def _build_import_summary(imported: list[Any], filename: str) -> dict[str, Any]:
        slots: dict[int, dict[str, Any]] = {}
        part_items: list[dict[str, Any]] = []
        for idx, part in enumerate(imported):
            for slot, color in part.slot_colors.items():
                slots[slot] = {"slot_id": slot, "hex_color": color, "name": f"Material {slot}"}
            part_slot = int(part.triangle_slots[0]) if len(part.triangle_slots) else 1
            part_items.append({
                "index": idx,
                "name": part.name,
                "faces": int(part.face_count),
                "slot": part_slot,
            })
        return {
            "type": "model_imported",
            "filename": filename,
            "slots": list(slots.values()),
            "part_items": part_items,
            "parts": len(imported),
        }

    def on_message(self, data: Any) -> None:
        """Handle incoming WebView2 messages on the Main UI Thread."""
        if _open_support_requested(data, self.post_message):
            return
        try:
            msg = json.loads(data) if isinstance(data, str) else data
            if not isinstance(msg, dict):
                return
            m_type = msg.get("type")
            if m_type in ('import_from_plate','import_plate_object','import_model','apply_to_plate','preview') and self._background_jobs.busy():
                raise ValueError('Aguarde a operação em andamento.')

            if m_type == "ready":
                s_fn = getattr(orca.host.plugin, "storage", None)
                s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
                user_list = load_user_presets(s_dir)
                self.post_message({
                    "type": "init_state",
                    "params": DEFAULT_PARAMS,
                    "builtin_presets": BUILTIN_PRESETS,
                    "user_presets": user_list,
                    "language": self._get_language(),
                    "languages": LANGUAGE_METADATA,
                    "plate_import_available": callable(getattr(orca.host, 'plater', None)) and callable(getattr(orca.host, 'model', None)),
                })

            elif m_type == 'set_language':
                language = normalize_language(msg.get('language'))
                folder = self._data_dir()
                folder.mkdir(parents=True, exist_ok=True)
                (folder / 'language.json').write_text(json.dumps({'language':language}), encoding='utf-8')
                for controller in list(_STUDIO_CONTROLLERS):
                    controller._language = language
                    controller._reply({'type':'language_changed','language':language})

            elif m_type == 'cancel_preview':
                self._preview_jobs.cancel()

            elif m_type == 'preview_status':
                self._reply(self._preview_jobs.poll(int(msg.get('request_id', 0))))

            elif m_type == 'operation_status':
                self._poll_operation(int(msg.get('operation_id', 0)))

            elif m_type == 'import_from_plate':
                self._start_plate_import(int(msg.get('operation_id', 0)), bool(msg.get('async')))

            elif m_type == 'import_plate_object':
                self._choose_plate_object(msg)

            elif m_type == "randomize":
                base = msg.get("params") or DEFAULT_PARAMS
                rnd = generate_random_printable_params(base)
                self.post_message({"type": "params_updated", "params": rnd})

            elif m_type == "preset_save":
                name = str(msg.get("name", "Meu Preset"))
                params = msg.get("params", DEFAULT_PARAMS)
                s_fn = getattr(orca.host.plugin, "storage", None)
                s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
                save_user_preset(name, params, s_dir)
                user_list = load_user_presets(s_dir)
                self.post_message({"type": "presets_updated", "user_presets": user_list})

            elif m_type == "preset_delete":
                pid = str(msg.get("id", ""))
                s_fn = getattr(orca.host.plugin, "storage", None)
                s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
                delete_user_preset(pid, s_dir)
                user_list = load_user_presets(s_dir)
                self.post_message({"type": "presets_updated", "user_presets": user_list})

            elif m_type == "import_model":
                encoded = msg.get("data", "")
                if not isinstance(encoded, str) or len(encoded) > (MAX_IMPORT_BYTES * 4 // 3 + 8):
                    raise ValueError("Arquivo excede o limite de 64 MiB.")
                try:
                    raw = base64.b64decode(encoded, validate=True)
                except (ValueError, binascii.Error):
                    raise ValueError("Dados de importação inválidos.") from None
                imported = import_model(raw, str(msg.get("filename", "")))
                self._accept_import(imported, str(msg.get('filename', '')))
                self._plate_origin = None
                self._object_catalog = None

            elif m_type == 'apply_to_plate':
                if self._plate_origin is None or not self._imported_parts:
                    raise ValueError('Importe o modelo da bandeja antes de aplicar o crochê.')
                params = normalize_params(dict(DEFAULT_PARAMS, selected_surface_ids=msg.get('surface_ids'),
                                               crochet_intensity=msg.get('crochet_intensity', 100),
                                               active_color_slots=sorted({s for m in self._imported_parts for s in m.slot_colors}),
                                               auto_configure_slicer=False))
                selected = params['selected_surface_ids']
                known = {s['id'] for s in self._surface_catalog}
                if not selected or not set(selected).issubset(known):
                    raise ValueError('Escolha a superfície que receberá o crochê.')
                if msg.get('async'):
                    self._start_plate_apply(msg, selected)
                    return
                capture = capture_plate_snapshot(orca.host, self._data_dir())
                self._validate_plate_origin(capture, self._plate_origin)
                snapshot = capture['snapshot']
                meshes = self._preview_jobs.completed_meshes(msg.get('preview_request_id'), selected,
                                                            params['crochet_intensity'])
                if meshes is None:
                    raise ValueError('Clique em Preview e aguarde o cálculo antes de aplicar.')
                name = sanitize_filename(str(msg.get('name') or self._imported_parts[0].name))
                target = self._data_dir() / 'exports' / (name + '_croche.3mf')
                target.parent.mkdir(parents=True, exist_ok=True)
                write_orca_3mf(target, meshes, plate_name=name)
                ok, message = dispatch_files_to_plater([target])
                self._reply({'type':'action_result','action':'apply_to_plate','ok':ok,
                                   'message':'Versão com crochê enviada à bandeja. O original foi preservado.' if ok else message,
                                   'path':str(target),'source_backup':str(snapshot)})

            elif m_type == "preview":
                apply_crochet = bool(msg.get("apply_crochet", True))
                request_id = int(msg.get('request_id', 0))
                if msg.get('async'):
                    self._preview_jobs.start(request_id, msg.get('params', {}), self._imported_parts, apply_crochet)
                    self._reply(self._preview_jobs.poll(request_id))
                else:
                    meshes = build_studio_meshes(msg.get("params", {}), self._imported_parts, apply_crochet=apply_crochet)
                    payload = mesh_preview(meshes, request_id)
                    payload['apply_crochet'] = apply_crochet
                    self._reply(payload)

            elif m_type == "export_file":
                fmt = str(msg.get("format", "stl")).lower()
                params = normalize_params(msg.get("params"))
                meshes = build_studio_meshes(params, self._imported_parts,
                                             apply_crochet=bool(msg.get("apply_crochet", True)))
                clean_name = sanitize_filename(params["name"])

                tmp_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator" / "exports"
                tmp_dir.mkdir(parents=True, exist_ok=True)

                if fmt == "3mf":
                    out_path = tmp_dir / f"{clean_name}.3mf"
                    write_orca_3mf(out_path, meshes, plate_name=clean_name)
                else:
                    out_path = tmp_dir / f"{clean_name}.stl"
                    write_binary_stl(out_path, meshes)

                self.post_message({
                    "type": "action_result",
                    "ok": True,
                    "message": f"Arquivo salvo com sucesso em: {out_path.name}",
                    "path": str(out_path),
                })

            elif m_type == "send_to_plater":
                params = normalize_params(msg.get("params"))
                clean_name = sanitize_filename(params["name"])
                tmp_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator" / "exports"
                tmp_dir.mkdir(parents=True, exist_ok=True)

                meshes = build_studio_meshes(params, self._imported_parts,
                                             apply_crochet=bool(msg.get("apply_crochet", True)))
                unique_slots = {int(s) for m in meshes for s in m.slot_colors}
                use_3mf = len(meshes) > 1 or len(unique_slots) > 1
                if use_3mf:
                    out_file = tmp_dir / f"{clean_name}_plater.3mf"
                    write_orca_3mf(out_file, meshes, plate_name=clean_name)
                else:
                    out_file = tmp_dir / f"{clean_name}_plater.stl"
                    write_binary_stl(out_file, meshes)

                ok, status_msg = dispatch_files_to_plater([out_file])

                if ok and params.get("auto_configure_slicer"):
                    _apply_slicer_mechanical_presets_async(params)

                fmt_label = "3MF colorido/multi-partes" if use_3mf else "STL"
                self.post_message({
                    "type": "action_result",
                    "ok": ok,
                    "message": f"Abertura solicitada ({fmt_label}). Confira o modelo na mesa." if ok else status_msg,
                    "paths": [str(out_file)],
                })
        except Exception as exc:
            self._reply({"type": "action_result", "ok": False, "message": f"Erro: {exc}", "action": msg.get("type") if isinstance(locals().get("msg"), dict) else None, "request_id": msg.get("request_id", 0) if isinstance(locals().get("msg"), dict) else 0, "operation_id":msg.get('operation_id') if isinstance(locals().get('msg'), dict) else None})


class CrochetStudioDockCapability(orca.script.ScriptPluginCapabilityBase):
    """Side dock capability panel in OrcaSlicer."""

    def __init__(self) -> None:
        super().__init__()
        self._panel = None
        self._pending_messages = []
        self._controller = CrochetStudioPageCapability()
        self._controller.post_message = self._post_to_panel

    def _post_to_panel(self, payload: dict) -> None:
        if self._panel is not None and callable(getattr(self._panel, "post", None)):
            self._panel.post(payload)
        else:
            self._pending_messages.append(payload)

    def on_message(self, data: Any) -> None:
        if _open_support_requested(data, self._post_to_panel):
            return
        self._controller.on_message(data)

    def _on_close(self) -> None:
        self._controller.on_unload()
        self._panel = None
        self._pending_messages.clear()

    def get_ui(self) -> str:
        return get_studio_html(mode="dock")

    def get_name(self) -> str:
        return "Orca Crochet Studio - Painel Lateral"

    def execute(self) -> Any:
        if self._panel is not None:
            if callable(getattr(self._panel, "is_open", None)) and not self._panel.is_open():
                self._panel = None
            elif callable(getattr(self._panel, "show", None)):
                self._panel.show()
                return self._panel
        ui_host = getattr(orca.host, "ui", None)
        create = getattr(ui_host, "create_dock_panel", None)
        if callable(create):
            self._panel = create(
                self.get_ui(), title="Croche Studio", width=440, height=820,
                on_message=self.on_message, on_close=self._on_close, dock="right",
            )
            for message in self._pending_messages:
                self._panel.post(message)
            self._pending_messages.clear()
            return self._panel
        return None


@orca.plugin
class OrcaCrochetStudioPlugin(orca.base):
    """Entry point for Orca Crochet Studio plugin registration."""

    def register_capabilities(self) -> None:
        orca.register_capability(CrochetStudioPageCapability)
        orca.register_capability(CrochetStudioDockCapability)

        # Audit-safe permissions (threading=True, zero process permission, zero wildcards)
        data_root = str(_orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator")
        orca.request_permissions(
            threading=True,
            fs_read=[data_root],
            fs_readwrite=[data_root],
        )
