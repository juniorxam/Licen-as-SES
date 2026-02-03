import sqlite3
import hashlib
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd

class Database:
    def __init__(self, db_name='controle_licencas.db'):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        # Melhorias p/ multiusuário (até ~5 pessoas) no SQLite:
        # - WAL permite leituras concorrentes durante escrita
        # - busy_timeout reduz erros de "database is locked"
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.conn.execute("PRAGMA journal_mode = WAL;")
        self.conn.execute("PRAGMA synchronous = NORMAL;")
        self.conn.execute("PRAGMA busy_timeout = 5000;")  # ms
        self.cursor = self.conn.cursor()
        self.create_tables()
        
    def create_tables(self):
        # Tabela de usuários com níveis de acesso
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nome_completo TEXT NOT NULL,
                email TEXT,
                nivel_acesso TEXT NOT NULL DEFAULT 'consulta',
                ativo INTEGER DEFAULT 1,
                data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de tipos de licença (dinâmica)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS tipos_licenca (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT UNIQUE NOT NULL,
                ativo INTEGER DEFAULT 1,
                data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de documentos (dinâmica - laudo, exame, etc)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS documentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT UNIQUE NOT NULL,
                ativo INTEGER DEFAULT 1,
                data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabela de licenças
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS licencas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                numero_protocolo TEXT UNIQUE NOT NULL,
                nome_servidor TEXT NOT NULL,
                matricula TEXT,
                data_solicitacao DATE NOT NULL,
                data_inicio_licenca DATE,
                data_fim_licenca DATE,
                periodo_dias INTEGER,
                data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                tipo_licenca_id INTEGER NOT NULL,
                usuario_cadastrou INTEGER NOT NULL,
                destino_junta_medica INTEGER DEFAULT 0,
                data_envio_junta DATE,
                situacao TEXT DEFAULT 'Recebido',
                observacoes TEXT,
                FOREIGN KEY (tipo_licenca_id) REFERENCES tipos_licenca (id),
                FOREIGN KEY (usuario_cadastrou) REFERENCES usuarios (id)
            )
        ''')
        
        # Tabela de documentos anexados à licença
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS licenca_documentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                licenca_id INTEGER NOT NULL,
                documento_id INTEGER NOT NULL,
                quantidade INTEGER DEFAULT 1,
                observacoes TEXT,
                data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (licenca_id) REFERENCES licencas (id),
                FOREIGN KEY (documento_id) REFERENCES documentos (id),
                UNIQUE(licenca_id, documento_id)
            )
        ''')
        
        # Tabela de histórico
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS historico_licencas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                licenca_id INTEGER,
                acao TEXT NOT NULL,
                usuario_id INTEGER,
                descricao TEXT,
                data_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (licenca_id) REFERENCES licencas (id),
                FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
            )
        ''')
        
        # Tabela de remessas para junta médica
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS remessas_junta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_remessa DATE NOT NULL,
                quantidade_licencas INTEGER NOT NULL,
                usuario_gerou INTEGER NOT NULL,
                impresso INTEGER DEFAULT 0,
                observacoes TEXT,
                data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (usuario_gerou) REFERENCES usuarios (id)
            )
        ''')
        
        # Tabela de relação remessa x licença
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS remessa_licencas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                remessa_id INTEGER NOT NULL,
                licenca_id INTEGER NOT NULL,
                data_inclusao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (remessa_id) REFERENCES remessas_junta (id),
                FOREIGN KEY (licenca_id) REFERENCES licencas (id),
                UNIQUE(remessa_id, licenca_id)
            )
        ''')
        
        
        # Migração leve: adicionar colunas novas em bases já existentes (sem perder dados)
        self.cursor.execute("PRAGMA table_info(licencas)")
        cols = {row[1] for row in self.cursor.fetchall()}
        alter_map = {
            "data_inicio_licenca": "DATE",
            "data_fim_licenca": "DATE",
            "periodo_dias": "INTEGER",
        }
        for col, col_type in alter_map.items():
            if col not in cols:
                self.cursor.execute(f"ALTER TABLE licencas ADD COLUMN {col} {col_type}")
# Inserir tipos de licença padrão
        tipos_licenca_padrao = [
            'Tratamento da Própria Saúde',
            'Tratamento de Pessoa da Família',
            'Licença Maternidade',
            'Licença Paternidade',
            'Licença para Acompanhamento de Cônjuge',
            'Licença para Tratamento de Saúde no Exterior',
            'Licença por Acidente de Trabalho',
            'Licença para Doação de Órgãos'
        ]
        
        for tipo in tipos_licenca_padrao:
            try:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO tipos_licenca (descricao) VALUES (?)",
                    (tipo,)
                )
            except:
                pass
        
        # Inserir documentos padrão
        documentos_padrao = [
            'Laudo Médico',
            'Exame Laboratorial',
            'Raio-X',
            'Ressonância Magnética',
            'Tomografia Computadorizada',
            'Atestado Médico',
            'Receituário',
            'Relatório Médico',
            'Declaração de Comparecimento',
            'Solicitação Médica',
            'Outros'
        ]
        
        for doc in documentos_padrao:
            try:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO documentos (descricao) VALUES (?)",
                    (doc,)
                )
            except:
                pass
        
        # Situações possíveis
        self.situacoes = [
            'Recebido',
            'Em Análise',
            'Documentação Incompleta',
            'Pronto para Envio à Junta',
            'Encaminhado à Junta Médica',
            'Devolvido pela Junta',
            'Concluído',
            'Arquivado',
            'Cancelado'
        ]
        
        # Níveis de acesso
        self.niveis_acesso = ['consulta', 'cadastro', 'administrador']
        
        # Criar usuário admin padrão se não existir
        self.cursor.execute("SELECT COUNT(*) FROM usuarios WHERE username = 'admin'")
        if self.cursor.fetchone()[0] == 0:
            hashed_pw = hashlib.sha256('admin123'.encode()).hexdigest()
            self.cursor.execute(
                """INSERT INTO usuarios 
                (username, password, nome_completo, email, nivel_acesso) 
                VALUES (?, ?, ?, ?, ?)""",
                ('admin', hashed_pw, 'Administrador do Sistema', 'admin@sistema.com', 'administrador')
            )
        
        self.conn.commit()
    
    def criar_usuario(self, username: str, password: str, nome_completo: str, 
                     email: str = '', nivel_acesso: str = 'consulta') -> bool:
        try:
            hashed_pw = hashlib.sha256(password.encode()).hexdigest()
            self.cursor.execute(
                """INSERT INTO usuarios 
                (username, password, nome_completo, email, nivel_acesso) 
                VALUES (?, ?, ?, ?, ?)""",
                (username, hashed_pw, nome_completo, email, nivel_acesso)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def verificar_login(self, username: str, password: str) -> Optional[Dict]:
        hashed_pw = hashlib.sha256(password.encode()).hexdigest()
        self.cursor.execute(
            """SELECT id, username, nome_completo, email, nivel_acesso 
            FROM usuarios 
            WHERE username = ? AND password = ? AND ativo = 1""",
            (username, hashed_pw)
        )
        user = self.cursor.fetchone()
        if user:
            return {
                'id': user[0],
                'username': user[1],
                'nome_completo': user[2],
                'email': user[3],
                'nivel_acesso': user[4]
            }
        return None
    
    def obter_tipos_licenca(self) -> List[Dict]:
        self.cursor.execute("SELECT id, descricao FROM tipos_licenca WHERE ativo = 1 ORDER BY descricao")
        return [{'id': row[0], 'descricao': row[1]} for row in self.cursor.fetchall()]
    
    def obter_documentos(self) -> List[Dict]:
        self.cursor.execute("SELECT id, descricao FROM documentos WHERE ativo = 1 ORDER BY descricao")
        return [{'id': row[0], 'descricao': row[1]} for row in self.cursor.fetchall()]
    
    def adicionar_tipo_licenca(self, descricao: str) -> bool:
        try:
            self.cursor.execute(
                "INSERT INTO tipos_licenca (descricao) VALUES (?)",
                (descricao,)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def adicionar_documento(self, descricao: str) -> bool:
        try:
            self.cursor.execute(
                "INSERT INTO documentos (descricao) VALUES (?)",
                (descricao,)
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def inserir_licenca(self, licenca: Dict) -> Optional[int]:
        try:
            self.cursor.execute('''
                INSERT INTO licencas 
                (numero_protocolo, nome_servidor, matricula, data_solicitacao, data_inicio_licenca, data_fim_licenca, periodo_dias,
                 tipo_licenca_id, usuario_cadastrou, situacao, observacoes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                licenca['numero_protocolo'],
                licenca['nome_servidor'],
                licenca.get('matricula', ''),
                licenca['data_solicitacao'],
                licenca.get('data_inicio_licenca'),
                licenca.get('data_fim_licenca'),
                licenca.get('periodo_dias'),
                licenca['tipo_licenca_id'],
                licenca['usuario_cadastrou'],
                licenca.get('situacao', 'Recebido'),
                licenca.get('observacoes', '')
            ))
            
            licenca_id = self.cursor.lastrowid
            
            # Registrar no histórico
            self.cursor.execute(
                """INSERT INTO historico_licencas 
                (licenca_id, acao, usuario_id, descricao)
                VALUES (?, ?, ?, ?)""",
                (licenca_id, 'CADASTRO', licenca['usuario_cadastrou'], 
                 f'Licença {licenca["numero_protocolo"]} cadastrada para {licenca["nome_servidor"]}')
            )
            
            # Inserir documentos anexados
            for doc in licenca.get('documentos', []):
                self.cursor.execute(
                    """INSERT INTO licenca_documentos 
                    (licenca_id, documento_id, quantidade, observacoes)
                    VALUES (?, ?, ?, ?)""",
                    (licenca_id, doc['documento_id'], 
                     doc.get('quantidade', 1), doc.get('observacoes', ''))
                )
            
            self.conn.commit()
            return licenca_id
        except sqlite3.Error as e:
            print(f"Erro ao inserir licença: {e}")
            return None
    
    def buscar_licencas(self, filtros: Dict = None) -> List[Dict]:
        query = '''
            SELECT l.*, tl.descricao as tipo_licenca, u.nome_completo as cadastrado_por
            FROM licencas l
            LEFT JOIN tipos_licenca tl ON l.tipo_licenca_id = tl.id
            LEFT JOIN usuarios u ON l.usuario_cadastrou = u.id
            WHERE 1=1
        '''
        params = []
        
        if filtros:
            if 'nome_servidor' in filtros and filtros['nome_servidor']:
                query += " AND l.nome_servidor LIKE ?"
                params.append(f"%{filtros['nome_servidor']}%")
            
            if 'matricula' in filtros and filtros['matricula']:
                query += " AND l.matricula LIKE ?"
                params.append(f"%{filtros['matricula']}%")
            
            if 'numero_protocolo' in filtros and filtros['numero_protocolo']:
                query += " AND l.numero_protocolo LIKE ?"
                params.append(f"%{filtros['numero_protocolo']}%")
            
            if 'tipo_licenca_id' in filtros and filtros['tipo_licenca_id']:
                query += " AND l.tipo_licenca_id = ?"
                params.append(filtros['tipo_licenca_id'])
            
            if 'situacao' in filtros and filtros['situacao']:
                query += " AND l.situacao = ?"
                params.append(filtros['situacao'])
            
            if 'destino_junta_medica' in filtros and filtros['destino_junta_medica'] is not None:
                query += " AND l.destino_junta_medica = ?"
                params.append(1 if filtros['destino_junta_medica'] else 0)
            
            if 'data_inicio' in filtros and filtros['data_inicio']:
                query += " AND l.data_solicitacao >= ?"
                params.append(filtros['data_inicio'])
            
            if 'data_fim' in filtros and filtros['data_fim']:
                query += " AND l.data_solicitacao <= ?"
                params.append(filtros['data_fim'])
            
            if 'data_envio_inicio' in filtros and filtros['data_envio_inicio']:
                query += " AND l.data_envio_junta >= ?"
                params.append(filtros['data_envio_inicio'])
            
            if 'data_envio_fim' in filtros and filtros['data_envio_fim']:
                query += " AND l.data_envio_junta <= ?"
                params.append(filtros['data_envio_fim'])
        
        query += " ORDER BY l.data_solicitacao DESC, l.data_cadastro DESC"
        
        self.cursor.execute(query, params)
        colunas = [desc[0] for desc in self.cursor.description]
        
        licencas = []
        for row in self.cursor.fetchall():
            licenca = dict(zip(colunas, row))
            
            # Formatar datas
            if licenca.get('data_solicitacao'):
                licenca['data_solicitacao'] = datetime.strptime(licenca['data_solicitacao'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_inicio_licenca'):
                licenca['data_inicio_licenca'] = datetime.strptime(licenca['data_inicio_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_fim_licenca'):
                licenca['data_fim_licenca'] = datetime.strptime(licenca['data_fim_licenca'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_cadastro'):
                licenca['data_cadastro'] = datetime.strptime(licenca['data_cadastro'], '%Y-%m-%d %H:%M:%S').strftime('%d/%m/%Y %H:%M')
            if licenca.get('data_envio_junta'):
                licenca['data_envio_junta'] = datetime.strptime(licenca['data_envio_junta'], '%Y-%m-%d').strftime('%d/%m/%Y')
            
            licencas.append(licenca)
        
        return licencas
    
    def buscar_licenca_por_id(self, licenca_id: int) -> Optional[Dict]:
        self.cursor.execute('''
            SELECT l.*, tl.descricao as tipo_licenca, u.nome_completo as cadastrado_por
            FROM licencas l
            LEFT JOIN tipos_licenca tl ON l.tipo_licenca_id = tl.id
            LEFT JOIN usuarios u ON l.usuario_cadastrou = u.id
            WHERE l.id = ?
        ''', (licenca_id,))
        
        row = self.cursor.fetchone()
        if row:
            colunas = [desc[0] for desc in self.cursor.description]
            licenca = dict(zip(colunas, row))
            
            # Formatar datas
            if licenca.get('data_solicitacao'):
                licenca['data_solicitacao'] = datetime.strptime(licenca['data_solicitacao'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_cadastro'):
                licenca['data_cadastro'] = datetime.strptime(licenca['data_cadastro'], '%Y-%m-%d %H:%M:%S').strftime('%d/%m/%Y %H:%M')
            if licenca.get('data_envio_junta'):
                licenca['data_envio_junta'] = datetime.strptime(licenca['data_envio_junta'], '%Y-%m-%d').strftime('%d/%m/%Y')
            
            # Buscar documentos anexados
            self.cursor.execute('''
                SELECT ld.*, d.descricao as documento
                FROM licenca_documentos ld
                LEFT JOIN documentos d ON ld.documento_id = d.id
                WHERE ld.licenca_id = ?
                ORDER BY d.descricao
            ''', (licenca_id,))
            
            documentos = []
            for doc in self.cursor.fetchall():
                documentos.append({
                    'id': doc[0],
                    'documento_id': doc[2],
                    'documento': doc[7],
                    'quantidade': doc[3],
                    'observacoes': doc[4],
                    'data_cadastro': doc[5]
                })
            
            licenca['documentos'] = documentos
            
            # Buscar histórico
            self.cursor.execute('''
                SELECT h.*, u.nome_completo
                FROM historico_licencas h
                LEFT JOIN usuarios u ON h.usuario_id = u.id
                WHERE h.licenca_id = ?
                ORDER BY h.data_hora DESC
            ''', (licenca_id,))
            
            historico = []
            for hist in self.cursor.fetchall():
                historico.append({
                    'acao': hist[2],
                    'usuario': hist[7],
                    'descricao': hist[4],
                    'data_hora': datetime.strptime(hist[5], '%Y-%m-%d %H:%M:%S').strftime('%d/%m/%Y %H:%M')
                })
            
            licenca['historico'] = historico
            return licenca
        return None
    
    def buscar_licenca_por_protocolo(self, protocolo: str) -> Optional[Dict]:
        self.cursor.execute('''
            SELECT l.*, tl.descricao as tipo_licenca, u.nome_completo as cadastrado_por
            FROM licencas l
            LEFT JOIN tipos_licenca tl ON l.tipo_licenca_id = tl.id
            LEFT JOIN usuarios u ON l.usuario_cadastrou = u.id
            WHERE l.numero_protocolo = ?
        ''', (protocolo,))
        
        row = self.cursor.fetchone()
        if row:
            colunas = [desc[0] for desc in self.cursor.description]
            licenca = dict(zip(colunas, row))
            licenca_id = licenca['id']
            
            # Formatar datas
            if licenca.get('data_solicitacao'):
                licenca['data_solicitacao'] = datetime.strptime(licenca['data_solicitacao'], '%Y-%m-%d').strftime('%d/%m/%Y')
            if licenca.get('data_cadastro'):
                licenca['data_cadastro'] = datetime.strptime(licenca['data_cadastro'], '%Y-%m-%d %H:%M:%S').strftime('%d/%m/%Y %H:%M')
            
            # Buscar documentos anexados
            self.cursor.execute('''
                SELECT ld.*, d.descricao as documento
                FROM licenca_documentos ld
                LEFT JOIN documentos d ON ld.documento_id = d.id
                WHERE ld.licenca_id = ?
                ORDER BY d.descricao
            ''', (licenca_id,))
            
            documentos = []
            for doc in self.cursor.fetchall():
                documentos.append({
                    'id': doc[0],
                    'documento_id': doc[2],
                    'documento': doc[7],
                    'quantidade': doc[3],
                    'observacoes': doc[4],
                    'data_cadastro': doc[5]
                })
            
            licenca['documentos'] = documentos
            
            # Buscar histórico
            self.cursor.execute('''
                SELECT h.*, u.nome_completo
                FROM historico_licencas h
                LEFT JOIN usuarios u ON h.usuario_id = u.id
                WHERE h.licenca_id = ?
                ORDER BY h.data_hora DESC
            ''', (licenca_id,))
            
            historico = []
            for hist in self.cursor.fetchall():
                historico.append({
                    'acao': hist[2],
                    'usuario': hist[7],
                    'descricao': hist[4],
                    'data_hora': datetime.strptime(hist[5], '%Y-%m-%d %H:%M:%S').strftime('%d/%m/%Y %H:%M')
                })
            
            licenca['historico'] = historico
            return licenca
        return None
    
    def atualizar_licenca(self, licenca_id: int, updates: Dict, usuario_id: int) -> bool:
        try:
            # Primeiro, buscar a licença para histórico
            self.cursor.execute(
                "SELECT numero_protocolo, situacao FROM licencas WHERE id = ?",
                (licenca_id,)
            )
            lic = self.cursor.fetchone()
            
            if not lic:
                return False
            
            protocolo, situacao_antiga = lic
            
            # Atualizar licença
            campos = []
            valores = []
            for campo, valor in updates.items():
                campos.append(f"{campo} = ?")
                valores.append(valor)
            
            valores.append(licenca_id)
            query = f"UPDATE licencas SET {', '.join(campos)} WHERE id = ?"
            self.cursor.execute(query, valores)
            
            # Registrar alteração no histórico
            descricao_acao = "ATUALIZAÇÃO"
            if 'situacao' in updates and updates['situacao'] != situacao_antiga:
                descricao_acao = "ALTERAÇÃO STATUS"
                self.cursor.execute(
                    """INSERT INTO historico_licencas 
                    (licenca_id, acao, usuario_id, descricao)
                    VALUES (?, ?, ?, ?)""",
                    (licenca_id, descricao_acao, usuario_id,
                     f'Status alterado de {situacao_antiga} para {updates["situacao"]}')
                )
            else:
                self.cursor.execute(
                    """INSERT INTO historico_licencas 
                    (licenca_id, acao, usuario_id, descricao)
                    VALUES (?, ?, ?, ?)""",
                    (licenca_id, descricao_acao, usuario_id,
                     f'Licença {protocolo} atualizada')
                )
            
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error:
            return False
    
    def atualizar_situacao_licenca(self, licenca_id: int, nova_situacao: str, usuario_id: int) -> bool:
        return self.atualizar_licenca(
            licenca_id, 
            {'situacao': nova_situacao, 'data_cadastro': datetime.now().strftime('%Y-%m-%d %H:%M:%S')},
            usuario_id
        )
    
    def marcar_para_junta_medica(self, licenca_id: int, usuario_id: int) -> bool:
        try:
            self.cursor.execute(
                "UPDATE licencas SET destino_junta_medica = 1 WHERE id = ?",
                (licenca_id,)
            )
            
            self.cursor.execute(
                """INSERT INTO historico_licencas 
                (licenca_id, acao, usuario_id, descricao)
                VALUES (?, ?, ?, ?)""",
                (licenca_id, 'MARCAÇÃO JUNTA', usuario_id,
                 'Licença marcada para envio à Junta Médica')
            )
            
            self.conn.commit()
            return True
        except sqlite3.Error:
            return False
    
    def criar_remessa_junta(self, data_remessa: str, usuario_id: int) -> Optional[int]:
        try:
            # Buscar licenças marcadas para junta e ainda não enviadas
            self.cursor.execute('''
                SELECT COUNT(*) FROM licencas 
                WHERE destino_junta_medica = 1 
                AND data_envio_junta IS NULL
            ''')
            quantidade = self.cursor.fetchone()[0]
            
            if quantidade == 0:
                return None
            
            # Criar remessa
            self.cursor.execute('''
                INSERT INTO remessas_junta 
                (data_remessa, quantidade_licencas, usuario_gerou, observacoes)
                VALUES (?, ?, ?, ?)
            ''', (data_remessa, quantidade, usuario_id, f'Remessa gerada automaticamente em {datetime.now().strftime("%d/%m/%Y %H:%M")}'))
            
            remessa_id = self.cursor.lastrowid
            
            # Incluir licenças na remessa
            self.cursor.execute('''
                SELECT id FROM licencas 
                WHERE destino_junta_medica = 1 
                AND data_envio_junta IS NULL
            ''')
            
            licencas = self.cursor.fetchall()
            for licenca in licencas:
                self.cursor.execute(
                    "INSERT INTO remessa_licencas (remessa_id, licenca_id) VALUES (?, ?)",
                    (remessa_id, licenca[0])
                )
                
                # Atualizar licença com data de envio
                self.cursor.execute(
                    "UPDATE licencas SET data_envio_junta = ? WHERE id = ?",
                    (data_remessa, licenca[0])
                )
                
                # Registrar no histórico
                self.cursor.execute(
                    """INSERT INTO historico_licencas 
                    (licenca_id, acao, usuario_id, descricao)
                    VALUES (?, ?, ?, ?)""",
                    (licenca[0], 'ENVIO JUNTA', usuario_id,
                     f'Licença incluída na remessa #{remessa_id} para Junta Médica')
                )
            
            self.conn.commit()
            return remessa_id
        except sqlite3.Error as e:
            print(f"Erro ao criar remessa: {e}")
            return None
    
    def obter_remessas(self, data_inicio: str = None, data_fim: str = None) -> List[Dict]:
        query = '''
            SELECT r.*, u.nome_completo as gerado_por
            FROM remessas_junta r
            LEFT JOIN usuarios u ON r.usuario_gerou = u.id
            WHERE 1=1
        '''
        params = []
        
        if data_inicio:
            query += " AND r.data_remessa >= ?"
            params.append(data_inicio)
        
        if data_fim:
            query += " AND r.data_remessa <= ?"
            params.append(data_fim)
        
        query += " ORDER BY r.data_remessa DESC"
        
        self.cursor.execute(query, params)
        remessas = []
        
        for row in self.cursor.fetchall():
            remessas.append({
                'id': row[0],
                'data_remessa': datetime.strptime(row[1], '%Y-%m-%d').strftime('%d/%m/%Y'),
                'quantidade_licencas': row[2],
                'usuario_gerou': row[3],
                'impresso': bool(row[4]),
                'observacoes': row[5],
                'data_cadastro': datetime.strptime(row[6], '%Y-%m-%d %H:%M:%S').strftime('%d/%m/%Y %H:%M'),
                'gerado_por': row[7]
            })
        
        return remessas
    
    def obter_licencas_por_remessa(self, remessa_id: int) -> List[Dict]:
        self.cursor.execute('''
            SELECT l.*, tl.descricao as tipo_licenca
            FROM licencas l
            JOIN remessa_licencas rl ON l.id = rl.licenca_id
            LEFT JOIN tipos_licenca tl ON l.tipo_licenca_id = tl.id
            WHERE rl.remessa_id = ?
            ORDER BY l.nome_servidor
        ''', (remessa_id,))
        
        licencas = []
        for row in self.cursor.fetchall():
            licenca = {
                'id': row[0],
                'numero_protocolo': row[1],
                'nome_servidor': row[2],
                'matricula': row[3],
                'data_solicitacao': datetime.strptime(row[4], '%Y-%m-%d').strftime('%d/%m/%Y'),
                'tipo_licenca': row[13],
                'situacao': row[10]
            }
            licencas.append(licenca)
        
        return licencas
    
    def marcar_remessa_impressa(self, remessa_id: int) -> bool:
        try:
            self.cursor.execute(
                "UPDATE remessas_junta SET impresso = 1 WHERE id = ?",
                (remessa_id,)
            )
            self.conn.commit()
            return True
        except sqlite3.Error:
            return False
    

    def atualizar_senha(self, usuario_id: int, senha_atual: str, nova_senha: str) -> bool:
        """Atualiza a senha do usuário, validando a senha atual."""
        try:
            hashed_atual = hashlib.sha256(senha_atual.encode()).hexdigest()
            self.cursor.execute(
                "SELECT id FROM usuarios WHERE id = ? AND password = ? AND ativo = 1",
                (usuario_id, hashed_atual),
            )
            if not self.cursor.fetchone():
                return False

            hashed_nova = hashlib.sha256(nova_senha.encode()).hexdigest()
            self.cursor.execute(
                "UPDATE usuarios SET password = ? WHERE id = ?",
                (hashed_nova, usuario_id),
            )
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error:
            return False

    def listar_tipos_licenca(self, incluir_inativos: bool = True) -> List[Dict]:
        query = "SELECT id, descricao, ativo FROM tipos_licenca"
        if not incluir_inativos:
            query += " WHERE ativo = 1"
        query += " ORDER BY descricao"
        self.cursor.execute(query)
        return [{"id": r[0], "descricao": r[1], "ativo": bool(r[2])} for r in self.cursor.fetchall()]

    def listar_documentos(self, incluir_inativos: bool = True) -> List[Dict]:
        query = "SELECT id, descricao, ativo FROM documentos"
        if not incluir_inativos:
            query += " WHERE ativo = 1"
        query += " ORDER BY descricao"
        self.cursor.execute(query)
        return [{"id": r[0], "descricao": r[1], "ativo": bool(r[2])} for r in self.cursor.fetchall()]

    def atualizar_tipo_licenca(self, tipo_id: int, nova_descricao: str) -> bool:
        try:
            self.cursor.execute(
                "UPDATE tipos_licenca SET descricao = ? WHERE id = ?",
                (nova_descricao.strip(), tipo_id),
            )
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.IntegrityError:
            return False
        except sqlite3.Error:
            return False

    def atualizar_documento(self, documento_id: int, nova_descricao: str) -> bool:
        try:
            self.cursor.execute(
                "UPDATE documentos SET descricao = ? WHERE id = ?",
                (nova_descricao.strip(), documento_id),
            )
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.IntegrityError:
            return False
        except sqlite3.Error:
            return False

    def set_tipo_licenca_ativo(self, tipo_id: int, ativo: bool) -> bool:
        try:
            self.cursor.execute(
                "UPDATE tipos_licenca SET ativo = ? WHERE id = ?",
                (1 if ativo else 0, tipo_id),
            )
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error:
            return False

    def set_documento_ativo(self, documento_id: int, ativo: bool) -> bool:
        try:
            self.cursor.execute(
                "UPDATE documentos SET ativo = ? WHERE id = ?",
                (1 if ativo else 0, documento_id),
            )
            self.conn.commit()
            return self.cursor.rowcount > 0
        except sqlite3.Error:
            return False

    def get_estatisticas(self, data_inicio: str = None, data_fim: str = None) -> Dict:
        filtro_data = ""
        params: List[str] = []
        conditions: List[str] = []

        if data_inicio:
            conditions.append("data_solicitacao >= ?")
            params.append(data_inicio)
        if data_fim:
            conditions.append("data_solicitacao <= ?")
            params.append(data_fim)

        if conditions:
            filtro_data = " WHERE " + " AND ".join(conditions)

        # Total
        self.cursor.execute(f"SELECT COUNT(*) FROM licencas{filtro_data}", params)
        total = self.cursor.fetchone()[0]

        # Por situação
        self.cursor.execute(
            f"""
            SELECT situacao, COUNT(*)
            FROM licencas
            {filtro_data}
            GROUP BY situacao
            """,
            params,
        )
        por_situacao = dict(self.cursor.fetchall())

        # Por tipo
        filtro_join = filtro_data.replace("licencas", "l") if filtro_data else ""
        self.cursor.execute(
            f"""
            SELECT tl.descricao, COUNT(*)
            FROM licencas l
            LEFT JOIN tipos_licenca tl ON l.tipo_licenca_id = tl.id
            {filtro_join}
            GROUP BY tl.descricao
            ORDER BY COUNT(*) DESC
            """,
            params,
        )
        por_tipo = dict(self.cursor.fetchall())

        # Junta
        self.cursor.execute(
            f"""
            SELECT
                COUNT(CASE WHEN destino_junta_medica = 1 AND data_envio_junta IS NULL THEN 1 END),
                COUNT(CASE WHEN destino_junta_medica = 1 AND data_envio_junta IS NOT NULL THEN 1 END)
            FROM licencas
            {filtro_data}
            """,
            params,
        )
        junta = self.cursor.fetchone() or (0, 0)

        # Últimos 7 dias (sempre)
        self.cursor.execute(
            """
            SELECT date(data_cadastro) as dia, COUNT(*)
            FROM licencas
            WHERE date(data_cadastro) >= date('now', '-7 days')
            GROUP BY date(data_cadastro)
            ORDER BY dia
            """
        )
        ultimos_7_dias = self.cursor.fetchall()

        # Remessas últimos 30 dias
        self.cursor.execute(
            """
            SELECT COUNT(*)
            FROM remessas_junta
            WHERE date(data_remessa) >= date('now', '-30 days')
            """
        )
        remessas_30_dias = self.cursor.fetchone()[0]

        # Documentos mais usados
        self.cursor.execute(
            """
            SELECT d.descricao, COUNT(*) as total
            FROM licenca_documentos ld
            JOIN documentos d ON ld.documento_id = d.id
            GROUP BY d.descricao
            ORDER BY total DESC
            LIMIT 10
            """
        )
        documentos_mais_usados = dict(self.cursor.fetchall())

        return {
            "total_licencas": total,
            "por_situacao": por_situacao,
            "por_tipo": por_tipo,
            "junta_stats": {"pendentes_envio": junta[0], "enviadas": junta[1]},
            "ultimos_7_dias": ultimos_7_dias,
            "remessas_30_dias": remessas_30_dias,
            "documentos_mais_usados": documentos_mais_usados,
        }

    def get_licencas_recentes(self, limit: int = 10) -> List[Dict]:
        return self.buscar_licencas({})[:limit]

    def listar_usuarios(self) -> List[Dict]:
        self.cursor.execute(
            """
            SELECT id, username, nome_completo, email, nivel_acesso, ativo,
                   strftime('%d/%m/%Y', data_criacao) as data_criacao
            FROM usuarios
            ORDER BY nome_completo
            """
        )
        usuarios: List[Dict] = []
        for row in self.cursor.fetchall():
            usuarios.append(
                {
                    "id": row[0],
                    "username": row[1],
                    "nome_completo": row[2],
                    "email": row[3],
                    "nivel_acesso": row[4],
                    "ativo": bool(row[5]),
                    "data_criacao": row[6],
                }
            )
        return usuarios

    def verificar_permissao(self, usuario_id: int, acao: str) -> bool:
        self.cursor.execute("SELECT nivel_acesso FROM usuarios WHERE id = ?", (usuario_id,))
        resultado = self.cursor.fetchone()
        if not resultado:
            return False

        nivel = resultado[0]
        permissoes = {
            "consulta": ["visualizar"],
            "cadastro": ["visualizar", "cadastrar", "editar"],
            "administrador": ["visualizar", "cadastrar", "editar", "excluir", "gerenciar_usuarios"],
        }
        return acao in permissoes.get(nivel, [])

    def close(self):
        self.conn.close()

