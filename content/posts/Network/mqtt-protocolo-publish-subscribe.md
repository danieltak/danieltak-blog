---
title: "MQTT: como funciona o protocolo publish-subscribe na prática"
date: '2026-11-22T10:03:36-03:00'
tags: ["MQTT", "IoT", "Publish-Subscribe", "Redes"]
categorias: ["Redes de Computadores", "IoT"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Entenda MQTT, brokers, clientes, tópicos, QoS e mensagens retidas, com um teste prático usando um broker MQTT com interface gráfica."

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
    image: images/mqtt/mqtt-cover.png
    alt: "Broker MQTT distribuindo mensagens entre sensores, CLP, supervisório, banco de dados e nuvem"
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

## Introdução

Imagine uma fábrica em que cada sensor precise conhecer o endereço de todas as telas, bancos de dados e sistemas que consomem suas informações. Agora adicione novos equipamentos, troque alguns endereços IP e espere alguém esquecer de atualizar uma configuração. Em pouco tempo, o diagrama de rede vira um prato de macarrão — mas sem a parte agradável do molho.

O MQTT ajuda a evitar esse acoplamento. Em vez de um sensor enviar diretamente a temperatura para cada sistema interessado, ele publica uma mensagem em um **tópico**. Um **broker** recebe essa mensagem e a distribui aos clientes inscritos naquele tópico.

O sensor não precisa saber quem está ouvindo. A tela supervisória não precisa conhecer o sensor. E o broker faz o trabalho de intermediário, como um carteiro que entende curingas, níveis de qualidade de serviço e, em dias ruins, até prepara uma mensagem de despedida.

MQTT é um protocolo leve de mensagens no modelo **publish-subscribe**, muito utilizado em Internet das Coisas (IoT), automação, telemetria e comunicação máquina a máquina. Ele foi projetado para funcionar bem em dispositivos limitados e redes com pouca largura de banda, alta latência ou conexões instáveis.

## O que é MQTT?

MQTT é um protocolo de transporte de mensagens no modelo cliente-servidor. O padrão é mantido pela [OASIS] e define como clientes se conectam, publicam mensagens, criam inscrições e confirmam entregas.

O protocolo foi criado em 1999 por Andy Stanford-Clark e Arlen Nipper. Embora seja muito associado à IoT, seu uso não está limitado a sensores pequenos. É comum encontrá-lo em aplicações industriais, veículos, sistemas de energia, gateways, serviços em nuvem e aplicações móveis.

As principais características do MQTT são:

- cabeçalho pequeno e baixo custo de comunicação;
- distribuição de uma mensagem para um ou vários consumidores;
- separação entre quem produz e quem consome os dados;
- três níveis de qualidade de serviço;
- sessões que podem sobreviver a uma reconexão;
- mecanismo para sinalizar desconexões inesperadas;
- conteúdo da mensagem transparente para o protocolo.

Esse último ponto merece atenção: MQTT transporta bytes. O conteúdo pode ser JSON, texto, Protobuf, uma estrutura binária própria ou até uma decisão questionável tomada numa sexta-feira às 17h. O broker não transforma automaticamente o payload em informação útil; produtor e consumidor precisam concordar sobre o formato.

As versões mais encontradas são MQTT 3.1.1 e MQTT 5.0. A versão 5.0 acrescentou propriedades, códigos de motivo mais detalhados, expiração de mensagens, aliases de tópicos, melhor controle de fluxo e outros recursos. Os princípios de broker, cliente, tópico e publish-subscribe continuam os mesmos.

| Aspecto | MQTT 3.1.1 | MQTT 5.0 |
|---|---|---|
| Diagnóstico | Códigos de retorno mais simples | Códigos de motivo e textos de diagnóstico mais detalhados |
| Metadados | O payload carrega quase todo o contexto da aplicação | Propriedades permitem incluir tipo do conteúdo, resposta, correlação e outros metadados |
| Ciclo de vida | Sessão persistente controlada principalmente por `Clean Session` | Expiração de sessão e de mensagem configurável |
| Eficiência | Tópico completo em cada publicação | *Topic aliases* podem reduzir a repetição do nome do tópico |
| Compatibilidade | Ampla presença em dispositivos e bibliotecas antigos | Exige suporte explícito de cliente e broker à versão 5.0 |

## Broker e clientes MQTT

Uma rede MQTT possui dois papéis principais: **broker** e **cliente**.

### Broker

O broker é o servidor central da comunicação. Ele recebe as conexões, valida as inscrições e encaminha cada mensagem aos clientes cujos filtros correspondem ao tópico publicado.

Dependendo da implementação e da configuração, o broker também pode:

- autenticar clientes;
- aplicar permissões por tópico;
- armazenar mensagens retidas;
- manter sessões e mensagens pendentes;
- limitar tamanho, frequência e quantidade de conexões;
- criar pontes com outros brokers;
- registrar métricas e eventos para diagnóstico.

O broker simplifica a arquitetura, mas também se torna um componente importante. Se ele parar e não houver redundância, os clientes continuam sabendo publicar — só não têm para quem contar a novidade.

### Cliente

Um cliente MQTT é qualquer aplicação ou dispositivo que se conecta ao broker. Um CLP, sensor, gateway, serviço em Python, aplicativo móvel ou supervisório pode ser um cliente.

O mesmo cliente pode publicar e assinar tópicos simultaneamente. Os nomes *publisher* e *subscriber* descrevem o que ele está fazendo em determinado fluxo, não dois tipos obrigatoriamente diferentes de software.

Ao se conectar, o cliente normalmente informa um `ClientID`. Esse identificador é importante para o broker associar a conexão a uma sessão, suas inscrições e eventuais mensagens pendentes. Dois clientes conectados ao mesmo broker não devem usar o mesmo `ClientID`, a menos que a intenção seja derrubar um ao conectar o outro — uma forma criativa, porém pouco recomendável, de implementar alta disponibilidade.

| Papel no fluxo | O que faz | O que precisa conhecer | Exemplo |
|---|---|---|---|
| Publisher | Publica um payload em um tópico | Endereço do broker, tópico e formato do payload | Sensor de temperatura |
| Broker | Recebe, filtra e encaminha mensagens | Conexões, inscrições, permissões e estado das sessões | Mosquitto, EMQX ou aMQTT |
| Subscriber | Inscreve-se em filtros e processa mensagens | Endereço do broker, filtro e contrato do payload | Supervisório ou serviço de alarmes |
| Cliente híbrido | Publica e assina na mesma conexão | Tudo que se aplica aos dois fluxos | Gateway que coleta sensores e recebe comandos |

## Como funciona a arquitetura publish-subscribe

No modelo publish-subscribe, o publicador não endereça diretamente um consumidor. Ele envia a mensagem ao broker usando um tópico. Os consumidores criam inscrições com filtros de tópico, e o broker decide quem recebe a publicação.

![Arquitetura publish-subscribe do MQTT com sensores publicando no broker e diferentes sistemas recebendo as mensagens](/posts/images/mqtt/mqtt-publish-subscribe.png)

*Publicadores enviam mensagens ao broker, que as distribui aos assinantes interessados. Fonte: imagem gerada por IA.*

Se outro sistema precisar da temperatura, ele apenas se inscreve no tópico. O firmware do sensor não precisa ser alterado.

Essa arquitetura reduz três tipos de acoplamento:

1. **Espacial:** o publicador não conhece o endereço dos consumidores;
2. **Temporal:** com sessões e qualidade de serviço adequadas, produtor e consumidor não precisam estar conectados exatamente ao mesmo tempo;
3. **De sincronização:** publicar uma mensagem não exige que todos os consumidores terminem seu processamento antes de o publicador continuar.

Isso não elimina a necessidade de projeto. O contrato apenas muda de lugar: em vez de acoplar aplicações por endereço e chamada direta, elas passam a depender da estrutura dos tópicos e do formato dos payloads.

## Tópicos e filtros

Um tópico MQTT é uma sequência de níveis separados por `/`. Uma estrutura para uma planta industrial poderia ser:

```text
plant/line1/temperature
plant/line1/pressure
plant/line1/motor1/status
plant/line2/temperature
```

Não existe uma árvore de tópicos que precise ser cadastrada previamente. O tópico passa a existir para a aplicação quando uma mensagem é publicada ou uma inscrição é criada, conforme o comportamento do broker.

Os nomes são sensíveis a maiúsculas e minúsculas. Portanto, `plant/line1/status` e `Plant/Line1/Status` são tópicos diferentes. Escolha uma convenção antes que a rede desenvolva três dialetos próprios.

### Curinga de um nível: `+`

O sinal `+` corresponde a exatamente um nível:

```text
plant/+/temperature
```

Esse filtro recebe, por exemplo:

```text
plant/line1/temperature
plant/line2/temperature
```

Mas não recebe `plant/line1/motor1/temperature`, porque há um nível adicional.

### Curinga de vários níveis: `#`

O sinal `#` corresponde a todos os níveis restantes e deve aparecer no final do filtro:

```text
plant/line1/#
```

Ele recebe tudo abaixo de `plant/line1`, incluindo temperatura, pressão, estados e alarmes.

Os curingas são usados em **filtros de inscrição**. Um publicador envia para um tópico específico; ele não publica em `plant/+/temperature` esperando que o broker preencha a lacuna.

### Como escolher bons tópicos

Um tópico deve representar uma identidade ou uma relação estável. Informações que variam a cada mensagem, como valor, unidade e timestamp, normalmente pertencem ao payload.

Por exemplo:

```text
Tópico: plant/line1/temperature
Payload: {"value": 72.4, "unit": "C", "timestamp": "2026-11-22T10:00:00-03:00"}
```

Evite tópicos genéricos como `data` e `status`, mas também não transforme o caminho numa certidão de nascimento do equipamento. Uma estrutura previsível facilita permissões, filtros, documentação e manutenção.

## Qualidade de Serviço: QoS 0, 1 e 2

MQTT define três níveis de Quality of Service (QoS). O QoS controla o fluxo de entrega entre cliente e broker em cada trecho da comunicação.

| QoS | Semântica | Característica | Uso comum |
|---|---|---|---|
| 0 | No máximo uma vez | Não há confirmação; a mensagem pode ser perdida | Telemetria frequente em que a próxima leitura substitui a anterior |
| 1 | Pelo menos uma vez | Há confirmação; duplicatas podem ocorrer | Eventos importantes que toleram deduplicação |
| 2 | Exatamente uma vez | Usa um fluxo adicional de confirmações | Casos em que duplicidade no transporte deve ser evitada |

### QoS 0

No QoS 0, o remetente envia a mensagem e não espera uma confirmação MQTT. É o modo mais simples e econômico. Se a conexão falhar naquele momento, a mensagem pode ser perdida.

Para uma temperatura publicada a cada segundo, perder uma leitura talvez não faça diferença. Para o comando que desliga uma máquina, a conversa muda de tom.

### QoS 1

No QoS 1, o receptor confirma a publicação. Se a confirmação não chegar, o remetente pode retransmitir a mensagem. A entrega é garantida pelo menos uma vez, mas o consumidor deve estar preparado para receber duplicatas.

Isso significa que operações como incrementar um contador, cobrar um valor ou abrir uma válvula precisam de cuidado. O protocolo entrega a mensagem; a idempotência da regra de negócio continua sendo responsabilidade da aplicação.

### QoS 2

No QoS 2, MQTT usa uma sequência maior de pacotes para garantir entrega exatamente uma vez no nível do protocolo. Essa garantia custa mais memória, tráfego e estado em ambos os lados.

QoS 2 não deve ser a opção automática apenas porque o número é maior. É como comprar um caminhão para buscar pão: funciona, mas há uma chance razoável de existir uma solução mais simples.

O QoS efetivo também depende do nível usado na publicação e do QoS máximo concedido à inscrição. O broker não aumenta magicamente a garantia de uma mensagem que chegou com QoS 0.

## Mensagens retidas não são um histórico

Ao publicar com a flag `RETAIN`, o broker guarda a última mensagem retida daquele tópico. Quando um novo cliente se inscreve, ele pode receber imediatamente esse valor, sem esperar a próxima publicação.

Isso é útil para estados:

```text
plant/line1/mode = automatic
plant/line1/motor1/status = running
```

Mas uma mensagem retida não é um banco de dados nem um histórico. Por tópico, o broker mantém a última publicação retida, de acordo com seus recursos e configuração. Para séries temporais, auditoria ou relatórios, use um consumidor que grave as mensagens em armazenamento apropriado.

Também é preciso diferenciar estado de evento. Reter `motor/status = running` pode fazer sentido. Reter `emergency-stop-pressed` pode fazer um cliente novo interpretar um evento antigo como se tivesse acabado de ocorrer.

| Tipo de informação | Exemplo | Usar `RETAIN`? | Motivo |
|---|---|---|---|
| Estado atual | `motor/status = running` | Normalmente sim | Um novo assinante recebe imediatamente o estado conhecido |
| Configuração vigente | `line1/target-temperature = 70` | Pode fazer sentido | O último valor continua válido até ser substituído |
| Medição periódica | `temperature = 72.4` a cada segundo | Depende | Útil quando o consumidor precisa do valor mais recente, mas não substitui histórico |
| Evento pontual | `emergency-stop-pressed` | Normalmente não | Um assinante novo pode interpretar um evento antigo como atual |
| Comando | `motor/start` | Evite | Reconexões e novas inscrições não devem repetir uma ação por acidente |

## Sessões, Keep Alive e Last Will

### Sessões

Uma sessão associa estado ao `ClientID`. Conforme a versão do protocolo e as opções de conexão, o broker pode preservar inscrições e mensagens pendentes quando o cliente desconecta.

Sessões persistentes são úteis em redes instáveis, mas consomem recursos do broker. Defina expiração e limites coerentes; memória infinita ainda não foi adicionada ao padrão.

### Keep Alive

O Keep Alive define o intervalo usado para detectar se a conexão continua ativa quando não há outro tráfego. O cliente envia `PINGREQ`, e o broker responde com `PINGRESP`.

Sem esse mecanismo, uma conexão interrompida pode parecer aberta por mais tempo do que deveria, especialmente após falhas silenciosas de rede.

### Last Will and Testament

O Last Will and Testament (LWT) é uma mensagem registrada pelo cliente durante a conexão. Se ele cair de forma inesperada, o broker publica essa mensagem no tópico configurado.

Um dispositivo pode, por exemplo, publicar seu estado normal como `online` e configurar o LWT como `offline`:

```text
Tópico: plant/line1/gateway/status
Mensagem retida normal: online
Last Will retido: offline
```

Se o gateway perder energia, o broker avisa os interessados. Não resolve o defeito, infelizmente, mas reduz o tempo gasto olhando para a tela e perguntando se o problema é a rede.

## Segurança no MQTT

MQTT define o transporte de mensagens, mas uma instalação segura depende do broker, da rede e da configuração.

O uso mais comum é MQTT sobre TCP. A porta `1883` costuma ser usada para conexões sem TLS, enquanto `8883` é associada a MQTT sobre TLS. Além da criptografia, um ambiente real deve considerar:

- identidade única por cliente;
- autenticação por usuário, certificado ou outro mecanismo adequado;
- listas de controle de acesso por tópico;
- TLS para proteger credenciais e payloads em trânsito;
- limites de conexão, tamanho de mensagem e taxa de publicação;
- segmentação de rede e monitoramento;
- atualização do broker e das bibliotecas clientes.

Não exponha um broker anônimo diretamente à internet. Se qualquer pessoa puder publicar e assinar qualquer tópico, o sistema não está democrático; está sem controle de acesso.

## Erros comuns em projetos MQTT

Alguns problemas aparecem com frequência:

1. **Usar QoS 2 em tudo:** aumenta o custo sem necessariamente melhorar a aplicação;
2. **Confundir mensagem retida com histórico:** o valor retido representa o último estado, não uma série temporal;
3. **Não versionar o payload:** uma alteração de JSON pode quebrar consumidores antigos;
4. **Omitir unidade e timestamp:** o número `72.4` sozinho pode ser temperatura, pressão ou uma nota bastante otimista;
5. **Reutilizar `ClientID`:** uma conexão pode substituir a outra;
6. **Criar tópicos sem convenção:** permissões e filtros ficam difíceis de manter;
7. **Ignorar duplicatas no QoS 1:** operações com efeito colateral precisam ser idempotentes;
8. **Tratar o broker como banco de dados:** persistência de mensagens não substitui armazenamento de aplicação;
9. **Usar conexão anônima fora de uma rede controlada:** simples para testar, perigoso para publicar.

## MQTT Broker com interface gráfica: como instalar e usar

O projeto [danieltak/MQTT-Broker] reúne um broker MQTT 3.1.1 e uma interface gráfica em uma única aplicação. Ele foi criado para bancada de desenvolvimento, comissionamento e diagnóstico, situações em que instalar um broker separado e depois outro programa apenas para enxergar as mensagens adiciona trabalho antes mesmo de o problema começar a colaborar.

A interface é feita com PySide6 e o broker usa a biblioteca aMQTT. A aplicação está disponível para Windows, Linux e macOS e permite:

- escolher a interface de rede e a porta do listener;
- visualizar uma árvore de tópicos em tempo real;
- consultar o histórico limitado de mensagens por tópico;
- alternar payloads entre UTF-8 e hexadecimal;
- filtrar tópicos por texto, `+` ou `#`;
- visualizar clientes conectados e suas inscrições;
- exportar todas as mensagens ou um tópico para CSV;
- mover, agrupar ou destacar os painéis da interface.

O histórico exibido pela aplicação é um recurso do programa, diferente da flag MQTT `RETAIN`. Ele guarda uma quantidade configurável de mensagens por tópico para inspeção durante o teste.

### Opção 1: baixar uma versão pronta

A forma mais rápida é abrir a página de [releases do MQTT Broker] e baixar o pacote do sistema operacional. A versão mais recente no momento em que este texto foi escrito é a `v0.2.0`.

- **Windows x64:** extraia o ZIP e execute `MQTTBroker\MQTTBroker.exe`;
- **Linux x64:** extraia o arquivo e execute `./MQTTBroker/MQTTBroker`;
- **macOS Apple silicon:** extraia o ZIP e abra `MQTTBroker.app`.

No Linux, caso faltem bibliotecas gráficas do Qt em uma instalação mínima do Debian ou Ubuntu:

```bash
sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

### Opção 2: executar a partir do código-fonte

Para executar o projeto pelo código, instale Python 3.11 ou mais recente e Git:

```bash
git clone https://github.com/danieltak/MQTT-Broker.git
cd MQTT-Broker

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
pip install -e .

python -m mqtt_broker
```

Depois da instalação, também é possível iniciar com:

```bash
mqtt-broker
```

No Windows PowerShell, ative o ambiente virtual com:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Iniciar o broker

Na barra superior da aplicação:

1. Escolha a interface:
   - `Loopback (127.0.0.1)` para aceitar apenas clientes do mesmo computador;
   - `All interfaces (0.0.0.0)` para aceitar conexões por todas as interfaces;
   - um adaptador específico para limitar o listener à Ethernet ou ao Wi-Fi escolhido;
2. Configure a porta, normalmente `1883`;
3. Ajuste o limite de histórico por tópico;
4. Clique em **Start**.

Para um primeiro teste, prefira `127.0.0.1`. Depois de confirmar que tudo funciona, selecione o adaptador de rede apenas se outros dispositivos precisarem se conectar.

### Publicar e assinar com Mosquitto

Com os clientes de linha de comando do Mosquitto instalados, abra um terminal e crie uma inscrição:

```bash
mosquitto_sub \
  -h 127.0.0.1 \
  -p 1883 \
  -t "plant/#" \
  -i hmi-panel-01 \
  -v
```

Em outro terminal, publique uma temperatura com QoS 1:

```bash
mosquitto_pub \
  -h 127.0.0.1 \
  -p 1883 \
  -t "plant/line1/temperature" \
  -m '{"value": 72.4, "unit": "C"}' \
  -q 1 \
  -i sensor-temperature-01
```

O primeiro terminal recebe a mensagem porque `plant/#` corresponde ao tópico publicado. Na interface do broker, a árvore passa a mostrar `plant/line1/temperature`. Ao selecionar o tópico, é possível ver timestamp, tamanho, QoS, flag de retenção, cliente publicador e o payload em UTF-8 ou hexadecimal.

### Testar uma mensagem retida

Publique um estado com a flag de retenção:

```bash
mosquitto_pub \
  -h 127.0.0.1 \
  -p 1883 \
  -t "plant/line1/motor1/status" \
  -m "running" \
  -q 1 \
  -r
```

Agora abra uma nova inscrição:

```bash
mosquitto_sub \
  -h 127.0.0.1 \
  -p 1883 \
  -t "plant/line1/motor1/status" \
  -C 1 \
  -v
```

Mesmo entrando depois da publicação, o assinante recebe o último estado retido.

### Filtrar, inspecionar e exportar

O campo de filtro aceita texto simples ou curingas MQTT. Alguns exemplos:

| Filtro | Resultado |
|---|---|
| `temp` | Tópicos que contêm esse texto |
| `plant/+/status` | Um nível qualquer entre `plant` e `status` |
| `alarms/#` | O tópico `alarms` e todos os níveis abaixo dele |

O painel **Clients** mostra os clientes, endereços, estado da conexão e filtros assinados. Os painéis **Topics**, **Messages** e **Payload** ajudam a seguir a mensagem desde o tópico até os bytes recebidos.

Para analisar os dados fora da aplicação, use **Export CSV** para todos os tópicos ou **Export topic** para apenas o tópico selecionado. O arquivo inclui tópico, timestamp, payload hexadecimal, representação UTF-8, QoS, flag de retenção e `ClientID`.

### Limitações e cuidados

O MQTT Broker implementa MQTT 3.1.1 e aceita conexões anônimas. Ele é adequado para desenvolvimento, laboratório, comissionamento e diagnóstico em redes confiáveis. Não o exponha diretamente à internet nem o trate como substituto automático de um broker de produção com autenticação, ACLs, TLS, persistência, alta disponibilidade e monitoramento operacional.

Ao selecionar `0.0.0.0` ou um adaptador de rede, qualquer equipamento que consiga alcançar a porta poderá publicar e assinar. Use firewall, segmentação e uma rede controlada. Para teste local, `127.0.0.1` continua sendo a escolha mais tranquila — e tranquilidade em rede industrial é um recurso que não aparece na folha de dados.

## Quando MQTT faz sentido?

MQTT é uma boa opção quando existem vários produtores e consumidores, dispositivos limitados, links instáveis ou necessidade de distribuir eventos e telemetria sem conexões diretas entre todas as aplicações.

Ele não resolve sozinho armazenamento, descoberta semântica, segurança, modelagem do payload ou consistência da regra de negócio. Também não é necessariamente a melhor ferramenta para arquivos grandes, streaming contínuo de vídeo ou operações estritamente request-response.

A principal vantagem está no desacoplamento: novos consumidores podem ser adicionados sem alterar o publicador. A principal responsabilidade está no contrato: tópicos, payloads, QoS, retenção e permissões precisam ser projetados. MQTT reduz fios no diagrama, mas não reduz a necessidade de pensar — nenhum protocolo foi tão longe ainda.

## Referências

- [MQTT: site oficial][MQTT]
- [Perguntas frequentes sobre MQTT][MQTT FAQ]
- [Especificação MQTT 5.0][OASIS]
- [Especificação MQTT 3.1.1][OASIS 3.1.1]
- [Registro de portas MQTT e Secure MQTT da IANA][IANA MQTT]
- [MQTT Broker no GitHub][danieltak/MQTT-Broker]
- [Releases do MQTT Broker][releases do MQTT Broker]

[MQTT]: https://mqtt.org/
[MQTT FAQ]: https://mqtt.org/faq/
[OASIS]: https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html
[OASIS 3.1.1]: https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/mqtt-v3.1.1.html
[IANA MQTT]: https://www.iana.org/assignments/service-names-port-numbers?search=mqtt
[danieltak/MQTT-Broker]: https://github.com/danieltak/MQTT-Broker
[releases do MQTT Broker]: https://github.com/danieltak/MQTT-Broker/releases/latest
