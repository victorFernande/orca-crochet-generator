# SDK boundary review — 2026-11-26

## Scope and finding S1

This review addresses the High finding shown by OrcaCloud for Crochet Studio
1.4.0: “Reads or changes other plugins or the plugin system”. The published
report cites universal-script lines 3028, 3029, 3030 and 3032. Those lines create
`orca.host`, `orca.host.ui`, `orca.host.preset` and `orca.host.plugin` as
`types.ModuleType` objects inside the fallback for a failed `import orca`.

The existing host path imports the native SDK without executing that fallback.
No evidence was found in those four lines of editing another plugin's files.
Nevertheless, a test double does not belong in the distributed runtime: a missing
or incompatible host SDK should be reported instead of manufacturing its API.
This is a review of that boundary, not a complete security audit of OrcaSlicer or
the plugin's native bridge and file operations.

## Decision and implementation

The runtime now imports `orca` directly. It does not catch import failure to
construct a substitute or change the host namespaces. The substitute is in
`tests/sdk_test_support.py`, loaded explicitly by offline entry points and the
restoring smoke-check context. It refuses to replace a native SDK already present
in the process and gives offline checks temporary storage.

The tests directory is outside the bundler MODULE_ORDER and wheel package list.
Regression checks inspect the resulting scripts and every Python module in the
wheel to ensure that no test substitute is included and no code assigns to the
`orca` namespace. This removes the reported behavior rather than renaming or
concealing the declarations from the scanner.

## Behavior preservation

All ten top-level controller function/class definitions are structurally unchanged
after normalizing the release-version literal. The only other runtime changes
are version labels in the schema, package, UI and STL header. Geometry, material
IDs, transforms, workers, cancellation, object choice, surface selection, preview
reuse, native dispatch and the three-button interface are unchanged.

Five new regressions cover failure without SDK, preservation of a supplied host
SDK, refusal to replace native SDK objects, restoration after offline injection,
and distribution contents. The 84 existing tests and 15 publisher tests passed.
Build/smoke verification and Chromium/WebGL page/dock checks passed with ten
languages, explicit Preview, approved-copy Apply and retained colors.

Offline tests do not establish behavior in every native OrcaSlicer build. The
installed 1.4.0 plugin and the user's open project were not modified. The revised
package is 1.4.1; the public 1.4.0 release remains intact. The post-publication
OrcaCloud classification must be verified on the listing rather than inferred
from these checks.
