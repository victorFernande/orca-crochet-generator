"""Bilingual 1600x900 cards from approved branding and real isolated UI captures.

MIT artwork template: (c) 2026 Orca Gear Studio, Orca Vase Studio,
Orca Box Studio; adaptation (c) 2026 Victor Fernandes. See LICENSE/NOTICE.md.
"""
from pathlib import Path
import base64
import struct
from html import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/marketplace'
ACCENT = '#15dfae'


def text(x, y, value, size=26, color='#eaf4f0', weight=400, spacing=0, end=False):
    anchor = ' text-anchor="end"' if end else ''
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}"{anchor}>{escape(value)}</text>'


def picture(file, x, y, width, height):
    data = base64.b64encode(Path(file).read_bytes()).decode('ascii')
    return f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{width}" height="{height}" preserveAspectRatio="xMidYMid meet"/>'


def viewer_crop(file, x, y, width, height, box=None):
    """Frame exact captured pixels; never synthesize model details or UI."""
    raw = Path(file).read_bytes()
    iw, ih = struct.unpack('>II', raw[16:24])
    left, top, vw, vh = box or (0, 0, iw, ih)
    data = base64.b64encode(raw).decode('ascii')
    return f'<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="{left} {top} {vw} {vh}" preserveAspectRatio="xMidYMid meet"><defs><clipPath id="crop{x}"><rect x="{left}" y="{top}" width="{vw}" height="{vh}"/></clipPath></defs><image clip-path="url(#crop{x})" href="data:image/png;base64,{data}" width="{iw}" height="{ih}"/></svg>'


def frame(section, pt):
    return ['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">',
            '<style>text{font-family:Segoe UI,Arial,sans-serif}</style>',
            '<defs><radialGradient id="glow"><stop stop-color="#17483e"/><stop offset="1" stop-color="#11191b"/></radialGradient></defs>',
            '<rect width="1600" height="900" fill="#11191b"/>',
            '<ellipse cx="1200" cy="450" rx="660" ry="500" fill="url(#glow)"/>',
            '<path d="M64 112H1536M64 830H1536" stroke="#30443f"/>',
            text(64, 71, 'ORCA CROCHET STUDIO', 25, ACCENT, 700, 3),
            text(1536, 71, section, 18, '#9cb8af', spacing=1.5, end=True),
            text(64, 871, 'SUPERFÍCIES EM CROCHÊ  /  PLUGIN NATIVO DO ORCASLICER' if pt else 'CROCHET SURFACES  /  NATIVE ORCASLICER PLUGIN', 16, '#9cb8af', spacing=1.5),
            text(1536, 854, 'GRATUITO + CÓDIGO ABERTO' if pt else 'FREE + OPEN SOURCE', 14, ACCENT, 600, end=True),
            text(1536, 885, 'By @VictorFernande', 20, weight=600, end=True)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in ('en', 'pt-BR'):
        pt = lang == 'pt-BR'
        def tr(en, br): return br if pt else en
        def write(name, parts):
            (OUT / f'{name}-{lang}.svg').write_text('\n'.join(parts) + '\n</svg>\n', encoding='utf-8', newline='\n')
        p = frame(tr('01 / CROCHET FINISH', '01 / ACABAMENTO EM CROCHÊ'), pt)
        p += [text(64, 209, tr('A NEW TEXTURE. A FAMILIAR WORKFLOW.', 'NOVO ACABAMENTO. FLUXO SIMPLES.'), 20, ACCENT, 600, 1.1),
              text(58, 318, tr('YOUR MODEL.', 'SEU MODELO.'), 75, weight=750),
              text(58, 418, tr('IN CROCHET.', 'EM CROCHÊ.'), 75, ACCENT, 750),
              text(64, 511, tr('Choose the surface. Preview the relief.', 'Escolha a superfície. Confira o relevo.'), 29),
              text(64, 560, tr('Apply a copy inside OrcaSlicer.', 'Aplique uma cópia dentro do OrcaSlicer.'), 28, '#9cb8af'),
              '<rect x="64" y="623" width="602" height="56" rx="28" fill="#19362e" stroke="#2e6b57"/>',
              text(86, 659, tr('SELECT  /  PREVIEW  /  APPLY', 'SELECIONE  /  PREVIEW  /  APLIQUE'), 21, ACCENT, 600),
              text(64, 760, tr('Your original stays in the project.', 'Seu original permanece no projeto.'), 26, weight=600),
              picture(ROOT / 'assets/thumbnail.png', 808, 145, 680, 650),
              text(1505, 805, tr('BRAND ILLUSTRATION · NOT BUNDLED GEOMETRY', 'ILUSTRAÇÃO DA MARCA · NÃO INCLUI O MODELO'), 15, '#9cb8af', end=True)]
        write('01-crochet-studio', p)
        p = frame(tr('02 / SIMPLE WORKFLOW', '02 / FLUXO SIMPLES'), pt)
        p += [text(64, 237, tr('THREE ACTIONS.', 'TRÊS AÇÕES.'), 65, weight=750),
              text(64, 324, tr('ONE FINISH.', 'UM ACABAMENTO.'), 56, ACCENT, 750),
              text(64, 439, tr('01   IMPORT THE ACTIVE PLATE', '01   IMPORTE A BANDEJA ATIVA'), 23, ACCENT, 600),
              text(64, 484, tr('Choose one object if several are listed.', 'Escolha um objeto se houver vários.'), 25, '#9cb8af'),
              text(64, 566, tr('02   SELECT A SURFACE + PREVIEW', '02   SELECIONE A SUPERFÍCIE + PREVIEW'), 21, ACCENT, 600),
              text(64, 611, tr('Calculate only when you click.', 'Calcule somente quando clicar.'), 25, '#9cb8af'),
              text(64, 693, tr('03   APPLY THE APPROVED COPY', '03   APLIQUE A CÓPIA APROVADA'), 23, ACCENT, 600),
              text(64, 738, tr('Inspect the relief before slicing.', 'Confira o relevo antes de fatiar.'), 25, '#9cb8af'),
              picture(OUT / f'source-workspace-{lang}.png', 756, 155, 790, 620),
              text(1536, 803, tr('USER’S CAT EXAMPLE · ACTUAL PLUGIN UI', 'EXEMPLO DO GATO DO USUÁRIO · INTERFACE REAL'), 15, '#9cb8af', end=True)]
        write('02-simple-workflow', p)
        p = frame(tr('03 / BEFORE AND AFTER', '03 / ANTES E DEPOIS'), pt)
        p += [text(64, 237, tr('TEXTURE WHERE', 'TEXTURA ONDE'), 63, weight=750),
              text(64, 323, tr('YOU CHOOSE.', 'VOCÊ ESCOLHER.'), 61, ACCENT, 750),
              text(64, 435, tr('Smooth regions. Material boundaries.', 'Regiões suaves. Limites de material.'), 27),
              text(64, 482, tr('Supported colors stay with the object.', 'As cores suportadas seguem no objeto.'), 25, '#9cb8af'),
              text(64, 590, tr('SUBTLE AMIGURUMI-INSPIRED RELIEF', 'RELEVO SUAVE INSPIRADO EM AMIGURUMI'), 20, ACCENT, 600),
              text(64, 644, tr('2 mm yarn / 0.5 mm relief parameters', 'Parâmetros: fio 2 mm / relevo 0,5 mm'), 24, '#9cb8af'),
              text(64, 752, tr('Review geometry and filament assignments.', 'Confira a geometria e os filamentos.'), 24),
              viewer_crop(OUT / f'source-original-{lang}.png', 770, 178, 366, 530, (175, 180, 430, 570)),
              viewer_crop(OUT / f'source-result-{lang}.png', 1160, 178, 366, 530, (142, 68, 430, 570)),
              text(953, 748, tr('ORIGINAL', 'ORIGINAL'), 20, '#9cb8af', 600, end=True),
              text(1450, 748, tr('CROCHET PREVIEW', 'PRÉVIA DO CROCHÊ'), 20, ACCENT, 600, end=True),
              text(1536, 803, tr('USER’S CAT EXAMPLE · CALCULATED GEOMETRY', 'EXEMPLO DO GATO DO USUÁRIO · GEOMETRIA CALCULADA'), 15, '#9cb8af', end=True)]
        write('03-surface-finish', p)
        p = frame(tr('04 / LOCAL WORKSPACE', '04 / ESPAÇO DE TRABALHO LOCAL'), pt)
        p += [text(64, 242, tr('YOUR WORKSPACE.', 'SEU ESPAÇO.'), tr(58, 68), weight=750),
              text(64, 329, tr('YOUR LANGUAGE.', 'SEU IDIOMA.'), tr(59, 68), ACCENT, 750),
              text(64, 434, tr('Ten offline interface languages.', 'Dez idiomas na interface offline.'), 28),
              text(64, 484, 'PT  EN  ES  IT  FR  DE  JA  RU  CS  ZH', 24, ACCENT, 600),
              text(64, 589, tr('ACTIVE PLATE · ONE LOGICAL OBJECT', 'BANDEJA ATIVA · UM OBJETO LÓGICO'), 22, weight=600),
              text(64, 644, tr('Page or dock. No extra parameter panels.', 'Página ou painel. Sem controles extras.'), 24, '#9cb8af'),
              text(64, 746, tr('Local geometry processing. MIT license.', 'Geometria processada localmente. MIT.'), 25),
              picture(OUT / f'source-selection-{lang}.png', 756, 155, 790, 620),
              text(1536, 803, tr('ACTUAL UI · SELECTION BEFORE PREVIEW', 'INTERFACE REAL · SELEÇÃO ANTES DO PREVIEW'), 16, '#9cb8af', end=True)]
        write('04-local-workspace', p)
    print('Eight editable bilingual SVG cards created.')


if __name__ == '__main__':
    main()
