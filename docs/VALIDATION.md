# Verification — SDK boundary 1.4.1, 2026-11-26

- 89 plugin tests passed (84 existing and five SDK-boundary regressions); 15 publisher tests passed.
- Universal script, wheel and smoke verification passed without installation, Python 3.12.12.
- Chromium/WebGL page and dock passed in ten languages: three buttons, conditional object chooser, active plate/object isolation, explicit Preview, cancellation, approved copy, supported colors retained, no page errors.
- Structural comparison against 7a882e152583b66f3443618bce17a6f8e8543672 confirmed ten unchanged top-level controller definitions after version normalization. Other runtime edits only update version labels.
- Test SDK helper excluded from both distributions; missing SDK fails explicitly and supplied SDK namespaces remain intact.
- Open native project, installed plugin and approved screenshot assets were not changed during verification. No physical printing was performed.
- GitHub CI and the OrcaCloud classification must be confirmed after publishing 1.4.1; local tests do not predict a scanner rating.

## Initial 1.4.0 preparation (historical)

| Check | Result |
| --- | --- |
| Existing plugin tests | 84 passed, Python 3.12.13, warnings treated as errors. |
| Publisher regressions | 15 passed; includes UUID isolation and Unicode description validation. |
| Bundle and wheel build | Passed without installation; generated bundle smoke check passed. |
| JavaScript workflow | Passed: selection does not calculate; Preview explicit; Apply requires approval. |
| Chromium/WebGL interface | Passed in page and dock; ten languages; no page errors; two isolated exports. |
| Source object isolation | Passed: active plate only, one chosen logical object, no geometry before choice, no empty-plate fallback. |
| Preview behavior | Passed: cancellation, stale-result rejection and retained material colors/language changes. |
| Marketplace captures | Three native PNG screenshots supplied by the user: original, selected surface and crochet preview. Source copies are byte-identical by SHA-256. The source 3D model is not distributed. |
| Marketing assets | Eight 1600×900 PNGs and editable SVGs; renderer checked text bounds; images visually reviewed. |
| Runtime source / existing plugin tests | SHA-256 identical to the working 1.4.0 project. |
| Native app / physical printing | Not exercised in this publication pass. The user reports the current plugin working. |
| Remote publication | Not completed during preparation; no live GitHub release or new OrcaCloud listing is implied. |

The host SDK is substituted in offline tests. Windows/Linux/macOS checks are configured in GitHub Actions but remote runs have not yet occurred. Local reports, captured projects and test exports are excluded from the public repository. Geometry was not dispatched to the user's native plate and the installation was not changed.
