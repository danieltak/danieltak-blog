---
title: "Qual filesystem usar no Linux? EXT4, XFS, Btrfs, ZFS e outros"
date: '2026-12-22T12:00:00-03:00'
tags: ["Linux", "Sistema de Arquivos", "Storage", "Embarcados"]
categorias: ["Linux"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Compare EXT4, XFS, Btrfs, OpenZFS, F2FS, exFAT e outros filesystems e descubra qual faz mais sentido para desktop, servidor, NAS, flash e sistemas embarcados."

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
    image: images/filesystems-linux/qual-filesystem-usar-linux.png
    alt: "Mapa de decisão relacionando cargas de desktop, servidor, NAS, flash, sistemas imutáveis e compartilhamento aos filesystems mais adequados"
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

Qual é o melhor filesystem para Linux? A resposta curta é a favorita de qualquer engenheiro: depende. A resposta útil começa com outra pergunta: **qual problema o armazenamento precisa resolver?**

EXT4, XFS, Btrfs, OpenZFS e F2FS não são versões sucessivas da mesma ideia. Cada um privilegia um conjunto diferente de propriedades: simplicidade, paralelismo, snapshots, integridade, administração de múltiplos discos ou comportamento em memória flash. FAT32, exFAT e NTFS entram por outro motivo — interoperabilidade — enquanto SquashFS, EROFS, UBIFS e tmpfs atendem cargas ainda mais específicas.

Antes de escolher, eu separaria pelo menos estes critérios:

- tipo e quantidade de dispositivos;
- arquivos pequenos ou grandes, acesso sequencial ou aleatório;
- volume de escritas concorrentes;
- necessidade de snapshots, compressão e replicação;
- tolerância a corrupção e falhas de disco;
- previsibilidade de latência;
- compatibilidade com outros sistemas operacionais;
- ferramentas e conhecimento disponíveis para recuperar o sistema.

Um filesystem com mais recursos não é automaticamente melhor. Cada recurso adiciona estado, políticas e novos modos de falha. A escolha correta é a que satisfaz o requisito sem transformar a manutenção em um segundo emprego.

## A escolha rápida

Esta tabela resume bons pontos de partida, não resultados de benchmark:

| Cenário | Começaria por | Quando escolher a alternativa |
|---|---|---|
| Desktop Linux simples | EXT4 | Btrfs se snapshots e compressão forem importantes |
| Desktop com atualizações frequentes | Btrfs | EXT4 se a prioridade for manutenção mínima |
| Servidor convencional | EXT4 ou XFS | XFS para volumes grandes e muita concorrência |
| Banco de dados | EXT4 ou XFS | OpenZFS se a equipe dominar sua política de cache, sync e datasets |
| NAS ou servidor de backup | OpenZFS | Btrfs em uma solução Linux integrada e bem administrada |
| SSD, eMMC ou UFS embarcado | EXT4 ou F2FS | F2FS quando a carga e o dispositivo justificarem a otimização para flash |
| NAND bruta exposta como MTD | UBIFS | Não use EXT4/F2FS como se fosse um dispositivo de blocos comum |
| Firmware somente leitura | SquashFS ou EROFS | Combine com um filesystem gravável para dados e configuração |
| Pendrive entre Linux, Windows e macOS | exFAT | FAT32 quando o equipamento exige, aceitando o limite de arquivo |
| Partição compartilhada com Windows | NTFS | exFAT para mídia removível simples, sem recursos do NTFS |
| Arquivos temporários | tmpfs | Armazenamento persistente quando perder tudo no reboot não for aceitável |
| Compartilhamento centralizado em rede | NFS | CephFS quando o próprio armazenamento precisa ser distribuído |
| HPC com acesso paralelo | Lustre ou BeeGFS | XFS local não substitui um filesystem paralelo do cluster |

![Mapa de decisão por carga para escolher um filesystem no Linux](/posts/images/filesystems-linux/qual-filesystem-usar-linux.png)

*A carga vem antes do filesystem. Os nomes no diagrama são candidatos comuns, não vencedores universais. Fonte: imagem gerada por IA.*

## EXT4: a escolha conservadora que raramente surpreende

O EXT4 é um filesystem nativo do Linux baseado em extents, alocação atrasada e journaling. Em vez de reservar imediatamente o bloco físico de cada escrita, a alocação atrasada permite ao kernel tomar decisões melhores quando o writeback realmente acontece. O journal ajuda a recuperar a consistência estrutural depois de uma interrupção inesperada.

### Onde o EXT4 funciona bem

- desktop ou notebook em que simplicidade pesa mais que recursos avançados;
- servidor pequeno ou médio com carga convencional;
- banco de dados que já implementa seu próprio log e política de durabilidade;
- disco dedicado a jogos, compilações ou containers;
- Linux embarcado sobre eMMC, SSD ou outro dispositivo de blocos;
- máquinas com pouca RAM ou em que a equipe quer ferramentas muito conhecidas.

Sua principal vantagem é operacional. Há menos decisões sobre subvolumes, políticas de CoW, pools e topologias. Isso não elimina a necessidade de backup ou de tratar `fsync()` corretamente, como expliquei em [File descriptors e inodes no Linux](/posts/os/file-descriptors-inodes-linux/), mas reduz a superfície de configuração.

### O que o EXT4 não tenta resolver

EXT4 não oferece snapshots, compressão transparente ou gerenciamento de múltiplos discos como recursos nativos. O journal e os checksums de metadados também não equivalem a checksums de ponta a ponta de todo conteúdo armazenado.

Essas funções podem ser compostas com LVM, mdadm, dm-crypt, fscrypt, fs-verity e ferramentas de backup. Essa composição é uma vantagem quando se deseja trocar uma camada sem trocar todas as outras; também exige entender quem é responsável por cada garantia.

**Eu usaria EXT4 quando:** quero um filesystem geral, maduro e com pouca cerimônia, e snapshots ou verificação integral de dados não são requisitos do próprio volume.

## XFS: grandes volumes e operações concorrentes

XFS é um filesystem com journaling de metadados, extents e estruturas B-tree. O volume é dividido em **allocation groups**, que mantêm estruturas próprias para blocos e inodes. Essa divisão permite que diferentes operações de alocação avancem em paralelo, o que ajuda em cargas concorrentes e volumes grandes.

### Onde o XFS se destaca

- servidores com muitas escritas simultâneas;
- arquivos grandes, vídeos, imagens de disco e datasets;
- servidores de logs;
- volumes de dados para bancos, analytics e processamento científico;
- hosts de containers, respeitando os requisitos do driver de armazenamento usado;
- storage local grande que crescerá ao longo do tempo.

O XFS suporta crescimento online e reflinks quando o volume foi criado com os recursos adequados. Porém, a ferramenta convencional é `xfs_growfs`: **planeje assumindo que o filesystem cresce, mas não encolhe**. Essa diferença importa em notebooks e servidores que mudam de particionamento com frequência.

XFS não oferece compressão nem snapshots nativos. Normalmente essas funções ficam em outra camada, como LVM, storage da plataforma ou sistema de backup. Seu paralelismo também não garante que ele vencerá EXT4 em um desktop comum; quatro allocation groups não transformam um único SSD em um datacenter.

**Eu usaria XFS quando:** a carga tem bastante concorrência, arquivos grandes ou um volume que precisa escalar, e a ausência de redução e snapshots internos não atrapalha a arquitetura.

## Btrfs: snapshots, compressão e flexibilidade no desktop

Btrfs é um filesystem Copy-on-Write (CoW). Quando um bloco compartilhado precisa mudar, o filesystem grava a nova versão em outro local e atualiza as referências. Esse mecanismo sustenta snapshots, subvolumes e reflinks sem copiar imediatamente todo o conteúdo.

Entre seus recursos estão:

- snapshots graváveis ou somente leitura;
- subvolumes;
- checksums de dados e metadados;
- compressão transparente com ZSTD, ZLIB ou LZO;
- `send` e `receive` para replicação incremental;
- reflinks para cópias eficientes;
- scrub e correção quando há uma cópia redundante íntegra;
- crescimento e redução online.

### Onde o Btrfs faz sentido

No desktop, Btrfs é interessante para criar snapshots antes de atualizações, separar `/home` em um subvolume e comprimir arquivos transparentemente. Em uma distribuição rolling release ou máquina de desenvolvimento, poder retornar ao estado anterior reduz bastante o custo de uma atualização problemática — desde que o processo de boot e restauração também esteja configurado.

Em servidores de backup, `send/receive` e checksums podem ser úteis. Em discos com muitos arquivos compressíveis, a compressão pode economizar espaço e até reduzir I/O físico. Arquivos de jogos já comprimidos, vídeos e imagens JPEG tendem a oferecer ganhos menores.

### Onde é preciso cuidado

CoW pode fragmentar arquivos reescritos continuamente, como discos de máquinas virtuais e alguns bancos de dados. É possível alterar a política de arquivos ou subvolumes, mas desabilitar CoW também muda garantias como checksums de dados e compressão. Não existe ajuste gratuito.

Snapshots compartilham blocos e podem manter espaço antigo ocupado. Eles também estão no mesmo domínio de falha do volume: **snapshot não é backup**. Para múltiplos discos, consulte o status da versão utilizada; a própria documentação atual classifica RAID 5/6 do Btrfs como instável e não indicado para produção.

**Eu usaria Btrfs quando:** snapshots, compressão, reflinks e recuperação de atualizações valem uma administração um pouco mais cuidadosa, principalmente em desktops e servidores Linux controlados.

## OpenZFS: integridade e administração de storage

OpenZFS combina filesystem, gerenciador de volumes e pools de armazenamento. A unidade de projeto não é apenas uma partição: discos formam VDEVs, VDEVs formam um pool e datasets recebem propriedades como compressão, quota, tamanho de registro e política de snapshots.

Seus principais recursos incluem:

- checksums de ponta a ponta para dados e metadados;
- correção automática quando existe uma cópia redundante válida;
- mirrors, RAID-Z e outras topologias de VDEV;
- snapshots, clones e replicação com `send/receive`;
- compressão transparente;
- criptografia nativa;
- scrub para verificar os dados do pool;
- ARC como cache adaptativo em RAM.

### Onde o OpenZFS é uma boa escolha

- NAS doméstico ou empresarial;
- servidor de backup;
- virtualização com datasets e ZVOLs bem planejados;
- arquivo científico ou acervo no qual corrupção silenciosa tem custo alto;
- servidor com múltiplos discos, redundância e rotina de scrub;
- ambientes cuja equipe domina substituição de discos e recuperação do pool.

A topologia dos VDEVs é uma decisão difícil de alterar depois. Capacidade útil, desempenho e tolerância a falhas dependem dela; juntar discos em um pool não cria redundância por osmose. A autorrecuperação também exige uma cópia íntegra. Sem redundância, o checksum detecta a corrupção, mas pode não ter de onde obter os bytes corretos.

ZFS usa RAM de forma agressiva para cache, embora isso seja administrável. Deduplicação existe, mas tem custo de memória e manutenção alto; eu não a habilitaria apenas porque a opção está disponível. Compressão costuma ser uma decisão bem mais simples.

**Eu usaria OpenZFS quando:** integridade, snapshots, replicação e gerenciamento de vários discos justificam uma solução de storage completa, e existe disciplina operacional para cuidar dela.

## F2FS: um filesystem pensado para flash gerenciada

F2FS, o *Flash-Friendly File System*, foi projetado para dispositivos baseados em NAND que se apresentam como dispositivos de blocos, como eMMC, UFS, cartões SD e SSDs. Sua organização é inspirada em filesystems estruturados em log e tenta considerar o comportamento da camada FTL que gerencia a flash.

Ele separa dados quentes e frios e grava fora da posição original, mas precisa recuperar segmentos com dados obsoletos. Esse **garbage collection** pode criar picos de latência, principalmente quando o dispositivo está cheio ou sob carga.

F2FS é comum em dispositivos móveis e pode funcionar bem em sistemas embarcados. Isso não significa que qualquer SSD NVMe ficará mais rápido apenas por trocar EXT4 por F2FS. Controlador, firmware, ocupação, padrão de escrita e versão do kernel mudam o resultado.

**Eu usaria F2FS quando:** o produto usa flash gerenciada, a carga foi medida e as ferramentas de manutenção disponíveis atendem ao ciclo de vida do dispositivo.

## FAT32, exFAT e NTFS: escolha por compatibilidade

Estes filesystems não são candidatos naturais para a raiz de uma instalação Linux. Eles fazem sentido quando a prioridade é trocar dados com outros sistemas e equipamentos.

### FAT32

FAT32 possui enorme compatibilidade com câmeras, consoles, firmware e sistemas antigos. Seu limite mais conhecido é o tamanho máximo de arquivo de 4 GiB menos 1 byte. Também não oferece journaling, permissões POSIX, links simbólicos ou recursos modernos de integridade.

Use FAT32 para partições EFI e dispositivos que exigem explicitamente esse formato. Não escolha para uma biblioteca moderna de jogos ou arquivos grandes.

### exFAT

exFAT conserva a simplicidade da família FAT e aceita arquivos e volumes grandes. É uma escolha prática para pendrives e discos externos compartilhados entre Linux, Windows e macOS.

O preço da interoperabilidade é uma semântica mais pobre para aplicações Linux: não há links simbólicos, hard links, permissões POSIX nativas ou journaling de metadados como no EXT4 e no NTFS. Ele é bom para transportar arquivos, não para fingir ser o filesystem nativo de todos os sistemas ao mesmo tempo.

### NTFS

NTFS é o filesystem nativo mais comum do Windows. O driver `ntfs3` do Linux suporta leitura e escrita, arquivos esparsos e comprimidos, replay do journal e atributos estendidos.

Uma partição NTFS pode ser útil em dual boot ou para acessar um disco que precisa permanecer nativo do Windows. Ainda existem diferenças de permissões, nomes, links e comportamento entre as plataformas. Hibernação e inicialização rápida do Windows também exigem atenção antes de montar a partição para escrita no Linux.

**Eu usaria FAT/exFAT/NTFS quando:** a compatibilidade externa é o requisito principal. Para aplicações exclusivamente Linux, prefiro um filesystem com semântica Linux completa.

## Filesystems especializados

Alguns nomes famosos resolvem problemas tão específicos que compará-los diretamente com EXT4 seria como escolher entre uma chave de fenda e uma geladeira. Ambos são úteis; a pergunta é que está errada.

### tmpfs: temporário em memória virtual

tmpfs mantém os arquivos na memória virtual. O conteúdo desaparece ao desmontar ou reiniciar, e páginas podem ir para swap quando ele está habilitado. É útil para `/run`, memória compartilhada, caches descartáveis, arquivos temporários e alguns pipelines de build.

Defina um limite de tamanho. Um tmpfs sem controle pode competir com as aplicações pela mesma RAM. Ele também não transforma uma aplicação em hard real-time: page faults, swap, alocação e o restante do kernel continuam existindo.

### SquashFS e EROFS: imagens imutáveis

SquashFS é comprimido e somente leitura, com dados, inodes e diretórios compactados. É muito usado em live systems, appliances, instaladores e firmwares. EROFS também é somente leitura e foi desenhado para imagens imutáveis, containers, sandboxes e distribuição de datasets com acesso eficiente.

Uma arquitetura embarcada comum separa:

```text
SquashFS ou EROFS   → sistema operacional somente leitura
EXT4 ou F2FS        → configurações, logs e dados modificáveis
```

Essa divisão reduz a parte do sistema que pode ser corrompida por uma escrita interrompida e facilita atualizações por imagem. Para oferecer uma visão gravável, uma camada como OverlayFS pode combinar uma base somente leitura com uma camada superior gravável.

### UBIFS: NAND bruta não é SSD

UBIFS trabalha sobre UBI em dispositivos MTD, isto é, flash bruta exposta com eraseblocks, blocos defeituosos e desgaste que o software precisa gerenciar. Esse é um mundo diferente de eMMC, cartão SD e SSD, que apresentam uma interface de dispositivo de blocos e possuem um controlador interno.

Use UBIFS em projetos Linux com NAND bruta e uma pilha UBI/MTD. Para eMMC ou SSD, considere EXT4 ou F2FS. Confundir os dois tipos de flash costuma produzir uma solução muito elegante para o hardware errado.

### LittleFS: microcontroladores

LittleFS foi desenhado para microcontroladores, com consumo de memória limitado, tolerância a perda de energia e wear leveling dinâmico. Ele é adequado a ESP32, STM32 e dispositivos semelhantes, não um concorrente direto do EXT4 em um computador Linux.

## Filesystems de rede e distribuídos

Um filesystem local organiza dados em um dispositivo controlado por uma máquina. Um filesystem de rede ou distribuído acrescenta rede, identidade, cache, consistência e falhas parciais ao problema.

### NFS

NFS é uma escolha comum para exportar diretórios de um servidor central a clientes Linux e Unix. Funciona bem para diretórios pessoais, arquivos compartilhados e ambientes em que um servidor — ou uma solução de alta disponibilidade atrás dele — continua sendo a autoridade principal.

É mais simples que um cluster de storage, mas servidor e rede entram no caminho de I/O. Sem uma arquitetura adicional, NFS não distribui automaticamente os dados por vários nós como CephFS.

### CephFS

CephFS oferece uma interface POSIX sobre o armazenamento de objetos distribuído RADOS. Metadados ficam em pools separados e são servidos por Metadata Servers; clientes acessam diretamente os objetos de dados.

Ele faz sentido quando o armazenamento precisa escalar horizontalmente, sobreviver a falhas de nós conforme a configuração e atender muitos clientes. O custo é um cluster significativamente mais complexo que um servidor com XFS ou ZFS.

### Lustre e BeeGFS

Lustre e BeeGFS são filesystems paralelos voltados a HPC, IA e cargas que distribuem I/O por vários servidores. A meta é throughput agregado e acesso concorrente de muitos nós, não facilitar a instalação de um desktop.

Escolha essa categoria quando a escala já exige um cluster e a aplicação consegue aproveitar paralelismo. Para um único servidor, ela compra mais arquitetura do que armazenamento.

## E bancos de dados, containers e jogos?

### Bancos de dados

EXT4 e XFS são pontos de partida comuns porque são maduros e deixam o banco controlar cache, log e durabilidade. Btrfs e OpenZFS também podem hospedar bancos, mas CoW, tamanho de registro, compressão e escritas síncronas precisam ser entendidos. A escolha depende do banco, do dispositivo e da política de recuperação — não apenas de uma tabela genérica.

### Containers

O filesystem visto por um container geralmente envolve OverlayFS e um filesystem de apoio. EXT4 e XFS são opções comuns; no XFS, verifique os requisitos do driver, como suporte a `d_type`. Btrfs e ZFS também possuem integrações próprias em algumas plataformas.

O melhor backend é o que a sua runtime suporta oficialmente e que se comporta bem com o padrão real de criação e remoção de camadas.

### Jogos

Em uma máquina Linux, EXT4 e Btrfs são escolhas sensatas. EXT4 oferece simplicidade; Btrfs adiciona snapshots e compressão. XFS também funciona, especialmente em uma biblioteca grande.

O filesystem costuma influenciar instalação, atualização, espaço ocupado e tempos de carregamento mais do que FPS. GPU, CPU, RAM, driver e o salto de HDD para SSD normalmente dominam a experiência. Para compartilhar a mesma biblioteca do Steam entre Windows e Linux, NTFS acrescenta diferenças de semântica e manutenção; bibliotecas separadas são a opção conservadora.

## Tempo real: rápido não significa determinístico

Um filesystem pode ter ótima latência média e, ainda assim, produzir um pico por writeback, garbage collection, CoW, alocação ou recuperação de metadados. Por isso, escolher o filesystem “mais rápido” não resolve hard real-time.

Em um controle crítico, eu manteria a persistência fora do caminho do deadline:

```text
sensor → processamento → atuador
                 │
                 └→ buffer pré-alocado → escrita assíncrona
```

EXT4 e XFS podem servir cargas de soft real-time com projeto e medição adequados. Para hard real-time, valide o sistema completo: escalonador, memória, drivers, interrupções, hardware e caminho de I/O. Nem tmpfs oferece um limite temporal por decreto.

## Como verificar e testar no seu Linux

Para descobrir o filesystem da raiz e dos demais volumes:

```bash
findmnt -no SOURCE,FSTYPE,OPTIONS /
lsblk -f
df -Th
```

Antes de migrar, liste os requisitos e monte um teste que represente a aplicação. Um benchmark sério registra:

- tamanho dos arquivos e proporção de leitura/escrita;
- acesso sequencial ou aleatório;
- número de jobs e profundidade de fila;
- cache frio ou quente;
- latência p50, p95, p99 e p99,9;
- ocupação do volume;
- opções de montagem e compressão;
- consumo de CPU e RAM;
- versão do kernel e das ferramentas.

`fio` ajuda a reproduzir cargas de I/O, mas um perfil sintético não substitui o teste da aplicação. Execute escritas em arquivos descartáveis dentro de um filesystem de teste. Apontar `fio` por engano para o dispositivo que contém seus dados é uma forma extremamente eficiente de encerrar o benchmark e o dia.

## Minha regra prática

Se não existe um requisito especial, começo por EXT4. Se o desktop se beneficia de snapshots e compressão, considero Btrfs. Para servidor grande e concorrente, comparo EXT4 e XFS com a carga real. Para NAS e integridade de longo prazo, projeto a topologia em OpenZFS antes de comprar os discos. Para mídia removível, aceito as limitações do exFAT em troca da compatibilidade.

Em embarcados, começo pelo hardware: dispositivo de blocos gerenciado leva a EXT4/F2FS; NAND bruta leva a UBI/UBIFS; firmware imutável leva a SquashFS/EROFS; microcontrolador leva a LittleFS. E, em tempo real, retiro a persistência do caminho crítico antes de discutir o nome do filesystem.

O objetivo não é encontrar um campeão. É escolher um conjunto de garantias que a equipe consiga operar, recuperar e testar.

## Referências

- [EXT4: estruturas e algoritmos — documentação do kernel][ext4]
- [XFS — documentação do kernel][xfs]
- [XFS: layout e opções — xfs(5)][xfs_man]
- [Btrfs: introdução e recursos][btrfs]
- [Btrfs: status dos recursos][btrfs_status]
- [OpenZFS: conceitos básicos][openzfs]
- [F2FS — documentação do kernel][f2fs]
- [tmpfs — documentação do kernel][tmpfs]
- [SquashFS — documentação do kernel][squashfs]
- [EROFS — documentação do kernel][erofs]
- [UBIFS — documentação do kernel][ubifs]
- [LittleFS — projeto oficial][littlefs]
- [NTFS3 — documentação do kernel][ntfs3]
- [Comparação entre NTFS, exFAT e FAT32 — Microsoft][windows_fs]
- [CephFS — documentação do Ceph][cephfs]
- [Lustre — documentação da comunidade][lustre]
- [fio — documentação][fio]

[ext4]: https://docs.kernel.org/filesystems/ext4/
[xfs]: https://docs.kernel.org/admin-guide/xfs.html
[xfs_man]: https://man7.org/linux/man-pages/man5/xfs.5.html
[btrfs]: https://btrfs.readthedocs.io/en/latest/Introduction.html
[btrfs_status]: https://btrfs.readthedocs.io/en/latest/Status.html
[openzfs]: https://openzfs.github.io/openzfs-docs/Basic%20Concepts/index.html
[f2fs]: https://docs.kernel.org/filesystems/f2fs.html
[tmpfs]: https://docs.kernel.org/filesystems/tmpfs.html
[squashfs]: https://docs.kernel.org/filesystems/squashfs.html
[erofs]: https://docs.kernel.org/filesystems/erofs.html
[ubifs]: https://docs.kernel.org/filesystems/ubifs.html
[littlefs]: https://github.com/littlefs-project/littlefs
[ntfs3]: https://docs.kernel.org/filesystems/ntfs3.html
[windows_fs]: https://learn.microsoft.com/en-us/windows/win32/fileio/filesystem-functionality-comparison
[cephfs]: https://docs.ceph.com/en/latest/cephfs/
[lustre]: https://wiki.lustre.org/Main_Page
[fio]: https://fio.readthedocs.io/en/latest/fio_doc.html
