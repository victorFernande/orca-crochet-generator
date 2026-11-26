"""Orca Crochet Studio — Main Plugin Capability Controller and Plater Bridge.

Implements:
- Official `@orca.plugin` lifecycle.
- `CrochetStudioPageCapability` (Full Studio Tab) & `CrochetStudioDockCapability` (Compact Side Panel).
- In-process Plater injection on the Main UI Thread (Win32 WM_COPYDATA on Windows, Cocoa GCD on macOS).
- Off-UI-thread asynchronous slicer preset configuration via `orca.host.preset.process`.
- Strict OrcaSlicer audit permission compliance (zero wildcards, zero process spawning).
"""

from __future__ import annotations

import ctypes
import base64
import binascii
import json
import os
import sys
import tempfile
import threading
import weakref
from pathlib import Path
from typing import Any

# Embedded fallback for pybind11 C++ `orca` module when run in tests or standalone
try:
    import orca  # type: ignore[import-untyped]
except ImportError:
    import types

    orca = types.ModuleType("orca")
    orca.pages = types.ModuleType("orca.pages")
    orca.script = types.ModuleType("orca.script")
    orca.host = types.ModuleType("orca.host")
    orca.host.ui = types.ModuleType("orca.host.ui")
    orca.host.preset = types.ModuleType("orca.host.preset")
    orca.host.preset.process = types.ModuleType("orca.host.preset.process")
    orca.host.plugin = types.ModuleType("orca.host.plugin")
    orca.host.plugin.storage = lambda: str(_orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator")
    orca.plugin = types.ModuleType("orca.plugin")

    class _PluginType:
        Pages = "Pages"
        Script = "Script"
        Unknown = "Unknown"

    orca.plugin.PluginType = _PluginType

    class _OrcaBase:
        def register_capabilities(self) -> None:
            pass

    orca.base = _OrcaBase

    class _PythonPluginBase:
        def get_name(self) -> str:
            return "PluginBase"

        def get_type(self) -> str:
            return _PluginType.Unknown

        def on_load(self) -> None:
            pass

        def on_unload(self) -> None:
            pass

    class _PagesPluginCapabilityBase(_PythonPluginBase):
        def get_type(self) -> str:
            return _PluginType.Pages

        def get_ui(self) -> str:
            return "<html></html>"

        def get_icon(self) -> str:
            return ""

        def on_message(self, data: Any) -> None:
            pass

        def post_message(self, data: Any) -> None:
            pass

    class _ScriptPluginCapabilityBase(_PythonPluginBase):
        def get_type(self) -> str:
            return _PluginType.Script

        def execute(self) -> Any:
            pass

    orca.pages.PagesPluginCapabilityBase = _PagesPluginCapabilityBase
    orca.script.ScriptPluginCapabilityBase = _ScriptPluginCapabilityBase
    orca.plugin = lambda cls: cls
    orca.register_capability = lambda cap_cls: None
    orca.request_permissions = lambda **kwargs: None

from .exporters import sanitize_filename, write_binary_stl, write_orca_3mf
from .mesh_generator import collect_target_meshes
from .model_import import import_model, MAX_IMPORT_BYTES
from .studio_engine import build_studio_meshes, mesh_preview
from .preview_jobs import PreviewJobs
from .background_jobs import BackgroundJobs
from .i18n import normalize_language, localize_error, error_key, translate, LANGUAGE_METADATA
from .plate_import import (capture_plate_snapshot, read_plate_snapshot,
                           list_plate_objects, resolve_plate_object, OBJECT_ERROR)
from .surface_selection import assign_surface_regions
from .presets_catalog import (
    BUILTIN_PRESETS,
    delete_user_preset,
    generate_random_printable_params,
    load_user_presets,
    save_user_preset,
)
from .schema import DEFAULT_PARAMS, normalize_params
from .studio_ui import get_studio_html

from .branding import ICON_SVG_CONTENT


def _orca_user_config_root(platform_name: str | None = None) -> Path:
    plat = platform_name or sys.platform
    if plat == "win32":
        appdata = os.environ.get("APPDATA", "").strip()
        if appdata:
            return Path(appdata) / "OrcaSlicer"
        return Path.home() / "AppData" / "Roaming" / "OrcaSlicer"
    if plat == "darwin":
        return Path.home() / "Library" / "Application Support" / "OrcaSlicer"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return (Path(xdg) if xdg else Path.home() / ".config") / "OrcaSlicer"


def _format_other_instance_payload(file_paths: list[Path]) -> str:
    """Match the host's semicolon-separated, C-style escaped argument list."""
    tokens = ['orca-slicer.exe', *(str(p.resolve()) for p in file_paths)]
    escaped = []
    for token in tokens:
        token = (token.replace('\\', '\\\\').replace('"', '\\"')
                 .replace('\r', '\\r').replace('\n', '\\n'))
        escaped.append(f'"{token}"')
    return ';'.join(escaped)


def _find_orca_mainframe_hwnd() -> int | None:
    if sys.platform != "win32":
        return None
    try:
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        cur_pid = os.getpid()
        found_hwnds: list[int] = []
        preferred_hwnds: list[int] = []

        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
        user32.EnumWindows.restype = wintypes.BOOL
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.IsWindowVisible.argtypes = [wintypes.HWND]
        user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
        user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        user32.GetPropW.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
        user32.GetPropW.restype = wintypes.HANDLE

        def enum_cb(hwnd: int, lparam: int) -> bool:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == cur_pid and user32.IsWindowVisible(hwnd):
                class_name = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, class_name, len(class_name))
                if class_name.value != 'wxWindowNR':
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value
                if "OrcaSlicer" in title or "Orca" in title:
                    found_hwnds.append(hwnd)
                    if (user32.GetPropW(hwnd, 'Instance_Hash_Minor') or
                            user32.GetPropW(hwnd, 'Instance_Hash_Major')):
                        preferred_hwnds.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        candidates = preferred_hwnds or found_hwnds
        return candidates[0] if len(candidates) == 1 else None
    except Exception:
        return None


def _dispatch_copydata_to_hwnd(hwnd: int, payload_str: str) -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "Not on Windows platform"
    try:
        from ctypes import wintypes

        class COPYDATASTRUCT(ctypes.Structure):
            _fields_ = [
                ("dwData", ctypes.c_size_t),
                ("cbData", ctypes.c_uint32),
                ("lpData", ctypes.c_void_p),
            ]

        user32 = ctypes.windll.user32
        # The Windows host reads wchar_t data, including the terminating NUL.
        payload_buffer = ctypes.create_unicode_buffer(payload_str)
        cds = COPYDATASTRUCT()
        cds.dwData = 1
        cds.cbData = ctypes.sizeof(payload_buffer)
        cds.lpData = ctypes.cast(payload_buffer, ctypes.c_void_p)
        result = ctypes.c_size_t()
        send = user32.SendMessageTimeoutW
        send.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                         ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                         ctypes.POINTER(ctypes.c_size_t)]
        send.restype = ctypes.c_size_t
        sent = send(hwnd, 0x004A, 0, ctypes.byref(cds), 0x0002, 5000,
                    ctypes.byref(result))
        if not sent:
            error = ctypes.windll.kernel32.GetLastError()
            return False, f"SendMessageTimeoutW failed (GetLastError={error})"
        return True, "Solicitação de abertura recebida pelo OrcaSlicer."
    except Exception as exc:
        return False, f"WM_COPYDATA dispatch error: {exc}"


def _dispatch_macos_open_files(file_paths: list[Path]) -> tuple[bool, str]:
    if sys.platform != "darwin":
        return False, "Not on macOS platform"
    try:
        from Foundation import NSArray, NSBundle, NSString  # type: ignore[import-untyped]
        from AppKit import NSApp, NSApplication  # type: ignore[import-untyped]

        app = NSApp() or NSApplication.sharedApplication()
        delegate = app.delegate()
        if not delegate:
            return False, "NSApp delegate is not available on macOS"

        path_strs = [str(p.resolve()) for p in file_paths]
        ns_paths = NSArray.arrayWithArray_([NSString.stringWithString_(p) for p in path_strs])

        if hasattr(delegate, "application_openFiles_"):
            delegate.application_openFiles_(app, ns_paths)
            return True, "openFiles: sent via Cocoa delegate"
        return False, "Cocoa delegate missing application:openFiles:"
    except Exception as exc:
        return False, f"macOS Cocoa dispatch error: {exc}"


def dispatch_files_to_plater(file_paths: list[Path]) -> tuple[bool, str]:
    """Dispatch generated files directly to OrcaSlicer's active Plater."""
    if not file_paths:
        return False, "Zero files provided to dispatch."

    if sys.platform == "win32":
        hwnd = _find_orca_mainframe_hwnd()
        if hwnd:
            payload = _format_other_instance_payload(file_paths)
            return _dispatch_copydata_to_hwnd(hwnd, payload)
        return False, "Could not locate OrcaSlicer MainFrame window handle."
    elif sys.platform == "darwin":
        return _dispatch_macos_open_files(file_paths)
    return False, f"Platform {sys.platform} not supported for direct plater dispatch."


def _apply_slicer_mechanical_presets_async(params: dict[str, Any]) -> None:
    """Update slicer process settings off the main UI thread to prevent deadlock."""
    def _worker() -> None:
        try:
            preset_mgr = getattr(orca.host, "preset", None)
            process_obj = getattr(preset_mgr, "process", None) if preset_mgr else None
            if not process_obj or not hasattr(process_obj, "update"):
                return
            updates = {
                "spiral_mode": "0",
                "wall_loops": "3",
                "top_shell_layers": "4",
                "bottom_shell_layers": "4",
                "sparse_infill_density": "15%",
            }
            process_obj.update(updates)
        except Exception:
            pass

    th = threading.Thread(target=_worker, name="OrcaCrochetPresetWorker", daemon=True)
    th.start()


_STUDIO_CONTROLLERS = weakref.WeakSet()


class CrochetStudioPageCapability(orca.pages.PagesPluginCapabilityBase):
    """Full studio page capability tab in OrcaSlicer."""

    def __init__(self) -> None:
        super().__init__()
        self._storage_dir: Path | None = None
        self._imported_parts = None
        self._surface_catalog = []
        self._plate_origin = None
        self._object_catalog = None
        self._preview_jobs = PreviewJobs()
        self._background_jobs = BackgroundJobs()
        self._language = None
        _STUDIO_CONTROLLERS.add(self)

    def _data_dir(self) -> Path:
        return _orca_user_config_root() / 'orca_plugins' / 'plugin_data' / 'orca_crochet_generator'

    def _get_language(self):
        if self._language is not None:
            return self._language
        try:
            saved = json.loads((self._data_dir() / 'language.json').read_text(encoding='utf-8'))
            self._language = normalize_language(saved['language'])
        except (OSError, ValueError, KeyError, TypeError):
            locale = None
            try:
                language = getattr(orca.host, 'app_language', None)
                locale = language() if callable(language) else language
                if not locale:
                    info = getattr(orca.host, 'app_info', None)
                    info = info() if callable(info) else info
                    if isinstance(info, dict):
                        locale = info.get('language') or info.get('locale')
            except Exception:
                pass
            self._language = normalize_language(locale)
        return self._language

    def _reply(self, payload):
        if payload.get('type') == 'action_result':
            payload = dict(payload)
            if not payload.get('ok'):
                payload['message_key'] = error_key(payload.get('message', ''))
                payload['message'] = localize_error(payload.get('message', ''), self._get_language())
            elif payload.get('action') == 'apply_to_plate':
                payload['message_key'] = 'apply_success'
                payload['message'] = translate('apply_success', self._get_language())
        self.post_message(payload)

    def _accept_import(self, imported, filename: str, source: str = 'file', catalog=None, operation_id=None, plate_index=None, selected_object=None) -> None:
        if catalog is None:
            catalog = assign_surface_regions(imported)
        self._preview_jobs.cancel()
        self._imported_parts, self._surface_catalog = imported, catalog
        summary = self._build_import_summary(imported, filename)
        summary.update(surface_items=catalog, source=source)
        if operation_id is not None:
            summary['operation_id'] = operation_id
        if plate_index is not None:
            summary['plate_index'] = plate_index
        if selected_object is not None:
            summary['selected_object'] = {k:selected_object[k] for k in ('key','name','number')}
            summary.update(self._public_object_catalog())
        self._reply(summary)

    def on_unload(self):
        self._preview_jobs.cancel()
        self._background_jobs.cancel()
        self._object_catalog = None

    def _public_object_catalog(self):
        scope = self._object_catalog
        return {'catalog_id':scope['id'], 'objects':[{k:e[k] for k in ('key','name','number')} for e in scope['entries']]}

    @staticmethod
    def _load_selected_object(capture, entries, selected, check=None):
        meshes, digest = read_plate_snapshot(capture, check, object_key=selected['key'])
        catalog = assign_surface_regions(meshes)
        if check:
            check()
        return {'meshes':meshes,'catalog':catalog,'digest':digest,'capture':capture,
                'entries':entries,'selected':selected}

    def _finish_plate_import(self, result, operation_id=None):
        capture, entries = result['capture'], result['entries']
        self._object_catalog = {'id':Path(capture['snapshot']).stem,'capture':capture,'entries':entries}
        if 'selected' not in result:
            self._preview_jobs.cancel()
            self._imported_parts, self._surface_catalog, self._plate_origin = None, [], None
            self._reply(dict(self._public_object_catalog(), type='plate_objects',
                             plate_index=capture['plate_index'], operation_id=operation_id))
            return
        selected = result['selected']
        self._plate_origin = {'digest':result['digest'],'plate_index':capture['plate_index'],
                              'snapshot':str(capture['snapshot']),'object_key':selected['key'],
                              'object_identity':selected['identity'],
                              'object_catalog':[(e['key'],e['name'],e['identity']) for e in entries]}
        self._accept_import(result['meshes'], capture['filename'], 'plate', result['catalog'],
                            operation_id, capture['plate_index'], selected)

    def _choose_plate_object(self, msg):
        scope = self._object_catalog
        if not scope or msg.get('catalog_id') != scope['id']:
            raise ValueError(OBJECT_ERROR)
        selected = next((e for e in scope['entries'] if e['key'] == msg.get('object_key')), None)
        if selected is None:
            raise ValueError('Escolha um objeto da lista antes de importar.')
        if int(orca.host.model().current_plate_index()) != scope['capture']['plate_index']:
            self._object_catalog = None
            raise ValueError(OBJECT_ERROR)
        def load(check):
            return self._load_selected_object(scope['capture'], scope['entries'], selected, check)
        operation_id = int(msg.get('operation_id', 0))
        self._preview_jobs.cancel()
        if msg.get('async'):
            self._background_jobs.start('import_plate_object', operation_id, load)
            self._poll_operation(operation_id)
        else:
            self._finish_plate_import(load(None), operation_id)

    def _start_plate_import(self, operation_id, asynchronous=True):
        capture = capture_plate_snapshot(orca.host, self._data_dir())
        self._preview_jobs.cancel()

        def load(check):
            entries = list_plate_objects(capture)
            if check:
                check()
            if len(entries) > 1:
                return {'capture':capture,'entries':entries}
            return self._load_selected_object(capture, entries, entries[0], check)

        if asynchronous:
            self._background_jobs.start('import_from_plate', operation_id, load)
            self._poll_operation(operation_id)
        else:
            self._finish_plate_import(load(None))

    @staticmethod
    def _validate_plate_origin(capture, origin, check=None):
        if capture['plate_index'] != origin['plate_index']:
            raise ValueError('A bandeja mudou. Atualize o modelo antes de aplicar o crochê.')
        key = resolve_plate_object(capture, origin) if 'object_key' in origin else None
        current, digest = (read_plate_snapshot(capture, check, object_key=key) if key is not None
                           else read_plate_snapshot(capture, check))
        del current
        if digest != origin['digest']:
            raise ValueError('A bandeja mudou. Atualize o modelo antes de aplicar o crochê.')

    def _start_plate_apply(self, msg, selected):
        meshes = self._preview_jobs.completed_meshes(msg.get('preview_request_id'), selected)
        if meshes is None:
            raise ValueError('Clique em Preview e aguarde o cálculo antes de aplicar.')
        capture = capture_plate_snapshot(orca.host, self._data_dir())
        origin = dict(self._plate_origin)
        name = sanitize_filename(str(msg.get('name') or self._imported_parts[0].name))
        target = self._data_dir() / 'exports' / (name + '_croche.3mf')

        def prepare(check):
            self._validate_plate_origin(capture, origin, check)
            check()
            target.parent.mkdir(parents=True, exist_ok=True)
            write_orca_3mf(target, meshes, plate_name=name)
            check()
            return {'path':str(target),'source_backup':str(capture['snapshot'])}

        self._background_jobs.start('apply_to_plate', int(msg.get('operation_id', 0)), prepare)
        self._poll_operation(int(msg.get('operation_id', 0)))

    def _poll_operation(self, operation_id):
        message = self._background_jobs.poll(operation_id)
        if message['type'] == 'operation_complete':
            result = message['result']
            if message['action'] in ('import_from_plate','import_plate_object'):
                self._finish_plate_import(result, operation_id)
            else:
                ok, status = dispatch_files_to_plater([Path(result['path'])])
                self._reply(dict(result,type='action_result',action='apply_to_plate',operation_id=operation_id,ok=ok,
                                 message='Versão com crochê enviada à bandeja. O original foi preservado.' if ok else status))
        else:
            self._reply(message)

    def get_name(self) -> str:
        return "Croche Studio"

    def get_icon(self) -> str:
        try:
            s_fn = getattr(orca.host.plugin, "storage", None)
            s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
            s_dir.mkdir(parents=True, exist_ok=True)
            icon_file = s_dir / "icon.svg"
            if not icon_file.is_file() or icon_file.read_text(encoding="utf-8") != ICON_SVG_CONTENT:
                icon_file.write_text(ICON_SVG_CONTENT, encoding="utf-8")
            return str(icon_file)
        except Exception:
            return ""

    def get_ui(self) -> str:
        return get_studio_html(mode="page")

    def get_default_config(self) -> dict[str, Any]:
        return {"version": "1.4.0"}

    @staticmethod
    def _build_import_summary(imported: list[Any], filename: str) -> dict[str, Any]:
        slots: dict[int, dict[str, Any]] = {}
        part_items: list[dict[str, Any]] = []
        for idx, part in enumerate(imported):
            for slot, color in part.slot_colors.items():
                slots[slot] = {"slot_id": slot, "hex_color": color, "name": f"Material {slot}"}
            part_slot = int(part.triangle_slots[0]) if len(part.triangle_slots) else 1
            part_items.append({
                "index": idx,
                "name": part.name,
                "faces": int(part.face_count),
                "slot": part_slot,
            })
        return {
            "type": "model_imported",
            "filename": filename,
            "slots": list(slots.values()),
            "part_items": part_items,
            "parts": len(imported),
        }

    def on_message(self, data: Any) -> None:
        """Handle incoming WebView2 messages on the Main UI Thread."""
        try:
            msg = json.loads(data) if isinstance(data, str) else data
            if not isinstance(msg, dict):
                return
            m_type = msg.get("type")
            if m_type in ('import_from_plate','import_plate_object','import_model','apply_to_plate','preview') and self._background_jobs.busy():
                raise ValueError('Aguarde a operação em andamento.')

            if m_type == "ready":
                s_fn = getattr(orca.host.plugin, "storage", None)
                s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
                user_list = load_user_presets(s_dir)
                self.post_message({
                    "type": "init_state",
                    "params": DEFAULT_PARAMS,
                    "builtin_presets": BUILTIN_PRESETS,
                    "user_presets": user_list,
                    "language": self._get_language(),
                    "languages": LANGUAGE_METADATA,
                    "plate_import_available": callable(getattr(orca.host, 'plater', None)) and callable(getattr(orca.host, 'model', None)),
                })

            elif m_type == 'set_language':
                language = normalize_language(msg.get('language'))
                folder = self._data_dir()
                folder.mkdir(parents=True, exist_ok=True)
                (folder / 'language.json').write_text(json.dumps({'language':language}), encoding='utf-8')
                for controller in list(_STUDIO_CONTROLLERS):
                    controller._language = language
                    controller._reply({'type':'language_changed','language':language})

            elif m_type == 'cancel_preview':
                self._preview_jobs.cancel()

            elif m_type == 'preview_status':
                self._reply(self._preview_jobs.poll(int(msg.get('request_id', 0))))

            elif m_type == 'operation_status':
                self._poll_operation(int(msg.get('operation_id', 0)))

            elif m_type == 'import_from_plate':
                self._start_plate_import(int(msg.get('operation_id', 0)), bool(msg.get('async')))

            elif m_type == 'import_plate_object':
                self._choose_plate_object(msg)

            elif m_type == "randomize":
                base = msg.get("params") or DEFAULT_PARAMS
                rnd = generate_random_printable_params(base)
                self.post_message({"type": "params_updated", "params": rnd})

            elif m_type == "preset_save":
                name = str(msg.get("name", "Meu Preset"))
                params = msg.get("params", DEFAULT_PARAMS)
                s_fn = getattr(orca.host.plugin, "storage", None)
                s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
                save_user_preset(name, params, s_dir)
                user_list = load_user_presets(s_dir)
                self.post_message({"type": "presets_updated", "user_presets": user_list})

            elif m_type == "preset_delete":
                pid = str(msg.get("id", ""))
                s_fn = getattr(orca.host.plugin, "storage", None)
                s_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator"
                delete_user_preset(pid, s_dir)
                user_list = load_user_presets(s_dir)
                self.post_message({"type": "presets_updated", "user_presets": user_list})

            elif m_type == "import_model":
                encoded = msg.get("data", "")
                if not isinstance(encoded, str) or len(encoded) > (MAX_IMPORT_BYTES * 4 // 3 + 8):
                    raise ValueError("Arquivo excede o limite de 64 MiB.")
                try:
                    raw = base64.b64decode(encoded, validate=True)
                except (ValueError, binascii.Error):
                    raise ValueError("Dados de importação inválidos.") from None
                imported = import_model(raw, str(msg.get("filename", "")))
                self._accept_import(imported, str(msg.get('filename', '')))
                self._plate_origin = None
                self._object_catalog = None

            elif m_type == 'apply_to_plate':
                if self._plate_origin is None or not self._imported_parts:
                    raise ValueError('Importe o modelo da bandeja antes de aplicar o crochê.')
                params = normalize_params(dict(DEFAULT_PARAMS, selected_surface_ids=msg.get('surface_ids'),
                                               active_color_slots=sorted({s for m in self._imported_parts for s in m.slot_colors}),
                                               auto_configure_slicer=False))
                selected = params['selected_surface_ids']
                known = {s['id'] for s in self._surface_catalog}
                if not selected or not set(selected).issubset(known):
                    raise ValueError('Escolha a superfície que receberá o crochê.')
                if msg.get('async'):
                    self._start_plate_apply(msg, selected)
                    return
                capture = capture_plate_snapshot(orca.host, self._data_dir())
                self._validate_plate_origin(capture, self._plate_origin)
                snapshot = capture['snapshot']
                meshes = self._preview_jobs.completed_meshes(msg.get('preview_request_id'), selected)
                if meshes is None:
                    raise ValueError('Clique em Preview e aguarde o cálculo antes de aplicar.')
                name = sanitize_filename(str(msg.get('name') or self._imported_parts[0].name))
                target = self._data_dir() / 'exports' / (name + '_croche.3mf')
                target.parent.mkdir(parents=True, exist_ok=True)
                write_orca_3mf(target, meshes, plate_name=name)
                ok, message = dispatch_files_to_plater([target])
                self._reply({'type':'action_result','action':'apply_to_plate','ok':ok,
                                   'message':'Versão com crochê enviada à bandeja. O original foi preservado.' if ok else message,
                                   'path':str(target),'source_backup':str(snapshot)})

            elif m_type == "preview":
                apply_crochet = bool(msg.get("apply_crochet", True))
                request_id = int(msg.get('request_id', 0))
                if msg.get('async'):
                    self._preview_jobs.start(request_id, msg.get('params', {}), self._imported_parts, apply_crochet)
                    self._reply(self._preview_jobs.poll(request_id))
                else:
                    meshes = build_studio_meshes(msg.get("params", {}), self._imported_parts, apply_crochet=apply_crochet)
                    payload = mesh_preview(meshes, request_id)
                    payload['apply_crochet'] = apply_crochet
                    self._reply(payload)

            elif m_type == "export_file":
                fmt = str(msg.get("format", "stl")).lower()
                params = normalize_params(msg.get("params"))
                meshes = build_studio_meshes(params, self._imported_parts,
                                             apply_crochet=bool(msg.get("apply_crochet", True)))
                clean_name = sanitize_filename(params["name"])

                tmp_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator" / "exports"
                tmp_dir.mkdir(parents=True, exist_ok=True)

                if fmt == "3mf":
                    out_path = tmp_dir / f"{clean_name}.3mf"
                    write_orca_3mf(out_path, meshes, plate_name=clean_name)
                else:
                    out_path = tmp_dir / f"{clean_name}.stl"
                    write_binary_stl(out_path, meshes)

                self.post_message({
                    "type": "action_result",
                    "ok": True,
                    "message": f"Arquivo salvo com sucesso em: {out_path.name}",
                    "path": str(out_path),
                })

            elif m_type == "send_to_plater":
                params = normalize_params(msg.get("params"))
                clean_name = sanitize_filename(params["name"])
                tmp_dir = _orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator" / "exports"
                tmp_dir.mkdir(parents=True, exist_ok=True)

                meshes = build_studio_meshes(params, self._imported_parts,
                                             apply_crochet=bool(msg.get("apply_crochet", True)))
                unique_slots = {int(s) for m in meshes for s in m.slot_colors}
                use_3mf = len(meshes) > 1 or len(unique_slots) > 1
                if use_3mf:
                    out_file = tmp_dir / f"{clean_name}_plater.3mf"
                    write_orca_3mf(out_file, meshes, plate_name=clean_name)
                else:
                    out_file = tmp_dir / f"{clean_name}_plater.stl"
                    write_binary_stl(out_file, meshes)

                ok, status_msg = dispatch_files_to_plater([out_file])

                if ok and params.get("auto_configure_slicer"):
                    _apply_slicer_mechanical_presets_async(params)

                fmt_label = "3MF colorido/multi-partes" if use_3mf else "STL"
                self.post_message({
                    "type": "action_result",
                    "ok": ok,
                    "message": f"Abertura solicitada ({fmt_label}). Confira o modelo na mesa." if ok else status_msg,
                    "paths": [str(out_file)],
                })
        except Exception as exc:
            self._reply({"type": "action_result", "ok": False, "message": f"Erro: {exc}", "action": msg.get("type") if isinstance(locals().get("msg"), dict) else None, "request_id": msg.get("request_id", 0) if isinstance(locals().get("msg"), dict) else 0, "operation_id":msg.get('operation_id') if isinstance(locals().get('msg'), dict) else None})


class CrochetStudioDockCapability(orca.script.ScriptPluginCapabilityBase):
    """Side dock capability panel in OrcaSlicer."""

    def __init__(self) -> None:
        super().__init__()
        self._panel = None
        self._pending_messages = []
        self._controller = CrochetStudioPageCapability()
        self._controller.post_message = self._post_to_panel

    def _post_to_panel(self, payload: dict) -> None:
        if self._panel is not None and callable(getattr(self._panel, "post", None)):
            self._panel.post(payload)
        else:
            self._pending_messages.append(payload)

    def on_message(self, data: Any) -> None:
        self._controller.on_message(data)

    def _on_close(self) -> None:
        self._controller.on_unload()
        self._panel = None
        self._pending_messages.clear()

    def get_ui(self) -> str:
        return get_studio_html(mode="dock")

    def get_name(self) -> str:
        return "Orca Crochet Studio - Painel Lateral"

    def execute(self) -> Any:
        if self._panel is not None:
            if callable(getattr(self._panel, "is_open", None)) and not self._panel.is_open():
                self._panel = None
            elif callable(getattr(self._panel, "show", None)):
                self._panel.show()
                return self._panel
        ui_host = getattr(orca.host, "ui", None)
        create = getattr(ui_host, "create_dock_panel", None)
        if callable(create):
            self._panel = create(
                self.get_ui(), title="Croche Studio", width=440, height=820,
                on_message=self.on_message, on_close=self._on_close, dock="right",
            )
            for message in self._pending_messages:
                self._panel.post(message)
            self._pending_messages.clear()
            return self._panel
        return None


@orca.plugin
class OrcaCrochetStudioPlugin(orca.base):
    """Entry point for Orca Crochet Studio plugin registration."""

    def register_capabilities(self) -> None:
        orca.register_capability(CrochetStudioPageCapability)
        orca.register_capability(CrochetStudioDockCapability)

        # Audit-safe permissions (threading=True, zero process permission, zero wildcards)
        data_root = str(_orca_user_config_root() / "orca_plugins" / "plugin_data" / "orca_crochet_generator")
        orca.request_permissions(
            threading=True,
            fs_read=[data_root],
            fs_readwrite=[data_root],
        )
