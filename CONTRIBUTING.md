# Contributing

Read AGENTS.md and docs/ARCHITECTURE.md. Use Python 3.12+ and NumPy 1.26+.

```sh
python -m pip install "numpy>=1.26"
python -B -W error scripts/verify_local.py
node scripts/check_workflow.cjs
```

Browser verification additionally needs Node, Playwright and Chromium. Install development tools outside the source tree if preferred; set ORCA_PLAYWRIGHT_MODULE to Playwright's module directory and ORCA_TEST_PYTHON to the selected Python interpreter. Run `node scripts/check_ui.cjs`.

`verify_local.py` isolates AppData and builds without installing. Browser fixtures use a substitute plate SDK, never a user's native project. Test reports remain in ignored test-output/. Cover meaningful behavior changes, especially object isolation, material identity, cancellation and preview reuse. Do not introduce an example model at runtime.

The runtime requires the native Orca SDK. Offline entry points call
`install_test_sdk()` from `tests/sdk_test_support.py` before importing the runtime;
the build smoke check uses its restoring context manager. The helper refuses to
replace an existing native SDK and stores its files in a temporary directory.
Keep this helper out of distributions. `tests/test_sdk_boundary.py` verifies
missing-SDK failure, host namespace preservation and script/wheel contents.

Rebuild releases with `python -B -W error scripts/build_and_install.py --no-install`. Do not manually edit generated dist scripts. See docs/PUBLISHING.md for tags, CI and OrcaCloud.
