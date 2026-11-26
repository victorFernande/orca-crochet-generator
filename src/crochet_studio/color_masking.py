"""3MF XML parser, multi-material AMS color slot extractor, and vertex masking engine.

Enables selective displacement texturing:
- Automatic filtering by OrcaSlicer/Bambu Studio 3MF filament slots (e.g., Santa Claus' red clothes).
- 3D vertex brush & height-range mask generation with smooth Laplacian feathering.
"""

from __future__ import annotations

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
