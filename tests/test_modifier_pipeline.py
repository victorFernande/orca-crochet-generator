"""Regressões de importação real, materiais, geometria e mensagens do host."""
from __future__ import annotations

from sdk_test_support import install_test_sdk
install_test_sdk()
import base64
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
for candidate in (Path(os.environ.get('APPDATA',''))/'OrcaSlicer/python/packages/cp312',):
    if candidate.is_dir():
        sys.path.insert(0,str(candidate))
import numpy as np
from crochet_studio.mesh_generator import MeshData, generate_crochet_vase
from crochet_studio.model_import import import_model
from crochet_studio.studio_engine import build_studio_meshes, mesh_preview
from crochet_studio.exporters import write_binary_stl, write_orca_3mf
from crochet_studio.schema import normalize_params
from crochet_studio.plugin_main import CrochetStudioPageCapability, CrochetStudioDockCapability, orca
from crochet_studio.color_masking import compute_vertex_mask


class TestModifierPipeline(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)

    def tetra(self, name='Tetra'):
        return MeshData(np.array([[0,0,0],[10,0,0],[0,10,0],[0,0,10]]),
                        np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]]),name)

    def archive(self, xml, extra=None):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            z.writestr('3D/3dmodel.model',xml)
            for k,v in (extra or {}).items(): z.writestr(k,v)
        return out.getvalue()

    def test_binary_and_ascii_stl(self):
        source=self.tetra()
        path=write_binary_stl(self.path/'solid_header.stl',source)
        imported=import_model(path.read_bytes(),'test.stl')[0]
        self.assertEqual(imported.face_count,4)
        self.assertEqual(imported.vertex_count,4)
        ascii_stl=b'solid x\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid x'
        self.assertEqual(import_model(ascii_stl,'x.stl')[0].face_count,1)
        with self.assertRaises(ValueError): import_model(path.read_bytes()[:-1],'bad.stl')

    def test_component_instances_transforms_units_and_mirror(self):
        xml='''<model unit="inch"><resources>
        <object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices><triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>
        <object id="2"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 2 0 0"/></components></object>
        </resources><build><item objectid="2" transform="-1 0 0 0 1 0 0 0 1 0 0 0"/></build></model>'''
        m=import_model(self.archive(xml),'units.3mf')[0]
        np.testing.assert_allclose(m.vertices[:,0],[-50.8,-76.2,-50.8],atol=1e-4)
        np.testing.assert_array_equal(m.faces,[[0,2,1]])

    def test_external_component_and_cycle_rejected(self):
        main='<model xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"><resources><object id="2"><components><component objectid="1" p:path="/3D/Objects/a.model"/></components></object></resources><build><item objectid="2"/></build></model>'
        child='<model><resources><object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices><triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources></model>'
        self.assertEqual(len(import_model(self.archive(main,{'3D/Objects/a.model':child}),'x.3mf')),1)
        loop='<model><resources><object id="1"><components><component objectid="1"/></components></object></resources><build><item objectid="1"/></build></model>'
        with self.assertRaises(ValueError): import_model(self.archive(loop),'cycle.3mf')

    def test_component_inherits_slicer_material_color_and_part_name(self):
        xml='''<model xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"><resources>
        <object id="2"><components><component p:path="/3D/Objects/eye.model" objectid="1"/></components></object>
        </resources><build><item objectid="2"/></build></model>'''
        child='''<model><resources><object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/>
        <vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices>
        <triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources></model>'''
        settings='''<config><object id="2"><metadata key="name" value="Eye.stl"/>
        <metadata key="extruder" value="2"/><part id="1"><metadata key="name" value="Left eye"/></part></object></config>'''
        extras={'3D/Objects/eye.model':child,'Metadata/model_settings.config':settings,
                'Metadata/project_settings.config':'{"filament_colour":["#B5865B","#000000"]}'}
        part=import_model(self.archive(xml,extras),'split.3mf')[0]
        self.assertEqual(part.name,'Left eye')
        np.testing.assert_array_equal(part.triangle_slots,[2])
        self.assertEqual(part.slot_colors,{2:'#000000'})

    def test_triangle_limit_counts_all_component_instances(self):
        xml='''<model><resources><object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/>
        <vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices>
        <triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources>
        <build><item objectid="1"/><item objectid="1"/></build></model>'''
        with patch('crochet_studio.model_import.MAX_IMPORT_FACES',1):
            with self.assertRaisesRegex(ValueError,'triângulos'):
                import_model(self.archive(xml),'instances.3mf')

    def test_material_roundtrip_and_untouched_unselected_part(self):
        a,b=self.tetra('A'),self.tetra('B')
        a.slot_colors={1:'#EA1234'}
        b.vertices[:,0]+=30
        b.triangle_slots[:]=2;b.slot_colors={2:'#1234EA'}
        file=write_orca_3mf(self.path/'in.3mf',[a,b],plate_name='A & <B>')
        imported=import_model(file.read_bytes(),'in.3mf')
        self.assertEqual(imported[0].slot_colors,{1:'#EA1234'})
        self.assertEqual(imported[1].slot_colors,{2:'#1234EA'})
        p=normalize_params({'studio_mode':'modifier','active_color_slots':[1],'feathering_radius_mm':0})
        result=build_studio_meshes(p,imported)
        np.testing.assert_array_equal(result[1].vertices,imported[1].vertices)
        self.assertGreater(result[0].face_count, imported[0].face_count)
        self.assertFalse(np.array_equal(result[0].vertices[:4],imported[0].vertices))
        out=write_orca_3mf(self.path/'out.3mf',result)
        again=import_model(out.read_bytes(),'out.3mf')
        self.assertEqual(again[1].slot_colors,{2:'#1234EA'})
        self.assertEqual(mesh_preview(result)['triangles'],sum(m.face_count for m in result))

    def test_material_boundary_protects_inactive_faces(self):
        v=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],dtype=np.float32)
        f=np.array([[0,1,2],[0,2,3]])
        mask=compute_vertex_mask(v,f,np.array([1,2]),{1},feather_radius=0)
        np.testing.assert_array_equal(mask[[0,2,3]],0)
        self.assertEqual(mask[1],1)

    def test_host_import_preview_export_uses_input_not_a_vase(self):
        source=self.tetra()
        file=write_binary_stl(self.path/'source.stl',source)
        cap=CrochetStudioPageCapability();messages=[];cap.post_message=messages.append
        cap.on_message({'type':'import_model','filename':'source.stl','data':base64.b64encode(file.read_bytes()).decode()})
        self.assertEqual(messages[-1]['type'],'model_imported')
        params={'studio_mode':'modifier','name':'ImportedTetra','feathering_radius_mm':0}
        cap.on_message({'type':'preview','params':params,'request_id':42})
        self.assertEqual(messages[-1]['request_id'],42)
        self.assertLess(messages[-1]['bounds'][1][2],20)
        with patch('crochet_studio.plugin_main._orca_user_config_root',return_value=self.path):
            cap.on_message({'type':'export_file','format':'stl','params':params})
        self.assertTrue(messages[-1]['ok'])
        self.assertTrue(Path(messages[-1]['path']).is_file())

    def test_invalid_inputs_and_modifier_without_model(self):
        for data,filename in [(b'bad','x.stl'),(b'bad','x.3mf'),(b'bad','x.obj')]:
            with self.assertRaises((ValueError,zipfile.BadZipFile)): import_model(data,filename)
        with self.assertRaises(ValueError): build_studio_meshes({'studio_mode':'modifier'})
        with self.assertRaises(ValueError): MeshData([[float('nan'),0,0]],[[0,0,0]])
        p=normalize_params({'height_mm':None,'wall_thickness_mm':'bad','stitch_density_u':float('inf'),'has_saucer_tray':'false'})
        self.assertEqual(p['height_mm'],120)
        self.assertFalse(p['has_saucer_tray'])

    def test_generator_dimensions_drain_and_no_degenerate_triangles(self):
        p=normalize_params({'height_mm':60,'diameter_bottom_mm':50,'diameter_top_mm':80,'has_drainage_holes':True})
        mesh=generate_crochet_vase(p)
        vs=mesh.vertices[mesh.faces]
        area=np.linalg.norm(np.cross(vs[:,1]-vs[:,0],vs[:,2]-vs[:,0]),axis=1)
        self.assertTrue(np.all(area>1e-7))
        edge=np.concatenate([mesh.faces[:,[0,1]],mesh.faces[:,[1,2]],mesh.faces[:,[2,0]]])
        unique,counts=np.unique(np.sort(edge,axis=1),axis=0,return_counts=True)
        self.assertTrue(np.all(counts==2))
        z0=np.all(np.abs(vs[:,:,2])<1e-5,axis=1)
        # Every bottom triangle belongs to an annulus, with no central fan.
        self.assertTrue(np.all(np.linalg.norm(vs[z0,:,:2],axis=2)>=2.99))
        self.assertAlmostEqual(float(np.linalg.norm(mesh.vertices[mesh.vertices[:,2]==60,:2],axis=1).max()),40,places=3)

    def test_dock_callbacks_receive_and_post_real_controller_messages(self):
        class Panel:
            def __init__(self): self.messages=[]
            def post(self,message): self.messages.append(message)
            def is_open(self): return True
            def show(self): pass
        panel=Panel(); callbacks={}
        def create(html, **kwargs):
            self.assertIn('data-mode="dock"',html)
            callbacks.update(kwargs)
            # The ready event can arrive while create_dock_panel is returning.
            kwargs['on_message']({'type':'ready'})
            return panel
        with patch.object(orca.host.ui,'create_dock_panel',create,create=True), patch('crochet_studio.plugin_main._orca_user_config_root',return_value=self.path):
            dock=CrochetStudioDockCapability()
            self.assertIs(dock.execute(),panel)
            self.assertEqual(panel.messages[0]['type'],'init_state')
            callbacks['on_message']({'type':'preview','params':{'studio_mode':'generator','height_mm':75},'request_id':9})
            self.assertEqual(panel.messages[-1]['type'],'mesh_preview')
            self.assertEqual(panel.messages[-1]['request_id'],9)
            self.assertIs(dock.execute(),panel)
            callbacks['on_close']()
            self.assertIsNone(dock._panel)

    def test_whole_3mf_paint_and_bad_indices_are_rejected(self):
        triangle='<triangle v1="0" v2="1" v3="2" paint_color="123"/>'
        body='<model><resources><object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/><vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices><triangles>'+triangle+'</triangles></mesh></object></resources><build><item objectid="1"/></build></model>'
        with self.assertRaisesRegex(ValueError,'pintura'): import_model(self.archive(body),'paint.3mf')
        with self.assertRaises(ValueError): import_model(self.archive(body.replace(triangle,'<triangle v1="0" v2="1" v3="99"/>')),'bad.3mf')

    def test_sample_bear_amigurumi_organic_and_part_disabling(self):
        from mesh_fixtures import build_sample_bear_meshes
        bear=build_sample_bear_meshes()
        self.assertEqual(len(bear),12)
        p=normalize_params({'studio_mode':'modifier','stitch_type':'amigurumi','mapping_mode':'organic',
                            'active_color_slots':[1],'disabled_part_indices':[1],'feathering_radius_mm':0})
        out=build_studio_meshes(p,bear)
        self.assertEqual(len(out),12)
        # Body (part 0, slot 1) is knitted; Head (part 1, disabled) and Eyes/Snout (slots 2/3) stay untouched.
        self.assertGreater(out[0].face_count,bear[0].face_count)
        self.assertTrue(np.allclose(out[1].vertices,bear[1].vertices))
        self.assertTrue(np.allclose(out[8].vertices,bear[8].vertices))
        self.assertTrue(np.allclose(out[9].vertices,bear[9].vertices))

    def test_send_to_plater_uses_3mf_for_multipart_and_stl_for_single_part(self):
        from mesh_fixtures import build_sample_bear_meshes
        cap=CrochetStudioPageCapability(); messages=[]
        cap.post_message=messages.append
        with patch('crochet_studio.plugin_main._orca_user_config_root',return_value=self.path), \
             patch('crochet_studio.plugin_main.dispatch_files_to_plater',return_value=(True,'ok')) as disp:
            cap.on_message({'type':'ready'})
            self.assertNotIn('model_info', messages[0])
            cap._imported_parts=build_sample_bear_meshes()
            preview_orig=build_studio_meshes({'studio_mode':'modifier'},cap._imported_parts,apply_crochet=False)
            self.assertEqual(preview_orig[0].face_count,cap._imported_parts[0].face_count)
            cap.on_message({'type':'send_to_plater','params':{'studio_mode':'modifier','name':'UrsoTeste','auto_configure_slicer':False}})
            sent_multi=disp.call_args[0][0][0]
            self.assertTrue(str(sent_multi).endswith('.3mf'))
            cap.on_message({'type':'send_to_plater','params':{'studio_mode':'generator','name':'VasoSimples','auto_configure_slicer':False}})
            sent_single=disp.call_args[0][0][0]
            self.assertTrue(str(sent_single).endswith('.stl'))


if __name__=='__main__': unittest.main(verbosity=2)
