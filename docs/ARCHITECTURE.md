# Architecture

`src/crochet_studio/plugin_main.py` coordinates the native SDK and page/dock capabilities. The bridge receives explicit user actions and dispatches results on the main thread.

| Component | Responsibility |
| --- | --- |
| plate_import.py | Private active-project capture, active-plate catalog and chosen logical-object isolation; identity/digest checks. |
| model_import.py | STL/3MF parsing, supported materials, whole-face painting and transforms. |
| surface_selection.py | Connected smooth regions separated by sharp edges and material boundaries. |
| studio_engine.py | Shared preview/apply geometry, adaptive subdivision and unchanged-region protection. |
| crochet_math.py / mesh_generator.py | Procedural relief evaluation and mesh operations. |
| background_jobs.py / preview_jobs.py | Background work, shared geometry lock, polling and cancellation. |
| studio_ui.py / studio_renderer.py / studio_workflow.py | Offline UI, WebGL picking and explicit preview state machine. |
| i18n.py / studio_i18n.py / locales | Ten offline language catalogs and persisted preference. |
| exporters.py | Supported color metadata and native copy dispatch. |
| scripts/build_and_install.py | Self-contained PEP 723 universal script and wheel; installation is optional. |

Startup does not capture a project. Import first catalogs the active plate without loading all geometry. A selected logical instance is imported with its parts. Surface selection changes only the highlight. Preview computes once, and Apply reuses the approved result after a source check.

Page and dock share the same pipeline. Offline tests substitute the host SDK; they do not establish compatibility with every native OrcaSlicer build or physical printer. Legacy internal generator code is retained for compatibility and tests but is not exposed by the current UI.

Since 1.4.1, `plugin_main.py` imports the native SDK directly. A missing SDK raises
an import error instead of constructing `orca.host` or plugin namespaces. Offline
test entry points explicitly inject a test-only module; source, script and wheel
all use the same unchanged host path. The substitute is excluded from release
artifacts. See [SDK boundary review](SECURITY_SDK_1.4.1.md).
