"""Write the bilingual listing and a standalone local artwork preview."""
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs/orcacloud'
RAW = 'https://raw.githubusercontent.com/victorFernande/orca-crochet-generator/main/assets/marketplace/'
REPO = 'https://github.com/victorFernande/orca-crochet-generator'
CARDS = ('01-crochet-studio', '02-simple-workflow', '03-surface-finish', '04-local-workspace')


def main():
    DOCS.mkdir(parents=True, exist_ok=True)
    short = {
        'pt-BR': '''# Orca Crochet Studio

Dê um acabamento inspirado em crochê aos seus modelos dentro do OrcaSlicer. Importe a bandeja ativa, escolha um objeto e a superfície, calcule o Preview e aplique uma cópia. O original permanece no projeto.

Três botões, seleção por clique ou lista, cores suportadas preservadas e dez idiomas offline. Acabamento Amigurumi orgânico com parâmetros de fio de 2 mm e relevo de 0,5 mm. O processamento da geometria é local.

Requer OrcaSlicer com SDK Python compatível com 2.5.1+, Python 3.12+ e NumPy 1.26+. O resultado é relevo geométrico procedural, não fios entrelaçados. Confira o fatiamento e os filamentos. O urso é ilustração da marca; nenhum modelo de exemplo acompanha o plugin.

MIT · By @VictorFernande
''',
        'en': '''# Orca Crochet Studio

Give your models a crochet-inspired finish inside OrcaSlicer. Import the active plate, choose one object and a surface, calculate Preview and Apply a copy. Your original stays in the project.

Three action buttons, surface picking by click or list, supported material colors retained and ten offline languages. The organic Amigurumi-inspired finish uses a 2 mm yarn parameter and a 0.5 mm relief parameter. Geometry processing runs locally.

Requires OrcaSlicer with the Python SDK used by 2.5.1+, Python 3.12+ and NumPy 1.26+. The result is procedural geometric relief, not interwoven strands. Inspect slicing and filament assignments. The teddy is brand artwork; no example model is bundled.

MIT · By @VictorFernande
'''}
    rendered = {}
    for lang in ('pt-BR', 'en'):
        pt = lang == 'pt-BR'
        code = 'PT-BR' if pt else 'EN'
        (DOCS / f'DESCRIPTION_{code}.md').write_text(short[lang], encoding='utf8', newline='\n')
        steps = ('## Como usar\n\n1. Importe a bandeja ativa e escolha um objeto, se necessário.\n2. Selecione a superfície e pressione Preview.\n3. Confira o resultado e aplique a cópia.\n'
                 if pt else '## How to use\n\n1. Import the active plate and choose an object if needed.\n2. Select a surface and press Preview.\n3. Inspect the result and apply the copy.\n')
        limits = ('## Limites atuais\n\nAté 64 MiB e dois milhões de faces. Pintura de faces inteiras e slots suportados são preservados; pintura subdividida e materiais UV não suportados são recusados. Sem troca automática dos perfis de impressão.\n'
                  if pt else '## Current limits\n\nUp to 64 MiB and two million faces. Whole-face painting and supported slots are retained; subdivided paint trees and unsupported UV materials are refused. Printing profiles are not changed automatically.\n')
        content = short[lang] + '\n' + steps + '\n'
        for name in CARDS:
            content += f'![Orca Crochet Studio — {name}]({RAW}{name}-{lang}.png)\n\n'
        content += limits + f'\n[GitHub]({REPO}) · [Releases]({REPO}/releases)\n'
        (DOCS / f'ORCACLOUD_{code}.md').write_text(content, encoding='utf8', newline='\n')
        rendered[lang] = content
    bilingual = '## Português\n\n' + rendered['pt-BR'] + '\n---\n\n## English\n\n' + rendered['en']
    assert 100 <= len(bilingual) <= 10000
    (DOCS / 'ORCACLOUD_BILINGUAL.md').write_text(bilingual, encoding='utf8', newline='\n')
    html = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Crochet Studio · Marketplace preview</title><style>
    *{box-sizing:border-box}body{margin:0;background:#11191b;color:#eaf4f0;font:18px Segoe UI,Arial,sans-serif}main{max-width:1250px;margin:auto;padding:38px 26px}nav{display:flex;gap:12px;align-items:center;flex-wrap:wrap}button{padding:12px 24px;border:1px solid #15dfae;border-radius:30px;background:#19362e;color:#eaf4f0;cursor:pointer}h1{font-size:48px;letter-spacing:-1px}p{line-height:1.6;color:#b1c8c0}img{width:100%;display:block;border:1px solid #30443f;border-radius:12px;margin:25px 0}a{color:#15dfae}footer{padding:26px 0;color:#9cb8af}[hidden]{display:none!important}</style><main><nav><strong>ORCA CROCHET STUDIO</strong><button onclick="setLang('pt-BR')">Português</button><button onclick="setLang('en')">English</button></nav>'''
    for lang in ('pt-BR', 'en'):
        description = short[lang].split('\n\n')
        html += f'<section data-lang="{lang}"' + (' hidden' if lang == 'en' else '') + '><h1>Crochet Studio 1.4.0</h1>'
        html += ''.join('<p>' + escape(p) + '</p>' for p in description[1:])
        for name in CARDS:
            html += f'<img src="../../assets/marketplace/{name}-{lang}.png" alt="{escape(name)}" loading="lazy">'
        html += '</section>'
    html += f'<footer>By @VictorFernande · MIT · <a href="{REPO}">GitHub</a></footer></main><script>function setLang(lang){{document.documentElement.lang=lang;document.querySelectorAll("[data-lang]").forEach(el=>el.hidden=el.dataset.lang!==lang);}}</script></html>'
    (DOCS / 'PREVIEW.html').write_text(html, encoding='utf8', newline='\n')
    (DOCS / 'README.md').write_text('''# Marketplace artwork and description

Four themes, each in Portuguese and English: eight 1600×900 PNGs and eight editable SVGs in assets/marketplace. The charcoal/emerald frame, typography, footer and **By @VictorFernande** credit follow Orca Box Studio. The approved emerald/gold teddy remains the icon and cover.

The teddy is AI-generated brand illustration, not included geometry. At the user's explicit request, the final gallery uses their three exact native screenshots of the korthaarrood cat: original, selected surface and calculated preview. Source PNGs in assets/marketplace/sources are byte-identical to the supplied files, with SHA-256 provenance. Banner copy is bilingual; screenshot UI remains Portuguese. Only screenshot assets are distributed; the source cat mesh and private project capture are excluded. The before/after card frames the original and preview screenshots without synthesizing or retouching model details. No source project is changed and no native dispatch or physical print test is implied.

The shared MIT frame/renderer retains credits for Orca Gear Studio, Orca Vase Studio and Orca Box Studio; see NOTICE.md and LICENSE.

## Reproduce

Use Python 3.12+, NumPy, Node, Playwright and Chromium as development tools. ORCA_PLAYWRIGHT_MODULE selects the Playwright directory, ORCA_TEST_PYTHON selects Python, and ORCA_CHROMIUM_PATH or PLAYWRIGHT_BROWSERS_PATH selects the isolated browser executable/cache. Do not point these tools at the user's browser profile. The supplied screenshot sources are already included; rebuilding the gallery requires no 3D model or native project. The optional capture_marketplace_workspace.cjs tool is for development only; do not overwrite the approved gallery sources with its output.

```sh
python scripts/build_marketplace_artwork.py
node scripts/render_marketplace_artwork.cjs
python scripts/build_marketplace_preview.py
```

To replace the approved captures, run scripts/import_marketplace_captures.py with explicit --original, --selected and --preview PNG paths. That tool validates resolution, copies exact bytes and records provenance.json. UI tests remain separate from these user-supplied native screenshots. The renderer checks text bounding boxes against the canvas. Review the resulting PNGs visually as well.

DESCRIPTION_PT-BR.md and DESCRIPTION_EN.md contain short catalog copy. ORCACLOUD_PT-BR.md, ORCACLOUD_EN.md and ORCACLOUD_BILINGUAL.md contain full descriptions with public image links. PREVIEW.html provides a local bilingual preview. Publish the GitHub repository before pasting the linked images into OrcaCloud. Configure the icon separately in the new listing.
''', encoding='utf8', newline='\n')
    print(f'Bilingual listing: {len(bilingual)} characters; local PREVIEW.html created.')


if __name__ == '__main__':
    main()
