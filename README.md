# Codex Wrapped

Retrospectiva local e independente das sessões do OpenAI Codex. Este projeto é um port do [Claude Wrapped](https://github.com/arthurandradefr/claude-wrapped), de Arthur Andrade, preservando o vídeo vertical de 11 cartões, o sistema de fundos animados, tipografia DM Sans e as transições GSAP do original.

Codex Wrapped não é afiliado nem endossado pela OpenAI, Anthropic ou Spotify. O projeto original está sob licença MIT; esta adaptação mantém o código e os créditos originais, e as fontes DM Sans usam SIL Open Font License. Consulte os avisos de licença nas fontes originais antes de redistribuir.

## Funcionalidades

- Descoberta local em `CODEX_HOME` ou `~/.codex` (Windows: `%USERPROFILE%\.codex`), incluindo `sessions/` e `archived_sessions/`.
- Parsing em streaming de JSONL, tolerante a linhas truncadas/corrompidas, campos ausentes e eventos futuros desconhecidos.
- Deduplicação de arquivos repetidos/retomados pelo ID da sessão e dos registros por turno.
- Estatísticas locais em JSON e painel interativo responsivo com filtro de ano, histórico, resumo copiável, PNG compartilhável e opção de ocultar projetos/caminhos.
- Exportação dos 11 cartões em HTML para revisão local e renderização opcional em vídeo vertical com HyperFrames.
- `--ano`, intervalos `--inicio`/`--fim`, `--historico` e `--pasta` para análise de períodos e CODEX_HOME personalizado.

## Requisitos e execução

Python 3.10+; para vídeo, Node.js 18+ e FFmpeg. Nenhuma dependência Python externa.

Na cópia de desenvolvimento:

```powershell
cd work/claude-wrapped
python scripts/painel.py --saida "$HOME/codex-wrapped"
```

Abra o `index.html` criado. O JSON (`dados.json`) e a interface ficam no diretório informado. Para selecionar o histórico:

Da raiz do workspace atual, o comando direto é `python work/claude-wrapped/scripts/painel.py --saida work/codex-wrapped`; depois abra `work/codex-wrapped/index.html`.

```powershell
python scripts/contar.py --saida work/dados.json --historico
python scripts/contar.py --saida work/dados-2025.json --ano 2025
python scripts/contar.py --saida work/intervalo.json --inicio 2025-06-01 --fim 2025-09-30
python scripts/painel.py --pasta "D:\meu-codex-home" --saida "$HOME/codex-wrapped-custom"
```

Para montar vídeo a partir de um JSON:

```powershell
python scripts/montar_codex.py --dados work/dados-2025.json --nome "Seu nome" --saida "$HOME/Codex Wrapped 2025"
cd "$HOME/Codex Wrapped 2025"
npx -y hyperframes@0.9.80 render -o "$HOME/Codex Wrapped 2025.mp4"
```

O painel usa dados gerados localmente e não necessita servidor. O vídeo preserva a proporção 1080×1920 e duração aproximada de 47 segundos. O nome `codex-wrapped` ainda não é publicado como pacote npm; não use `npx codex-wrapped` até haver um pacote auditado e publicado com autorização.

## Fontes de dados observadas

Em uma instalação Codex no Windows, encontramos `sessions/YYYY/MM/DD/rollout-*.jsonl`, `archived_sessions/rollout-*.jsonl`, `session_index.jsonl`, `history.jsonl`, vários SQLite e arquivos de configuração. O coletor usa somente JSONL de sessões ativo/arquivado. Exemplos observados de eventos: `session_meta` (`session_id`, `cwd`, timestamp); `turn_context` (`model`); `response_item` (`message`, `function_call`, `custom_tool_call`); e `token_usage_record` (`usage`, `turn_token_usage`, `thread_token_usage`). São formatos internos sujeitos a mudança entre versões, não contrato público. Bancos SQLite, histórico de prompts global, configuração e autenticação não são lidos.

## Métricas e método

| Métrica | Fonte e regra |
|---|---|
| Sessões | IDs únicos de sessões com eventos no período selecionado |
| Prompts / respostas | `response_item` de tipo `message` com role user/assistant; texto nunca exportado |
| Tokens totais, entrada, saída, cache e raciocínio | Valores de `turn_token_usage` ou `usage`; um registro por `response_id`/turno. `thread_token_usage` cumulativo é intencionalmente ignorado |
| Modelos | Valores observados em `turn_context.model`, contagem por ocorrência de contexto; aproximação de distribuição, não associação perfeita modelo-turno |
| Ferramentas | `function_call` e `custom_tool_call`, agrupados por nome |
| Projeto | `cwd` de `session_meta`; contagem de diretórios únicos |
| Dias ativos / sequência / dia de pico | Datas locais dos eventos observados |
| Horário favorito | Hora local do timestamp de mensagens de usuário |
| Duração estimada | Soma de intervalos de até 15 min entre eventos de uma sessão. É estimativa registrada, não atividade real |

As linhas de código, alterações de arquivos, linguagem, testes, commits, custo e cobrança de assinatura não são inferidos. Palavras/expressões pessoais não são extraídas. O comportamento de mensagens contabilizadas pode variar com os metadados dos eventos em versões futuras.

## Mapeamento do projeto original

| Claude Wrapped | Fonte no Claude Code | Equivalente Codex | Estratégia / disponibilidade |
|---|---|---|---|
| 11 cartões animados, fundos, tipografia, vídeo vertical | HTML + GSAP + HyperFrames | Template equivalente com marca Codex | Mantido, incluindo transições e vídeo local |
| Tokens e estimativa de custo API | Usage e lista local de preços | `token_usage_record` | Tokens por turno suportados; custo removido por não representar cobrança verificável |
| Horas conversando | Lacunas entre mensagens por sessão | Timestamps de itens de sessão | Soma de lacunas até 15 min, rotulada como estimativa |
| Dias seguidos / pico de uso | Mensagens e timestamps | Eventos JSONL | Recalculado com timestamps locais |
| Palavras da resposta e palavra do ano | Conteúdo textual das mensagens | Conteúdo de `response_item.message` | Texto fica fora do relatório; métrica omitida por privacidade |
| Bordão | Texto de prompts | Texto de mensagens user | Omitido, não se lê nem salva conteúdo textual |
| Linhas escritas, arquivos, comandos | `tool_use` Claude (Write/Edit/Bash) | `custom_tool_call`/`function_call` Codex | Chamadas e nomes de ferramenta contados; linhas/alterações não são provadas pelo evento genérico |
| Perfil, projetos, modelos | Metadados de conversa | `session_meta.cwd`, `turn_context.model` | Pastas inferidas de `cwd`; nomes somente em memória no painel |
| Aprovar texto antes do vídeo | `textos.json` editável | `textos.json` editável | Preservado no gerador de vídeo |
| Compartilhamento | MP4 vertical | Resumo copiável, PNG e MP4 | Exportações locais sem envio automático |

O código original fica disponível ao lado do port para rastreabilidade; `scripts/montar.py` e `molde/molde.html` permanecem sem alteração e os créditos são preservados.

## Privacidade

O processamento acontece localmente. O coletor não faz chamadas de rede, não lê credenciais e não modifica arquivos de sessão. O arquivo JSON salvo não contém texto de mensagens, caminhos absolutos nem nomes de pastas. Nomes de pastas são mantidos apenas em memória enquanto o painel está aberto; a opção de privacidade os desfoca antes de compartilhar a tela. A exportação de imagem inclui apenas agregados. Reveja o cartão antes de publicar: números de uso também podem ser pessoais. O conteúdo dos logs é tratado apenas como dado e nunca executado.

## Limitações conhecidas

- O formato dos logs é interno e pode mudar. O coletor ignora eventos não reconhecidos e documentos incompletos.
- O projeto e modelos são inferidos dos metadados disponíveis; subagentes e retomadas podem produzir contagens diferentes de outros conceitos de “conversa”.
- O painel permite selecionar anos detectados e histórico completo. Intervalos personalizados são disponíveis no coletor CLI; o painel atual mostra anos e histórico.
- O custo de uso é omitido, pois planos ChatGPT e telemetria local não provam gasto API.
- Funciona em Windows, macOS, Linux e WSL se Python localizar o diretório Codex; caminho personalizado aceita `CODEX_HOME` ou `--pasta`.

## Créditos e licença

Port independente de [Claude Wrapped](https://github.com/arthurandradefr/claude-wrapped), autoria de Arthur Andrade. A aplicação original contém licença MIT; preserve a licença e avisos do repositório de origem em distribuições. GSAP é mantido localmente como no original. DM Sans: SIL Open Font License. Codex e OpenAI são marcas de seus respectivos titulares.

## Desenvolvimento

```powershell
python -m unittest discover -s tests -v
```

As fixtures são sintéticas e não contêm sessões privadas. Para propor alterações, abra uma issue ou pull request com resumo, plataforma/versão observada e fixtures anonimizadas ou sintéticas.

O repositório oficial OpenAI Codex, consultado apenas como referência, é Apache-2.0: https://github.com/openai/codex. Esta licença não altera a licença MIT do projeto de origem Claude Wrapped.
