"""Check the Orca paint contract, rather than only our own core-3MF reader."""

from sdk_test_support import install_test_sdk
install_test_sdk()
from pathlib import Path
import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from crochet_studio.exporters import write_orca_3mf
from crochet_studio.model_import import import_model
from crochet_studio.mesh_generator import MeshData


def painted_tetra():
    mesh=MeshData([[0,0,0],[4,0,0],[0,4,0],[0,0,4]],
                  [[0,2,1],[0,1,3],[0,3,2],[1,2,3]],'Material test')
    mesh.triangle_slots=np.array([16,3,2,1],dtype=np.int32)
    mesh.slot_colors={16:'#000000',3:'#000000',2:'#FFBA6F',1:'#FFBA6F'}
    return mesh


class TestNativeColorExport(unittest.TestCase):
    def test_every_face_keeps_its_native_paint_slot_and_core_rgb(self):
        mesh=painted_tetra()
        with tempfile.TemporaryDirectory() as folder:
            path=write_orca_3mf(Path(folder)/'colors.3mf',[mesh])
            with zipfile.ZipFile(path) as z:
                root=ET.fromstring(z.read('3D/3dmodel.model'))
                local=lambda tag:tag.rsplit('}',1)[-1]
                triangles=[el for el in root.iter() if local(el.tag)=='triangle']
                colors=[el.get('displaycolor')[:7] for el in root.iter() if local(el.tag)=='base']
                # Native TriangleSelector leaf codes, including the extended slots.
                self.assertEqual([el.get('paint_color') for el in triangles],['DC','0C','8','4'])
                self.assertEqual([colors[int(el.get('p1'))] for el in triangles],['#000000','#000000','#FFBA6F','#FFBA6F'])
                self.assertIn('Metadata/model_settings.config',z.namelist())
                self.assertNotIn('Metadata/project_settings.config',z.namelist(),'Do not replace the active project presets')
                self.assertNotIn(b'BambuStudio:3mfVersion',z.read('3D/3dmodel.model'))

    def test_sparse_slots_and_duplicate_rgb_are_not_renumbered_or_merged(self):
        mesh=painted_tetra()
        with tempfile.TemporaryDirectory() as folder:
            path=write_orca_3mf(Path(folder)/'colors.3mf',[mesh])
            imported=import_model(path.read_bytes(),'colors.3mf')
            self.assertEqual(len(imported),1)
            np.testing.assert_array_equal(imported[0].triangle_slots,mesh.triangle_slots)
            self.assertEqual(imported[0].slot_colors,mesh.slot_colors)
            np.testing.assert_array_equal(imported[0].faces,mesh.faces)
            np.testing.assert_array_equal(imported[0].vertices,mesh.vertices)

    def test_conflicting_core_and_native_project_palette_is_rejected(self):
        mesh=painted_tetra()
        with tempfile.TemporaryDirectory() as folder:
            path=write_orca_3mf(Path(folder)/'colors.3mf',[mesh]);stream=io.BytesIO()
            with zipfile.ZipFile(path) as source,zipfile.ZipFile(stream,'w') as dest:
                for name in source.namelist():dest.writestr(name,source.read(name))
                # Slot 16 must be black; contradictory project data must not repaint it.
                dest.writestr('Metadata/project_settings.config',json.dumps({'filament_colour':['#FFFFFF']*16}))
            with self.assertRaisesRegex(ValueError,'conflitantes'):
                import_model(stream.getvalue(),'conflict.3mf')

    def test_invalid_missing_or_conflicting_filament_colors_are_not_substituted(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'invalid.3mf'
            mesh=painted_tetra();del mesh.slot_colors[16]
            with self.assertRaisesRegex(ValueError,'ausente'):write_orca_3mf(path,[mesh])
            mesh=painted_tetra();mesh.triangle_slots[0]=17
            with self.assertRaisesRegex(ValueError,'1–16'):write_orca_3mf(path,[mesh])
            mesh=painted_tetra();other=painted_tetra();other.slot_colors[16]='#FF0000'
            with self.assertRaisesRegex(ValueError,'conflitantes'):write_orca_3mf(path,[mesh,other])
            self.assertFalse(path.exists())
