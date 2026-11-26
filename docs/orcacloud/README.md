# Marketplace artwork and description

Four themes, each in Portuguese and English: eight 1600×900 PNGs and eight editable SVGs in assets/marketplace. The charcoal/emerald frame, typography, footer and **By @VictorFernande** credit follow Orca Box Studio. The approved emerald/gold teddy remains the icon and cover.

The teddy is AI-generated brand illustration, not included geometry. At the user's explicit request, UI captures show the korthaarrood cat example in the real Crochet Studio HTML, controller and geometry pipeline with an isolated substitute SDK. Only screenshot assets are distributed; the source cat mesh and private project capture are excluded. The before/after card shows actual calculated geometry. No source project is changed and no native dispatch or physical print test is implied.

The shared MIT frame/renderer retains credits for Orca Gear Studio, Orca Vase Studio and Orca Box Studio; see NOTICE.md and LICENSE.

## Reproduce

Use Python 3.12+, NumPy, Node, Playwright and Chromium as development tools. ORCA_PLAYWRIGHT_MODULE selects the Playwright directory, ORCA_TEST_PYTHON selects Python, and ORCA_CHROMIUM_PATH or PLAYWRIGHT_BROWSERS_PATH selects the isolated browser executable/cache. Do not point these tools at the user's browser profile. ORCA_MARKETPLACE_FIXTURE accepts a separately supplied private fixture with approved demonstration geometry; it is never copied into the repository. Without it, the capture tool uses a synthetic development fixture, which must not replace the approved cat gallery for this release.

```sh
# Set ORCA_MARKETPLACE_FIXTURE to a separately supplied, approved one-plate/one-object 3MF for the cat gallery.
node scripts/capture_marketplace_workspace.cjs
python scripts/build_marketplace_artwork.py
node scripts/render_marketplace_artwork.cjs
python scripts/build_marketplace_preview.py
```

Run the UI tests and artwork capture sequentially: both use ignored test-output fixtures. The renderer checks text bounding boxes against the canvas. Review the resulting PNGs visually as well.

DESCRIPTION_PT-BR.md and DESCRIPTION_EN.md contain short catalog copy. ORCACLOUD_PT-BR.md, ORCACLOUD_EN.md and ORCACLOUD_BILINGUAL.md contain full descriptions with public image links. PREVIEW.html provides a local bilingual preview. Publish the GitHub repository before pasting the linked images into OrcaCloud. Configure the icon separately in the new listing.
