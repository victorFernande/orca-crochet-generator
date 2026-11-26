"""Synthetic meshes for isolated unit tests; never bundled in the plugin."""
import math
import numpy as np
from crochet_studio.mesh_generator import MeshData

def _uv_ellipsoid(
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    name: str,
    slot: int,
    color: str,
    n_u: int = 24,
    n_v: int = 14,
) -> MeshData:
    """Generate a closed, watertight 2-manifold UV ellipsoid for sample figurines."""
    cx, cy, cz = center
    rx, ry, rz = radii
    verts: list[list[float]] = [[cx, cy, cz - rz]]
    for iv in range(1, n_v):
        phi = math.pi * iv / n_v - math.pi * 0.5
        cp, sp = math.cos(phi), math.sin(phi)
        for iu in range(n_u):
            th = 2.0 * math.pi * iu / n_u
            verts.append([cx + rx * cp * math.cos(th), cy + ry * cp * math.sin(th), cz + rz * sp])
    verts.append([cx, cy, cz + rz])
    top_idx = len(verts) - 1
    faces: list[list[int]] = []
    for iu in range(n_u):
        nxt = (iu + 1) % n_u
        faces.append([0, 1 + nxt, 1 + iu])
    for iv in range(n_v - 2):
        r0 = 1 + iv * n_u
        r1 = r0 + n_u
        for iu in range(n_u):
            nxt = (iu + 1) % n_u
            faces.append([r0 + iu, r0 + nxt, r1 + nxt])
            faces.append([r0 + iu, r1 + nxt, r1 + iu])
    last_r = 1 + (n_v - 2) * n_u
    for iu in range(n_u):
        nxt = (iu + 1) % n_u
        faces.append([last_r + iu, last_r + nxt, top_idx])
    m = MeshData(np.array(verts, dtype=np.float32), np.array(faces, dtype=np.int32), name=name)
    m.triangle_slots = np.full(m.face_count, slot, dtype=np.int32)
    m.slot_colors = {slot: color}
    return m


def build_sample_bear_meshes() -> list[MeshData]:
    """Build a multi-part, multi-material sample teddy bear figurine for instant testing."""
    specs = [
        ("Urso_Corpo", (0.0, 0.0, 22.0), (19.0, 17.0, 22.0), 1, "#C88E5B"),
        ("Urso_Cabeca", (0.0, 0.0, 54.0), (18.0, 17.0, 17.0), 1, "#C88E5B"),
        ("Urso_Orelha_Esq", (-13.0, 0.0, 68.0), (6.5, 4.5, 6.5), 1, "#C88E5B"),
        ("Urso_Orelha_Dir", (13.0, 0.0, 68.0), (6.5, 4.5, 6.5), 1, "#C88E5B"),
        ("Urso_Braco_Esq", (-18.0, 4.0, 28.0), (6.5, 6.5, 11.0), 1, "#C88E5B"),
        ("Urso_Braco_Dir", (18.0, 4.0, 28.0), (6.5, 6.5, 11.0), 1, "#C88E5B"),
        ("Urso_Perna_Esq", (-11.0, 12.0, 8.0), (7.5, 11.0, 8.0), 1, "#C88E5B"),
        ("Urso_Perna_Dir", (11.0, 12.0, 8.0), (7.5, 11.0, 8.0), 1, "#C88E5B"),
        ("Urso_Focinho", (0.0, 15.5, 51.0), (7.5, 5.5, 5.5), 3, "#EED8BA"),
        ("Urso_Olho_Esq", (-6.5, 15.2, 57.5), (2.3, 2.0, 2.5), 2, "#1E222A"),
        ("Urso_Olho_Dir", (6.5, 15.2, 57.5), (2.3, 2.0, 2.5), 2, "#1E222A"),
        ("Urso_Nariz", (0.0, 20.8, 52.5), (2.8, 2.0, 2.0), 2, "#1E222A"),
    ]
    return [_uv_ellipsoid(c, r, n, s, col) for n, c, r, s, col in specs]

