# Claude Wrapped

O seu ano no Claude Code virando um vídeo no estilo do Spotify Wrapped.

O próprio Claude conta os seus números e monta um vídeo vertical de 47 segundos, pronto para postar nos Stories, no Reels ou no TikTok:

- quantos tokens você usou e quanto isso custaria na API
- quantas horas você passou conversando com o Claude
- quantos dias seguidos você usou
- o seu horário de pico
- quantas palavras o Claude te respondeu
- a sua palavra do ano e o seu bordão
- quantas linhas de código o Claude escreveu
- e um final para o ano que vem

## Como instalar

Abra o Claude Code (no terminal, no app de desktop ou na extensão do VS Code) e mande:

```
Instala essa skill para mim: https://github.com/arthurandradefr/claude-wrapped
```

Ou instale na mão:

```
git clone https://github.com/arthurandradefr/claude-wrapped ~/.claude/skills/claude-wrapped
```

## Como usar

No Claude Code, digite:

```
/claude-wrapped
```

O Claude:

1. confere se o computador tem o que precisa e instala o que faltar;
2. conta os seus números;
3. pergunta o seu nome;
4. mostra os textos de cada cartão para você aprovar;
5. gera o vídeo.

O vídeo fica na pasta `Claude Wrapped`, dentro da sua pasta de usuário.

O vídeo sai sem som, para você colocar a música que quiser na hora de postar.

## O que precisa

- Claude Code
- Python 3, Node.js 18 ou mais novo e FFmpeg. Se faltar algum, o Claude instala para você.
- Uns 2 GB livres de memória e de disco para gerar o vídeo.

Funciona no Mac, no Windows e no Linux.

## Privacidade

Tudo acontece no seu computador. Os números saem das conversas do Claude Code que já estão salvas na sua máquina (`~/.claude/projects`), e nenhuma conversa é enviada para lugar nenhum.

Antes de gerar o vídeo, o Claude mostra o que vai aparecer, para você tirar o que não quiser postar.

## Bom saber

- Só entram conversas do Claude Code. As do site claude.ai não ficam no computador.
- Por padrão o Claude Code guarda as conversas por 30 dias. Se você nunca mudou isso, o vídeo mostra mais ou menos o seu último mês.
- O valor "se fosse pagar pela API" é uma estimativa pela tabela de preços de cada modelo, não uma cobrança.
- Projeto de fã, sem ligação com a Anthropic ou com o Spotify.

## Créditos

- Fonte: DM Sans (SIL Open Font License)
- Animação: GSAP
- Vídeo gerado com HyperFrames
