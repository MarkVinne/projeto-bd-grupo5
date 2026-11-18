from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .database import Base


class Pessoa(Base):
    __tablename__ = "pessoa"

    cpf = Column(String(11), primary_key=True, index=True)
    nome_completo = Column(String(150), nullable=False)
    data_nascimento = Column(Date, nullable=False)
    sexo_biologico = Column(String(20), nullable=False)
    genero = Column(String(50), nullable=True)
    rg = Column(String(20), nullable=True)

    paciente = relationship("Paciente", back_populates="pessoa", uselist=False)
    profissional = relationship(
        "ProfissionalDeSaude", back_populates="pessoa", uselist=False
    )
    estagiario = relationship("Estagiario", back_populates="pessoa", uselist=False)


class Paciente(Base):
    __tablename__ = "paciente"

    cpf = Column(
        String(11),
        ForeignKey("pessoa.cpf", ondelete="RESTRICT"),
        primary_key=True,
    )
    cartao_sus = Column(String(20), nullable=True)
    telefone = Column(String(20), nullable=True)
    email = Column(String(120), nullable=True)
    raca_cor = Column(String(20), nullable=False)
    estado_civil = Column(String(20), nullable=False)
    escolaridade = Column(String(60), nullable=True)
    ocupacao = Column(String(80), nullable=True)
    faixa_renda_familiar = Column(String(50), nullable=True)
    possui_plano_saude = Column(Boolean, nullable=False, default=False)
    operadora_plano = Column(String(80), nullable=True)
    endereco_logradouro = Column(String(150), nullable=True)
    endereco_numero = Column(String(20), nullable=True)
    endereco_complemento = Column(String(80), nullable=True)
    endereco_bairro = Column(String(80), nullable=True)
    endereco_cidade = Column(String(80), nullable=True)
    endereco_estado = Column(String(2), nullable=True)
    endereco_cep = Column(String(10), nullable=True)
    contato_emerg_nome = Column(String(150), nullable=True)
    contato_emerg_numero = Column(String(20), nullable=True)
    contato_emerg_relacao = Column(String(50), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "raca_cor IN ('branca', 'preta', 'parda', 'amarela', 'indigena')",
            name="ck_paciente_raca_cor",
        ),
        CheckConstraint(
            "estado_civil IN ('solteiro', 'casado', 'uniao_estavel', 'divorciado', 'viuvo')",
            name="ck_paciente_estado_civil",
        ),
    )

    pessoa = relationship("Pessoa", back_populates="paciente")


class ProfissionalDeSaude(Base):
    __tablename__ = "profissional_de_saude"

    cpf = Column(
        String(11),
        ForeignKey("pessoa.cpf", ondelete="RESTRICT"),
        primary_key=True,
    )
    conselho_registro = Column(String(20), nullable=False)
    numero_registro = Column(String(30), nullable=False)
    especialidade_area = Column(String(100), nullable=False)
    instituicao_vinculo_principal = Column(String(150), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "conselho_registro",
            "numero_registro",
            name="uq_profissional_conselho_numero",
        ),
    )

    pessoa = relationship("Pessoa", back_populates="profissional")


class Estagiario(Base):
    __tablename__ = "estagiario"

    cpf = Column(
        String(11),
        ForeignKey("pessoa.cpf", ondelete="RESTRICT"),
        primary_key=True,
    )
    telefone = Column(String(20), nullable=True)
    instituicao_ensino = Column(String(150), nullable=False)
    curso_formacao = Column(String(100), nullable=False)

    pessoa = relationship("Pessoa", back_populates="estagiario")


class EstabelecimentoDeSaude(Base):
    __tablename__ = "estabelecimento_de_saude"

    id_estabelecimento = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(150), nullable=False)
    tipo_atendimento = Column(String(20), nullable=False)
    endereco_logradouro = Column(String(150), nullable=True)
    endereco_numero = Column(String(20), nullable=True)
    endereco_complemento = Column(String(80), nullable=True)
    endereco_bairro = Column(String(80), nullable=True)
    endereco_cidade = Column(String(80), nullable=True)
    endereco_estado = Column(String(2), nullable=True)
    endereco_cep = Column(String(10), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "tipo_atendimento IN ('publico', 'privado')",
            name="ck_estabelecimento_tipo_atendimento",
        ),
    )


class Atendimento(Base):
    """
    [Correção 1 da Etapa 2]
    Antiga tabela CONSULTA renomeada para ATENDIMENTO (atendimento clínico atual).
    """

    __tablename__ = "atendimento"

    id_atendimento = Column(Integer, primary_key=True, autoincrement=True)
    data_realizacao = Column(DateTime, nullable=False)
    especialidade_medica = Column(String(100), nullable=False)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    cpf_profissional_resp = Column(
        String(11),
        ForeignKey("profissional_de_saude.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    cpf_estagiario = Column(
        String(11),
        ForeignKey("estagiario.cpf", ondelete="RESTRICT"),
        nullable=True,
    )
    id_estabelecimento = Column(
        Integer,
        ForeignKey("estabelecimento_de_saude.id_estabelecimento", ondelete="RESTRICT"),
        nullable=False,
    )


class Consulta(Base):
    """
    [Correção 2 da Etapa 2]
    Nova tabela CONSULTA como registro de histórico clínico do paciente,
    separada de RESULTADO_EXAME.
    """

    __tablename__ = "consulta"

    id_consulta = Column(Integer, primary_key=True, autoincrement=True)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    data_consulta = Column(Date, nullable=False)
    resumo_historico = Column(Text, nullable=False)
    observacoes = Column(Text, nullable=True)


class TipoParametro(Base):
    __tablename__ = "tipo_parametro"

    id_tipo_parametro = Column(Integer, primary_key=True, autoincrement=True)
    tipo_nome = Column(String(100), nullable=False)
    unidade_medida = Column(String(30), nullable=False)
    faixa_referencia = Column(String(100), nullable=True)
    cpf_profissional_cadastrou = Column(
        String(11),
        ForeignKey("profissional_de_saude.cpf", ondelete="RESTRICT"),
        nullable=False,
    )


class AgendamentoMedicao(Base):
    __tablename__ = "agendamento_medicao"

    id_agendamento = Column(Integer, primary_key=True, autoincrement=True)
    data_hora_prevista = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False)
    observacoes_orientacoes = Column(Text, nullable=True)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    cpf_profissional = Column(
        String(11),
        ForeignKey("profissional_de_saude.cpf", ondelete="RESTRICT"),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('pendente', 'realizado', 'cancelado')",
            name="ck_agendamento_status",
        ),
    )


class AgendamentoTipoParametro(Base):
    __tablename__ = "agendamento_tipo_parametro"

    id_agendamento = Column(
        Integer,
        ForeignKey("agendamento_medicao.id_agendamento", ondelete="RESTRICT"),
        primary_key=True,
    )
    id_tipo_parametro = Column(
        Integer,
        ForeignKey("tipo_parametro.id_tipo_parametro", ondelete="RESTRICT"),
        primary_key=True,
    )


class MedicaoClinica(Base):
    """
    [Correção 1 da Etapa 2]
    FK id_consulta substituída por id_atendimento referenciando ATENDIMENTO.
    """

    __tablename__ = "medicao_clinica"

    id_medicao = Column(Integer, primary_key=True, autoincrement=True)
    valor = Column(String(50), nullable=False)
    data_hora = Column(DateTime, nullable=False)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    id_tipo_parametro = Column(
        Integer,
        ForeignKey("tipo_parametro.id_tipo_parametro", ondelete="RESTRICT"),
        nullable=False,
    )
    id_agendamento = Column(
        Integer,
        ForeignKey("agendamento_medicao.id_agendamento", ondelete="RESTRICT"),
        nullable=True,
    )
    id_atendimento = Column(
        Integer,
        ForeignKey("atendimento.id_atendimento", ondelete="RESTRICT"),
        nullable=True,
    )


class Medicamento(Base):
    __tablename__ = "medicamento"

    id_medicamento = Column(Integer, primary_key=True, autoincrement=True)
    nome_medicamento = Column(String(150), nullable=False)


class UsoMedicamento(Base):
    """
    [Correção 3 da Etapa 2]
    Tabela associativa N:N entre PACIENTE e MEDICAMENTO com chave primária composta
    (cpf_paciente, id_medicamento, data_inicio).
    """

    __tablename__ = "uso_medicamento"

    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        primary_key=True,
    )
    id_medicamento = Column(
        Integer,
        ForeignKey("medicamento.id_medicamento", ondelete="RESTRICT"),
        primary_key=True,
    )
    data_inicio = Column(Date, primary_key=True, nullable=False)
    dose_prescrita = Column(String(50), nullable=False)
    forma_farmaceutica = Column(String(50), nullable=False)
    via_administracao = Column(String(50), nullable=False)
    frequencia_uso = Column(String(60), nullable=False)
    instrucoes_adicionais = Column(Text, nullable=True)
    origem_uso = Column(String(20), nullable=False)
    data_termino = Column(Date, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "origem_uso IN ('prescrito', 'conta_propria')",
            name="ck_uso_medicamento_origem_uso",
        ),
    )


class ReacaoAlergica(Base):
    __tablename__ = "reacao_alergica"

    id_reacao = Column(Integer, primary_key=True, autoincrement=True)
    descricao_reacao = Column(Text, nullable=False)
    data_ocorrencia = Column(Date, nullable=True)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    id_medicamento = Column(
        Integer,
        ForeignKey("medicamento.id_medicamento", ondelete="RESTRICT"),
        nullable=True,
    )


class CondicaoDeSaude(Base):
    __tablename__ = "condicao_de_saude"

    id_condicao = Column(Integer, primary_key=True, autoincrement=True)
    nome_condicao = Column(String(120), nullable=False)
    natureza = Column(String(20), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "natureza IN ('cronica', 'aguda')",
            name="ck_condicao_saude_natureza",
        ),
    )


class CondicaoDoPaciente(Base):
    __tablename__ = "condicao_do_paciente"

    id_condicao_paciente = Column(Integer, primary_key=True, autoincrement=True)
    data_inicio_sintomas_diagnostico = Column(Date, nullable=False)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
    id_condicao = Column(
        Integer,
        ForeignKey("condicao_de_saude.id_condicao", ondelete="RESTRICT"),
        nullable=False,
    )


class ResultadoExame(Base):
    __tablename__ = "resultado_exame"

    id_resultado = Column(Integer, primary_key=True, autoincrement=True)
    resultado_textual = Column(Text, nullable=False)
    cpf_paciente = Column(
        String(11),
        ForeignKey("paciente.cpf", ondelete="RESTRICT"),
        nullable=False,
    )
