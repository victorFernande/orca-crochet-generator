# Orca Crochet Studio

Dê um acabamento inspirado em crochê aos seus modelos dentro do OrcaSlicer. Importe a bandeja ativa, escolha um objeto e a superfície, calcule o Preview e aplique uma cópia. O original permanece no projeto.

Três botões, controle de intensidade de 0 a 100%, seleção por clique ou lista, cores suportadas preservadas e dez idiomas offline. O processamento da geometria é local.

Na versão 1.5.0, 0% preserva a geometria original, sem refinamento nem deslocamento dos vértices. 100% mantém o acabamento anterior, com Amigurumi orgânico, parâmetro de fio de 2 mm e relevo de 0,5 mm. A intensidade ajusta a proeminência do relevo; o tamanho dos pontos permanece igual.

Depois de mudar a intensidade ou a superfície, gere uma nova prévia em Preview e aguarde a conclusão antes de Aplicar. A prévia anterior é invalidada e Aplicar fica desabilitado. Mover o controle não inicia o cálculo automaticamente.

O relato de distorção no retorno do modelo à bandeja é um caso separado. O controle de intensidade não representa uma correção confirmada daquele caso.

Requer OrcaSlicer com SDK Python compatível com 2.5.1+, Python 3.12+ e NumPy 1.26+. O resultado é relevo geométrico procedural, não fios entrelaçados. Confira o fatiamento e os filamentos. O urso é ilustração da marca; nenhum modelo de exemplo acompanha o plugin.

MIT · By @VictorFernande

[Apoiar este projeto](https://buymeacoffee.com/victorfernande)
