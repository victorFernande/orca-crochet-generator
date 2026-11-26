"""Catalog and import one logical instance from the active Orca plate."""
from __future__ import annotations
import hashlib
import io
import json
import posixpath
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET
import zipfile
from .model_import import import_model, MAX_IMPORT_BYTES

PLATE_ERROR = 'Não foi possível identificar a bandeja ativa na cópia do projeto.'
OBJECT_ERROR = 'O objeto escolhido mudou ou não está mais disponível. Atualize a lista de objetos.'


def _tag(element):
    return element.tag.rsplit('}', 1)[-1]


def _children(node, tag):
    return [c for c in node if _tag(c) == tag]


def _metadata(node):
    return {m.get('key'): m.get('value') for m in _children(node, 'metadata')}


def _model_xml(raw, *, index_only=False, keep_ids=None):
    """Scan wrappers without retaining triangles, or retain chosen resources only."""
    stack, object_id = [], None
    for event, node in ET.iterparse(io.BytesIO(raw), events=('start', 'end')):
        tag = _tag(node)
        if event == 'start':
            stack.append(node)
            if tag == 'object':
                object_id = node.get('id', '')
        else:
            if tag in ('vertex', 'triangle') and (index_only or (keep_ids is not None and object_id not in keep_ids)):
                stack[-2].remove(node)
            if tag == 'object':
                if keep_ids is not None and object_id not in keep_ids:
                    stack[-2].remove(node)
                object_id = None
            stack.pop()
    return node


class _PlateArchive:
    def __init__(self, archive, plate_index, require_plate_mapping):
        if not isinstance(plate_index, int) or plate_index < 0:
            raise ValueError(PLATE_ERROR)
        self.archive = archive
        infos = archive.infolist()
        if len(infos) > 2048:
            raise ValueError('O projeto é grande demais para importar esta bandeja.')
        self.names = {i.filename.lower(): i.filename for i in infos}
        if len(self.names) != len(infos):
            raise ValueError(PLATE_ERROR)
        self.visited_bytes, self.read_paths = 0, set()
        self.roots, self.objects = {}, {}
        self.main = '3d/3dmodel.model'
        if '_rels/.rels' in self.names:
            for rel in ET.fromstring(self.read('_rels/.rels')):
                if rel.get('Type', '').endswith('/3dmodel'):
                    self.main = posixpath.normpath(rel.get('Target', '').lstrip('/')).lower()
        settings = ET.fromstring(self.read('metadata/model_settings.config')) if 'metadata/model_settings.config' in self.names else None
        plates = [p for p in settings.iter() if _tag(p) == 'plate'] if settings is not None else []
        if require_plate_mapping and not plates:
            raise ValueError(PLATE_ERROR)
        wanted, identities = None, {}
        if plates:
            selected = [p for p in plates if _metadata(p).get('plater_id') == str(plate_index + 1)]
            if len(selected) != 1:
                raise ValueError(PLATE_ERROR)
            wanted = set()
            for instance in _children(selected[0], 'model_instance'):
                values = _metadata(instance)
                if not values.get('object_id') or not str(values.get('instance_id', '0')).isdigit():
                    raise ValueError(PLATE_ERROR)
                key = values['object_id'] + ':' + str(int(values.get('instance_id', '0')))
                if key in wanted:
                    raise ValueError(PLATE_ERROR)
                wanted.add(key)
                identities[key] = values.get('identify_id', '')
        elif plate_index != 0:
            raise ValueError('A cópia do projeto não informa a distribuição entre bandejas.')
        self.settings_names = {_obj.get('id', ''): _metadata(_obj).get('name', '') for _obj in _children(settings, 'object')} if settings is not None else {}
        root = self.index(self.main)
        build = next((c for c in root if _tag(c) == 'build'), None)
        if build is None:
            raise ValueError('A bandeja não contém objetos.')
        self.entries, matched, occurrences = [], set(), {}
        for item in _children(build, 'item'):
            oid = item.get('objectid', '')
            instance = occurrences.get(oid, 0)
            occurrences[oid] = instance + 1
            key = oid + ':' + str(instance)
            if wanted is not None and key not in wanted:
                continue
            matched.add(key)
            if item.get('printable', '1') == '0':
                continue
            obj = self.objects.get((self.main, oid))
            if obj is None:
                raise ValueError(PLATE_ERROR)
            self.entries.append({'key': key, 'name': self.settings_names.get(oid) or obj.get('name', ''),
                                 'number': len(self.entries) + 1, 'identity': identities.get(key, '')})
        if wanted is not None and matched != wanted:
            raise ValueError(PLATE_ERROR)
        if not self.entries:
            raise ValueError('A bandeja ativa está vazia. Adicione um modelo no OrcaSlicer.')

    def read(self, path):
        if path not in self.names:
            raise ValueError('O projeto contém um componente inválido.')
        if path not in self.read_paths:
            self.visited_bytes += self.archive.getinfo(self.names[path]).file_size
            if self.visited_bytes > 256 * 1024 * 1024:
                raise ValueError('O objeto é grande demais para importar.')
            self.read_paths.add(path)
        raw = self.archive.read(self.names[path])
        if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
            raise ValueError('XML com DTD não é suportado.')
        return raw

    def index(self, path):
        if path not in self.roots:
            if not path.endswith('.model'):
                raise ValueError('O projeto contém um componente inválido.')
            root = self.roots[path] = _model_xml(self.read(path), index_only=True)
            for resource in _children(root, 'resources'):
                self.objects.update({(path, obj.get('id', '')): obj for obj in _children(resource, 'object')})
        return self.roots[path]


def list_plate_objects(capture):
    """Never import meshes or open geometry dependencies to build the catalog."""
    with zipfile.ZipFile(capture['snapshot']) as archive:
        return _PlateArchive(archive, capture['plate_index'], True).entries


def resolve_plate_object(capture, origin):
    entries = list_plate_objects(capture)
    identity = origin.get('object_identity')
    if identity and identity != '0':
        candidates = [e for e in entries if e['identity'] == identity]
    else:
        # A resource key alone can be reassigned by the native exporter.
        signature = [(e['key'], e['name'], e['identity']) for e in entries]
        candidates = [e for e in entries if e['key'] == origin['object_key']] if signature == origin.get('object_catalog') else []
    if len(candidates) != 1:
        raise ValueError(OBJECT_ERROR)
    return candidates[0]['key']


def isolate_plate(data: bytes, plate_index: int, *, require_plate_mapping=False, object_key=None) -> bytes:
    """Keep chosen build instances and all reachable parts and material metadata."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        source = _PlateArchive(archive, plate_index, require_plate_mapping)
        wanted = {e['key'] for e in source.entries}
        if object_key is not None:
            if object_key not in wanted:
                raise ValueError(OBJECT_ERROR)
            wanted = {object_key}
        reachable = set()
        def visit(path, oid, depth=0):
            key = (path, oid)
            if key in reachable:
                return
            source.index(path)
            if depth > 32 or key not in source.objects:
                raise ValueError('O projeto contém um componente inválido.')
            reachable.add(key)
            for components in _children(source.objects[key], 'components'):
                for child in _children(components, 'component'):
                    ref = next((v for k, v in child.attrib.items() if k.rsplit('}', 1)[-1] == 'path'), '')
                    child_path = (posixpath.normpath(ref.lstrip('/')) if ref.startswith('/') else posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))) if ref else path
                    visit(child_path.lower(), child.get('objectid', ''), depth + 1)
        for entry in source.entries:
            if entry['key'] in wanted:
                visit(source.main, entry['key'].split(':')[0])
        result = io.BytesIO()
        with zipfile.ZipFile(result, 'w', zipfile.ZIP_DEFLATED) as output:
            for path in source.roots:
                keep = {oid for p, oid in reachable if p == path}
                model = _model_xml(source.read(path), keep_ids=keep)
                if path == source.main:
                    build = next(c for c in model if _tag(c) == 'build')
                    occurrences = {}
                    for item in list(_children(build, 'item')):
                        oid = item.get('objectid', '')
                        index = occurrences.get(oid, 0)
                        occurrences[oid] = index + 1
                        if oid + ':' + str(index) not in wanted:
                            build.remove(item)
                output.writestr(source.names[path], ET.tostring(model, encoding='utf-8', xml_declaration=True))
            for name in ('_rels/.rels', '[content_types].xml', 'metadata/model_settings.config', 'metadata/project_settings.config'):
                if name in source.names:
                    output.writestr(source.names[name], source.read(name))
        return result.getvalue()


def plate_geometry_digest(meshes) -> str:
    digest = hashlib.sha256()
    for mesh in meshes:
        digest.update(mesh.vertices.tobytes())
        digest.update(mesh.faces.tobytes())
        digest.update(mesh.triangle_slots.tobytes())
        digest.update(json.dumps(mesh.slot_colors, sort_keys=True).encode())
    return digest.hexdigest()


def capture_plate_snapshot(host, storage: Path):
    """Only the native project-copy call runs here, on Orca's UI thread."""
    plater_getter, model_getter = getattr(host, 'plater', None), getattr(host, 'model', None)
    if not callable(plater_getter) or not callable(model_getter):
        raise ValueError('Abra o Crochê Studio dentro do OrcaSlicer para importar da bandeja.')
    plater, model = plater_getter(), model_getter()
    plate_index = int(model.current_plate_index())
    folder = storage / 'captures'
    folder.mkdir(parents=True, exist_ok=True)
    snapshot = folder / ('bandeja-' + uuid.uuid4().hex + '.3mf')
    plater.export_3mf_copy(str(snapshot))
    if int(model.current_plate_index()) != plate_index:
        raise ValueError('A bandeja mudou durante a captura. Importe novamente a bandeja ativa.')
    if not snapshot.is_file():
        raise ValueError('O OrcaSlicer não gerou a cópia da bandeja.')
    if snapshot.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('O projeto é grande demais para importar da bandeja.')
    project_path = str(plater.project_path()) if callable(getattr(plater, 'project_path', None)) else ''
    name = Path(project_path).stem if project_path else 'Modelo_da_bandeja'
    return {'snapshot': snapshot, 'filename': name + '.3mf', 'plate_index': plate_index}


def read_plate_snapshot(capture, check=None, *, object_key=None):
    if check:
        check()
    data = isolate_plate(Path(capture['snapshot']).read_bytes(), capture['plate_index'], require_plate_mapping=True, object_key=object_key)
    if len(data) > MAX_IMPORT_BYTES:
        raise ValueError('O objeto excede 64 MiB; reduza a malha antes de importar.')
    if check:
        check()
    meshes = import_model(data, capture['filename'])
    if check:
        check()
    return meshes, plate_geometry_digest(meshes)


def capture_active_plate(host, storage: Path):
    """Legacy analysis API. Product imports always choose a logical object."""
    capture = capture_plate_snapshot(host, storage)
    meshes, digest = read_plate_snapshot(capture)
    return meshes, capture['filename'], capture['snapshot'], digest, capture['plate_index']
