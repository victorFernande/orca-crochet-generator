# Publicação — padrão Orca Box Studio

Destino: **victorFernande/orca-crochet-generator**, público, branch main, licença MIT. Distribuição inicial preservada: **v1.4.0**. Correção do SDK: **v1.4.1**.

A ficha própria já foi criada: https://cloud.orcaslicer.com/app/plugins/shared-plugins/52180bdf-3492-4c00-88e5-7cd824251e01. Está conectada ao repositório, e ORCACLOUD_PLUGIN_ID contém `52180bdf-3492-4c00-88e5-7cd824251e01`. Não criar outra ficha e não reenviar 1.4.0; publicar as atualizações de versão superior pelo workflow existente. As instruções de primeiro cadastro abaixo são referência histórica.

## GitHub

Execute `Publicar-CrocheStudio.ps1`, na raiz desta entrega, em um PowerShell do usuário com Git/GitHub CLI autenticado. O script verifica a conta, os hashes da entrega e o estado do repositório. Inicializa o Git sem alterar credenciais globais, cria o repositório público quando necessário, faz push sem force e envia a tag.

O CI verifica Python em Windows, Linux e macOS, ponte JS, interface Chromium e o build. Após sucesso, cria um **rascunho** de release com os arquivos oficiais, imagens e SHA256SUMS.txt. O script acompanha o CI e publica o rascunho somente após aprovação. Uma falha interrompe a publicação.

Arquivos de release: `orca_crochet_generator.py`, `orca_crochet_generator_any.py`, wheel, `icon.svg`, `icon.png`, `icon.jpg`, `thumbnail.png` e `SHA256SUMS.txt`. Os pacotes são construídos a partir da tag; as imagens de divulgação ficam em assets/marketplace.

## Primeiro cadastro no OrcaCloud

1. Acesse Plugins → Shared → Create a plugin na sua conta.
2. Nome: **Orca Crochet Studio**. Versão: **1.4.0**. Tipo: **Script**. Plataforma: **Any**. OrcaSlicer mínimo: **2.5.1**, condicionado ao SDK compatível.
3. Envie `dist/orca_crochet_generator_any.py`. Use assets/icon.png como ícone e assets/thumbnail.png como capa, conforme os campos disponíveis.
4. Cole docs/orcacloud/ORCACLOUD_BILINGUAL.md na descrição. Os links de imagens requerem que o repositório já esteja público. Os oito banners 1600×900 estão em assets/marketplace.
5. Tags sugeridas: crochet, amigurumi, texture, surface, modifier, 3d-printing. Use a licença MIT e o endereço do repositório nos campos disponíveis. Marque Public Plugin para aparecer no catálogo e salve.
6. Abra a nova ficha, Edit plugin → GitHub publishing. Conecte **victorFernande/orca-crochet-generator** e copie a Release workflow URL exibida para ESTE plugin.
7. Configure a variável do repositório: `gh variable set ORCACLOUD_PLUGIN_ID --repo victorFernande/orca-crochet-generator --body UUID_DA_NOVA_FICHA`. O UUID é o segmento anterior a /releases nessa URL. Não use o ID do Box Studio.

O primeiro upload manual já cria a versão 1.4.0. Não reenvie a mesma versão pelo workflow: a próxima release automática deve ter versão superior. Se a ficha ainda estiver em versão inferior e estiver conectada antes da publicação da release, o envio OIDC pode usar a release inicial.

## Atualizações automáticas

Atualize as versões do projeto de forma consistente, gere uma tag nova e publique a release após CI. publish-orcacloud.yml exige release.published, id-token:write e a variável da ficha. Sem a variável o job é explicitamente ignorado; nada é enviado a outro plugin.

O publicador usa a API por plugin, verifica SHA-256 do arquivo baixado da release, identidade, versão e CI da tag. Usa OIDC temporário, não grava tokens e anexa recibo após confirmação. A descrição bilíngue também acompanha a release. O ícone continua configurado na ficha.

Referência oficial: https://cloud.orcaslicer.com/wiki/#publish-from-github

## Imagens e descrição

Veja docs/orcacloud/README.md e PREVIEW.html. Mantenha a autoria By @VictorFernande, a identidade verde/dourada e a distinção entre o urso ilustrativo e geometria calculada. O usuário aprovou o exemplo do gato para as imagens desta publicação. Distribua apenas as capturas de demonstração aprovadas, sem a malha 3D ou o projeto privado.
