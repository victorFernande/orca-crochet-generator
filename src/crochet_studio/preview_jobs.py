"""Pure geometry workers; the main host thread polls and posts UI messages."""
from __future__ import annotations

import threading
from copy import deepcopy
from .studio_engine import build_studio_meshes, mesh_preview
from .background_jobs import GEOMETRY_LOCK
from .schema import normalize_params


class PreviewCancelled(Exception):
    pass


class PreviewJobs:
    def __init__(self, builder=None, packer=None):
        self._builder = builder or build_studio_meshes
        self._packer = packer or mesh_preview
        self._lock = threading.Lock()
        self._compute_lock = GEOMETRY_LOCK
        self._generation = 0
        self._job = None

    def cancel(self):
        with self._lock:
            self._generation += 1
            self._job = None

    def start(self, request_id, params, meshes, apply_crochet):
        params, meshes = deepcopy(params), list(meshes) if meshes is not None else None
        params['crochet_intensity'] = normalize_params(params)['crochet_intensity']
        with self._lock:
            self._generation += 1
            generation = self._generation
            job = {'request_id':request_id,'phase':'preparing','state':'running',
                   'params':dict(params),'apply_crochet':bool(apply_crochet),'payload':None,'meshes':None}
            self._job = job

        def progress(phase):
            with self._lock:
                if generation != self._generation:
                    raise PreviewCancelled()
                job['phase'] = phase

        def work():
            try:
                # Serialize heavy workers: rapid selection changes cannot multiply memory use.
                with self._compute_lock:
                    progress('preparing')
                    result = self._builder(params, meshes, apply_crochet=apply_crochet, progress=progress)
                    progress('packing')
                    payload = self._packer(result, request_id)
                    payload['apply_crochet'] = bool(apply_crochet)
                    progress('ready')
                    with self._lock:
                        if generation == self._generation:
                            job.update(state='complete',payload=payload,meshes=result if apply_crochet else None)
            except PreviewCancelled:
                return
            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        job.update(state='error',error=str(exc))

        threading.Thread(target=work, name='CrochetPreview', daemon=True).start()

    def poll(self, request_id):
        with self._lock:
            job = self._job
            if job is None or job['request_id'] != request_id:
                return {'type':'preview_progress','request_id':request_id,'state':'cancelled'}
            if job['state'] == 'error':
                return {'type':'action_result','action':'preview','ok':False,
                        'request_id':request_id,'message':job['error']}
            if job['state'] == 'complete' and job['payload'] is not None:
                payload, job['payload'] = job['payload'], None
                return payload
            return {'type':'preview_progress','request_id':request_id,'state':job['state'],'phase':job['phase']}

    def completed_meshes(self, request_id, surface_ids, crochet_intensity=100):
        intensity = normalize_params({'crochet_intensity': crochet_intensity})['crochet_intensity']
        with self._lock:
            job = self._job
            if (job is None or job['request_id'] != request_id or job['state'] != 'complete' or
                    not job['apply_crochet'] or
                    job['params']['crochet_intensity'] != intensity or
                    sorted(job['params'].get('selected_surface_ids') or []) != sorted(surface_ids)):
                return None
            return job['meshes']
