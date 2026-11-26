# AI handoff — publication preparation, 2026-11-26

Current functional baseline: 1.4.0. The user reports Crochet Studio working. This publication pass preserves runtime source and the simplified interface; the package description is updated to describe the current workflow.

Read AGENTS.md, README.md, docs/ARCHITECTURE.md and docs/PUBLISHING.md. Source, tests, build scripts, approved branding and public documentation are curated for the new public repository victorFernande/orca-crochet-generator, following Orca Box Studio.

The user requested the korthaarrood cat example for demonstration images. The final gallery uses the three exact native screenshots supplied in assets, replacing earlier reproduced captures. Original PNGs and SHA-256 provenance are in assets/marketplace/sources. Banner copy is PT/EN; the native UI in these screenshots remains Portuguese. The teddy remains branding. Only approved screenshot assets are distributed, not the cat model or private native capture.

This is the FIRST OrcaCloud listing. No Crochet cloud UUID was supplied. Do not copy Box Studio's UUID or mark the listing live without a verified result. Set repository variable ORCACLOUD_PLUGIN_ID after creating and connecting the correct listing. Workflow publication is skipped until configured.

Verification results belong in docs/VALIDATION.md after the tests actually run. Unit/browser tests use isolated host substitutes. The user's native project remains untouched; no new native UI validation is implied.

Release outputs: universal PEP 723 _any.py, ordinary .py, py3-none-any wheel, icons, thumbnail and SHA256SUMS.txt. CI creates a draft after cross-platform verification. Publish the draft only after matching CI succeeds. First manual OrcaCloud upload may use 1.4.0; later automatic cloud releases must increment the version.

Environment limits during preparation: original project outside writable roots; native terminal cannot access GitHub's API and browser-control capability is absent. Work is staged separately. A local Git commit, an archive or prepared workflow is not a remote publication. Check live repository/release/cloud state before reporting completion.
