"""Data-only offline language packs, embedded in the standalone distribution."""
from __future__ import annotations
import json
from pathlib import Path

_BUNDLED_LANGUAGE_PACKS = {}


def _load_packs():
    raw = _BUNDLED_LANGUAGE_PACKS or {p.stem:json.loads(p.read_text(encoding='utf-8'))
                                     for p in Path(__file__).with_name('locales').glob('*.json')}
    packs = {}
    for code, pack in raw.items():
        if (pack.get('code') != code or pack.get('schema_version') != 1 or
                not isinstance(pack.get('translations'), dict) or
                not all(isinstance(k,str) and isinstance(v,str) for k,v in pack['translations'].items())):
            raise ValueError('Invalid offline language pack: ' + code)
        packs[code] = pack
    return dict(sorted(packs.items(), key=lambda item:item[1]['order']))


LANGUAGE_PACKS = _load_packs()
LANGUAGE_METADATA = [{k:p[k] for k in ('code','native_name','direction')} for p in LANGUAGE_PACKS.values()]
TRANSLATIONS = {code:p['translations'] for code,p in LANGUAGE_PACKS.items()}


def normalize_language(value, default='pt'):
    code = str(value or '').strip().lower().replace('_','-')
    if not code:
        return default if default in LANGUAGE_PACKS else 'en'
    return code.split('-')[0] if code.split('-')[0] in LANGUAGE_PACKS else 'en'


def translate(key, language='pt', **values):
    code = normalize_language(language)
    text = TRANSLATIONS.get(code, {}).get(key, TRANSLATIONS['en'].get(key, key))
    for name,value in values.items():
        text = text.replace('{' + name + '}', str(value))
    return text


def error_key(message):
    text = str(message).lower()
    aliases = (
        ('objeto escolhido mudou','error_object_changed'), ('escolha um objeto','error_choose_object'),
        ('identificar a bandeja ativa','error_plate_mapping'), ('distribuição entre bandejas','error_plate_mapping'),
        ('preview', 'error_preview_required'), ('prévia','error_preview_required'), ('bandeja mudou','error_plate_changed'),
        ('escolha a superfície','error_select_surface'), ('vazia','error_empty_plate'),
        ('não contém objetos','error_empty_plate'), ('dentro do orcaslicer','error_host'),
        ('subdividida','error_split_paint'), ('subtriângulos','error_split_paint'), ('16 materiais','error_materials'),
        ('paleta','error_materials'), ('milhão','error_too_large'), ('milhões','error_too_large'), ('mib','error_too_large'),
        ('grande demais','error_too_large'), ('3mf','error_invalid_model'), ('stl','error_invalid_model'),
    )
    key = next((key for term,key in aliases if term in text),'error_generic')
    return key


def localize_error(message, language):
    return message if normalize_language(language) == 'pt' else translate(error_key(message), language)
