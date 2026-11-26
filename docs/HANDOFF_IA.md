# SDK boundary fix — 1.4.1, 2026-11-26

The public 1.4.0 listing is live at https://cloud.orcaslicer.com/app/plugins/shared-plugins/52180bdf-3492-4c00-88e5-7cd824251e01 and connected to victorFernande/orca-crochet-generator. ORCACLOUD_PLUGIN_ID contains that UUID. Never reuse another Studio's UUID or upload 1.4.0 again.

1.4.1 removes the embedded SDK substitute from plugin_main.py. Runtime code must import the real orca SDK; offline entry points inject tests/sdk_test_support.py explicitly. Never put test SDK namespaces back into the distributed runtime. See docs/SECURITY_SDK_1.4.1.md for the finding, rationale, unchanged native behavior and verification scope. Tests: 89 plugin + 15 publisher, build/smoke without installation and Chromium page/dock in ten languages passed locally. Native project and installation were preserved.

The notes below describe the initial preparation and its environment at that time.

---
# AI handoff — publication preparation, 2026-11-26

Current functional baseline: 1.4.0. The user reports Crochet Studio working. This publication pass preserves runtime source and the simplified interface; the package description is updated to describe the current workflow.

Read AGENTS.md, README.md, docs/ARCHITECTURE.md and docs/PUBLISHING.md. Source, tests, build scripts, approved branding and public documentation are curated for the new public repository victorFernande/orca-crochet-generator, following Orca Box Studio.

The user requested the korthaarrood cat example for demonstration images. The final gallery uses the three exact native screenshots supplied in assets, replacing earlier reproduced captures. Original PNGs and SHA-256 provenance are in assets/marketplace/sources. Banner copy is PT/EN; the native UI in these screenshots remains Portuguese. The teddy remains branding. Only approved screenshot assets are distributed, not the cat model or private native capture.

This is the FIRST OrcaCloud listing. No Crochet cloud UUID was supplied. Do not copy Box Studio's UUID or mark the listing live without a verified result. Set repository variable ORCACLOUD_PLUGIN_ID after creating and connecting the correct listing. Workflow publication is skipped until configured.

Verification results belong in docs/VALIDATION.md after the tests actually run. Unit/browser tests use isolated host substitutes. The user's native project remains untouched; no new native UI validation is implied.

Release outputs: universal PEP 723 _any.py, ordinary .py, py3-none-any wheel, icons, thumbnail and SHA256SUMS.txt. CI creates a draft after cross-platform verification. Publish the draft only after matching CI succeeds. First manual OrcaCloud upload may use 1.4.0; later automatic cloud releases must increment the version.

Environment limits during preparation: original project outside writable roots; native terminal cannot access GitHub's API and browser-control capability is absent. Work is staged separately. A local Git commit, an archive or prepared workflow is not a remote publication. Check live repository/release/cloud state before reporting completion.
