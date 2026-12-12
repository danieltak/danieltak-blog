# Netlink Connector em C++

Exemplos que acompanham o artigo sobre o [`ucon.c` do kernel Linux](https://github.com/torvalds/linux/blob/master/samples/connector/ucon.c):

- `ucon_cpp`: releitura em C++ do cliente `ucon.c`, usando inscrição explícita no grupo do módulo `cn_test`;
- `proc_events`: monitor de `fork`, `exec`, mudança de identidade, `ptrace`, `comm`, `coredump` e `exit` por meio do Process Connector.

Os programas usam somente a biblioteca padrão C++, a API de sockets POSIX e os cabeçalhos UAPI do Linux. Eles são exemplos didáticos, não um monitor de auditoria pronto para produção.

## Requisitos

- Linux com `CONFIG_CONNECTOR=y` ou `m`;
- cabeçalhos UAPI do Linux instalados;
- CMake 3.20 ou mais recente;
- compilador com suporte a C++20.

Para o Process Connector, o kernel também precisa de `CONFIG_PROC_EVENTS=y`. A filtragem por tipo de evento exige cabeçalhos e kernel recentes; use `--legacy` para enviar o formato antigo de inscrição, que recebe todos os eventos.

## Compilar

```bash
cmake -S . -B build
cmake --build build
```

## Testar o equivalente ao `ucon.c`

O `ucon_cpp` depende do módulo de exemplo `cn_test`, construído a partir de `samples/connector/cn_test.c` da mesma árvore do kernel. Em uma árvore configurada com `CONFIG_SAMPLE_CONNECTOR=m`, carregue o módulo e execute:

```bash
sudo insmod samples/connector/cn_test.ko
sudo ./build/ucon_cpp
```

O módulo recebe mensagens no identificador `{CN_NETLINK_USERS + 3, 0x456}` e envia um contador por segundo com o identificador `{CN_NETLINK_USERS + 3, 0x457}`. O `ucon_cpp` reconhece os dois. Em outro terminal, o modo de envio exercita o callback registrado pelo módulo:

```bash
sudo ./build/ucon_cpp --send 10
sudo dmesg | tail
```

O `sudo` pode ser necessário porque o grupo multicast do exemplo não é o grupo público do Process Connector.

## Monitorar processos

Para receber apenas `fork`, `exec` e `exit`:

```bash
./build/proc_events --events fork,exec,exit
```

Em kernels antigos, sem `struct proc_input` no Process Connector:

```bash
sudo ./build/proc_events --legacy
```

Se `socket()` responder com `Protocol not supported`, verifique `CONFIG_CONNECTOR`. Se a inscrição não produzir eventos, verifique `CONFIG_PROC_EVENTS`, a versão do kernel e se o programa está no PID namespace e user namespace iniciais.

## Limites importantes

- Netlink pode perder notificações quando há pressão de memória ou estouro da fila de recepção;
- o exemplo aumenta `SO_RCVBUF`, valida que o remetente é o kernel, trata `ENOBUFS` e verifica lacunas de sequência por CPU, mas ainda precisa reconciliar o estado com `/proc` depois de uma perda;
- Process Connector observa eventos do host e não fornece, sozinho, semântica de auditoria, histórico durável ou uma fotografia inicial dos processos já existentes;
- PIDs podem ser reutilizados; não trate um PID isolado como identidade eterna de um processo.

## Fontes oficiais

- [`ucon.c`](https://github.com/torvalds/linux/blob/master/samples/connector/ucon.c)
- [`cn_test.c`](https://github.com/torvalds/linux/blob/master/samples/connector/cn_test.c)
- [`cn_proc.h`](https://github.com/torvalds/linux/blob/master/include/uapi/linux/cn_proc.h)
- [Documentação do Kernel Connector](https://docs.kernel.org/driver-api/connector.html)
- [Introdução ao Netlink](https://docs.kernel.org/userspace-api/netlink/intro.html)
