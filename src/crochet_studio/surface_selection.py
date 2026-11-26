"""Selectable smooth surfaces, separated at sharp edges and material boundaries."""
from __future__ import annotations

import numpy as np


def assign_surface_regions(meshes) -> list[dict]:
    catalog = []
    next_id = 1
    for part_index, mesh in enumerate(meshes):
        faces = mesh.faces
        edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
        _, inverse, counts = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
        order = np.argsort(inverse, kind='stable')
        starts = np.cumsum(counts) - counts
        start = starts[counts == 2]
        owners = np.tile(np.arange(len(faces)), 3)
        a, b = owners[order[start]], owners[order[start + 1]]
        normals = mesh.compute_face_normals()
        smooth = ((normals[a] * normals[b]).sum(axis=1) >= np.cos(np.deg2rad(50.)))
        smooth &= mesh.triangle_slots[a] == mesh.triangle_slots[b]
        parent = list(range(len(faces)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for left, right in zip(a[smooth].tolist(), b[smooth].tolist()):
            left, right = find(left), find(right)
            if left != right:
                parent[right] = left
        roots = np.fromiter((find(i) for i in range(len(faces))), dtype=np.int32, count=len(faces))
        unique, labels, sizes = np.unique(roots, return_inverse=True, return_counts=True)
        # Largest surface first, for a useful selector on triangulated models.
        rank = np.argsort(-sizes, kind='stable')
        ids = np.empty(len(unique), dtype=np.uint32)
        ids[rank] = np.arange(next_id, next_id + len(unique), dtype=np.uint32)
        mesh.surface_ids = ids[labels]
        for local_index, group in enumerate(rank):
            sid = int(ids[group])
            suffix = f' · superfície {local_index + 1}' if len(unique) > 1 else ''
            catalog.append({'id': sid, 'part_index': part_index, 'name': mesh.name + suffix,
                            'part_name':mesh.name,'region_index':local_index+1,'region_count':len(unique),
                            'faces': int(sizes[group])})
        next_id += len(unique)
    return catalog
