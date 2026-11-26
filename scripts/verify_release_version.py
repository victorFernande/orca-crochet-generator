"""Reject tag/package/source version drift before building a public release."""
from pathlib import Path
import ast
import os
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def constant(file: str, name: str):
    tree = ast.parse((ROOT / file).read_text(encoding='utf8'))
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(target, ast.Name) and target.id == name for target in targets):
            return ast.literal_eval(node.value)
    raise ValueError(f'Missing version constant {name} in {file}')


def main():
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf8'))
    versions = {project['project']['version'], project['tool']['orcaslicer']['plugin']['version'],
                constant('src/crochet_studio/schema.py', 'SCHEMA_VERSION'),
                constant('src/crochet_studio/__init__.py', '__version__')}
    expected = os.environ.get('ORCA_PLUGIN_VERSION', '').removeprefix('v') or project['project']['version']
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[0-9A-Za-z.-]+)?', expected) or versions != {expected}:
        raise ValueError(f'Tag/package/source version mismatch: expected {expected}, found {sorted(versions)}')
    print(f'Release version consistent: {expected}')


if __name__ == '__main__':
    main()
