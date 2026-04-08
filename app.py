from flask import Flask, jsonify, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
import os

app = Flask(__name__)
# Configura a chave secreta para sessões
app.secret_key = os.environ.get('SECRET_KEY', 'chave-secreta')

# ------------------------------ BANCO DE DADOS ------------------------------
def conectar_banco():
    conn = sqlite3.connect('banco.db')
    conn.execute('PRAGMA foreign_keys = ON') 
    conn.row_factory = sqlite3.Row
    return conn

def inicializar_banco():
    with conectar_banco() as conn:
        # Tabela de Usuários
        conn.execute('CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, senha TEXT)')
        # Tabela de Projetos
        conn.execute('''CREATE TABLE IF NOT EXISTS projetos (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            nome TEXT NOT NULL,
                            descricao TEXT,
                            prazo_entrega TEXT)''')
        # Tabela intermediária para membros dos projetos (Muitos-para-Muitos)
        conn.execute('''CREATE TABLE IF NOT EXISTS projeto_membros (
                            projeto_id INTEGER,
                            usuario_id INTEGER,
                            PRIMARY KEY (projeto_id, usuario_id),
                            FOREIGN KEY (projeto_id) REFERENCES projetos(id) ON DELETE CASCADE,
                            FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE)''')
        # Tabela de Tarefas  
        conn.execute('''CREATE TABLE IF NOT EXISTS tarefas (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            projeto_id INTEGER,
                            titulo TEXT NOT NULL,
                            descricao TEXT,
                            status TEXT DEFAULT "A Fazer",
                            prazo TEXT,
                            responsavel_id INTEGER,
                            FOREIGN KEY (projeto_id) REFERENCES projetos(id) ON DELETE CASCADE)''')
        # Tabela intermediária para membros das tarefas
        conn.execute('''CREATE TABLE IF NOT EXISTS tarefa_membros (
                    tarefa_id INTEGER,
                    usuario_id INTEGER,
                    PRIMARY KEY (tarefa_id, usuario_id),
                    FOREIGN KEY (tarefa_id) REFERENCES tarefas(id) ON DELETE CASCADE,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE)''')

        # Cria usuário admin padrão caso a tabela esteja vazia
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM usuarios WHERE nome = "admin"')
        if not cursor.fetchone():
            conn.execute('INSERT INTO usuarios (nome, senha) VALUES ("admin", ?)', (generate_password_hash("123"),))
        conn.commit()

inicializar_banco()

# ------------------------------ Login ------------------------------

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logado' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ------------------------------ ROTAS ------------------------------

#Redireciona para projetos se logado, caso contrário para login
@app.route('/')
def index():
    if 'logado' in session:
        return redirect(url_for('projetos'))
    return redirect(url_for('login'))
#Gerencia a autenticação do usuário
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        senha = request.form.get('senha')
        
        with conectar_banco() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM usuarios WHERE nome = ?', (usuario,))
            user = cursor.fetchone()

            if user and check_password_hash(user['senha'], senha):
                session['logado'] = True
                session['user_id'] = user['id']
                session['user_nome'] = user['nome']
                return redirect(url_for('projetos'))
            return "Erro: Usuário ou senha inválidos!"
            
    return render_template('login.html')
#Cadastra novos usuários no sistema
@app.route('/registrar', methods=['GET', 'POST'])
def registrar():
    if request.method == 'POST':
        usuario = request.form.get('usuario')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')
        
        if senha != confirmar_senha:
            return "Erro: As senhas não coincidem!"
        
        with conectar_banco() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM usuarios WHERE nome = ?', (usuario,))
            if cursor.fetchone():
                return "Erro: Este usuário já existe!"
            
            senha_hash = generate_password_hash(senha)
            conn.execute('INSERT INTO usuarios (nome, senha) VALUES (?, ?)', (usuario, senha_hash))
            conn.commit()
            
        return redirect(url_for('login'))
        
    return render_template('registrar.html')
#Exibe o quadro Kanban de um projeto específico
@app.route('/projeto/<int:id>')
@login_required
def kanban(id):
    with conectar_banco() as conn:
        cursor = conn.cursor()
        projeto = cursor.execute('SELECT * FROM projetos WHERE id = ?', (id,)).fetchone()
        
        tarefas = cursor.execute('''
            SELECT t.*, GROUP_CONCAT(u.nome, ", ") as nomes_membros
            FROM tarefas t
            LEFT JOIN tarefa_membros tm ON t.id = tm.tarefa_id
            LEFT JOIN usuarios u ON tm.usuario_id = u.id
            WHERE t.projeto_id = ?
            GROUP BY t.id
        ''', (id,)).fetchall()
        
        usuarios = cursor.execute('SELECT id, nome FROM usuarios').fetchall()
        
        return render_template('kanban.html', tarefas=tarefas, projeto=projeto, usuarios=usuarios, nome=session['user_nome'])
#Limpa a sessão e desloga o usuário
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))
#Adiciona uma nova tarefa a um projeto
@app.route('/nova_tarefa', methods=['POST'])
@login_required
def nova_tarefa():
    titulo = request.form.get('titulo')
    descricao = request.form.get('descricao')
    prazo = request.form.get('prazo')
    projeto_id = request.form.get('projeto_id') 
    membros_ids = request.form.getlist('membros[]')

    with conectar_banco() as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO tarefas (titulo, descricao, prazo, projeto_id) VALUES (?, ?, ?, ?)', 
                       (titulo, descricao, prazo, projeto_id))
        tarefa_id = cursor.lastrowid 
        
        for user_id in membros_ids:
            conn.execute('INSERT INTO tarefa_membros (tarefa_id, usuario_id) VALUES (?, ?)', 
                         (tarefa_id, user_id))
        conn.commit()
    return redirect(url_for('kanban', id=projeto_id))
#Altera o status da tarefa (A Fazer -> Em Andamento -> Concluido)
@app.route('/mover_tarefa/<int:id>/<direcao>')
@login_required
def mover_tarefa(id, direcao):
    fluxo = ['A Fazer', 'Em Andamento', 'Concluido']
    with conectar_banco() as conn:
        cursor = conn.cursor()
        tarefa = cursor.execute('SELECT status, projeto_id FROM tarefas WHERE id = ?', (id,)).fetchone()
        
        if tarefa:
            projeto_id = tarefa['projeto_id']
            status_atual = tarefa['status']
            indice_atual = fluxo.index(status_atual)
            
            if direcao == 'proximo' and indice_atual < 2:
                novo_status = fluxo[indice_atual + 1]
            elif direcao == 'anterior' and indice_atual > 0:
                novo_status = fluxo[indice_atual - 1]
            else:
                novo_status = status_atual
                
            conn.execute('UPDATE tarefas SET status = ? WHERE id = ?', (novo_status, id))
            conn.commit()
            return redirect(url_for('kanban', id=projeto_id)) 
    return redirect(url_for('projetos'))
#Exclui uma tarefa
@app.route('/excluir_tarefa/<int:id>')
@login_required
def excluir_tarefa(id):
    with conectar_banco() as conn:
        cursor = conn.cursor()
        tarefa = cursor.execute('SELECT projeto_id FROM tarefas WHERE id = ?', (id,)).fetchone()
        if tarefa:
            p_id = tarefa['projeto_id']
            conn.execute('DELETE FROM tarefas WHERE id = ?', (id,))
            conn.commit()
            return redirect(url_for('kanban', id=p_id))
    return redirect(url_for('projetos'))
#Edita uma tarefa
@app.route('/editar_tarefa/<int:id>', methods=['POST'])
@login_required
def editar_tarefa(id):
    titulo = request.form.get('titulo')
    descricao = request.form.get('descricao')
    prazo = request.form.get('prazo')
    membros_ids = request.form.getlist('membros[]')

    with conectar_banco() as conn:
        cursor = conn.cursor()
        tarefa = cursor.execute('SELECT projeto_id FROM tarefas WHERE id = ?', (id,)).fetchone()
        if tarefa:
            p_id = tarefa['projeto_id']
            conn.execute('UPDATE tarefas SET titulo = ?, descricao = ?, prazo = ? WHERE id = ?',
                         (titulo, descricao, prazo, id))
            conn.execute('DELETE FROM tarefa_membros WHERE tarefa_id = ?', (id,))
            for user_id in membros_ids:
                conn.execute('INSERT INTO tarefa_membros (tarefa_id, usuario_id) VALUES (?, ?)', (id, user_id))
            conn.commit()
            return redirect(url_for('kanban', id=p_id))
    return redirect(url_for('projetos'))
#Lista todos os projetos e permite a criação de novos
@app.route('/projetos', methods=['GET', 'POST'])
@login_required
def projetos():
    with conectar_banco() as conn:
        cursor = conn.cursor()
        
        if request.method == 'POST':
            nome = request.form.get('nome')
            descricao = request.form.get('descricao')
            prazo = request.form.get('prazo')
            membros_ids = request.form.getlist('membros[]')
            
            cursor.execute('INSERT INTO projetos (nome, descricao, prazo_entrega) VALUES (?, ?, ?)', 
                           (nome, descricao, prazo))
            projeto_id = cursor.lastrowid
            
            for m_id in membros_ids:
                conn.execute('INSERT INTO projeto_membros (projeto_id, usuario_id) VALUES (?, ?)', 
                             (projeto_id, m_id))
            conn.commit()
            return redirect(url_for('projetos'))

        lista_projetos = cursor.execute('''
            SELECT p.*, GROUP_CONCAT(u.nome, ", ") as nomes_membros 
            FROM projetos p
            LEFT JOIN projeto_membros pm ON p.id = pm.projeto_id
            LEFT JOIN usuarios u ON pm.usuario_id = u.id
            GROUP BY p.id
        ''').fetchall()
        
        usuarios = cursor.execute('SELECT id, nome FROM usuarios').fetchall()
        
    return render_template('projetos.html', projetos=lista_projetos, usuarios=usuarios, nome=session['user_nome'])
#Edita um projeto
@app.route('/editar_projeto/<int:id>', methods=['POST'])
@login_required
def editar_projeto(id):
    nome = request.form.get('nome')
    descricao = request.form.get('descricao')
    prazo = request.form.get('prazo')
    membros_ids = request.form.getlist('membros[]')

    with conectar_banco() as conn:
        cursor = conn.cursor()
        conn.execute('UPDATE projetos SET nome = ?, descricao = ?, prazo_entrega = ? WHERE id = ?',
                     (nome, descricao, prazo, id))
        
        conn.execute('DELETE FROM projeto_membros WHERE projeto_id = ?', (id,))
        for m_id in membros_ids:
            conn.execute('INSERT INTO projeto_membros (projeto_id, usuario_id) VALUES (?, ?)', 
                         (id, m_id))
        conn.commit()
    return redirect(url_for('projetos'))
#Exclui um projeto
@app.route('/excluir_projeto/<int:id>')
@login_required
def excluir_projeto(id):
    with conectar_banco() as conn:
        conn.execute('DELETE FROM projetos WHERE id = ?', (id,))
        conn.commit()
    return redirect(url_for('projetos'))
#Retorna tarefas formatadas como eventos JSON para o FullCalendar
@app.route('/api/eventos')
@app.route('/api/eventos/<int:projeto_id>')
@login_required
def api_eventos(projeto_id=None): 
    with conectar_banco() as conn:
        cursor = conn.cursor()
        
        if projeto_id:
            query = 'SELECT * FROM tarefas WHERE projeto_id = ? AND prazo IS NOT NULL AND prazo != ""'
            tarefas = cursor.execute(query, (projeto_id,)).fetchall()
        else:
            query = 'SELECT * FROM tarefas WHERE prazo IS NOT NULL AND prazo != ""'
            tarefas = cursor.execute(query).fetchall()
        
        eventos = []
        for t in tarefas:
            cor = "#ffc107" if t['status'] == 'A Fazer' else "#0d6efd"
            if t['status'] == 'Concluido': cor = "#198754"

            eventos.append({
                "title": t['titulo'],
                "start": t['prazo'],
                "color": cor,
                "url": url_for('kanban', id=t['projeto_id'])
            })
    return jsonify(eventos)
#Renderiza a página do calendário
@app.route('/calendario')
@app.route('/projeto/<int:id>/calendario')
@login_required
def calendario(id=None):
    return render_template('calendario.html', projeto_id=id, nome=session['user_nome'])

if __name__ == '__main__':
    app.run(debug=True)