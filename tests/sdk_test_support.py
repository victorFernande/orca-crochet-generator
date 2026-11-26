"""Explicit, test-only Orca SDK substitute. Never included in plugin distributions."""
from __future__ import annotations

import atexit
from contextlib import contextmanager
import sys
import tempfile
from types import ModuleType
from typing import Any


def install_test_sdk():
    existing = sys.modules.get('orca')
    if existing is not None:
        if not getattr(existing, '_crochet_test_sdk', False):
            raise RuntimeError('Offline checks must not replace or modify a native Orca SDK')
        return existing

    sdk = ModuleType('orca')
    sdk._crochet_test_sdk = True
    sdk.pages = ModuleType('orca.pages')
    sdk.script = ModuleType('orca.script')
    sdk.host = ModuleType('orca.host')
    sdk.host.ui = ModuleType('orca.host.ui')
    sdk.host.preset = ModuleType('orca.host.preset')
    sdk.host.preset.process = ModuleType('orca.host.preset.process')
    sdk.host.plugin = ModuleType('orca.host.plugin')
    storage = tempfile.TemporaryDirectory(prefix='crochet_test_sdk_')
    atexit.register(storage.cleanup)
    sdk.host.plugin.storage = lambda: storage.name

    class PluginType:
        Pages = 'Pages'
        Script = 'Script'
        Unknown = 'Unknown'

    class OrcaBase:
        def register_capabilities(self):
            pass

    class PluginCapabilityBase:
        def get_name(self):
            return 'PluginBase'

        def get_type(self):
            return PluginType.Unknown

        def on_load(self):
            pass

        def on_unload(self):
            pass

    class PagesPluginCapabilityBase(PluginCapabilityBase):
        def get_type(self):
            return PluginType.Pages

        def get_ui(self):
            return '<html></html>'

        def get_icon(self):
            return ''

        def on_message(self, data: Any):
            pass

        def post_message(self, data: Any):
            pass

    class ScriptPluginCapabilityBase(PluginCapabilityBase):
        def get_type(self):
            return PluginType.Script

        def execute(self):
            pass

    sdk.base = OrcaBase
    sdk.pages.PagesPluginCapabilityBase = PagesPluginCapabilityBase
    sdk.script.ScriptPluginCapabilityBase = ScriptPluginCapabilityBase
    sdk.plugin = lambda cls: cls
    sdk.plugin.PluginType = PluginType
    sdk.register_capability = lambda cap_cls: None
    sdk.request_permissions = lambda **kwargs: None
    sys.modules['orca'] = sdk
    return sdk


@contextmanager
def isolated_test_sdk():
    previous = sys.modules.get('orca')
    sdk = install_test_sdk()
    try:
        yield sdk
    finally:
        if previous is None:
            sys.modules.pop('orca', None)
