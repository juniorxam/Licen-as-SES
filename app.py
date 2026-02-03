import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import plotly.express as px
import plotly.graph_objects as go
from database import Database
import hashlib
import time
import io

# Configuração da página
st.set_page_config(
    page_title="Controle de Licenças para Tratamento de Saúde",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado ATUALIZADO
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #3B82F6;
        margin-bottom: 1rem;
    }
    .stat-card {
        background: white;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 20px;
        border-left: 5px solid;
        cursor: pointer;
        transition: all 0.3s ease;
    }
    .stat-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.15);
    }
    .stat-total { border-left-color: #1E3A8A; }
    .stat-recebido { border-left-color: #F59E0B; }
    .stat-concluido { border-left-color: #10B981; }
    .stat-junta { border-left-color: #DC2626; }
    
    .status-badge {
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .status-recebido { background-color: #FEF3C7; color: #92400E; }
    .status-emanalise { background-color: #DBEAFE; color: #1E40AF; }
    .status-prontoparaenvio { background-color: #A7F3D0; color: #065F46; }
    .status-encaminhadoajunta { background-color: #FDE68A; color: #92400E; }
    .status-concluido { background-color: #D1FAE5; color: #065F46; }
    .status-arquivado { background-color: #E5E7EB; color: #374151; }
    
    .junta-badge {
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        display: inline-block;
    }
    .junta-sim { background-color: #FECACA; color: #7F1D1D; }
    .junta-nao { background-color: #D1FAE5; color: #065F46; }
    
    .license-card {
        background: white;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid;
    }
    
    .stButton>button {
        border-radius: 8px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
    }
    
    /* Animações */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .fade-in {
        animation: fadeIn 0.5s ease-out;
    }
    
    /* Estilos para formulários */
    .form-container {
        background: white;
        padding: 30px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .document-item {
        background: #f8f9fa;
        border-left: 4px solid #3B82F6;
        padding: 10px;
        margin: 5px 0;
        border-radius: 4px;
    }
    
    /* Sidebar mais compacta */
    .sidebar-user-info {
        text-align: center;
        padding: 10px 0;
        border-bottom: 1px solid #e5e7eb;
        margin-bottom: 15px;
    }
    
    .sidebar-user-name {
        font-size: 1rem;
        font-weight: 600;
        margin: 5px 0;
    }
    
    .sidebar-user-role {
        font-size: 0.85rem;
        color: #6b7280;
        margin-bottom: 5px;
    }
    
    .sidebar-user-username {
        font-size: 0.8rem;
        color: #9ca3af;
    }
</style>
""", unsafe_allow_html=True)

# Inicializar banco de dados
@st.cache_resource
def init_db():
    return Database()

db = init_db()

# Sistema de autenticação e sessão
def init_session():
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'current_filter' not in st.session_state:
        st.session_state.current_filter = {}
    if 'clicked_metric' not in st.session_state:
        st.session_state.clicked_metric = None
    if 'view_mode' not in st.session_state:
        st.session_state.view_mode = 'dashboard'
    if 'selected_licenca' not in st.session_state:
        st.session_state.selected_licenca = None
    if 'edit_mode' not in st.session_state:
        st.session_state.edit_mode = False
    if 'selected_remessa' not in st.session_state:
        st.session_state.selected_remessa = None

def login():
    st.markdown('<div class="main-header">🔐 Login - Sistema de Licenças para Tratamento de Saúde</div>', unsafe_allow_html=True)
    
    with st.container():
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            with st.form("login_form"):
                username = st.text_input("Usuário", placeholder="Digite seu usuário")
                password = st.text_input("Senha", type="password", placeholder="Digite sua senha")
                
                submit = st.form_submit_button("Entrar", type="primary", use_container_width=True)
                
                if submit:
                    if username and password:
                        user = db.verificar_login(username, password)
                        if user:
                            st.session_state.authenticated = True
                            st.session_state.user = user
                            st.success(f"Bem-vindo, {user['nome_completo']}!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Usuário ou senha incorretos!")
                    else:
                        st.warning("Preencha todos os campos!")
            
            st.markdown("---")
            st.markdown("**Credenciais padrão para teste:**")
            st.info("👤 Usuário: admin | 🔑 Senha: admin123")

def logout():
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.current_filter = {}
    st.session_state.clicked_metric = None
    st.rerun()

def verificar_permissao(acao: str) -> bool:
    """Verifica se o usuário tem permissão para uma ação"""
    if not st.session_state.authenticated:
        return False
    
    niveis = {
        'consulta': ['visualizar'],
        'cadastro': ['visualizar', 'cadastrar', 'editar'],
        'administrador': ['visualizar', 'cadastrar', 'editar', 'excluir', 'gerenciar_usuarios']
    }
    
    nivel_usuario = st.session_state.user.get('nivel_acesso', 'consulta')
    return acao in niveis.get(nivel_usuario, [])

# Componentes reutilizáveis
def render_metric_card(title, value, color_class, metric_type=None, icon="📊"):
    """Renderiza um cartão de métrica clicável"""
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown(f"<div class='fade-in'>", unsafe_allow_html=True)
        st.markdown(f"**{title}**")
        st.markdown(f"<h2 style='color: #1E3A8A; margin: 0;'>{value}</h2>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"<div style='font-size: 2.5rem; text-align: center;'>", unsafe_allow_html=True)
        st.markdown(icon)
        st.markdown("</div>", unsafe_allow_html=True)
    
    # Tornar clicável
    if st.button(f"🔍 Ver {title.lower()}", key=f"btn_{title}", use_container_width=True):
        st.session_state.clicked_metric = metric_type
        st.session_state.view_mode = 'search'
        if metric_type == 'recebidos':
            st.session_state.current_filter = {'situacao': 'Recebido'}
        elif metric_type == 'concluidos':
            st.session_state.current_filter = {'situacao': 'Concluído'}
        elif metric_type == 'junta':
            st.session_state.current_filter = {'destino_junta_medica': True}
        elif metric_type == 'todos':
            st.session_state.current_filter = {}
        st.rerun()

# PÁGINA: Dashboard ATUALIZADO (sem filtros rápidos)
def show_dashboard():
    st.markdown('<div class="main-header">🏠 Dashboard Interativo</div>', unsafe_allow_html=True)
    
    # Obter estatísticas
    stats = db.get_estatisticas()
    
    # Métricas principais em colunas
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        render_metric_card(
            "Total Licenças", 
            stats['total_licencas'], 
            "stat-total",
            metric_type="todos",
            icon="🏥"
        )
    
    with col2:
        recebidos = stats['por_situacao'].get('Recebido', 0)
        render_metric_card(
            "Recebidas", 
            recebidos, 
            "stat-recebido",
            metric_type="recebidos",
            icon="📥"
        )
    
    with col3:
        concluidos = stats['por_situacao'].get('Concluído', 0)
        render_metric_card(
            "Concluídas", 
            concluidos, 
            "stat-concluido",
            metric_type="concluidos",
            icon="✅"
        )
    
    with col4:
        junta_pendentes = stats['junta_stats']['pendentes_envio']
        render_metric_card(
            "Para Junta", 
            junta_pendentes, 
            "stat-junta",
            metric_type="junta",
            icon="📋"
        )
    
    st.markdown("---")
    
    # Gráficos interativos
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📊 Distribuição por Situação")
        if stats['por_situacao']:
            fig = px.pie(
                values=list(stats['por_situacao'].values()),
                names=list(stats['por_situacao'].keys()),
                color_discrete_sequence=px.colors.qualitative.Set3,
                hole=0.3
            )
            fig.update_traces(
                textposition='inside', 
                textinfo='percent+label',
                hoverinfo='label+percent+value',
                hovertemplate="<b>%{label}</b><br>Quantidade: %{value}<br>Porcentagem: %{percent}"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("📭 Nenhuma licença cadastrada")
    
    with col2:
        st.markdown("### 📈 Licenças por Tipo")
        if stats['por_tipo']:
            fig = px.bar(
                x=list(stats['por_tipo'].keys()),
                y=list(stats['por_tipo'].values()),
                color=list(stats['por_tipo'].values()),
                color_continuous_scale='Viridis',
                labels={'x': 'Tipo de Licença', 'y': 'Quantidade'}
            )
            fig.update_traces(
                hovertemplate="<b>Tipo: %{x}</b><br>Quantidade: %{y}",
                marker_line_width=0
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("📭 Nenhuma licença cadastrada")
    
    # Licenças recentes
    st.markdown("### 📋 Licenças Recentes")
    recent_lics = db.get_licencas_recentes(10)
    
    if recent_lics:
        for lic in recent_lics:
            with st.container():
                if st.button(
                    f"🏥 {lic['numero_protocolo']} - {lic['nome_servidor']}",
                    key=f"recent_{lic['numero_protocolo']}",
                    use_container_width=True
                ):
                    st.session_state.selected_licenca = lic['id']
                    st.session_state.view_mode = 'details'
                    st.rerun()
                
                col1, col2, col3 = st.columns([3, 2, 1])
                
                with col1:
                    st.markdown(f"👤 **Servidor:** {lic['nome_servidor']}")
                    if lic.get('matricula'):
                        st.markdown(f"🔢 **Matrícula:** {lic['matricula']}")
                
                with col2:
                    situacao_class = f"status-{lic['situacao'].lower().replace(' ', '')}"
                    st.markdown(f'<span class="status-badge {situacao_class}">{lic["situacao"]}</span>', 
                               unsafe_allow_html=True)
                
                with col3:
                    if lic.get('destino_junta_medica'):
                        st.markdown(f'<span class="junta-badge junta-sim">Para Junta</span>', 
                                   unsafe_allow_html=True)
                    else:
                        st.markdown(f'<span class="junta-badge junta-nao">Não</span>', 
                                   unsafe_allow_html=True)
                
                st.markdown(f"📅 **Solicitação:** {lic['data_solicitacao']} | 📋 **Tipo:** {lic.get('tipo_licenca', 'N/A')}")
                st.markdown("---")
    else:
        st.info("📭 Nenhuma licença cadastrada")
    
    # Geração de remessa para junta médica (apenas para cadastro e admin)
    if verificar_permissao('cadastrar'):
        st.markdown("---")
        st.markdown("### 📦 Geração de Remessa para Junta Médica")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.info(f"⚠️ **Licenças pendentes para envio à Junta Médica:** {stats['junta_stats']['pendentes_envio']}")
            if stats['junta_stats']['pendentes_envio'] > 0:
                st.warning("**Atenção:** Gere a remessa diária para encaminhar as licenças à Junta Médica.")
        
        with col2:
            if st.button("📦 Gerar Remessa Diária", type="primary", use_container_width=True):
                data_hoje = date.today().strftime('%Y-%m-%d')
                remessa_id = db.criar_remessa_junta(data_hoje, st.session_state.user['id'])
                
                if remessa_id:
                    st.success(f"✅ Remessa #{remessa_id} gerada com sucesso!")
                    st.info(f"Foram incluídas {stats['junta_stats']['pendentes_envio']} licenças na remessa.")
                    time.sleep(2)
                    st.rerun()
                else:
                    st.error("❌ Não há licenças pendentes para envio à Junta Médica.")

# PÁGINA: Nova Licença ATUALIZADA
def show_new_license():
    if not verificar_permissao('cadastrar'):
        st.error("⛔ Acesso restrito! Você não tem permissão para cadastrar licenças.")
        return
    
    st.markdown('<div class="main-header">🏥 Nova Licença para Tratamento de Saúde</div>', unsafe_allow_html=True)
    
    # Cadastro rápido de opções (fora do formulário)
    with st.expander("➕ Cadastrar novas opções (tipos de licença e documentos)", expanded=False):
        tab_tipo, tab_doc = st.tabs(["📋 Tipo de licença", "📎 Documento"])

        with tab_tipo:
            novo_tipo = st.text_input(
                "Novo tipo de licença",
                placeholder="Ex: Licença para acompanhamento em consulta",
                key="novo_tipo_licenca",
            )
            col_a, col_b = st.columns([1, 3])
            with col_a:
                if st.button("Adicionar tipo", type="primary", key="btn_add_tipo"):
                    if novo_tipo and novo_tipo.strip():
                        ok = db.adicionar_tipo_licenca(novo_tipo.strip())
                        if ok:
                            st.success("✅ Tipo de licença cadastrado!")
                            st.rerun()
                        else:
                            st.warning("⚠️ Esse tipo já existe.")
                    else:
                        st.error("❌ Informe uma descrição.")

            with tab_doc:
                novo_doc = st.text_input(
                    "Novo documento",
                    placeholder="Ex: Declaração de internação",
                    key="novo_documento",
                )
                col_a2, col_b2 = st.columns([1, 3])
                with col_a2:
                    if st.button("Adicionar documento", type="primary", key="btn_add_doc"):
                        if novo_doc and novo_doc.strip():
                            ok = db.adicionar_documento(novo_doc.strip())
                            if ok:
                                st.success("✅ Documento cadastrado!")
                                st.rerun()
                            else:
                                st.warning("⚠️ Esse documento já existe.")
                        else:
                            st.error("❌ Informe uma descrição.")

    with st.form("nova_licenca_form", clear_on_submit=True):
        st.markdown('<div class="form-container">', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            numero_protocolo = st.text_input("Número do Protocolo *", 
                                           placeholder="Ex: PROTO-2023-001",
                                           help="Número único de identificação do documento")
            nome_servidor = st.text_input("Nome do Servidor *", 
                                        placeholder="Nome completo do servidor",
                                        help="Nome completo do servidor solicitante")
            matricula = st.text_input("Matrícula", 
                                    placeholder="Número da matrícula",
                                    help="Matrícula do servidor (opcional)")
        
        with col2:
            data_solicitacao = st.date_input(
                "Data da Solicitação *",
                value=date.today(),
                help="Data em que a licença foi solicitada",
            )

            st.markdown("**Período da Licença (opcional)**")
            col_p1, col_p2 = st.columns(2)
            with col_p1:
                data_inicio_licenca = st.date_input(
                    "Início da Licença",
                    value=data_solicitacao,
                    help="Data de início do afastamento (se aplicável)",
                    key="data_inicio_licenca",
                )
            with col_p2:
                data_fim_licenca = st.date_input(
                    "Fim da Licença",
                    value=data_solicitacao,
                    help="Data final do afastamento (se aplicável)",
                    key="data_fim_licenca",
                )

            periodo_dias = 0
            if data_inicio_licenca and data_fim_licenca and data_fim_licenca >= data_inicio_licenca:
                periodo_dias = (data_fim_licenca - data_inicio_licenca).days + 1
            st.caption(f"📅 Período calculado: **{periodo_dias} dia(s)**")
            
            # Obter tipos de licença do banco
            tipos_licenca = db.obter_tipos_licenca()
            tipo_licenca_opcoes = {t['descricao']: t['id'] for t in tipos_licenca}
            tipo_licenca_desc = st.selectbox("Tipo de Licença *", 
                                           list(tipo_licenca_opcoes.keys()),
                                           help="Selecione o tipo de licença")
            tipo_licenca_id = tipo_licenca_opcoes[tipo_licenca_desc]
            
            situacao = st.selectbox("Situação", 
                                  db.situacoes,
                                  index=0,
                                  help="Situação atual da licença")
        
        # Documentos anexados - MELHORADO
        st.markdown("### 📎 Documentos Anexados")
        
        # Obter documentos do banco
        documentos = db.obter_documentos()
        
        if documentos:
            st.markdown("**Selecione os documentos anexados:**")
            
            # Criar colunas para organizar os documentos
            cols = st.columns(3)
            documentos_selecionados = {}
            
            for idx, doc in enumerate(documentos):
                with cols[idx % 3]:
                    if st.checkbox(doc['descricao'], key=f"doc_{doc['id']}"):
                        quantidade = st.number_input(
                            f"Quantidade de {doc['descricao']}",
                            min_value=1,
                            max_value=10,
                            value=1,
                            key=f"qtd_{doc['id']}"
                        )
                        observacoes = st.text_area(
                            f"Observações sobre {doc['descricao']}",
                            placeholder="Ex: data do exame, médico responsável, etc.",
                            key=f"obs_{doc['id']}",
                            height=60
                        )
                        
                        documentos_selecionados[doc['id']] = {
                            'quantidade': quantidade,
                            'observacoes': observacoes
                        }
        else:
            st.info("Nenhum tipo de documento cadastrado no sistema.")
        
        observacoes = st.text_area("Observações Gerais", 
                                 placeholder="Observações adicionais sobre a licença...", 
                                 height=100,
                                 help="Informações complementares")
        
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("**Campos marcados com * são obrigatórios**")
        
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            submit = st.form_submit_button("💾 Salvar Licença", type="primary", use_container_width=True)
        with col_btn2:
            limpar = st.form_submit_button("🗑️ Limpar Formulário", use_container_width=True)
        with col_btn3:
            cancelar = st.form_submit_button("❌ Cancelar", use_container_width=True)
        
        if submit:
            if not all([numero_protocolo, nome_servidor, tipo_licenca_desc]):
                st.error("❌ Preencha todos os campos obrigatórios!")
            else:
                # Preparar lista de documentos
                lista_documentos = []
                for doc_id, dados in documentos_selecionados.items():
                    lista_documentos.append({
                        'documento_id': doc_id,
                        'quantidade': dados['quantidade'],
                        'observacoes': dados['observacoes']
                    })
                
                licenca = {
                    'numero_protocolo': numero_protocolo.upper().strip(),
                    'nome_servidor': nome_servidor.strip(),
                    'matricula': matricula.strip() if matricula else None,
                    'data_solicitacao': data_solicitacao.strftime('%Y-%m-%d'),
                    'data_inicio_licenca': data_inicio_licenca.strftime('%Y-%m-%d') if data_inicio_licenca else None,
                    'data_fim_licenca': data_fim_licenca.strftime('%Y-%m-%d') if data_fim_licenca else None,
                    'periodo_dias': periodo_dias if periodo_dias else None,
                    'tipo_licenca_id': tipo_licenca_id,
                    'usuario_cadastrou': st.session_state.user['id'],
                    'situacao': situacao,
                    'observacoes': observacoes.strip() if observacoes else None,
                    'documentos': lista_documentos
                }
                
                try:
                    licenca_id = db.inserir_licenca(licenca)
                    if licenca_id:
                        st.success(f"✅ Licença {numero_protocolo.upper()} cadastrada com sucesso!")
                        st.balloons()
                        
                        # Perguntar se deseja marcar para junta
                        if st.checkbox("📤 Marcar para envio à Junta Médica?", value=True):
                            if db.marcar_para_junta_medica(licenca_id, st.session_state.user['id']):
                                st.success("✅ Licença marcada para envio à Junta Médica!")
                        
                        time.sleep(2)
                        st.session_state.view_mode = 'dashboard'
                        st.rerun()
                    else:
                        st.error("❌ Erro ao cadastrar licença. Verifique se o protocolo já existe.")
                except Exception as e:
                    st.error(f"❌ Erro: {str(e)}")
        
        if limpar:
            st.rerun()
        
        if cancelar:
            st.session_state.view_mode = 'dashboard'
            st.rerun()

# PÁGINA: Consulta de Licenças (FUNCIONAL)
def show_search_licenses(filtros=None):
    if filtros is None:
        filtros = st.session_state.current_filter
    
    st.markdown('<div class="main-header">🔍 Consulta de Licenças</div>', unsafe_allow_html=True)
    
    # Mostrar filtro ativo
    if filtros:
        st.info(f"🔍 Filtro ativo: {', '.join([f'{k}: {v}' for k, v in filtros.items()])}")
        if st.button("🧹 Limpar Filtros", key="clear_filters"):
            st.session_state.current_filter = {}
            st.session_state.clicked_metric = None
            st.rerun()
    
    # Filtros avançados
    with st.expander("🔎 Filtros Avançados", expanded=not bool(filtros)):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            filtro_nome = st.text_input("Nome do Servidor", 
                                      value=filtros.get('nome_servidor', ''),
                                      key="filtro_nome")
            filtro_matricula = st.text_input("Matrícula", 
                                           value=filtros.get('matricula', ''),
                                           key="filtro_matricula")
        
        with col2:
            filtro_protocolo = st.text_input("Número do Protocolo", 
                                           value=filtros.get('numero_protocolo', ''),
                                           key="filtro_protocolo")
            
            # Obter tipos de licença
            tipos_licenca = db.obter_tipos_licenca()
            tipos_opcoes = [""] + [t['descricao'] for t in tipos_licenca]
            filtro_tipo = st.selectbox("Tipo de Licença", 
                                     tipos_opcoes,
                                     key="filtro_tipo")
            tipo_licenca_id = next((t['id'] for t in tipos_licenca if t['descricao'] == filtro_tipo), None) if filtro_tipo else None
        
        with col3:
            filtro_situacao = st.selectbox("Situação", 
                                         [""] + db.situacoes,
                                         key="filtro_situacao")
            
            filtro_junta = st.selectbox("Destino Junta Médica", 
                                      ["", "Sim", "Não"],
                                      key="filtro_junta")
            destino_junta = None
            if filtro_junta == "Sim":
                destino_junta = True
            elif filtro_junta == "Não":
                destino_junta = False
        
        col4, col5 = st.columns(2)
        with col4:
            data_inicio = st.date_input("Data Início Solicitação", 
                                      value=None,
                                      key="data_inicio")
        with col5:
            data_fim = st.date_input("Data Fim Solicitação", 
                                   value=None,
                                   key="data_fim")
        
        col_btn1, col_btn2, col_btn3 = st.columns(3)
        with col_btn1:
            aplicar_filtros = st.button("🔍 Aplicar Filtros", type="primary", use_container_width=True, key="aplicar_filtros")
        with col_btn2:
            limpar = st.button("🧹 Limpar", use_container_width=True, key="limpar_filtros")
        with col_btn3:
            exportar = st.button("📤 Exportar", use_container_width=True, key="exportar_filtros")
        
        if aplicar_filtros:
            novo_filtro = {}
            if filtro_nome:
                novo_filtro['nome_servidor'] = filtro_nome
            if filtro_matricula:
                novo_filtro['matricula'] = filtro_matricula
            if filtro_protocolo:
                novo_filtro['numero_protocolo'] = filtro_protocolo
            if tipo_licenca_id:
                novo_filtro['tipo_licenca_id'] = tipo_licenca_id
            if filtro_situacao:
                novo_filtro['situacao'] = filtro_situacao
            if destino_junta is not None:
                novo_filtro['destino_junta_medica'] = destino_junta
            if data_inicio:
                novo_filtro['data_inicio'] = data_inicio.strftime('%Y-%m-%d')
            if data_fim:
                novo_filtro['data_fim'] = data_fim.strftime('%Y-%m-%d')
            
            st.session_state.current_filter = novo_filtro
            st.rerun()
        
        if limpar:
            st.session_state.current_filter = {}
            st.session_state.clicked_metric = None
            st.rerun()
        
        if exportar:
            licencas = db.buscar_licencas(filtros)
            if licencas:
                # Preparar dados para exportação
                dados_exportacao = []
                for lic in licencas:
                    dados_exportacao.append({
                        'Protocolo': lic['numero_protocolo'],
                        'Servidor': lic['nome_servidor'],
                        'Matrícula': lic.get('matricula', ''),
                        'Data Solicitação': lic['data_solicitacao'],
                        'Tipo Licença': lic.get('tipo_licenca', ''),
                        'Situação': lic['situacao'],
                        'Destino Junta': 'Sim' if lic.get('destino_junta_medica') else 'Não',
                        'Data Cadastro': lic.get('data_cadastro', ''),
                        'Cadastrado por': lic.get('cadastrado_por', '')
                    })
                
                df = pd.DataFrame(dados_exportacao)
                csv = df.to_csv(index=False, sep=';').encode('utf-8')
                st.download_button(
                    label="📥 Baixar CSV",
                    data=csv,
                    file_name=f"licencas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    key="download_csv"
                )
    
    # Buscar licenças
    licencas = db.buscar_licencas(filtros)
    
    if licencas:
        st.markdown(f"### 📋 Resultados: {len(licencas)} licença(s) encontrada(s)")
        
        # Opções de visualização
        view_option = st.radio(
            "Modo de visualização:",
            ["📋 Lista Detalhada", "📊 Tabela", "🎯 Cartões"],
            horizontal=True,
            key="view_option"
        )
        
        if view_option == "📋 Lista Detalhada":
            for lic in licencas:
                with st.container():
                    col1, col2 = st.columns([4, 1])
                    
                    with col1:
                        st.markdown(f"#### 🏥 {lic['numero_protocolo']} - {lic['nome_servidor']}")
                        st.markdown(f"**👤 Servidor:** {lic['nome_servidor']}")
                        if lic.get('matricula'):
                            st.markdown(f"**🔢 Matrícula:** {lic['matricula']}")
                        st.markdown(f"**📅 Data Solicitação:** {lic['data_solicitacao']}")
                        st.markdown(f"**📋 Tipo:** {lic.get('tipo_licenca', 'N/A')}")
                        st.markdown(f"**👨‍💼 Cadastrado por:** {lic.get('cadastrado_por', 'N/A')}")
                        
                        if lic.get('observacoes'):
                            with st.expander("📝 Observações"):
                                st.write(lic['observacoes'])
                    
                    with col2:
                        situacao_class = f"status-{lic['situacao'].lower().replace(' ', '')}"
                        
                        st.markdown(f'<span class="status-badge {situacao_class}">{lic["situacao"]}</span>', 
                                   unsafe_allow_html=True)
                        st.markdown("<br>", unsafe_allow_html=True)
                        
                        if lic.get('destino_junta_medica'):
                            st.markdown(f'<span class="junta-badge junta-sim">Para Junta</span>', 
                                       unsafe_allow_html=True)
                        else:
                            st.markdown(f'<span class="junta-badge junta-nao">Não</span>', 
                                       unsafe_allow_html=True)
                        
                        if st.button("👁️ Detalhes", key=f"view_{lic['id']}", use_container_width=True):
                            st.session_state.selected_licenca = lic['id']
                            st.session_state.view_mode = 'details'
                            st.rerun()
                    
                    st.markdown("---")
        
        elif view_option == "📊 Tabela":
            # Preparar DataFrame
            dados_tabela = []
            for lic in licencas:
                dados_tabela.append({
                    'Protocolo': lic['numero_protocolo'],
                    'Servidor': lic['nome_servidor'],
                    'Matrícula': lic.get('matricula', ''),
                    'Data Solicitação': lic['data_solicitacao'],
                    'Tipo': lic.get('tipo_licenca', ''),
                    'Situação': lic['situacao'],
                    'Para Junta': '✅' if lic.get('destino_junta_medica') else '❌',
                    'Cadastrado por': lic.get('cadastrado_por', '')
                })
            
            df = pd.DataFrame(dados_tabela)
            df = df.reset_index(drop=True)
            df.index += 1
            
            st.dataframe(
                df,
                use_container_width=True,
                height=400
            )
        
        else:  # Modo Cartões
            cols = st.columns(2)
            for idx, lic in enumerate(licencas):
                with cols[idx % 2]:
                    with st.container():
                        st.markdown(f"""
                        <div class='license-card' style='border-left-color: {
                            '#F59E0B' if lic['situacao'] == 'Recebido' else
                            '#10B981' if lic['situacao'] == 'Concluído' else
                            '#3B82F6' if lic['situacao'] == 'Em Análise' else
                            '#6B7280'
                        }'>
                        """, unsafe_allow_html=True)
                        
                        st.markdown(f"**📋 {lic['numero_protocolo']}**")
                        st.markdown(f"👤 **{lic['nome_servidor']}**")
                        if lic.get('matricula'):
                            st.markdown(f"🔢 Matrícula: {lic['matricula']}")
                        st.markdown(f"📅 {lic['data_solicitacao']}")
                        st.markdown(f"📋 *{lic.get('tipo_licenca', 'N/A')}*")
                        st.markdown(f"👨‍💼 Cadastrado por: {lic.get('cadastrado_por', 'N/A')}")
                        
                        col_situacao, col_junta = st.columns(2)
                        with col_situacao:
                            situacao_class = f"status-{lic['situacao'].lower().replace(' ', '')}"
                            st.markdown(f'<span class="status-badge {situacao_class}">{lic["situacao"]}</span>', 
                                       unsafe_allow_html=True)
                        
                        with col_junta:
                            if lic.get('destino_junta_medica'):
                                st.markdown(f'<span class="junta-badge junta-sim">Para Junta</span>', 
                                           unsafe_allow_html=True)
                            else:
                                st.markdown(f'<span class="junta-badge junta-nao">Não</span>', 
                                           unsafe_allow_html=True)
                        
                        if st.button("👁️ Ver Detalhes", key=f"card_{lic['id']}", use_container_width=True):
                            st.session_state.selected_licenca = lic['id']
                            st.session_state.view_mode = 'details'
                            st.rerun()
                        
                        st.markdown("</div>", unsafe_allow_html=True)
    
    else:
        st.info("📭 Nenhuma licença encontrada com os filtros selecionados")
        if st.button("📋 Ver todas as licenças", key="ver_todas"):
            st.session_state.current_filter = {}
            st.rerun()

# PÁGINA: Relatórios CORRIGIDA
def show_reports():
    if not verificar_permissao('visualizar'):
        st.error("⛔ Acesso restrito!")
        return
    
    st.markdown('<div class="main-header">📊 Relatórios e Estatísticas</div>', unsafe_allow_html=True)
    
    # Filtros de período
    col1, col2 = st.columns(2)
    with col1:
        periodo = st.selectbox(
            "Período",
            ["Últimos 7 dias", "Últimos 30 dias", "Últimos 90 dias", "Este ano", "Todo o período", "Personalizado"],
            key="periodo_relatorio"
        )
    
    data_inicio = None
    data_fim = None
    
    if periodo == "Personalizado":
        with col2:
            col2_1, col2_2 = st.columns(2)
            with col2_1:
                data_inicio = st.date_input("Data Início", 
                                          value=date.today() - timedelta(days=30),
                                          key="data_inicio_relatorio")
            with col2_2:
                data_fim = st.date_input("Data Fim", 
                                       value=date.today(),
                                       key="data_fim_relatorio")
    else:
        with col2:
            formato = st.selectbox(
                "Formato de Saída",
                ["Gráficos", "Tabela", "Ambos"],
                key="formato_relatorio"
            )
    
    # Definir período
    if periodo == "Últimos 7 dias":
        data_inicio = (date.today() - timedelta(days=7)).strftime('%Y-%m-%d')
        data_fim = date.today().strftime('%Y-%m-%d')
    elif periodo == "Últimos 30 dias":
        data_inicio = (date.today() - timedelta(days=30)).strftime('%Y-%m-%d')
        data_fim = date.today().strftime('%Y-%m-%d')
    elif periodo == "Últimos 90 dias":
        data_inicio = (date.today() - timedelta(days=90)).strftime('%Y-%m-%d')
        data_fim = date.today().strftime('%Y-%m-%d')
    elif periodo == "Este ano":
        data_inicio = date(date.today().year, 1, 1).strftime('%Y-%m-%d')
        data_fim = date.today().strftime('%Y-%m-%d')
    elif periodo == "Personalizado":
        if data_inicio and data_fim:
            data_inicio = data_inicio.strftime('%Y-%m-%d')
            data_fim = data_fim.strftime('%Y-%m-%d')
        else:
            data_inicio = None
            data_fim = None
    else:  # Todo o período
        data_inicio = None
        data_fim = None
    
    # Obter estatísticas
    try:
        stats = db.get_estatisticas(data_inicio, data_fim)
        
        # Métricas gerais
        st.markdown("### 📈 Métricas Gerais")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total de Licenças", stats['total_licencas'])
        with col2:
            st.metric("Recebidas", stats['por_situacao'].get('Recebido', 0))
        with col3:
            st.metric("Concluídas", stats['por_situacao'].get('Concluído', 0))
        with col4:
            st.metric("Para Junta", stats['junta_stats']['pendentes_envio'])
        
        st.markdown("---")
        
        # Gráficos baseados na seleção
        if formato in ["Gráficos", "Ambos"]:
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 📊 Distribuição por Situação")
                if stats['por_situacao']:
                    fig = px.pie(
                        values=list(stats['por_situacao'].values()),
                        names=list(stats['por_situacao'].keys()),
                        color_discrete_sequence=px.colors.qualitative.Set3,
                        hole=0.4
                    )
                    fig.update_traces(textposition='inside', textinfo='percent+label')
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Sem dados para exibir")
            
            with col2:
                st.markdown("### 📈 Licenças por Tipo")
                if stats['por_tipo']:
                    fig = px.bar(
                        x=list(stats['por_tipo'].keys()),
                        y=list(stats['por_tipo'].values()),
                        color=list(stats['por_tipo'].values()),
                        color_continuous_scale='Viridis'
                    )
                    fig.update_layout(xaxis_title="Tipo de Licença", yaxis_title="Quantidade")
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("Sem dados para exibir")
        
        # Tabela de dados
        if formato in ["Tabela", "Ambos"]:
            st.markdown("### 📋 Dados Detalhados")
            
            # Preparar dados para tabela
            dados_tabela = []
            
            # Por situação
            for situacao, quantidade in stats['por_situacao'].items():
                percentual = (quantidade/stats['total_licencas']*100) if stats['total_licencas'] > 0 else 0
                dados_tabela.append({
                    'Categoria': 'Situação',
                    'Item': situacao,
                    'Quantidade': quantidade,
                    'Percentual': f"{percentual:.1f}%"
                })
            
            # Por tipo
            for tipo, quantidade in stats['por_tipo'].items():
                percentual = (quantidade/stats['total_licencas']*100) if stats['total_licencas'] > 0 else 0
                dados_tabela.append({
                    'Categoria': 'Tipo',
                    'Item': tipo,
                    'Quantidade': quantidade,
                    'Percentual': f"{percentual:.1f}%"
                })
            
            # Documentos mais usados
            if stats.get('documentos_mais_usados'):
                for documento, quantidade in stats['documentos_mais_usados'].items():
                    dados_tabela.append({
                        'Categoria': 'Documento',
                        'Item': documento,
                        'Quantidade': quantidade,
                        'Percentual': f"{(quantidade/stats['total_licencas']*100):.1f}%" if stats['total_licencas'] > 0 else "0%"
                    })
            
            if dados_tabela:
                df_tabela = pd.DataFrame(dados_tabela)
                st.dataframe(df_tabela, use_container_width=True, height=400)
                
                # Botão de exportação
                csv = df_tabela.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Exportar Dados para CSV",
                    data=csv,
                    file_name=f"relatorio_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    key="exportar_relatorio"
                )
        
        # Análise temporal
        if stats.get('ultimos_7_dias'):
            st.markdown("---")
            st.markdown("### 📅 Análise Temporal")
            
            # Gráfico de linha para evolução
            dias = [d[0] for d in stats['ultimos_7_dias']]
            quantidades = [d[1] for d in stats['ultimos_7_dias']]
            
            fig = px.line(
                x=dias,
                y=quantidades,
                title="Licenças Cadastradas (Últimos 7 Dias)",
                markers=True,
                line_shape="spline"
            )
            fig.update_layout(
                xaxis_title="Data",
                yaxis_title="Quantidade de Licenças",
                hovermode="x unified"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Insights
        st.markdown("---")
        st.markdown("### 💡 Insights")
        
        if stats['total_licencas'] > 0:
            taxa_conclusao = (stats['por_situacao'].get('Concluído', 0) / stats['total_licencas']) * 100
            
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"**Taxa de Conclusão:** {taxa_conclusao:.1f}%")
                if taxa_conclusao > 80:
                    st.success("✅ Excelente taxa de conclusão!")
                elif taxa_conclusao > 60:
                    st.warning("⚠️ Taxa de conclusão pode melhorar")
                else:
                    st.error("❌ Baixa taxa de conclusão - atenção necessária")
            
            with col2:
                recebidos = stats['por_situacao'].get('Recebido', 0)
                if recebidos > 0:
                    st.warning(f"**Licenças Recebidas:** {recebidos}")
                    st.info("Processar licenças recebidas pendentes")
                else:
                    st.success("✅ Nenhuma licença recebida pendente!")
            
            # Estatísticas da Junta
            st.markdown("### 🏥 Estatísticas da Junta Médica")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Pendentes para envio", stats['junta_stats']['pendentes_envio'])
            with col2:
                st.metric("Já enviadas", stats['junta_stats']['enviadas'])
            
            # Documentos mais usados
            if stats.get('documentos_mais_usados'):
                st.markdown("### 📎 Documentos Mais Utilizados")
                for documento, quantidade in list(stats['documentos_mais_usados'].items())[:5]:
                    st.markdown(f"- **{documento}:** {quantidade} licenças")
    
    except Exception as e:
        st.error(f"❌ Erro ao gerar relatório: {str(e)}")
        st.info("Tente selecionar um período diferente ou verifique os dados.")

# PÁGINA: Usuários ATUALIZADA (com níveis de acesso)
def show_users():
    # Verificar se é administrador
    if not verificar_permissao('gerenciar_usuarios'):
        st.error("⛔ Acesso restrito! Apenas administradores podem gerenciar usuários.")
        return
    
    st.markdown('<div class="main-header">👥 Gerenciamento de Usuários</div>', unsafe_allow_html=True)
    
    # Lista de usuários
    usuarios = db.listar_usuarios()
    
    if usuarios:
        st.markdown("### 👤 Usuários Cadastrados")
        
        # Converter para DataFrame
        df_usuarios = pd.DataFrame(usuarios)
        
        # Exibir tabela
        st.dataframe(
            df_usuarios[['nome_completo', 'username', 'email', 'nivel_acesso', 'ativo', 'data_criacao']],
            use_container_width=True,
            height=300
        )
    else:
        st.info("📭 Nenhum usuário cadastrado além do administrador.")
    
    st.markdown("---")
    
    # Adicionar novo usuário
    st.markdown("### ➕ Adicionar Novo Usuário")
    
    with st.form("novo_usuario_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            novo_username = st.text_input("Nome de Usuário *", 
                                        placeholder="ex: joao.silva",
                                        help="Nome único para login")
            novo_nome = st.text_input("Nome Completo *", 
                                    placeholder="João da Silva",
                                    help="Nome completo do usuário")
            novo_email = st.text_input("E-mail", 
                                     placeholder="joao@empresa.com",
                                     help="E-mail para contato")
        
        with col2:
            novo_nivel = st.selectbox("Nível de Acesso *", 
                                    db.niveis_acesso,
                                    help="Permissões do usuário no sistema")
            nova_senha = st.text_input("Senha *", 
                                     type="password",
                                     placeholder="Mínimo 6 caracteres",
                                     help="Senha para acesso ao sistema")
            confirmar_senha = st.text_input("Confirmar Senha *", 
                                          type="password",
                                          placeholder="Digite novamente",
                                          help="Confirme a senha")
        
        submit_usuario = st.form_submit_button("➕ Adicionar Usuário", type="primary", use_container_width=True)
        
        if submit_usuario:
            if not all([novo_username, novo_nome, nova_senha, confirmar_senha, novo_nivel]):
                st.error("❌ Preencha todos os campos obrigatórios!")
            elif len(nova_senha) < 6:
                st.error("❌ A senha deve ter pelo menos 6 caracteres!")
            elif nova_senha != confirmar_senha:
                st.error("❌ As senhas não coincidem!")
            else:
                if db.criar_usuario(novo_username, nova_senha, novo_nome, novo_email, novo_nivel):
                    st.success(f"✅ Usuário {novo_username} criado com sucesso!")
                    time.sleep(2)
                    st.rerun()
                else:
                    st.error("❌ Erro ao criar usuário. O nome de usuário já existe.")

# Sidebar ATUALIZADA (mais compacta)
def show_sidebar():
    with st.sidebar:
        # Informações do usuário (mais compacta)
        st.markdown(f"""
        <div class="sidebar-user-info">
            <div style='font-size: 2.5rem; margin-bottom: 5px;'>👤</div>
            <div class="sidebar-user-name">{st.session_state.user['nome_completo']}</div>
            <div class="sidebar-user-role">{st.session_state.user.get('nivel_acesso', 'Usuário').title()}</div>
            <div class="sidebar-user-username">{st.session_state.user['username']}</div>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Menu de navegação
        st.markdown("### 📋 Navegação")
        
        menu_options = [
            ("🏠 Dashboard", "dashboard"),
            ("📊 Relatórios", "reports"),
            ("🔍 Consultar Licenças", "search"),
        ]
        
        # Adicionar opções baseadas no nível de acesso
        if verificar_permissao('cadastrar'):
            menu_options.insert(1, ("🏥 Nova Licença", "nova_licenca"))
            menu_options.append(("📦 Remessas Junta", "junta_remessas"))
        
        if verificar_permissao('gerenciar_usuarios'):
            menu_options.append(("👥 Usuários", "users"))
        
        menu_options.append(("⚙️ Configurações", "settings"))
        
        for option, value in menu_options:
            if st.button(option, key=f"menu_{value}", use_container_width=True):
                st.session_state.view_mode = value
                st.session_state.selected_licenca = None
                st.session_state.selected_remessa = None
                st.session_state.edit_mode = False
                st.rerun()
        
        st.markdown("---")
        
        # Logout
        if st.button("🚪 Sair do Sistema", type="secondary", use_container_width=True):
            logout()

# PÁGINA: Remessas Junta Médica
def show_junta_remessas():
    if not verificar_permissao('cadastrar'):
        st.error("⛔ Acesso restrito! Você não tem permissão para gerenciar remessas.")
        return
    
    st.markdown('<div class="main-header">📦 Remessas para Junta Médica</div>', unsafe_allow_html=True)
    
    # Filtros de período
    col1, col2 = st.columns(2)
    with col1:
        data_inicio = st.date_input("Data Início", 
                                  value=date.today() - timedelta(days=30),
                                  key="data_inicio_remessas")
    with col2:
        data_fim = st.date_input("Data Fim", 
                               value=date.today(),
                               key="data_fim_remessas")
    
    # Buscar remessas
    remessas = db.obter_remessas(
        data_inicio.strftime('%Y-%m-%d'),
        data_fim.strftime('%Y-%m-%d')
    )
    
    if remessas:
        st.markdown(f"### 📦 {len(remessas)} Remessa(s) encontrada(s)")
        
        for remessa in remessas:
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.markdown(f"#### 📋 Remessa #{remessa['id']} - {remessa['data_remessa']}")
                    st.markdown(f"**Quantidade de licenças:** {remessa['quantidade_licencas']}")
                    st.markdown(f"**Gerada por:** {remessa.get('gerado_por', 'N/A')}")
                    st.markdown(f"**Data geração:** {remessa['data_cadastro']}")
                    
                    if remessa['observacoes']:
                        st.markdown(f"**Observações:** {remessa['observacoes']}")
                
                with col2:
                    if remessa['impresso']:
                        st.markdown("🖨️ **Impressa**")
                    else:
                        st.markdown("🖨️ **Não impressa**")
                
                with col3:
                    if st.button("👁️ Ver Detalhes", key=f"view_remessa_{remessa['id']}", use_container_width=True):
                        st.session_state.selected_remessa = remessa['id']
                        st.session_state.view_mode = 'remessa_details'
                        st.rerun()
                    
                    if st.button("🖨️ Imprimir Lista", key=f"print_remessa_{remessa['id']}", use_container_width=True):
                        st.session_state.selected_remessa = remessa['id']
                        st.session_state.view_mode = 'print_remessa'
                        st.rerun()
                
                st.markdown("---")
    else:
        st.info("📭 Nenhuma remessa encontrada no período selecionado")
    
    # Gerar nova remessa
    st.markdown("---")
    st.markdown("### 📤 Gerar Nova Remessa")
    
    col1, col2 = st.columns(2)
    with col1:
        data_remessa = st.date_input("Data da Remessa", 
                                   value=date.today(),
                                   key="data_nova_remessa")
    with col2:
        observacoes = st.text_input("Observações", 
                                  placeholder="Observações sobre esta remessa",
                                  key="obs_nova_remessa")
    
    if st.button("📦 Gerar Remessa", type="primary", use_container_width=True):
        # Verificar se há licenças para envio
        stats = db.get_estatisticas()
        if stats['junta_stats']['pendentes_envio'] > 0:
            remessa_id = db.criar_remessa_junta(
                data_remessa.strftime('%Y-%m-%d'),
                st.session_state.user['id']
            )
            
            if remessa_id:
                st.success(f"✅ Remessa #{remessa_id} gerada com sucesso!")
                st.info(f"Foram incluídas {stats['junta_stats']['pendentes_envio']} licenças na remessa.")
                time.sleep(2)
                st.rerun()
            else:
                st.error("❌ Erro ao gerar remessa!")
        else:
            st.warning("⚠️ Não há licenças pendentes para envio à Junta Médica.")

# PÁGINA: Detalhes da Remessa
def show_remessa_details():
    if not st.session_state.selected_remessa:
        st.error("Nenhuma remessa selecionada")
        st.session_state.view_mode = 'junta_remessas'
        st.rerun()
        return
    
    # Obter licenças da remessa
    licencas = db.obter_licencas_por_remessa(st.session_state.selected_remessa)
    
    if not licencas:
        st.error("Remessa não encontrada ou sem licenças")
        st.session_state.view_mode = 'junta_remessas'
        st.rerun()
        return
    
    st.markdown(f'<div class="main-header">📋 Detalhes da Remessa #{st.session_state.selected_remessa}</div>', unsafe_allow_html=True)
    
    # Botões de ação
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Voltar para Remessas", key="voltar_remessas"):
            st.session_state.view_mode = 'junta_remessas'
            st.rerun()
    with col2:
        if st.button("🖨️ Imprimir Lista", type="primary", key="imprimir_lista"):
            st.session_state.view_mode = 'print_remessa'
            st.rerun()
    
    st.markdown("---")
    
    # Lista de licenças
    st.markdown(f"### 📄 {len(licencas)} Licença(s) na Remessa")
    
    for lic in licencas:
        with st.container():
            col1, col2 = st.columns([4, 1])
            
            with col1:
                st.markdown(f"**{lic['nome_servidor']}**")
                st.markdown(f"Protocolo: `{lic['numero_protocolo']}`")
                if lic.get('matricula'):
                    st.markdown(f"Matrícula: {lic['matricula']}")
                st.markdown(f"Data Solicitação: {lic['data_solicitacao']}")
                st.markdown(f"Tipo: {lic['tipo_licenca']}")
            
            with col2:
                situacao_class = f"status-{lic['situacao'].lower().replace(' ', '')}"
                st.markdown(f'<span class="status-badge {situacao_class}">{lic["situacao"]}</span>', 
                           unsafe_allow_html=True)
                
                if st.button("👁️ Detalhes", key=f"view_lic_{lic['id']}", use_container_width=True):
                    st.session_state.selected_licenca = lic['id']
                    st.session_state.view_mode = 'details'
                    st.rerun()
            
            st.markdown("---")
    
    # Botão para marcar como impressa
    if not db.marcar_remessa_impressa(st.session_state.selected_remessa):
        if st.button("✅ Marcar como Impressa", type="primary", use_container_width=True):
            if db.marcar_remessa_impressa(st.session_state.selected_remessa):
                st.success("✅ Remessa marcada como impressa!")
                time.sleep(1)
                st.rerun()
            else:
                st.error("❌ Erro ao marcar remessa como impressa!")

# PÁGINA: Imprimir Remessa
def show_print_remessa():
    if not st.session_state.selected_remessa:
        st.error("Nenhuma remessa selecionada")
        st.session_state.view_mode = 'junta_remessas'
        st.rerun()
        return
    
    # Obter licenças da remessa
    licencas = db.obter_licencas_por_remessa(st.session_state.selected_remessa)
    
    if not licencas:
        st.error("Remessa não encontrada ou sem licenças")
        st.session_state.view_mode = 'junta_remessas'
        st.rerun()
        return
    
    st.markdown(f'<div class="main-header">🖨️ Impressão da Remessa #{st.session_state.selected_remessa}</div>', unsafe_allow_html=True)
    
    # Botões de ação
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("← Voltar para Detalhes", key="voltar_detalhes"):
            st.session_state.view_mode = 'remessa_details'
            st.rerun()
    with col2:
        if st.button("🏠 Voltar ao Dashboard", key="voltar_dashboard_print"):
            st.session_state.view_mode = 'dashboard'
            st.rerun()
    
    st.markdown("---")
    
    # Formatação para impressão
    st.markdown("""
    <style>
    @media print {
        .no-print { display: none !important; }
        body { font-size: 12pt; }
        .print-header {
            text-align: center;
            margin-bottom: 20px;
            border-bottom: 2px solid #000;
            padding-bottom: 10px;
        }
        .print-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        .print-table th, .print-table td {
            border: 1px solid #000;
            padding: 8px;
            text-align: left;
        }
        .print-table th {
            background-color: #f2f2f2;
        }
        .print-footer {
            margin-top: 30px;
            text-align: center;
            font-size: 10pt;
            color: #666;
        }
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Cabeçalho da impressão
    st.markdown(f"""
    <div class="print-header">
        <h2>REMESSA PARA JUNTA MÉDICA</h2>
        <h3>Número: #{st.session_state.selected_remessa}</h3>
        <p>Data: {date.today().strftime('%d/%m/%Y')}</p>
        <p>Quantidade de licenças: {len(licencas)}</p>
        <p>Gerado por: {st.session_state.user['nome_completo']}</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Tabela de licenças
    dados_tabela = []
    for i, lic in enumerate(licencas, 1):
        dados_tabela.append({
            'Nº': i,
            'Protocolo': lic['numero_protocolo'],
            'Servidor': lic['nome_servidor'],
            'Matrícula': lic.get('matricula', ''),
            'Data Solicitação': lic['data_solicitacao'],
            'Tipo': lic['tipo_licenca'],
            'Situação': lic['situacao']
        })
    
    df = pd.DataFrame(dados_tabela)
    
    # Exibir tabela formatada
    st.markdown("### 📋 Lista de Licenças")
    st.table(df)
    
    # Rodapé
    st.markdown(f"""
    <div class="print-footer">
        <hr>
        <p>Sistema de Controle de Licenças para Tratamento de Saúde</p>
        <p>Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
        <p>Página 1 de 1</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Botões de ação
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🖨️ Imprimir Agora", type="primary", use_container_width=True):
            st.info("Use as opções de impressão do seu navegador (Ctrl+P)")
    
    with col2:
        # Exportar para CSV
        csv = df.to_csv(index=False, sep=';').encode('utf-8')
        st.download_button(
            label="📥 Baixar CSV",
            data=csv,
            file_name=f"remessa_{st.session_state.selected_remessa}_{date.today().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    with col3:
        if st.button("✅ Marcar como Impressa", use_container_width=True):
            if db.marcar_remessa_impressa(st.session_state.selected_remessa):
                st.success("✅ Remessa marcada como impressa!")
                time.sleep(1)
                st.session_state.view_mode = 'remessa_details'
                st.rerun()
            else:
                st.error("❌ Erro ao marcar remessa como impressa!")

# PÁGINA: Detalhes da Licença
def show_license_details():
    if not st.session_state.selected_licenca:
        st.error("Nenhuma licença selecionada")
        st.session_state.view_mode = 'search'
        st.rerun()
        return
    
    licenca = db.buscar_licenca_por_id(st.session_state.selected_licenca)
    
    if not licenca:
        st.error("Licença não encontrada")
        st.session_state.view_mode = 'search'
        st.rerun()
        return
    
    st.markdown('<div class="main-header">🏥 Detalhes da Licença</div>', unsafe_allow_html=True)
    
    # Botões de ação
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        if st.button("← Voltar para Consulta", key="voltar_consulta"):
            st.session_state.view_mode = 'search'
            st.rerun()
    with col2:
        if st.button("🏠 Voltar ao Dashboard", key="voltar_dashboard"):
            st.session_state.view_mode = 'dashboard'
            st.rerun()
    with col3:
        if st.button("✏️ Editar Licença", key="editar_licenca"):
            st.session_state.edit_mode = True
            st.rerun()
    
    st.markdown("---")
    
    # Informações principais
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📋 Informações Básicas")
        st.markdown(f"**Protocolo:** `{licenca['numero_protocolo']}`")
        st.markdown(f"**Servidor:** {licenca['nome_servidor']}")
        if licenca.get('matricula'):
            st.markdown(f"**Matrícula:** {licenca['matricula']}")
        st.markdown(f"**Data da Solicitação:** {licenca['data_solicitacao']}")
        if licenca.get('data_inicio_licenca') or licenca.get('data_fim_licenca'):
            st.markdown(
                f"**Período da Licença:** {licenca.get('data_inicio_licenca', '—')} até {licenca.get('data_fim_licenca', '—')}"
            )
        if licenca.get('periodo_dias'):
            st.markdown(f"**Duração:** {licenca['periodo_dias']} dia(s)")
        st.markdown(f"**Data de Cadastro:** {licenca['data_cadastro']}")
        st.markdown(f"**Cadastrado por:** {licenca.get('cadastrado_por', 'N/A')}")
    
    with col2:
        st.markdown("### ⚙️ Status e Classificação")
        
        # Situação atual
        situacao_atual = licenca['situacao']
        situacao_class = f"status-{situacao_atual.lower().replace(' ', '')}"
        st.markdown(f'<span class="status-badge {situacao_class}">{situacao_atual}</span>', 
                   unsafe_allow_html=True)
        
        # Alterar situação
        nova_situacao = st.selectbox(
            "Alterar Situação:",
            db.situacoes,
            index=db.situacoes.index(situacao_atual) if situacao_atual in db.situacoes else 0,
            key="alterar_situacao"
        )
        
        if nova_situacao != situacao_atual:
            if st.button("🔄 Atualizar Situação", type="primary", key="atualizar_situacao"):
                if db.atualizar_licenca(
                    licenca['id'],
                    {'situacao': nova_situacao},
                    st.session_state.user['id']
                ):
                    st.success("✅ Situação atualizada com sucesso!")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.error("❌ Erro ao atualizar situação!")
        
        st.markdown(f"**Tipo de Licença:** {licenca.get('tipo_licenca', 'N/A')}")
        
        # Destino Junta Médica
        st.markdown("**Destino Junta Médica:**")
        if licenca.get('destino_junta_medica'):
            st.markdown(f'<span class="junta-badge junta-sim">SIM</span>', unsafe_allow_html=True)
            if not licenca.get('data_envio_junta'):
                if st.button("📤 Marcar para Junta Médica", key="marcar_junta"):
                    if db.marcar_para_junta_medica(licenca['id'], st.session_state.user['id']):
                        st.success("✅ Licença marcada para Junta Médica!")
                        time.sleep(1)
                        st.rerun()
            else:
                st.markdown(f"**Data Envio Junta:** {licenca.get('data_envio_junta', 'N/A')}")
        else:
            st.markdown(f'<span class="junta-badge junta-nao">NÃO</span>', unsafe_allow_html=True)
            if st.button("📤 Marcar para Junta Médica", key="marcar_junta"):
                if db.marcar_para_junta_medica(licenca['id'], st.session_state.user['id']):
                    st.success("✅ Licença marcada para Junta Médica!")
                    time.sleep(1)
                    st.rerun()
    
    # Documentos anexados
    if licenca.get('documentos'):
        st.markdown("### 📎 Documentos Anexados")
        
        for doc in licenca['documentos']:
            with st.container():
                st.markdown(f"**{doc['documento']}**")
                if doc.get('quantidade', 1) > 1:
                    st.markdown(f"**Quantidade:** {doc['quantidade']}")
                if doc.get('observacoes'):
                    st.markdown(f"📝 **Observações:** {doc['observacoes']}")
                st.markdown("---")
    else:
        st.markdown("### 📎 Documentos Anexados")
        st.info("Nenhum documento anexado")
    
    # Observações
    if licenca.get('observacoes'):
        st.markdown("### 📝 Observações Gerais")
        st.info(licenca['observacoes'])
    
    # Histórico
    if licenca.get('historico'):
        st.markdown("### 📜 Histórico de Alterações")
        
        for hist in licenca['historico']:
            with st.container():
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"**{hist['acao']}**")
                    st.markdown(f"{hist['descricao']}")
                
                with col2:
                    st.markdown(f"*{hist['usuario']}*")
                    st.markdown(f"`{hist['data_hora']}`")
                
                st.markdown("---")
    
    # Ações rápidas
    st.markdown("### ⚡ Ações Rápidas")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📧 Gerar Comunicado", key="gerar_comunicado", use_container_width=True):
            st.info("Funcionalidade em desenvolvimento!")
    
    with col2:
        if st.button("🖨️ Imprimir Ficha", key="imprimir_ficha", use_container_width=True):
            st.info("Funcionalidade em desenvolvimento!")
    
    with col3:
        if st.button("📁 Arquivar", key="arquivar", use_container_width=True):
            if db.atualizar_licenca(
                licenca['id'],
                {'situacao': 'Arquivado'},
                st.session_state.user['id']
            ):
                st.success("✅ Licença arquivada!")
                time.sleep(1)
                st.rerun()

# PÁGINA: Configurações
def show_settings():
    st.markdown('<div class="main-header">⚙️ Configurações</div>', unsafe_allow_html=True)

    st.markdown("### 👤 Minha Conta")
    user = st.session_state.user
    st.info(
        f"**Nome:** {user.get('nome_completo', '')}\n\n"
        f"**Usuário:** {user.get('username', '')}\n\n"
        f"**E-mail:** {user.get('email', '') or '—'}\n\n"
        f"**Nível de acesso:** {user.get('nivel_acesso', '').title()}"
    )

    st.markdown("---")
    st.markdown("### 🔐 Alterar Senha")

    with st.form("alterar_senha_form", clear_on_submit=True):
        senha_atual = st.text_input("Senha atual", type="password")
        nova_senha = st.text_input("Nova senha", type="password", help="Mínimo 6 caracteres")
        confirmar = st.text_input("Confirmar nova senha", type="password")

        submit = st.form_submit_button("Salvar", type="primary", use_container_width=True)

        if submit:
            if not senha_atual or not nova_senha or not confirmar:
                st.error("❌ Preencha todos os campos.")
                return
            if len(nova_senha) < 6:
                st.error("❌ A nova senha deve ter pelo menos 6 caracteres.")
                return
            if nova_senha != confirmar:
                st.error("❌ As senhas não coincidem.")
                return

            ok = db.atualizar_senha(user["id"], senha_atual, nova_senha)
            if ok:
                st.success("✅ Senha atualizada com sucesso!")
                time.sleep(1)
                st.rerun()
            else:
                st.error("❌ Senha atual incorreta ou erro ao atualizar.")

    st.markdown("---")
    st.markdown("### 🧩 Gerenciar Cadastros (Tipos e Documentos)")

    if not verificar_permissao("cadastrar"):
        st.info("Você não tem permissão para gerenciar cadastros.")
        return

    tab_docs, tab_tipos = st.tabs(["📎 Documentos", "📋 Tipos de Licença"])

    with tab_docs:
        st.markdown("#### 📎 Documentos")
        documentos = db.listar_documentos(incluir_inativos=True)

        if documentos:
            st.dataframe(
                pd.DataFrame(documentos),
                use_container_width=True,
                height=260
            )

            opcoes = {
                f"{d['descricao']} {'(INATIVO)' if not d['ativo'] else ''}": d
                for d in documentos
            }
            selecionado_label = st.selectbox(
                "Selecionar documento para editar/ativar/desativar",
                list(opcoes.keys()),
                key="doc_sel_edit"
            )
            doc_sel = opcoes[selecionado_label]

            col1, col2 = st.columns([3, 1])
            with col1:
                nova_desc = st.text_input(
                    "Nova descrição",
                    value=doc_sel["descricao"],
                    key="doc_nova_desc"
                )
            with col2:
                st.markdown("**Status**")
                st.write("✅ Ativo" if doc_sel["ativo"] else "⛔ Inativo")

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("💾 Salvar alteração", type="primary", use_container_width=True, key="doc_save"):
                    if not nova_desc.strip():
                        st.error("Informe uma descrição válida.")
                    else:
                        ok = db.atualizar_documento(doc_sel["id"], nova_desc)
                        if ok:
                            st.success("✅ Documento atualizado!")
                            time.sleep(0.8)
                            st.rerun()
                        else:
                            st.error("❌ Não foi possível atualizar (talvez já exista um documento com esse nome).")
            with c2:
                if st.button("➕ Novo documento", use_container_width=True, key="doc_add_btn"):
                    st.session_state["doc_add_mode"] = True

            with c3:
                toggle_label = "🚫 Desativar" if doc_sel["ativo"] else "✅ Ativar"
                if st.button(toggle_label, use_container_width=True, key="doc_toggle"):
                    ok = db.set_documento_ativo(doc_sel["id"], not doc_sel["ativo"])
                    if ok:
                        st.success("✅ Status atualizado!")
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error("❌ Erro ao atualizar status.")

        else:
            st.info("Nenhum documento cadastrado.")

        # Cadastro rápido
        if st.session_state.get("doc_add_mode"):
            with st.form("doc_add_form", clear_on_submit=True):
                desc_novo = st.text_input("Descrição do novo documento", placeholder="Ex: Ultrassonografia")
                add = st.form_submit_button("Adicionar", type="primary", use_container_width=True)
                if add:
                    if not desc_novo.strip():
                        st.error("Informe uma descrição.")
                    else:
                        ok = db.adicionar_documento(desc_novo.strip())
                        if ok:
                            st.success("✅ Documento adicionado!")
                            st.session_state["doc_add_mode"] = False
                            time.sleep(0.8)
                            st.rerun()
                        else:
                            st.error("❌ Já existe um documento com essa descrição.")

            if st.button("Fechar", use_container_width=True, key="doc_add_close"):
                st.session_state["doc_add_mode"] = False
                st.rerun()

    with tab_tipos:
        st.markdown("#### 📋 Tipos de Licença")
        tipos = db.listar_tipos_licenca(incluir_inativos=True)

        if tipos:
            st.dataframe(
                pd.DataFrame(tipos),
                use_container_width=True,
                height=260
            )

            opcoes = {
                f"{t['descricao']} {'(INATIVO)' if not t['ativo'] else ''}": t
                for t in tipos
            }
            selecionado_label = st.selectbox(
                "Selecionar tipo para editar/ativar/desativar",
                list(opcoes.keys()),
                key="tipo_sel_edit"
            )
            tipo_sel = opcoes[selecionado_label]

            col1, col2 = st.columns([3, 1])
            with col1:
                nova_desc = st.text_input(
                    "Nova descrição",
                    value=tipo_sel["descricao"],
                    key="tipo_nova_desc"
                )
            with col2:
                st.markdown("**Status**")
                st.write("✅ Ativo" if tipo_sel["ativo"] else "⛔ Inativo")

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("💾 Salvar alteração", type="primary", use_container_width=True, key="tipo_save"):
                    if not nova_desc.strip():
                        st.error("Informe uma descrição válida.")
                    else:
                        ok = db.atualizar_tipo_licenca(tipo_sel["id"], nova_desc)
                        if ok:
                            st.success("✅ Tipo atualizado!")
                            time.sleep(0.8)
                            st.rerun()
                        else:
                            st.error("❌ Não foi possível atualizar (talvez já exista um tipo com esse nome).")
            with c2:
                if st.button("➕ Novo tipo", use_container_width=True, key="tipo_add_btn"):
                    st.session_state["tipo_add_mode"] = True
            with c3:
                toggle_label = "🚫 Desativar" if tipo_sel["ativo"] else "✅ Ativar"
                if st.button(toggle_label, use_container_width=True, key="tipo_toggle"):
                    ok = db.set_tipo_licenca_ativo(tipo_sel["id"], not tipo_sel["ativo"])
                    if ok:
                        st.success("✅ Status atualizado!")
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error("❌ Erro ao atualizar status.")

        else:
            st.info("Nenhum tipo cadastrado.")

        # Cadastro rápido
        if st.session_state.get("tipo_add_mode"):
            with st.form("tipo_add_form", clear_on_submit=True):
                desc_novo = st.text_input("Descrição do novo tipo", placeholder="Ex: Licença para Procedimento Cirúrgico")
                add = st.form_submit_button("Adicionar", type="primary", use_container_width=True)
                if add:
                    if not desc_novo.strip():
                        st.error("Informe uma descrição.")
                    else:
                        ok = db.adicionar_tipo_licenca(desc_novo.strip())
                        if ok:
                            st.success("✅ Tipo adicionado!")
                            st.session_state["tipo_add_mode"] = False
                            time.sleep(0.8)
                            st.rerun()
                        else:
                            st.error("❌ Já existe um tipo com essa descrição.")

            if st.button("Fechar", use_container_width=True, key="tipo_add_close"):
                st.session_state["tipo_add_mode"] = False
                st.rerun()

# Página principal
def main_page():
    # Renderizar sidebar
    show_sidebar()
    
    # Renderizar conteúdo principal
    if st.session_state.view_mode == 'dashboard':
        show_dashboard()
    elif st.session_state.view_mode == 'nova_licenca':
        show_new_license()
    elif st.session_state.view_mode == 'search':
        show_search_licenses()
    elif st.session_state.view_mode == 'details':
        show_license_details()
    elif st.session_state.view_mode == 'junta_remessas':
        show_junta_remessas()
    elif st.session_state.view_mode == 'remessa_details':
        show_remessa_details()
    elif st.session_state.view_mode == 'print_remessa':
        show_print_remessa()
    elif st.session_state.view_mode == 'reports':
        show_reports()
    elif st.session_state.view_mode == 'users':
        show_users()
    elif st.session_state.view_mode == 'settings':
        show_settings()

# Executar aplicação
def main():
    init_session()
    
    if not st.session_state.authenticated:
        login()
    else:
        main_page()

if __name__ == "__main__":
    main()