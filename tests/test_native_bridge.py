"""Contract regressions for the OrcaSlicer Windows file-open bridge."""
from __future__ import annotations

from sdk_test_support import install_test_sdk
install_test_sdk()

import ctypes
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from crochet_studio import plugin_main as plugin


class CopyData(ctypes.Structure):
    _fields_ = [('dwData', ctypes.c_size_t), ('cbData', ctypes.c_uint32),
                ('lpData', ctypes.c_void_p)]


class TestNativeBridge(unittest.TestCase):
    def test_paths_use_orca_c_style_escaping(self):
        path = Path('test-output/Peça com espaço.3mf').resolve()
        escaped = str(path).replace('\\', '\\\\').replace('"', '\\"')
        self.assertEqual(plugin._format_other_instance_payload([path]),
                         '"orca-slicer.exe";"' + escaped + '"')

    def test_windows_receiver_gets_unicode_payload_and_byte_length(self):
        payload = '"orca-slicer.exe";"Peça com espaço.3mf"'
        received = []

        def receive(hwnd, message, sender, pointer, flags, timeout, result):
            data = ctypes.cast(pointer, ctypes.POINTER(CopyData)).contents
            received.append((hwnd, message, data.dwData,
                             ctypes.wstring_at(data.lpData), data.cbData))
            return 1

        user32 = SimpleNamespace(SendMessageTimeoutW=Mock(side_effect=receive))
        native = SimpleNamespace(user32=user32)
        with patch.object(plugin.sys, 'platform', 'win32'), \
             patch.object(plugin.ctypes, 'windll', native, create=True):
            ok, detail = plugin._dispatch_copydata_to_hwnd(123, payload)
        self.assertTrue(ok, detail)
        self.assertEqual(received, [(123, 0x004A, 1, payload,
                                    ctypes.sizeof(ctypes.create_unicode_buffer(payload)))])

    def test_timeout_does_not_report_success(self):
        user32 = SimpleNamespace(SendMessageTimeoutW=Mock(return_value=0))
        native = SimpleNamespace(user32=user32,
                                 kernel32=SimpleNamespace(GetLastError=Mock(return_value=1460)))
        with patch.object(plugin.sys, 'platform', 'win32'), \
             patch.object(plugin.ctypes, 'windll', native, create=True):
            ok, detail = plugin._dispatch_copydata_to_hwnd(123, 'payload')
        self.assertFalse(ok)
        self.assertIn('1460', detail)

    def test_failed_send_does_not_change_process_settings(self):
        controller = plugin.CrochetStudioPageCapability()
        replies = []
        controller.post_message = replies.append
        with tempfile.TemporaryDirectory(prefix='croche_bridge_') as folder, \
             patch.object(plugin, '_orca_user_config_root', return_value=Path(folder)), \
             patch.object(plugin, 'dispatch_files_to_plater', return_value=(False, 'not received')), \
             patch.object(plugin, '_apply_slicer_mechanical_presets_async') as configure:
            controller.on_message({'type': 'send_to_plater', 'params': {
                'studio_mode': 'generator', 'auto_configure_slicer': True,
                'stitch_density_u': 8, 'stitch_density_v': 8}})
        self.assertFalse(replies[-1]['ok'])
        configure.assert_not_called()


if __name__ == '__main__':
    unittest.main()
