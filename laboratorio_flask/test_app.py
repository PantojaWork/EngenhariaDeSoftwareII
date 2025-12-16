import pytest
from app import app, db, Tarefa

@pytest.fixture(scope='module')
def client():
    # Configura ambiente de teste com banco em memória
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
        yield client
        with app.app_context():
            db.drop_all()

# Teste funcional: página inicial carrega
def test_index_carrega(client):
    resp = client.get('/')
    assert resp.status_code == 200
    assert b"Lista de Tarefas Acess" in resp.data  # verifica título

# Teste de integração: adicionar tarefa e consultar no DB
def test_adicionar_e_consultar_db(client):
    resp = client.post('/adicionar', data={'titulo': 'Tarefa de Teste 1'}, follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        t = Tarefa.query.filter_by(titulo='Tarefa de Teste 1').first()
        assert t is not None
        assert t.concluida is False

# Teste de segurança: não permite tarefa vazia
def test_adicionar_vazio_nao_cria(client):
    resp = client.post('/adicionar', data={'titulo': ''}, follow_redirects=True)
    assert b"O t\xc3\xadtulo da tarefa n\xc3\xa3o pode estar vazio." in resp.data
    with app.app_context():
        assert Tarefa.query.count() == 1  # só a anterior foi criada