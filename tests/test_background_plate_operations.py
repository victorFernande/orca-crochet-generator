"""Main-thread SDK boundaries and nonblocking heavy plate operations."""

from sdk_test_support import install_test_sdk
install_test_sdk()
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from crochet_studio.background_jobs import BackgroundJobs
from crochet_studio.plugin_main import CrochetStudioPageCapability
from crochet_studio.surface_selection import assign_surface_regions
from test_simple_plate_workflow import cube


class TestBackgroundPlateOperations(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.environment=patch.dict(os.environ,APPDATA=self.folder.name);self.environment.start()
        self.main=threading.get_ident();self.messages=[]
        self.cap=CrochetStudioPageCapability()
        def post(message):
            self.assertEqual(threading.get_ident(),self.main,'SDK delivery escaped UI thread')
            self.messages.append(message)
        self.cap.post_message=post
        self.capture={'snapshot':Path(self.folder.name)/'copy.3mf','filename':'User.3mf','plate_index':0}

    def tearDown(self):
        self.cap.on_unload();self.environment.stop();self.folder.cleanup()

    def poll_until(self, operation_id, message_type):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            self.cap.on_message({'type':'operation_status','operation_id':operation_id})
            if self.messages[-1]['type']==message_type:return self.messages[-1]
            time.sleep(.005)
        self.fail('Operation did not finish')

    def test_import_handler_returns_while_parser_is_busy_and_sdk_stays_on_main(self):
        entered=threading.Event();release=threading.Event();mesh=cube()
        def capture(*args):
            self.assertEqual(threading.get_ident(),self.main)
            return self.capture
        def read(*args,**kwargs):
            self.assertNotEqual(threading.get_ident(),self.main)
            entered.set();release.wait(3)
            return [mesh],'same'
        try:
            with patch('crochet_studio.plugin_main.capture_plate_snapshot',side_effect=capture), \
                 patch('crochet_studio.plugin_main.read_plate_snapshot',side_effect=read), \
                 patch('crochet_studio.plugin_main.list_plate_objects',return_value=[{'key':'1:0','name':'User','number':1,'identity':'101'}]):
                start=time.monotonic();self.cap.on_message({'type':'import_from_plate','async':True,'operation_id':3})
                self.assertLess(time.monotonic()-start,.5)
                self.assertTrue(entered.wait(1));self.assertIsNone(self.cap._imported_parts)
                self.cap.on_message({'type':'ready'});self.assertEqual(self.messages[-1]['type'],'init_state')
                release.set();result=self.poll_until(3,'model_imported')
                self.assertEqual(result['filename'],'User.3mf');self.assertEqual(result['operation_id'],3)
                self.assertEqual(len(result['surface_items']),6)
                self.assertEqual(self.cap._plate_origin['digest'],'same')
        finally:release.set()

    def test_apply_prepares_in_worker_and_dispatches_approved_mesh_only_on_main(self):
        mesh=cube();self.cap._imported_parts=[mesh];self.cap._surface_catalog=assign_surface_regions([mesh])
        self.cap._plate_origin={'digest':'same','plate_index':0}
        self.cap._preview_jobs=Mock();self.cap._preview_jobs.completed_meshes.return_value=[mesh]
        entered=threading.Event();release=threading.Event()
        def write(path,meshes,**kwargs):
            self.assertNotEqual(threading.get_ident(),self.main)
            self.assertIs(meshes[0],mesh);entered.set();release.wait(3)
        def send(paths):
            self.assertEqual(threading.get_ident(),self.main)
            return True,'ok'
        try:
            with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value=self.capture), \
                 patch('crochet_studio.plugin_main.read_plate_snapshot',return_value=([mesh],'same')), \
                 patch('crochet_studio.plugin_main.write_orca_3mf',side_effect=write), \
                 patch('crochet_studio.plugin_main.build_studio_meshes') as recalculate, \
                 patch('crochet_studio.plugin_main.dispatch_files_to_plater',side_effect=send) as dispatch:
                self.cap.on_message({'type':'apply_to_plate','async':True,'operation_id':7,'preview_request_id':4,'surface_ids':[1]})
                self.assertTrue(entered.wait(1));dispatch.assert_not_called()
                self.cap.on_message({'type':'ready'});self.assertEqual(self.messages[-1]['type'],'init_state')
                release.set();result=self.poll_until(7,'action_result')
                self.assertTrue(result['ok']);dispatch.assert_called_once();recalculate.assert_not_called()
        finally:release.set()

    def test_changed_plate_is_rejected_before_export_or_dispatch(self):
        mesh=cube();self.cap._imported_parts=[mesh];self.cap._surface_catalog=assign_surface_regions([mesh])
        self.cap._plate_origin={'digest':'old','plate_index':0}
        self.cap._preview_jobs=Mock();self.cap._preview_jobs.completed_meshes.return_value=[mesh]
        with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value=self.capture), \
             patch('crochet_studio.plugin_main.read_plate_snapshot',return_value=([mesh],'changed')), \
             patch('crochet_studio.plugin_main.write_orca_3mf') as write, \
             patch('crochet_studio.plugin_main.dispatch_files_to_plater') as send:
            self.cap.on_message({'type':'apply_to_plate','async':True,'operation_id':8,'preview_request_id':4,'surface_ids':[1]})
            result=self.messages[-1] if self.messages[-1]['type']=='action_result' else self.poll_until(8,'action_result')
            self.assertFalse(result['ok']);self.assertEqual(result['message_key'],'error_plate_changed')
            write.assert_not_called();send.assert_not_called()

    def test_unload_invalidates_queued_result_and_busy_work_cannot_be_duplicated(self):
        jobs=BackgroundJobs();entered=threading.Event();release=threading.Event()
        def worker(check):entered.set();release.wait(3);check();return 'old'
        try:
            jobs.start('import_from_plate',1,worker);self.assertTrue(entered.wait(1))
            with self.assertRaises(ValueError):jobs.start('import_from_plate',2,lambda check:'duplicate')
            jobs.cancel();release.set()
            jobs.start('import_from_plate',2,lambda check:'new')
            deadline=time.monotonic()+5
            while time.monotonic()<deadline:
                result=jobs.poll(2)
                if result['type']=='operation_complete':break
                time.sleep(.005)
            self.assertEqual(result['result'],'new');self.assertEqual(jobs.poll(1)['state'],'cancelled')
        finally:release.set()
