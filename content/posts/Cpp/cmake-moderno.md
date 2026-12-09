---
title: "CMake moderno na prática com C++"
date: '2026-12-08T21:00:00-03:00'
tags: ["CMake", "CTest", "Build"]
categorias: ["C++"]
author: "danieltak"
showToc: true
draft: false
description: "Aprenda a usar CMake moderno em C++ com alvos, dependências, testes e presets compartilhados entre o desenvolvimento local e a CI."
cover:
    image: images/cmake-moderno/grafo-de-build-cmake.png
    alt: "Dois arquivos-fonte ligados a uma biblioteca da qual saem conexões para dois alvos"
    caption: "Ilustração gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
---

Um projeto C++ começa com um executável e um comando de compilação. Depois vem a primeira biblioteca, o primeiro teste e alguém que precisa compilar tudo em outro sistema. Quando o teste só funciona na máquina que conhece o caminho dos cabeçalhos de cor, é hora de colocar esse conhecimento no build.

O CMake descreve os arquivos, os requisitos e as dependências de cada componente. A partir dessa descrição, ele configura o projeto e gera os arquivos que serão usados por ferramentas como Ninja e Make ou por ambientes como Visual Studio e Xcode. Na etapa de build, a ferramenta escolhida aciona o compilador e o linker. Isso permite compartilhar o mesmo `CMakeLists.txt` entre ambientes que usam compiladores e geradores diferentes.

A unidade de trabalho no CMake moderno é o **alvo** (*target*). Um executável, uma biblioteca e até uma biblioteca externa importada podem ser alvos. Cada um declara seus próprios requisitos e o CMake propaga o que os consumidores precisam. [An Introduction to Modern CMake][modern] · [Effective Modern CMake][effective]

Hoje, a escolha faz mais diferença quando o projeto precisa circular entre ambientes. A IDE pode ler o projeto CMake, o terminal pode compilar com Ninja e a CI pode executar os testes com CTest. Se você escolher Make ou Ninja, a opção `CMAKE_EXPORT_COMPILE_COMMANDS=ON` ainda gera um `compile_commands.json` com as invocações do compilador, que ferramentas como o `clangd` usam para interpretar o código com as mesmas flags do build. [Documentação da opção][compile-commands]

## Uma biblioteca, um programa e um teste

O exemplo soma uma sequência de inteiros. A biblioteca aceita um `std::span`, então tanto o programa quanto o teste podem passar seus próprios dados sem copiá-los.

[Veja o projeto completo no GitHub (`exemplos/cmake-moderno`)][example-github] ou baixe os arquivos individualmente pelos links do artigo.

- [`include/soma.hpp`][example-header] declara a interface pública, que usa `std::span` do C++20.
- [`src/soma.cpp`][example-library] implementa a soma. O valor inicial `0LL` faz com que o acumulador de `std::accumulate` tenha tipo `long long`.
- [`src/main.cpp`][example-main] usa a biblioteca e imprime `6`.
- [`tests/soma_test.cpp`][example-test] verifica a soma de uma sequência e de uma entrada vazia. Um retorno diferente de zero sinaliza falha ao CTest também em Release.

O [`CMakeLists.txt`][example-cmake] declara como esses arquivos se relacionam. Estas são as linhas que criam a biblioteca e o executável.

```cmake
add_library(soma STATIC src/soma.cpp)
target_include_directories(soma PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")
target_compile_features(soma PUBLIC cxx_std_20)

add_executable(soma_cli src/main.cpp)
target_link_libraries(soma_cli PRIVATE soma)
```

Repare que `soma_cli` e `soma_test` declaram uma dependência de `soma` e já recebem o caminho de `include/` e o requisito de C++20. O cabeçalho público usa `std::span`, que exige esse padrão. Se o requisito fosse `PRIVATE` na biblioteca, os consumidores teriam de configurá-lo por conta própria, mesmo que o problema ficasse escondido num compilador que já adota C++20 por padrão. [Manual de alvos e requisitos de uso][buildsystem]

| Escopo | Vale para o próprio alvo | Propaga aos consumidores |
| --- | --- | --- |
| `PRIVATE` | Sim | — |
| `PUBLIC` | Sim | Sim |
| `INTERFACE` | — | Sim |

Para bibliotecas estáticas há uma nuance. Uma dependência de linkagem `PRIVATE` ainda pode precisar aparecer na linkagem final do executável, pois o arquivo estático não incorpora automaticamente o código das bibliotecas das quais depende. O CMake pode propagar essa dependência para a linkagem, sem repassar seus requisitos de compilação.

## Configure, compile e teste

Abra `exemplos/cmake-moderno` na sua cópia do repositório. Com CMake 3.25 ou superior, um compilador C++20 e as ferramentas do gerador escolhido, execute os comandos desse diretório.

```bash
cmake -S . -B build
cmake --build build --config Debug --parallel
ctest --test-dir build --build-config Debug --output-on-failure
```

`-S` aponta para o código-fonte e `-B` para os arquivos gerados. Esse segundo diretório guarda o `CMakeCache.txt`, que registra escolhas como o gerador, o compilador e os caminhos detectados. Use outro diretório de build ao trocar de compilador ou gerador. Para selecionar Ninja, quando instalado, acrescente `-G Ninja` na primeira configuração desse diretório.

Geradores com múltiplas configurações, como Visual Studio e Ninja Multi-Config, selecionam Debug ou Release no build com `--config`. Em geradores de configuração única, como Ninja e Unix Makefiles, passe `-DCMAKE_BUILD_TYPE=Debug` no primeiro comando para escolher o tipo de build durante a configuração. [Manual de linha de comando do CMake][cli]

## Presets para rodar os mesmos passos na CI

Quando a equipe precisa lembrar uma lista de opções `-D`, vale registrar uma configuração compartilhada. O [`CMakePresets.json`][example-presets] do exemplo define um preset `dev` para cada etapa e usa o esquema 6, disponível desde o CMake 3.25, para reunir configuração, build e testes em um *workflow*.

```bash
cmake --workflow --preset dev
```

O arquivo deixa a escolha do gerador a cargo do ambiente. Um projeto pode declarar `"generator": "Ninja"` se a equipe e a CI tiverem Ninja instalado. Versione `CMakePresets.json` para compartilhar as opções do projeto. Guarde caminhos pessoais e ajustes locais em `CMakeUserPresets.json`, normalmente ignorado pelo Git. O preset organiza as opções, enquanto a imagem da CI ou o gerenciador de pacotes define as versões concretas do compilador e das dependências. [Manual de CMake Presets][presets]

## Dependências externas entram como alvos

Se a biblioteca já está instalada, `find_package()` procura uma configuração de pacote ou um módulo de busca. Quando o pacote oferece um **alvo importado**, prefira vinculá-lo diretamente. O [`CMakeLists.txt`][example-cmake] mostra isso com a libxml2. Depois de instalar os arquivos de desenvolvimento da biblioteca, ative a opção `SOMA_COM_LIBXML2` ao configurar o exemplo.

```bash
cmake -S . -B build/libxml2 -DSOMA_COM_LIBXML2=ON
cmake --build build/libxml2 --parallel
```

O alvo `LibXml2::LibXml2` reúne os caminhos de inclusão e as informações de linkagem identificadas pelo módulo do CMake. O projeto fica livre para receber a biblioteca do sistema, de um SDK ou de um gerenciador de pacotes configurado para o build. [Documentação de FindLibXml2][libxml-find] · [Exemplos de libxml2 em C++]({{< relref "libxml2-cpp" >}})

Quando a ideia é compilar uma dependência a partir do fonte como parte do mesmo projeto, `FetchContent` pode disponibilizá-la durante a configuração. Fixe uma revisão imutável ou um arquivo com hash verificado. Em CI sem acesso à rede, use fontes previamente disponíveis ou pacotes já instalados. Em um projeto com várias bibliotecas e versões, um gerenciador como Conan ou vcpkg ajuda a resolver e provisionar dependências. O CMake continua descrevendo como o projeto as consome. [Guia de dependências do CMake][dependencies]

## Do qmake ao CMake no Qt 6

No Qt 5, o próprio framework era compilado com **qmake**, e os arquivos `.pro` eram comuns nas aplicações. No Qt 6, o framework passou a usar CMake para compilar seus módulos. O qmake segue disponível para aplicações existentes. Para uma aplicação nova em Qt 6, eu começaria com CMake. É a escolha que acompanha o fluxo atual da documentação do Qt e permite declarar módulos como `Qt6::Widgets` ou `Qt6::Quick` como dependências do alvo da aplicação. [Mudanças no sistema de build do Qt 6][qt-buildsystem] · [Guia do Qt para CMake][qt-cmake-guide]

Ter um `.pro` é esperado em um projeto antigo. Ao migrar, use esse arquivo para identificar os fontes, recursos e módulos Qt que a aplicação precisa. Em um projeto com `QT += widgets`, por exemplo, o equivalente em CMake passa por localizar o componente `Widgets` com `find_package(Qt6 REQUIRED COMPONENTS Widgets)` e vincular o alvo `Qt6::Widgets` ao executável.

## Compilação cruzada com toolchains, SDKs e kits

Se você compila num PC x86-64 para uma placa Linux ARM, o PC é o *host* e a placa é o *alvo*. O compilador roda no PC e produz código para a placa. Os cabeçalhos e as bibliotecas usados na compilação precisam corresponder ao ambiente do alvo.

- A **toolchain** reúne ferramentas como o compilador cruzado e o linker.
- O **SDK** pode distribuir essa toolchain junto com scripts de configuração e um *sysroot*, o diretório que reúne cabeçalhos e bibliotecas compatíveis com a imagem do dispositivo. Um SDK gerado com Yocto é um exemplo. [Manual de SDKs do Yocto][yocto-sdk]
- O **kit do Qt Creator** reúne as escolhas da IDE para aquele alvo, como compilador, instalação do Qt, depurador e dispositivo. Um kit pode apontar para as ferramentas instaladas pelo SDK. [Documentação de kits do Qt Creator][qt-kits]

Na linha de comando, use o arquivo de toolchain fornecido pelo SDK ou pela integração da plataforma. Passe-o com `cmake --toolchain` na primeira configuração de um diretório de build, ou registre-o no preset do alvo com o campo `toolchainFile`. O arquivo informa ao CMake onde estão o compilador, o sistema-alvo e o *sysroot*. Quando o SDK inclui um script de ambiente, siga a documentação dele para carregar as variáveis antes de configurar. [Manual de toolchains do CMake][toolchains]

Com Qt, lembre que o `moc` e o `rcc` executam no **host**, enquanto as bibliotecas Qt vinculadas à aplicação são para o **alvo**. Se a instalação do Qt para o alvo oferece `qt-cmake`, esse comando já passa ao CMake o arquivo de toolchain do Qt. Mantenha o build cruzado em um diretório separado do nativo e execute os testes na placa ou num emulador configurado para rodar os binários do alvo. [Compilação de aplicações Qt pela linha de comando][qt-cmdline]

## O que muda ao manter um projeto antigo

`cmake_minimum_required()` estabelece a versão mínima e informa ao CMake quais políticas de comportamento o projeto adota. O CMake 4.0 removeu a compatibilidade com versões de políticas anteriores à 3.5. Isso explica por que uma dependência antiga pode falhar na configuração mesmo quando o projeto principal já declara um mínimo recente. Ao atualizar, teste a versão mais antiga que sua equipe pretende suportar e uma versão recente. O número do mínimo deve acompanhar os recursos usados e o suporte que você consegue verificar. [Notas do CMake 4.0][cmake4]

Para modernizar um projeto aos poucos, escolha uma biblioteca e rastreie de onde vêm seus caminhos de inclusão, opções de compilação e dependências. Mova os requisitos específicos dela para os comandos `target_*` correspondentes. Depois, faça um consumidor pequeno, como o teste do exemplo, compilar apenas declarando `target_link_libraries()`. Se ele precisar repetir caminhos ou flags que pertencem à biblioteca, a interface do alvo ainda precisa de ajuste.

## Referências

- [Henry Schreiner — An Introduction to Modern CMake][modern]
- [Manuel Binna — Effective Modern CMake][effective]
- [Documentação oficial do modelo de build do CMake][buildsystem]
- [Documentação oficial de CMake Presets][presets]
- [Guia oficial de dependências][dependencies]
- [Notas de versão do CMake 4.0][cmake4]

[modern]: https://cliutils.gitlab.io/modern-cmake/
[effective]: https://gist.github.com/mbinna/c61dbb39bca0e4fb7d1f73b0d66a4fd1
[buildsystem]: https://cmake.org/cmake/help/latest/manual/cmake-buildsystem.7.html
[cli]: https://cmake.org/cmake/help/latest/manual/cmake.1.html
[compile-commands]: https://cmake.org/cmake/help/latest/variable/CMAKE_EXPORT_COMPILE_COMMANDS.html
[presets]: https://cmake.org/cmake/help/v3.25/manual/cmake-presets.7.html
[dependencies]: https://cmake.org/cmake/help/latest/guide/using-dependencies/
[libxml-find]: https://cmake.org/cmake/help/latest/module/FindLibXml2.html
[toolchains]: https://cmake.org/cmake/help/latest/manual/cmake-toolchains.7.html
[qt-buildsystem]: https://doc.qt.io/qt-6/qt6-buildsystem.html
[qt-cmake-guide]: https://doc.qt.io/qt-6/cmake-manual.html
[qt-kits]: https://doc.qt.io/qtcreator/creator-targets.html
[qt-cmdline]: https://doc.qt.io/qt-6/cmake-build-on-cmdline.html
[yocto-sdk]: https://docs.yoctoproject.org/sdk-manual/intro.html
[cmake4]: https://cmake.org/cmake/help/v4.0/release/4.0.html
[example-github]: https://github.com/danieltak/danieltak-blog/tree/master/exemplos/cmake-moderno
[example-cmake]: /exemplos/cmake-moderno/CMakeLists.txt
[example-presets]: /exemplos/cmake-moderno/CMakePresets.json
[example-header]: /exemplos/cmake-moderno/include/soma.hpp
[example-library]: /exemplos/cmake-moderno/src/soma.cpp
[example-main]: /exemplos/cmake-moderno/src/main.cpp
[example-test]: /exemplos/cmake-moderno/tests/soma_test.cpp
