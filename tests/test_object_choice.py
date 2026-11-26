"""Choose one native build instance before reading meshes; retain all its parts."""

from sdk_test_support import install_test_sdk
install_test_sdk()
import io
import os
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import Mock, patch
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from crochet_studio.plate_import import list_plate_objects, read_plate_snapshot, resolve_plate_object, isolate_plate
from crochet_studio.plugin_main import CrochetStudioPageCapability
from crochet_studio.model_import import import_model


def archive(oid='11', duplicate=False, identity='101', offset=0):
    transform=f'1 0 0 0 1 0 0 0 1 {offset} 0 0'
    main=f'''<model xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"><resources>
    <object id="{oid}"><components><component objectid="1" p:path="/3D/Objects/chosen.model"/>
    <component objectid="2" p:path="/3D/Objects/chosen.model"/></components></object>
    <object id="22"><components><component objectid="1" p:path="/3D/Objects/neighbor.model"/></components></object>
    </resources><build><item objectid="{oid}" transform="{transform}"/>
    {f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 50 0 0"/>' if duplicate else ''}
    <item objectid="22"/></build></model>'''
    child='<model><resources>'
    for index,paint in [(1,'4'),(2,'8')]:
        child+=f'''<object id="{index}"><mesh><vertices><vertex x="0" y="0" z="{index}"/>
        <vertex x="1" y="0" z="{index}"/><vertex x="0" y="1" z="{index}"/></vertices>
        <triangles><triangle v1="0" v2="1" v3="2" paint_color="{paint}"/></triangles></mesh></object>'''
    child+='</resources></model>'
    def instance(object_id,index,ident):
        return f'''<model_instance><metadata key="object_id" value="{object_id}"/><metadata key="instance_id" value="{index}"/>
        <metadata key="identify_id" value="{ident}"/></model_instance>'''
    settings=f'''<config><object id="{oid}"><metadata key="name" value="Gato escolhido.stl"/></object>
    <object id="22"><metadata key="name" value="Vizinho inválido"/></object><plate><metadata key="plater_id" value="1"/>
    {instance(oid,0,identity)}{instance(oid,1,'102') if duplicate else ''}{instance('22',0,'103')}</plate></config>'''
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('3D/3dmodel.model',main);z.writestr('3D/Objects/chosen.model',child)
        z.writestr('3D/Objects/neighbor.model',b'NOT XML: never open this unselected object')
        z.writestr('Metadata/model_settings.config',settings)
        z.writestr('Metadata/project_settings.config','{"filament_colour":["#FFBA6F","#000000"]}')
    return out.getvalue()


class TestObjectChoice(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.root=Path(self.folder.name)
        self.env=patch.dict(os.environ,APPDATA=self.folder.name);self.env.start()
        self.path=self.root/'capture.3mf';self.path.write_bytes(archive())
        self.capture={'snapshot':self.path,'filename':'Project.3mf','plate_index':0}
        self.index=0
        self.host=types.SimpleNamespace(model=lambda:types.SimpleNamespace(current_plate_index=lambda:self.index))
        self.cap=CrochetStudioPageCapability();self.messages=[];self.cap.post_message=self.messages.append

    def tearDown(self):
        self.cap.on_unload();self.env.stop();self.folder.cleanup()

    def poll(self,op,kind):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            self.cap.on_message({'type':'operation_status','operation_id':op})
            if self.messages[-1]['type']==kind:return self.messages[-1]
            time.sleep(.005)
        self.fail(str(self.messages))

    def catalog(self):
        with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value=self.capture):
            self.cap.on_message({'type':'import_from_plate'})
        self.assertEqual(self.messages[-1]['type'],'plate_objects')
        return self.messages[-1]

    def choose(self,catalog,key='11:0',**extra):
        with patch('crochet_studio.plugin_main.orca.host',self.host):
            self.cap.on_message(dict(type='import_plate_object',catalog_id=catalog['catalog_id'],object_key=key,**extra))

    def test_catalog_reads_names_without_importing_or_segmenting_any_geometry(self):
        with patch('crochet_studio.plugin_main.read_plate_snapshot') as read, patch('crochet_studio.plugin_main.assign_surface_regions') as regions:
            msg=self.catalog();read.assert_not_called();regions.assert_not_called()
        self.assertIsNone(self.cap._imported_parts)
        self.assertEqual([e['name'] for e in msg['objects']],['Gato escolhido.stl','Vizinho inválido'])
        self.assertNotIn('identity',msg['objects'][0]);self.assertEqual(len(msg['objects']),2)

    def test_async_catalog_returns_choices_without_loading_meshes(self):
        with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value=self.capture), patch('crochet_studio.plugin_main.read_plate_snapshot') as read:
            self.cap.on_message({'type':'import_from_plate','async':True,'operation_id':9})
            msg=self.poll(9,'plate_objects');self.assertEqual(msg['operation_id'],9);read.assert_not_called()

    def test_chosen_logical_object_keeps_all_parts_and_colors_excludes_neighbor(self):
        original=self.path.read_bytes();catalog=self.catalog();self.choose(catalog)
        self.assertEqual(self.messages[-1]['type'],'model_imported')
        self.assertEqual(self.messages[-1]['selected_object']['key'],'11:0')
        self.assertEqual(len(self.cap._imported_parts),2)
        self.assertEqual([m.slot_colors for m in self.cap._imported_parts],[{1:'#FFBA6F'},{2:'#000000'}])
        self.assertEqual(sum(m.face_count for m in self.cap._imported_parts),2)
        with zipfile.ZipFile(io.BytesIO(isolate_plate(self.path.read_bytes(),0,object_key='11:0'))) as z:
            self.assertNotIn('3D/Objects/neighbor.model',z.namelist())
        self.assertEqual(self.path.read_bytes(),original,'Source copy was modified')

    def test_instances_of_same_root_are_separate_choices_with_correct_transform(self):
        self.path.write_bytes(archive(duplicate=True))
        self.assertEqual([e['key'] for e in list_plate_objects(self.capture)],['11:0','11:1','22:0'])
        meshes,_=read_plate_snapshot(self.capture,object_key='11:1')
        self.assertEqual(len(meshes),2)
        self.assertEqual(min(float(m.vertices[:,0].min()) for m in meshes),50.)
        with self.assertRaisesRegex(ValueError,'objeto escolhido mudou'):
            read_plate_snapshot(self.capture,object_key='11:2')

    def test_invalid_catalog_key_and_changed_active_plate_never_import_another_object(self):
        catalog=self.catalog()
        with patch('crochet_studio.plugin_main.read_plate_snapshot') as read:
            self.choose(dict(catalog,catalog_id='stale'))
            self.assertEqual(self.messages[-1]['message_key'],'error_object_changed')
            self.choose(catalog,key='all')
            self.assertEqual(self.messages[-1]['message_key'],'error_choose_object')
            self.index=1;self.choose(catalog)
            self.assertEqual(self.messages[-1]['message_key'],'error_object_changed');read.assert_not_called()
        self.assertIsNone(self.cap._imported_parts)

    def test_unselected_huge_dependency_does_not_count_toward_selected_budget(self):
        original=zipfile.ZipFile.getinfo
        def info(z,name):
            value=original(z,name)
            if name.endswith('neighbor.model'):value.file_size=300*1024*1024
            return value
        with patch.object(zipfile.ZipFile,'getinfo',info):
            meshes,_=read_plate_snapshot(self.capture,object_key='11:0')
        self.assertEqual(len(meshes),2)
        def oversized(z,name):
            value=original(z,name)
            if name.endswith('chosen.model'):value.file_size=300*1024*1024
            return value
        with patch.object(zipfile.ZipFile,'getinfo',oversized),self.assertRaisesRegex(ValueError,'grande demais'):
            read_plate_snapshot(self.capture,object_key='11:0')

    def test_apply_resolves_native_identity_after_ids_change_and_exports_only_approved_parts(self):
        self.choose(self.catalog());approved=self.cap._imported_parts
        self.cap._preview_jobs=Mock();self.cap._preview_jobs.completed_meshes.return_value=approved
        self.path.write_bytes(archive(oid='111'))
        self.assertEqual(resolve_plate_object(self.capture,self.cap._plate_origin),'111:0')
        with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value=self.capture), patch('crochet_studio.plugin_main.dispatch_files_to_plater',return_value=(True,'ok')) as dispatch, patch('crochet_studio.plugin_main.build_studio_meshes') as recalculate:
            self.cap.on_message({'type':'apply_to_plate','async':True,'operation_id':7,'surface_ids':[1],'preview_request_id':4})
            result=self.poll(7,'action_result');self.assertTrue(result['ok'],result)
            output=import_model(Path(result['path']).read_bytes(),'applied.3mf')
            self.assertEqual(len(output),2);self.assertEqual(sum(m.face_count for m in output),2)
            dispatch.assert_called_once();recalculate.assert_not_called()

    def test_apply_blocks_changed_or_removed_chosen_object_without_fallback(self):
        self.choose(self.catalog());origin=self.cap._plate_origin
        self.path.write_bytes(archive(identity='999'))
        with self.assertRaisesRegex(ValueError,'objeto escolhido mudou'):
            resolve_plate_object(self.capture,origin)
        self.path.write_bytes(archive(offset=20))
        with self.assertRaisesRegex(ValueError,'bandeja mudou'):
            self.cap._validate_plate_origin(self.capture,origin)

    def test_ambiguous_or_missing_native_identity_never_guesses_a_reassigned_key(self):
        self.path.write_bytes(archive(identity='0'))
        self.choose(self.catalog());origin=self.cap._plate_origin
        self.path.write_bytes(archive(oid='111',identity='0'))
        with self.assertRaisesRegex(ValueError,'objeto escolhido mudou'):
            resolve_plate_object(self.capture,origin)
        self.path.write_bytes(archive(duplicate=True,identity='102'))
        with self.assertRaisesRegex(ValueError,'objeto escolhido mudou'):
            resolve_plate_object(self.capture,dict(origin,object_identity='102'))
