---
title: "Como depurar programas pequenos com um exemplo mínimo"
date: '2026-12-02T00:00:00-03:00'
tags: ["Depuração", "Testes", "Python"]
categorias: ["Programação"]
author: "danieltak"
showToc: true
draft: false
description: "Reproduza um bug com um exemplo mínimo, use a depuração com pato de borracha para encontrar a causa e confirme a correção com um teste."
cover:
    image: images/depurar-programas-pequenos/exemplo-minimo.webp
    alt: "Uma lupa destaca um trecho de código em vermelho ao lado de um pato de borracha"
    caption: "Ilustração gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
---

Imagine que um relatório de três páginas sempre sai sem a última. O erro aparece na exportação, mas pode começar bem antes, quando o programa decide quais páginas processar. Se você consegue fazer essa parte falhar em um arquivo que roda sozinho, já tem um lugar concreto para investigar e um jeito de conferir a correção.

## O que é um exemplo Mínimo, Completo e Verificável?

Um **exemplo Mínimo, Completo e Verificável (MVC)** é um programa pequeno que reproduz a falha que você está investigando.

- **Mínimo.** Remova as partes que podem sair sem que a falha desapareça. Preserve o que torna o código legível.
- **Completo.** Inclua o código, os dados de entrada e o comando para executar. Se a falha depender de uma versão, configuração ou arquivo, inclua esse detalhe também.
- **Verificável.** Rode o exemplo e confirme que ele produz o mesmo desvio. Deixe explícitos o resultado esperado e o observado.

Comece anotando uma entrada que falha. Depois retire uma parte por vez e execute de novo. Se ao remover a leitura do banco e usar dados fictícios você ainda consegue reproduzir a falha, pode investigar esse caso sem subir o banco. Se a falha sumir, recoloque o trecho e veja qual entrada ou condição vinha dele. O que você removeu é uma pista. A causa ainda precisa ser confirmada.

## Um teste pequeno para encontrar a página que falta

No caso do relatório, suponha que você já tenha confirmado que a própria lista de páginas chega incompleta à exportação. Dá para isolar a função que gera a lista. O contrato é simples. Dado um total inteiro e positivo, a função deve devolver todos os números de página, começando em 1 e incluindo a última.

Salve o código como `repro.py`. Ele usa apenas Python 3.

```python
def numeros_de_pagina(total_paginas):
    return list(range(1, total_paginas))


if __name__ == "__main__":
    esperado = [1, 2, 3]
    obtido = numeros_de_pagina(3)
    assert obtido == esperado, f"Esperado {esperado}, obtido {obtido}"
    print("Teste passou.")
```

Execute `python3 repro.py`. A última linha do erro mostra o que aconteceu.

```text
AssertionError: Esperado [1, 2, 3], obtido [1, 2]
```

Esse é o meu ponto de partida para um teste de bancada, ou *dummy test*. A entrada é fixa, o resultado esperado está escrito e a asserção diz exatamente onde os dois divergem. Se alguém copiar o arquivo e executar o comando, consegue verificar a falha em poucos segundos.

## Da falha à causa

Antes de editar, percorra a função com o caso que falha. Com `total_paginas` igual a 3, a expressão vira `range(1, 3)`. O limite superior de `range` é exclusivo, então o 3 fica de fora. O código e o contrato discordam justamente nesse limite.

Altere a linha de retorno para incluir a última página.

```python
    return list(range(1, total_paginas + 1))
```

Rode o mesmo `python3 repro.py` novamente. Agora a saída é `Teste passou.`. Vale testar também um relatório de uma página. A versão original retornava uma lista vazia nesse caso. A corrigida retorna `[1]`. Use a correção no código real, repita a exportação que apresentou o problema e guarde o caso como teste de regressão chamando a função do projeto.

## Rubber duck debugging, ou depuração com pato de borracha

Pegue o exemplo mínimo e explique em voz alta o que cada linha faz, como se estivesse ensinando alguém que nunca viu o código. Eric Lippert sugere um pato de borracha como ouvinte. Dá para fazer o mesmo com um colega ou escrever a explicação. O exercício obriga você a dizer quais valores entram, o que cada operação produz e por que isso deveria cumprir o contrato da função.

No caso da paginação, a explicação poderia ser assim.

> O relatório tem três páginas, então chamo a função com o valor 3. Ela usa `range(1, 3)`, que começa em 1 e para antes de 3. Isso dá 1 e 2. Mas eu prometi devolver a terceira página também.

Se a explicação sair como «essa linha pega todas as páginas», volte e diga quais números a expressão produz com aquela entrada. É nesse detalhe que a suposição aparece. Quando você travar numa linha, anote o valor que espera ver e confira no depurador ou com uma impressão temporária. Se houver avisos do compilador, leia-os também. Use o teste para verificar a hipótese que surgiu durante a explicação.

## Quando o bug aparece só às vezes

Uma falha intermitente pode depender de uma sequência de operações, da versão de uma dependência ou do estado deixado por uma execução anterior. Registre a entrada, os passos, a versão e os logs do momento da falha. Se houver aleatoriedade, guarde a semente quando ela estiver disponível. Use essas informações para montar um caso que preserve a condição da falha.

Sem um jeito de provocar ou observar o problema, fica difícil saber se uma mudança resolveu a causa. Se o programa passou uma vez, ele pode simplesmente ter passado pelas mesmas condições em que já funcionava antes. O objetivo do exemplo mínimo é chegar a um caso que mostre a falha antes da correção e sirva para verificar o comportamento depois.

## Referências

- [How to debug small programs, de Eric Lippert](https://ericlippert.com/2014/03/05/how-to-debug-small-programs/)
- [Como debugar programas pequenos, tradução no Meta Stack Overflow em Português](https://pt.meta.stackoverflow.com/questions/7785/como-debugar-programas-pequenos)
- [Como criar um exemplo Mínimo, Completo e Verificável, na ajuda do Stack Overflow em Português](https://pt.stackoverflow.com/help/minimal-reproducible-example)
