# Guia de uso — Crochê Studio 1.5.0

1. Abra seu modelo no OrcaSlicer e selecione a bandeja correta.
2. Abra o Crochê Studio. A área de trabalho começa vazia.
3. Clique em **Importar / Atualizar bandeja**. Apenas a bandeja ativa será consultada.
4. Havendo vários objetos, escolha um no seletor. Não existe opção Todos os objetos. Todas as partes do escolhido são mantidas.
5. Selecione uma superfície pelo clique na geometria ou pela lista. Todas as superfícies refere-se apenas ao objeto escolhido. O destaque mostra a seleção, sem calcular o crochê.
6. Ajuste a **Intensidade do crochê**, de 0 a 100%. O valor inicial é 100%, que mantém o acabamento anterior. Em 0%, a geometria original é preservada.
7. Clique em **Preview**. Aguarde as etapas indicadas; a barra não inventa percentuais.
8. Confira forma e cores. Depois de mudar a intensidade ou a superfície, gere uma nova prévia em Preview e aguarde a conclusão antes de Aplicar. Trocar o idioma preserva a intensidade, a seleção e a prévia aprovada.
9. Clique em **Aplicar**. A malha aprovada é adicionada como cópia e o objeto original permanece no projeto. Se a origem mudou, reimporte e refaça o Preview.
10. Inspecione o fatiamento, paredes e detalhes antes de imprimir.

## Controle de intensidade

O controle ajusta a proeminência do relevo na superfície escolhida. O tamanho dos pontos permanece igual.

| Intensidade | Resultado |
| --- | --- |
| 0% | Preserva a geometria e a topologia originais, sem refinamento nem deslocamento dos vértices. |
| 20% | Reduz o parâmetro de relevo padrão de 0,5 mm para 0,1 mm, para um acabamento mais sutil. |
| 100% | Mantém o acabamento anterior à introdução do controle, com parâmetro de relevo de 0,5 mm. É o valor inicial. |

Mudar a intensidade não calcula o crochê automaticamente. A mudança cancela ou invalida a prévia anterior, restaura a visualização do original e desabilita **Aplicar**. Clique em **Preview** e aguarde a nova prévia para habilitar Aplicar novamente. Isso também vale ao escolher 0%: Aplicar sempre exige uma prévia aprovada para a intensidade e as superfícies atuais.

Veja [controle de intensidade e fidelidade da geometria](INTENSITY_1.5.0.md) para mais detalhes.

## Problemas comuns

| Situação | Ação |
| --- | --- |
| Painel vazio ao abrir | É esperado; clique em Importar / Atualizar bandeja. |
| Bandeja vazia | Selecione uma bandeja ocupada e clique novamente. |
| Vários objetos listados | Escolha um antes de selecionar a superfície. |
| Aplicar desabilitado | Escolha a superfície e conclua Preview sem mudar a seleção ou a intensidade depois. |
| Intensidade alterada após o Preview | Gere uma nova prévia em Preview e aguarde a conclusão antes de Aplicar. |
| Origem mudou | Reimporte a bandeja e gere uma nova prévia. |
| Pintura subdividida ou UV não suportado | Use uma cópia com pintura de faces inteiras ou material compatível; mantenha seu original. |
| Projeto acima do limite | Simplifique uma cópia do modelo; não haverá importação silenciosa de outra bandeja. |

Dez idiomas: pt, en, es, it, fr, de, ja, ru, cs e zh. A escolha manual tem prioridade sobre o idioma do host. O plugin não altera automaticamente os perfis de impressão.

## Relato de distorção

O relato de distorção ao devolver o modelo à bandeja é um caso separado do controle de intensidade. A preservação de coordenadas na exportação 3MF da 1.5.0 melhora a precisão, mas não confirma a resolução daquele relato. O diagnóstico ainda requer o STL/3MF afetado e uma comparação no OrcaSlicer. Mantenha o original e uma cópia do projeto para essa análise.
