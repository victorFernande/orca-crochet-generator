# Orca Crochet Studio — Crochê Studio

**Acabamento inspirado em crochê nos seus modelos, dentro do OrcaSlicer.**

[English](../README.md) · [Guia de uso](USAGE_PT-BR.md) · [Releases](https://github.com/victorFernande/orca-crochet-generator/releases)

![Crochê Studio](../assets/marketplace/01-crochet-studio-pt-BR.png)

Importe a bandeja ativa, escolha um objeto e a superfície, calcule o Preview e aplique uma cópia com relevo. O original permanece no projeto. O processamento da geometria funciona localmente.

- Se houver vários objetos, selecione apenas um; suas partes e cores suportadas permanecem juntas.
- Escolha a superfície pelo seletor ou clicando na prévia.
- Ajuste a **Intensidade do crochê** de 0 a 100%. Preview calcula o acabamento somente após o clique, com indicação de etapas reais.
- Aplicar reutiliza a prévia aprovada e verifica se o objeto de origem mudou.
- A interface tem três botões, um controle de intensidade e dez idiomas offline, em página ou painel lateral.

Na versão 1.5.0, **100% mantém o acabamento anterior**, com Amigurumi orgânico, parâmetro de fio de 2 mm e relevo de 0,5 mm. **0% preserva a geometria original**, sem refinamento nem deslocamento dos vértices. Em 20%, o parâmetro de relevo passa a 0,1 mm. O tamanho dos pontos permanece igual; a intensidade ajusta a proeminência do relevo. É uma aproximação geométrica de crochê, não fios fisicamente entrelaçados.

Depois de mudar a intensidade ou a superfície, **gere uma nova prévia em Preview e aguarde a conclusão antes de Aplicar**. A prévia anterior é invalidada, a visualização volta ao original e Aplicar fica desabilitado até a nova prévia ficar pronta. Mover o controle não inicia o cálculo automaticamente. Trocar o idioma preserva a intensidade, a seleção e a prévia aprovada. Consulte [controle de intensidade e fidelidade da geometria](INTENSITY_1.5.0.md).

## Instalação

Use uma versão do OrcaSlicer com o SDK Python usado pela 2.5.1+, Python 3.12+ e NumPy 1.26+. Baixe `orca_crochet_generator_any.py` em [Releases](https://github.com/victorFernande/orca-crochet-generator/releases) e importe/ative em **Arquivo → Plugins**. O arquivo `_any.py` é a distribuição universal para o OrcaCloud. O wheel também está disponível para desenvolvimento.

Consulte [Guia de uso](USAGE_PT-BR.md) e [Publicação](PUBLISHING.md). Uma ficha preparada não significa que o plugin já foi publicado no catálogo.

## Limites

Captura restrita à bandeja ativa; bandejas vazias ou ambíguas geram aviso. Entrada/saída limitadas a 64 MiB e dois milhões de faces. Refinamento até um milhão de faces ou a contagem original se ela for maior. Pintura de faces inteiras e slots suportados são preservados; árvores de pintura subdividida e UV não suportado são recusados. As cores não configuram filamentos físicos. Confira o resultado no fatiamento.

O relato de distorção no retorno do modelo à bandeja é um caso separado. O controle de intensidade e a melhoria de precisão do 3MF não confirmam a resolução desse caso, que ainda precisa ser reproduzido com o modelo afetado.

O urso é a identidade visual, não um modelo de exemplo incluído. A interface abre vazia. Veja [proveniência das imagens](orcacloud/README.md).

MIT © 2026 Victor Fernandes · **By @VictorFernande**.
