---
title: "GPS em software: latitude, longitude, NMEA e Python"
date: '2026-11-23T12:00:00-03:00'
tags: ["GPS", "GNSS", "NMEA", "Python", "Geolocalização"]
categorias: ["GPS", "Programação"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Entenda latitude e longitude, os formatos DD, DDM e DMS, as sentenças NMEA de um receptor GNSS e como converter coordenadas em Python e no Google Maps."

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
    image: images/gps-software/gps-software-nmea-python.png
    alt: "Satélites enviando sinais para um receptor GNSS que transforma os dados em coordenadas e uma posição no mapa"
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

Um receptor GNSS conectado à porta serial pode entregar algo parecido com isto:

```text
$GNRMC,123519.00,A,2333.0312,S,04637.99848,W,0.05,31.66,231126,,,A*43
```

A posição está ali, mas não na forma `-23.550520, -46.633308` que esperamos encontrar numa API. A sentença também contém horário, validade, velocidade, rumo, data e um checksum. Antes de colocar um marcador no mapa, o software precisa separar esses campos, verificar se os bytes chegaram inteiros e converter a coordenada.

É nesse ponto que três conceitos diferentes costumam parar no mesmo balaio:

- **WGS 84** é um sistema de referência geodésico;
- **DD, DDM e DMS** são maneiras de escrever latitude e longitude;
- **NMEA 0183** define uma interface e formatos de sentenças para transportar dados de navegação.

Eles trabalham juntos, mas não são formatos concorrentes. Comparar WGS 84 com NMEA é parecido com comparar o endereço de uma casa com o envelope usado para enviá-lo: existe uma relação, só não são a mesma coisa.

## GPS ou GNSS?

GPS é o sistema de posicionamento dos Estados Unidos. **GNSS**, ou *Global Navigation Satellite System*, é o nome da categoria que também inclui Galileo, GLONASS, BeiDou, QZSS e NavIC.

Um receptor atual pode combinar sinais de várias constelações. Por isso aparecem identificadores como `GP`, associados ao GPS, e `GN`, usados por receptores que produzem uma solução combinada. Chamar todo módulo de “GPS” continua comum e ajuda na busca, mas no software vale conhecer a diferença.

De forma resumida, cada satélite transmite informações de tempo e órbita. O receptor compara os sinais recebidos, estima as distâncias e calcula sua posição e o erro do próprio relógio. O resultado pode sair por UART, USB, NMEA 0183 ou por um protocolo binário do fabricante.

O satélite não transmite a frase “você está na Avenida Paulista”. Ele fornece as condições para o receptor calcular uma posição. Transformar essa posição em endereço é outro serviço.

## Latitude e longitude em graus

Latitude e longitude localizam um ponto por meio de ângulos:

- **latitude** mede a posição ao norte ou ao sul do equador e varia de `-90°` a `+90°`;
- **longitude** mede a posição a leste ou oeste do meridiano de referência e normalmente varia de `-180°` a `+180°`.

Os hemisférios podem ser escritos com letras ou sinais. Norte e leste são positivos; sul e oeste são negativos. Assim, o par em graus decimais:

```text
-23.550520, -46.633308
```

representa `23.550520° S, 46.633308° W`, um ponto na cidade de São Paulo.

### O datum também faz parte da coordenada

Um par de números não descreve sozinho como a Terra foi modelada. É preciso saber o **datum**, o sistema de referência ao qual os ângulos estão vinculados.

O [World Geodetic System 1984][NGA WGS84], ou WGS 84, é a referência usada pelo GPS e aparece também nas estruturas de coordenadas do Google Maps. Outros datums podem produzir números diferentes para o mesmo local físico. Em aplicações comuns a diferença pode passar despercebida; em levantamento, navegação e integração de dados antigos, ela deixa de ser detalhe rapidamente.

### Latitude vem antes ou depois?

Nos tipos `LatLng` do Google, a ordem é latitude e longitude. Em GeoJSON, a posição segue a ordem longitude e latitude. Muitos sistemas GIS também falam em `x, y`, isto é, longitude antes de latitude.

Portanto, isto é ambíguo:

```python
point = (-23.550520, -46.633308)
```

Isto comunica melhor a intenção:

```python
point = {"latitude": -23.550520, "longitude": -46.633308}
```

Um par invertido pode continuar dentro dos intervalos válidos e viajar por vários sistemas sem gerar erro. O computador aceita educadamente e coloca o ponto no lugar errado.

## DD, DDM e DMS: os formatos mais comuns

Latitude e longitude podem ser escritas de três formas muito encontradas:

| Formato | Latitude | Longitude | Uso comum |
|---|---:|---:|---|
| DD — graus decimais | `-23.550520°` | `-46.633308°` | APIs, bancos de dados e aplicações |
| DDM — graus e minutos decimais | `23° 33.0312' S` | `46° 37.99848' W` | navegação e equipamentos de campo |
| DMS — graus, minutos e segundos | `23° 33' 1.872" S` | `46° 37' 59.9088" W` | mapas, documentos e leitura humana |

Em software eu prefiro guardar **DD**, com campos nomeados e o datum documentado. DDM e DMS são úteis na apresentação e na interoperabilidade com equipamentos, mas exigem mais partes para representar a mesma posição.

As conversões usam uma base sexagesimal:

```text
DD = graus + minutos/60 + segundos/3600
minutos decimais = parte fracionária de DD × 60
segundos = parte fracionária dos minutos × 60
```

Para a latitude de São Paulo:

```text
23.550520°
23° + (0.550520 × 60)'
23° 33.0312'
23° 33' + (0.0312 × 60)"
23° 33' 1.872"
```

O hemisfério sul aplica o sinal negativo ao valor final.

### Mais casas decimais não consertam o receptor

Adicionar dígitos aumenta a resolução da representação, não a exatidão da medição. Um receptor com erro de alguns metros não passa a localizar centímetros porque o programa imprimiu oito casas.

Além disso, a distância coberta por um grau de longitude diminui em direção aos polos. Uma tabela que converte casas decimais em metros sem mencionar a latitude é uma aproximação, não uma nova lei da geografia.

Outros sistemas também são importantes. UTM usa uma projeção em zonas e coordenadas métricas; Plus Codes codificam áreas; MGRS e GARS atendem outros contextos. Eles merecem textos próprios. Aqui, “todos os formatos” significa os formatos angulares DD, DDM e DMS e o campo usado pelo NMEA, não todas as maneiras já inventadas para descrever um lugar.

## Como funciona o NMEA 0183

A [NMEA][NMEA 0183] criou o NMEA 0183 para comunicação serial entre equipamentos de navegação. A interface clássica transmite dados em ASCII imprimível, de um *talker* para um ou mais *listeners*, a 4800 baud. Módulos modernos podem oferecer outras velocidades e interfaces, então o manual do receptor continua sendo a fonte da configuração real.

A estrutura que interessa ao parser é:

```text
$<talker><formatter>,campo1,campo2,...*<checksum>\r\n
```

Na sentença inicial:

```text
$GNRMC,123519.00,A,2333.0312,S,04637.99848,W,0.05,31.66,231126,,,A*43
│ │  │                                                             │  └─ CRLF
│ │  │                                                             └──── checksum
│ │  └────────────────────────────────────────────────────────────────── campos
│ └───────────────────────────────────────────────────────────────────── RMC
└─────────────────────────────────────────────────────────────────────── GN
```

- `$` inicia a sentença;
- `GN` é o *talker identifier*;
- `RMC` é o *sentence formatter*;
- as vírgulas separam campos, inclusive campos vazios;
- `*` separa os dados do checksum;
- `CRLF`, os bytes `\r\n`, termina a sentença.

O checksum é o XOR de cada byte entre `$` e `*`. Ele detecta vários erros de transmissão, mas não responde se a posição é boa. Uma sentença pode ter checksum perfeito e informar que não existe um *fix* válido.

A versão mais recente publicada pela associação é a [NMEA 0183 4.30][NMEA 4.30], com atualizações para as várias constelações GNSS. A especificação completa é licenciada. Exemplos encontrados na internet frequentemente documentam versões antigas ou implementações particulares; para um produto, compare o manual do receptor com a versão do padrão que ele declara suportar.

### Por que a coordenada NMEA parece errada?

O campo NMEA não está em graus decimais. Ele usa graus seguidos de minutos decimais:

```text
Latitude:  DDmm.mmmm
Longitude: DDDmm.mmmm
```

Logo:

```text
2333.0312,S    = 23° 33.0312' S
04637.99848,W  = 46° 37.99848' W
```

Interpretar `2333.0312` como `23.330312°` é um erro comum. Os dois primeiros dígitos da latitude são graus; na longitude, são três. O restante são minutos.

## Sentenças NMEA comuns em receptores GNSS

Não existe um ranking universal, e um equipamento pode habilitar apenas parte das mensagens. Estas são sentenças que aparecem com frequência em integrações:

| Sentença | Informação principal | Uso típico |
|---|---|---|
| `RMC` | posição, estado, data, hora, velocidade e rumo | leitura mínima para posição e movimento |
| `GGA` | posição, qualidade do *fix*, satélites, HDOP e altitude | posição acompanhada de indicadores de qualidade |
| `GSA` | modo do *fix*, satélites usados e DOP | diagnóstico da geometria |
| `GSV` | satélites visíveis e intensidade dos sinais | diagnóstico de recepção |
| `VTG` | rumo e velocidade sobre o solo | acompanhamento de movimento |
| `GLL` | latitude, longitude, hora e estado | posição geográfica compacta |

### RMC: dados mínimos recomendados

A documentação de receptores da NovAtel descreve `RMC` como dados mínimos recomendados. Na nossa sentença, os campos principais são:

```text
GNRMC,
123519.00,    horário UTC
A,            A = dados válidos; V = inválidos
2333.0312,S,  latitude
04637.99848,W,longitude
0.05,         velocidade sobre o solo em nós
31.66,        rumo verdadeiro
231126        data no formato ddmmyy
```

Não basta validar o checksum: o parser também deve exigir o estado `A` antes de usar a posição.

### GGA: posição e qualidade do fix

`GGA` acrescenta informações úteis para avaliar a solução:

```text
$GNGGA,123519.00,2333.0312,S,04637.99848,W,1,10,0.8,760.0,M,-5.0,M,,*53
```

Depois de latitude e longitude aparecem, entre outros campos:

- indicador de qualidade do *fix*;
- quantidade de satélites usados;
- HDOP;
- altitude em relação ao nível médio do mar;
- separação geoidal.

Qualidade `0` significa ausência de um *fix* válido. E HDOP baixo não é um certificado universal de exatidão: ele descreve a contribuição da geometria dos satélites, não todos os erros do sistema.

## Lendo bytearray e convertendo coordenadas com Python

Uma chamada de leitura serial não promete devolver uma sentença inteira. Ela pode terminar no meio do checksum, trazer três sentenças juntas ou começar com bytes que sobraram da leitura anterior.

O fluxo seguro é:

```text
bytearray → buffer → procura CRLF → valida checksum e estado → interpreta → converte
```

O exemplo reduzido abaixo gera uma sentença `RMC`, divide os bytes em pedaços irregulares, reconstrói a linha e imprime a posição em DD, DDM, DMS e no formato de campo NMEA:

```python
def checksum(payload: bytes) -> int:
    result = 0
    for byte in payload:
        result ^= byte
    return result


def make_sentence(payload: str) -> bytearray:
    data = payload.encode("ascii")
    return bytearray(b"$" + data + f"*{checksum(data):02X}\r\n".encode())


def lines_from_chunks(chunks):
    buffer = bytearray()
    for chunk in chunks:
        buffer.extend(chunk)
        while (end := buffer.find(b"\r\n")) >= 0:
            line = bytes(buffer[:end])
            del buffer[: end + 2]
            if (start := line.find(b"$")) >= 0:
                yield line[start:]


def validate(line: bytes) -> str:
    payload, received = line[1:].rsplit(b"*", 1)
    if checksum(payload) != int(received, 16):
        raise ValueError("checksum incorreto")
    return payload.decode("ascii")


def parse_coordinate(value: str, hemisphere: str, degree_digits: int) -> float:
    degrees = int(value[:degree_digits])
    minutes = float(value[degree_digits:])
    if not 0 <= minutes < 60:
        raise ValueError("minutos fora do intervalo")

    decimal = degrees + minutes / 60
    return -decimal if hemisphere in {"S", "W"} else decimal


def to_ddm(value: float, latitude: bool) -> str:
    hemisphere = (
        ("N" if value >= 0 else "S")
        if latitude
        else ("E" if value >= 0 else "W")
    )
    absolute = abs(value)
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60
    return f"{degrees}° {minutes:.6f}' {hemisphere}"


def to_dms(value: float, latitude: bool) -> str:
    hemisphere = (
        ("N" if value >= 0 else "S")
        if latitude
        else ("E" if value >= 0 else "W")
    )
    absolute = abs(value)
    degrees = int(absolute)
    decimal_minutes = (absolute - degrees) * 60
    minutes = int(decimal_minutes)
    seconds = (decimal_minutes - minutes) * 60
    return f'{degrees}° {minutes}\' {seconds:.6f}" {hemisphere}'


def to_nmea(value: float, latitude: bool) -> tuple[str, str]:
    hemisphere = (
        ("N" if value >= 0 else "S")
        if latitude
        else ("E" if value >= 0 else "W")
    )
    absolute = abs(value)
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60
    width = 2 if latitude else 3
    return f"{degrees:0{width}d}{minutes:09.6f}", hemisphere


payload = "GNRMC,123519.00,A,2333.0312,S,04637.99848,W,0.05,31.66,231126,,,A"
stream = make_sentence(payload)
chunks = [stream[:7], stream[7:19], stream[19:41], stream[41:]]

for line in lines_from_chunks(chunks):
    fields = validate(line).split(",")
    if fields[0].endswith("RMC") and fields[2] == "A":
        latitude = parse_coordinate(fields[3], fields[4], 2)
        longitude = parse_coordinate(fields[5], fields[6], 3)
        lat_nmea = to_nmea(latitude, True)
        lon_nmea = to_nmea(longitude, False)

        print(f"DD:   {latitude:.8f}, {longitude:.8f}")
        print(f"DDM:  {to_ddm(latitude, True)}, {to_ddm(longitude, False)}")
        print(f"DMS:  {to_dms(latitude, True)}, {to_dms(longitude, False)}")
        print(f"NMEA: {lat_nmea[0]},{lat_nmea[1]},{lon_nmea[0]},{lon_nmea[1]}")
```

A saída é:

```text
DD:   -23.55052000, -46.63330800
DDM:  23° 33.031200' S, 46° 37.998480' W
DMS:  23° 33' 1.872000" S, 46° 37' 59.908800" W
NMEA: 2333.031200,S,04637.998480,W
```

O [exemplo completo no repositório][exemplo Python] também:

- interpreta `RMC` e `GGA`;
- rejeita checksum incorreto;
- rejeita `RMC` com estado inválido e `GGA` sem *fix*;
- recupera sentenças fragmentadas entre vários `bytearray`;
- ignora ruído antes de `$`;
- inclui testes com `unittest`.

Para executá-lo:

```bash
cd exemplos/gps-nmea-python
python3 gps_nmea.py
python3 -m unittest -v
```

### Trocando a simulação por uma porta serial

Com `pyserial`, a origem dos pedaços muda, mas o buffer e o parser continuam úteis:

```python
import serial

with serial.Serial("/dev/ttyUSB0", 9600, timeout=1) as port:
    while True:
        chunk = bytearray(port.read(64))
        # Entregue chunk ao mesmo acumulador usado na simulação.
```

Não copie `9600` por tradição. Configure velocidade, bits de dados, paridade e mensagens conforme o manual do receptor. A melhor velocidade serial é aquela em que os dois lados concordam; qualquer outra produz uma coleção bastante criativa de bytes.

Em produção eu também limitaria o tamanho do buffer, registraria contadores de sentenças inválidas e trataria desconexão e reconexão. O exemplo concentra-se na conversão, não em substituir uma biblioteca NMEA madura.

## De onde vêm latitude e longitude no Google Maps?

“Veio do Google Maps” pode descrever três fluxos diferentes.

### Geocodificação: endereço para coordenada

A [Geocoding API][Google Geocoding] transforma um endereço ou Place ID em uma localização. Na versão 4, uma resposta pode conter:

```json
{
  "location": {
    "latitude": -23.55052,
    "longitude": -46.633308
  }
}
```

Os campos são números em graus decimais. O tipo [`LatLng` do Google][Google LatLng] usa latitude entre `-90` e `90`, longitude entre `-180` e `180` e, salvo indicação em contrário, segue WGS 84.

O caminho inverso é a **geocodificação reversa**: o programa envia latitude e longitude e recebe endereços ou áreas correspondentes. Isso não significa que a coordenada foi medida por GPS. Um resultado de geocodificação pode representar o centro de um imóvel, uma entrada, um ponto interpolado ou outra geometria mantida pelo serviço.

### Clique, marcador ou centro do mapa

Na Maps JavaScript API, uma posição costuma aparecer como `LatLng` ou `LatLngLiteral`:

```javascript
const position = {
  lat: -23.550520,
  lng: -46.633308,
};
```

O mapa recebe uma coordenada e a desenha. Ele não precisa conhecer a sentença NMEA que existiu antes dela — se é que existiu alguma.

### Posição do dispositivo no navegador

Quando um site pede a posição atual, normalmente usa a [Geolocation API do W3C][W3C Geolocation]:

```javascript
navigator.geolocation.getCurrentPosition(({ coords }) => {
  console.log(coords.latitude, coords.longitude, coords.accuracy);
});
```

O navegador solicita permissão ao usuário e decide como obter a localização. A fonte pode combinar GNSS, Wi-Fi, rede celular, endereço IP e outros sinais disponíveis. O Google Maps pode exibir essa posição, mas não é correto concluir que a Maps API leu diretamente o receptor GPS.

Em resumo:

| Origem | Entrada | Saída principal |
|---|---|---|
| Receptor GNSS | sinais das constelações | posição, tempo e qualidade |
| Geocoding API | endereço ou Place ID | latitude e longitude |
| Geocodificação reversa | latitude e longitude | endereços relacionados |
| Geolocation API do navegador | permissão e sensores/fontes do dispositivo | posição e estimativa de acurácia |
| API de mapas | coordenada | representação visual e operações de mapa |

## Erros que merecem um teste próprio

Alguns erros são simples de escrever e difíceis de perceber olhando o mapa:

1. interpretar `2333.0312` como `23.330312°`;
2. inverter latitude e longitude;
3. esquecer que sul e oeste são negativos em DD;
4. usar vírgula como separador decimal dentro de uma sentença que já usa vírgulas entre campos;
5. supor que cada leitura serial contém exatamente uma sentença;
6. aceitar checksum válido sem verificar `A/V` em `RMC` ou a qualidade do `GGA`;
7. codificar apenas `$GPRMC` e rejeitar `$GNRMC` de um receptor multi-GNSS;
8. misturar altitudes referidas ao elipsoide e ao nível médio do mar;
9. descartar horário, datum e indicadores de qualidade ao salvar a coordenada;
10. chamar qualquer ponto devolvido por geocodificação de “posição do GPS”.

Depois de obter duas posições confiáveis, ainda surge outra pergunta: qual é a distância entre elas? O post [Distância entre Dois Pontos de uma Esfera](/posts/algorithms/distancia-dois-pontos-esfera/) apresenta Haversine, Vincenty e os limites dessas aproximações.

## O que estudar depois

GPS em software rende mais assunto do que uma única sentença consegue carregar. Alguns caminhos úteis são:

- **qualidade da posição:** acurácia, precisão, resolução, HDOP, VDOP e PDOP;
- **altitude:** elipsoide WGS 84, geoide e nível médio do mar;
- **tempo GNSS:** GPS Time, UTC, segundos bissextos e sincronização do Linux;
- **correções:** DGPS, RTK, PPP e o protocolo RTCM;
- **outros transportes:** NMEA 2000 e protocolos binários como UBX;
- **projeções:** Web Mercator, UTM e a diferença entre coordenada angular e distância;
- **armazenamento:** GeoJSON, PostGIS, índices espaciais e ordem dos eixos;
- **trajetórias:** ruído, filtros, rumo, velocidade, geofencing e detecção de parada;
- **privacidade:** consentimento, retenção, arredondamento e risco de rastreamento;
- **testes:** reprodução de logs NMEA, perda de bytes, checksums ruins e campos vazios.

Na fronteira com o hardware, NMEA é texto. Dentro da aplicação, eu prefiro uma estrutura com latitude, longitude, datum, instante, validade e qualidade. DD, DDM e DMS viram então formatos de saída, não três verdades diferentes mantidas em paralelo. Isso reduz conversões espalhadas pelo sistema e deixa as vírgulas do NMEA como problema apenas do parser — onde elas já dão trabalho suficiente.

## Referências

- [NMEA 0183 — página oficial do padrão][NMEA 0183]
- [NMEA 0183 versão 4.30 — comunicado oficial][NMEA 4.30]
- [NGA — World Geodetic System 1984][NGA WGS84]
- [NGA — Coordinate Systems][NGA Coordinate Systems]
- [USGS — conversão entre graus decimais e DMS][USGS GNIS]
- [USGS — distância representada por grau, minuto e segundo][USGS Degrees]
- [NovAtel OEM7 — sentença GPRMC/GNRMC][NovAtel RMC]
- [NovAtel OEM7 — sentença GPGGA/GNGGA][NovAtel GGA]
- [Google Geocoding API][Google Geocoding]
- [Google Maps — tipo LatLng][Google LatLng]
- [Google Maps JavaScript API — coordenadas][Google Coordinates]
- [W3C — Geolocation API][W3C Geolocation]
- [IETF RFC 7946 — GeoJSON][GeoJSON]
- [pySerial — documentação da API][pySerial]

[NMEA 0183]: https://www.nmea.org/nmea-0183.html
[NMEA 4.30]: https://www.nmea.org/uploads/1/4/0/7/140761515/nmea_0183_v430_press_release.pdf
[NGA WGS84]: https://earth-info.nga.mil/?action=wgs84&dir=wgs84
[NGA Coordinate Systems]: https://earth-info.nga.mil/?action=coordsys&dir=coordsys
[USGS GNIS]: https://www.usgs.gov/us-board-on-geographic-names/what-geographic-names-information-system-gnis
[USGS Degrees]: https://www.usgs.gov/faqs/how-much-distance-does-a-degree-minute-and-second-cover-your-maps
[NovAtel RMC]: https://docs.novatel.com/OEM7/Content/Logs/GPRMC.htm
[NovAtel GGA]: https://docs.novatel.com/OEM7/Content/Logs/GPGGA.htm
[Google Geocoding]: https://developers.google.com/maps/documentation/geocoding
[Google LatLng]: https://developers.google.com/maps/documentation/geocoding/reference/rpc/google.type
[Google Coordinates]: https://developers.google.com/maps/documentation/javascript/reference/coordinates
[W3C Geolocation]: https://www.w3.org/TR/geolocation/
[GeoJSON]: https://www.rfc-editor.org/rfc/rfc7946.html
[pySerial]: https://pyserial.readthedocs.io/en/latest/pyserial_api.html
[exemplo Python]: https://github.com/danieltak/danieltak-blog/tree/master/exemplos/gps-nmea-python
