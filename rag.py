"""Base documental pequena e independente do prompt universal."""
import re
import unicodedata

DOCUMENTOS = [
    {"id": "GLOSS-MARGEM", "titulo": "Margem de contribuicao da Educacao", "termos": "margem contribuicao educacao receita custo despesa", "texto": "Margem de contribuicao da Educacao, em reais, e receita_liquida menos custo_variavel. Nao e receita dividida por custo. A coluna despesa_administrativa nao entra nessa definicao. Somar os valores do periodo antes de subtrair."},
    {"id": "REGRA-COMPETENCIA", "titulo": "Competencia e disponibilidade", "termos": "competencia periodo mes agosto dezembro ausente zero", "texto": "Competencia e o primeiro dia do mes. Se nao houver linhas na competencia solicitada, o dado esta AUSENTE, nao e zero. Nao preencher lacunas com zero."},
]

def norm(s):
    s = unicodedata.normalize('NFKD', s.lower())
    return ''.join(c for c in s if not unicodedata.combining(c))

def recuperar(pergunta, limite=2):
    termos = set(re.findall(r'[a-z]{4,}', norm(pergunta)))
    classificados = []
    for doc in DOCUMENTOS:
        tokens = set(re.findall(r'[a-z]{4,}', norm(doc['termos'])))
        pontuacao = len(termos & tokens)
        if pontuacao:
            classificados.append((pontuacao, doc))
    classificados.sort(key=lambda x: -x[0])
    return [d for _, d in classificados[:limite]]
