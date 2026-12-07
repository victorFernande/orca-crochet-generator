# Orca Crochet Studio

**Crochet-inspired relief for your models, inside OrcaSlicer.**

[Português](docs/README_PT-BR.md) · [User guide](docs/USAGE_EN.md) · [Guia de uso](docs/USAGE_PT-BR.md) · [Releases](https://github.com/victorFernande/orca-crochet-generator/releases)

![Orca Crochet Studio](assets/marketplace/01-crochet-studio-en.png)

Import the active plate, choose one object and its surface, calculate Preview, then Apply a textured copy. The original object stays in the project. No external service is needed for geometry processing.

## What it does

- Imports one logical object with its parts, transforms and supported material colors. A chooser appears only when the active plate contains multiple objects.
- Lets you select a smooth surface by clicking the preview or using the surface selector.
- Lets you adjust **Crochet intensity** from 0 to 100%, then calculates crochet only when you press **Preview**. Changing the surface or intensity cancels or invalidates the previous preview.
- Applies the approved preview as a new copy after checking that the source object is still the same.
- Offers page and dock views, with ten offline interface languages: Portuguese, English, Spanish, Italian, French, German, Japanese, Russian, Czech and Chinese.

The interface has three action buttons and one **Crochet intensity** slider (0–100%). 100% keeps the previous Amigurumi-inspired finish, with a 2 mm yarn parameter and a 0.5 mm relief parameter; 20% scales relief to 0.1 mm and 0% preserves the original geometry. Stitch size stays fixed. These describe a procedural relief, rather than physically interwoven strands.

## Install

Use an OrcaSlicer build with the Python plugin SDK used by 2.5.1+; Python 3.12+ and NumPy 1.26+ are required. Download `orca_crochet_generator_any.py` from [Releases](https://github.com/victorFernande/orca-crochet-generator/releases), then import and activate it through **File → Plugins**. The universal script is the OrcaCloud upload file. A wheel is also supplied for development.

The public [OrcaCloud listing](https://cloud.orcaslicer.com/app/plugins/shared-plugins/52180bdf-3492-4c00-88e5-7cd824251e01) is connected to this repository. Release publishing is documented in [Publishing](docs/PUBLISHING.md).

## Use

1. Select the plate containing your model and click **Import / Update active plate**.
2. If several objects are listed, choose just one. Its parts remain together.
3. Select the surface to texture, or choose all surfaces of that object.
4. Set **Crochet intensity** (0–100%). The initial value, 100%, keeps the previous finish; 0% preserves the original geometry.
5. Press **Preview**, wait for completion and inspect the calculated geometry.
6. Press **Apply** to add the approved copy to the plate. After any surface or intensity change, generate a new Preview and wait for it to finish before clicking Apply. Review slicing before printing.

The plugin opens empty. Opening it, reopening it or changing language does not import a project or calculate geometry. Changing a surface or the intensity invalidates the previous preview; click Preview again before Apply. Changing language preserves the intensity and approved geometry. See [intensity and geometry fidelity](docs/INTENSITY_1.5.0.md).

![Select, preview and apply](assets/marketplace/02-simple-workflow-en.png)

## Limits

Active-plate capture must be available through the host SDK. Ambiguous or empty plates are refused instead of importing a different plate. Input/output limits are 64 MiB and two million faces; refinement is limited to one million faces, or the existing face count for a denser source. Whole-face painting and supported material slots are retained; subdivided paint trees and unsupported UV materials are refused. Slot colors do not guarantee that a physical filament is loaded. The finish changes geometry and does not guarantee support-free printing or a printable result for every source mesh.

The reported distortion when returning a model to the plate is a separate case. The intensity control and improved 3MF coordinate precision do not establish that this case has been fixed; it still needs reproduction with the affected model.

## Development

```sh
python -m pip install "numpy>=1.26"
python -B -W error scripts/verify_local.py
node scripts/check_workflow.cjs
```

Browser checks use Playwright and Chromium as development tools. See [Contributing](CONTRIBUTING.md), [Architecture](docs/ARCHITECTURE.md) and [AI handoff](docs/HANDOFF_IA.md). Verification uses isolated host substitutes and does not install the plugin or touch an open native project.

The distributed plugin requires the native `orca` SDK and never constructs a replacement SDK. Offline tests supply their own substitute from `tests/`; it is excluded from both scripts and wheels. See the [1.4.1 SDK boundary review](docs/SECURITY_SDK_1.4.1.md).

Tagged commits run tests on Windows, Linux and macOS and create a draft GitHub release. Publication to OrcaCloud uses GitHub OIDC after the new listing has been connected; see [Publishing](docs/PUBLISHING.md).

## Artwork and license

The teddy bear is branding artwork, not a bundled sample model or a promise of identical generated geometry. Marketing screenshots are the three exact native OrcaSlicer captures supplied by the user for the cat example (korthaarrood). Their original PNG pixels are preserved. Banner copy is bilingual; the captured interface stays in Portuguese. The source model is not distributed. See [artwork provenance](docs/orcacloud/README.md).

MIT © 2026 Victor Fernandes. By **@VictorFernande**. See [LICENSE](LICENSE) and [NOTICE](NOTICE.md).
