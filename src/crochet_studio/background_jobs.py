"""Serialized pure-data work; SDK calls and result delivery stay on the UI thread."""
from __future__ import annotations
import threading

GEOMETRY_LOCK = threading.Lock()


class OperationCancelled(Exception):
    pass


class BackgroundJobs:
    def __init__(self):
        self._lock = threading.Lock()
        self._generation = 0
        self._job = None

    def busy(self):
        with self._lock:
            return self._job is not None

    def cancel(self):
        with self._lock:
            self._generation += 1
            self._job = None

    def start(self, action, operation_id, worker):
        with self._lock:
            if self._job is not None:
                raise ValueError('Aguarde a operação em andamento.')
            self._generation += 1
            generation = self._generation
            job = {'action':action,'operation_id':operation_id,'state':'running'}
            self._job = job

        def check():
            with self._lock:
                if generation != self._generation:
                    raise OperationCancelled()

        def work():
            try:
                with GEOMETRY_LOCK:
                    check()
                    result = worker(check)
                    check()
                    with self._lock:
                        if generation == self._generation:
                            job.update(state='complete',result=result)
            except OperationCancelled:
                pass
            except Exception as exc:
                with self._lock:
                    if generation == self._generation:
                        job.update(state='error',message=str(exc))

        threading.Thread(target=work,name='CrochetPlateOperation',daemon=True).start()

    def poll(self, operation_id):
        with self._lock:
            job = self._job
            if job is None or job['operation_id'] != operation_id:
                return {'type':'operation_progress','operation_id':operation_id,'state':'cancelled'}
            if job['state'] == 'running':
                return {'type':'operation_progress','action':job['action'],'operation_id':operation_id,'state':'running'}
            self._job = None
            if job['state'] == 'error':
                return {'type':'action_result','action':job['action'],'operation_id':operation_id,'ok':False,'message':job['message']}
            return dict(job,type='operation_complete')
