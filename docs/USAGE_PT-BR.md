# Guia de uso — Crochê Studio 1.4.0

1. Abra seu modelo no OrcaSlicer e selecione a bandeja correta.
2. Abra o Crochê Studio. A área de trabalho começa vazia.
3. Clique em **Importar / Atualizar bandeja**. Apenas a bandeja ativa será consultada.
4. Havendo vários objetos, escolha um no seletor. Não existe opção Todos os objetos. Todas as partes do escolhido são mantidas.
5. Selecione uma superfície pelo clique na geometria ou pela lista. Todas as superfícies refere-se apenas ao objeto escolhido. O destaque mostra a seleção, sem calcular o crochê.
6. Clique em **Preview**. Aguarde as etapas indicadas; a barra não inventa percentuais.
7. Confira forma e cores. Trocar o idioma mantém a prévia; trocar a superfície cancela o cálculo e exige outro Preview.
8. Clique em **Aplicar**. A malha aprovada é adicionada como cópia e o objeto original permanece no projeto. Se a origem mudou, reimporte e refaça o Preview.
9. Inspecione o fatiamento, paredes e detalhes antes de imprimir.

## Problemas comuns

| Situação | Ação |
| --- | --- |
| Painel vazio ao abrir | É esperado; clique em Importar / Atualizar bandeja. |
| Bandeja vazia | Selecione uma bandeja ocupada e clique novamente. |
| Vários objetos listados | Escolha um antes de selecionar a superfície. |
| Aplicar desabilitado | Escolha superfície e conclua Preview sem mudar a seleção. |
| Origem mudou | Reimporte a bandeja e gere uma nova prévia. |
| Pintura subdividida ou UV não suportado | Use uma cópia com pintura de faces inteiras ou material compatível; mantenha seu original. |
| Projeto acima do limite | Simplifique uma cópia do modelo; não haverá importação silenciosa de outra bandeja. |

Dez idiomas: pt, en, es, it, fr, de, ja, ru, cs e zh. A escolha manual tem prioridade sobre o idioma do host. O plugin não altera automaticamente os perfis de impressão.
