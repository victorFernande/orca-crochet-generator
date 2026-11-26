"""Tests for crochet stitch mathematical displacement models, PCHIP spline interpolation,
and FDM support-free overhang angle slope clamping.
"""

from __future__ import annotations

from sdk_test_support import install_test_sdk
install_test_sdk()

import os
import math
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Ensure OrcaSlicer embedded Python packages (numpy) are on sys.path
_CP_TAG = f"cp{sys.version_info.major}{sys.version_info.minor}"
if sys.platform == "win32":
    _ORCA_BASE = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")) / "OrcaSlicer"
elif sys.platform == "darwin":
    _ORCA_BASE = Path.home() / "Library" / "Application Support" / "OrcaSlicer"
else:
    _ORCA_BASE = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")) / "OrcaSlicer"

for _cand in (_ORCA_BASE / "python" / "packages" / _CP_TAG, _ORCA_BASE / "python" / "packages" / "cp312"):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import numpy as np

from crochet_studio.crochet_math import (
    basketweave_displacement,
    cable_knit_displacement,
    clamp_support_free_slopes,
    evaluate_crochet_displacement,
    jersey_displacement,
    pchip_monotone_spline,
)


class TestCrochetMathAndOverhangs(unittest.TestCase):
    def test_01_pchip_monotone_spline_no_overshoot(self) -> None:
        z_pts = np.array([0.0, 40.0, 80.0, 120.0])
        r_pts = np.array([40.0, 60.0, 50.0, 45.0])
        z_eval = np.linspace(0.0, 120.0, 200)

        r_eval = pchip_monotone_spline(z_pts, r_pts, z_eval)
        self.assertEqual(len(r_eval), 200)
        self.assertAlmostEqual(r_eval[0], 40.0, places=3)
        self.assertAlmostEqual(r_eval[-1], 45.0, places=3)
        self.assertLessEqual(np.max(r_eval), 60.01)
        self.assertGreaterEqual(np.min(r_eval), 39.99)

    def test_02_stitch_displacements_shapes_and_periodicity(self) -> None:
        n_theta = 48
        n_z = 60
        theta_1d = np.linspace(0.0, 2.0 * np.pi, n_theta, endpoint=False)
        z_1d = np.linspace(0.0, 100.0, n_z)
        theta_grid, z_grid = np.meshgrid(theta_1d, z_1d)

        # 1. Jersey
        disp_j = jersey_displacement(theta_grid, z_grid, n_u=20, n_v=24, height=100.0, relief_depth=2.0)
        self.assertEqual(disp_j.shape, (n_z, n_theta))
        self.assertLessEqual(np.max(disp_j), 3.5)
        self.assertGreaterEqual(np.min(disp_j), -3.5)

        # 2. Cable
        disp_c = cable_knit_displacement(theta_grid, z_grid, n_u=20, n_v=24, height=100.0, relief_depth=2.5)
        self.assertEqual(disp_c.shape, (n_z, n_theta))
        self.assertGreater(np.max(disp_c), 1.0)

        # 3. Basketweave
        disp_b = basketweave_displacement(theta_grid, z_grid, n_u=16, n_v=16, height=100.0, relief_depth=2.0)
        self.assertEqual(disp_b.shape, (n_z, n_theta))

    def test_03_clamp_support_free_slopes(self) -> None:
        rows, cols = 50, 40
        dz = 2.0
        # Create an intentionally steep synthetic displacement
        steep = np.zeros((rows, cols), dtype=float)
        steep[20:30, :] = 15.0  # huge 15mm jump over 1 step -> slope ~ 7.5 (>> tan(46°))

        clamped = clamp_support_free_slopes(steep, dz=dz, max_slope_deg=46.0)
        diff_z = np.diff(clamped, axis=0)
        max_measured_slope = np.max(np.abs(diff_z)) / dz
        max_allowed_slope = math.tan(math.radians(46.0)) + 0.05

        self.assertLessEqual(
            max_measured_slope,
            max_allowed_slope,
            f"Overhang slope {max_measured_slope:.3f} exceeded safe FDM limit {max_allowed_slope:.3f}",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
