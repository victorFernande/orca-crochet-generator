"""Copy three explicitly approved native screenshots without changing pixels."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import struct

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/marketplace/sources'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('original', 'selected', 'preview'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    images = {}
    for name in ('original', 'selected', 'preview'):
        path = getattr(args, name)
        raw = path.read_bytes()
        if raw[:8] != b'\x89PNG\r\n\x1a\n':
            raise ValueError(f'{name}: expected a PNG screenshot')
        width, height = struct.unpack('>II', raw[16:24])
        if width < 1000 or height < 600:
            raise ValueError(f'{name}: insufficient screenshot resolution')
        images[name] = {'sourceFile':path.name,'file':f'cat-{name}.png',
                        'width':width,'height':height,'sha256':hashlib.sha256(raw).hexdigest()}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, info in images.items():
        target = OUT / info['file']
        if getattr(args, name).resolve() != target.resolve():
            shutil.copyfile(getattr(args, name), target)
        assert hashlib.sha256(target.read_bytes()).hexdigest() == info['sha256']
    report = {'source':'native OrcaSlicer screenshots supplied by the user',
              'approvedForMarketing':True,'interfaceLanguage':'pt',
              'originalPixelsUnchanged':True,'source3DModelDistributed':False,
              'images':images}
    (OUT / 'provenance.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8', newline='\n')
    print('Imported three exact native screenshots; SHA-256 verified.')


if __name__ == '__main__':
    main()
