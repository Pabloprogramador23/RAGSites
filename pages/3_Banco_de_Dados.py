import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

st.set_page_config(
    page_title="Banco de Dados",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Banco de Dados de Notícias")
st.markdown("Explore as notícias coletadas e armazenadas no Data Lake.")

# Configuração do Banco de Dados
DB_PATH = Path("chroma_db/article_tracker.db")

def get_connection():
    if not DB_PATH.exists():
        st.error(f"Banco de dados não encontrado em: {DB_PATH}")
        return None
    return sqlite3.connect(str(DB_PATH))

# Filtros
with st.sidebar:
    st.header("🔍 Filtros")
    
    # Filtro de Data
    today = datetime.now().date()
    date_range = st.date_input(
        "Período de Coleta:",
        value=(today - timedelta(days=7), today),
        max_value=today
    )
    
    # Filtro de Site
    conn = get_connection()
    sites = []
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT collection_name FROM processed_articles")
            sites = [row[0] for row in cursor.fetchall()]
        except Exception as e:
            st.error(f"Erro ao buscar sites: {e}")
        finally:
            conn.close()
    
    selected_sites = st.multiselect(
        "Filtrar por Site:",
        options=sites,
        default=sites
    )

# Carregar Dados
if len(date_range) == 2 and selected_sites:
    start_date, end_date = date_range
    
    conn = get_connection()
    if conn:
        try:
            # Query
            query = f"""
                SELECT 
                    title, 
                    collection_name, 
                    processed_at, 
                    url, 
                    full_text,
                    screenshot_path
                FROM processed_articles 
                WHERE 
                    date(processed_at) BETWEEN ? AND ?
                    AND collection_name IN ({','.join(['?']*len(selected_sites))})
                ORDER BY processed_at DESC
            """
            
            params = [start_date, end_date] + selected_sites
            
            df = pd.read_sql_query(query, conn, params=params)
            
            st.info(f"Encontrados {len(df)} artigos.")
            
            # Exibição em Cards
            for index, row in df.iterrows():
                with st.container():
                    # Card Header
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.subheader(row['title'] if row['title'] else "Sem Título")
                        st.caption(f"📅 {row['processed_at']} | 🌐 {row['collection_name'].upper()}")
                        st.markdown(f"🔗 [Link Original]({row['url']})")
                    
                    with col2:
                        # Tenta mostrar imagem se existir
                        if row['screenshot_path']:
                            img_path = Path(row['screenshot_path'])
                            if img_path.exists():
                                st.image(str(img_path), use_column_width=True)
                            else:
                                # Tenta caminho relativo ao root
                                root_img_path = Path(".") / row['screenshot_path']
                                if root_img_path.exists():
                                    st.image(str(root_img_path), use_column_width=True)
                                    
                                    # Botão de Download da Imagem
                                    with open(root_img_path, "rb") as file:
                                        btn = st.download_button(
                                            label="📥 Baixar Screenshot",
                                            data=file,
                                            file_name=f"screenshot_{index}.png",
                                            mime="image/png",
                                            key=f"dl_img_{index}"
                                        )

                    # Expander para conteúdo completo
                    with st.expander("📄 Ver Conteúdo Completo"):
                        st.text_area("Texto Extraído", row['full_text'], height=300, key=f"text_{index}")
                        
                        # Download Button
                        st.download_button(
                            label="📥 Baixar Texto",
                            data=row['full_text'],
                            file_name=f"artigo_{index}.txt",
                            mime="text/plain",
                            key=f"dl_{index}"
                        )
                    
                    st.divider()
                    
        except Exception as e:
            st.error(f"Erro ao carregar dados: {e}")
        finally:
            conn.close()
else:
    st.warning("Selecione um período e pelo menos um site para visualizar os dados.")
