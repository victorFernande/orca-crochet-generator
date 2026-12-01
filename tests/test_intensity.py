"""Intensity changes relief, never the source or approval of another setting."""
from sdk_test_support import install_test_sdk
install_test_sdk()
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from crochet_studio.mesh_generator import MeshData
from crochet_studio.preview_jobs import PreviewJobs
from crochet_studio.plugin_main import CrochetStudioPageCapability
from crochet_studio.schema import normalize_params
from crochet_studio.studio_engine import build_studio_meshes, subdivide_mesh
from crochet_studio.i18n import TRANSLATIONS, translate


def wall():
    mesh = MeshData([[.13, 0, 2], [1.41, 0, 2], [1.41, 0, 4], [.13, 0, 4]],
                    [[0, 1, 2], [0, 2, 3]], 'wall')
    mesh.surface_ids = np.full(2, 3, dtype=np.int32)
    mesh.triangle_slots[:] = 5
    mesh.slot_colors = {5: '#123456'}
    return mesh


def wait_for_preview(jobs, request_id):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        payload = jobs.poll(request_id)
        if payload['type'] != 'preview_progress':
            return payload
        time.sleep(.005)
    raise AssertionError('Preview did not finish')


class TestIntensity(unittest.TestCase):
    def test_intensity_text_is_loaded_in_every_offline_catalog(self):
        for language, strings in TRANSLATIONS.items():
            for key in ['intensity_label', 'intensity_subtle', 'intensity_strong', 'intensity_help']:
                with self.subTest(language=language, key=key):
                    self.assertIn(key, strings)
                    self.assertNotEqual(translate(key, language), key)

    def test_default_clamps_and_invalid_values(self):
        self.assertEqual(normalize_params()['crochet_intensity'], 100)
        for raw, expected in [(-3, 0), (0, 0), (20, 20), (150, 100),
                              (False, 100), (True, 100), (10**400, 100), (-10**400, 0),
                              (None, 100), ('bad', 100), (float('nan'), 100),
                              (float('inf'), 100)]:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_params({'crochet_intensity': raw})['crochet_intensity'], expected)

    def test_zero_preserves_original_topology_and_materials(self):
        source = wall()
        result = build_studio_meshes({'crochet_intensity': 0, 'selected_surface_ids': [3],
                                     'active_color_slots': [5]}, [source])[0]
        np.testing.assert_array_equal(result.vertices, source.vertices)
        np.testing.assert_array_equal(result.faces, source.faces)
        np.testing.assert_array_equal(result.triangle_slots, source.triangle_slots)
        np.testing.assert_array_equal(result.surface_ids, source.surface_ids)
        self.assertEqual(result.slot_colors, source.slot_colors)

    def test_full_intensity_is_compatible_and_reduced_relief_is_proportional(self):
        source = wall()
        before = source.vertices.copy()
        params = {'active_color_slots': [5], 'selected_surface_ids': [3]}
        reference = subdivide_mesh(source, .24, max_faces=1_000_000)
        original_finish = build_studio_meshes(params, [source])[0]
        full = build_studio_meshes(dict(params, crochet_intensity=100), [source])[0]
        subtle = build_studio_meshes(dict(params, crochet_intensity=20), [source])[0]
        np.testing.assert_array_equal(full.vertices, original_finish.vertices)
        np.testing.assert_array_equal(full.faces, subtle.faces)
        np.testing.assert_allclose(subtle.vertices - reference.vertices,
                                   (full.vertices - reference.vertices) * .2, atol=5e-7)
        self.assertGreater(float(np.linalg.norm(full.vertices-reference.vertices, axis=1).max()), .1)
        np.testing.assert_array_equal(source.vertices, before)
        np.testing.assert_array_equal(full.triangle_slots, reference.triangle_slots)
        np.testing.assert_array_equal(subtle.surface_ids, reference.surface_ids)
        np.testing.assert_array_equal(subtle.vertices[subtle.vertices[:, 2] == 2],
                                      reference.vertices[subtle.vertices[:, 2] == 2])

    def test_unselected_part_stays_fixed(self):
        source, protected = wall(), wall()
        protected.surface_ids[:] = 8
        before = protected.vertices.copy()
        result = build_studio_meshes({'crochet_intensity': 35, 'selected_surface_ids': [3],
                                     'active_color_slots': [5]}, [source, protected])
        np.testing.assert_array_equal(result[1].vertices, before)
        np.testing.assert_array_equal(result[1].faces, protected.faces)

    def test_approval_requires_matching_intensity_and_cancel_removes_it(self):
        for intensity in [0, 20, 100]:
            with self.subTest(intensity=intensity):
                result = [wall()]
                jobs = PreviewJobs(lambda *a, **kw: result,
                                   lambda m, r: {'type': 'mesh_preview', 'request_id': r})
                jobs.start(7, {'selected_surface_ids': [3], 'crochet_intensity': intensity}, result, True)
                wait_for_preview(jobs, 7)
                self.assertIs(jobs.completed_meshes(7, [3], intensity), result)
                self.assertIsNone(jobs.completed_meshes(7, [3], (intensity + 1) % 101))
                jobs.cancel()
                self.assertIsNone(jobs.completed_meshes(7, [3], intensity))

    def test_both_apply_paths_refuse_preview_from_another_intensity(self):
        for asynchronous in [False, True]:
            with self.subTest(asynchronous=asynchronous), tempfile.TemporaryDirectory() as folder, \
                 patch.dict(os.environ, APPDATA=folder):
                source = wall()
                cap = CrochetStudioPageCapability()
                cap._imported_parts = [source]
                cap._surface_catalog = [{'id': 3}]
                cap._plate_origin = {'digest': 'same', 'plate_index': 0}
                cap._background_jobs = Mock()
                cap._background_jobs.busy.return_value = False
                cap._background_jobs.poll.return_value = {'type': 'operation_progress', 'operation_id': 8}
                cap._preview_jobs = PreviewJobs(lambda *a, **kw: [source],
                                               lambda m, r: {'type': 'mesh_preview', 'request_id': r})
                cap._preview_jobs.start(7, {'selected_surface_ids': [3], 'crochet_intensity': 20}, [source], True)
                wait_for_preview(cap._preview_jobs, 7)
                messages = []
                cap.post_message = messages.append
                with patch('crochet_studio.plugin_main.capture_plate_snapshot', return_value={'snapshot': Path('backup.3mf')}) as capture, \
                     patch.object(cap, '_validate_plate_origin'), \
                     patch('crochet_studio.plugin_main.write_orca_3mf') as write, \
                     patch('crochet_studio.plugin_main.dispatch_files_to_plater', return_value=(True, 'ok')) as dispatch:
                    cap.on_message({'type': 'apply_to_plate', 'async': asynchronous, 'operation_id': 8,
                                    'preview_request_id': 7, 'surface_ids': [3], 'crochet_intensity': 80})
                    self.assertEqual(messages[-1].get('ok'), False)
                    write.assert_not_called()
                    dispatch.assert_not_called()
                    if asynchronous:
                        capture.assert_not_called()

    def test_both_apply_paths_reuse_approved_zero_and_subtle_meshes(self):
        for asynchronous in [False, True]:
            for intensity in [0, 20]:
                with self.subTest(asynchronous=asynchronous, intensity=intensity), \
                     tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, APPDATA=folder):
                    source = wall()
                    approved = [source]
                    cap = CrochetStudioPageCapability()
                    cap._imported_parts = [source]
                    cap._surface_catalog = [{'id': 3}]
                    cap._plate_origin = {'digest': 'same', 'plate_index': 0}
                    cap._preview_jobs = PreviewJobs(lambda *a, **kw: approved,
                                                   lambda m, r: {'type': 'mesh_preview', 'request_id': r})
                    cap._preview_jobs.start(7, {'selected_surface_ids': [3], 'crochet_intensity': intensity}, approved, True)
                    wait_for_preview(cap._preview_jobs, 7)
                    messages = []
                    cap.post_message = messages.append
                    with patch('crochet_studio.plugin_main.capture_plate_snapshot', return_value={'snapshot': Path('backup.3mf')}), \
                         patch.object(cap, '_validate_plate_origin'), \
                         patch('crochet_studio.plugin_main.write_orca_3mf') as write, \
                         patch('crochet_studio.plugin_main.dispatch_files_to_plater', return_value=(True, 'ok')) as dispatch, \
                         patch('crochet_studio.plugin_main.build_studio_meshes') as recalculate:
                        cap.on_message({'type': 'apply_to_plate', 'async': asynchronous, 'operation_id': 8,
                                        'preview_request_id': 7, 'surface_ids': [3], 'crochet_intensity': intensity})
                        deadline = time.monotonic() + 3
                        while asynchronous and not any(m.get('action') == 'apply_to_plate' and 'ok' in m for m in messages):
                            self.assertLess(time.monotonic(), deadline)
                            time.sleep(.005)
                            cap.on_message({'type': 'operation_status', 'operation_id': 8})
                        self.assertTrue(messages[-1]['ok'])
                        self.assertIs(write.call_args.args[1], approved)
                        dispatch.assert_called_once()
                        recalculate.assert_not_called()


if __name__ == '__main__':
    unittest.main()
