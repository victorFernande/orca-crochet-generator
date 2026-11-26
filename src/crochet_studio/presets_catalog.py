"""Factory presets catalog and user presets CRUD for Orca Crochet Studio.

Includes 10 built-in curated presets covering planters, vases, baskets, and multi-color modifiers,
plus persistent JSON storage in OrcaSlicer's user plugin directory.
"""

from __future__ import annotations

import copy
import json
import random
import re
import time
from pathlib import Path
from typing import Any

from .schema import DEFAULT_PARAMS, normalize_params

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
