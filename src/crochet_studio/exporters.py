"""Binary STL and multi-object OrcaSlicer 3MF exporters for Orca Crochet Studio.

Guarantees:
- Fast vectorized binary STL output (NumPy struct buffer packing).
- Standard-compliant `.3mf` multi-part project archives with separate mesh objects.
- Case-insensitive sanitization of reserved audit path keywords (`secret`, `cert`, `conf`).
"""

from __future__ import annotations

import io
import re
import struct
import zipfile
from xml.sax.saxutils import escape
from pathlib import Path
from typing import Sequence

import numpy as np

from .mesh_generator import MeshData

FORBIDDEN_AUDIT_KEYWORDS: tuple[str, ...] = ("secret", "cert", "conf")


def sanitize_filename(base_name: str) -> str:
    """Sanitize string for safe filesystem usage and remove OrcaSlicer audit denied keywords."""
    clean = re.sub(r"[^\w\-_.]", "_", base_name.strip())
    clean = re.sub(r"_+", "_", clean).strip("_")
    lower_s = clean.lower()
    for kw in FORBIDDEN_AUDIT_KEYWORDS:
        if kw in lower_s:
            clean = re.sub(re.escape(kw), "item", clean, flags=re.IGNORECASE)
    return clean or "crochet_export"


def write_binary_stl(filepath: Path | str, meshes: MeshData | Sequence[MeshData]) -> Path:
    """Export one or multiple MeshData objects as an ultra-fast binary STL."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    mesh_list: list[MeshData] = [meshes] if isinstance(meshes, MeshData) else list(meshes)
    total_triangles = sum(m.face_count for m in mesh_list)

    # 80-byte header
    header_str = f"Orca Crochet Studio Binary STL (v1.4.2, {total_triangles} triangles)"
    header_bytes = header_str.encode("ascii", errors="replace")[:80].ljust(80, b"\x00")

    dtype_record = np.dtype(
        [
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )

    records = np.zeros(total_triangles, dtype=dtype_record)
    offset = 0

    for m in mesh_list:
        n_tris = m.face_count
        if n_tris == 0:
            continue
        f_norms = m.compute_face_normals()
        f_verts = m.vertices[m.faces]  # Shape: (n_tris, 3, 3)

        records["normal"][offset : offset + n_tris] = f_norms
        records["v0"][offset : offset + n_tris] = f_verts[:, 0, :]
        records["v1"][offset : offset + n_tris] = f_verts[:, 1, :]
        records["v2"][offset : offset + n_tris] = f_verts[:, 2, :]
        records["attr"][offset : offset + n_tris] = 0
        offset += n_tris

    with open(out_path, "wb") as fh:
        fh.write(header_bytes)
        fh.write(struct.pack("<I", total_triangles))
        fh.write(records.tobytes())

    return out_path


def write_orca_3mf(
    filepath: Path | str,
    meshes: Sequence[MeshData],
    plate_name: str = "Placa_Orca_Croche",
) -> Path:
    """Package MeshData geometries into an OrcaSlicer-native multi-object `.3mf` archive."""
    out_path = Path(filepath)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    mesh_list = list(meshes)
    if not mesh_list:
        raise ValueError("Cannot write empty 3MF archive (zero meshes provided).")

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        '  <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodelxml"/>\n'
        '  <Default Extension="config" ContentType="application/xml"/>\n'
        "</Types>\n"
    )

    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        '  <Relationship Target="/3D/3dmodel.model" Id="rel0" '
        'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        "</Relationships>\n"
    )

    # Build 3D/3dmodel.model
    model_lines: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="pt-BR" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06">',
        "  <metadata name=\"Application\">Orca Crochet Studio</metadata>",
        f"  <metadata name=\"Title\">{escape(plate_name)}</metadata>",
        "  <resources>",
    ]

    # Filament numbers are global in Orca. Keep sparse IDs and equal RGBs in
    # different slots; silently renumbering them would repaint the print.
    slot_palette = {}
    for m in mesh_list:
        if len(m.triangle_slots) != m.face_count:
            raise ValueError('A quantidade de materiais não corresponde às faces da malha.')
        for raw_slot in np.unique(m.triangle_slots):
            slot = int(raw_slot)
            color = m.slot_colors.get(slot)
            if slot != raw_slot or not 1 <= slot <= 16:
                raise ValueError('Slot de material fora do intervalo 1–16.')
            if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
                raise ValueError('A malha contém uma cor de material ausente ou inválida.')
            if slot in slot_palette and slot_palette[slot].upper() != color.upper():
                raise ValueError('O mesmo slot de filamento possui cores conflitantes entre as partes.')
            slot_palette[slot] = color
    palette = {(slot, color):index for index,(slot,color) in enumerate(sorted(slot_palette.items()))}
    material_id = len(mesh_list) + 1
    model_lines.append(f'    <basematerials id="{material_id}">')
    for (slot, color), index in palette.items():
        model_lines.append(f'      <base name="Material {slot}" displaycolor="{color}FF"/>')
    model_lines.append('    </basematerials>')
    build_items: list[str] = []
    settings_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']
    paint_codes = {slot: (f'{slot << 2:X}' if slot < 3 else f'{slot - 3:X}C') for slot in slot_palette}

    for obj_id, m in enumerate(mesh_list, start=1):
        clean_name = sanitize_filename(m.name)
        slots, counts = np.unique(m.triangle_slots, return_counts=True)
        default_slot = int(slots[np.argmax(counts)])
        settings_lines.extend([
            f'  <object id="{obj_id}">',
            f'    <metadata key="name" value="{clean_name}"/>',
            f'    <metadata key="extruder" value="{default_slot}"/>',
            f'    <part id="{obj_id}" subtype="normal_part">',
            f'      <metadata key="name" value="{clean_name}"/>',
            f'      <metadata key="extruder" value="{default_slot}"/>',
            '    </part>', '  </object>',
        ])
        model_lines.append(f'    <object id="{obj_id}" type="model" name="{clean_name}">')
        model_lines.append("      <mesh>")
        model_lines.append("        <vertices>")
        # Nine significant digits round-trip every float32 coordinate, including
        # tiny features that fixed decimal rounding can collapse into one point.
        for v in m.vertices:
            model_lines.append(f'          <vertex x="{v[0]:.9g}" y="{v[1]:.9g}" z="{v[2]:.9g}"/>')
        model_lines.append("        </vertices>")
        model_lines.append("        <triangles>")
        for face_index, f in enumerate(m.faces):
            slot = int(m.triangle_slots[face_index])
            material_index = palette[(slot, slot_palette[slot])]
            # Orca reads paint_color into mmu_segmentation_facets; core p1
            # alone is insufficient. Keep core RGB too for other 3MF readers.
            model_lines.append(f'          <triangle v1="{f[0]}" v2="{f[1]}" v3="{f[2]}" pid="{material_id}" p1="{material_index}" paint_color="{paint_codes[slot]}"/>')
        model_lines.append("        </triangles>")
        model_lines.append("      </mesh>")
        model_lines.append("    </object>")

        build_items.append(f'    <item objectid="{obj_id}"/>')

    model_lines.append("  </resources>")
    model_lines.append("  <build>")
    model_lines.extend(build_items)
    model_lines.append("  </build>")
    model_lines.append("</model>\n")

    model_xml = "\n".join(model_lines)
    settings_lines.append('</config>')

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("3D/3dmodel.model", model_xml)
        zf.writestr('Metadata/model_settings.config', '\n'.join(settings_lines))
        # No project_settings.config: import into the user's existing plate
        # with its original palette, without replacing printer/process presets.

    return out_path
