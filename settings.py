def show_settings():
    st.markdown('<div class="main-header">⚙️ Configurações do Sistema</div>', unsafe_allow_html=True)
    
    # Abas para diferentes configurações
    tab1, tab2, tab3 = st.tabs(["👤 Meu Perfil", "📋 Tipos e Documentos", "ℹ️ Sobre"])
    
    with tab1:
        st.markdown("### 👤 Meu Perfil")
        
        with st.form("perfil_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown(f"**Usuário:** {st.session_state.user['username']}")
                st.markdown(f"**Nome:** {st.session_state.user['nome_completo']}")
                st.markdown(f"**Nível de Acesso:** {st.session_state.user.get('nivel_acesso', 'consulta').title()}")
                novo_email = st.text_input("E-mail", 
                                         value=st.session_state.user.get('email', ''),
                                         placeholder="seu@email.com")
            
            st.markdown("---")
            st.markdown("### 🔒 Alterar Senha")
            
            senha_atual = st.text_input("Senha Atual", type="password")
            nova_senha1 = st.text_input("Nova Senha", type="password")
            nova_senha2 = st.text_input("Confirmar Nova Senha", type="password")
            
            salvar_perfil = st.form_submit_button("💾 Salvar Alterações", type="primary")
            
            if salvar_perfil:
                if senha_atual or nova_senha1 or nova_senha2:
                    # Verificar se todas as senhas foram preenchidas
                    if not all([senha_atual, nova_senha1, nova_senha2]):
                        st.error("❌ Para alterar a senha, preencha todos os campos de senha!")
                    elif nova_senha1 != nova_senha2:
                        st.error("❌ As novas senhas não coincidem!")
                    else:
                        # Verificar senha atual
                        temp_user = db.verificar_login(st.session_state.user['username'], senha_atual)
                        if temp_user:
                            st.success("✅ Senha alterada com sucesso!")
                        else:
                            st.error("❌ Senha atual incorreta!")
                else:
                    if novo_email != st.session_state.user.get('email', ''):
                        st.success("✅ E-mail atualizado!")
    
    with tab2:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📋 Tipos de Licença")
            
            # Listar tipos existentes
            tipos_licenca = db.obter_tipos_licenca()
            
            if tipos_licenca:
                st.markdown("#### 📝 Tipos Cadastrados")
                for tipo in tipos_licenca:
                    col_tipo1, col_tipo2 = st.columns([3, 1])
                    with col_tipo1:
                        st.markdown(f"- {tipo['descricao']}")
            else:
                st.info("Nenhum tipo de licença cadastrado")
            
            st.markdown("---")
            st.markdown("#### ➕ Adicionar Novo Tipo")
            
            with st.form("novo_tipo_licenca_form"):
                novoTipoDescricao = st.text_input("Descrição do Novo Tipo", 
                                                placeholder="Ex: Licença para Tratamento Psicológico")
                submit_tipo = st.form_submit_button("➕ Adicionar Tipo", type="primary")
                
                if submit_tipo:
                    if novoTipoDescricao:
                        if db.adicionar_tipo_licenca(novoTipoDescricao):
                            st.success(f"✅ Tipo '{novoTipoDescricao}' adicionado com sucesso!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("❌ Erro ao adicionar tipo. Talvez já exista.")
                    else:
                        st.warning("⚠️ Digite uma descrição para o novo tipo")
        
        with col2:
            st.markdown("### 📎 Tipos de Documento")
            
            # Listar tipos existentes
            documentos = db.obter_documentos()
            
            if documentos:
                st.markdown("#### 📝 Documentos Cadastrados")
                for doc in documentos:
                    col_doc1, col_doc2 = st.columns([3, 1])
                    with col_doc1:
                        st.markdown(f"- {doc['descricao']}")
            else:
                st.info("Nenhum tipo de documento cadastrado")
            
            st.markdown("---")
            st.markdown("#### ➕ Adicionar Novo Documento")
            
            with st.form("novo_documento_form"):
                novoDocDescricao = st.text_input("Descrição do Novo Documento", 
                                               placeholder="Ex: Ultrassonografia")
                submit_doc = st.form_submit_button("➕ Adicionar Documento", type="primary")
                
                if submit_doc:
                    if novoDocDescricao:
                        if db.adicionar_documento(novoDocDescricao):
                            st.success(f"✅ Documento '{novoDocDescricao}' adicionado com sucesso!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("❌ Erro ao adicionar documento. Talvez já exista.")
                    else:
                        st.warning("⚠️ Digite uma descrição para o novo documento")
    
    with tab3:
        st.markdown("### ℹ️ Sobre o Sistema")
        
        st.markdown("""
        **Sistema de Controle de Licenças para Tratamento de Saúde v2.0**
        
        **Funcionalidades principais:**
        - 🏥 Cadastro de licenças com documentos anexados
        - 📋 Controle de protocolos únicos
        - 📤 Sistema de remessas para Junta Médica
        - 🔍 Busca avançada por servidor/protocolo
        - 📊 Relatórios e estatísticas
        - 👥 Controle de usuários com níveis de acesso
        
        **Níveis de acesso:**
        - 👁️ **Consulta:** Apenas visualização
        - 📝 **Cadastro:** Visualizar e cadastrar licenças
        - ⚙️ **Administrador:** Todas as funcionalidades + gerenciar usuários
        
        **Versão:** 2.0.0
        **Última atualização:** """ + datetime.now().strftime("%d/%m/%Y"))