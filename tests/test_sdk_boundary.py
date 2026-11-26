"""The distributed plugin requires the host SDK; offline doubles stay in tests."""
from __future__ import annotations

from sdk_test_support import install_test_sdk, isolated_test_sdk
install_test_sdk()

import ast
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class TestSdkBoundary(unittest.TestCase):
    def child(self, code):
        environment = dict(os.environ, PYTHONPATH=os.pathsep.join(
            [str(ROOT / 'src'), str(ROOT / 'tests'), *sys.path]))
        result = subprocess.run([sys.executable, '-B', '-W', 'error', '-c', code],
                                cwd=ROOT, env=environment, text=True,
                                capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_sdk_fails_without_creating_a_replacement(self):
        self.child('''
import builtins, sys
real_import = builtins.__import__
def without_sdk(name, *args, **kwargs):
    if name == 'orca':
        raise ModuleNotFoundError('OrcaSlicer SDK is unavailable', name='orca')
    return real_import(name, *args, **kwargs)
builtins.__import__ = without_sdk
try:
    import crochet_studio.plugin_main
except ModuleNotFoundError as error:
    assert error.name == 'orca', error
else:
    raise AssertionError('The plugin silently substituted the host SDK')
assert 'orca' not in sys.modules
''')

    def test_supplied_host_sdk_is_used_without_modification(self):
        self.child('''
from sdk_test_support import install_test_sdk
sdk = install_test_sdk()
sdk._crochet_test_sdk = False
objects = [sdk, sdk.host, sdk.host.ui, sdk.host.preset, sdk.host.preset.process,
           sdk.host.plugin, sdk.pages, sdk.script]
before = [dict(vars(value)) for value in objects]
from crochet_studio import plugin_main
assert plugin_main.orca is sdk
assert [dict(vars(value)) for value in objects] == before
assert issubclass(plugin_main.CrochetStudioPageCapability, sdk.pages.PagesPluginCapabilityBase)
assert issubclass(plugin_main.OrcaCrochetStudioPlugin, sdk.base)
''')

    def test_test_support_refuses_to_replace_a_native_sdk(self):
        native = ModuleType('orca')
        with patch.dict(sys.modules, {'orca': native}):
            with self.assertRaisesRegex(RuntimeError, 'must not replace or modify'):
                install_test_sdk()
            self.assertIs(sys.modules['orca'], native)
            self.assertNotIn('host', vars(native))

    def test_offline_context_restores_an_absent_sdk(self):
        with patch.dict(sys.modules):
            sys.modules.pop('orca', None)
            with isolated_test_sdk() as sdk:
                self.assertIs(sys.modules['orca'], sdk)
            self.assertNotIn('orca', sys.modules)

    def test_script_and_wheel_exclude_the_sdk_substitute(self):
        spec = importlib.util.spec_from_file_location('sdk_boundary_builder', ROOT / 'scripts/build_and_install.py')
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            with patch.object(builder, 'DIST_DIR', output), \
                 patch.object(builder, 'DIST_BUNDLE_PATH', output / 'orca_crochet_generator.py'), \
                 patch.object(builder, 'DIST_ANY_BUNDLE_PATH', output / 'orca_crochet_generator_any.py'):
                script = builder.build_bundle()
                wheel = builder.build_wheel()
            payloads = [script.read_text(encoding='utf8')]
            with zipfile.ZipFile(wheel) as package:
                self.assertFalse(any('sdk_test_support' in name or name.startswith('tests/')
                                     for name in package.namelist()))
                payloads.extend(package.read(name).decode('utf8') for name in package.namelist()
                                if name.endswith('.py'))
            for source in payloads:
                self.assertNotIn('install_test_sdk', source)
                self.assertNotIn('Embedded fallback for pybind11', source)
                for node in ast.walk(ast.parse(source)):
                    targets = node.targets if isinstance(node, ast.Assign) else (
                        [node.target] if isinstance(node, (ast.AnnAssign, ast.AugAssign)) else [])
                    for target in targets:
                        root = target
                        while isinstance(root, ast.Attribute):
                            root = root.value
                        self.assertFalse(isinstance(root, ast.Name) and root.id == 'orca',
                                         f'Distributed code assigns to the host SDK: {ast.unparse(target)}')
