"""Contracts for the requested plate/surface workflow; no real host mutations."""

from sdk_test_support import install_test_sdk
install_test_sdk()
import base64
import io
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import numpy as np
from crochet_studio.mesh_generator import MeshData
from crochet_studio.surface_selection import assign_surface_regions
from crochet_studio.studio_engine import build_studio_meshes, subdivide_mesh, mesh_preview
from crochet_studio.plate_import import isolate_plate, capture_active_plate, plate_geometry_digest
from crochet_studio.model_import import import_model, _whole_face_paint
from crochet_studio.plugin_main import CrochetStudioPageCapability
from crochet_studio.studio_ui import get_studio_html


def cube():
    return MeshData([[0,0,0],[4,0,0],[4,4,0],[0,4,0],[0,0,4],[4,0,4],[4,4,4],[0,4,4]],
                    [[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
                     [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]],'Cubo')


def two_plate_archive():
    model='''<model><resources><object id="1" name="Peça"><mesh><vertices>
    <vertex x="0" y="0" z="0"/><vertex x="4" y="0" z="0"/><vertex x="0" y="4" z="0"/>
    </vertices><triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources>
    <build><item objectid="1"/><item objectid="1" transform="1 0 0 0 1 0 0 0 1 50 0 0"/></build></model>'''
    settings='''<config><plate><metadata key="plater_id" value="1"/><model_instance><metadata key="object_id" value="1"/>
    <metadata key="instance_id" value="0"/></model_instance></plate><plate><metadata key="plater_id" value="2"/>
    <model_instance><metadata key="object_id" value="1"/><metadata key="instance_id" value="1"/></model_instance></plate></config>'''
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        z.writestr('3D/3dmodel.model',model)
        z.writestr('Metadata/model_settings.config',settings)
    return out.getvalue()


class TestSimplePlateWorkflow(unittest.TestCase):
    def test_cube_has_six_pickable_surfaces_not_twelve_triangles(self):
        mesh=cube();catalog=assign_surface_regions([mesh])
        self.assertEqual(len(catalog),6)
        self.assertTrue(all(s['faces']==2 for s in catalog))
        self.assertEqual(len(set(mesh.surface_ids.tolist())),6)

    def test_unselected_surfaces_are_fixed_after_refinement(self):
        mesh=cube();assign_surface_regions([mesh]);sid=int(mesh.surface_ids[4])
        refined=subdivide_mesh(mesh,.24,max_faces=1_000_000)
        out=build_studio_meshes({'selected_surface_ids':[sid],'feathering_radius_mm':0},[mesh])[0]
        np.testing.assert_array_equal(out.faces,refined.faces)
        np.testing.assert_array_equal(out.surface_ids,refined.surface_ids)
        protected=np.unique(refined.faces[refined.surface_ids!=sid])
        np.testing.assert_array_equal(out.vertices[protected],refined.vertices[protected])
        self.assertGreater(float(np.linalg.norm(out.vertices-refined.vertices,axis=1).max()),.1)

    def test_empty_selection_preserves_the_original(self):
        mesh=cube();assign_surface_regions([mesh])
        out=build_studio_meshes({'selected_surface_ids':[]},[mesh])
        self.assertIs(out[0],mesh)

    def test_surface_ids_survive_large_preview_buffers(self):
        mesh=cube();assign_surface_regions([mesh])
        mesh.faces=np.tile(mesh.faces,(8334,1));mesh.triangle_slots=np.tile(mesh.triangle_slots,8334)
        mesh.surface_ids=np.tile(mesh.surface_ids,8334)
        preview=mesh_preview([mesh])['meshes'][0]
        ids=np.frombuffer(base64.b64decode(preview['surface_ids']),dtype='<u4')
        np.testing.assert_array_equal(ids,mesh.surface_ids)

    def test_active_plate_keeps_only_its_instance_and_transform(self):
        original=two_plate_archive()
        meshes=import_model(isolate_plate(original,1),'bandeja.3mf')
        self.assertEqual(len(meshes),1)
        self.assertEqual(float(meshes[0].vertices[:,0].min()),50.)
        self.assertEqual(len(import_model(original,'original.3mf')),2)
        with self.assertRaisesRegex(ValueError,'bandeja ativa'):
            isolate_plate(original,3)

    def test_native_capture_creates_a_copy_and_preserves_source(self):
        original=two_plate_archive();calls=[]
        with tempfile.TemporaryDirectory() as folder:
            class Plater:
                def export_3mf_copy(self,path):calls.append(path);Path(path).write_bytes(original)
                def project_path(self):return 'C:/modelos/Meu modelo.3mf'
            host=types.SimpleNamespace(plater=lambda:Plater(),model=lambda:types.SimpleNamespace(current_plate_index=lambda:1))
            meshes,name,snapshot,digest,index=capture_active_plate(host,Path(folder))
            self.assertEqual(snapshot.read_bytes(),original)
            self.assertEqual(name,'Meu modelo.3mf');self.assertEqual(index,1)
            self.assertEqual(digest,plate_geometry_digest(meshes));self.assertEqual(len(calls),1)

    def test_changed_plate_blocks_apply_without_sending_or_changing_settings(self):
        cap=CrochetStudioPageCapability();mesh=cube();cap._surface_catalog=assign_surface_regions([mesh])
        cap._imported_parts=[mesh];cap._plate_origin={'digest':'old','plate_index':0}
        messages=[];cap.post_message=messages.append
        with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value={'snapshot':Path('backup.3mf'),'plate_index':0}), \
             patch('crochet_studio.plugin_main.read_plate_snapshot',return_value=([mesh],'changed')), \
             patch('crochet_studio.plugin_main.dispatch_files_to_plater') as send, \
             patch('crochet_studio.plugin_main._apply_slicer_mechanical_presets_async') as settings:
            cap.on_message({'type':'apply_to_plate','surface_ids':[1]})
        self.assertFalse(messages[-1]['ok']);self.assertEqual(messages[-1]['message_key'],'error_plate_changed')
        send.assert_not_called();settings.assert_not_called()

    def test_ui_has_only_import_surface_preview_apply_and_language(self):
        for mode in ['page','dock']:
            html=get_studio_html(mode)
            self.assertEqual(html.count('<button '),3)
            self.assertEqual(html.count('<select '),3)
            self.assertIn('<progress ',html)
            self.assertEqual(html.count('type="range"'),1)
            self.assertIn('for="crochet-intensity"',html)
            for obsolete in ['type="file"','btn-export','btn-random','seg-mode','preset-select','chip-wireframe']:
                self.assertNotIn(obsolete,html)

    def test_orca_whole_triangle_paint_codes_are_decoded(self):
        for code,slot in [('0',None),('4',1),('8',2),('0C',3),('DC',16)]:
            self.assertEqual(_whole_face_paint({'paint_color':code}),slot)
        for code in ['C','EC','841','xyz']:
            with self.assertRaises(ValueError):_whole_face_paint({'paint_color':code})

    def test_native_painted_faces_keep_materials_and_geometry(self):
        model='''<model><resources><object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/>
        <vertex x="4" y="0" z="0"/><vertex x="4" y="4" z="0"/><vertex x="0" y="4" z="0"/></vertices>
        <triangles><triangle v1="0" v2="1" v3="2" paint_color="8"/>
        <triangle v1="0" v2="2" v3="3" paint_color="4"/></triangles></mesh></object></resources><build><item objectid="1"/></build></model>'''
        def archive(palette):
            stream=io.BytesIO()
            with zipfile.ZipFile(stream,'w') as z:
                z.writestr('3D/3dmodel.model',model)
                if palette:z.writestr('Metadata/project_settings.config','{"filament_colour":["#FFCF9C","#000000"]}')
            return stream.getvalue()
        mesh=import_model(archive(True),'gato.3mf')[0]
        np.testing.assert_array_equal(mesh.triangle_slots,[2,1])
        np.testing.assert_array_equal(mesh.faces,[[0,1,2],[0,2,3]])
        self.assertEqual(mesh.slot_colors,{2:'#000000',1:'#FFCF9C'})
        self.assertEqual(len(assign_surface_regions([mesh])),2)
        with self.assertRaisesRegex(ValueError,'paleta'):import_model(archive(False),'no-palette.3mf')


if __name__=='__main__':unittest.main()
