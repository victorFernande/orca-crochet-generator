# User guide — Orca Crochet Studio 1.4.0

1. Open your model in OrcaSlicer and select the intended plate.
2. Open Crochet Studio. The workspace starts empty.
3. Click **Import / Update active plate**. Only that plate is read.
4. If several objects are listed, select one. All parts of that logical object stay together. There is no all-objects option.
5. Click a surface or use the surface selector. All surfaces means only the selected object's surfaces. Highlighting does not calculate crochet.
6. Press **Preview**. Wait for the indicated phases; the progress bar has no fabricated percentage.
7. Inspect geometry and colors. Changing language retains the preview. Changing the selected surface cancels it and requires a new Preview.
8. Press **Apply**. The approved mesh is added as a copy, preserving the original. If the source changed, reimport and preview again.
9. Inspect slicing, walls and small details before printing.

## Troubleshooting

| Situation | Action |
| --- | --- |
| Empty workspace on opening | Expected; click Import / Update active plate. |
| Empty plate | Select an occupied plate and import again. |
| Multiple listed objects | Choose one before selecting a surface. |
| Apply is disabled | Select a surface and complete Preview without changing the selection. |
| Source object changed | Reimport and generate a new preview. |
| Unsupported paint tree or UV | Use a separate copy with whole-face painting or supported materials. |
| Model exceeds limits | Simplify a copy; the plugin will not silently choose another plate. |

Ten languages: pt, en, es, it, fr, de, ja, ru, cs and zh. Manual language preference overrides host language. Printing profiles are not changed automatically.
