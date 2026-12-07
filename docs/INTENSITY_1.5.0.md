# Controle de intensidade / Crochet intensity — 1.5.0

[Português](#português) · [English](#english)

## Português

A página e o painel lateral têm um controle de **Intensidade do crochê**, de 0 a 100%. O valor inicial é **100%**, que mantém o acabamento anterior, com parâmetro de relevo de 0,5 mm. Em **20%**, esse parâmetro passa a 0,1 mm. Em **0%**, a geometria e a topologia originais são preservadas, sem refinamento nem deslocamento dos vértices. O tamanho dos pontos permanece igual.

Depois de mudar a intensidade, **gere uma nova prévia em Preview e aguarde a conclusão antes de Aplicar**. A mudança cancela ou invalida a prévia anterior, restaura a visualização do original e desabilita Aplicar. Mover o controle não inicia o cálculo automaticamente. Aplicar reutiliza apenas a malha aprovada para a mesma requisição, superfícies e intensidade, inclusive em 0%.

Trocar o idioma preserva a intensidade, as superfícies selecionadas e a prévia aprovada. Os rótulos e a explicação do controle estão disponíveis nos dez catálogos offline.

### Precisão da geometria

A exportação 3MF da 1.5.0 grava nove dígitos significativos por coordenada float32, em vez de quatro casas decimais fixas. A transferência de prévias pequenas também mantém as coordenadas completas. Isso evita colapsar arestas muito pequenas por arredondamento e preserva as coordenadas na escrita e leitura local do 3MF. Faces, unidades, agrupamento das partes, pintura de faces inteiras e slots esparsos de materiais são mantidos. O STL binário já preservava essas coordenadas e mantém esse comportamento.

### Relato de distorção

O relato de distorção ao retornar o modelo à bandeja é um caso separado. O controle de intensidade e a melhoria de precisão não confirmam sua resolução. O diagnóstico ainda requer o STL/3MF afetado e uma comparação no OrcaSlicer. Testes unitários, SDK substituto e navegador headless não comprovam resultados no host nativo ou na impressão física.

### Validação registrada

Em 01/12/2026, passaram 100 testes do plugin, 15 do publicador, build/wheel/smoke com Python 3.12.12, verificação de versão e do manifesto SHA-256 de sete artefatos. Os testes Node e Chromium/WebGL cobriram página, painel lateral e dez idiomas, incluindo teclado, cancelamento e cores. As chamadas síncronas e assíncronas de Aplicar em 0% e 20% foram verificadas sem recálculo. Os testes usaram AppData isolado e build com `--no-install`; não houve nova validação nativa ou impressão física nessa rodada.

## English

The page and dock provide one **Crochet intensity** slider, from 0 to 100%.
The initial value is **100%**, which keeps the previous finish with a 0.5 mm
relief parameter. **20%** scales that parameter to 0.1 mm. **0%** preserves the
original geometry and topology, without refinement or vertex displacement.
Stitch size stays fixed; the slider adjusts how pronounced the relief is.

After changing intensity, **generate a new Preview and wait for it to finish
before clicking Apply**. The change cancels or invalidates the previous preview,
restores the original display and disables Apply. Moving the slider does not
start calculation automatically. Apply reuses only the mesh approved for the
same request, surfaces and intensity, including at 0%.
Changing language preserves intensity, selected surfaces and approved preview.
All ten offline catalogs include the control's label and explanation.

### Geometry precision

The 3MF export now writes nine significant digits for each float32 coordinate,
instead of four decimal places. Small-preview payloads also keep full float32
coordinates. This avoids rounding tiny edges into the same point and makes
local 3MF round-trips retain coordinates exactly. Faces, units, part grouping,
whole-face painting, sparse material slots and profile isolation are unchanged.
Binary STL already preserved float32 coordinates and retains that behavior.
Exponent notation is allowed by the official [3MF core coordinate type](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md).

### Distortion report

This is a precision improvement, not a confirmed explanation or fix for the
user's reported visible distortion. That case needs the affected STL/3MF and
native OrcaSlicer comparison. Unit tests, a substitute SDK and headless browser
checks do not establish native-host or physical-print results.

### Recorded validation

Local verification on 01/12/2026 passed: 100 plugin tests, 15 publisher tests,
Python 3.12.12 build/wheel/smoke, release-version consistency and the seven-asset
SHA-256 manifest. Node workflow checks and headless Chromium/WebGL passed for
page/dock and all ten languages, including keyboard intensity changes, stale
preview cancellation and preserved material colors. The controller tests also
verify synchronous/asynchronous Apply at 0% and 20% without recalculation.

Local tests used isolated AppData and builds used `--no-install`. Native host
validation and physical printing were not executed. Remote CI status is
reported separately in the PR.
