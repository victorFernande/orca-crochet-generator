# Controle de intensidade e fidelidade da cópia aplicada

Data: 01/12/2026. Estado: autorizado por Victor em 01/12/2026 para implementação sem controlar o computador.

## Pedido e resultado esperado

Um usuário considera o relevo grosseiro e relata pequena distorção ao retornar
o resultado à bandeja. Victor pediu estudar e tentar implementar melhorias.
Permitir ajustar a proeminência dos pontos sem suavizar ou encolher a forma
original. Investigar a fidelidade da cópia aplicada sem atribuir uma causa ainda
não reproduzida ao relato.

## Abordagens consideradas

1. **Um controle de intensidade (recomendação do implementador).** Varia apenas
   a amplitude do relevo, mantendo o tamanho dos pontos e os três botões.
   Resolve a necessidade de um acabamento sutil com pouca complexidade.
2. **Intensidade e tamanho dos pontos separados.** Oferece mais variação, mas
   adiciona outro controle e exige relacionar o refinamento à frequência do
   padrão para não produzir textura subamostrada. Fica para um pedido posterior.

Não será aplicada suavização global da malha: ela pode reduzir volumes, apagar
detalhes e alterar encaixes. Victor determinou prosseguir com a opção 1 e a melhoria da exportação.

## Comportamento proposto

- Um slider **Intensidade do crochê**, de 0 a 100%, junto da seleção de superfície,
  antes de Preview, tanto em página quanto no painel lateral.
- 100% conserva o acabamento atual (parâmetro de profundidade de 0,5 mm).
  20% corresponde a 0,1 mm; 0% não modifica a geometria. O tamanho dos pontos
  permanece igual. O valor inicial é 100%, por compatibilidade.
- Mover o slider só altera a configuração e invalida/cancela a prévia antiga;
  não dispara cálculo. Aplicar fica indisponível até um novo Preview válido.
- A aprovação da prévia inclui a intensidade, a seleção e o identificador da
  requisição. Resultado antigo, inclusive de worker cancelada, não pode ser
  aplicado depois de alterar a intensidade.
- Trocar idioma preserva intensidade, seleção e prévia. Rótulo, extremos e
  instrução curta serão traduzidos nos dez catálogos offline.
- A forma de base não recebe Laplacian smoothing nem reescala. Superfícies não
  selecionadas, contato com a mesa, partes, cores e IDs continuam protegidos.

## Investigação de fidelidade e alteração proposta no exportador

O caminho assíncrono de Aplicar reutiliza a malha aprovada, sem recalcular.
Ele escreve **3MF**, mesmo quando o arquivo de origem era STL. A escrita atual
arredonda coordenadas para quatro casas decimais.

Ensaio offline realizado em 01/12/2026, sobre elipsoide sintético fechado de
40 x 30 x 50 mm, com deslocamento espacial não inteiro. Após refinamento:
550.912 triângulos em cada uma das três intensidades. Resultados:

| Profundidade | Máximo deslocamento dos vértices originais | Máxima distância por vértice após escrita/leitura 3MF |
| --- | --- | --- |
| 0,10 mm | 0,079695 mm | 0,000087619 mm |
| 0,25 mm | 0,199238 mm | 0,000086575 mm |
| 0,50 mm | 0,398476 mm | 0,000088286 mm |

Nos três casos, as faces permaneceram idênticas na escrita/leitura, todas as
arestas tinham duas faces incidentes e a fonte permaneceu intacta. O valor
medido nos vértices originais não é um limite universal para qualquer modelo.

O arredondamento observado é pequeno demais para explicar uma deformação
visível neste ensaio. Melhorar a serialização para que as coordenadas float32
da prévia retornem exatamente ao ler o 3MF, sem mudar unidade, transformações,
pintura, agrupamento ou perfis. Essa melhoria de precisão **não** será descrita
como correção comprovada da distorção relatada.

Para concluir o diagnóstico do relato real, obter o STL/3MF afetado, a versão do
OrcaSlicer e a identificação da região deformada. Comparar entrada, prévia,
3MF enviado e cópia carregada no host. Não publicar o modelo do usuário.

## Preservação e escopo

Manter importação explícita da bandeja ativa e de um objeto lógico, seletor
condicional, três botões, Preview explícito, workers/GEOMETRY_LOCK, SDK na
principal e rejeição de resultados obsoletos. Manter rodapé discreto de apoio e
dez idiomas. Não reintroduzir fallback do SDK, geradores, exemplos embutidos ou
dependências de rede. Não instalar, reiniciar o Orca, alterar perfis ou mexer no
projeto aberto durante os testes offline.

Há alterações locais de outra tarefa de apoio/publicação na fonte Git
preparada (metadados em evolução para 1.4.2). Não sobrescrever esses arquivos.
Após aprovação, confirmar novamente fonte, versão e estado remoto, e isolar a
implementação preservando essas alterações antes de escolher a próxima versão.

## Critérios de aceitação

- 100% reproduz a geometria atual; reduzir a intensidade reduz proporcionalmente
  o deslocamento; 0% preserva geometria, faces e materiais originais.
- Seleções e regiões protegidas continuam fixas; não há mutação da entrada.
- Alterar intensidade invalida a prévia tanto na UI quanto na autorização do
  backend, inclusive durante cálculo e após conclusão.
- Coordenadas e faces da malha aprovada sobrevivem exatamente ao 3MF; pintura,
  slots esparsos, partes e transformações continuam cobertos por regressões.
- Verificar página/painel lateral, dez idiomas, teclado e preservação do rodapé.
- Executar suítes existentes e build/wheel/smoke sem instalação. CI e validação
  nativa são estados distintos. Não afirmar que a distorção do usuário está
  resolvida sem reproduzir e validar seu caso.

## Situação desta entrega

Implementação autorizada. Ver o plano e docs/INTENSITY_1.5.0.md para o comportamento e a verificação. Nenhuma instalação ou publicação faz parte desta tarefa.
