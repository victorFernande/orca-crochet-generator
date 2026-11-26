"""Async preview cancellation, approved-mesh reuse, and offline localization."""

from sdk_test_support import install_test_sdk
install_test_sdk()
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import unittest
import numpy as np
from unittest.mock import patch

from crochet_studio.preview_jobs import PreviewJobs
from crochet_studio.i18n import TRANSLATIONS, LANGUAGE_METADATA, normalize_language, translate
from crochet_studio.plugin_main import CrochetStudioPageCapability
from test_simple_plate_workflow import cube
from crochet_studio.surface_selection import assign_surface_regions


def finish(jobs, request_id):
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        message=jobs.poll(request_id)
        if message['type']!='preview_progress':
            return message
        time.sleep(.005)
    raise AssertionError('Preview worker did not finish')


class TestPreviewAndLanguages(unittest.TestCase):
    def test_existing_crochet_copy_does_not_block_original_or_expand_refinement(self):
        from crochet_studio.studio_engine import build_studio_meshes
        from crochet_studio.model_import import MAX_IMPORT_FACES
        previous=cube();previous.faces=np.tile(previous.faces,(83334,1))
        previous.triangle_slots=np.ones(previous.face_count,dtype=np.int32)
        previous.surface_ids=np.ones(previous.face_count,dtype=np.uint32)
        original=cube();original.surface_ids=np.full(original.face_count,2,dtype=np.uint32)
        output=build_studio_meshes({'selected_surface_ids':[2]},[previous,original])
        self.assertEqual(MAX_IMPORT_FACES,2_000_000)
        self.assertIs(output[0],previous)
        self.assertEqual(sum(m.face_count for m in output),previous.face_count+original.face_count)
        self.assertGreater(float(np.linalg.norm(output[1].vertices-original.vertices,axis=1).max()),0)

    def test_ten_catalogs_have_all_keys_and_matching_placeholders(self):
        self.assertEqual([p['code'] for p in LANGUAGE_METADATA],['pt','en','es','it','fr','de','ja','ru','cs','zh'])
        for code,strings in TRANSLATIONS.items():
            self.assertEqual(set(strings),set(TRANSLATIONS['en']),code)
            for key,text in strings.items():
                self.assertTrue(text.strip(),(code,key))
                self.assertEqual(re.findall(r'\{\w+\}',text),re.findall(r'\{\w+\}',TRANSLATIONS['en'][key]),(code,key))
        self.assertEqual(normalize_language('pt_BR'),'pt')
        self.assertEqual(normalize_language('zh-CN'),'zh')
        self.assertEqual(normalize_language('unsupported'),'en')

    def test_language_persists_and_manual_choice_overrides_host(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,APPDATA=folder), \
             patch('crochet_studio.plugin_main.orca.host.plugin.storage',return_value=folder), \
             patch('crochet_studio.plugin_main.orca.host.app_language',return_value='de_DE',create=True):
            first=CrochetStudioPageCapability();first.post_message=lambda p:None
            self.assertEqual(first._get_language(),'de')
            first.on_message({'type':'set_language','language':'ja'})
            self.assertEqual(CrochetStudioPageCapability()._get_language(),'ja')

    def test_localized_controller_errors(self):
        cap=CrochetStudioPageCapability();cap._language='cs';messages=[];cap.post_message=messages.append
        cap.on_message({'type':'apply_to_plate','surface_ids':[]})
        self.assertFalse(messages[-1]['ok'])
        self.assertIn(messages[-1]['message'],TRANSLATIONS['cs'].values())

    def test_worker_returns_before_compute_and_cache_matches_request_and_selection(self):
        entered=threading.Event();release=threading.Event();params={'selected_surface_ids':[1]};result=[object()]
        def builder(params,meshes,apply_crochet,progress):
            progress('refining');entered.set();release.wait(3)
            self.assertEqual(params['selected_surface_ids'],[1])
            return result
        jobs=PreviewJobs(builder,lambda meshes,rid:{'type':'mesh_preview','request_id':rid})
        jobs.start(7,params,[],True);params['selected_surface_ids'].append(2)
        self.assertTrue(entered.wait(1));self.assertEqual(jobs.poll(7)['phase'],'refining')
        self.assertIsNone(jobs.completed_meshes(7,[1]));release.set()
        self.assertTrue(finish(jobs,7)['apply_crochet'])
        self.assertIs(jobs.completed_meshes(7,[1]),result)
        self.assertIsNone(jobs.completed_meshes(8,[1]))
        self.assertIsNone(jobs.completed_meshes(7,[2]))

    def test_cancelled_worker_cannot_publish_or_replace_new_result(self):
        entered=threading.Event();release=threading.Event()
        def builder(params,meshes,apply_crochet,progress):
            if params.get('old'):entered.set();release.wait(3)
            progress('texturing');return [params.get('old',False)]
        jobs=PreviewJobs(builder,lambda meshes,rid:{'type':'mesh_preview','request_id':rid})
        jobs.start(1,{'old':True},[],True);self.assertTrue(entered.wait(1));jobs.cancel()
        jobs.start(2,{'selected_surface_ids':[4]},[],True);release.set()
        self.assertEqual(finish(jobs,2)['request_id'],2)
        self.assertEqual(jobs.poll(1)['state'],'cancelled')
        self.assertEqual(jobs.completed_meshes(2,[4]),[False])

    def test_worker_errors_are_reported_and_original_preview_is_never_applicable(self):
        def fail(*args,**kwargs):raise ValueError('bad mesh')
        jobs=PreviewJobs(fail);jobs.start(1,{},[],True)
        self.assertFalse(finish(jobs,1)['ok'])
        jobs=PreviewJobs(lambda *a,**kw:[],lambda meshes,rid:{'type':'mesh_preview','request_id':rid})
        jobs.start(2,{'selected_surface_ids':[1]},[],False);finish(jobs,2)
        self.assertIsNone(jobs.completed_meshes(2,[1]))

    def test_apply_reuses_approved_mesh_and_never_recalculates(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,APPDATA=folder):
            cap=CrochetStudioPageCapability();mesh=cube();cap._surface_catalog=assign_surface_regions([mesh])
            cap._imported_parts=[mesh];cap._plate_origin={'digest':'same','plate_index':0}
            messages=[];cap.post_message=messages.append
            cap._preview_jobs=PreviewJobs(lambda *a,**kw:[mesh],lambda meshes,rid:{'type':'mesh_preview','request_id':rid})
            cap._preview_jobs.start(12,{'selected_surface_ids':[1]},[mesh],True);finish(cap._preview_jobs,12)
            with patch('crochet_studio.plugin_main.capture_plate_snapshot',return_value={'snapshot':Path('backup.3mf'),'plate_index':0}), \
                 patch('crochet_studio.plugin_main.read_plate_snapshot',return_value=([mesh],'same')), \
                 patch('crochet_studio.plugin_main.build_studio_meshes') as recalculate, \
                 patch('crochet_studio.plugin_main.dispatch_files_to_plater',return_value=(True,'ok')) as send:
                cap.on_message({'type':'apply_to_plate','surface_ids':[1],'preview_request_id':12})
                self.assertTrue(messages[-1]['ok']);send.assert_called_once();recalculate.assert_not_called()
                cap._preview_jobs.cancel();send.reset_mock()
                cap.on_message({'type':'apply_to_plate','surface_ids':[1],'preview_request_id':12})
                self.assertFalse(messages[-1]['ok']);send.assert_not_called();recalculate.assert_not_called()
                self.assertEqual(messages[-1]['message_key'],'error_preview_required')
