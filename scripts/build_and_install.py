#!/usr/bin/env python3
"""Single-file PEP 723 bundler and local installer for Orca Crochet Studio.

Compiles all modules under `src/crochet_studio/` into a self-contained single-file
OrcaSlicer 2.5.1+ plugin (`dist/orca_crochet_generator.py` and `dist/orca_crochet_generator_any.py`)
and deploys ONLY `orca_crochet_generator.py` + `icon.svg` into:
`%APPDATA%\\OrcaSlicer\\orca_plugins\\orca_crochet_generator\\`
"""

from __future__ import annotations

import ast
import base64
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import tokenize
import tomllib
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_PKG_DIR = PROJECT_ROOT / "src" / "crochet_studio"
DIST_DIR = PROJECT_ROOT / "dist"
DIST_BUNDLE_PATH = DIST_DIR / "orca_crochet_generator.py"
DIST_ANY_BUNDLE_PATH = DIST_DIR / "orca_crochet_generator_any.py"
ICON_SRC_PATH = SRC_PKG_DIR / "icon.svg"

MODULE_ORDER: list[str] = [
    "schema.py",
    "crochet_math.py",
    "color_masking.py",
    "mesh_generator.py",
    "model_import.py",
    "plate_import.py",
    "surface_selection.py",
    "presets_catalog.py",
    "exporters.py",
    "studio_engine.py",
    "background_jobs.py",
    "preview_jobs.py",
    "i18n.py",
    "studio_renderer.py",
    "studio_workflow.py",
    "branding.py",
    "studio_i18n.py",
    "studio_ui.py",
    "plugin_main.py",
]

DEFAULT_PLUGIN_VERSION = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
PLUGIN_VERSION = os.environ.get("ORCA_PLUGIN_VERSION", "").strip().lstrip("v") or DEFAULT_PLUGIN_VERSION

PEP723_HEADER = f"""\
# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy>=1.26"]
#
# [tool.orcaslicer.plugin]
# name = "Orca Crochet Studio"
# description = "Apply a crochet-inspired relief to selected surfaces of an active-plate object, with explicit preview and preserved material colors."
# author = "Orca Crochet Studio"
# version = "{PLUGIN_VERSION}"
# ///
"""

PRESERVED_SIDE_FILES: frozenset[str] = frozenset(
    {
        "orca_crochet_generator.py",
        "icon.svg",
        ".install_state.json",
        "install_state.json",
    }
)


def get_orca_base_dir(platform_name: str | None = None) -> Path:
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


def get_install_dir(platform_name: str | None = None) -> Path:
    return get_orca_base_dir(platform_name) / "orca_plugins" / "orca_crochet_generator"


def extract_pep723_toml(source: str) -> dict:
    in_block = False
    toml_lines: list[str] = []
    for line in source.splitlines():
        stripped = line.strip()
        if not in_block:
            if stripped == "# /// script":
                in_block = True
            continue
        if stripped == "# ///":
            break
        if line.startswith("# "):
            toml_lines.append(line[2:])
        elif line.startswith("#"):
            toml_lines.append(line[1:])
        else:
            raise ValueError(f"Invalid non-comment line inside PEP 723 header: {line!r}")
    else:
        raise ValueError("Missing closing `# ///` for PEP 723 script block.")

    return tomllib.loads("\n".join(toml_lines))


def _collect_top_level_private_defs(tree: ast.Module) -> tuple[set[str], set[str]]:
    privates: set[str] = set()
    class_attrs: set[str] = set()

    def _record_target(target: ast.AST) -> None:
        if isinstance(target, ast.Name):
            nm = target.id
            if nm.startswith("_") and not (nm.startswith("__") and nm.endswith("__")):
                privates.add(nm)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                _record_target(elt)

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            nm = node.name
            if nm.startswith("_") and not (nm.startswith("__") and nm.endswith("__")):
                privates.add(nm)
            if isinstance(node, ast.ClassDef):
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        class_attrs.add(sub.name)
                    elif isinstance(sub, ast.Assign):
                        for t in sub.targets:
                            if isinstance(t, ast.Name):
                                class_attrs.add(t.id)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                _record_target(t)
        elif isinstance(node, ast.AnnAssign) and node.target is not None:
            _record_target(node.target)

    return privates, class_attrs


def _rename_colliding_privates(source: str, mod_stem: str, to_rename: set[str]) -> str:
    if not to_rename:
        return source

    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    rewritten: list[tokenize.TokenInfo] = []
    prev_significant_str = ""

    for tok in tokens:
        if tok.type == tokenize.NAME and tok.string in to_rename and prev_significant_str != ".":
            tok = tok._replace(string=f"_{mod_stem}{tok.string}")
        rewritten.append(tok)
        if tok.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.COMMENT):
            prev_significant_str = tok.string

    return tokenize.untokenize(rewritten)


def _strip_internal_imports(source: str) -> tuple[str, set[str]]:
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    future_features: set[str] = set()
    replacements: list[tuple[int, int, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod_name = node.module or ""
            is_future = node.level == 0 and mod_name == "__future__"
            is_internal = node.level >= 1 or mod_name == "crochet_studio" or mod_name.startswith("crochet_studio.")

            if not (is_future or is_internal):
                continue

            start_line = node.lineno
            end_line = node.end_lineno or node.lineno
            first_line = lines[start_line - 1]
            indent_match = re.match(r"^[ \t]*", first_line)
            indent = indent_match.group(0) if indent_match else ""

            if is_future:
                for alias in node.names:
                    future_features.add(alias.name)
                repl = f"{indent}pass  # [bundled] hoisted __future__ import\n"
                replacements.append((start_line, end_line, repl))
                continue

            stmts: list[str] = []
            if node.level >= 1 and not mod_name:
                stmts.append(f"{indent}import sys as _orca_bundle_sys\n")
                for alias in node.names:
                    bound_name = alias.asname or alias.name
                    stmts.append(f"{indent}{bound_name} = _orca_bundle_sys.modules[__name__]\n")
            else:
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    if alias.asname and alias.asname != alias.name:
                        stmts.append(f"{indent}{alias.asname} = {alias.name}\n")
                if not stmts:
                    stmts.append(f"{indent}pass  # [bundled] resolved intra-package import\n")

            replacements.append((start_line, end_line, "".join(stmts)))

        elif isinstance(node, ast.Import):
            internal_aliases = [
                a for a in node.names if a.name == "crochet_studio" or a.name.startswith("crochet_studio.")
            ]
            if not internal_aliases:
                continue
            start_line = node.lineno
            end_line = node.end_lineno or node.lineno
            first_line = lines[start_line - 1]
            indent_match = re.match(r"^[ \t]*", first_line)
            indent = indent_match.group(0) if indent_match else ""

            stmts = [f"{indent}import sys as _orca_bundle_sys\n"]
            for alias in node.names:
                if alias.name == "crochet_studio" or alias.name.startswith("crochet_studio."):
                    bound = alias.asname or alias.name.split(".")[0]
                    stmts.append(f"{indent}{bound} = _orca_bundle_sys.modules[__name__]\n")
                else:
                    as_part = f" as {alias.asname}" if alias.asname else ""
                    stmts.append(f"{indent}import {alias.name}{as_part}\n")
            replacements.append((start_line, end_line, "".join(stmts)))

    replacements.sort(key=lambda item: (item[0], -item[1]), reverse=True)
    applied_ranges: list[tuple[int, int]] = []
    for start_line, end_line, repl_text in replacements:
        if any(not (end_line < s or start_line > e) for s, e in applied_ranges):
            continue
        lines[start_line - 1 : end_line] = [repl_text]
        applied_ranges.append((start_line, end_line))

    return "".join(lines), future_features


def build_bundle() -> Path:
    missing = [m for m in MODULE_ORDER if not (SRC_PKG_DIR / m).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required source module(s) in {SRC_PKG_DIR}: {missing}")

    raw_sources: dict[str, str] = {}
    private_defs_by_mod: dict[str, set[str]] = {}
    class_attrs_by_mod: dict[str, set[str]] = {}
    def_counts: dict[str, int] = {}

    for mod_file in MODULE_ORDER:
        src = (SRC_PKG_DIR / mod_file).read_text(encoding="utf-8")
        if mod_file == 'i18n.py':
            packs = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted((SRC_PKG_DIR/'locales').glob('*.json'))}
            src = src.replace('_BUNDLED_LANGUAGE_PACKS = {}', '_BUNDLED_LANGUAGE_PACKS = ' + repr(packs))
        raw_sources[mod_file] = src
        tree = ast.parse(src, filename=mod_file)
        privs, cls_attrs = _collect_top_level_private_defs(tree)
        private_defs_by_mod[mod_file] = privs
        class_attrs_by_mod[mod_file] = cls_attrs
        for nm in privs:
            def_counts[nm] = def_counts.get(nm, 0) + 1

    colliding_privates = {nm for nm, count in def_counts.items() if count > 1}

    all_future_features: set[str] = {"annotations"}
    sections: list[str] = []

    for mod_file in MODULE_ORDER:
        mod_stem = Path(mod_file).stem
        src = raw_sources[mod_file]
        rename_set = (private_defs_by_mod[mod_file] & colliding_privates) - class_attrs_by_mod[mod_file]
        if rename_set:
            src = _rename_colliding_privates(src, mod_stem, rename_set)

        transformed, fut = _strip_internal_imports(src)
        all_future_features.update(fut)

        banner = (
            f"\n# {'=' * 75}\n"
            f"# MODULE: crochet_studio.{mod_stem}\n"
            f"# {'=' * 75}\n\n"
        )
        sections.append(banner + transformed.rstrip() + "\n")

    future_stmt = f"from __future__ import {', '.join(sorted(all_future_features))}\n"
    module_bootstrap = (
        "import sys as _orca_init_sys\n"
        "import types as _orca_init_types\n"
        "if __name__ not in _orca_init_sys.modules:\n"
        "    _orca_init_sys.modules[__name__] = _orca_init_types.ModuleType(__name__)\n"
    )
    bundled_code = (
        PEP723_HEADER
        + "\n"
        + future_stmt
        + "\n"
        + module_bootstrap
        + "".join(sections)
    )

    meta = extract_pep723_toml(bundled_code)
    plugin_meta = meta.get("tool", {}).get("orcaslicer", {}).get("plugin", {})
    if not plugin_meta.get("name"):
        raise RuntimeError("PEP 723 header is missing [tool.orcaslicer.plugin].name")

    compile(bundled_code, str(DIST_BUNDLE_PATH), "exec")

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    with open(DIST_BUNDLE_PATH, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(bundled_code)
    with open(DIST_ANY_BUNDLE_PATH, "w", encoding="utf-8", newline="\n") as fh_any:
        fh_any.write(bundled_code)

    return DIST_BUNDLE_PATH


def _record_digest_and_size(data: bytes) -> tuple[str, str]:
    digest = hashlib.sha256(data).digest()
    b64 = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return f"sha256={b64}", str(len(data))


def build_wheel() -> Path:
    pyproj = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    proj_tbl = pyproj.get("project", {})
    plugin_tbl = pyproj.get("tool", {}).get("orcaslicer", {}).get("plugin", {})

    display_name = str(plugin_tbl.get("name") or "Orca Crochet Studio").strip()
    version = PLUGIN_VERSION
    summary = str(plugin_tbl.get("description") or proj_tbl.get("description") or "").strip()
    author = str(plugin_tbl.get("author") or "Orca Crochet Studio").strip()
    req_py = str(proj_tbl.get("requires-python") or ">=3.12").strip()
    deps = list(proj_tbl.get("dependencies") or ["numpy>=1.26"])

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    whl_name = f"orca_crochet_generator-{version}-py3-none-any.whl"
    whl_path = DIST_DIR / whl_name
    for stale_whl in DIST_DIR.glob("*.whl"):
        if stale_whl != whl_path:
            stale_whl.unlink()

    dist_info = f"orca_crochet_generator-{version}.dist-info"
    readme_text = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8").strip() if (PROJECT_ROOT / "README.md").is_file() else summary

    meta_lines = [
        "Metadata-Version: 2.1",
        f"Name: {proj_tbl.get('name', 'orca-crochet-generator')}",
        f"Version: {version}",
        f"Summary: {summary}",
        f"Author: {author}",
        "License: MIT",
        f"Requires-Python: {req_py}",
        *[f"Requires-Dist: {dep}" for dep in deps],
        "Import-Name: crochet_studio",
        "Description-Content-Type: text/markdown",
        "",
        readme_text,
        "",
    ]
    metadata_bytes = "\n".join(meta_lines).encode("utf-8")
    wheel_bytes = (
        "Wheel-Version: 1.0\n"
        f"Generator: orca-crochet-studio-bundler ({version})\n"
        "Root-Is-Purelib: true\n"
        "Tag: py3-none-any\n"
    ).encode("utf-8")
    top_level_bytes = b"crochet_studio\n"

    entries: list[tuple[str, bytes]] = []
    pkg_files = ["__init__.py", *MODULE_ORDER, "icon.svg"]
    missing = [f for f in pkg_files if not (SRC_PKG_DIR / f).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing package file(s) in {SRC_PKG_DIR} for wheel build: {missing}")

    for fname in pkg_files:
        raw_bytes = (SRC_PKG_DIR / fname).read_bytes().replace(b"\r\n", b"\n")
        entries.append((f"crochet_studio/{fname}", raw_bytes))
    for path in sorted((SRC_PKG_DIR / 'locales').glob('*.json')):
        entries.append((f'crochet_studio/locales/{path.name}', path.read_bytes()))

    if (PROJECT_ROOT / "LICENSE").is_file():
        entries.append((f"{dist_info}/LICENSE", (PROJECT_ROOT / "LICENSE").read_bytes().replace(b"\r\n", b"\n")))
    entries.append((f"{dist_info}/METADATA", metadata_bytes))
    entries.append((f"{dist_info}/WHEEL", wheel_bytes))
    entries.append((f"{dist_info}/top_level.txt", top_level_bytes))

    rec_buf = io.StringIO()
    writer = csv.writer(rec_buf, lineterminator="\n")
    for arc_path, data in entries:
        digest_str, size_str = _record_digest_and_size(data)
        writer.writerow([arc_path, digest_str, size_str])
    writer.writerow([f"{dist_info}/RECORD", "", ""])
    entries.append((f"{dist_info}/RECORD", rec_buf.getvalue().encode("utf-8")))

    fixed_dt = (2026, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(whl_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc_path, data in entries:
            zi = zipfile.ZipInfo(arc_path, date_time=fixed_dt)
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, data)

    return whl_path


def install_plugin(bundle_path: Path) -> Path:
    install_dir = get_install_dir()
    install_dir.mkdir(parents=True, exist_ok=True)

    for item in list(install_dir.iterdir()):
        if item.name in PRESERVED_SIDE_FILES:
            continue
        if item.is_dir() and item.name == "__pycache__":
            shutil.rmtree(item, ignore_errors=True)
        elif item.is_file() and item.suffix.lower() in {".py", ".pyc", ".pyo", ".whl"}:
            item.unlink()

    for cache_dir in list(install_dir.rglob("__pycache__")):
        shutil.rmtree(cache_dir, ignore_errors=True)

    dest_py = install_dir / "orca_crochet_generator.py"
    shutil.copyfile(bundle_path, dest_py)

    if ICON_SRC_PATH.is_file():
        shutil.copyfile(ICON_SRC_PATH, install_dir / "icon.svg")

    return install_dir


def verify_bundle_smoke(bundle_path: Path) -> None:
    import importlib.util
    from contextlib import ExitStack

    meta = extract_pep723_toml(bundle_path.read_text(encoding="utf-8"))
    plugin_meta = meta.get("tool", {}).get("orcaslicer", {}).get("plugin", {})
    if plugin_meta.get("version") != PLUGIN_VERSION:
        raise RuntimeError(f"Expected PEP 723 version {PLUGIN_VERSION!r}, got {plugin_meta.get('version')!r}")

    cp_tag = f"cp{sys.version_info.major}{sys.version_info.minor}"
    pkgs_root = get_orca_base_dir() / "python" / "packages"
    for cand_pkg in (pkgs_root / cp_tag, pkgs_root / "cp312"):
        if cand_pkg.is_dir() and str(cand_pkg) not in sys.path:
            sys.path.insert(0, str(cand_pkg))

    # The native SDK is required by the distribution; only this offline check
    # supplies a substitute, from tests rather than the shipped runtime.
    fixture_spec = importlib.util.spec_from_file_location(
        'crochet_smoke_sdk', PROJECT_ROOT / 'tests' / 'sdk_test_support.py')
    if fixture_spec is None or fixture_spec.loader is None:
        raise RuntimeError('Offline SDK fixture is unavailable')
    fixture = importlib.util.module_from_spec(fixture_spec)
    fixture_spec.loader.exec_module(fixture)

    with ExitStack() as offline:
        offline.enter_context(fixture.isolated_test_sdk())
        tmp_dir = offline.enter_context(tempfile.TemporaryDirectory(prefix="orca_crochet_smoke_"))
        standalone_py = Path(tmp_dir) / "orca_crochet_generator.py"
        shutil.copyfile(bundle_path, standalone_py)

        spec = importlib.util.spec_from_file_location("orca_crochet_smoke", str(standalone_py))
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Failed to load spec from {standalone_py}")

        mod = importlib.util.module_from_spec(spec)
        sys.modules["orca_crochet_smoke"] = mod
        try:
            spec.loader.exec_module(mod)
            assert list(mod.LANGUAGE_PACKS) == ['pt','en','es','it','fr','de','ja','ru','cs','zh']
            assert all(set(strings) == set(mod.TRANSLATIONS['pt']) for strings in mod.TRANSLATIONS.values())
            plugin_inst = mod.OrcaCrochetStudioPlugin()
            plugin_inst.register_capabilities()

            page_cap = mod.CrochetStudioPageCapability()
            dock_cap = mod.CrochetStudioDockCapability()
            assert page_cap.get_name() == "Croche Studio"
            assert "<html" in page_cap.get_ui().lower()
            assert "<html" in mod.get_studio_html(mode="dock").lower()

            outbox: list[dict] = []
            page_cap.post_message = lambda p: outbox.append(p)
            page_cap.on_message('{"type": "ready", "mode": "page"}')
            assert len(outbox) >= 1
            assert outbox[0]["type"] == "init_state"
        finally:
            sys.modules.pop("orca_crochet_smoke", None)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    skip_install = "--no-install" in args

    print("[1/4] Bundling src/crochet_studio/*.py -> dist/orca_crochet_generator.py (+ _any.py) ...")
    bundle_path = build_bundle()
    size_kb = bundle_path.stat().st_size / 1024.0
    print(f"      Built {bundle_path} ({size_kb:.1f} KB)")

    print("[2/4] Building universal wheel -> dist/orca_crochet_generator-*.whl ...")
    whl_path = build_wheel()
    whl_kb = whl_path.stat().st_size / 1024.0
    print(f"      Built {whl_path} ({whl_kb:.1f} KB)")

    print("[3/4] Running smoke verification on dist/orca_crochet_generator.py ...")
    verify_bundle_smoke(bundle_path)
    print("      Smoke check passed.")

    if skip_install:
        print("[4/4] Skipping local install (--no-install).")
    else:
        print("[4/4] Installing into OrcaSlicer local plugins directory ...")
        install_dir = install_plugin(bundle_path)
        print(f"      Installed to: {install_dir}")
        print(f"      Files: {[p.name for p in install_dir.iterdir()]}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
