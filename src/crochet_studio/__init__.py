"""Orca Crochet Studio — Parametric 3D Crochet, Cable Knit & Wicker Surfaces for OrcaSlicer."""

from __future__ import annotations

import importlib
from typing import Any

from .schema import (
    DEFAULT_PARAMS,
    SCHEMA_VERSION,
    VALID_EXPORT_TARGETS,
    VALID_RIM_STYLES,
    VALID_SHAPE_TYPES,
    VALID_STITCH_TYPES,
    VALID_STUDIO_MODES,
    VALID_MAPPING_MODES,
    normalize_params,
)
from .crochet_math import (
    amigurumi_displacement,
    evaluate_organic_displacement,
    basketweave_displacement,
    cable_knit_displacement,
    clamp_support_free_slopes,
    evaluate_crochet_displacement,
    jersey_displacement,
    pchip_monotone_spline,
)
from .plugin_main import (
    CrochetStudioDockCapability,
    CrochetStudioPageCapability,
    OrcaCrochetStudioPlugin,
)

__version__ = "1.4.2"

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "MeshData": (".mesh_generator", "MeshData"),
    "generate_crochet_vase": (".mesh_generator", "generate_crochet_vase"),
    "generate_saucer_tray": (".mesh_generator", "generate_saucer_tray"),
    "modify_imported_mesh": (".mesh_generator", "modify_imported_mesh"),
    "collect_target_meshes": (".mesh_generator", "collect_target_meshes"),
    "BUILTIN_PRESETS": (".presets_catalog", "BUILTIN_PRESETS"),
    "load_user_presets": (".presets_catalog", "load_user_presets"),
    "save_user_preset": (".presets_catalog", "save_user_preset"),
    "delete_user_preset": (".presets_catalog", "delete_user_preset"),
    "generate_random_printable_params": (".presets_catalog", "generate_random_printable_params"),
    "write_binary_stl": (".exporters", "write_binary_stl"),
    "write_orca_3mf": (".exporters", "write_orca_3mf"),
    "parse_3mf_color_slots": (".color_masking", "parse_3mf_color_slots"),
    "compute_vertex_mask": (".color_masking", "compute_vertex_mask"),
}


def __getattr__(name: str) -> Any:
    if name in _LAZY_EXPORTS:
        mod_rel, attr_name = _LAZY_EXPORTS[name]
        mod = importlib.import_module(mod_rel, __name__)
        val = getattr(mod, attr_name)
        globals()[name] = val
        return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "__version__",
    "SCHEMA_VERSION",
    "DEFAULT_PARAMS",
    "VALID_STUDIO_MODES",
    "VALID_MAPPING_MODES",
    "VALID_STITCH_TYPES",
    "VALID_SHAPE_TYPES",
    "VALID_RIM_STYLES",
    "VALID_EXPORT_TARGETS",
    "normalize_params",
    "amigurumi_displacement",
    "evaluate_organic_displacement",
    "jersey_displacement",
    "cable_knit_displacement",
    "basketweave_displacement",
    "evaluate_crochet_displacement",
    "clamp_support_free_slopes",
    "pchip_monotone_spline",
    "MeshData",
    "generate_crochet_vase",
    "generate_saucer_tray",
    "modify_imported_mesh",
    "collect_target_meshes",
    "BUILTIN_PRESETS",
    "load_user_presets",
    "save_user_preset",
    "delete_user_preset",
    "generate_random_printable_params",
    "write_binary_stl",
    "write_orca_3mf",
    "parse_3mf_color_slots",
    "compute_vertex_mask",
    "CrochetStudioPageCapability",
    "CrochetStudioDockCapability",
    "OrcaCrochetStudioPlugin",
]
