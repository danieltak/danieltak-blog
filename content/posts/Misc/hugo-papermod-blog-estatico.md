---
title: "Por que escolhi Hugo e PaperMod para meu blog estático"
date: '2026-12-01T21:45:00-03:00'
tags: ["Hugo", "PaperMod", "Gatsby", "Desenvolvimento Web"]
categorias: ["Choices", "Programação"]
author: "danieltak"
showToc: true
draft: false
description: "Por que escolhi Hugo com PaperMod em vez de Gatsby, o que um SSG simplifica e como a hidratação afeta o trabalho do navegador."
cover:
    image: images/hugo-papermod/markdown-para-html.webp
    alt: "Uma prensa transforma folhas com marcações Markdown em um artigo exibido no navegador"
    caption: "Ilustração gerada por IA"
    relative: false
    hidden: false
    hiddenInSingle: false
---

Eu uso o **Hugo** com o tema **PaperMod** neste blog. Escrevo em Markdown, e o Hugo transforma o texto em páginas que já chegam prontas para o navegador exibir. O PaperMod resolveu boa parte do que eu queria para o blog, como modo escuro, navegação por categorias, arquivo de posts e um layout que funciona no celular. Posso gastar meu tempo escrevendo e mexer no tema quando surgir uma necessidade concreta.

## O que é um site estático e quando vale a pena

Um **site estático** serve arquivos preparados antes da visita. Quando duas pessoas abrem a mesma URL de um artigo, a hospedagem entrega o mesmo HTML. O navegador carrega o CSS, as imagens e, se houver, o JavaScript. A hospedagem pode servir esses arquivos diretamente, sem executar uma aplicação ou consultar um banco de dados a cada pedido. A apresentação ainda pode variar com o tamanho da tela, e o JavaScript pode reagir às ações de cada pessoa.

É uma boa opção para blogs pessoais, portfólios e sites institucionais de pequenos negócios, especialmente quando o conteúdo é público e os recursos do projeto são limitados. Um site pequeno pode começar com HTML e CSS escritos à mão. Conforme cresce, dá para usar um gerador para reaproveitar layouts ou buscar conteúdo de um CMS *headless* durante o build. Nesse caso, o CMS pode ter seu próprio banco de dados, enquanto o leitor recebe os arquivos já gerados.

## O que eu ganho com um gerador de sites estáticos

Um *Static Site Generator* (SSG) monta o site no momento do build. O Hugo, escrito em Go, combina os textos em Markdown, a configuração, os templates do tema e, quando o projeto usa esses recursos, arquivos de dados e traduções. O resultado que publico é um conjunto de arquivos HTML, CSS, JavaScript e imagens.

- **Entrega simples.** A hospedagem serve arquivos já gerados. Uma CDN pode guardar cópias perto dos leitores, e o servidor dispensa uma aplicação e um banco de dados para montar cada artigo a cada visita.
- **Custo e manutenção menores.** Para um blog pessoal, operar um conjunto de arquivos costuma ser mais barato e simples do que manter uma aplicação com banco em produção. Se eu mudar de hospedagem, posso levar os arquivos ou gerar tudo de novo.
- **Menos pontos expostos.** Servir arquivos diretamente reduz a superfície de ataque ao dispensar uma aplicação e um banco de dados públicos para entregar os artigos. A conta da hospedagem, as dependências do build e os serviços integrados ainda precisam de cuidados.
- **Menos dados para baixar.** Uma página com HTML simples, imagens otimizadas e pouco JavaScript pode carregar bem em uma conexão lenta. O tamanho dos arquivos continua fazendo diferença.
- **Leitura e rastreamento.** O texto, os títulos e os links já estão no HTML da resposta. Leitores e rastreadores conseguem acessar o conteúdo principal sem esperar que o JavaScript monte o artigo.
- **Histórico editorial.** Os posts são arquivos de texto no Git. Fica fácil revisar o que mudou em um parágrafo e recuperar versões anteriores.

Para corrigir uma frase, eu gero e publico o site novamente. Atualizações frequentes podem disparar builds automáticos, mas dados que precisam mudar a cada visita ou informações privadas de um usuário exigem um serviço ou outra estratégia de renderização. A interatividade pode acontecer só no navegador, como na busca deste blog, que usa JavaScript para consultar um índice gerado no build. Também pode depender de um serviço externo, como um formulário de contato que envia a mensagem a uma API. [Documentação do Hugo](https://gohugo.io/documentation/) · [Tema PaperMod](https://github.com/adityatelange/hugo-PaperMod)

## Do Bootstrap inteiro à hidratação por componente

Na minha época de fazer sites, a gente colocava o Bootstrap inteiro de uma CDN. Bastava copiar o link do CSS e, para os componentes interativos, incluir o JavaScript. No Bootstrap 3, isso também significava carregar o jQuery. Era prático para pôr um site de pé, mas até uma página que só usava o grid e alguns botões podia carregar estilos e scripts de componentes que nunca apareciam nela. A CDN resolvia a entrega dos arquivos. O navegador ainda tinha de processar o que recebia. [Documentação do Bootstrap 3](https://getbootstrap.com/docs/3.4/getting-started/)

Hoje dá para escolher dependências com mais precisão, importar módulos específicos, dividir o JavaScript por página e adiar o que só será usado mais tarde. Mesmo em um projeto que usa componentes para tudo, boa parte deles pode virar HTML no build. O custo no navegador depende de quais componentes precisam continuar funcionando como código depois que a página chega.

A **hidratação** é a etapa em que um framework como o React assume o controle do HTML que ele já renderizou no servidor ou no build. Imagine um filtro de artigos. O visitante pode ver a lista no HTML inicial. Quando o JavaScript carrega, o React reaproveita essa estrutura e conecta os eventos e o estado que permitem alterar o filtro. O conteúdo pode aparecer mais cedo porque a primeira exibição já tem HTML pronto, mas baixar, interpretar e executar o código da hidratação ainda custa tempo e CPU. Uma interface pode até parecer pronta antes que um botão responda. [Documentação do React sobre `hydrateRoot`](https://react.dev/reference/react-dom/client/hydrateRoot)

É ao **hidratar menos componentes** que dá para reduzir esse custo. Num site com arquitetura de ilhas, como no Astro, o corpo de um artigo pode ficar em HTML enquanto só o filtro recebe o JavaScript necessário. Uma interação fora da primeira tela pode aguardar até entrar na área visível. Com Hugo e PaperMod, os templates dos artigos já produzem HTML sem precisar de um runtime de componentes no navegador. Funcionalidades como a busca podem carregar seu próprio script onde fazem sentido. [Arquitetura de ilhas no Astro](https://docs.astro.build/en/concepts/islands/) · [Artigo de Ben Holmes sobre sites estáticos com React](https://dev.to/bholmesdev/before-building-your-next-static-site-with-react-consider-this-2b60)

## Desempenho e SEO na prática

O PaperMod se sai bem nas auditorias, e o resultado que importa para mim é o da página publicada com as minhas imagens e os meus scripts. Em 1º de dezembro de 2026, a página inicial deste blog marcou **100 em desempenho e 100 em SEO** em duas execuções locais do Lighthouse 13.6.0, uma no perfil móvel e outra no perfil desktop. São medições de laboratório para uma URL. Uma página com imagens maiores, outros scripts ou uma conexão diferente pode dar outro resultado.

O PageSpeed Insights, do Google, usa o Lighthouse para a parte de laboratório e, quando tem dados suficientes, também mostra métricas de visitas reais. O GTmetrix usa Lighthouse para a nota de desempenho, mas a localização do teste, a máquina e a rede podem mudar o resultado. Ferramentas como o WebPageTest ajudam a investigar a ordem em que cada recurso chega. Vale olhar além da nota geral e conferir o que está pesando no carregamento. Já a nota de SEO cobre verificações técnicas da página, como título e possibilidade de indexação. Posição no Google é outra medida. [PageSpeed Insights](https://developers.google.com/speed/docs/insights/v5/about) · [Como o GTmetrix mede desempenho](https://gtmetrix.com/blog/why-is-my-gtmetrix-performance-score-different-from-pagespeed-insights-webpagetest-and-web-dev/)

## Hugo ou Gatsby?

Eu cheguei a querer usar o **Gatsby** porque estava aprendendo React. Ele gera páginas estáticas a partir de componentes React, com HTML pronto no build e hidratação no navegador. Seu ecossistema de plugins permite trazer conteúdo de fontes como WordPress, Drupal e Shopify. Para um projeto com várias fontes de conteúdo ou interfaces que compartilham componentes React, essa estrutura pode poupar bastante trabalho. [Como o Gatsby entrega suas páginas](https://www.gatsbyjs.com/docs/glossary/progressive-enhancement/) · [Biblioteca de plugins do Gatsby](https://www.gatsbyjs.com/plugins/)

Na época, eu também tinha a impressão de que a oferta de hospedagem do Gatsby caminhava numa direção mais comercial. O gerador Gatsby é de código aberto e pode ser hospedado em outros serviços. Para o meu caso, pesaram mais a comunidade do Hugo, os temas disponíveis, a velocidade do build e a possibilidade de manter um blog técnico de baixo custo a partir de arquivos Markdown, com pouca personalização. Entre os temas que vi, o PaperMod parecia o mais completo para o que eu queria.

O Hugo também tem sua curva de aprendizado. Quando quero sair do que o tema oferece, preciso entender a ordem em que ele escolhe os templates e como funcionam os templates de Go. Mesmo assim, publicar um texto continua sendo uma tarefa pequena, que era a minha prioridade desde o começo do blog.

> Most of the times, simplicity is bliss.
