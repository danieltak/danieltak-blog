---
title: "Aritmética de Ponto Flutuante: o que Todo Programador Precisa Saber"
date: '2026-12-08T12:00:00-03:00'
tags: ["Ponto flutuante", "IEEE 754", "Precisão numérica"]
categorias: ["C++"]
author: "danieltak"
showToc: true
TocOpen: false
draft: false
hidemeta: false
comments: false
description: "Entenda como números de ponto flutuante são representados, por que surgem erros de arredondamento e como evitar comparações e cálculos numericamente frágeis."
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
    image: images/ponto-flutuante/aritmetica-ponto-flutuante.png
    alt: "Valor entre dois pontos representáveis de uma reta numérica sendo arredondado para o ponto mais próximo"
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

Se você já abriu um depurador e encontrou `0.30000000000000004` onde esperava `0.3`, o computador não desaprendeu aritmética. Ele apenas representou em binário uma fração decimal que não cabe exatamente no formato disponível.

Essa é a porta de entrada para [*What Every Computer Scientist Should Know About Floating-Point Arithmetic*][goldberg], artigo publicado por David Goldberg em 1991. O texto é longo, mas sua ideia central cabe em uma frase: colocar infinitos números reais em uma quantidade finita de bits exige aproximação, e programas corretos precisam respeitar as regras dessa aproximação.

Este post não é uma tradução do artigo. É um mapa prático dos conceitos que mais aparecem no código.

## Ponto flutuante é uma notação científica binária

Em notação científica decimal, podemos escrever 12,345 assim.

\[
1{,}2345 \times 10^1
\]

Um número de ponto flutuante usa a mesma ideia, geralmente na base 2. Simplificando, ele guarda três partes:

- o **sinal**;
- o **significando** (também chamado informalmente de mantissa), que contém os dígitos relevantes;
- o **expoente**, que move o ponto binário.

Para um número binário normalizado, o valor tem a forma:

\[
(-1)^s \times 1{,}f \times 2^e
\]

### O que é a mantissa?

**Mantissa** é o nome comum do **significando**, a parte que contém os dígitos do número antes de aplicar a escala do expoente. No exemplo decimal acima, o significando é \(1{,}2345\). Em binário, podemos escrever \(6{,}5\) assim.

\[
6{,}5_{10} = 110{,}1_2 = 1{,}101_2 \times 2^2
\]

O significando é \(1{,}101_2\) e o expoente é \(2\). Mover o ponto duas posições para a direita recupera \(110{,}1_2\), que vale \(4 + 2 + 0{,}5\).

Todo número binário normalizado começa com \(1\) no significando. O formato **binary64** do IEEE 754, normalmente usado pelo `double`, aproveita isso para guardar apenas os bits à direita do ponto. No exemplo, o campo de fração começa com `101` e continua com zeros. Dos 64 bits, 1 guarda o sinal, 11 guardam o expoente e 52 guardam a fração. Com o \(1\) inicial implícito, o significando tem **53 bits de precisão** para números normais. Nos subnormais, o bit implícito é \(0\). [Guia da Oracle sobre aritmética IEEE][oracle-ieee]

O expoente determina a escala. O tamanho do significando determina quantos dígitos cabem nessa escala. Quando o resultado exato precisa de mais bits do que o formato oferece, é preciso arredondar.

## Por que 0,1 não cabe exatamente

Algumas frações terminam em uma base e se repetem em outra. Em decimal, \(1/3\) vira `0,333...`. Em binário, `0,1` vira uma expansão infinita.

\[
0{,}1_{10} = 0{,}0001100110011\ldots_2
\]

O computador precisa cortar essa sequência e arredondá-la para um valor representável. O mesmo acontece com `0.2`. Quando as duas aproximações são somadas, o resultado pode aparecer assim:

```cpp
#include <iomanip>
#include <iostream>

int main()
{
    double resultado = 0.1 + 0.2;

    std::cout << resultado << '\n';
    std::cout << std::setprecision(17) << resultado << '\n';
}
```

Saída típica:

```text
0.3
0.30000000000000004
```

A primeira linha não prova que o resultado foi exato: o fluxo apenas exibiu poucos dígitos. A segunda expõe uma representação decimal suficiente para distinguir o `double` armazenado.

Isso também explica por que nem todo decimal causa surpresa. Valores como `0.5`, `0.25` e `0.125` são somas de potências negativas de 2 e têm representação binária finita.

## Erro absoluto, erro relativo e ULP

Dizer que um resultado tem “erro de 0,000001” não basta. Esse desvio pode ser irrelevante para uma distância de mil quilômetros e enorme para a espessura de uma célula.

O **erro absoluto** é a distância entre o valor calculado \(\hat{x}\) e o valor exato \(x\).

\[
|\hat{x} - x|
\]

O **erro relativo** compara essa distância com a escala do próprio valor:

\[
\frac{|\hat{x} - x|}{|x|}
\]

Goldberg também usa a **ULP** (*unit in the last place*), a distância entre números representáveis consecutivos na região do valor analisado. Ela é útil porque o espaçamento não é uniforme em toda a reta: conforme a magnitude cresce, cresce também a distância entre dois `double` vizinhos.

Podemos observar isso com `std::nextafter`:

```cpp
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>

int main()
{
    for (double x : {1.0, 1e16}) {
        double proximo = std::nextafter(
            x, std::numeric_limits<double>::infinity());

        std::cout << std::setprecision(17)
                  << "x = " << x
                  << ", intervalo = " << proximo - x << '\n';
    }
}
```

Em uma implementação IEEE 754 binária de 64 bits, o intervalo depois de `1.0` é cerca de \(2{,}22 \times 10^{-16}\). Depois de `1e16`, ele é `2`. A quantidade de dígitos significativos se mantém aproximadamente constante, enquanto a quantidade de casas decimais varia.

Uma consequência curiosa é que `double` representa exatamente todos os inteiros de \(-2^{53}\) a \(2^{53}\). Fora desse intervalo, alguns inteiros compartilham a mesma representação após o arredondamento.

## Arredondar é parte da operação

O IEEE 754 não deixa o arredondamento como um detalhe acidental. Para as operações básicas, a ideia é calcular como se houvesse precisão infinita e então arredondar uma vez para o valor representável escolhido pelo modo ativo.

O modo padrão é **arredondar para o mais próximo, com desempate para o par**. Quando um resultado fica exatamente no meio de dois valores representáveis, vence aquele cujo último dígito é par. Diferentemente de sempre arredondar a metade para cima, essa regra evita introduzir uma tendência sistemática em uma longa sequência de operações.

Essa garantia torna o comportamento previsível, mas não torna as operações algébricas. Em particular, a soma deixa de ser associativa:

```cpp
#include <iostream>

int main()
{
    double a = 1e16;
    double b = -1e16;
    double c = 1.0;

    std::cout << (a + b) + c << '\n'; // 1
    std::cout << a + (b + c) << '\n'; // 0
}
```

Em `b + c`, o `1.0` é pequeno demais para alterar `-1e16` na precisão disponível. Reagrupar uma expressão pode mudar o resultado, e isso importa em somas longas, reduções paralelas e otimizações agressivas do compilador.

## Cancelamento: quando os dígitos úteis desaparecem

Subtrair números próximos elimina os dígitos iniciais que eles têm em comum. Isso não é necessariamente ruim. O problema aparece quando esses números já carregam erros de arredondamento: depois do cancelamento, o que sobra pode ser dominado pelo erro.

Goldberg chama esse caso de **cancelamento catastrófico**. Um exemplo simples está em:

\[
x^2 - y^2
\]

Se \(x\) e \(y\) são próximos, os dois quadrados também são próximos e foram arredondados antes da subtração. A forma algebricamente equivalente abaixo costuma ser mais estável.

\[
(x-y)(x+y)
\]

O mesmo cuidado aparece na fórmula quadrática, no cálculo de variância e em funções avaliadas perto de pontos singulares. A matemática no papel diz que duas expressões são iguais; a aritmética finita pergunta qual delas preserva melhor a informação.

Não existe uma receita única, mas há uma boa pergunta para revisão de código: **estou subtraindo dois resultados grandes e quase iguais para obter um número pequeno?** Se a resposta for sim, vale procurar uma reformulação numericamente estável.

## Comparar `double` exige conhecer o problema

Este código é frágil quando os valores vieram de cálculos:

```cpp
if (0.1 + 0.2 == 0.3) {
    // Pode não executar.
}
```

A correção também não é trocar toda comparação por uma constante mágica como `1e-9`. Uma tolerância apenas absoluta falha para valores muito grandes; uma tolerância apenas relativa fica desconfortável perto de zero.

Uma comparação genérica pode combinar as duas:

```cpp
#include <algorithm>
#include <cmath>

bool quaseIguais(double a, double b,
                 double toleranciaRelativa = 1e-12,
                 double toleranciaAbsoluta = 1e-15)
{
    if (a == b) {
        return true; // Inclui infinitos iguais e +0 == -0.
    }

    if (!std::isfinite(a) || !std::isfinite(b)) {
        return false;
    }

    const double diferenca = std::abs(a - b);
    const double escala = std::max(std::abs(a), std::abs(b));

    return diferenca <= std::max(
        toleranciaAbsoluta,
        toleranciaRelativa * escala);
}
```

Os valores padrão são exemplos, não leis da natureza. A tolerância correta depende das unidades, do erro dos dados de entrada, da quantidade de operações e do custo de aceitar um falso positivo ou falso negativo.

Comparação exata continua correta quando a semântica exige identidade: testar um valor sentinela exatamente representável, verificar se uma contagem inteira armazenada em `double` não mudou ou comparar o resultado de uma atribuição sem cálculo intermediário. O problema não é o operador `==`; é usá-lo sem entender a origem dos operandos.

## `NaN`, infinito e zero com sinal não são enfeites

O IEEE 754 reserva padrões para situações que a reta dos números reais não resolve sozinha:

- `+∞` e `-∞` podem surgir em overflow ou divisão de um valor finito não nulo por zero;
- `NaN` (*Not a Number*) representa resultados inválidos, como `0.0 / 0.0` ou a raiz quadrada real de um número negativo;
- `+0` e `-0` comparam como iguais, mas preservam informação de direção em algumas operações;
- números **subnormais** preenchem gradualmente o espaço entre o menor número normal e zero.

Há duas armadilhas especialmente práticas. A primeira é que `NaN` não é igual nem a si próprio:

```cpp
double x = std::numeric_limits<double>::quiet_NaN();

std::cout << std::boolalpha
          << (x == x) << '\n'       // false
          << std::isnan(x) << '\n'; // true
```

A segunda é que infinitos e `NaN` podem atravessar várias operações antes de alguém notar. Validar apenas o intervalo, sem verificar `std::isfinite`, pode deixar um valor inválido escapar por um caminho inesperado.

Os subnormais, por sua vez, implementam o **underflow gradual**. Em vez de saltar diretamente do menor número normal para zero, o formato oferece valores com precisão progressivamente menor. Isso preserva relações importantes perto de zero e evita uma descontinuidade ainda maior — embora algumas configurações de alto desempenho optem por tratá-los como zero.

## Como somar muitos valores sem perder tanto

Se números de magnitudes muito diferentes forem acumulados, parcelas pequenas podem desaparecer. Uma melhoria simples é somar primeiro os valores de menor módulo. Quando isso não é conveniente, a soma compensada de Kahan mantém uma correção para os bits perdidos:

```cpp
#include <vector>

double somaKahan(const std::vector<double>& valores)
{
    double soma = 0.0;
    double correcao = 0.0;

    for (double valor : valores) {
        const double ajustado = valor - correcao;
        const double proximaSoma = soma + ajustado;
        correcao = (proximaSoma - soma) - ajustado;
        soma = proximaSoma;
    }

    return soma;
}
```

Ela custa operações extras e não substitui uma análise de erro, mas costuma reduzir bastante a perda acumulada em uma soma sequencial. Em processamento paralelo, uma redução em árvore também tende a ser melhor do que uma longa acumulação linear, embora a ordem diferente possa produzir bits finais diferentes.

## Escolha o tipo a partir do significado do dado

`double` costuma ser uma boa escolha para medições, geometria, simulação e muitos algoritmos científicos. Para coordenadas, probabilidades ou sensores, uma aproximação binária é parte natural do modelo — desde que o erro aceitável esteja definido.

Para dinheiro, usar um binário de ponto flutuante sem uma política explícita de arredondamento é pedir que regra contábil e detalhe de hardware dividam o mesmo crachá. Prefira inteiros na menor unidade necessária, como centavos, ou um tipo decimal apropriado ao domínio. Isso não elimina todos os problemas: conversões, impostos e divisões ainda exigem uma regra. Pelo menos ela passa a ser uma decisão visível.

Se a faixa e a precisão necessárias excedem `double`, considere precisão estendida, bibliotecas de precisão arbitrária ou aritmética intervalar. O tipo correto depende do erro tolerável e do desempenho necessário, não de uma disputa abstrata entre “exato” e “rápido”.

## Uma lista curta para levar ao código

- Não presuma que um decimal tem representação binária exata.
- Exiba dígitos suficientes antes de concluir que dois resultados são iguais.
- Defina tolerâncias a partir do domínio, combinando escala relativa e comportamento perto de zero.
- Desconfie da subtração entre valores próximos que já foram arredondados.
- Lembre que reagrupar operações pode mudar o resultado.
- Verifique `NaN` e infinito nas fronteiras em que dados inválidos precisam ser rejeitados.
- Em somas longas, considere ordenar por magnitude, reduzir em árvore ou usar soma compensada.
- Registre precisão, modo de arredondamento e unidades quando eles fizerem parte do contrato do algoritmo.

Goldberg publicou o artigo em 1991, mas o problema continua atual porque não é um defeito de uma linguagem específica. A representação é finita; o algoritmo precisa decidir como conviver com esse limite. Quando essa decisão fica explícita, `0.30000000000000004` deixa de parecer um bug sobrenatural e vira apenas um valor que precisa ser interpretado corretamente.

## Referências

- [David Goldberg — *What Every Computer Scientist Should Know About Floating-Point Arithmetic*][goldberg]
- [ACM Digital Library — artigo original e DOI 10.1145/103162.103163][acm]
- [IEEE 754-2019 — *Standard for Floating-Point Arithmetic*][ieee754]
- [cppreference — limites dos tipos de ponto flutuante][numeric-limits]
- [cppreference — `std::nextafter`][nextafter]

[goldberg]: https://docs.oracle.com/cd/E19957-01/806-3568/ncg_goldberg.html
[acm]: https://doi.org/10.1145/103162.103163
[ieee754]: https://standards.ieee.org/ieee/754/6210/
[oracle-ieee]: https://docs.oracle.com/cd/E19957-01/806-3568/ncg_math.html#double-format
[numeric-limits]: https://en.cppreference.com/w/cpp/types/numeric_limits.html
[nextafter]: https://en.cppreference.com/w/cpp/numeric/math/nextafter.html
