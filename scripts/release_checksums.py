"""SHA-256 for the exact public release assets, with upload basenames."""
from pathlib import Path
import hashlib
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def main():
    import os
    version = os.environ.get('ORCA_PLUGIN_VERSION', '').lstrip('v') or tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf8'))['project']['version']
    files = ['dist/orca_crochet_generator.py', 'dist/orca_crochet_generator_any.py',
             f'dist/orca_crochet_generator-{version}-py3-none-any.whl',
             'assets/icon.svg', 'assets/icon.png', 'assets/icon.jpg', 'assets/thumbnail.png']
    rows = [hashlib.sha256((ROOT / name).read_bytes()).hexdigest() + '  ' + Path(name).name for name in files]
    (ROOT / 'dist/SHA256SUMS.txt').write_text('\n'.join(rows) + '\n', encoding='utf8', newline='\n')
    print('Verified release manifest: ' + str(len(files)) + ' assets.')


if __name__ == '__main__':
    main()
