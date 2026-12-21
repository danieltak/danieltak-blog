---
title: "File descriptors e inodes no Linux: do write() ao disco"
date: '2026-12-21T12:12:00-03:00'
tags: ["Linux", "Kernel", "Sistema de Arquivos", "POSIX"]
categorias: ["Linux"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Entenda file descriptors, open file descriptions e inodes no Linux, além do caminho dos dados pelo page cache, writeback, fsync e limites de arquivos abertos."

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
    image: images/file-descriptors-inodes/file-descriptors-inodes-linux.png
    alt: "Fluxo entre processo, tabela de file descriptors, arquivo aberto, dentry, inode, page cache e armazenamento"
    caption: "fonte: imagem gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
    responsiveImages: true
editPost:
    URL: "https://github.com/danieltak/danieltak-blog/blob/master/content"
    Text: "Sugerir Alterações"
    appendFilePath: true
---

Um programa chama `write()`, recebe um valor positivo e segue a vida. Os bytes já estão no SSD? Na maioria das escritas comuns, ainda não necessariamente. Eles podem estar apenas na memória, marcados como dados sujos, esperando o kernel fazer *writeback*.

É comum explicar essa espera dizendo que “o dado foi para o inode”. A intuição de que existe uma etapa intermediária está certa, mas o endereço está errado: **o inode descreve o arquivo; quem normalmente guarda os dados ainda não persistidos é o page cache**.

Para entender essa diferença, precisamos separar quatro objetos que aparecem como se fossem um só: nome do arquivo, inode, arquivo aberto e file descriptor.

## File descriptor não é o arquivo

Um **file descriptor**, ou FD, é um inteiro não negativo usado por um processo para se referir a um recurso aberto no kernel. Os três primeiros já aparecem em praticamente todo programa:

| FD | Uso convencional |
|---:|---|
| `0` | entrada padrão (`stdin`) |
| `1` | saída padrão (`stdout`) |
| `2` | saída de erro (`stderr`) |

Quando `open()` tem sucesso, ele devolve o menor número livre na tabela de descritores daquele processo. O número `3`, portanto, não tem significado universal. Em um processo pode ser um arquivo; em outro, um socket.

E essa última frase é importante. FDs não representam apenas arquivos regulares. Linux os usa para diretórios, pipes, sockets, dispositivos, `eventfd`, `timerfd`, `signalfd`, `memfd`, `pidfd`, instâncias de `epoll` e vários outros recursos. A velha frase “tudo é arquivo” hoje fica quase mais clara como “muita coisa tem um file descriptor”.

Podemos observar a tabela de um processo pelo `/proc`:

```bash
ls -l /proc/$$/fd
cat /proc/$$/fdinfo/1
```

O primeiro comando mostra links simbólicos para os recursos abertos pelo shell. O segundo mostra informações como posição atual e flags de um descritor específico. Para outro processo, substitua `$$` pelo PID e tenha em mente as permissões de acesso.

## A camada que costuma ficar escondida: open file description

O FD é apenas uma entrada na tabela do processo. Essa entrada aponta para uma estrutura mantida pelo kernel que a documentação chama de **open file description**. Ela guarda, entre outras coisas:

- a posição atual no arquivo;
- flags de status, como `O_APPEND`;
- a ligação com o objeto do VFS que representa o arquivo aberto.

Essa camada explica um comportamento que parece estranho até desenharmos as referências. `dup()` cria outro FD apontando para a **mesma** open file description. Os dois descritores compartilham o offset:

```c
int fd1 = open("dados.txt", O_RDONLY);
int fd2 = dup(fd1);

read(fd1, buffer, 10);  // avança a posição compartilhada
read(fd2, buffer, 10);  // começa, em geral, no byte 10
```

Após `fork()`, os descritores herdados também referenciam as mesmas open file descriptions. Já duas chamadas independentes de `open()` normalmente criam duas descrições, mesmo quando o caminho é igual.

![Diagrama do processo e seus file descriptors até o inode, além do fluxo de write pelo page cache](/posts/images/file-descriptors-inodes/file-descriptors-inodes-linux.png)

*FDs são referências. O inode guarda metadados, enquanto dados sujos aguardam no page cache antes do writeback. Fonte: imagem gerada por IA.*

O desenho também ajuda a evitar outra confusão: fechar um FD remove aquela referência. A open file description só é liberada quando sua última referência desaparece.

## O que é um inode

Um **inode** é a estrutura que representa um objeto dentro de um sistema de arquivos. Em um arquivo regular, ele contém ou está associado a metadados como:

- tipo e permissões;
- usuário e grupo proprietários;
- tamanho;
- horários de acesso, modificação e mudança de metadados;
- quantidade de hard links;
- identificação no sistema de arquivos;
- informações necessárias para localizar os blocos de dados.

O nome do arquivo não fica no inode. Simplificando, uma entrada de diretório associa um nome a um número de inode. Isso permite que dois nomes, os **hard links**, apontem para o mesmo inode e, portanto, para o mesmo conteúdo.

Podemos testar:

```bash
printf 'café\n' > original.txt
ln original.txt outro-nome.txt
stat -c 'nome=%n inode=%i links=%h tamanho=%s' \
    original.txt outro-nome.txt
```

Os nomes serão diferentes, mas o número do inode será igual e a contagem de links será `2`. Um inode só é único dentro do seu próprio sistema de arquivos; por isso hard links não atravessam sistemas de arquivos diferentes.

Também é possível esgotar inodes antes de esgotar bytes, especialmente com uma quantidade enorme de arquivos pequenos. Para conferir os dois recursos:

```bash
df -h   # espaço em bytes
df -i   # inodes
```

### Remover o nome não encerra um arquivo aberto

`unlink()` remove uma associação entre nome e inode. Se era o último nome, mas algum processo ainda mantém o arquivo aberto, o inode e os blocos continuam existindo até a última referência ser fechada.

Esse mecanismo permite substituir arquivos sem invalidar quem já está usando a versão anterior. Também explica o clássico mistério do disco cheio depois de apagar um log gigante: o nome sumiu, mas o processo ainda conserva o arquivo aberto.

```bash
sudo lsof +L1
```

O comando procura arquivos abertos cuja contagem de links chegou a zero. Em vez de sair apagando mais coisas, normalmente é preciso fazer o processo fechar ou reabrir aquele arquivo — de preferência de forma controlada.

## O que acontece quando chamamos write()

Para um arquivo regular aberto com I/O bufferizado, o caminho comum é aproximadamente este:

```text
buffer do processo
       │
       ▼
    write()
       │ cópia dos bytes
       ▼
page cache na RAM ── páginas marcadas como dirty
       │
       │ writeback do kernel/filesystem
       ▼
fila do dispositivo ── cache do controlador ── mídia persistente
```

Se `write()` retorna `4096`, isso normalmente significa que 4096 bytes foram aceitos pelo kernel e estão visíveis pelo modelo de coerência do sistema de arquivos. Não significa, por si só, que os elétrons já encontraram residência permanente no SSD.

O page cache não é desperdício. Ele combina pequenas escritas, evita leituras repetidas do dispositivo e permite que o processo continue sem esperar cada operação física. Em troca, existe uma janela em que a versão mais nova só está em memória.

As páginas modificadas são chamadas de **dirty pages**. Threads de *flusher* iniciam o writeback em segundo plano conforme idade e limites de memória suja. Parâmetros como `dirty_background_bytes`, `dirty_background_ratio`, `dirty_bytes`, `dirty_ratio` e `dirty_expire_centisecs` participam desse controle.

Sob carga intensa, o armazenamento pode produzir menos do que as aplicações escrevem. A quantidade de páginas sujas cresce; ao atingir os limites de controle, os próprios processos que escrevem podem ser desacelerados e participar do writeback. A “fila” percebida existe, mas está nas camadas de cache e I/O — não dentro do inode.

É possível observar parte desse estado:

```bash
grep -E '^(Dirty|Writeback):' /proc/meminfo
vmstat 1
```

`Dirty` mostra memória aguardando escrita; `Writeback`, memória sendo escrita ativamente. São números do sistema inteiro e uma fotografia momentânea, não uma prova de que um arquivo específico está seguro ou atrasado.

## write(), close() e fsync() prometem coisas diferentes

Essa é a parte prática que mais importa:

| Operação | O que ela garante, de forma simplificada |
|---|---|
| `write()` | entrega bytes ao kernel; pode ser parcial e pode deixar dados apenas no cache |
| `close()` | libera o descritor; sucesso não garante persistência no dispositivo |
| `fdatasync()` | sincroniza dados e os metadados necessários para recuperá-los |
| `fsync()` | sincroniza dados e metadados do arquivo e espera o dispositivo concluir |

Mesmo `close()` bem-sucedido normalmente não força os buffers ao armazenamento. Erros de writeback também podem aparecer apenas em um `write()` posterior, em `fsync()` ou no fechamento. Ignorar retornos de erro é pedir ao sistema de arquivos que guarde um segredo e torcer para ele ser simpático.

Quando perder os últimos dados é aceitável — por exemplo, um cache reconstruível — deixar o writeback assíncrono trabalhar costuma ser a escolha mais rápida. Quando a aplicação confirma uma transação, salva uma configuração crítica ou informa ao usuário que o arquivo está seguro, a política de durabilidade deve ser explícita.

Um esqueleto mínimo precisa tratar escritas parciais e sincronização:

```c
ssize_t write_all(int fd, const void *data, size_t size)
{
    const char *p = data;

    while (size > 0) {
        ssize_t n = write(fd, p, size);
        if (n < 0) {
            if (errno == EINTR)
                continue;
            return -1;
        }
        if (n == 0) {
            errno = EIO;
            return -1;
        }
        p += n;
        size -= (size_t)n;
    }
    return 0;
}

if (write_all(fd, data, size) == -1 || fsync(fd) == -1) {
    /* tratar o erro: os dados não devem ser anunciados como persistidos */
}

if (close(fd) == -1) {
    /* registrar/tratar erro; não repetir close() cegamente no Linux */
}
```

O exemplo omite a abertura e o tratamento completo apenas para destacar as garantias. Usar `O_SYNC` ou `O_DSYNC` muda o comportamento das escritas, mas cobra latência a cada chamada; não é um botão gratuito de “modo seguro”.

### Criar ou renomear um arquivo exige atenção ao diretório

`fsync(fd)` sincroniza o arquivo, mas não garante sozinho que uma nova entrada de diretório — o nome pelo qual chegamos ao inode — também persistiu. Para uma atualização realmente resistente a falhas, um padrão comum é:

1. criar um arquivo temporário no mesmo sistema de arquivos;
2. escrever e chamar `fsync()` no temporário;
3. renomeá-lo para o destino;
4. chamar `fsync()` no diretório que contém a entrada.

Os detalhes dependem do sistema de arquivos e do contrato da aplicação. A conclusão útil é mais modesta: **durabilidade é uma propriedade do protocolo de atualização, não de uma chamada isolada**.

## Limites de file descriptors

Como FDs representam tantos recursos, serviços modernos podem manter milhares deles. Cada processo possui um limite *soft*, aplicado pelo kernel, e um limite *hard*, que funciona como teto para mudanças sem privilégios.

```bash
ulimit -Sn
ulimit -Hn
prlimit --pid "$PID" --nofile
```

Ao atingir `RLIMIT_NOFILE`, uma tentativa de abrir ou criar outro descritor falha com `EMFILE`. Isso pode acontecer por capacidade insuficiente, mas também por vazamento: esquecer `close()`, não liberar um socket em um caminho de erro ou herdar descritores indesejados após `execve()`.

O post [File Descriptor Limits, de Lennart Poettering][fd_limits], recomenda que programas modernos abandonem `select()` e possam elevar o limite *soft* até o *hard*. O contexto é importante: no Linux, `select()` só aceita números de FD abaixo de `FD_SETSIZE`, normalmente 1024. Elevar o limite e continuar usando `select()` pode criar um defeito que só aparece quando o processo finalmente recebe um FD alto.

Para código novo, `poll()` não tem essa barreira numérica e `epoll` costuma ser mais adequado quando há muitos descritores e eventos. Para um serviço existente, eu evitaria aumentar limites no susto. Primeiro verificaria:

1. se há vazamento de descritores;
2. se alguma dependência ainda usa `select()`;
3. quantos FDs uma instância realmente precisa no pico;
4. o custo total de memória, conexões e filas associado ao novo limite;
5. se os descritores usam `O_CLOEXEC` ou `FD_CLOEXEC` quando não devem atravessar `execve()`.

O limite deve expressar capacidade planejada, não servir como fita adesiva sobre um vazamento.

## Um roteiro curto para diagnóstico

Quando aparecer “too many open files”, disco cheio sem arquivo visível ou latência de escrita, estas perguntas separam problemas que parecem iguais:

```bash
# Quantos descritores o processo mantém?
find /proc/$PID/fd -maxdepth 1 -type l | wc -l

# Para onde eles apontam?
ls -l /proc/$PID/fd
lsof -p "$PID"

# Existem arquivos removidos ainda abertos?
lsof +L1

# O limite do processo foi atingido?
prlimit --pid "$PID" --nofile

# Faltam bytes ou inodes?
df -h
df -i

# Há volume relevante de páginas sujas/writeback?
grep -E '^(Dirty|Writeback):' /proc/meminfo
```

Nenhum comando isolado conta toda a história. Um FD é uma referência do processo; uma open file description mantém estado da abertura; uma dentry liga nome e inode; o inode descreve o objeto; o page cache segura dados de arquivo em memória; e `fsync()` participa do protocolo que transforma “o kernel recebeu” em “a aplicação pode afirmar que persistiu”.

Essa separação parece detalhista até o primeiro incidente de produção. Depois disso, ela vira vocabulário básico.

## Referências

- [File Descriptor Limits — Lennart Poettering][fd_limits]
- [open(2) — Linux man-pages][open]
- [dup(2) — Linux man-pages][dup]
- [inode(7) — Linux man-pages][inode]
- [write(2) — Linux man-pages][write]
- [fsync(2) — Linux man-pages][fsync]
- [close(2) — Linux man-pages][close]
- [unlink(2) — Linux man-pages][unlink]
- [select(2) — Linux man-pages][select]
- [Overview of the Linux Virtual File System — documentação do kernel][vfs]
- [Parâmetros de memória virtual e dirty pages — documentação do kernel][vm]

[fd_limits]: https://0pointer.net/blog/file-descriptor-limits.html
[open]: https://man7.org/linux/man-pages/man2/open.2.html
[dup]: https://man7.org/linux/man-pages/man2/dup.2.html
[inode]: https://man7.org/linux/man-pages/man7/inode.7.html
[write]: https://man7.org/linux/man-pages/man2/write.2.html
[fsync]: https://man7.org/linux/man-pages/man2/fsync.2.html
[close]: https://man7.org/linux/man-pages/man2/close.2.html
[unlink]: https://man7.org/linux/man-pages/man2/unlink.2.html
[select]: https://man7.org/linux/man-pages/man2/select.2.html
[vfs]: https://docs.kernel.org/filesystems/vfs.html
[vm]: https://docs.kernel.org/admin-guide/sysctl/vm.html
