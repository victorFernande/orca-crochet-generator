"""Geometric contracts for subtle relief on the user's imported model."""

from sdk_test_support import install_test_sdk
install_test_sdk()
from pathlib import Path
import base64
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from crochet_studio.crochet_math import amigurumi_cell_displacement, evaluate_organic_displacement
from crochet_studio.mesh_generator import MeshData, modify_imported_mesh
from crochet_studio.schema import DEFAULT_PARAMS, normalize_params
from crochet_studio.studio_engine import subdivide_mesh, mesh_preview, build_studio_meshes


class TestDelicateRelief(unittest.TestCase):
    def test_default_is_low_and_thinner_but_can_be_adjusted(self):
        self.assertLessEqual(DEFAULT_PARAMS['relief_depth_mm'],.5)
        self.assertLessEqual(DEFAULT_PARAMS['yarn_diameter_mm'],2.)
        self.assertEqual(normalize_params({'relief_depth_mm':.15})['relief_depth_mm'],.15)

    def test_stitch_is_continuous_across_rows_and_columns(self):
        t=np.linspace(0,1,2000)
        eps=1e-6
        for a,b,c,d in ((np.full_like(t,eps),t,np.full_like(t,1-eps),t),
                         (t,np.full_like(t,eps),t,np.full_like(t,1-eps))):
            x=amigurumi_cell_displacement(a,b,.5)
            y=amigurumi_cell_displacement(c,d,.5)
            self.assertLess(float(np.max(np.abs(x-y))),1e-4)

    def test_actual_displacement_stays_below_half_a_millimeter(self):
        x,y=np.meshgrid(np.linspace(0,20,61),np.linspace(0,20,61))
        vertices=np.column_stack([x.ravel(),y.ravel(),np.zeros(x.size)])
        cells=np.arange(60*61).reshape(60,61)[:,:60].ravel()
        faces=np.concatenate([np.column_stack([cells,cells+1,cells+62]),
                              np.column_stack([cells,cells+62,cells+61])])
        mesh=MeshData(vertices,faces)
        out=modify_imported_mesh(mesh,normalize_params(),np.ones(len(vertices)))
        distance=np.linalg.norm(out.vertices-mesh.vertices,axis=1)
        self.assertLessEqual(float(distance.max()),.40001)
        self.assertGreater(float(distance.max()),.2)
        np.testing.assert_array_equal(out.faces,mesh.faces)

    def test_v_center_remains_open_between_the_two_strands(self):
        points = np.array([.27, .5, .73])
        heights = amigurumi_cell_displacement(points, np.full(3,.65), .5)
        self.assertGreater(float(min(heights[0],heights[2])-heights[1]), .3)
        self.assertAlmostEqual(float(heights[0]),float(heights[2]),places=6)

    def test_amigurumi_rows_are_shorter_than_the_stitch_width(self):
        p=normalize_params()
        z=np.linspace(0,10,1001)
        vertices=np.column_stack([np.full(len(z),.4),np.zeros(len(z)),z])
        normals=np.tile([0,1,0],(len(z),1))
        original=evaluate_organic_displacement(vertices,normals,p)
        # Default 2mm yarn keeps the 2.3mm horizontal period, with a 1.656mm
        # row, following the reference's approximately 0.72 row/width ratio.
        for delta in ([2.3,0,0],[0,0,1.656]):
            moved=evaluate_organic_displacement(vertices+delta,normals,p)
            np.testing.assert_allclose(moved,original,atol=1e-12)

    def test_adaptive_subdivision_has_no_cracks_and_keeps_budget(self):
        mesh=MeshData([[0,0,0],[10,0,0],[0,2,0],[0,0,1]],
                      [[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
        out=subdivide_mesh(mesh,.35,max_faces=650)
        self.assertGreater(out.face_count,4)
        self.assertLessEqual(out.face_count,650)
        edges=np.sort(np.concatenate([out.faces[:,[0,1]],out.faces[:,[1,2]],out.faces[:,[2,0]]]),axis=1)
        _,counts=np.unique(edges,axis=0,return_counts=True)
        self.assertTrue(np.all(counts==2),'A subdivisão abriu costuras')
        np.testing.assert_array_equal(out.vertices.min(axis=0),mesh.vertices.min(axis=0))
        np.testing.assert_array_equal(out.vertices.max(axis=0),mesh.vertices.max(axis=0))

    def test_distributed_runtime_contains_no_example_model(self):
        from crochet_studio import mesh_generator,plugin_main
        self.assertFalse(hasattr(mesh_generator,'build_sample_bear_meshes'))
        controller=plugin_main.CrochetStudioPageCapability()
        self.assertIsNone(controller._imported_parts)

    def test_original_contact_plane_stays_flat(self):
        mesh=MeshData([[0,0,0],[10,0,0],[0,10,0],[0,0,10]],
                      [[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
        out=build_studio_meshes({'studio_mode':'modifier'},[mesh])[0]
        self.assertGreaterEqual(float(out.vertices[:,2].min()),0.)
        # Original base vertices remain part of the refined mesh.
        np.testing.assert_array_equal(out.vertices[:3],mesh.vertices[:3])

    def test_large_preview_roundtrips_all_coordinates_and_faces(self):
        faces=np.tile([[0,1,2]],(100_001,1))
        mesh=MeshData([[.12345678,0,0],[10,0,0],[0,10,0]],faces)
        preview=mesh_preview([mesh])
        part=preview['meshes'][0]
        self.assertEqual(part['encoding'],'base64-le')
        self.assertFalse(preview['sampled'])
        vertices=np.frombuffer(base64.b64decode(part['vertices']),dtype='<f4').reshape(-1,3)
        restored_faces=np.frombuffer(base64.b64decode(part['faces']),dtype='<u4').reshape(-1,3)
        np.testing.assert_array_equal(vertices,mesh.vertices)
        np.testing.assert_array_equal(restored_faces,mesh.faces)


if __name__=='__main__':unittest.main()
