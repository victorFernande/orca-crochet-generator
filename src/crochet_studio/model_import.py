"""Importação STL/3MF em memória; componentes, unidades e materiais explícitos."""
from __future__ import annotations

import io
import json
import posixpath
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

import numpy as np

from .mesh_generator import MeshData

MAX_IMPORT_BYTES = 64 * 1024 * 1024
MAX_IMPORT_FACES = 2_000_000


def _whole_face_paint(attributes: dict[str, str]) -> int | None:
    """Read an unsplit Orca/Prusa paint leaf (low nibble first).

    TriangleSelector/FacetsAnnotation, Orca build f92a7c06. A nonzero
    split count needs a subdivision tree, which must not be flattened.
    """
    values = {v.upper() for k, v in attributes.items() if _local(k) in ('paint_color', 'mmu_segmentation') and v}
    if not values:
        return None
    if len(values) != 1:
        raise ValueError('3MF com anotações de pintura conflitantes.')
    code = values.pop()
    if not re.fullmatch(r'[0-9A-F]{1,3}', code):
        raise ValueError('Dados de pintura 3MF inválidos.')
    first = int(code[-1], 16)
    if first & 3:
        raise ValueError('Este modelo contém pintura subdividida ainda não compatível. O original foi preservado.')
    state = first >> 2
    if state == 3:
        if len(code) != 2:
            raise ValueError('Pintura 3MF fora do intervalo de 16 materiais suportados.')
        state = int(code[0], 16) + 3
    elif len(code) != 1:
        raise ValueError('Dados de pintura 3MF inválidos.')
    if state > 16:
        raise ValueError('Pintura 3MF fora do intervalo de 16 materiais suportados.')
    return state or None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _matrix(value: str | None) -> np.ndarray:
    if not value:
        return np.eye(4)
    a = np.asarray([float(x) for x in value.split()], dtype=float)
    if a.size != 12 or not np.all(np.isfinite(a)):
        raise ValueError("Transformação 3MF inválida.")
    out = np.eye(4)
    out[:3, :3] = a[:9].reshape(3, 3).T
    out[:3, 3] = a[9:]
    return out


def _weld(triangles: np.ndarray, name: str) -> MeshData:
    vertices, inverse = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    return MeshData(vertices, inverse.reshape(-1, 3), name)


def split_connected_components(mesh: MeshData, max_parts: int = 32) -> list[MeshData]:
    """Split disconnected shells in a mesh into separate selectable MeshData parts."""
    n_verts = len(mesh.vertices)
    faces = mesh.faces
    if len(faces) == 0 or n_verts == 0:
        return [mesh]

    parent = list(range(n_verts))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, c in faces.tolist():
        ra, rb, rc = find(a), find(b), find(c)
        if ra != rb:
            parent[rb] = ra
        if ra != rc:
            parent[rc] = ra

    face_roots = [find(int(a)) for a in faces[:, 0]]
    groups: dict[int, list[int]] = {}
    for idx, root in enumerate(face_roots):
        groups.setdefault(root, []).append(idx)

    if len(groups) <= 1:
        return [mesh]

    ordered = sorted(groups.values(), key=len, reverse=True)
    if len(ordered) > max_parts:
        merged_tail = [fi for grp in ordered[max_parts - 1:] for fi in grp]
        ordered = ordered[: max_parts - 1] + [merged_tail]

    parts: list[MeshData] = []
    for i, f_indices in enumerate(ordered, start=1):
        sub_faces = faces[f_indices]
        used, inverse = np.unique(sub_faces, return_inverse=True)
        part = MeshData(mesh.vertices[used], inverse.reshape(-1, 3), f"{mesh.name}_Parte_{i}")
        part.triangle_slots = mesh.triangle_slots[f_indices].copy()
        used_slots = set(int(s) for s in np.unique(part.triangle_slots))
        part.slot_colors = {s: col for s, col in mesh.slot_colors.items() if s in used_slots}
        if not part.slot_colors and mesh.slot_colors:
            first_slot = int(part.triangle_slots[0])
            part.slot_colors = {first_slot: next(iter(mesh.slot_colors.values()))}
        parts.append(part)
    return parts


def import_stl(data: bytes, name: str) -> list[MeshData]:
    count = struct.unpack_from("<I", data, 80)[0] if len(data) >= 84 else 0
    if count and 84 + count * 50 == len(data):
        if count > MAX_IMPORT_FACES:
            raise ValueError("STL excede 2 milhões de triângulos; simplifique a malha.")
        record = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attr", "<u2")])
        triangles = np.frombuffer(data, dtype=record, count=count, offset=84)["vertices"]
    else:
        try:
            text = data.decode("ascii")
            coords = re.findall(r"\bvertex\s+([^\s]+)\s+([^\s]+)\s+([^\s]+)", text, re.I)
            if not text.lstrip().lower().startswith("solid") or not coords or len(coords) % 3:
                raise ValueError()
            if len(coords) // 3 > MAX_IMPORT_FACES:
                raise ValueError()
            triangles = np.asarray(coords, dtype=np.float32).reshape(-1, 3, 3)
        except (UnicodeError, ValueError):
            raise ValueError("STL inválido, truncado ou acima do limite de triângulos.") from None
    result = _weld(triangles, name)
    result.triangle_slots = np.ones(result.face_count, dtype=np.int32)
    result.slot_colors = {1: "#00BFA5"}
    return split_connected_components(result)


def import_3mf(data: bytes) -> list[MeshData]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ValueError("Arquivo 3MF inválido.") from None
    with archive:
        infos = archive.infolist()
        if len(infos) > 2048 or sum(x.file_size for x in infos) > 256 * 1024 * 1024:
            raise ValueError("3MF excede o limite de conteúdo descompactado.")
        names = {x.filename.lower(): x.filename for x in infos}
        roots: dict[str, ET.Element] = {}
        for key, entry in names.items():
            if key.endswith(".model"):
                raw = archive.read(entry)
                if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
                    raise ValueError("XML com DTD não é suportado.")
                roots[key] = ET.fromstring(raw)
        main = "3d/3dmodel.model"
        # OPC package relationship is authoritative when present.
        if "_rels/.rels" in names:
            rels = ET.fromstring(archive.read(names["_rels/.rels"]))
            for rel in rels:
                if rel.get("Type", "").endswith("/3dmodel"):
                    main = posixpath.normpath(rel.get("Target", "").lstrip("/")).lower()
        if main not in roots:
            raise ValueError("3MF sem modelo principal válido.")
        objects: dict[tuple[str, str], ET.Element] = {}
        palettes: dict[tuple[str, str], list[str]] = {}
        for path, root in roots.items():
            for child in root:
                if _local(child.tag) != "resources":
                    continue
                for resource in child:
                    if _local(resource.tag) == "object":
                        objects[path, resource.get("id", "")] = resource
                    elif _local(resource.tag) in ("basematerials", "colorgroup"):
                        palettes[path, resource.get("id", "")] = [
                            (c.get("displaycolor") or c.get("color") or "#00BFA5")[:7] for c in resource
                        ]
        # Orca/Bambu assigns extruders to volumes in model_settings.config.
        volume_slots: dict[str, int] = {}
        volume_names: dict[str, str] = {}
        for config in ("metadata/model_settings.config", "metadata/slic3r_pe_model.config"):
            if config in names:
                settings = ET.fromstring(archive.read(names[config]))
                for obj in settings.iter("object"):
                    for part in [obj, *obj.findall("part"), *obj.findall("volume")]:
                        for meta in part.findall("metadata"):
                            if meta.get("key") == "name" and meta.get("value"):
                                volume_names[part.get("id", obj.get("id", ""))] = meta.get("value", "")
                            if meta.get("key") == "extruder":
                                slot = int(meta.get("value", "1"))
                                if 1 <= slot <= 16:
                                    volume_slots[part.get("id", obj.get("id", ""))] = slot
                                else:
                                    raise ValueError("3MF com slot de material fora do intervalo 1–16.")
        filament_colors: list[str] = []
        config = names.get("metadata/project_settings.config")
        if config:
            try:
                settings = json.loads(archive.read(config))
                colors = settings.get("filament_colour", []) if isinstance(settings, dict) else []
                if isinstance(colors, list):
                    filament_colors = [c[:7] if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?", c)
                                       else "" for c in colors[:16]]
            except (ValueError, UnicodeError):
                pass  # Optional slicer palette; core geometry/materials remain authoritative.
        parts: list[MeshData] = []
        material_ids: dict[tuple[str, str, int], int] = {}
        total_faces = 0

        def visit(path: str, oid: str, transform: np.ndarray, chain: set[tuple[str, str]],
                  inherited_slot: int = 1, inherited_name: str = "") -> None:
            nonlocal total_faces
            key = (path, oid)
            if key in chain or len(chain) > 32:
                raise ValueError("3MF com componentes cíclicos ou profundidade excessiva.")
            obj = objects.get(key)
            if obj is None:
                raise ValueError("Componente 3MF não encontrado.")
            object_slot = volume_slots.get(oid, inherited_slot)
            object_name = obj.get("name") or volume_names.get(oid) or inherited_name
            mesh_node = next((c for c in obj if _local(c.tag) == "mesh"), None)
            if mesh_node is not None:
                v_node = next((c for c in mesh_node if _local(c.tag) == "vertices"), None)
                f_node = next((c for c in mesh_node if _local(c.tag) == "triangles"), None)
                if v_node is None or f_node is None:
                    raise ValueError("Malha 3MF sem vértices ou triângulos.")
                total_faces += len(f_node)
                if total_faces > MAX_IMPORT_FACES or len(v_node) > MAX_IMPORT_FACES * 3:
                    raise ValueError("3MF excede 2 milhões de triângulos.")
                vertices = np.asarray([[float(v.get(a, "nan")) for a in ("x", "y", "z")] for v in v_node])
                vertices = vertices @ transform[:3, :3].T + transform[:3, 3]
                faces = np.asarray([[int(f.get(a, "-1")) for a in ("v1", "v2", "v3")] for f in f_node])
                if np.linalg.det(transform[:3, :3]) < 0:
                    faces = faces[:, [0, 2, 1]]
                part = MeshData(vertices, faces, object_name or f"Parte_{len(parts) + 1}")
                colors: dict[int, str] = {}
                slots: list[int] = []
                for f in f_node:
                    painted_slot = _whole_face_paint(f.attrib)
                    pid = f.get("pid", obj.get("pid", ""))
                    pi = int(f.get("p1", obj.get("pindex", "0")))
                    if any(f.get(p, str(pi)) != str(pi) for p in ("p2", "p3")):
                        raise ValueError("Gradientes por vértice não são suportados; use partes por material.")
                    material_key = (path, pid, pi)
                    palette = palettes.get((path, pid), [])
                    if pid and not palette:
                        raise ValueError("Propriedade de material 3MF não suportada.")
                    if palette and not 0 <= pi < len(palette):
                        raise ValueError("Índice de material 3MF inválido.")
                    if painted_slot is not None:
                        native_color = filament_colors[painted_slot - 1] if painted_slot <= len(filament_colors) else ''
                        core_color = palette[pi] if palette else ''
                        if native_color and core_color and native_color.upper() != core_color.upper():
                            raise ValueError('3MF com cores conflitantes entre pintura e paleta core.')
                        color = native_color or core_color
                        if not color:
                            raise ValueError('3MF pintado sem uma paleta de filamentos válida.')
                        slot = painted_slot
                        if slot in colors and colors[slot].upper() != color.upper():
                            raise ValueError('3MF com cores conflitantes no mesmo slot de pintura.')
                        colors[slot] = color
                    elif palette:
                        if not 0 <= pi < len(palette):
                            raise ValueError("Índice de material 3MF inválido.")
                        if material_key not in material_ids:
                            material_ids[material_key] = len(material_ids) + 1
                        slot = material_ids[material_key]
                        if slot > 16:
                            raise ValueError("3MF com mais de 16 materiais explícitos.")
                        colors[slot] = palette[pi]
                    else:
                        slot = object_slot
                        color = filament_colors[slot - 1] if slot <= len(filament_colors) else ""
                        colors[slot] = color or ("#00BFA5" if slot == 1 else "#FFB74D")
                    slots.append(slot)
                part.triangle_slots = np.asarray(slots, dtype=np.int32)
                part.slot_colors = colors
                parts.append(part)
            for node in obj:
                if _local(node.tag) != "components":
                    continue
                for c in node:
                    ref = next((v for k, v in c.attrib.items() if _local(k) == "path"), "")
                    child_path = (posixpath.normpath(ref.lstrip("/")) if ref.startswith("/")
                                  else posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))) if ref else path
                    visit(child_path.lower(), c.get("objectid", ""), transform @ _matrix(c.get("transform")),
                          chain | {key}, object_slot, object_name)

        root = roots[main]
        units = {"micron": .001, "millimeter": 1., "centimeter": 10., "inch": 25.4, "foot": 304.8, "meter": 1000.}
        if root.get("unit", "millimeter") not in units:
            raise ValueError("Unidade 3MF não suportada.")
        scale = np.diag([units[root.get("unit", "millimeter")]] * 3 + [1.])
        build = next((c for c in root if _local(c.tag) == "build"), None)
        if build is None:
            raise ValueError("3MF sem build.")
        for item in build:
            if item.get("printable", "1") != "0":
                visit(main, item.get("objectid", ""), scale @ _matrix(item.get("transform")), set())
        if not parts:
            raise ValueError("3MF não contém objetos imprimíveis.")
        # Each 3MF object can contain several disconnected shells, including when
        # the document already has other objects. Keep every shell selectable.
        selectable = [component for part in parts for component in split_connected_components(part)]
        if len(selectable) > 256:
            raise ValueError("3MF excede 256 partes selecionáveis; simplifique os componentes.")
        return selectable


def import_model(data: bytes, filename: str) -> list[MeshData]:
    if len(data) > MAX_IMPORT_BYTES:
        raise ValueError("Arquivo excede o limite de 64 MiB.")
    suffix = filename.rsplit(".", 1)[-1].lower()
    if suffix == "3mf":
        return import_3mf(data)
    if suffix == "stl":
        return import_stl(data, filename.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0])
    raise ValueError("Selecione um arquivo STL ou 3MF.")
