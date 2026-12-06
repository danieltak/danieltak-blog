---
title: "Libxml2 em C++ para ler e escrever XML"
date: '2026-12-06T00:00:00-03:00'
tags: ["XML", "libxml2", "RAII"]
categorias: ["C++"]
author: "danieltak"
showToc: true
draft: false
description: "Leia e escreva XML em arquivo ou memória com libxml2 e C++. Veja como acessar atributos, escolher entre DOM, SAX e reader e liberar recursos com RAII."
cover:
    image: images/libxml2-cpp/arvore-xml.webp
    alt: "Uma folha com marcas de XML dá origem a uma árvore de nós de papel ao lado do símbolo C++"
    caption: "Ilustração gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
---

Você recebe um XML de configuração e precisa ler um atributo sem perder os caracteres acentuados. Depois, precisa gerar um XML parecido e enviar o resultado sem gravar um arquivo temporário. A **libxml2** oferece APIs para os dois casos. Como a biblioteca expõe uma API em C, vale decidir logo de início quem libera cada objeto. Em C++, um `std::unique_ptr` com a função de liberação certa resolve boa parte disso.

## Parser ou reader? DOM, SAX e pull na prática

| API | Como você lê | Quando faz sentido |
| --- | --- | --- |
| Árvore (DOM) | `xmlReadFile` ou `xmlReadMemory` monta a árvore do documento | Configurações e documentos que você precisa revisitar, editar ou consultar com XPath |
| Reader (pull) | Seu código chama `xmlTextReaderRead` para avançar | Inspeção sequencial, extração de alguns campos ou processamento de arquivos grandes sem guardar a árvore inteira |
| SAX | O parser chama as funções que você registrou para eventos como a abertura de um elemento | Processamento em fluxo quando seu programa já organiza o trabalho em callbacks |

O tamanho importa, mas o padrão de acesso costuma decidir. Se você precisa voltar a um nó anterior, a árvore simplifica o código. Se o trabalho é passar por uma série de registros uma vez, eu começaria pelo reader. Ele também permite encerrar a leitura quando você encontra o que procura. A parte restante fica sem verificação. Para detectar um erro no final, avance até o fim e distinga o retorno `0` (fim) de `-1` (erro). Cada retorno `1` indica que o reader avançou para outro nó.

Na API de `libxml/parser.h`, a família `xmlRead*` devolve um `xmlDoc*` com a árvore pronta. A mesma biblioteca também oferece SAX, que chama seus callbacks conforme encontra eventos como abertura de elementos e texto. Já a API de `libxml/xmlreader.h` oferece um cursor `xmlTextReader*`. Com `xmlReaderForFile` ou `xmlReaderForMemory` você cria esse cursor e decide, a cada chamada a `xmlTextReaderRead`, quando avançar. Essa é a diferença entre um parser que entrega eventos via callbacks e uma interface *pull*, na qual seu código pede o próximo nó.

`xmlParseFile` e `xmlParseMemory` estão depreciadas. A documentação recomenda `xmlReadFile` para arquivo e `xmlReadMemory` para memória. `xmlReadFile` segue documentada como função de conveniência para carregar uma árvore a partir de um arquivo. Se precisar configurar um contexto de parser explicitamente, use `xmlNewParserCtxt` com `xmlCtxtReadFile`. [API do parser](https://gnome.pages.gitlab.gnome.org/libxml2/html/parser_8h.html) · [API do reader](https://gnome.pages.gitlab.gnome.org/libxml2/html/xmlreader_8h.html)

## Escrever e ler um XML de ponta a ponta

O programa abaixo gera uma configuração de sensor, lê o resultado e imprime um atributo e o texto do elemento. Por padrão, faz tudo em memória. Se você passar um caminho, ele grava o XML nesse arquivo e o relê. Use um caminho de saída que possa ser sobrescrito.

Salve como `sensor.cpp`. Em Debian ou Ubuntu, as dependências de compilação estão nos pacotes `g++`, `pkg-config` e `libxml2-dev`.

```cpp
#include <libxml/parser.h>
#include <libxml/tree.h>
#include <libxml/xmlwriter.h>

#include <iostream>
#include <memory>

int main(int argc, char* argv[]) {
    if (argc > 2) {
        std::cerr << "Uso: " << argv[0] << " [saida.xml]\n";
        return 1;
    }

    using Buffer = std::unique_ptr<xmlBuffer, decltype(&xmlBufferFree)>;
    using Writer = std::unique_ptr<xmlTextWriter, decltype(&xmlFreeTextWriter)>;
    using Documento = std::unique_ptr<xmlDoc, decltype(&xmlFreeDoc)>;
    using Texto = std::unique_ptr<xmlChar, decltype(xmlFree)>;

    const char* caminho = argc == 2 ? argv[1] : nullptr;
    Buffer buffer(caminho ? nullptr : xmlBufferCreate(), xmlBufferFree);
    if (!caminho && !buffer) {
        std::cerr << "Não foi possível criar o buffer.\n";
        return 1;
    }

    Writer writer(caminho ? xmlNewTextWriterFilename(caminho, 0)
                          : xmlNewTextWriterMemory(buffer.get(), 0),
                  xmlFreeTextWriter);
    if (!writer ||
        xmlTextWriterStartDocument(writer.get(), nullptr, "UTF-8", nullptr) < 0 ||
        xmlTextWriterStartElement(writer.get(), BAD_CAST "sensor") < 0 ||
        xmlTextWriterWriteAttribute(writer.get(), BAD_CAST "id", BAD_CAST "s1") < 0 ||
        xmlTextWriterWriteString(writer.get(), BAD_CAST "Pressão & vazão") < 0 ||
        xmlTextWriterEndElement(writer.get()) < 0 ||
        xmlTextWriterEndDocument(writer.get()) < 0) {
        std::cerr << "Falha ao escrever o XML.\n";
        return 1;
    }
    writer.reset();

    Documento doc(
        caminho ? xmlReadFile(caminho, nullptr, XML_PARSE_NONET)
                : xmlReadMemory(
                      reinterpret_cast<const char*>(xmlBufferContent(buffer.get())),
                      xmlBufferLength(buffer.get()), "sensor.xml", nullptr, XML_PARSE_NONET),
        xmlFreeDoc);
    if (!doc) {
        std::cerr << "Falha ao ler o XML.\n";
        return 1;
    }

    xmlNode* raiz = xmlDocGetRootElement(doc.get());
    if (!raiz || raiz->ns || !xmlStrEqual(raiz->name, BAD_CAST "sensor")) {
        std::cerr << "Elemento raiz inesperado.\n";
        return 1;
    }

    Texto id(xmlGetNoNsProp(raiz, BAD_CAST "id"), xmlFree);
    Texto nome(xmlNodeGetContent(raiz), xmlFree);
    if (!id || !nome) {
        std::cerr << "Falha ao ler o atributo ou o conteúdo.\n";
        return 1;
    }

    std::cout << "id=" << reinterpret_cast<const char*>(id.get()) << '\n'
              << "texto=" << reinterpret_cast<const char*>(nome.get()) << '\n';
}
```

```bash
g++ -std=c++17 -Wall -Wextra -pedantic sensor.cpp -o sensor \
    $(pkg-config --cflags --libs libxml-2.0)
./sensor
./sensor sensor.xml
```

As duas execuções imprimem os mesmos valores.

```text
id=s1
texto=Pressão & vazão
```

No arquivo, o writer grava `&amp;` no lugar do `&`. Quando o parser lê esse XML, `xmlNodeGetContent` devolve o texto com `&` novamente. Por isso vale passar o texto diretamente a `xmlTextWriterWriteString` e deixar a biblioteca fazer o escape.

### Escrever para a memória com `xmlNewTextWriterMemory`

Ao executar `./sensor`, o programa cria um `xmlBuffer` com `xmlBufferCreate` e o passa a `xmlNewTextWriterMemory(buffer.get(), 0)`. As chamadas a `xmlTextWriterStartElement`, `xmlTextWriterWriteAttribute` e `xmlTextWriterWriteString` escrevem nesse destino. Use `0` no segundo argumento desse writer.

Depois de verificar o retorno de `xmlTextWriterEndDocument` e liberar o writer, leia os bytes com `xmlBufferContent` e `xmlBufferLength`. O ponteiro para os bytes depende da vida útil do buffer. Copie o conteúdo se precisar usá-lo depois de liberar o buffer. [API de escrita](https://gnome.pages.gitlab.gnome.org/libxml2/html/xmlwriter_8h.html)

### Escrever para arquivo com `xmlNewTextWriterFilename`

Ao executar `./sensor sensor.xml`, o destino passa a ser `xmlNewTextWriterFilename(caminho, 0)`. O primeiro argumento identifica o arquivo, e `0` desativa a compressão. A sequência de chamadas para produzir o documento é a mesma. Verifique se a criação devolveu um writer e se as operações retornaram um valor negativo. O exemplo finaliza o documento e libera o writer antes de abrir o arquivo com `xmlReadFile`. [API de escrita](https://gnome.pages.gitlab.gnome.org/libxml2/html/xmlwriter_8h.html)

### Ler da memória com `xmlReadMemory`

`xmlReadMemory(bytes, tamanho, url_base, codificacao, opcoes)` interpreta os bytes e devolve um `xmlDoc*` ou `nullptr` em caso de falha. O tamanho é um `int` em bytes e exclui o terminador nulo. Se a entrada for um `std::string` arbitrariamente grande, verifique se `size()` cabe em `int` antes de convertê-lo. No exemplo, `xmlBufferLength` já fornece esse tipo.

`"sensor.xml"` é a URL base lógica do documento. Os bytes vêm do buffer. Com `nullptr` no argumento de codificação, o parser segue as regras de detecção do XML, incluindo a declaração de codificação quando houver. Assim como em `xmlReadFile`, o documento retornado deve ser liberado com `xmlFreeDoc`. [API do parser](https://gnome.pages.gitlab.gnome.org/libxml2/html/parser_8h.html)

## Converter `xmlChar` em C++

`xmlChar` é um alias de `unsigned char` usado pela biblioteca para os bytes de strings UTF-8. Use `BAD_CAST` quando uma função espera `const xmlChar*` e você já tem um literal UTF-8. Na direção inversa, use `reinterpret_cast<const char*>` para ler esses mesmos bytes como texto C++. Verifique se o ponteiro é válido antes de usá-lo. Ambos os casts preservam os bytes e mantêm a propriedade da memória como estava.

```cpp
// Trecho do exemplo, depois de verificar que id tem um valor.
const xmlChar* chave = BAD_CAST "id";
const char* bytes = reinterpret_cast<const char*>(id.get());
std::string copia(bytes);  // Requer <string> e sobrevive à liberação de id.
```

Se a string de entrada estiver em outra codificação, converta-a para UTF-8 antes de adaptar o ponteiro. [API de strings](https://gnome.pages.gitlab.gnome.org/libxml2/html/xmlstring_8h.html)

## Liberar os objetos da libxml2

O documento é dono da raiz devolvida por `xmlDocGetRootElement` e dos nós que continuam ligados à árvore. Use esses ponteiros enquanto o documento existir. Strings devolvidas por `xmlGetNoNsProp`, `xmlGetNsProp` ou `xmlNodeGetContent` são alocações que o chamador libera. Em C++, associe a função certa a cada `std::unique_ptr` para liberar os objetos também nas saídas antecipadas.

| Recurso criado ou alocado | Como liberar |
| --- | --- |
| Documento retornado por `xmlReadFile` ou `xmlReadMemory` | `xmlFreeDoc` |
| String retornada por uma função de leitura de atributo ou conteúdo | `xmlFree` |
| Contexto criado por `xmlNewParserCtxt` | `xmlFreeParserCtxt` |
| Reader criado por `xmlReaderForFile` ou `xmlReaderForMemory` | `xmlFreeTextReader` |
| Writer criado por `xmlNewTextWriterFilename` ou `xmlNewTextWriterMemory` | `xmlFreeTextWriter` |
| Buffer criado por `xmlBufferCreate` | `xmlBufferFree`, após o writer que o usa |

O buffer é declarado antes do writer no exemplo para que o C++ destrua os dois na ordem inversa. No caminho de sucesso, `writer.reset()` antecipa essa liberação para antes da leitura. O ponteiro de `xmlBufferContent` é emprestado e desaparece junto com o buffer. [API da árvore](https://gnome.pages.gitlab.gnome.org/libxml2/html/tree_8h.html)

## Como ler um atributo

Se você conhece o nome do atributo, use `xmlGetNoNsProp(no, BAD_CAST "id")` para um atributo sem namespace. Use `xmlGetNsProp(no, nome_local, uri)` para um atributo com namespace. Em `m:unidade="px"`, o nome local é `unidade`, e a URI vem da declaração `xmlns:m`. O prefixo pode mudar em outro documento sem alterar o significado do atributo.

Quando precisar enumerar os atributos, percorra a lista a partir de `no->properties` pelos links `attr->next`. Cada `xmlAttr*` pertence ao nó. Seu nome está em `attr->name`, e um eventual namespace está em `attr->ns`. Para encontrar um atributo específico, as funções por nome evitam que você dependa da ordem dessa lista. O exemplo a seguir lê um atributo de cada tipo. [API da árvore](https://gnome.pages.gitlab.gnome.org/libxml2/html/tree_8h.html)

## Como ler um SVG embutido em XML

Salve este arquivo como `figura.xml`. O atributo `viewBox` é sem namespace, mesmo dentro de um elemento SVG. `m:unidade` pertence ao namespace de exemplo.

```xml
<figura>
  <posicao>1</posicao>
  <svg xmlns="http://www.w3.org/2000/svg" xmlns:m="urn:exemplo:medidas"
       viewBox="0 0 100 40" m:unidade="px">
    <rect width="100" height="40" fill="teal"/>
  </svg>
</figura>
```

O programa abaixo procura o SVG entre os filhos diretos. O primeiro filho pode ser uma quebra de linha, um comentário ou outro elemento. Depois de localizar o nó pelo nome local e pela URI, o programa lê os atributos e usa `xmlNodeDump` para enviar a marcação do SVG à saída padrão.

```cpp
#include <libxml/parser.h>
#include <libxml/tree.h>

#include <iostream>
#include <memory>

int main() {
    using Documento = std::unique_ptr<xmlDoc, decltype(&xmlFreeDoc)>;
    using Buffer = std::unique_ptr<xmlBuffer, decltype(&xmlBufferFree)>;
    using Texto = std::unique_ptr<xmlChar, decltype(xmlFree)>;

    Documento doc(xmlReadFile("figura.xml", nullptr, XML_PARSE_NONET), xmlFreeDoc);
    xmlNode* raiz = doc ? xmlDocGetRootElement(doc.get()) : nullptr;
    if (!raiz) {
        std::cerr << "Falha ao ler figura.xml.\n";
        return 1;
    }

    xmlNode* svg = nullptr;
    for (xmlNode* no = raiz->children; no; no = no->next) {
        if (no->type == XML_ELEMENT_NODE && no->ns &&
            xmlStrEqual(no->name, BAD_CAST "svg") &&
            xmlStrEqual(no->ns->href, BAD_CAST "http://www.w3.org/2000/svg")) {
            svg = no;
            break;
        }
    }
    if (!svg) {
        std::cerr << "SVG não encontrado.\n";
        return 1;
    }

    Texto viewBox(xmlGetNoNsProp(svg, BAD_CAST "viewBox"), xmlFree);
    Texto unidade(xmlGetNsProp(svg, BAD_CAST "unidade",
                               BAD_CAST "urn:exemplo:medidas"), xmlFree);
    if (!viewBox || !unidade) {
        std::cerr << "Falta viewBox ou m:unidade.\n";
        return 1;
    }
    std::cerr << "viewBox=" << reinterpret_cast<const char*>(viewBox.get()) << '\n'
              << "unidade=" << reinterpret_cast<const char*>(unidade.get()) << '\n';

    Buffer saida(xmlBufferCreate(), xmlBufferFree);
    if (!saida || xmlNodeDump(saida.get(), doc.get(), svg, 0, 0) < 0) {
        std::cerr << "Falha ao serializar o SVG.\n";
        return 1;
    }
    std::cout.write(reinterpret_cast<const char*>(xmlBufferContent(saida.get())),
                    xmlBufferLength(saida.get()));
    return std::cout ? 0 : 1;
}
```

Salve o código como `extrair-svg.cpp` e rode no diretório de `figura.xml`.

```bash
g++ -std=c++17 -Wall -Wextra -pedantic extrair-svg.cpp -o extrair-svg \
    $(pkg-config --cflags --libs libxml-2.0)
./extrair-svg > extraido.svg
```

O terminal mostra `viewBox=0 0 100 40` e `unidade=px`. O arquivo `extraido.svg` recebe o elemento com o retângulo. Como as duas declarações de namespace estão no próprio `<svg>`, elas acompanham o trecho. Se vierem de um ancestral, garanta que as declarações necessárias estejam presentes antes de usar a saída como documento independente.

## Como detectar mudanças no arquivo

Se o objetivo for só descobrir se o arquivo mudou desde a última leitura, compare um hash dos bytes. Isso também detecta mudanças de indentação. Para saber se a configuração efetiva mudou, compare os campos que o programa realmente usa.

## Referências

- [Documentação oficial da libxml2](https://gnome.pages.gitlab.gnome.org/libxml2/html/index.html)
- [XML parser, o panorama anterior do blog]({{< relref "posts/Misc/xml.md" >}})
