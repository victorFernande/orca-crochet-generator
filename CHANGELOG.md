# Changelog

## 1.5.0 — 2026-12-01

### Português

- Controle de intensidade do crochê de 0 a 100%, na página e no painel lateral, nos dez idiomas. 100% mantém o acabamento anterior; 0% preserva a geometria original. Alterar intensidade exige novo Preview antes de Aplicar.
- Coordenadas float32 preservadas exatamente no retorno local do 3MF e na transferência da prévia, sem arredondamento fixo que possa colapsar detalhes pequenos. Mantidos cores, materiais, partes e perfis.
- A distorção visual relatada por um usuário ainda precisa ser reproduzida com o modelo afetado; esta melhoria de precisão não comprova a resolução daquele caso.

### English

- Added a 0–100% crochet intensity control to page and dock in all ten languages. 100% preserves the previous finish; 0% keeps original geometry. Changing intensity requires a new Preview before Apply.
- Preserved float32 coordinates exactly through local 3MF round-trips and preview transfer, avoiding fixed rounding that can collapse tiny features. Colors, materials, parts and profiles remain preserved.
- A user's reported visible distortion still needs reproduction with the affected model; this precision improvement does not establish that case as fixed.

## 1.4.2 — 2026-12-01

### Português

Adicionado o link opcional “Apoiar este projeto” no rodapé da aba e do painel lateral, nos dez idiomas. O navegador abre somente após clique; se não abrir, o endereço fica disponível para copiar. Mantidos os modelos, os cálculos e as configurações.

### English

Added the optional “Support this project” link to the page and dock footer in all ten languages. The browser opens only after a click; if it cannot open, the address remains available to copy. Models, calculations and settings are preserved.

### Español

Añadido el enlace opcional “Apoyar este proyecto” al pie de la pestaña y del panel lateral en los diez idiomas. El navegador se abre solo al hacer clic; si falla, se muestra la dirección para copiarla. Se conservan modelos, cálculos y ajustes.

### Italiano

Aggiunto il link facoltativo “Sostieni questo progetto” nel piè di pagina della scheda e del pannello nei dieci idiomi. Il browser si apre solo dopo un clic; in caso di errore, compare l’indirizzo da copiare. Modelli, calcoli e impostazioni sono preservati.

### Français

Ajout du lien facultatif « Soutenir ce projet » en bas de l’onglet et du panneau dans les dix langues. Le navigateur ne s’ouvre qu’après un clic ; en cas d’échec, l’adresse reste disponible à copier. Modèles, calculs et réglages sont conservés.

### Deutsch

Optionaler Link „Dieses Projekt unterstützen“ in der Fußzeile von Registerkarte und Seitenleiste, in allen zehn Sprachen. Der Browser öffnet sich nur nach einem Klick; bei einem Fehler wird die Adresse zum Kopieren angezeigt. Modelle, Berechnungen und Einstellungen bleiben erhalten.

### 日本語

タブとサイドパネルの下部に、任意の支援リンクを全10言語で追加しました。クリックした場合のみブラウザーを開きます。開けない場合はコピー用のアドレスを表示します。モデル、計算、設定は維持されます。

### Русский

Добавлена необязательная ссылка «Поддержать проект» внизу вкладки и боковой панели на всех десяти языках. Браузер открывается только по нажатию; при ошибке адрес доступен для копирования. Модели, расчёты и настройки сохранены.

### Čeština

Do zápatí karty a bočního panelu byl přidán volitelný odkaz „Podpořit tento projekt“ ve všech deseti jazycích. Prohlížeč se otevře jen po kliknutí; při chybě se zobrazí adresa ke zkopírování. Modely, výpočty a nastavení zůstávají zachovány.

### 简体中文

在标签页和侧边栏底部新增可选的项目支持链接，提供全部十种语言。仅在点击后打开浏览器；若无法打开，将显示可复制的网址。模型、计算和设置保持不变。

## 1.4.1 — 2026-11-26

- Removed the embedded test SDK from the distributed runtime. The plugin imports the native OrcaSlicer SDK directly; offline tests and build checks explicitly supply their own substitute from tests/.
- Added regressions for missing SDK, unchanged host namespaces, safe offline injection and exclusion of test substitutes from scripts and wheels.
- Preserved native import, object/surface selection, Preview/Apply, geometry, colors, background workers and all ten languages. Runtime changes outside SDK loading are version labels only.
- The existing Crochet Studio listing and UUID remain the publication target. The 1.4.0 release is preserved.

## 1.4.0 — first public distribution prepared 2026-11-26

- Current workflow: explicit active-plate import, one-object choice when needed, surface selection, Preview and Apply approved copy.
- Ten offline languages; page/dock views; background geometry with progress, cancellation and source revalidation.
- Whole-face material painting and sparse color slot preservation; clear refusals for unsupported input.
- Public repository preparation, bilingual guides, eight marketplace cards and approved teddy branding.
- CI creates draft releases after cross-platform verification; OrcaCloud OIDC uses the new listing's own UUID and may update the bilingual description.
- Runtime source is unchanged from the working 1.4.0 baseline. See docs/VALIDATION.md for verification scope and remote-publication status.

## Historical development notes

The notes below describe earlier stages and their validation status at that time.

## 1.1.0 — 2026-11-25

- Preserva os avanços da outra IA: Amigurumi, mapeamento orgânico, seleção por partes e 3MF para envio de várias partes/cores.
- Unifica versão do manifesto, pacote, schema e build.
- Corrige exportação/envio que aplicavam relevo enquanto a prévia ainda mostrava o original.
- Divide cascas desconectadas em cada objeto de um 3MF e limita a 256 partes selecionáveis.
- Sincroniza reset, seleções e máscara Z; bloqueia ações sem prévia atual e sinaliza falhas de importação preservando o modelo anterior.
- Atualiza documentação de retomada e testes de regressão. Instalação desta candidata e validação nativa continuam pendentes.

## 1.0.1 — 2026-11-23

- Integra a identidade do ursinho ao ícone nativo, bundle, wheel e assets do marketplace.
- Conecta o modificador STL/3MF ao controlador, materiais, máscara de altura, subdivisão e exportação.
- Troca a simulação de prévia por WebGL2 da malha real e remove indicadores fixos de consumo e suportes.
- Conecta a bridge JavaScript oficial e as callbacks do painel lateral.
- Corrige controles do perfil, furo de drenagem, pratinho e fileiras degeneradas da parede interna.
- Adiciona proteção de materiais não selecionados, XML escapado e validação dos parâmetros e nomes de presets.
- Prepara documentação PT-BR/EN, CI, publicador e regressões adicionais.

Validação nativa e publicação permanecem pendentes, conforme `docs/VALIDACAO.md`.
