# Project instructions

This is Orca Crochet Studio 1.5.0, a native OrcaSlicer Python plugin.
Read README.md, docs/HANDOFF_IA.md and docs/ARCHITECTURE.md before changing behavior.

Preserve the current simplified workflow: explicit active-plate import, choose ONE logical object if multiple, choose surface, explicit Preview, Apply approved copy. There are three action buttons, one 0–100% crochet intensity slider, language/surface selectors and a conditional object selector. Changing intensity invalidates/cancels the previous preview and never starts geometry work; Apply requires a matching approved intensity. Do not add generators, presets, sliders, exports, advanced drawers or bundled example models to the interface without a new request.

Opening/reopening the interface or changing language must not import/capture a project or calculate geometry. Never import neighboring objects or inactive plates as a fallback. Preserve supported material IDs, sparse slots, colors, transforms and unselected surfaces. Do not silently compress slots or merge equal colors.

Heavy geometry and parsing run in background workers under GEOMETRY_LOCK. SDK access, dispatch and messaging stay on the main thread. Preserve cancellation, polling, stale-result rejection and approved-preview reuse. Apply revalidates the selected source identity and geometry.

All ten offline locales remain supported. Manual language choice overrides host language and must preserve selection and approved geometry.

Do not overwrite native projects, alter profiles or install automatically during verification. Use scripts/verify_local.py and isolated browser fixtures. Do not publish user captures, downloads or third-party meshes. The user explicitly approved the cat example screenshots for this publication; only those approved demonstration images may be included, never their source 3D project. tests/mesh_fixtures.py is development-only and never bundled.

Tags and release files must agree on semantic version. OrcaCloud must target this plugin's UUID; never reuse the Box Studio record. Keep tokens out of files and logs. Publication follows docs/PUBLISHING.md.

The distributed runtime imports the real `orca` SDK. Never recreate or replace
`orca.host`, its plugin hooks or other SDK namespaces as a runtime fallback.
Offline checks explicitly install `tests/sdk_test_support.py`; this helper must
stay outside MODULE_ORDER, wheels and universal scripts. See docs/SECURITY_SDK_1.4.1.md.
