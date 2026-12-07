# Orca Crochet Studio

Dê um acabamento inspirado em crochê aos seus modelos dentro do OrcaSlicer. Importe a bandeja ativa, escolha um objeto e a superfície, calcule o Preview e aplique uma cópia. O original permanece no projeto.

Três botões, controle de intensidade de 0 a 100%, seleção por clique ou lista, cores suportadas preservadas e dez idiomas offline. O processamento da geometria é local.

Na versão 1.5.0, 0% preserva a geometria original, sem refinamento nem deslocamento dos vértices. 100% mantém o acabamento anterior, com Amigurumi orgânico, parâmetro de fio de 2 mm e relevo de 0,5 mm. A intensidade ajusta a proeminência do relevo; o tamanho dos pontos permanece igual.

Depois de mudar a intensidade ou a superfície, gere uma nova prévia em Preview e aguarde a conclusão antes de Aplicar. A prévia anterior é invalidada e Aplicar fica desabilitado. Mover o controle não inicia o cálculo automaticamente.

O relato de distorção no retorno do modelo à bandeja é um caso separado. O controle de intensidade não representa uma correção confirmada daquele caso.

Requer OrcaSlicer com SDK Python compatível com 2.5.1+, Python 3.12+ e NumPy 1.26+. O resultado é relevo geométrico procedural, não fios entrelaçados. Confira o fatiamento e os filamentos. O urso é ilustração da marca; nenhum modelo de exemplo acompanha o plugin.

MIT · By @VictorFernande

## Como usar

1. Importe a bandeja ativa e escolha um objeto, se necessário.
2. Selecione a superfície e ajuste a intensidade de 0 a 100%.
3. Clique em Preview, aguarde a conclusão e confira o resultado.
4. Clique em Aplicar para adicionar a cópia. Se mudar a intensidade ou a superfície, gere uma nova prévia e aguarde a conclusão antes de Aplicar novamente.

![Orca Crochet Studio — 01-crochet-studio](https://raw.githubusercontent.com/victorFernande/orca-crochet-generator/main/assets/marketplace/01-crochet-studio-pt-BR.png)

![Orca Crochet Studio — 02-simple-workflow](https://raw.githubusercontent.com/victorFernande/orca-crochet-generator/main/assets/marketplace/02-simple-workflow-pt-BR.png)

![Orca Crochet Studio — 03-surface-finish](https://raw.githubusercontent.com/victorFernande/orca-crochet-generator/main/assets/marketplace/03-surface-finish-pt-BR.png)

![Orca Crochet Studio — 04-local-workspace](https://raw.githubusercontent.com/victorFernande/orca-crochet-generator/main/assets/marketplace/04-local-workspace-pt-BR.png)

## Limites atuais

Até 64 MiB e dois milhões de faces. Pintura de faces inteiras e slots suportados são preservados; pintura subdividida e materiais UV não suportados são recusados. Sem troca automática dos perfis de impressão.

[GitHub](https://github.com/victorFernande/orca-crochet-generator) · [Releases](https://github.com/victorFernande/orca-crochet-generator/releases)

[Apoiar este projeto](https://buymeacoffee.com/victorfernande)
