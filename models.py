from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///comissoes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# =============================================================================
# MODELS
# =============================================================================

class TipoProposicao(db.Model):
    __tablename__ = 'tipo_proposicao'

    id = db.Column(db.Integer, primary_key=True)
    sigla = db.Column(db.String(10), unique=True, nullable=False)
    nome = db.Column(db.String(100), unique=True, nullable=False)
    ativo = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<TipoProposicao {self.nome}>'


# =============================================================================

class Autor(db.Model):
    __tablename__ = 'autor'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    sexo = db.Column(db.String(1), nullable=False)  # 'M' ou 'F'
    ativo = db.Column(db.Boolean, default=True)

    def __repr__(self):
        status = "" if self.ativo else " (inativo)"
        return f'<Autor {self.nome}{status}>'


# =============================================================================

class Comissao(db.Model):
    __tablename__ = 'comissao'

    id = db.Column(db.Integer, primary_key=True)
    sigla = db.Column(db.String(20), unique=True, nullable=False)
    nome = db.Column(db.String(255), nullable=False)
    ativa = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<Comissao {self.nome}>'


# =============================================================================

#class PerfilUsuario(db.Model):
#    __tablename__ = 'perfil_usuario'
#
#    id = db.Column(db.Integer, primary_key=True)
#    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
#    comissao_padrao_id = db.Column(db.Integer, db.ForeignKey('comissao.id'), nullable=True)
#
#    user = db.relationship('User', backref=db.backref('perfil', uselist=False))
#    comissao_padrao = db.relationship('Comissao')
#
#    def __repr__(self):
#        return f'<PerfilUsuario {self.user_id}>'


# =============================================================================

# Tabela auxiliar para ManyToMany entre Proposicao e Autor
proposicao_autores = db.Table(
    'proposicao_autores',
    db.Column('proposicao_numero', db.String(11), db.ForeignKey('proposicao.numero')),
    db.Column('autor_id', db.Integer, db.ForeignKey('autor.id'))
)


class Proposicao(db.Model):
    __tablename__ = 'proposicao'
    __table_args__ = (
        UniqueConstraint('tipo_id', 'numero_formatado', name='unique_numero_formatado_por_tipo'),
    )

    numero = db.Column(db.String(11), primary_key=True)
    tipo_id = db.Column(db.Integer, db.ForeignKey('tipo_proposicao.id'), nullable=False)
    numero_formatado = db.Column(db.String(20), nullable=False)
    ementa = db.Column(db.Text, nullable=False)
    data_publicacao = db.Column(db.Date, nullable=False)
    link_proposicao = db.Column(db.String(400), nullable=True)

    tipo = db.relationship('TipoProposicao', backref='proposicoes')
    autores = db.relationship('Autor', secondary=proposicao_autores, backref='proposicoes_autoria')

    @property
    def comissao_atual(self):
        ultima = (Tramitacao.query
                  .filter_by(proposicao_numero=self.numero)
                  .order_by(Tramitacao.data_entrada.desc())
                  .first())
        return ultima.comissao if ultima else None

    @property
    def relator_atual(self):
        ultima = (Tramitacao.query
                  .filter_by(proposicao_numero=self.numero)
                  .order_by(Tramitacao.data_entrada.desc())
                  .first())
        return ultima.relator if ultima else None

    def __repr__(self):
        return f'<Proposicao {self.tipo} {self.numero_formatado}>'


# =============================================================================

class Reuniao(db.Model):
    __tablename__ = 'reuniao'
    __table_args__ = (
        UniqueConstraint('comissao_id', 'numero', 'ano', name='unique_reuniao'),
    )

    id = db.Column(db.Integer, primary_key=True)
    comissao_id = db.Column(db.Integer, db.ForeignKey('comissao.id'), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # 'ORDINARIA' ou 'EXTRAORDINARIA'
    numero = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    data = db.Column(db.Date, nullable=False)
    hora = db.Column(db.Time, nullable=False)
    pauta = db.Column(db.Text, default='')
    ata = db.Column(db.Text, default='')

    comissao = db.relationship('Comissao', backref='reunioes')

    @property
    def descricao(self):
        # Substitui obter_ordinal do Django — adapte conforme sua lib
        return f"{self.numero}ª reunião {self.tipo.lower()} de {self.ano}"

    def __repr__(self):
        return f'<Reuniao {self.descricao}>'


# =============================================================================

class Tramitacao(db.Model):
    __tablename__ = 'tramitacao'

    id = db.Column(db.Integer, primary_key=True)
    proposicao_numero = db.Column(db.String(11), db.ForeignKey('proposicao.numero'), nullable=False)
    comissao_id = db.Column(db.Integer, db.ForeignKey('comissao.id'), nullable=False)
    data_entrada = db.Column(db.Date, nullable=False)
    data_saida = db.Column(db.Date, nullable=True)
    observacao = db.Column(db.Text, default='')
    criada_em = db.Column(db.DateTime, default=datetime.utcnow)

    proposicao = db.relationship('Proposicao', backref='tramitacoes')
    comissao = db.relationship('Comissao')

    def __repr__(self):
        return f'<Tramitacao {self.proposicao_numero} - {self.comissao_id} ({self.data_entrada})>'


# =============================================================================

class Parecer(db.Model):
    __tablename__ = 'parecer'

    id = db.Column(db.Integer, primary_key=True)
    tramitacao_id = db.Column(db.Integer, db.ForeignKey('tramitacao.id'), nullable=False)
    reuniao_id = db.Column(db.Integer, db.ForeignKey('reuniao.id'), nullable=False)
    relator_id = db.Column(db.Integer, db.ForeignKey('autor.id'), nullable=False)
    tipo = db.Column(db.String(30), nullable=False)  # 'RELATOR' ou 'VENCIDO'
    parecer = db.Column(db.String(200), nullable=False)
    texto = db.Column(db.Text, nullable=False)  # substitui CKEditor5Field
    data_apresentacao = db.Column(db.Date, nullable=False)

    tramitacao = db.relationship('Tramitacao', backref='pareceres')
    reuniao = db.relationship('Reuniao')
    relator = db.relationship('Autor')

    def __repr__(self):
        return f'<Parecer {self.tipo} - {self.data_apresentacao}>'


# =============================================================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)

