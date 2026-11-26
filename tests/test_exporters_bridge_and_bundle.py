"""Tests for binary STL and multi-object 3MF exporters, presets catalog CRUD,
PEP 723 bundling, and WebView2 capability IPC roundtrips.
"""

from __future__ import annotations

from sdk_test_support import install_test_sdk
install_test_sdk()

import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile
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

from crochet_studio.exporters import sanitize_filename, write_binary_stl, write_orca_3mf
from crochet_studio.mesh_generator import collect_target_meshes, generate_crochet_vase
from crochet_studio.plugin_main import (
    CrochetStudioDockCapability,
    CrochetStudioPageCapability,
    OrcaCrochetStudioPlugin,
    _format_other_instance_payload,
)
from crochet_studio.presets_catalog import (
    BUILTIN_PRESETS,
    delete_user_preset,
    generate_random_printable_params,
    load_user_presets,
    save_user_preset,
)
from crochet_studio.schema import DEFAULT_PARAMS, normalize_params


class TestExportersBridgeAndBundle(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory(prefix="orca_crochet_test_")
        self.tmp_path = Path(self.tmp_dir.name)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_01_binary_stl_export_format_and_size(self) -> None:
        params = normalize_params({"height_mm": 50.0, "stitch_density_u": 12, "stitch_density_v": 12})
        mesh = generate_crochet_vase(params)
        stl_file = self.tmp_path / "test_vase.stl"

        write_binary_stl(stl_file, [mesh])
        self.assertTrue(stl_file.is_file())

        expected_size = 80 + 4 + (50 * mesh.face_count)
        actual_size = stl_file.stat().st_size
        self.assertEqual(actual_size, expected_size)

        with open(stl_file, "rb") as fh:
            header = fh.read(80)
            self.assertIn(b"Orca Crochet Studio", header)
            tri_count = struct.unpack("<I", fh.read(4))[0]
            self.assertEqual(tri_count, mesh.face_count)

    def test_02_orca_3mf_archive_validity(self) -> None:
        params = normalize_params({"export_target": "model_with_saucer", "height_mm": 50.0, "stitch_density_u": 10, "stitch_density_v": 10})
        meshes = collect_target_meshes(params)
        self.assertEqual(len(meshes), 2)

        mf_file = self.tmp_path / "test_crochet_project.3mf"
        write_orca_3mf(mf_file, meshes, plate_name="Vaso_e_Prato")
        self.assertTrue(mf_file.is_file())

        with zipfile.ZipFile(mf_file, "r") as zf:
            namelist = zf.namelist()
            self.assertIn("[Content_Types].xml", namelist)
            self.assertIn("_rels/.rels", namelist)
            self.assertIn("3D/3dmodel.model", namelist)
            model_xml = zf.read("3D/3dmodel.model").decode("utf-8")
            self.assertIn('<object id="1"', model_xml)
            self.assertIn('<object id="2"', model_xml)

    def test_03_sanitize_filename(self) -> None:
        dirty = "Vaso Secret & Cert Conf / Teste!"
        clean = sanitize_filename(dirty)
        self.assertNotIn("secret", clean.lower())
        self.assertNotIn("cert", clean.lower())
        self.assertNotIn("conf", clean.lower())
        self.assertNotIn("/", clean)
        self.assertNotIn("&", clean)

    def test_04_presets_crud_and_randomizer(self) -> None:
        self.assertEqual(len(BUILTIN_PRESETS), 10)

        # User CRUD
        record = save_user_preset("Meu Teste Preset", DEFAULT_PARAMS, storage_dir=self.tmp_path)
        self.assertEqual(record["name"], "Meu Teste Preset")

        loaded = load_user_presets(storage_dir=self.tmp_path)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["id"], record["id"])

        ok_del = delete_user_preset(record["id"], storage_dir=self.tmp_path)
        self.assertTrue(ok_del)
        self.assertEqual(len(load_user_presets(storage_dir=self.tmp_path)), 0)

        # Randomizer
        rnd = generate_random_printable_params(seed=42)
        self.assertIn(rnd["stitch_type"], ("amigurumi", "jersey", "cable", "basketweave"))
        self.assertGreater(rnd["height_mm"], 50.0)

    def test_05_capability_page_and_dock_ipc_roundtrip(self) -> None:
        plugin = OrcaCrochetStudioPlugin()
        plugin.register_capabilities()

        page_cap = CrochetStudioPageCapability()
        dock_cap = CrochetStudioDockCapability()
        self.assertEqual(page_cap.get_name(), "Croche Studio")
        self.assertEqual(dock_cap.get_name(), "Orca Crochet Studio - Painel Lateral")

        outbox: list[dict] = []
        page_cap.post_message = lambda p: outbox.append(p)

        # 1. Ready message
        page_cap.on_message('{"type": "ready", "mode": "page"}')
        self.assertGreaterEqual(len(outbox), 1)
        self.assertEqual(outbox[0]["type"], "init_state")
        self.assertEqual(len(outbox[0]["builtin_presets"]), 10)

        # 2. Randomize message
        outbox.clear()
        page_cap.on_message('{"type": "randomize"}')
        self.assertEqual(len(outbox), 1)
        self.assertEqual(outbox[0]["type"], "params_updated")

        # 3. Export STL message
        outbox.clear()
        page_cap.on_message('{"type": "export_file", "format": "stl", "params": {"studio_mode": "generator", "name": "TestVase", "height_mm": 40, "stitch_density_u": 8, "stitch_density_v": 8}}')
        self.assertEqual(len(outbox), 1)
        self.assertEqual(outbox[0]["type"], "action_result")
        self.assertTrue(outbox[0]["ok"])

        # Format other instance payload test
        dummy_paths = [self.tmp_path / "part1.stl", self.tmp_path / "part2.stl"]
        payload = _format_other_instance_payload(dummy_paths)
        self.assertTrue(payload.startswith('"orca-slicer.exe";'))
        self.assertFalse(payload.endswith(";"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
