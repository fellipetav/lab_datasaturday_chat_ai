"""Valida política de negócio sem corrigir ou substituir o SQL do LLM."""
from sqlglot import parse_one, exp


def validar_margem(sql):
    """Aplicável a indicador margem. Não usa ID de pergunta nem valor esperado."""
    try:
        arvore = parse_one(sql, read='duckdb')
    except Exception as exc:
        return [f'SQL nao interpretavel: {exc}']
    if not isinstance(arvore, exp.Select):
        return ['A consulta deve ser SELECT.']
    if arvore.args.get('group') or arvore.args.get('having'):
        return ['M01: margem geral nao deve ser agrupada.']
    if len(arvore.expressions) != 1:
        return ['M02: esperado um unico indicador agregado.']
    saida = arvore.expressions[0]
    expr = saida.this if isinstance(saida, exp.Alias) else saida
    # Expressao canonica: SUM(receita_liquida) - SUM(custo_variavel)
    # ou SUM(receita_liquida - custo_variavel).
    def nome_coluna(node):
        return node.name.lower() if isinstance(node, exp.Column) else None
    def soma_col(node, nome):
        return isinstance(node, exp.Sum) and nome_coluna(node.this) == nome
    correto = (
        isinstance(expr, exp.Sub) and soma_col(expr.left, 'receita_liquida') and soma_col(expr.right, 'custo_variavel')
    ) or (
        isinstance(expr, exp.Sum) and isinstance(expr.this, exp.Sub)
        and nome_coluna(expr.this.left) == 'receita_liquida'
        and nome_coluna(expr.this.right) == 'custo_variavel'
    )
    erros = []
    if not correto:
        erros.append('M03: formula deve ser SUM(receita_liquida) - SUM(custo_variavel).')
    if any(c.name.lower() == 'despesa_administrativa' for c in arvore.find_all(exp.Column)):
        erros.append('M04: despesa_administrativa fora do universo do indicador.')
    return erros
