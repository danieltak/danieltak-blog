---
title: "ncbi_download.sh: como automatizar downloads do GenBank com Bash"
date: '2026-11-28T00:00:00-03:00'
tags: ["Bash", "NCBI", "GenBank"]
categorias: ["Linux", "Programação"]
author: "danieltak"
showToc: true
draft: false
description: "Entenda o catálogo de montagens do NCBI e acompanhe o ncbi_download.sh por linhas, da seleção de colunas com awk à etapa de download com wget."
cover:
    image: images/ncbi-download/catalogo-genbank-bash-diversidade.png
    alt: "Terminal com dados genômicos ao lado de representações de uma bactéria, um fungo, um animal, uma planta e um vírus"
    caption: "Ilustração gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
---

Se você precisa consultar as mesmas montagens genômicas em várias análises, dá para abrir o site, repetir a busca e baixar os arquivos à mão. O problema aparece quando alguém pergunta quais registros você escolheu e por quê. Com um script, o critério fica registrado junto com os comandos que produziram a seleção.

O [`ncbi_download.sh` no repositório do blog][script], que traz o crédito de Micheli Cristina Dias no cabeçalho, divide a tarefa em três etapas. Primeiro, obtém ou lê um catálogo de montagens. Depois, filtra suas linhas e grava uma tabela menor. Por fim, se o download estiver habilitado, usa os caminhos do catálogo para buscar os arquivos das montagens selecionadas. Os números de linha abaixo correspondem à cópia do script nesse repositório.

## O que são o NCBI e o GenBank?

O **NCBI** (*National Center for Biotechnology Information*) faz parte da *National Library of Medicine* dos Estados Unidos e mantém vários recursos de informação biológica. Um deles é o **GenBank**, um banco público de sequências de nucleotídeos com anotações. Seu conteúdo não se limita a plantas: inclui sequências associadas a animais, plantas, fungos, bactérias, arqueias, vírus e muitas outras fontes biológicas. Já uma **montagem genômica** (*assembly*) é uma representação do genoma construída a partir de dados de sequenciamento. Dependendo da montagem, ela pode conter fragmentos ou sequências organizadas em unidades maiores. [Visão geral do GenBank][genbank] · [Recurso Assembly][assembly]

O arquivo `assembly_summary_genbank.txt` é um catálogo tabulado de montagens da coleção GenBank. Portanto, ele representa um recorte do GenBank, não o banco inteiro. Cada linha de dados traz metadados como o identificador da montagem, o organismo e seu nível de montagem. A coluna `ftp_path` indica onde ficam os arquivos daquela montagem. O serviço se chama Genomes FTP, e o script usa HTTPS para obter o catálogo por padrão.

- [Documentação do NCBI Genomes FTP][genomes-ftp]
- [Perguntas frequentes do NCBI sobre o Genomes FTP][ftp-faq]

## Como ler o script, por linhas

### Linhas 1–73 — Bash, configuração, logs e ajuda

A linha `#!/bin/bash` indica o interpretador quando o arquivo é executado diretamente. As linhas 5–19 definem o catálogo padrão, os caminhos de saída, a coluna que será exibida e as opções que começam desligadas. `OUTPUT_FMT="20"`, por exemplo, faz a saída conter só a coluna `ftp_path` quando nenhuma outra coluna é solicitada.

Nas linhas 22–28, `date` fornece o horário da mensagem, e `tee -a` escreve tanto no terminal quanto no fim de `filter_ncbi.log`. `log_verbose_message` depende de `VERBOSE=1`. A função chamada `log_error_message` sempre imprime e também é usada para avisos normais, como o início de um download. Sua saída vai para a saída padrão, pois o código não a redireciona para `stderr`.

Nas linhas 31–73, `cat << EOF` lê o texto de ajuda até o delimitador `EOF`. Como o delimitador está sem aspas, o Bash expande `$(basename "$0")` para mostrar o nome do comando. Alguns exemplos da ajuda precisam ser conferidos contra o código, em especial o uso de `--url`.

### Linhas 75–104 — obter ou reutilizar o catálogo

O teste `[[ "$URL" =~ ([^/]+\.txt)$ ]]` procura um nome terminado em `.txt` na parte final da URL. `BASH_REMATCH[1]` contém o grupo capturado. Quando o padrão não casa, o código mantém o nome padrão e ainda tenta usar a URL fornecida.

O teste `-f` verifica se o arquivo local já existe. Se existir, a função o atribui a `INPUT_FILE` e retorna `1`, embora possa ser usado normalmente pelo restante do script. Se não existir, `wget -O` grava a resposta no nome escolhido. `$?` contém o status do `wget` e o código só atribui `INPUT_FILE` nesse ramo se a transferência indicar sucesso. A existência do arquivo, por si só, também aceita uma cópia antiga ou parcial.

### Linhas 106–168 — selecionar linhas e colunas com `awk`

`filter_file` recebe o nome do filtro em `$1` e seu argumento em `$2`. O `case` traduz cada filtro para a posição correspondente no catálogo.

| Coluna | Campo | Opção curta |
| --- | --- | --- |
| 1 | `assembly_accession`, identificador com versão | `-ac` |
| 2 | `bioproject`, projeto associado | `-bp` |
| 3 | `biosample`, amostra associada | `-bs` |
| 6 | `taxid`, identificador taxonômico | `-ti` |
| 8 | `organism_name`, nome do organismo | `-on` |
| 12 | `assembly_level`, nível da montagem | `-al` |
| 20 | `ftp_path`, diretório dos arquivos | — |

Nas linhas 135–159, `awk -F '\t'` separa os campos por tabulação, mantendo espaços dentro de um nome como `Complete Genome`. As opções `-v` passam valores do Bash para o `awk`. O bloco `BEGIN` roda antes da leitura e `split` transforma, por exemplo, `1,8,12,20` em quatro números de coluna. A expressão `$col ~ filtro` compara o campo escolhido com uma expressão regular. Por isso `^Girassol$` casa com o campo inteiro. No `for`, `$(campos[i])` é uma referência indireta a um campo do `awk`. `printf` coloca tabulações entre os campos e uma quebra de linha no final. O `>` recria o arquivo de saída a cada execução.

Sem filtro, o segundo bloco projeta as colunas em todas as linhas, inclusive cabeçalhos ou comentários que porventura estejam na entrada. Nas linhas 160–167, quando o download está ativo, o script extrai a coluna 20 diretamente da entrada. Essa escolha é independente da ordem pedida em `-fmt`. A substituição de comando `$(...)` guarda os caminhos em `FILTERED_DATA`, e `tee -a` também os acrescenta a `OUTPUT_LIST_DOWNLOAD`. Por padrão, essa lista e a tabela de saída se chamam `lista_download.txt`, então as duas saídas podem acabar misturadas.

### Linhas 170–227 — encontrar e baixar arquivos

`download_filtered_files` verifica se há caminhos selecionados e transforma o filtro de arquivo em uma expressão regular. O filtro `seq-type` procura `faa` para aminoácidos ou `fna` para nucleotídeos. `file-suffix` usa o argumento dentro de uma expressão regular, de modo que o nome da opção é mais rígido que o teste feito pelo código. Sem um filtro, `.*` aceita qualquer texto capturado. O ramo `file-type` lê `$arg` em minúsculas, embora a variável preenchida seja `$ARG`.

No laço das linhas 214–226, `wget -qO-` envia a página do diretório à saída padrão. `grep -oP` recorta o conteúdo dos atributos `href` e `grep -E` aplica o filtro. O `while read` monta os caminhos e `wget -P` recebe o diretório de destino. A abordagem depende do HTML da listagem e de um `grep` que suporte `-P`. Um `href` também pode apontar para navegação ou para outro diretório. O script não valida esses casos. Nas linhas 172–175, o `-z` só chama `mkdir` quando o caminho está vazio, o oposto do teste que faria sentido ali.

### Linhas 229–381 — interpretar argumentos e executar as etapas

`$#` conta os argumentos restantes, `$1` é a opção atual e `$2` costuma ser seu valor. O `case` reconhece as formas curta e longa de cada opção. `shift` consome uma opção simples, enquanto `shift 2` consome uma opção e seu valor. Cada novo filtro de montagem substitui o anterior, e o mesmo vale para o filtro de arquivos. Assim, passar `-on` seguido de `-al` aplica só o filtro de nível de montagem. Em `--url` falta consumir o segundo argumento junto com a opção. Na prática, um URL comum é consumido na iteração seguinte como argumento posicional ignorado.

A linha 239 termina o ramo de `--verbose` com `;;6`. O Bash rejeita essa sintaxe mesmo quando você passa outras opções. O terminador de um ramo normal de `case` é `;;`. É possível conferir esse erro sem executar o script com `bash -n ncbi_download.sh`. [Manual do Bash][bash]

Depois dos argumentos, as linhas 350–377 chamam o download do catálogo se `-di` estiver ativo, exigem um valor para `INPUT_FILE`, produzem a tabela e, com `-d`, chamam a etapa de download dos arquivos. Só `-di` baixa o catálogo, embora a mensagem de erro cite `-d`. A validação verifica se o nome da entrada está preenchido, e o `exit 0` do final pode encobrir falhas das funções anteriores.

## Um exemplo local com registros de grupos diferentes

O exemplo abaixo demonstra apenas a seleção de metadados. Ele usa uma levedura, uma bactéria e uma planta para deixar claro que o filtro não é botânico. Gere um catálogo com três linhas de 20 colunas e use uma cópia local do script em que `;;6` tenha sido corrigido para `;;`. Os identificadores são inventados e os endereços `example.invalid` são ilustrativos.

```bash
printf '%s\n' \
  'ASSEMBLY_A.1|PRJ_EXEMPLO_A|AMOSTRA_A|-|-|100|-|Saccharomyces cerevisiae|-|-|-|Chromosome|-|-|-|-|-|-|-|https://example.invalid/a' \
  'ASSEMBLY_B.1|PRJ_EXEMPLO_B|AMOSTRA_B|-|-|200|-|Escherichia coli|-|-|-|Complete Genome|-|-|-|-|-|-|-|https://example.invalid/b' \
  'ASSEMBLY_C.1|PRJ_EXEMPLO_C|AMOSTRA_C|-|-|300|-|Arabidopsis thaliana|-|-|-|Scaffold|-|-|-|-|-|-|-|https://example.invalid/c' \
  | tr '|' '\t' > catalogo.tsv

bash ncbi_download.sh -i catalogo.tsv -o selecao.tsv \
  -on '^Saccharomyces cerevisiae$' -fmt '1,8,12,20'
```

`selecao.tsv` fica com uma linha. A ordem das colunas segue a opção `-fmt`.

```text
ASSEMBLY_A.1    Saccharomyces cerevisiae    Chromosome    https://example.invalid/a
```

## O que vale a pena automatizar?

O ganho maior é separar seleção de transferência. Você pode revisar a tabela pequena, conferir quantos registros encontrou e repetir o mesmo recorte em outra data sem reconstruir uma sequência de cliques. Escolher de antemão quais arquivos interessam também poupa tempo de rede e espaço em disco. Para repetir exatamente uma análise, guarde a cópia do catálogo usado, o comando, a lista de identificadores com versão e os checksums dos arquivos efetivamente recebidos. Um catálogo atualizado pode produzir outro resultado com o mesmo comando. [Arquivos e checksums no Genomes FTP][genomes-ftp]

Em uma rotina automática eu começaria pela tabela de seleção. Antes de depender da transferência, faria o script devolver um status de erro confiável e separar a lista de caminhos do relatório. Esse cuidado preserva a vantagem da automação quando a rede falha ou um filtro inesperado encontra mais registros do que o previsto.

[script]: https://github.com/danieltak/danieltak-blog/blob/master/exemplos/ncbi-download/ncbi_download.sh
[genbank]: https://www.ncbi.nlm.nih.gov/genbank/genbank/
[assembly]: https://pmc.ncbi.nlm.nih.gov/articles/PMC4702866/
[genomes-ftp]: https://www.ncbi.nlm.nih.gov/datasets/docs/v2/data-processing/policies-annotation/genomeftp/
[ftp-faq]: https://www.ncbi.nlm.nih.gov/datasets/docs/v2/data-processing/policies-annotation/genomeftp/#faqs
[bash]: https://www.gnu.org/software/bash/manual/html_node/Conditional-Constructs.html
