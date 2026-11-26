"""Regressões encontradas ao retomar o estado deixado pela outra IA."""
from __future__ import annotations

from sdk_test_support import install_test_sdk
install_test_sdk()

import io
import json
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

import numpy as np
import crochet_studio
from crochet_studio.exporters import write_orca_3mf
from crochet_studio.mesh_generator import MeshData, collect_target_meshes
from mesh_fixtures import build_sample_bear_meshes
from crochet_studio.studio_engine import build_studio_meshes, mesh_preview
from crochet_studio.schema import normalize_params
from crochet_studio.model_import import import_model
from crochet_studio.plugin_main import CrochetStudioPageCapability
from crochet_studio.schema import SCHEMA_VERSION


class TestResumeRegressions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='croche_resume_')
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def tetra(self, shift=0):
        return MeshData(np.array([[0,0,0],[10,0,0],[0,10,0],[0,0,10]], dtype=float) + [shift,0,0],
                        [[0,2,1],[0,1,3],[0,3,2],[1,2,3]], 'Tetra')

    def test_manifest_module_and_schema_versions_agree(self):
        meta = tomllib.loads((ROOT/'pyproject.toml').read_text(encoding='utf-8'))
        self.assertEqual(meta['project']['version'], SCHEMA_VERSION)
        self.assertEqual(meta['tool']['orcaslicer']['plugin']['version'], SCHEMA_VERSION)
        self.assertEqual(crochet_studio.__version__, SCHEMA_VERSION)

    def test_export_and_send_follow_original_preview_until_crochet_is_calculated(self):
        cap = CrochetStudioPageCapability()
        cap._imported_parts = [self.tetra()]
        messages = []
        cap.post_message = messages.append
        params = {'studio_mode':'modifier', 'name':'Original', 'auto_configure_slicer':False}
        with patch('crochet_studio.plugin_main._orca_user_config_root', return_value=self.folder), \
             patch('crochet_studio.plugin_main.dispatch_files_to_plater', return_value=(True,'ok')) as send:
            cap.on_message({'type':'export_file','format':'stl','params':params,'apply_crochet':False})
            self.assertTrue(messages[-1]['ok'])
            exported = import_model(Path(messages[-1]['path']).read_bytes(), 'original.stl')
            self.assertEqual(exported[0].face_count, 4, 'Exportou relevo apesar da prévia original')
            cap.on_message({'type':'send_to_plater','params':params,'apply_crochet':False})
            submitted = send.call_args.args[0][0]
            self.assertEqual(import_model(submitted.read_bytes(), submitted.name)[0].face_count, 4)
            cap.on_message({'type':'export_file','format':'stl','params':params,'apply_crochet':True})
            self.assertGreater(import_model(Path(messages[-1]['path']).read_bytes(),'textured.stl')[0].face_count,4)

    def test_each_3mf_object_has_selectable_disconnected_components(self):
        first, second = self.tetra(), self.tetra(25)
        merged = MeshData(np.concatenate([first.vertices,second.vertices]),
                          np.concatenate([first.faces,second.faces+4]),'DuasPartes')
        other = self.tetra(50)
        file = write_orca_3mf(self.folder/'parts.3mf',[merged,other])
        imported = import_model(file.read_bytes(),'parts.3mf')
        self.assertEqual(len(imported),3, 'A divisão só funcionava quando havia um único objeto no 3MF')
        self.assertEqual(sum(m.face_count for m in imported),12)

    def test_saucer_clearance_uses_actual_vessel_bounds(self):
        params = normalize_params({'studio_mode':'generator', 'height_mm':85,
                                  'has_saucer_tray':True, 'has_drainage_holes':True,
                                  'diameter_bottom_mm':75, 'diameter_waist_mm':105,
                                  'relief_depth_mm':2.2, 'stitch_type':'jersey'})
        vessel, saucer = collect_target_meshes(params)
        gap = saucer.vertices[:,0].min() - vessel.vertices[:,0].max()
        self.assertGreaterEqual(gap, 9.99, 'O pratinho sobrepõe o relevo do vaso bojudo')

    def test_medium_bear_preview_keeps_every_surface_triangle(self):
        meshes = build_studio_meshes({'studio_mode':'modifier', 'active_color_slots':[1]},
                                     build_sample_bear_meshes())
        preview = mesh_preview(meshes)
        self.assertGreater(preview['triangles'], 100_000)
        self.assertFalse(preview['sampled'], 'Modelo médio parecia furado por amostragem de faces')
        self.assertEqual(sum(p['face_count'] for p in preview['meshes']), preview['triangles'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
