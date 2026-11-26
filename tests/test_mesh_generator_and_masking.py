"""Tests for 2-manifold watertight mesh generation, saucer tray geometry,
and selective AMS color slot vertex masking with feathering.
"""

from __future__ import annotations

from sdk_test_support import install_test_sdk
install_test_sdk()

import os
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Ensure OrcaSlicer embedded Python packages (numpy) are on sys.path
_CP_TAG = f"cp{sys.version_info.major}{sys.version_info.minor}"
if sys.platform == "win32":
    _ORCA_BASE = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / "OrcaSlicer"
elif sys.platform == "darwin":
    _ORCA_BASE = Path.home() / "Library" / "Application Support" / "OrcaSlicer"
else:
    _ORCA_BASE = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")) / "OrcaSlicer"

for _cand in (_ORCA_BASE / "python" / "packages" / _CP_TAG, _ORCA_BASE / "python" / "packages" / "cp312"):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import numpy as np

from crochet_studio.color_masking import compute_vertex_mask
from crochet_studio.mesh_generator import (
    MeshData,
    collect_target_meshes,
    generate_crochet_vase,
    generate_saucer_tray,
    modify_imported_mesh,
)
from crochet_studio.schema import DEFAULT_PARAMS, normalize_params


def _assert_strict_2_manifold(test_case: unittest.TestCase, mesh: MeshData) -> None:
    """Verify that every directed half-edge (u, v) is paired with exactly one opposing half-edge (v, u)."""
    edges: dict[tuple[int, int], int] = {}
    for face in mesh.faces:
        for i in range(3):
            u = int(face[i])
            v = int(face[(i + 1) % 3])
            edges[(u, v)] = edges.get((u, v), 0) + 1

    # Check manifold conditions
    for (u, v), count in edges.items():
        test_case.assertEqual(count, 1, f"Non-manifold boundary or duplicate edge: ({u}, {v}) appeared {count} times")
        opp_count = edges.get((v, u), 0)
        test_case.assertEqual(opp_count, 1, f"Unmatched boundary hole edge: ({u}, {v}) has no opposing ({v}, {u})")


class TestMeshGeneratorAndMasking(unittest.TestCase):
    def test_01_parametric_vessel_all_3_stitches_watertight_manifold(self) -> None:
        for st in ("cable", "jersey", "basketweave"):
            with self.subTest(stitch=st):
                params = normalize_params({
                    "stitch_type": st,
                    "height_mm": 60.0,
                    "diameter_bottom_mm": 50.0,
                    "diameter_top_mm": 60.0,
                    "stitch_density_u": 12,
                    "stitch_density_v": 16,
                })
                mesh = generate_crochet_vase(params)
                self.assertGreater(mesh.vertex_count, 100)
                self.assertGreater(mesh.face_count, 200)
                # Verify minimum Z is grounded at 0
                self.assertAlmostEqual(float(np.min(mesh.vertices[:, 2])), 0.0, places=2)
                # Verify strict 2-manifold
                _assert_strict_2_manifold(self, mesh)

    def test_02_saucer_tray_watertight_manifold(self) -> None:
        params = normalize_params({"diameter_bottom_mm": 60.0, "has_saucer_tray": True})
        saucer = generate_saucer_tray(params)
        self.assertGreater(saucer.vertex_count, 50)
        _assert_strict_2_manifold(self, saucer)

    def test_03_collect_target_meshes(self) -> None:
        p_only = normalize_params({"export_target": "model_only"})
        self.assertEqual(len(collect_target_meshes(p_only)), 1)

        p_saucer = normalize_params({"export_target": "saucer_only"})
        self.assertEqual(len(collect_target_meshes(p_saucer)), 1)

        p_both = normalize_params({"export_target": "model_with_saucer"})
        self.assertEqual(len(collect_target_meshes(p_both)), 2)

    def test_04_selective_masking_and_feathering(self) -> None:
        # Create a simple synthetic cylinder mesh
        n_pts = 40
        theta = np.linspace(0, 2 * np.pi, 10, endpoint=False)
        z = np.linspace(0, 40, 4)
        tg, zg = np.meshgrid(theta, z)
        verts = np.column_stack([np.cos(tg).ravel() * 20.0, np.sin(tg).ravel() * 20.0, zg.ravel()]).astype(np.float32)

        faces_list = []
        for r in range(3):
            for c in range(10):
                nxt = (c + 1) % 10
                v0 = r * 10 + c
                v1 = r * 10 + nxt
                v2 = (r + 1) * 10 + nxt
                v3 = (r + 1) * 10 + c
                faces_list.append([v0, v1, v2])
                faces_list.append([v0, v2, v3])
        faces = np.array(faces_list, dtype=np.int32)
        mesh = MeshData(verts, faces, name="test_cyl")

        # Selective mask: only Z between 15 and 35
        mask = compute_vertex_mask(verts, faces, triangle_slot_ids=None, active_slots={1}, z_min=15.0, z_max=35.0, feather_radius=2.0)
        self.assertEqual(len(mask), len(verts))
        # Vertices below 15mm must be 0.0
        self.assertTrue(np.all(mask[verts[:, 2] < 12.0] == 0.0))

        # Modify mesh with this mask
        params = normalize_params({"relief_depth_mm": 2.0, "stitch_type": "jersey"})
        mod_mesh = modify_imported_mesh(mesh, params, mask)

        # Bottom vertices (w=0) must remain at identical coordinates
        diff = np.abs(mod_mesh.vertices[verts[:, 2] < 12.0] - verts[verts[:, 2] < 12.0])
        self.assertAlmostEqual(float(np.max(diff)), 0.0, places=4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
