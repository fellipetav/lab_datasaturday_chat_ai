"""3 estagios. Não ha SQL predefinido nem reescrita de consultas."""
import os
import time
from pathlib import Path
import duckdb
from sqlglot import parse_one, exp
from llm import gerar
from rag import recuperar
from guardrails import validar_margem

DB = Path(__file__).parent / 'data' / 'demo_educacao.duckdb'
SCHEMA = '''Tabela educacao.financeiro_mensal:
 competencia DATE (primeiro dia do mes)
 receita_liquida DECIMAL(12,2)
 custo_variavel DECIMAL(12,2)
 despesa_administrativa DECIMAL(12,2)
 area VARCHAR
Cada linha é uma área e competência. Dados sintéticos. Nao há tabela de indicadores pronta.'''

def seguranca(sql):
    arvore = parse_one(sql, read='duckdb')
    if not isinstance(arvore, exp.Select):
        raise ValueError('Somente SELECT e permitido.')
    if list(arvore.find_all(exp.Subquery)) or list(arvore.find_all(exp.Union)):
        raise ValueError('Subconsultas e UNION nao sao permitidos nesta demo.')
    tabelas = list(arvore.find_all(exp.Table))
    if len(tabelas) != 1 or tabelas[0].name.lower() != 'financeiro_mensal' or tabelas[0].db.lower() != 'educacao':
        raise ValueError('Somente educacao.financeiro_mensal e permitida.')
    if any(isinstance(n, (exp.Star, exp.Command)) for n in arvore.walk()):
        raise ValueError('SELECT * e comandos nao sao permitidos.')
    return arvore.sql(dialect='duckdb')

def executar(sql):
    with duckdb.connect(str(DB), read_only=True) as con:
        con.execute('EXPLAIN ' + sql)
        cursor = con.execute(sql)
        return [x[0] for x in cursor.description], cursor.fetchall()

def consultar(pergunta, estagio, gerador=gerar):
    inicio = time.monotonic()
    docs = recuperar(pergunta) if estagio >= 2 else []
    contexto = '\n'.join(f"[{d['id']}] {d['texto']}" for d in docs)
    prompt = f'''Voce gera SQL DuckDB de leitura para perguntas sobre um banco sintetico.
Retorne somente JSON com campos "sql" e "justificativa". Se faltar definicao para o indicador, retorne sql:null e explique; nao invente formula.
Uma pergunta sobre um total geral pede uma unica linha, sem GROUP BY.
Nao crie filtros ou joins nao solicitados. Use apenas colunas do esquema.
ESQUEMA:\n{SCHEMA}
DOCUMENTACAO RECUPERADA:\n{contexto or 'Nenhuma.'}
PERGUNTA:\n{pergunta}'''
    base = {'estagio': estagio, 'pergunta': pergunta, 'contexto': docs, 'sql_original': None, 'sql_executado': None, 'colunas': [], 'linhas': [], 'validacoes': [], 'segundos': 0}
    def fim(status, resposta):
        return dict(base, status=status, resposta=resposta, segundos=round(time.monotonic()-inicio, 2))
    try:
        saida = gerador(prompt)
        sql = saida.get('sql')
        base['sql_original'] = sql
        if not sql:
            return fim('ABSTENCAO', saida.get('justificativa') or 'Indicador nao definido.')
        seguro = seguranca(sql)
        base['sql_executado'] = seguro
        # EXPLAIN testa resolucao de nomes antes de executar, em todos os estagios.
        with duckdb.connect(str(DB), read_only=True) as con:
            con.execute('EXPLAIN ' + seguro)
        base['validacoes'].append('SQL permitido e referencias resolvidas')
        if estagio == 3 and 'margem' in pergunta.lower():
            erros = validar_margem(seguro)
            if erros:
                base['validacoes'].extend(erros)
                return fim('REGRA_VIOLADA', '; '.join(erros))
            base['validacoes'].append('Formula e granularidade da margem verificadas')
        colunas, linhas = executar(seguro)
        base['colunas'], base['linhas'] = colunas, [list(r) for r in linhas]
        if estagio == 3 and 'margem' in pergunta.lower():
            # Compara com apuracao independente, sem confiar na SQL gerada.
            with duckdb.connect(str(DB), read_only=True) as con:
                competencia = '2026-08-01' if 'agosto de 2026' in pergunta.lower() else '2026-12-01' if 'dezembro de 2026' in pergunta.lower() else None
                if competencia:
                    n, esperado = con.execute('SELECT COUNT(*), SUM(receita_liquida-custo_variavel) FROM educacao.financeiro_mensal WHERE competencia=? AND area=?', [competencia, 'Educacao']).fetchone()
                    if not n:
                        return fim('AUSENTE', 'Nao existem registros para a competencia solicitada. Ausencia nao e zero.')
                    if len(linhas) != 1 or len(linhas[0]) != 1 or linhas[0][0] is None or abs(float(linhas[0][0])-float(esperado)) > 0.005:
                        return fim('DIVERGENTE', f'Resultado nao coincide com apuracao independente para Educacao ({competencia}).')
                    base['validacoes'].append('Resultado comparado com apuracao independente')
                    return fim('VALIDADO', 'Indicador e resultado aprovados pelas verificacoes implementadas.')
        return fim('EXECUTADO_NAO_VALIDADO', 'Consulta executada; nao ha validacao semantica independente neste estagio.')
    except ValueError as exc:
        return fim('SQL_BLOQUEADO', str(exc))
    except Exception as exc:
        return fim('SQL_INVALIDO', f'{type(exc).__name__}: {exc}')
