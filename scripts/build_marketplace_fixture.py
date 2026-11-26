"""Original procedural artwork fixture; development only, never bundled."""
from pathlib import Path
import io
import os
import sys
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))
from sdk_test_support import install_test_sdk
install_test_sdk()
for tag in (f'cp{sys.version_info.major}{sys.version_info.minor}', 'cp312'):
    packages = Path(os.environ.get('APPDATA', '')) / 'OrcaSlicer/python/packages' / tag
    if packages.is_dir():
        sys.path.insert(0, str(packages))
import numpy as np
from mesh_fixtures import _uv_ellipsoid
from crochet_studio.exporters import write_orca_3mf


def main():
    study = _uv_ellipsoid((0, 0, 19), (15, 11, 19), 'Studio study', 1, '#15DFAE', n_u=48, n_v=32)
    study.triangle_slots = np.where(study.vertices[study.faces].mean(axis=1)[:, 2] > 9, 1, 2).astype(np.int32)
    study.slot_colors = {1: '#15DFAE', 2: '#EFB063'}
    other = _uv_ellipsoid((70, 0, 8), (6, 6, 8), 'Other object', 3, '#6B8D88')
    target = ROOT / 'test-output/fixture.3mf'
    write_orca_3mf(target, [study, other])
    raw = target.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as source, zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as out:
        config = ET.fromstring(source.read('Metadata/model_settings.config'))
        plate = ET.SubElement(config, 'plate')
        ET.SubElement(plate, 'metadata', key='plater_id', value='1')
        for object_id in (1, 2):
            instance = ET.SubElement(plate, 'model_instance')
            for key, value in [('object_id', str(object_id)), ('instance_id', '0'), ('identify_id', str(100 + object_id))]:
                ET.SubElement(instance, 'metadata', key=key, value=value)
        for name in source.namelist():
            out.writestr(name, ET.tostring(config) if name == 'Metadata/model_settings.config' else source.read(name))
    print('Created original procedural artwork fixture; no user model was read.')


if __name__ == '__main__':
    main()
