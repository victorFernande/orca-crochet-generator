"""Executa testes e build isolando o AppData, sem instalar nem abrir o OrcaSlicer."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True


def main() -> int:
    original_appdata = os.environ.get('APPDATA')
    if original_appdata:
        for tag in (f'cp{sys.version_info.major}{sys.version_info.minor}', 'cp312'):
            packages = Path(original_appdata) / 'OrcaSlicer/python/packages' / tag
            if packages.is_dir() and str(packages) not in sys.path:
                sys.path.insert(0, str(packages))
    output = ROOT / 'test-output'
    output.mkdir(exist_ok=True)
    report = {'status': 'failed', 'python': sys.version.split()[0]}
    before = Path.cwd()
    try:
        os.chdir(ROOT)
        with tempfile.TemporaryDirectory(prefix='croche_verify_') as folder:
            os.environ['APPDATA'] = folder
            for key, directory, pattern in (('plugin', 'tests', 'test*.py'),
                                             ('publisher', 'scripts', 'test_orcacloud_publish.py')):
                stream = io.StringIO()
                suite = unittest.TestLoader().discover(directory, pattern=pattern)
                result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
                log = stream.getvalue()
                (output / f'{key}-tests.log').write_text(log, encoding='utf-8')
                print(log)
                report[key] = {'tests': result.testsRun, 'passed': result.wasSuccessful()}
                if not result.wasSuccessful():
                    return 1
            builder = runpy.run_path(str(ROOT / 'scripts/build_and_install.py'))
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                code = builder['main'](['--no-install'])
            log = stream.getvalue()
            (output / 'build.log').write_text(log, encoding='utf-8')
            print(log)
            report['build'] = {'passed': code == 0, 'installed': False}
            report['status'] = 'passed' if code == 0 else 'failed'
            return code
    finally:
        os.chdir(before)
        if original_appdata is None:
            os.environ.pop('APPDATA', None)
        else:
            os.environ['APPDATA'] = original_appdata
        (output / 'verification-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    raise SystemExit(main())
