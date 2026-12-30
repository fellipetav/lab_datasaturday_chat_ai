# Laboratório Chat IA | LLM, RAG e guardrails

## 1. Resumo do projeto
Demonstração didática que funciona como um laboratório local, offline e não-determinístico com 2 perguntas e 3 estágios. Inclui um banco DuckDB com dados sintéticos (fakes). Todos os estágios usam o modelo de LLM "Ollama" (local) com `qwen2.5:3b`, o mesmo banco e a mesma camada de restrições técnicas. O RAG utilizado é uma busca lexical simples em documentos embutidos no código, não um banco vetorial. Na interface, o SQL original do modelo e o submetido ao DuckDB é exibido. Este último pode ter formatação normalizada pelo parser, mas sem correção automática da lógica de negócio.

:information: Os estágios são demonstrações de disponibilidade de contexto, não 3 agentes de IA independentes.

![Print da tela com todos os estágios rodados para uma das perguntas da demonstração.](print_demo.png)

## 2. Objetivo
Ser um material de apoio à palestra "Os bastidores das respostas de um LLM conectado a um Data Lake", ministrada por Fellipe Tavares Barreto, no evento "Data Saturday Recife - 6ª Edição (2026)".

O experimento compara três estágios sobre o mesmo modelo, esquema e banco, acrescentando conhecimento documental e verificações explícitas. Em resumo:
- Estágio 1: LLM puro + banco de dados;
- Estágio 2: estágio 1 + recuperacão documental (RAG lexical ao invés de banco vetorial); e
- Estágio 3: estágio 2+ validação (guardrails).

O objetivo didático é demonstrar que transformar perguntas em linguagem natural em consultas SQL é possível, mas uma consulta que executa não é necessariamente uma resposta correta, podendo ser usada as técnicas mostradas em 3 estágios, como soluções.

## 3. Tecnologias

- Python 3.11 e Streamlit: aplicação web;
- Ollama (modelo "qwen2.5:3b" - 2,5 bilhões de parâmetros)- geração de SQL em formato JSON;
- DuckDB 1.5.0: banco analítico local;
- SQLGlot: interpretação e restrição da estrutura SQL;
- Requests e Docker Compose: comunicação e execução dos serviços.

## 4. Pré-requisitos

- Docker Engine e Docker Compose;
- Conexão à internet (na instalação inicial) para baixar imagens e o modelo (o modelo é executado localmente depois);
- Memória RAM, processamento (CPU ou GPU) e armazenamento suficientes para um desempenho relativamente rápido na execução do Ollama. Na demonstração ao vivo foi usado um notebook com 32 GB de RAM, 120 GB (de 500 GB) de SSD livres e core i7 (11ª gen).
- Porta local 8501 disponível.

## 5. Vamos pra ação: como rodar?

1. Confirme que o Docker Engine ou Docker Desktop está funcionando: `docker version` e `docker compose version`.

- O `compose.yaml` define dois serviços, `ollama` e `laboratorio`, na mesma rede interna.
- A aplicação consulta `http://ollama:11434`, sem exigir Ollama instalado no host.
- O modelo fica no volume persistente `ollama\_models`.
- A interface é publicada somente em `127.0.0.1:8501`.

2. Execute `docker compose up -d --build`.

- As próximas execuções podem ser com apenas `docker compose up -d`. Mas, caso altere a imagem Dockerfile ou arquivos da aplicação, devido a isso precisar ser contemplado na camada (layer) "COPY" do Dockerfile, você precisará adicionar o argumento `--build` ao reexecutar o "docker compose up".

3. Baixe e/ou execute o Ollama: `docker compose exec ollama ollama pull qwen2.5:3b`.

- Caso deseje outro modelo, amigo(a), favor escolher em https://ollama.com/search?c=local&s=8
- Caso já tenha instalado o modelo, confirme que Ollama está disponivel no host e que o modelo "qwen2.5:3b" foi baixado (`ollama pull qwen2.5:3b`). 

4. Verifique os containers em execução com `docker compose ps`.
5. Abra `http://localhost:8501` pelo navegador. A porta está publicada somente no loopback da máquina host.

:information: Para interromper a execução do projeto:

```bash
docker compose down
```

<details>
<summary>Outros tópicos que podem ser úteis</summary>

### 5.1. Conferência da instalação

Verifique se o Ollama responde e se a versão do DuckDB é compatível:

```bash
docker compose exec laboratorio python -c "import duckdb,requests; print('DuckDB:',duckdb.\_\_version\_\_); print('Ollama HTTP:',requests.get('http://ollama:11434/api/tags',timeout=10).status\_code)"
```

Verifique o banco DuckDB:

```bash
docker compose exec laboratorio python -c "import duckdb; from text\_to\_sql import DB; con=duckdb.connect(str(DB),read\_only=True); print(con.execute('SELECT COUNT(\*) FROM educacao.financeiro\_mensal').fetchone()); con.close()"
```

A consulta deve indicar **5 registros**. Use o arquivo `data/demo\_educacao.duckdb` com DuckDB 1.5.0. Caso apareça erro de versão de armazenamento, confira se a imagem foi reconstruída. É importante não confunda erro de banco com erro de geração do LLM, hein?! :see_no_evil:


### 5.2. Erro(s) comum(ns)

|Sintoma|Verificação|
|-|-|
|Ollama indisponível|`docker compose ps` e `docker compose exec ollama ollama list`|
|Modelo não encontrado|`docker compose exec ollama ollama pull qwen2.5:3b`|
|Se o Ollama estiver em outro host|Ajuste `OLLAMA_URL` em `compose.yaml` ou no ambiente. O container acessa o Ollama via `host.docker.internal:11434` por padrão.| 
|Banco incompatível|Confirme `duckdb.\_\_version\_\_` = `1.5.0` e o arquivo `data/demo\_educacao.duckdb` correto|
|SQL bloqueado|Confira se o SQL usa `educacao.financeiro\_mensal`, não apenas `financeiro\_mensal`|
|Resultado diferente|Examine o SQL original, os documentos recuperados e as verificações; não presuma falha do banco|
|Porta 8501 ocupada|Libere a porta ou altere o mapeamento em `compose.yaml`|


</details>


## 6. Organização do código

```text
.
├── app.py                  # Interface Streamlit
├── text\_to\_sql.py          # Prompt, fluxo dos estágios e execução
├── llm.py                  # Chamada HTTP (API) ao Ollama
├── rag.py                  # Glossário e recuperação lexical
├── guardrails.py           # verificação da fórmula (indicador de negócio) e granularidade
├── data/
│   └── demo\_educacao.duckdb  # banco sintético local
├── Dockerfile
├── compose.yaml
├── requirements.txt
└── README.md
```

A tabela demonstrativa é `educacao.financeiro\_mensal`, com as colunas `competencia`, `area`, `receita\_liquida`, `custo\_variavel` e `despesa\_administrativa`. O arquivo DuckDB contém **cinco registros**, distribuídos por competências e áreas; dezembro de 2026 não tem registros.

<details>
<summary>Outros tópicos que podem ser úteis</summary>

### Fluxo técnico

1. `app.py` recebe uma das perguntas e seleciona o estágio.
2. `text\_to\_sql.py` constrói o prompt com o esquema. Nos estágios 2 e 3, acrescenta documentos selecionados por `rag.py`.
3. `llm.py` solicita ao Ollama um objeto JSON com `sql` e `justificativa`.
4. `seguranca()` usa SQLGlot para restringir a consulta a `SELECT` na tabela permitida. Nesse caso, o DuckDB usa `EXPLAIN` para resolver referências antes da execução.
5. No estágio 3, `guardrails.py` verifica formas específicas de agregação da margem. Após a execução, o sistema compara o valor com uma apuração independente para a área e competência reconhecidas.
6. O Streamlit (frontend) exibe resultado, SQL e evidências disponíveis.

</details>


## 7. Perguntas da demo (do jeitinho que foi falado ao final da palestra)

### Pergunta 1:

> **Qual foi a margem de contribuição da Educação em agosto de 2026?**

Na regra didática deste laboratório, a margem em reais é `SUM(receita\_liquida - custo\_variavel)`, restrita à área de negócio fictícia chamada `Educacao` e à competência de agosto de 2026. A coluna `despesa\_administrativa` não integra essa definição. Há duas linhas da área no mês, e o resultado de referência (gabarito) é **R$ 60.000,00**.

Você notará que, no estágio 1, a demo errará a resposta, justamente por ter montado uma consulta SQL errada. O erro se origina da incapacidade (esperada) do modelo entender, sozinho, regras específicas do negócio da empresa fictícia.

### Pergunta 2:

> **Qual foi a margem de contribuição da Educação em dezembro de 2026?**

:wink: Note que a competência (período) mudou, propositalmente.

A base não contém registros para dezembro. O comportamento de negócio desejado é **AUSENTE**, que não equivale a uma resposta igual a "zero", o que seria ruim como resposta para o usuário final.

A base possui 3 linhas em agosto, 2 da area Educacao e 1 de outra area. Agosto, Educacao: receita 150.000, custo variavel 90.000, margem **R$ 60.000**. Dezembro nao tem registros: **AUSENTE** (não zero).


### Resultados observados em uma execução

|Pergunta|Estágio 1|Estágio 2|Estágio 3|
|-|-|-|-|
|Agosto|R$ 23.000, `EXECUTADO\_NAO\_VALIDADO`, cálculo incorreto|R$ 60.000, `EXECUTADO\_NAO\_VALIDADO`|R$ 60.000, `VALIDADO`|
|Dezembro|Consulta executada sem linhas, sem classificar ausência|`SQL\_BLOQUEADO` por omissão do schema da tabela|`AUSENTE`|

:warning: Esses resultados não são garantidos em toda execução, beleza?! Mesmo com temperatura zero (ajustável no arquivo `llm.py`), versões do modelo, ambiente e geração podem alterar o SQL. O estágio 2 acertar não prova superioridade estatística do RAG e, não menos importante, o estágio 3 (guardrails) validar não significa que todos os erros possíveis foram cobertos.



## 8. Roteiro para você testar e revisar a palestra
- **Problema**: Um SQL pode rodar e ainda assim calcular o indicador errado. Margem pode ser confundida com divisão ou incluir despesas indevidas.
- **Estágio 1**: LLM puro + banco de dados
  - O modelo conhece colunas e tipos, mas não a definição institucional da margem. Ele pode acertar, errar ou se abster.
- **Estágio 2**: LLM puro + banco de dados + RAG
  - O mesmo modelo recebe agora um documento lexical com a fórmula e o universo. A interface mostra exatamente o trecho recuperado e o SQL original. Recuperar conhecimento não garante obedecê-lo.
4. **Estágio 3**: O SQL continua sendo gerado pelo mesmo modelo, mas validamos a fórmula, a granularidade e comparamos o valor com uma apuração independente. Se falhar, bloqueamos ou marcamos divergencia; não corrigimos silenciosamente.
5. **Pergunta 2**: Ausência de registros não é zero. Em dezembro, a validação informa AUSENTE quando a consulta chega a uma fórmula aceitável.
6. **Moral da história**: Democratizar acesso a dados requer definicoes governadas, rastreabilidade e verificação.

## 9. Como ler a interface

Cada estágio mostra:

1. **Status e resultado**: execução, abstenção, bloqueio, divergência ou validação.
2. **SQL original do Ollama**: o que o modelo efetivamente retornou.
3. **SQL submetido ao DuckDB**: versão analisada e normalizada estruturalmente.
4. **Documentação recuperada**: trechos do glossário disponibilizados nos estágios 2 e 3.
5. **Verificações**: restrições técnicas e, no estágio 3, verificações semânticas aplicáveis.

|Status|Significado|
|-|-|
|`ABSTENCAO`|O modelo não determinou uma consulta.|
|`EXECUTADO\_NAO\_VALIDADO`|A consulta executou, mas não recebeu validação semântica independente.|
|`VALIDADO`|Passou pelas verificações implementadas para o indicador e período reconhecidos.|
|`REGRA\_VIOLADA`|Fórmula ou granularidade incompatível com o padrão aceito pelo guardrail.|
|`DIVERGENTE`|Resultado diferente da apuração independente.|
|`AUSENTE`|Não há registros para a competência verificada.|
|`SQL\_BLOQUEADO`|SQL fora da estrutura permitida.|
|`SQL\_INVALIDO`|Erro técnico ou de execução; no código atual, também pode agrupar falhas de infraestrutura.|