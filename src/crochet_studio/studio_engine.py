"""Mesmo caminho de geometria para prévia, exportação e envio para a mesa."""
from __future__ import annotations

from typing import Any
import base64
import numpy as np

from .color_masking import compute_vertex_mask
from .mesh_generator import MeshData, collect_target_meshes, modify_imported_mesh
from .schema import normalize_params
from .surface_selection import assign_surface_regions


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
            item.update(vertices=np.round(vertices, 5).tolist(), faces=faces.tolist(),
                        normals=np.round(normals, 5).tolist(), slots=m.triangle_slots.tolist())
            if hasattr(m, 'surface_ids'):
                item['surface_ids'] = m.surface_ids.tolist()
        parts.append(item)

    return {"type": "mesh_preview", "request_id": request_id, "meshes": parts,
            "bounds": bounds, "triangles": total, "sampled": False}
