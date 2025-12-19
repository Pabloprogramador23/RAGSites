import streamlit as st
from unified_rag import UnifiedRAG
from prompts import PROMPT_JORNALISTA, PROMPT_SOCIAL_MEDIA
from generation import Generation
from augmentation import Augmentation
import time
import styles

st.set_page_config(
    page_title="Gerador de Conteúdo",
    page_icon="📝",
    layout="wide"
)

# Load Global CSS
styles.load_css()

st.markdown('<h1 class="gradient-text">📝 Gerador de Conteúdo Automático</h1>', unsafe_allow_html=True)
st.markdown("Gere matérias jornalísticas e conteúdo para redes sociais a partir das notícias coletadas.")

# Inicializar RAG e componentes
@st.cache_resource
def get_rag_components():
    rag = UnifiedRAG()
    return rag, rag.generation

try:
    rag, generation_model = get_rag_components()
except Exception as e:
    st.error(f"Erro ao inicializar componentes: {e}")
    st.stop()

# Sidebar
with st.sidebar:
    st.header("⚙️ Configurações")
    n_chunks = st.slider("Número de chunks para contexto:", 5, 30, 15)
    site_filter = st.text_input("Filtrar por site (opcional):", placeholder="Ex: opovo")

# Botão Principal
if st.button("🚀 Gerar Conteúdo Completo", type="primary"):
    
    # 1. Recuperação de Contexto
    with st.status("🔍 Etapa 1: Recuperando contexto...", expanded=True) as status:
        query_contexto = "Quais as principais notícias recentes de Fortaleza e Ceará?"
        
        # Busca chunks de notícias
        chunks = rag._retrieve_news(
            query=query_contexto,
            n_results=n_chunks,
            site_filter=site_filter if site_filter else None
        )
        
        if not chunks:
            status.update(label="❌ Nenhum chunk encontrado!", state="error")
            st.stop()
            
        status.update(label=f"✅ {len(chunks)} chunks recuperados!", state="complete", expanded=False)

    # 2. Geração Jornalística
    with st.status("📰 Etapa 2: Escrevendo matérias jornalísticas...", expanded=True) as status:
        # Prepara prompt
        chunk_texts = [c.get('chunk_text', str(c)) for c in chunks]
        prompt_jornalista = Augmentation.generate_prompt(query_contexto, chunk_texts)
        
        # Substitui a instrução padrão do Augmentation pelo Prompt do Jornalista
        # O Augmentation cria um prompt com <chunks> e <query>. 
        # Vamos injetar os chunks no PROMPT_JORNALISTA manualmente para ter mais controle,
        # ou usar o augmentation e pedir para o modelo seguir o PROMPT_JORNALISTA.
        # Melhor abordagem: Montar o prompt final manualmente usando os chunks recuperados.
        
        separador = "\n\n------------------------\n\n" 
        chunks_formatados = f"Conhecimento\n------------------------\n\n{separador.join(chunk_texts)}"
        
        final_prompt_jornalista = f"""{PROMPT_JORNALISTA}
        
        <CHUNKS_DO_RAG>
        {chunks_formatados}
        </CHUNKS_DO_RAG>
        """
        
        materias_jornalisticas = generation_model.generate(final_prompt_jornalista)
        
        st.session_state['materias'] = materias_jornalisticas
        status.update(label="✅ Matérias geradas!", state="complete", expanded=False)

    # 3. Geração Social Media
    with st.status("📱 Etapa 3: Criando conteúdo para Instagram...", expanded=True) as status:
        
        final_prompt_social = f"""{PROMPT_SOCIAL_MEDIA}
        
        <MATERIA_JORNALISTICA>
        {materias_jornalisticas}
        </MATERIA_JORNALISTICA>
        """
        
        conteudo_social = generation_model.generate(final_prompt_social)
        
        st.session_state['social'] = conteudo_social
        status.update(label="✅ Conteúdo social gerado!", state="complete", expanded=False)

# Exibição dos Resultados
if 'materias' in st.session_state and 'social' in st.session_state:
    st.divider()
    
    col_news, col_social = st.columns(2)
    
    with col_news:
        st.subheader("📰 Matérias Jornalísticas")
        st.text_area("Conteúdo Gerado", st.session_state['materias'], height=600)
        st.download_button(
            label="📥 Baixar Matérias (.txt)",
            data=st.session_state['materias'],
            file_name="materias_geradas.txt",
            mime="text/plain"
        )
        
    with col_social:
        st.subheader("📱 Conteúdo Instagram")
        st.text_area("Conteúdo Gerado", st.session_state['social'], height=600)
        st.download_button(
            label="📥 Baixar Social Media (.txt)",
            data=st.session_state['social'],
            file_name="conteudo_social.txt",
            mime="text/plain"
        )
