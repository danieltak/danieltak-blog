---
title: "Conventional Commits na prática: mensagens úteis para pessoas e ferramentas"
date: '2026-12-12T10:12:20-03:00'
tags: ["Git", "Conventional Commits", "Automação"]
categorias: ["Programação"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Aprenda a escrever Conventional Commits, escolher tipo e escopo, usar uma skill para propor mensagens e validá-las sem perder o contexto."
disableShare: false
disableHLJS: false
hideSummary: false
searchHidden: false
ShowReadingTime: true
ShowBreadCrumbs: true
ShowPostNavLinks: true
ShowWordCount: true
ShowRssButtonInSectionTermList: true
UseHugoToc: true
cover:
    image: images/conventional-commits/commits-para-changelog.png
    alt: "Cartões de commits passam por um pipeline e se transformam em um changelog e etiquetas de versão"
    caption: "Ilustração gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
    responsiveImages: true
editPost:
    URL: "https://github.com/danieltak/danieltak-blog/blob/master/content"
    Text: "Sugerir Alterações"
    appendFilePath: true
---

`ajustes`, `correções finais`, `agora vai`. Essas mensagens dizem pouco quando alguém tenta descobrir, seis meses depois, por que uma linha mudou. O diff mostra **o que** foi alterado; uma boa mensagem registra a intenção e o impacto da mudança.

**Conventional Commits** acrescenta uma estrutura pequena à mensagem de commit para que ela seja legível por pessoas e analisável por ferramentas. A convenção nasceu a partir do formato usado pelo Angular e chegou à [especificação Conventional Commits 1.0.0][spec]. As duas referências são próximas, mas não idênticas: o Angular mantém regras próprias e mais rígidas, enquanto a especificação define uma base que cada projeto pode adaptar.

## A anatomia de um Conventional Commit

A forma geral é esta:

```text
<type>[escopo opcional][! opcional]: <descrição>

[corpo opcional]

[rodapé(s) opcional(is)]
```

Um exemplo curto já é válido:

```text
fix(carrinho): impede total negativo ao aplicar cupom
```

- `fix` é o **tipo** da mudança.
- `carrinho` é o **escopo**, uma parte do sistema afetada.
- o texto depois de `: ` é a **descrição** curta.

![Diagrama que separa a mensagem fix, o escopo carrinho e a descrição do commit](/posts/images/conventional-commits/anatomia-mensagem.png)

*Ilustração gerada por IA.*

O tipo e a descrição são obrigatórios. O escopo, o corpo e os rodapés são opcionais. A especificação exige os dois-pontos seguidos por um espaço; `fix: corrige cálculo` é válido, enquanto `fix - corrige cálculo` não segue o formato.

Esse prefixo não substitui uma descrição decente. `fix: ajustes` pode passar por uma configuração permissiva e continuar sem ajudar ninguém. Eu prefiro escrever a consequência observável da mudança: `fix(checkout): preserva endereço ao voltar para o carrinho`.

## Como escolher o tipo do commit

A especificação atribui significado especial a três situações:

| Forma | Intenção | Relação usual com SemVer |
| --- | --- | --- |
| `fix:` | corrige um defeito | `PATCH` |
| `feat:` | adiciona uma funcionalidade | `MINOR` |
| `!` ou `BREAKING CHANGE:` | introduz uma mudança incompatível | `MAJOR` |

Essa relação combina com o [Versionamento Semântico][semver], mas não aumenta uma versão por mágica. Uma ferramenta de release precisa estar configurada para interpretar os commits, e o projeto precisa ter uma API pública à qual o versionamento se aplique.

### Tipos adicionais dependem do projeto

Outros tipos são permitidos. Uma configuração comum, herdada da convenção do Angular e usada pelo `@commitlint/config-conventional`, inclui:

| Tipo | Quando usar |
| --- | --- |
| `docs` | muda apenas documentação |
| `refactor` | reorganiza o código sem corrigir um defeito nem adicionar comportamento |
| `perf` | melhora desempenho |
| `test` | adiciona ou corrige testes |
| `build` | muda o sistema de build ou dependências |
| `ci` | muda a integração ou entrega contínua |
| `style` | muda formatação sem alterar comportamento |
| `chore` | faz uma tarefa de manutenção que não cabe nos tipos anteriores |
| `revert` | reverte uma mudança anterior |

Essa tabela é uma convenção útil, não uma lista universal imposta pela especificação. O Angular atual, por exemplo, aceita `build`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor` e `test` em seu repositório, mas não inclui `chore` e `style` em sua lista. Uma equipe também pode criar um tipo próprio, desde que documente como as ferramentas devem tratá-lo.

> A especificação define a estrutura da mensagem. O projeto ainda precisa definir seu vocabulário e como cada tipo afeta changelog e versão.

Na dúvida entre `fix` e `refactor`, pergunte se o comportamento observável estava errado. Se estava, use `fix`. Se o comportamento foi preservado e a estrutura interna mudou, use `refactor`. Se o commit faz as duas coisas, talvez haja duas mudanças independentes esperando para serem separadas.

## O escopo deve localizar a mudança

O escopo é um substantivo entre parênteses que dá contexto ao tipo:

```text
feat(relatorios): exporta resultado em CSV
fix(parser): aceita linha vazia no fim do arquivo
docs(api): documenta limite de requisições
```

Escolha nomes que continuem reconhecíveis no histórico: um módulo, pacote, serviço ou domínio do produto. Em um monorepo, `web`, `api` e `mobile` podem ser úteis; num serviço menor, `auth`, `pagamentos` e `cache` talvez expliquem melhor a mudança.

Não transforme o escopo num depósito para número de tarefa, nome de pessoa e fase da Lua. A especificação espera que ele descreva uma seção do código. Referências como `Closes #123` ficam melhores no rodapé.

## A descrição resume; o corpo explica

Uma descrição boa completa a frase “este commit...”. Em português, gosto de usar verbo no presente, minúscula inicial e sem ponto final:

```text
feat(busca): adiciona filtro por período
```

Isso é uma escolha editorial, não uma exigência da especificação. O importante é manter consistência e descrever uma mudança concreta. Mensagens como `update code`, `wip` e `misc fixes` só transferem o trabalho de interpretação para quem ler o histórico.

### Quando usar o corpo

Quando o título não comportar o motivo ou a consequência, use o corpo. Separe-o do cabeçalho com uma linha em branco:

```text
fix(sessao): renova token antes da janela de expiração

Requisições longas podiam terminar depois de o token expirar e recebiam 401.
A renovação antecipada preserva a sessão durante o envio desses arquivos.

Refs: #418
```

O código já mostra que a condição mudou. O corpo guarda o contexto que não aparece no diff. Ele também pode registrar alternativas descartadas, limitações conhecidas ou instruções de migração. Não precisa narrar cada arquivo tocado como se fosse um boletim de ocorrência.

## Como indicar uma mudança incompatível

Uma mudança incompatível pode ser marcada com `!` logo antes dos dois-pontos:

```text
feat(api)!: remove campo legado da resposta de pedidos
```

Também pode ser descrita num rodapé iniciado por `BREAKING CHANGE:`, inclusive em um commit cujo tipo não seja `feat`:

```text
refactor(config)!: substitui arquivo INI por YAML

BREAKING CHANGE: instalações existentes precisam converter app.ini para
app.yaml antes da atualização.
```

O `!` chama atenção no cabeçalho. O rodapé oferece espaço para explicar o impacto e a migração. Eu usaria os dois quando consumidores precisarem tomar uma ação; economizar duas linhas aqui costuma custar uma investigação bem mais longa depois.

O corpo continua opcional quando há rodapé. O que não pode faltar é a linha em branco que separa essas partes da descrição.

## Commits convencionais não consertam commits confusos

Uma convenção organiza a mensagem, mas não decide o tamanho correto da mudança. Este cabeçalho anuncia duas intenções:

```text
feat(login): adiciona recuperação de senha e corrige expiração da sessão
```

Se as alterações puderem ser aplicadas e revertidas separadamente, dois commits deixam o histórico mais útil:

```text
feat(login): adiciona recuperação de senha
fix(sessao): corrige expiração durante upload
```

Nem toda alteração grande pode ser dividida sem produzir estados intermediários quebrados. O critério prático é manter em um commit o que forma uma unidade lógica verificável. Conventional Commits funciona melhor quando o próprio commit também tem uma intenção clara.

## Use uma skill para propor Conventional Commits

Uma **skill** reúne instruções reutilizáveis para um agente. Em vez de explicar a convenção toda vez, o repositório pode guardar como escolher tipos e escopos, quais evidências inspecionar e qual saída produzir. O Codex carrega skills do projeto em `.agents/skills/` e permite invocá-las pelo nome com `$`.

Crie o arquivo `.agents/skills/conventional-commit/SKILL.md`:

```markdown
---
name: conventional-commit
description: Proponha mensagens de Conventional Commit para mudanças deste
  repositório. Use quando pedirem para escrever ou revisar uma mensagem de commit.
---

# Conventional Commit

1. Leia `git status --short`, `git diff --cached` e as mensagens recentes do projeto.
2. Identifique a intenção da mudança sem inferir comportamento que o diff não mostra.
3. Se houver mudanças independentes no índice, recomende separá-las.
4. Escolha entre `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `build`, `ci`,
   `style`, `chore` e `revert`.
5. Use um escopo somente quando o módulo afetado estiver claro.
6. Escreva a descrição em português, no presente, com inicial minúscula e sem ponto.
7. Adicione corpo quando o motivo não couber no cabeçalho.
8. Marque uma breaking change apenas quando houver incompatibilidade comprovada e
   inclua instruções de migração.
9. Mostre primeiro a mensagem sugerida e depois uma justificativa curta.
10. Não execute `git commit` sem autorização explícita.
```

A lista de tipos e o idioma devem acompanhar a convenção real do projeto. Se a equipe usa apenas `feat`, `fix`, `docs` e `chore`, é melhor registrar quatro escolhas claras do que oferecer um cardápio que ninguém sabe usar.

Com os arquivos desejados já adicionados ao índice, invoque a skill no Codex:

```text
$conventional-commit escreva a mensagem para as alterações preparadas
```

A resposta pode ser algo assim:

```text
fix(carrinho): impede total negativo ao aplicar cupom

O cálculo agora limita o desconto ao valor dos itens antes de somar o frete.
```

Revise a sugestão contra o diff antes de criar o commit. A skill ajuda na parte que exige contexto — intenção, tipo e escopo —, mas não é uma catraca. O `commitlint`, um hook ou a CI ainda deve verificar a estrutura adotada pelo projeto. Se a skill não aparecer depois de criada, reinicie o Codex e tente a invocação novamente. [Documentação de skills do ChatGPT e Codex][codex-skills]

## Validação com commitlint e Git hooks

Num projeto JavaScript, [`commitlint`][commitlint-start] pode analisar as mensagens usando uma configuração compartilhada:

```bash
npm install --save-dev @commitlint/cli @commitlint/config-conventional
```

```javascript
// commitlint.config.js
export default {
  extends: ['@commitlint/config-conventional'],
};
```

### O hook dá retorno rápido; a CI garante a regra

O ponto adequado para validar a mensagem localmente é o hook `commit-msg`, executado depois que a mensagem foi preparada e antes de o commit ser concluído. O [manual do Git][githooks] deixa claro que um hook pode rejeitar a mensagem, mas também pode ser ignorado com `--no-verify`. Por isso, o hook oferece retorno rápido ao autor; a CI é quem garante a regra para o repositório.

O guia atual do `commitlint` mostra a integração com Husky e outras opções de gerenciamento de hooks. Quem usa VS Code também pode montar a mensagem com a extensão [VSCode Conventional Commits][vscode-extension]. A interface ajuda a lembrar os campos, mas não substitui a validação compartilhada — um menu bonito ainda consegue produzir uma descrição inútil.

Antes de instalar qualquer ferramenta, registre a convenção no `CONTRIBUTING.md`: tipos aceitos, escopos preferidos, idioma e exemplos. Sem esse acordo, o linter vira apenas um colega muito rápido e estranhamente inflexível.

## Changelog, versão e release automática

Ferramentas como [`semantic-release`][semantic-release] analisam commits para determinar a próxima versão, gerar notas e publicar uma release. Na configuração padrão da ferramenta, `fix` produz uma correção, `feat` produz uma versão com funcionalidade e uma breaking change produz uma versão incompatível.

Essa automação torna a qualidade da mensagem parte da interface do processo. Um tipo incorreto pode esconder uma mudança do changelog ou sugerir a versão errada. Também vale alinhar o parser do linter com o parser da ferramenta de release; aceitar uma mensagem no commit e interpretá-la de outro jeito na publicação é uma divergência difícil de perceber.

O utilitário [`git-conventional-commits`][git-cc] é outra opção para validar mensagens, calcular uma versão e gerar changelog. A [folha de consulta de qoomon][cheatsheet] é uma boa referência rápida, mas é deliberadamente opinativa. Quando ela divergir de um exemplo encontrado na internet, a especificação e a configuração real do projeto são as fontes decisivas.

## Cuidado com squash merge e títulos de pull request

No GitHub, um *squash merge* combina os commits do pull request em um único commit. Conforme a configuração do repositório, o título do PR pode virar o título desse commit. Nesse fluxo, validar cada commit intermediário e aceitar `corrige tudo` no título do PR protege a porta lateral e deixa a principal aberta.

![Três commits de uma branch convergem em um único commit na branch principal](/posts/images/conventional-commits/squash-merge.png)

*Ilustração gerada por IA.*

Há duas estratégias coerentes:

- exigir Conventional Commits nos commits que chegam à branch principal;
- usar *squash merge* e exigir o formato no título do pull request.

O GitHub permite configurar o formato padrão da mensagem de squash. Se a release analisa a branch principal, é a mensagem final nela — não as mensagens que desapareceram durante o squash — que precisa carregar a informação convencional.

> Valide a mensagem que realmente chegará à branch analisada pela ferramenta de release.

## Como adotar sem reescrever o passado

Não é necessário editar todo o histórico. Comece na próxima mudança:

1. escolha uma lista pequena de tipos;
2. defina escopos apenas se eles realmente ajudarem;
3. coloque exemplos no guia de contribuição;
4. valide no ponto que chega à branch principal;
5. automatize releases somente depois que a equipe estiver produzindo mensagens confiáveis.

A convenção vale a pena quando reduz ambiguidade e alimenta ferramentas úteis. Se cada discussão vira uma disputa entre `chore` e `refactor`, simplifique as regras. O objetivo é deixar uma trilha melhor para a próxima pessoa — que às vezes é você, com pouca memória e um `git log` aberto.

## Referências

- [Conventional Commits 1.0.0][spec]
- [Diretrizes atuais de mensagens de commit do Angular][angular]
- [Semantic Versioning 2.0.0][semver]
- [Conceito de convenções de commit no commitlint][commitlint-concepts]
- [Configuração local do commitlint com `commit-msg`][commitlint-local]
- [Documentação atual do semantic-release][semantic-release]
- [Documentação de squash merge do GitHub][github-squash]
- [Manual de hooks do Git][githooks]
- [Documentação de skills do ChatGPT e Codex][codex-skills]
- [Conventional Commits: como fazer bons commits, Rocketseat][rocketseat]
- [Conventional Commits Cheatsheet, qoomon][cheatsheet]
- [Git Conventional Commits, qoomon][git-cc]
- [Boas Práticas — Conventional Commits, ya-kimura][ya-kimura]
- [VSCode Conventional Commits no Marketplace][vscode-extension]
- [Repositório da extensão VSCode Conventional Commits][vscode-extension-repo]
- [Convenção histórica de mensagens do Karma 1.0][karma]

[spec]: https://www.conventionalcommits.org/pt-br/v1.0.0/
[angular]: https://github.com/angular/angular/blob/main/contributing-docs/commit-message-guidelines.md
[semver]: https://semver.org/lang/pt-BR/spec/v2.0.0.html
[commitlint-start]: https://commitlint.js.org/guides/getting-started.html
[commitlint-concepts]: https://commitlint.js.org/concepts/commit-conventions.html
[commitlint-local]: https://commitlint.js.org/guides/local-setup.html
[semantic-release]: https://semantic-release.org/intro/
[githooks]: https://git-scm.com/docs/githooks
[codex-skills]: https://learn.chatgpt.com/docs/build-skills
[github-squash]: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests
[rocketseat]: https://www.rocketseat.com.br/blog/artigos/post/como-fazer-um-commit-padronizado
[cheatsheet]: https://gist.github.com/qoomon/5dfcdf8eec66a051ecd85625518cfd13
[git-cc]: https://github.com/qoomon/git-conventional-commits
[ya-kimura]: https://gist.github.com/ya-kimura/7a50a25f98f3627345e84e7a0cb110b5
[vscode-extension]: https://marketplace.visualstudio.com/items?itemName=vivaxy.vscode-conventional-commits
[vscode-extension-repo]: https://github.com/vivaxy/vscode-conventional-commits
[karma]: https://karma-runner.github.io/1.0/dev/git-commit-msg.html
