import streamlit as st
from text_to_sql import consultar

st.set_page_config(page_title='Demo: LLM, RAG e Guardrails', layout='wide')
st.title('Os bastidores de uma resposta: LLM + dados + governanca')
st.caption('Laboratorio sintetico. O SQL do modelo nao e corrigido automaticamente.')
perguntas = [
    'Qual foi a margem de contribuicao da Educacao em agosto de 2026?',
    'Qual foi a margem de contribuicao da Educacao em dezembro de 2026?',
]
pergunta = st.selectbox('Pergunta', perguntas)
colunas = st.columns(3)
for estagio, coluna in enumerate(colunas, 1):
    with coluna:
        st.subheader(f'Estagio {estagio}')
        st.caption(['LLM + banco', 'LLM + banco + RAG', 'LLM + banco + RAG + guardrails'][estagio-1])
        if st.button('Executar', key=f'executar_{estagio}'):
            with st.spinner('Consultando Ollama...'):
                resultado = consultar(pergunta, estagio)
            st.session_state[f'resultado_{estagio}'] = resultado
        resultado = st.session_state.get(f'resultado_{estagio}')
        if resultado and resultado['pergunta'] == pergunta:
            st.metric('Status', resultado['status'])
            st.write(resultado['resposta'])
            if resultado['linhas']:
                st.dataframe([dict(zip(resultado['colunas'], r)) for r in resultado['linhas']], hide_index=True)
            st.markdown('**SQL original do Ollama**')
            st.code(resultado['sql_original'] or '(abstencao)', language='sql')
            st.markdown('**SQL submetido ao DuckDB**')
            st.code(resultado['sql_executado'] or '(nao executado)', language='sql')
            with st.expander('Documentacao recuperada'):
                st.json(resultado['contexto'])
            with st.expander('Verificacoes'):
                st.write(resultado['validacoes'] or 'Nenhuma verificacao semantica')
