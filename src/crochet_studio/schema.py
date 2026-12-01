"""Parametric schema and validation definitions for Orca Crochet Studio.

Enforces watertight 2-manifold geometric bounds, support-free slope limits,
multi-material AMS slot bindings, and slicer mechanical presets for 3D printed
crochet, knit, and woven models.
"""

from __future__ import annotations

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
