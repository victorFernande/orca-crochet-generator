"""Watertight 2-manifold mesh generation engine for Orca Crochet Studio.

Produces 100% manifold, support-free printable meshes for:
- Parametric vases, planters, and baskets (solid base, impermeable inner wall, rounded rim).
- Complementary water collection saucer trays.
- Selective normal displacement for imported 3MF/STL meshes with AMS color mask blending.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .crochet_math import (
    clamp_support_free_slopes,
    evaluate_crochet_displacement,
    evaluate_organic_displacement,
    pchip_monotone_spline,
)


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
