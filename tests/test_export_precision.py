"""Approved geometry must survive preview transfer and file serialization."""
from sdk_test_support import install_test_sdk
install_test_sdk()
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from crochet_studio.mesh_generator import MeshData
from crochet_studio.exporters import write_orca_3mf, write_binary_stl
from crochet_studio.model_import import import_3mf, import_stl
from crochet_studio.studio_engine import mesh_preview


def tetra(vertices, name):
    mesh = MeshData(vertices, [[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]], name)
    mesh.triangle_slots = np.array([3, 16, 3, 16], dtype=np.int32)
    mesh.slot_colors = {3: '#123456', 16: '#123456'}
    return mesh


class TestExportPrecision(unittest.TestCase):
    def test_3mf_preserves_float32_vertices_faces_parts_and_sparse_paint(self):
        tiny = tetra([[.123456789, -12.3456789, .00001234],
                      [.1234789, -12.3456789, .00001234],
                      [.123456789, -12.345656, .00001234],
                      [.123456789, -12.3456789, .00003567]], 'tiny')
        translated = tetra([[12345.678, -9876.543, 32.123456],
                            [12346.789, -9876.543, 32.123456],
                            [12345.678, -9875.432, 32.123456],
                            [12345.678, -9876.543, 33.234567]], 'translated')
        sources = [tiny, translated]
        before = [m.vertices.copy() for m in sources]
        with tempfile.TemporaryDirectory() as folder:
            path = write_orca_3mf(Path(folder) / 'exact.3mf', sources)
            restored = import_3mf(path.read_bytes())
            with zipfile.ZipFile(path) as archive:
                self.assertNotIn('Metadata/project_settings.config', archive.namelist())
        self.assertEqual(len(restored), 2)
        for original, result, untouched in zip(sources, restored, before):
            np.testing.assert_array_equal(result.vertices, original.vertices)
            np.testing.assert_array_equal(result.faces, original.faces)
            np.testing.assert_array_equal(result.triangle_slots, original.triangle_slots)
            self.assertEqual(result.slot_colors, original.slot_colors)
            np.testing.assert_array_equal(original.vertices, untouched)
            tri = result.vertices[result.faces]
            self.assertTrue(np.all(np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1) > 0))

    def test_small_preview_preserves_coordinates_exactly(self):
        source = tetra([[.123456789, -.123456789, 0], [1.00001234, 0, 0],
                        [0, 1.00002345, 0], [0, 0, 1.00003456]], 'preview')
        part = mesh_preview([source])['meshes'][0]
        np.testing.assert_array_equal(np.asarray(part['vertices'], dtype=np.float32), source.vertices)
        np.testing.assert_array_equal(part['faces'], source.faces)

    def test_binary_stl_coordinates_already_roundtrip_exactly(self):
        source = tetra([[.123456789, -.123456789, 0], [1.00001234, 0, 0],
                        [0, 1.00002345, 0], [0, 0, 1.00003456]], 'stl')
        with tempfile.TemporaryDirectory() as folder:
            path = write_binary_stl(Path(folder) / 'exact.stl', [source])
            restored = import_stl(path.read_bytes(), 'stl')[0]
        # STL uses triangle coordinates rather than shared vertex IDs.
        np.testing.assert_array_equal(restored.vertices[restored.faces], source.vertices[source.faces])


if __name__ == '__main__':
    unittest.main()
