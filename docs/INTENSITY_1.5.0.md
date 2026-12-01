# Intensity and geometry fidelity — 1.5.0

The page and dock now provide one **Crochet intensity** slider, from 0 to 100%.
100% preserves the previous finish. 20% scales the default 0.5 mm relief
parameter to 0.1 mm; 0% returns the original mesh without refining or displacing
it. Stitch size stays fixed. This controls the relief rather than smoothing,
shrinking or rescaling the source model.

Changing intensity cancels/invalidates the old preview, restores the original
display and disables Apply. It never starts geometry work: click Preview again.
Both UI approval and native controller validation include the intensity.
Changing language preserves intensity, selected surfaces and approved preview.
All ten offline catalogs include the control's label and explanation.

The 3MF export now writes nine significant digits for each float32 coordinate,
instead of four decimal places. Small-preview payloads also keep full float32
coordinates. This avoids rounding tiny edges into the same point and makes
local 3MF round-trips retain coordinates exactly. Faces, units, part grouping,
whole-face painting, sparse material slots and profile isolation are unchanged.
Binary STL already preserved float32 coordinates and retains that behavior.
Exponent notation is allowed by the official [3MF core coordinate type](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md).

This is a precision improvement, not a confirmed explanation or fix for the
user's reported visible distortion. That case needs the affected STL/3MF and
native OrcaSlicer comparison. Unit tests, a substitute SDK and headless browser
checks do not establish native-host or physical-print results.

No native project, installation, profile or desktop/browser window is changed
by this implementation task. Support links remain in the discreet footer and
catalog descriptions. No remote release or OrcaCloud upload is part of the PR.

## Verification

Local verification on 01/12/2026 passed: 100 plugin tests, 15 publisher tests,
Python 3.12.12 build/wheel/smoke, release-version consistency and the seven-asset
SHA-256 manifest. Node workflow checks and headless Chromium/WebGL passed for
page/dock and all ten languages, including keyboard intensity changes, stale
preview cancellation and preserved material colors. The controller tests also
verify synchronous/asynchronous Apply at 0% and 20% without recalculation.

Local tests used isolated AppData and builds used `--no-install`. Native host
validation and physical printing were not executed. Remote CI status is
reported separately in the PR.
