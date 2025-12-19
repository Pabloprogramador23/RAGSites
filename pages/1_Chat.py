import streamlit as st
from unified_rag import UnifiedRAG
import styles

# Configuração da página
st.set_page_config(
    page_title="Chat - RAG Unificado",
    page_icon="💬",
    layout="wide"
)

# Load Global CSS
styles.load_css()

# Título
st.markdown('<h1 class="gradient-text">💬 Chat com Notícias e Documentos</h1>', unsafe_allow_html=True)
st.markdown("**Tire dúvidas sobre o conteúdo coletado**")

# Sidebar com configurações
with st.sidebar:
    st.header("⚙️ Configurações")
    
    # Tipo de busca
    search_type = st.radio(
        "Tipo de busca:",
        ["Automático", "Notícias", "Documentos"],
        help="Automático: o sistema decide baseado na pergunta"
    )
    
    # Filtros
    st.subheader("🔍 Filtros")
    
    site_filter = None
    if search_type in ["Automático", "Notícias"]:
        site_filter = st.text_input(
            "Filtrar por site:",
            placeholder="Ex: opovo, ascom",
            help="Deixe vazio para buscar em todos os sites"
        )
    
    n_results = st.slider(
        "Número de resultados:",
        min_value=3,
        max_value=20,
        value=5,
        help="Quantos chunks usar para gerar a resposta"
    )
    
    show_chunks = st.checkbox("Mostrar chunks recuperados", value=False)
    
    # Informações
    st.divider()
    st.caption("💡 **Dicas:**")
    st.caption("• Use 'hoje', 'ontem' para notícias recentes")
    st.caption("• Mencione o site para filtrar (ex: 'no O Povo')")
    st.caption("• Perguntas técnicas buscam em documentos")

# Inicializar RAG
@st.cache_resource
def get_rag():
    return UnifiedRAG()

try:
    rag = get_rag()
    
    # Mostrar datasets disponíveis
    with st.expander("📊 Datasets Disponíveis"):
        datasets = rag.list_available_datasets()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**📄 Documentos:**")
            for doc in datasets['documents']:
                st.markdown(f"- {doc}")
        
        with col2:
            st.markdown("**📰 Notícias (últimos 30 dias):**")
            for news in datasets['news'][:10]:
                st.markdown(f"- {news}")
            if len(datasets['news']) > 10:
                st.markdown(f"*... e mais {len(datasets['news']) - 10} coleções*")
    
except Exception as e:
    st.error(f"❌ Erro ao inicializar o sistema: {e}")
    st.stop()

# Exemplos de perguntas
st.markdown("### 💬 Exemplos de perguntas:")
examples_col1, examples_col2 = st.columns(2)

with examples_col1:
    st.markdown("**📰 Notícias:**")
    if st.button("Principais notícias de hoje"):
        st.session_state.example_query = "Quais as principais notícias de hoje?"
    if st.button("Notícias sobre a Prefeitura"):
        st.session_state.example_query = "O que foi publicado sobre a Prefeitura de Fortaleza?"

with examples_col2:
    st.markdown("**📄 Documentos:**")
    if st.button("O que são datasets sintéticos?"):
        st.session_state.example_query = "O que são datasets sintéticos e como são usados?"
    if st.button("Direito constitucional"):
        st.session_state.example_query = "Explique sobre abandono afetivo no direito constitucional"

# Inicializar histórico
if "messages" not in st.session_state:
    st.session_state.messages = []

# Usar exemplo se clicado
if "example_query" in st.session_state:
    prompt = st.session_state.example_query
    del st.session_state.example_query
else:
    # Input do usuário
    prompt = st.chat_input("Digite sua pergunta...")

# Exibir mensagens do histórico
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("metadata"):
            with st.expander("ℹ️ Detalhes"):
                st.json(message["metadata"])

# Processar nova pergunta
if prompt:
    # Adicionar pergunta do usuário
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Processar e responder
    with st.chat_message("assistant"):
        with st.spinner("🔍 Buscando informações..."):
            # Determinar tipo forçado
            force_type = None
            if search_type == "Notícias":
                force_type = "news"
            elif search_type == "Documentos":
                force_type = "documents"
            
            # Executar query
            result = rag.query(
                question=prompt,
                n_results=n_results,
                force_type=force_type,
                site_filter=site_filter if site_filter else None,
                return_chunks=show_chunks
            )
            
            # Exibir resposta
            st.markdown(result["answer"])
            
            # Exibir metadata
            metadata = result.get("metadata", {})
            st.caption(f"📊 Tipo: {metadata.get('dataset_type', 'N/A')} | "
                      f"Dataset: {metadata.get('dataset_name', 'N/A')} | "
                      f"Chunks: {metadata.get('chunks_found', 0)}")
            
            # Exibir chunks se solicitado
            if show_chunks and result.get("chunks"):
                with st.expander(f"📚 Chunks recuperados ({len(result['chunks'])})"):
                    for i, chunk in enumerate(result['chunks'][:10], 1):
                        st.markdown(f"**[{i}]** {chunk.get('title', 'Sem título')}")
                        if isinstance(chunk, dict):
                            st.caption(f"Fonte: {chunk.get('site', 'N/A')} | "
                                     f"Relevância: {1 - chunk.get('distance', 1):.1%}")
                            st.text(chunk.get('chunk_text', str(chunk))[:200] + "...")
                        else:
                            st.text(str(chunk)[:200] + "...")
                        st.divider()
    
    # Adicionar resposta ao histórico
    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "metadata": result.get("metadata")
    })

