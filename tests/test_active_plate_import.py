"""Manual capture and strict isolation of the chosen active editing plate."""

from sdk_test_support import install_test_sdk
install_test_sdk()
import io
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from crochet_studio.plate_import import isolate_plate, read_plate_snapshot, capture_plate_snapshot
from crochet_studio.model_import import import_model
from crochet_studio.plugin_main import CrochetStudioPageCapability
from test_simple_plate_workflow import two_plate_archive


def remote_plate_archive(namespace=False):
    main='''<model xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"><resources>
    <object id="11"><components><component objectid="1" p:path="/3D/Objects/inactive.model"/></components></object>
    <object id="22"><components><component objectid="1" p:path="/3D/Objects/active.model"/></components></object>
    </resources><build><item objectid="11"/><item objectid="22" transform="1 0 0 0 1 0 0 0 1 50 0 0"/></build></model>'''
    child='''<model><resources><object id="1"><mesh><vertices><vertex x="0" y="0" z="0"/>
    <vertex x="1" y="0" z="0"/><vertex x="0" y="1" z="0"/></vertices>
    <triangles><triangle v1="0" v2="1" v3="2"/></triangles></mesh></object></resources></model>'''
    settings='''<config><plate><metadata key="plater_id" value="1"/><model_instance>
    <metadata key="object_id" value="11"/><metadata key="instance_id" value="0"/></model_instance></plate>
    <plate><metadata key="plater_id" value="2"/><model_instance><metadata key="object_id" value="22"/>
    <metadata key="instance_id" value="0"/></model_instance></plate></config>'''
    if namespace:settings=settings.replace('<config>','<config xmlns="urn:plate-metadata">')
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        z.writestr('3D/3dmodel.model',main);z.writestr('3D/Objects/active.model',child)
        z.writestr('3D/Objects/inactive.model',b'Not XML: this other plate must never be parsed')
        z.writestr('Metadata/model_settings.config',settings)
    return out.getvalue()


class TestActivePlateImport(unittest.TestCase):
    def test_only_active_dependencies_are_read_even_with_namespaced_metadata(self):
        for namespace in [False,True]:
            with self.subTest(namespace=namespace):
                result=isolate_plate(remote_plate_archive(namespace),1,require_plate_mapping=True)
                with zipfile.ZipFile(io.BytesIO(result)) as z:
                    self.assertNotIn('3D/Objects/inactive.model',z.namelist())
                meshes=import_model(result,'active.3mf')
                self.assertEqual(len(meshes),1);self.assertEqual(meshes[0].face_count,1)
                self.assertEqual(float(meshes[0].vertices[:,0].min()),50.)

    def test_native_capture_without_plate_mapping_never_imports_the_whole_project(self):
        source=two_plate_archive();out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(source)) as z,zipfile.ZipFile(out,'w') as target:
            target.writestr('3D/3dmodel.model',z.read('3D/3dmodel.model'))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'unmapped.3mf';path.write_bytes(out.getvalue())
            with self.assertRaisesRegex(ValueError,'identificar a bandeja ativa'):
                read_plate_snapshot({'snapshot':path,'filename':'unmapped.3mf','plate_index':0})

    def test_empty_active_plate_does_not_fall_back_to_another_plate(self):
        source=two_plate_archive();out=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(source)) as z,zipfile.ZipFile(out,'w') as target:
            target.writestr('3D/3dmodel.model',z.read('3D/3dmodel.model'))
            target.writestr('Metadata/model_settings.config','''<config><plate><metadata key="plater_id" value="1"/></plate>
            <plate><metadata key="plater_id" value="2"/><model_instance><metadata key="object_id" value="1"/>
            <metadata key="instance_id" value="1"/></model_instance></plate></config>''')
        with self.assertRaisesRegex(ValueError,'vazia'):
            isolate_plate(out.getvalue(),0,require_plate_mapping=True)

    def test_snapshot_rejects_a_plate_change_during_native_export(self):
        state={'index':0}
        class Plater:
            def export_3mf_copy(self,path):Path(path).write_bytes(two_plate_archive());state['index']=1
        host=types.SimpleNamespace(plater=lambda:Plater(),model=lambda:types.SimpleNamespace(current_plate_index=lambda:state['index']))
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError,'bandeja mudou'):
                capture_plate_snapshot(host,Path(folder))

    def test_ready_does_not_capture_and_explicit_import_reads_the_current_plate(self):
        state={'index':0};captures=[]
        class Plater:
            def export_3mf_copy(self,path):captures.append(path);Path(path).write_bytes(two_plate_archive())
            def project_path(self):return 'Project.3mf'
        host=types.SimpleNamespace(plugin=types.SimpleNamespace(),plater=lambda:Plater(),model=lambda:types.SimpleNamespace(current_plate_index=lambda:state['index']))
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,APPDATA=folder),patch('crochet_studio.plugin_main.orca.host',host):
            cap=CrochetStudioPageCapability();messages=[];cap.post_message=messages.append
            cap.on_message({'type':'ready'});self.assertEqual(messages[-1]['type'],'init_state')
            self.assertEqual(captures,[]);self.assertIsNone(cap._imported_parts)
            state['index']=1
            cap.on_message({'type':'import_from_plate','plate_index':0})
            self.assertEqual(len(captures),1);self.assertEqual(messages[-1]['type'],'model_imported')
            self.assertEqual(messages[-1]['plate_index'],1)
            self.assertEqual(len(cap._imported_parts),1)
            self.assertEqual(float(cap._imported_parts[0].vertices[:,0].min()),50.)
