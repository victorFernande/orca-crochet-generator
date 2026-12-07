# User guide — Orca Crochet Studio 1.5.0

1. Open your model in OrcaSlicer and select the intended plate.
2. Open Crochet Studio. The workspace starts empty.
3. Click **Import / Update active plate**. Only that plate is read.
4. If several objects are listed, select one. All parts of that logical object stay together. There is no all-objects option.
5. Click a surface or use the surface selector. All surfaces means only the selected object's surfaces. Highlighting does not calculate crochet.
6. Set **Crochet intensity**, from 0 to 100%. The initial value is 100%, which keeps the previous finish. At 0%, the original geometry is preserved.
7. Press **Preview**. Wait for the indicated phases; the progress bar has no fabricated percentage.
8. Inspect geometry and colors. After changing the intensity or surface, generate a new Preview and wait for it to finish before clicking Apply. Changing language preserves intensity, selection and the approved preview.
9. Press **Apply**. The approved mesh is added as a copy, preserving the original. If the source changed, reimport and preview again.
10. Inspect slicing, walls and small details before printing.

## Intensity control

The slider adjusts how pronounced the relief is on the selected surface. Stitch size stays fixed.

| Intensity | Result |
| --- | --- |
| 0% | Preserves original geometry and topology, without refinement or vertex displacement. |
| 20% | Scales the default relief parameter from 0.5 mm to 0.1 mm for a subtler finish. |
| 100% | Keeps the finish used before the intensity control was introduced, with a 0.5 mm relief parameter. This is the initial value. |

Changing intensity does not calculate crochet automatically. It cancels or invalidates the previous preview, restores the original display and disables **Apply**. Press **Preview** and wait for the new result to enable Apply again. This also applies at 0%: Apply always requires an approved preview for the current intensity and surfaces.

See [intensity and geometry fidelity](INTENSITY_1.5.0.md) for details.

## Troubleshooting

| Situation | Action |
| --- | --- |
| Empty workspace on opening | Expected; click Import / Update active plate. |
| Empty plate | Select an occupied plate and import again. |
| Multiple listed objects | Choose one before selecting a surface. |
| Apply is disabled | Select a surface and complete Preview without changing the selection or intensity afterwards. |
| Intensity changed after Preview | Generate a new Preview and wait for it to finish before clicking Apply. |
| Source object changed | Reimport and generate a new preview. |
| Unsupported paint tree or UV | Use a separate copy with whole-face painting or supported materials. |
| Model exceeds limits | Simplify a copy; the plugin will not silently choose another plate. |

Ten languages: pt, en, es, it, fr, de, ja, ru, cs and zh. Manual language preference overrides host language. Printing profiles are not changed automatically.

## Distortion report

The reported distortion when returning the model to the plate is a separate case from intensity control. Preserving coordinates in 1.5.0's 3MF export improves precision but does not establish that this case has been fixed. Diagnosis still requires the affected STL/3MF and a comparison in OrcaSlicer. Keep the original model and a project copy for that analysis.
