# Marketplace artwork and description

Four themes, each in Portuguese and English: eight 1600×900 PNGs and eight editable SVGs in assets/marketplace. The charcoal/emerald frame, typography, footer and **By @VictorFernande** credit follow Orca Box Studio. The approved emerald/gold teddy remains the icon and cover.

The teddy is AI-generated brand illustration, not included geometry. At the user's explicit request, the final gallery uses their three exact native screenshots of the korthaarrood cat: original, selected surface and calculated preview. Source PNGs in assets/marketplace/sources are byte-identical to the supplied files, with SHA-256 provenance. Banner copy is bilingual; screenshot UI remains Portuguese. Only screenshot assets are distributed; the source cat mesh and private project capture are excluded. The before/after card frames the original and preview screenshots without synthesizing or retouching model details. No source project is changed and no native dispatch or physical print test is implied.

The shared MIT frame/renderer retains credits for Orca Gear Studio, Orca Vase Studio and Orca Box Studio; see NOTICE.md and LICENSE.

## Reproduce

Use Python 3.12+, NumPy, Node, Playwright and Chromium as development tools. ORCA_PLAYWRIGHT_MODULE selects the Playwright directory, ORCA_TEST_PYTHON selects Python, and ORCA_CHROMIUM_PATH or PLAYWRIGHT_BROWSERS_PATH selects the isolated browser executable/cache. Do not point these tools at the user's browser profile. The supplied screenshot sources are already included; rebuilding the gallery requires no 3D model or native project. The optional capture_marketplace_workspace.cjs tool is for development only; do not overwrite the approved gallery sources with its output.

```sh
python scripts/build_marketplace_artwork.py
node scripts/render_marketplace_artwork.cjs
python scripts/build_marketplace_preview.py
```

To replace the approved captures, run scripts/import_marketplace_captures.py with explicit --original, --selected and --preview PNG paths. That tool validates resolution, copies exact bytes and records provenance.json. UI tests remain separate from these user-supplied native screenshots. The renderer checks text bounding boxes against the canvas. Review the resulting PNGs visually as well.

DESCRIPTION_PT-BR.md and DESCRIPTION_EN.md contain short catalog copy. ORCACLOUD_PT-BR.md, ORCACLOUD_EN.md and ORCACLOUD_BILINGUAL.md contain full descriptions with public image links. PREVIEW.html provides a local bilingual preview. Publish the GitHub repository before pasting the linked images into OrcaCloud. Configure the icon separately in the new listing.

## Intensity documentation — 1.5.0

The descriptions and preview are generated from the PT-BR/EN text in scripts/build_marketplace_preview.py. Update that text and regenerate these files together to keep 0%, 100%, explicit Preview and the support footer consistent. The reported distortion remains a separate case; do not describe it as fixed by intensity control.

Running the generator only writes local documentation. It does not publish a GitHub release or update OrcaCloud. ORCACLOUD_BILINGUAL.md is the source used by the existing release-published workflow; keep these changes for review until publication is explicitly requested. A documentation change alone does not require a new plugin binary, version or upload of 1.5.0.
