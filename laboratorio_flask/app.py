import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

# Inicializa o Flask
app = Flask(__name__)

# Configuração do banco de dados PostgreSQL
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL',
    'postgresql://dev_user:dev_pass@localhost/todolist_db'
)

# Chave secreta para mensagens flash (segurança OWASP)
app.config['SECRET_KEY'] = os.environ.get(
    'SECRET_KEY',
    'chave_super_secreta_para_flash_msgs'
)

# Inicializa o ORM
db = SQLAlchemy(app)

# Modelo de dados (LGPD: apenas o necessário)
class Tarefa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(100), nullable=False)
    concluida = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<Tarefa {self.id}: {self.titulo}>'

# Rota principal
@app.route('/')
def index():
    tarefas = Tarefa.query.order_by(Tarefa.id.desc()).all()
    return render_template('index.html', tarefas=tarefas)

# Adicionar tarefa
@app.route('/adicionar', methods=['POST'])
def adicionar():
    titulo = request.form.get('titulo', '').strip()
    if not titulo:
        flash('O título da tarefa não pode estar vazio.', 'error')
        return redirect(url_for('index'))
    nova = Tarefa(titulo=titulo)
    db.session.add(nova)
    db.session.commit()
    flash('Tarefa criada com sucesso.', 'success')
    return redirect(url_for('index'))

# Alternar conclusão
@app.route('/alternar/<int:tarefa_id>', methods=['POST'])
def alternar(tarefa_id):
    tarefa = db.get_or_404(Tarefa, tarefa_id)
    tarefa.concluida = not tarefa.concluida
    db.session.commit()
    return redirect(url_for('index'))

# Deletar tarefa
@app.route('/deletar/<int:tarefa_id>', methods=['POST'])
def deletar(tarefa_id):
    tarefa = db.get_or_404(Tarefa, tarefa_id)
    db.session.delete(tarefa)
    db.session.commit()
    flash('Tarefa excluída.', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # cria tabelas no banco
    app.run(debug=True)