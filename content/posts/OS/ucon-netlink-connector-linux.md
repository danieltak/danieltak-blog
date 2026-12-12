---
title: "ucon.c por dentro: Netlink Connector entre aplicação e kernel Linux"
date: '2026-12-12T16:00:00-03:00'
tags: ["Linux", "Kernel", "Netlink", "C++"]
categorias: ["Linux", "C++"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Entenda o ucon.c do kernel Linux, a pilha nlmsghdr/cn_msg/payload, o módulo cn_test e o Process Connector, com exemplos modernos em C++."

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
    image: images/netlink-ucon/netlink-connector-cover.png
    alt: "Aplicação em user space trocando mensagens com um callback no kernel por meio do Netlink Connector"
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

O arquivo [`samples/connector/ucon.c`][ucon] parece um cliente de socket pequeno: abre um descritor, faz `bind()`, chama `poll()` e recebe mensagens. A aparente simplicidade esconde três protocolos empilhados, uma contraparte dentro do kernel e algumas decisões históricas que hoje merecem cuidado.

Também existe uma confusão frequente: o `ucon.c` **não monitora processos**. Ele conversa com o módulo de demonstração [`cn_test.c`][cn_test]. O Process Connector, definido em [`cn_proc.h`][cn_proc_h], usa a mesma infraestrutura para notificar `fork`, `exec`, `exit` e outros eventos, mas é outro cliente do Connector.

Vale estudar os dois. O `ucon.c` deixa visível a mecânica básica; o `proc_event` mostra por que essa mecânica é útil fora de um exemplo de laboratório.

## O que é Netlink?

Netlink é uma família de sockets específica do Linux para comunicação entre processos em user space e subsistemas do kernel. Ela também admite comunicação entre processos de usuário, mas os usos mais conhecidos são configuração de interfaces, rotas, vizinhança, firewall, auditoria e notificações do kernel.

Se você já usou o comando `ip`, citado no post [Não use o ifconfig](/posts/os/nao-use-ifconfig/), usou uma ferramenta que conversa com o kernel por Netlink.

A [documentação atual do kernel][netlink_intro] apresenta Netlink como uma evolução das interfaces baseadas em `ioctl()`: em vez de congelar toda a API em uma estrutura C de formato fixo, famílias modernas podem transportar atributos TLV — *type, length, value* — que aceitam extensão sem deslocar todos os campos anteriores.

Essa descrição precisa de uma ressalva: **nem toda API Netlink usa TLV**. Netlink cresceu de forma orgânica. O Connector é uma interface clássica e transporta `struct cn_msg` seguida por um payload definido pelo usuário da API. O `ucon.c` é, portanto, uma boa amostra do Netlink histórico, não um modelo completo de Generic Netlink moderno.

| Camada | Estrutura ou valor | Responsabilidade no exemplo |
|---|---|---|
| Socket | `AF_NETLINK` + `NETLINK_CONNECTOR` | Seleciona Netlink e o protocolo Connector |
| Envelope Netlink | `struct nlmsghdr` | Tamanho, tipo, flags, sequência e port ID |
| Roteamento Connector | `struct cn_msg` | Identificador `{idx, val}`, sequência, confirmação e tamanho do payload |
| Payload | Bytes após `cn_msg` | Dados definidos por `cn_test`, `cn_proc` ou outro usuário do Connector |

Não há TCP, porta IP ou máquina remota nesse caminho. A interface de sockets é reaproveitada porque já oferece descritores, filas, bloqueio, `poll()` e uma API familiar. É uma conversa local com o kernel, embora a embalagem lembre programação de rede.

## Onde o Connector entra

O [Kernel Connector][connector_docs] é uma camada sobre `NETLINK_CONNECTOR`. Um componente do kernel registra um callback associado a um par de identificadores:

```c
struct cb_id {
    __u32 idx;
    __u32 val;
};
```

Quando o Connector recebe uma mensagem com aquele `id`, encaminha o `cn_msg` ao callback registrado. No sentido inverso, o componente do kernel usa `cn_netlink_send()` para publicar uma resposta ou notificação aos sockets inscritos no grupo correspondente.

![Fluxo de um datagrama da aplicação, passando pelas camadas da mensagem e pelo Connector, até um callback no kernel](/posts/images/netlink-ucon/fluxo-netlink-connector.png)

*O fluxo ciano leva uma mensagem da aplicação ao callback; o fluxo âmbar representa uma notificação assíncrona voltando ao user space. Fonte: imagem gerada por IA.*

A figura simplifica a viagem, mas conserva a ideia importante: o pacote não pula diretamente de `send()` para a função do módulo. Ele atravessa o envelope Netlink, o roteamento do Connector e só então chega ao callback identificado por `{idx, val}`.

## A contraparte do ucon.c: cn_test.c

Ler apenas o `ucon.c` é como analisar metade de uma chamada telefônica. A outra metade está em [`samples/connector/cn_test.c`][cn_test].

O módulo define inicialmente:

```c
static struct cb_id cn_test_id = { CN_NETLINK_USERS + 3, 0x456 };
```

Durante a inicialização, ele registra um callback para esse identificador. Depois incrementa `val`, registra outro callback e inicia um timer:

```text
{CN_NETLINK_USERS + 3, 0x456}  recebe mensagens enviadas pelo ucon
{CN_NETLINK_USERS + 3, 0x457}  identifica notificações periódicas do timer
```

A cada segundo, o timer monta um `cn_msg` cujo payload contém um texto como `counter = 42` e o publica. No modo `-s`, o `ucon` faz o caminho contrário: envia mensagens vazias para `0x456`, e `cn_test_callback()` registra os metadados no log do kernel.

Esse incremento de `val` é um detalhe pequeno e traiçoeiro. A mensagem enviada pelo programa e a notificação periódica não têm exatamente o mesmo `id`. O `ucon.c` imprime qualquer `cn_msg` recebido no grupo e, por isso, não deixa a diferença evidente.

## A anatomia de uma mensagem

### O envelope nlmsghdr

A função `netlink_send()` começa calculando espaço para as duas camadas:

```c
size = NLMSG_SPACE(sizeof(struct cn_msg) + msg->len);
nlh = (struct nlmsghdr *)buf;
```

`NLMSG_SPACE()` inclui o cabeçalho Netlink e o preenchimento necessário para alinhamento. Já `NLMSG_LENGTH()` representa o comprimento lógico da mensagem. Misturar os dois é uma fonte clássica de bugs: o buffer precisa de espaço alinhado, enquanto `nlmsg_len` descreve até onde a mensagem realmente vai.

O exemplo preenche:

```c
nlh->nlmsg_seq = seq++;
nlh->nlmsg_pid = getpid();
nlh->nlmsg_type = NLMSG_DONE;
nlh->nlmsg_len = size;
nlh->nlmsg_flags = 0;
```

Há duas peculiaridades aqui.

Primeiro, `nlmsg_pid` é chamado hoje de **port ID**. Historicamente ele costuma coincidir com o PID quando o kernel escolhe um valor automaticamente, mas não se deve assumir essa igualdade para todo socket. Uma aplicação com vários sockets Netlink pode receber port IDs diferentes. O nome antigo sobreviveu na estrutura; a semântica evoluiu.

Segundo, `NLMSG_DONE` normalmente sinaliza o final de uma resposta multipartes. O Connector antigo também o usa como tipo do envelope comum. É um daqueles casos em que decorar a tradução do nome atrapalha mais do que ler o protocolo concreto.

### O cabeçalho cn_msg

`NLMSG_DATA(nlh)` devolve o endereço logo após `nlmsghdr`. O programa copia para ali um `cn_msg` e seu payload:

```c
m = NLMSG_DATA(nlh);
memcpy(m, msg, sizeof(*m) + msg->len);
```

A estrutura relevante é:

```c
struct cn_msg {
    struct cb_id id;
    __u32 seq;
    __u32 ack;
    __u16 len;
    __u16 flags;
    __u8 data[];
};
```

Os campos cumprem papéis diferentes:

- `id` escolhe o consumidor do Connector;
- `seq` ajuda a ordenar mensagens e perceber lacunas;
- `ack` permite correlacionar confirmações quando o protocolo superior as usa;
- `len` mede apenas o payload depois de `cn_msg`;
- `data` marca o início desse payload.

No modo de envio do `ucon`, `len` vale zero. No timer do `cn_test`, o payload é uma string. No Process Connector, é uma `struct proc_event`. O Connector transporta bytes; o contrato de interpretação pertence às duas pontas.

## Abrindo e associando o socket

O socket é criado assim:

```c
s = socket(PF_NETLINK, SOCK_DGRAM, NETLINK_CONNECTOR);
```

Para Netlink, `PF_NETLINK` e `AF_NETLINK` têm o mesmo valor. Tanto `SOCK_DGRAM` quanto `SOCK_RAW` são aceitos; segundo [`netlink(7)`][netlink_man], o protocolo não diferencia os dois como UDP e IP raw diferenciam.

Em seguida, o exemplo prepara o endereço local:

```c
l_local.nl_family = AF_NETLINK;
l_local.nl_groups = -1;
l_local.nl_pid = 0;
bind(s, (struct sockaddr *)&l_local, sizeof(l_local));
```

`nl_pid = 0` pede ao kernel que escolha o port ID. O valor `-1` em `nl_groups`, por sua vez, liga todos os bits do campo legado de 32 bits. Para uma amostra pequena isso facilita enxergar mensagens, mas é amplo demais como padrão de aplicação.

Eu prefiro associar o socket sem grupos e fazer a inscrição explícita:

```cpp
sockaddr_nl local{};
local.nl_family = AF_NETLINK;
local.nl_pid = 0;
local.nl_groups = 0;

bind(fd, reinterpret_cast<sockaddr*>(&local), sizeof(local));

std::uint32_t group = CN_NETLINK_USERS + 3;
setsockopt(fd, SOL_NETLINK, NETLINK_ADD_MEMBERSHIP,
           &group, sizeof(group));
```

Além de documentar qual grupo interessa, `NETLINK_ADD_MEMBERSHIP` não fica limitado à representação por máscara dos primeiros 32 grupos. O exemplo C++ também valida os retornos; omitir essa parte torna qualquer tutorial admiravelmente otimista.

## O modo de envio do ucon

Com `-s`, o programa cria um `cn_msg` para `{CN_TEST_IDX, CN_TEST_VAL}`, deixa o payload vazio e executa dois laços:

```c
for (j = 0; j < 10; ++j) {
    for (i = 0; i < 1000; ++i)
        len = netlink_send(s, data);
}
```

São 10 mil mensagens, não uma simples saudação. O objetivo é exercitar o callback e a fila. Isso não forma um benchmark confiável: não há medição, controle de aquecimento, tratamento de contrapressão ou confirmação de cada mensagem.

O `char buf[128]` de `netlink_send()` também só é seguro enquanto `sizeof(cn_msg) + msg->len` cabe nesse espaço. No uso atual, com payload vazio, cabe. Como função genérica, precisaria alocar pelo tamanho calculado ou rejeitar payloads maiores.

No exemplo C++, a função equivalente usa um `std::vector<std::byte>` dimensionado por `NLMSG_SPACE()` e `sendto()` com um `sockaddr_nl` de destino explícito. Não é necessário transformar C em C++ só para trocar `malloc` por outro nome; a vantagem está em tornar propriedade, tamanho e erros difíceis de ignorar.

## O modo de recepção

Sem `-s`, o `ucon` espera indefinidamente por `POLLIN`:

```c
pfd.fd = s;
pfd.events = POLLIN;
poll(&pfd, 1, -1);
len = recv(s, buf, sizeof(buf), 0);
```

Depois interpreta o começo do buffer como `nlmsghdr`. Para `NLMSG_ERROR`, imprime uma mensagem genérica. Para `NLMSG_DONE`, acessa `cn_msg` com `NLMSG_DATA()` e mostra `id`, `seq` e `ack`.

Curiosamente, ele não imprime o payload `counter = N` produzido pelo `cn_test`. O contador aparece nos bytes recebidos, mas o programa mostra somente os metadados. Isso reforça a finalidade do arquivo: demonstrar o transporte, não oferecer uma interface amigável.

### O que um receptor robusto precisa acrescentar

O código cabe em poucas linhas porque deixa várias responsabilidades de produção para o leitor:

1. **Percorrer todas as mensagens:** um único `recvmsg()` pode entregar mais de um `nlmsghdr`; use `NLMSG_OK()` e `NLMSG_NEXT()`;
2. **Validar comprimentos:** confirme que existem bytes suficientes para `nlmsghdr`, `cn_msg` e `cn_msg.len` antes de acessar o payload;
3. **Detectar truncamento:** `recvmsg()` informa `MSG_TRUNC`; um `recv()` simples não deixa a intenção tão clara;
4. **Validar a origem:** examine o `sockaddr_nl` retornado e aceite como kernel apenas o port ID `0`;
5. **Tratar `NLMSG_ERROR`:** leia `struct nlmsgerr` em vez de imprimir apenas “erro”;
6. **Tratar `EINTR`:** sinais podem interromper `poll()` ou `recvmsg()`;
7. **Planejar perda de mensagens:** Netlink não garante entrega quando a fila enche;
8. **Limitar a inscrição:** entre apenas nos grupos necessários;
9. **Encerrar de forma controlada:** o `need_exit` do exemplo não é ligado a um tratador de sinais;
10. **Separar protocolo de transporte:** valide `id` e o formato do payload antes de interpretá-lo.

## Exemplos completos em C++

Criei um projeto C++20 compilável com duas aplicações:

- `ucon_cpp`, uma releitura segura do `ucon.c` que reconhece os identificadores `0x456` e `0x457` do `cn_test`;
- `proc_events`, um monitor com filtro para eventos de processo, tratamento de `ENOBUFS` e verificação de lacunas de sequência por CPU.

O código está no diretório [`exemplos/netlink-connector-cpp` do repositório oficial do blog][exemplos]. O link e os arquivos raw foram verificados depois do push.

Para compilar:

```bash
git clone https://github.com/danieltak/danieltak-blog.git
cd danieltak-blog/exemplos/netlink-connector-cpp

cmake -S . -B build
cmake --build build
```

O `ucon_cpp` precisa do `cn_test.ko`, construído a partir da árvore do kernel com `CONFIG_CONNECTOR` e `CONFIG_SAMPLE_CONNECTOR` habilitados:

```bash
sudo insmod samples/connector/cn_test.ko
sudo ./build/ucon_cpp
```

Em outro terminal:

```bash
sudo ./build/ucon_cpp --send 10
sudo dmesg | tail
```

O módulo de amostra não costuma vir instalado por uma distribuição. Se o arquivo `cn_test.ko` não existe, isso não significa que o socket falhou; significa apenas que a metade kernel space do experimento ainda não foi construída.

## Do cn_test ao Process Connector

O [`cn_proc`][cn_proc_c] reutiliza o Connector para publicar eventos do ciclo de vida de processos. Seu identificador é fixo:

```c
#define CN_IDX_PROC 0x1
#define CN_VAL_PROC 0x1
```

Um cliente entra no grupo `CN_IDX_PROC` e envia `PROC_CN_MCAST_LISTEN` para começar a receber notificações. Em kernels recentes, `struct proc_input` permite pedir apenas certos tipos:

```c
struct proc_input {
    enum proc_cn_mcast_op mcast_op;
    enum proc_cn_event event_type;
};
```

O exemplo do repositório permite:

```bash
./build/proc_events --events fork,exec,exit
```

O caminho básico no C++ é:

```cpp
auto socket = connector::open_socket(CN_IDX_PROC);

proc_input input{};
input.mcast_op = PROC_CN_MCAST_LISTEN;
input.event_type = static_cast<proc_cn_event>(
    PROC_EVENT_FORK | PROC_EVENT_EXEC | PROC_EVENT_EXIT);

connector::send_message(socket.get(),
                        cb_id{CN_IDX_PROC, CN_VAL_PROC},
                        1,
                        input);
```

O kernel também aceita o formato antigo, cujo payload contém apenas `enum proc_cn_mcast_op`, para compatibilidade. Nesse modo não há máscara de eventos. O programa oferece `--legacy` para esse caso.

### O que existe em proc_event

`struct proc_event` começa com o tipo, a CPU e um timestamp monotônico em nanossegundos desde o boot. Depois vem uma `union` cujo membro depende de `what`.

| Evento | Informação principal |
|---|---|
| `PROC_EVENT_FORK` | PID/TGID do pai e do filho |
| `PROC_EVENT_EXEC` | PID/TGID que executou uma nova imagem |
| `PROC_EVENT_UID` / `GID` | Identificadores reais e efetivos |
| `PROC_EVENT_SID` | Processo que mudou a sessão |
| `PROC_EVENT_PTRACE` | Processo observado e tracer |
| `PROC_EVENT_COMM` | Novo nome curto da task |
| `PROC_EVENT_COREDUMP` | Processo e pai no evento de core dump |
| `PROC_EVENT_EXIT` | PID/TGID, código de saída, `exit_signal` e pai |

No cabeçalho, `pid` representa o ID da task — aquilo que user space costuma chamar de thread ID —, enquanto `tgid` representa o ID do grupo de threads, normalmente percebido como PID do processo. Trocar os dois produz logs que parecem plausíveis até chegar uma aplicação multithread; os melhores bugs são educados assim.

## Confiabilidade: uma notificação não é um registro durável

A [documentação do Connector][connector_reliability] afirma explicitamente que mensagens podem ser perdidas por pressão de memória ou estouro da fila de recepção. A página [`netlink(7)`][netlink_man] orienta a detectar `ENOBUFS` e ressincronizar o estado.

Para o Process Connector, isso implica:

- aumentar `SO_RCVBUF` reduz o risco, mas não cria garantia de entrega;
- `cn_msg.seq` ajuda a perceber lacunas;
- a sequência de eventos do Process Connector é mantida por CPU, então a verificação também deve ser por CPU;
- depois de uma perda, consulte `/proc` ou outra fonte autoritativa para reconstruir a fotografia atual;
- processos que já existiam antes da inscrição não são enviados como uma fotografia inicial;
- PIDs são reutilizados, portanto PID isolado não é uma identidade permanente;
- um consumidor lento pode perder justamente os eventos que pretendia usar para explicar o estado.

O `proc_events.cpp` registra `ENOBUFS` e lacunas, mas não finge resolver a reconciliação. A regra de recuperação depende da aplicação: um inventário de processos pode reler `/proc`; um sistema de auditoria precisa de uma fonte projetada para auditoria e persistência.

## Namespaces, permissões e mudanças de versão

O código atual do `cn_proc` produz eventos com referência aos PID e user namespaces iniciais. Requisições feitas fora desses namespaces são ignoradas. Isso afeta containers: estar como `root` dentro do container não torna o processo equivalente ao root do host nem o move para o namespace inicial.

O acesso não root ao grupo do Process Connector foi relaxado no kernel em 2023, de forma específica para `CN_IDX_PROC`. Outros grupos de `NETLINK_CONNECTOR` não herdaram automaticamente a mesma permissão. Por isso o `proc_events` pode funcionar sem `sudo` em um kernel recente, enquanto o grupo do `cn_test` ainda pode exigir privilégio.

Também não convém congelar o entendimento da API em um tutorial antigo. O texto [When Netlink Process Connectors Don't Process][natan] documentou problemas reais com vários listeners e o contador global de assinantes. Uma série de correções incorporada em 2023 passou a manter estado por socket e filtrar cada destinatário. Em novembro de 2026, outra [correção foi proposta para rejeitar operações multicast inválidas antes de alterar esse estado][proc_patch_2026].

Esses episódios não tornam o Connector inútil. Eles mostram que “está no UAPI” não significa “não preciso consultar a implementação e a versão do kernel alvo”. Para software de sistema, a data do exemplo faz parte do exemplo.

## Quando usar outra interface

O Connector é adequado quando você precisa consumir uma API que já o utiliza ou estudar a mecânica de comunicação com o kernel. Para criar uma interface nova, avalie alternativas antes de escolher apenas porque o `ucon.c` é curto.

- **Generic Netlink:** famílias, comandos, atributos TLV, políticas de validação, multicast e introspecção; costuma ser a escolha mais extensível para uma API Netlink nova;
- **libnl ou libmnl:** reduzem o trabalho manual de alinhamento, iteração e validação de mensagens;
- **YNL e especificações YAML:** a documentação recente do kernel inclui geração de código e ferramentas baseadas em especificações;
- **pidfd:** bom para acompanhar com segurança processos específicos que a aplicação já conhece, evitando parte dos problemas de reutilização de PID;
- **audit:** indicado quando o requisito é trilha de auditoria e política, não apenas uma notificação conveniente;
- **eBPF e tracepoints:** úteis para observabilidade e instrumentação com filtros mais ricos, ao custo de outra pilha de ferramentas e requisitos;
- **procfs:** continua sendo a fonte prática para reconstruir uma fotografia, embora a varredura tenha custo e condições de corrida próprias.

Para o `ucon.c`, eu seguiria uma regra simples: leia o arquivo como um mapa da pilha, não como uma biblioteca pronta. Preserve a sequência `socket → bind/inscrição → envelope Netlink → cn_msg → payload`, mas acrescente validação, origem, iteração, limites, recuperação de perda e encerramento controlado. É justamente essa diferença que separa um exemplo de kernel útil de uma aplicação que acorda você quando a fila enche.

## Referências

- [Código oficial do `ucon.c` no kernel Linux][ucon]
- [Módulo oficial `cn_test.c`][cn_test]
- [Cabeçalho UAPI `connector.h`][connector_h]
- [Cabeçalho UAPI `cn_proc.h`][cn_proc_h]
- [Implementação atual de `cn_proc.c`][cn_proc_c]
- [Introdução ao Netlink — documentação do kernel][netlink_intro]
- [Netlink Handbook][netlink_handbook]
- [Kernel Connector — documentação do kernel][connector_docs]
- [Documentação histórica `connector.txt`][connector_historical]
- [`netlink(7)` — Linux man-pages][netlink_man]
- [Exemplos de Netlink de Matthew Warning][netlink_examples]
- [Why and How to Use Netlink Socket][netlink_article]
- [Discussão sobre comunicação com módulo no Stack Overflow][stackoverflow]
- [When Netlink Process Connectors Don't Process][natan]
- [On Linux Netlink][thg]
- [Correções e filtros do Process Connector em 2023][proc_patch_2023]
- [Correção proposta para operação multicast inválida em 2026][proc_patch_2026]
- [Exemplos C++ deste artigo][exemplos]

[ucon]: https://github.com/torvalds/linux/blob/master/samples/connector/ucon.c
[cn_test]: https://github.com/torvalds/linux/blob/master/samples/connector/cn_test.c
[connector_h]: https://github.com/torvalds/linux/blob/master/include/uapi/linux/connector.h
[cn_proc_h]: https://github.com/torvalds/linux/blob/master/include/uapi/linux/cn_proc.h
[cn_proc_c]: https://github.com/torvalds/linux/blob/master/drivers/connector/cn_proc.c
[netlink_intro]: https://docs.kernel.org/userspace-api/netlink/intro.html
[netlink_handbook]: https://docs.kernel.org/userspace-api/netlink/index.html
[connector_docs]: https://docs.kernel.org/driver-api/connector.html
[connector_reliability]: https://docs.kernel.org/driver-api/connector.html#reliability
[connector_historical]: https://www.kernel.org/doc/Documentation/connector/connector.txt
[netlink_man]: https://man7.org/linux/man-pages/man7/netlink.7.html
[netlink_examples]: https://github.com/mwarning/netlink-examples
[netlink_article]: https://github.com/mwarning/netlink-examples/blob/master/articles/Why_and_How_to_Use_Netlink_Socket.md
[stackoverflow]: https://stackoverflow.com/q/3299386/7690982
[natan]: https://natanyellin.com/posts/buggy-netlink-process-connectors/
[thg]: https://medium.com/thg-tech-blog/on-linux-netlink-d7af1987f89d
[proc_patch_2023]: https://lists.openwall.net/netdev/2023/07/19/465
[proc_patch_2026]: https://lists.openwall.net/linux-kernel/2026/11/02/1725
[exemplos]: https://github.com/danieltak/danieltak-blog/tree/master/exemplos/netlink-connector-cpp
