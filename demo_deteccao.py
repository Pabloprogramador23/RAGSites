#!/usr/bin/env python
"""
Demonstração prática de como funciona a detecção automática.

Execute: python demo_deteccao.py
"""

def demo_agentrag():
    """Demonstra como o AgentRAG funciona."""
    print("="*70)
    print("🤖 DEMO 1: Como o AgentRAG (Gemini) Decide")
    print("="*70)
    
    from agentRAG.agenticRAG import AgentRAG
    from datasets import Datasets
    
    agent = AgentRAG()
    datasets = Datasets()
    
    # Mostrar datasets disponíveis
    print("\n📊 Datasets configurados:")
    for i, d in enumerate(datasets.datasets, 1):
        print(f"\n{i}. {d['dataset']}")
        print(f"   Tipo: {d.get('type', 'N/A')}")
        print(f"   Descrição: {d['description']}")
        print(f"   Locale: {d['locale']}")
    
    # Testar diferentes perguntas
    perguntas = [
        "Quais as principais notícias de hoje?",
        "O que são datasets sintéticos?",
        "Notícias sobre a Prefeitura de Fortaleza",
        "Explique sobre abandono afetivo no direito"
    ]
    
    print("\n" + "="*70)
    print("🧪 TESTANDO DETECÇÃO AUTOMÁTICA")
    print("="*70)
    
    for pergunta in perguntas:
        print(f"\n❓ Pergunta: '{pergunta}'")
        
        try:
            # Chamar AgentRAG
            resultado = agent.query(pergunta)
            
            print(f"   ✅ Dataset escolhido: {resultado.get('dataset_name', 'N/A')}")
            print(f"   🌍 Locale: {resultado.get('locale', 'N/A')}")
            
            # Buscar tipo do dataset
            dataset_name = resultado.get('dataset_name', '')
            matching = [d for d in datasets.datasets if d['dataset'] == dataset_name]
            
            if matching:
                tipo = matching[0].get('type', 'N/A')
                print(f"   📂 Tipo detectado: {tipo}")
            else:
                print(f"   ⚠️ Dataset não encontrado em datasets.py")
                
        except Exception as e:
            print(f"   ❌ Erro: {e}")


def demo_fallback():
    """Demonstra o fallback por palavras-chave."""
    print("\n" + "="*70)
    print("🔤 DEMO 2: Fallback por Palavras-Chave")
    print("="*70)
    
    from unified_rag import UnifiedRAG
    
    rag = UnifiedRAG()
    
    # Simular perguntas que podem não ter dataset específico
    perguntas_teste = [
        ("Notícias de hoje", "news"),
        ("O que aconteceu ontem?", "news"),
        ("Reportagem sobre economia", "news"),
        ("Datasets sintéticos", "documents"),
        ("Teoria de grafos", "documents"),
    ]
    
    print("\n🧪 Testando detecção por palavras-chave:")
    
    for pergunta, tipo_esperado in perguntas_teste:
        tipo_detectado = rag._detect_type_from_query(pergunta)
        status = "✅" if tipo_detectado == tipo_esperado else "❌"
        
        print(f"\n{status} '{pergunta}'")
        print(f"   Esperado: {tipo_esperado}")
        print(f"   Detectado: {tipo_detectado}")


def demo_fluxo_completo():
    """Demonstra o fluxo completo de uma query."""
    print("\n" + "="*70)
    print("🔄 DEMO 3: Fluxo Completo de uma Query")
    print("="*70)
    
    from unified_rag import UnifiedRAG
    
    rag = UnifiedRAG()
    
    pergunta = "Quais as principais notícias de hoje?"
    
    print(f"\n❓ Pergunta: '{pergunta}'")
    print("\n📋 Etapas do processamento:\n")
    
    # Simular etapas
    print("1️⃣ AgentRAG recebe a pergunta")
    print("   → Envia para Gemini com lista de datasets")
    print("   → Gemini analisa e escolhe dataset")
    
    print("\n2️⃣ Matching de Tipo")
    print("   → Busca dataset_name em datasets.py")
    print("   → Extrai campo 'type'")
    
    print("\n3️⃣ Roteamento")
    print("   → Se type='news' → NewsRetriever")
    print("   → Se type='documents' → Retriever")
    
    print("\n4️⃣ Busca Semântica")
    print("   → Gera embedding da pergunta")
    print("   → Busca chunks similares no ChromaDB")
    print("   → Retorna top N chunks")
    
    print("\n5️⃣ Geração de Resposta")
    print("   → Augmentation cria prompt com chunks")
    print("   → Gemini gera resposta contextualizada")
    print("   → Retorna resposta + metadata")
    
    # Executar query real (se tiver dados)
    print("\n" + "-"*70)
    print("🚀 Executando query real...")
    print("-"*70)
    
    try:
        result = rag.query(pergunta, n_results=3)
        
        print(f"\n✅ Query executada com sucesso!")
        print(f"\n📊 Metadata:")
        for key, value in result['metadata'].items():
            print(f"   {key}: {value}")
        
        print(f"\n📝 Resposta (primeiros 200 chars):")
        print(f"   {result['answer'][:200]}...")
        
    except Exception as e:
        print(f"\n⚠️ Não foi possível executar query real: {e}")
        print("   (Isso é normal se não houver dados indexados)")


def demo_comparacao_tipos():
    """Compara busca em notícias vs documentos."""
    print("\n" + "="*70)
    print("⚖️ DEMO 4: Comparação entre Tipos")
    print("="*70)
    
    from unified_rag import UnifiedRAG
    
    rag = UnifiedRAG()
    
    pergunta = "tecnologia"
    
    print(f"\n❓ Mesma pergunta: '{pergunta}'")
    print("\n🔍 Testando com diferentes force_type:\n")
    
    # Teste 1: Forçar notícias
    print("1️⃣ force_type='news'")
    try:
        result = rag.query(pergunta, force_type="news", n_results=3)
        print(f"   ✅ Tipo usado: {result['metadata']['dataset_type']}")
        print(f"   📊 Chunks encontrados: {result['metadata']['chunks_found']}")
    except Exception as e:
        print(f"   ⚠️ Erro: {e}")
    
    # Teste 2: Forçar documentos
    print("\n2️⃣ force_type='documents'")
    try:
        result = rag.query(pergunta, force_type="documents", n_results=3)
        print(f"   ✅ Tipo usado: {result['metadata']['dataset_type']}")
        print(f"   📊 Chunks encontrados: {result['metadata']['chunks_found']}")
    except Exception as e:
        print(f"   ⚠️ Erro: {e}")
    
    # Teste 3: Automático
    print("\n3️⃣ Automático (sem force_type)")
    try:
        result = rag.query(pergunta, n_results=3)
        print(f"   ✅ Tipo detectado: {result['metadata']['dataset_type']}")
        print(f"   📂 Dataset: {result['metadata']['dataset_name']}")
        print(f"   📊 Chunks encontrados: {result['metadata']['chunks_found']}")
    except Exception as e:
        print(f"   ⚠️ Erro: {e}")


def main():
    """Executa todas as demos."""
    print("\n" + "="*70)
    print("🎓 DEMONSTRAÇÃO: Como Funciona a Detecção Automática")
    print("="*70)
    
    try:
        # Demo 1: AgentRAG
        demo_agentrag()
        
        # Demo 2: Fallback
        demo_fallback()
        
        # Demo 3: Fluxo completo
        demo_fluxo_completo()
        
        # Demo 4: Comparação
        demo_comparacao_tipos()
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Demo interrompida pelo usuário.")
    except Exception as e:
        print(f"\n\n❌ Erro na demo: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*70)
    print("✅ DEMO CONCLUÍDA")
    print("="*70)
    print("\n💡 Para entender melhor, leia:")
    print("   - COMO_FUNCIONA_DETECCAO.md")
    print("   - unified_rag.py (linhas 73-90)")
    print("   - agentRAG/agenticRAGemini.py")
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    main()
