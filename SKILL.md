---
name: claude-wrapped
description: Cria o Claude Wrapped da pessoa - um vídeo vertical de 47 segundos no visual do Spotify Wrapped com os números reais de uso do Claude Code dela (tokens, quanto custaria na API, horas conversando, dias seguidos, horário de pico, palavra do ano, bordão, linhas de código) e um final para o ano que vem. Use quando pedirem o Claude Wrapped, a retrospectiva do Claude, "meu wrapped" ou digitarem /claude-wrapped.
---

# Claude Wrapped

Você vai gerar um vídeo vertical (1080x1920, 47 s, sem som) com os números de uso do Claude Code da pessoa, no visual do Spotify Wrapped. O visual é fixo e já está pronto em `molde/`: não mude cores, fontes, fundos nem animações. O seu trabalho é contar os números, revisar os textos e renderizar.

Fale com a pessoa em português, de forma curta e simples. Ela pode não ser programadora: não mostre código nem termos técnicos sem necessidade.

`PASTA_DA_SKILL` abaixo é a pasta onde está este SKILL.md (o "Base directory" desta skill). Use `python3` no Mac e no Linux e `python` no Windows.

## 1. Confira o que precisa estar instalado

Rode `python3 --version`, `node --version` e `ffmpeg -version`.

- Precisa de Python 3.8+, Node.js 18+ e FFmpeg.
- Se faltar algo, diga em uma frase o que falta e instale:
  - Mac: `brew install node ffmpeg` (sem Homebrew, instale o Homebrew antes).
  - Windows: `winget install OpenJS.NodeJS.LTS` e `winget install Gyan.FFmpeg`, e abra um terminal novo depois.
- O navegador que gera o vídeo é baixado sozinho no primeiro render.

## 2. Conte os números

```
python3 "PASTA_DA_SKILL/scripts/contar.py" --saida "~/Claude Wrapped/dados.json"
```

(Crie a pasta `~/Claude Wrapped` antes. No Windows ela fica em `%USERPROFILE%\Claude Wrapped`. Passe o caminho já expandido, sem o `~`, se o terminal não expandir.)

O script lê só as conversas do Claude Code que estão no computador (`~/.claude/projects`), conta só o ano atual e não envia nada para lugar nenhum. Leva de alguns segundos a 1 minuto.

Se ele disser que não achou conversas, explique: o Claude Wrapped usa o histórico do Claude Code (terminal, app de desktop ou extensão), não as conversas do site claude.ai.

## 3. Pergunte o nome

Pergunte como o nome deve aparecer no final ("Até o ano que vem, ___"). Só o primeiro nome costuma ficar melhor.

## 4. Monte o projeto

```
python3 "PASTA_DA_SKILL/scripts/montar.py" --dados "~/Claude Wrapped/dados.json" --nome "NOME" --saida "~/Claude Wrapped/projeto"
```

Isso cria `~/Claude Wrapped/projeto/textos.json` com os textos dos 11 cartões, já preenchidos a partir dos números.

## 5. Revise os textos

Abra `textos.json` e deixe as frases naturais em português. Depois rode o mesmo comando do passo 4 de novo (ele usa o que estiver no `textos.json`).

- **Acentos:** a palavra do ano e o bordão vêm como a pessoa digitou. Se faltar acento ("video"), corrija ("vídeo").
- **Frase final:** ela junta a palavra do ano, a segunda palavra e o bordão ("Mais video, mais estilo, mais "aprovado""). Reescreva no plural ou com o artigo certo para soar bem ("Mais vídeos, mais estilos, mais "aprovado"").
- **Tamanho:** cada frase de baixo (`sub`) tem no máximo 2 linhas, separadas por `<br>`, com uns 40 caracteres por linha. Use `<b>` só para destacar um número.
- **Números:** não invente nem mude números. Eles vêm das conversas da pessoa.
- **Privacidade:** a pessoa vai postar o vídeo. Se a palavra do ano ou o bordão for um nome de outra pessoa, um palavrão, um e-mail, uma senha ou algo pessoal, pergunte se ela quer manter. Se não quiser, use a segunda palavra (`palavra2` no `dados.json`) ou o segundo bordão (`bordao2`).
- **Frase fixa:** não mude o cartão de abertura ("Seu Claude Wrapped ANO chegou.").

Mostre para a pessoa uma lista curta com o que vai aparecer em cada cartão: título, número e frase. Pergunte se quer mudar algo antes de gerar o vídeo.

## 6. Gere o vídeo

Dentro da pasta do projeto:

```
cd "~/Claude Wrapped/projeto"
npx -y hyperframes@0.9.80 render -o "../Claude Wrapped ANO.mp4"
```

- Rode em segundo plano. Leva de 2 a 5 minutos e avise isso à pessoa.
- Feche outros programas pesados se o computador tiver pouca memória.
- Se der erro, leia a mensagem: falta de FFmpeg, de memória ou de espaço em disco são as causas comuns.

## 7. Entregue

Diga onde ficou o vídeo (`~/Claude Wrapped/Claude Wrapped ANO.mp4`) e mostre o arquivo. Lembre que:

- o vídeo é mudo, para ela colocar uma música no Instagram ou no TikTok;
- os números contam só o que está salvo no computador. Por padrão o Claude Code guarda as conversas por 30 dias, então quem não mudou essa configuração vê só o último mês;
- o valor "se fosse pagar pela API" é uma estimativa pela tabela de preços, não uma cobrança.

Para mudar uma frase depois: edite o `textos.json`, rode o passo 4 de novo e renderize de novo.
