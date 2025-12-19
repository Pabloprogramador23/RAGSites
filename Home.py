import streamlit as st
import asyncio
import sys
from rag.orchestrator_parallel import run_all_sites_parallel
import styles  # Import the new styles module

# Configuração da página
st.set_page_config(
    page_title="RAG Unificado - Home",
    page_icon="🌌",
    layout="wide"
)

# Load Global CSS
styles.load_css()

# Hero Section
st.markdown('<h1 class="gradient-text" style="font-size: 3.5rem; margin-bottom: 0;">Sistema RAG Unificado</h1>', unsafe_allow_html=True)
st.markdown('<p style="font-size: 1.2rem; margin-bottom: 40px; color: #888;">Inteligência Artificial para Monitoramento de Notícias e Documentos</p>', unsafe_allow_html=True)

# Main Stats/Intro Grid
col_intro, col_status = st.columns([2, 1])

with col_intro:
    st.markdown(styles.card_component(
        "Bem-vindo ao Futuro",
        """
        Este sistema integra coleta de notícias em tempo real com avançados modelos de linguagem (Gemini).
        <br><br>
        <ul>
            <li><b>📰 Notícias em Tempo Real</b>: Coleta automática de portais locais.</li>
            <li><b>🧠 RAG Avançado</b>: Respostas baseadas em fatos, não alucinações.</li>
            <li><b>⚡ Geração de Conteúdo</b>: Crie matérias e posts em segundos.</li>
        </ul>
        """
    ), unsafe_allow_html=True)

with col_status:
    st.markdown(styles.card_component(
        "Status do Sistema",
        """
        <div style="display: flex; align-items: center; margin-bottom: 10px;">
            <span style="height: 10px; width: 10px; background-color: #00FF99; border-radius: 50%; display: inline-block; margin-right: 10px;"></span>
            Orquestrador: <b>Online</b>
        </div>
        <div style="display: flex; align-items: center; margin-bottom: 10px;">
            <span style="height: 10px; width: 10px; background-color: #00FF99; border-radius: 50%; display: inline-block; margin-right: 10px;"></span>
            Banco de Dados: <b>Conectado</b>
        </div>
        <div style="display: flex; align-items: center;">
            <span style="height: 10px; width: 10px; background-color: #4CC9F0; border-radius: 50%; display: inline-block; margin-right: 10px;"></span>
            Modelo: <b>Gemini-2.5-Flash</b>
        </div>
        """
    ), unsafe_allow_html=True)

st.write("") # Spacer
st.divider()

st.subheader("🚀 Painel de Controle")

# Actions Bar
col_action, col_metrics = st.columns([1, 2])

with col_action:
    st.write("Atualizar Base de Conhecimento")
    if st.button("Iniciar Ingestão de Notícias", type="primary", use_container_width=True):
        with st.status("Giro de Notícias em Andamento...", expanded=True) as status:
            st.write("Inicializando scrapers paralelos...")
            
            if sys.platform == 'win32':
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            
            try:
                results = asyncio.run(run_all_sites_parallel())
                status.update(label="Ingestão Concluída!", state="complete", expanded=False)
                
                # Store results in session state to persist
                st.session_state['last_results'] = results
                
            except Exception as e:
                status.update(label="Erro Crítico", state="error")
                st.error(f"Falha no pipeline: {e}")

# Results Section (if available)
if 'last_results' in st.session_state:
    results = st.session_state['last_results']
    st.markdown("### 📊 Relatório da Última Execução")
    
    total_artigos = sum(r['artigos'] for r in results if r['status'] == 'Sucesso')
    
    # Metricas principais
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Artigos", total_artigos)
    m2.metric("Sites Processados", len(results))
    m3.metric("Status", "Sucesso" if total_artigos > 0 else "Atenção")
    
    # Detalhes em Grid
    st.write("")
    result_cols = st.columns(3)
    for i, item in enumerate(results):
        col = result_cols[i % 3]
        if item["status"] == "Sucesso":
            content = f"✅ {item['artigos']} artigos <br> ⚡ {item['tempo']:.1f}s"
            source_color = "#4CC9F0"
        else:
            content = f"❌ Erro: {item.get('erro')}"
            source_color = "#FF4B4B"
            
        with col:
            st.markdown(styles.card_component(
                item['site'].upper(),
                content,
                source="Pipeline Log"
            ), unsafe_allow_html=True)

