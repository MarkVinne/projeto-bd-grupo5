from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


# ==========================================
# 1. PESSOA
# ==========================================
class PessoaBase(BaseModel):
    nome_completo: str
    data_nascimento: date
    sexo_biologico: str
    genero: Optional[str] = None
    rg: Optional[str] = None


class PessoaCreate(PessoaBase):
    cpf: str = Field(..., min_length=11, max_length=11)


class PessoaUpdate(PessoaBase):
    pass


class PessoaOut(PessoaCreate):
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 2. PACIENTE (Herança Disjunta de PESSOA)
# ==========================================
RacaCorLiteral = Literal["branca", "preta", "parda", "amarela", "indigena"]
EstadoCivilLiteral = Literal[
    "solteiro", "casado", "uniao_estavel", "divorciado", "viuvo"
]


class PacienteBase(BaseModel):
    cartao_sus: Optional[str] = None
    telefone: Optional[str] = None
    email: Optional[str] = None
    raca_cor: RacaCorLiteral
    estado_civil: EstadoCivilLiteral
    escolaridade: Optional[str] = None
    ocupacao: Optional[str] = None
    faixa_renda_familiar: Optional[str] = None
    possui_plano_saude: bool = False
    operadora_plano: Optional[str] = None
    endereco_logradouro: Optional[str] = None
    endereco_numero: Optional[str] = None
    endereco_complemento: Optional[str] = None
    endereco_bairro: Optional[str] = None
    endereco_cidade: Optional[str] = None
    endereco_estado: Optional[str] = None
    endereco_cep: Optional[str] = None
    contato_emerg_nome: Optional[str] = None
    contato_emerg_numero: Optional[str] = None
    contato_emerg_relacao: Optional[str] = None


class PacienteCreate(PacienteBase):
    cpf: str = Field(..., min_length=11, max_length=11)
    # Campos de PESSOA (para cadastro unificado ou vincular a PESSOA existente)
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None


class PacienteUpdate(PacienteBase):
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None


class PacienteOut(PacienteBase):
    cpf: str
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 3. PROFISSIONAL_DE_SAUDE (Herança Disjunta de PESSOA)
# ==========================================
class ProfissionalBase(BaseModel):
    conselho_registro: str
    numero_registro: str
    especialidade_area: str
    instituicao_vinculo_principal: Optional[str] = None


class ProfissionalCreate(ProfissionalBase):
    cpf: str = Field(..., min_length=11, max_length=11)
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None


class ProfissionalUpdate(ProfissionalBase):
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None


class ProfissionalOut(ProfissionalBase):
    cpf: str
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 4. ESTAGIARIO (Herança Disjunta de PESSOA)
# ==========================================
class EstagiarioBase(BaseModel):
    telefone: Optional[str] = None
    instituicao_ensino: str
    curso_formacao: str


class EstagiarioCreate(EstagiarioBase):
    cpf: str = Field(..., min_length=11, max_length=11)
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None


class EstagiarioUpdate(EstagiarioBase):
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None


class EstagiarioOut(EstagiarioBase):
    cpf: str
    nome_completo: Optional[str] = None
    data_nascimento: Optional[date] = None
    sexo_biologico: Optional[str] = None
    genero: Optional[str] = None
    rg: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 5. ESTABELECIMENTO_DE_SAUDE
# ==========================================
TipoAtendimentoLiteral = Literal["publico", "privado"]


class EstabelecimentoBase(BaseModel):
    nome: str
    tipo_atendimento: TipoAtendimentoLiteral
    endereco_logradouro: Optional[str] = None
    endereco_numero: Optional[str] = None
    endereco_complemento: Optional[str] = None
    endereco_bairro: Optional[str] = None
    endereco_cidade: Optional[str] = None
    endereco_estado: Optional[str] = None
    endereco_cep: Optional[str] = None


class EstabelecimentoCreate(EstabelecimentoBase):
    pass


class EstabelecimentoUpdate(EstabelecimentoBase):
    pass


class EstabelecimentoOut(EstabelecimentoBase):
    id_estabelecimento: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 6. ATENDIMENTO (Antiga CONSULTA da Etapa 2)
# ==========================================
class AtendimentoBase(BaseModel):
    data_realizacao: datetime
    especialidade_medica: str
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    cpf_profissional_resp: str = Field(..., min_length=11, max_length=11)
    cpf_estagiario: Optional[str] = None
    id_estabelecimento: int


class AtendimentoCreate(AtendimentoBase):
    pass


class AtendimentoUpdate(AtendimentoBase):
    pass


class AtendimentoOut(AtendimentoBase):
    id_atendimento: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 7. CONSULTA (Novo registro de Histórico Clínico do Paciente)
# ==========================================
class ConsultaBase(BaseModel):
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    data_consulta: date
    resumo_historico: str
    observacoes: Optional[str] = None


class ConsultaCreate(ConsultaBase):
    pass


class ConsultaUpdate(ConsultaBase):
    pass


class ConsultaOut(ConsultaBase):
    id_consulta: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 8. TIPO_PARAMETRO
# ==========================================
class TipoParametroBase(BaseModel):
    tipo_nome: str
    unidade_medida: str
    faixa_referencia: Optional[str] = None
    cpf_profissional_cadastrou: str = Field(..., min_length=11, max_length=11)


class TipoParametroCreate(TipoParametroBase):
    pass


class TipoParametroUpdate(TipoParametroBase):
    pass


class TipoParametroOut(TipoParametroBase):
    id_tipo_parametro: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 9. AGENDAMENTO_MEDICAO & AGENDAMENTO_TIPO_PARAMETRO
# ==========================================
StatusAgendamentoLiteral = Literal["pendente", "realizado", "cancelado"]


class AgendamentoBase(BaseModel):
    data_hora_prevista: datetime
    status: StatusAgendamentoLiteral
    observacoes_orientacoes: Optional[str] = None
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    cpf_profissional: str = Field(..., min_length=11, max_length=11)


class AgendamentoCreate(AgendamentoBase):
    ids_tipos_parametro: Optional[List[int]] = None


class AgendamentoUpdate(AgendamentoBase):
    ids_tipos_parametro: Optional[List[int]] = None


class AgendamentoOut(AgendamentoBase):
    id_agendamento: int
    ids_tipos_parametro: List[int] = []
    model_config = ConfigDict(from_attributes=True)


class AgendamentoTipoParametroSchema(BaseModel):
    id_agendamento: int
    id_tipo_parametro: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 10. MEDICAO_CLINICA (FK id_atendimento atualizada)
# ==========================================
class MedicaoClinicaBase(BaseModel):
    valor: str
    data_hora: datetime
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    id_tipo_parametro: int
    id_agendamento: Optional[int] = None
    id_atendimento: Optional[int] = None


class MedicaoClinicaCreate(MedicaoClinicaBase):
    pass


class MedicaoClinicaUpdate(MedicaoClinicaBase):
    pass


class MedicaoClinicaOut(MedicaoClinicaBase):
    id_medicao: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 11. MEDICAMENTO
# ==========================================
class MedicamentoBase(BaseModel):
    nome_medicamento: str


class MedicamentoCreate(MedicamentoBase):
    pass


class MedicamentoUpdate(MedicamentoBase):
    pass


class MedicamentoOut(MedicamentoBase):
    id_medicamento: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 12. USO_MEDICAMENTO (Associativa N:N com PK Composta)
# ==========================================
OrigemUsoLiteral = Literal["prescrito", "conta_propria"]


class UsoMedicamentoBase(BaseModel):
    dose_prescrita: str
    forma_farmaceutica: str
    via_administracao: str
    frequencia_uso: str
    instrucoes_adicionais: Optional[str] = None
    origem_uso: OrigemUsoLiteral
    data_termino: Optional[date] = None


class UsoMedicamentoCreate(UsoMedicamentoBase):
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    id_medicamento: int
    data_inicio: date


class UsoMedicamentoUpdate(UsoMedicamentoBase):
    pass


class UsoMedicamentoOut(UsoMedicamentoCreate):
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 13. REACAO_ALERGICA
# ==========================================
class ReacaoAlergicaBase(BaseModel):
    descricao_reacao: str
    data_ocorrencia: Optional[date] = None
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    id_medicamento: Optional[int] = None


class ReacaoAlergicaCreate(ReacaoAlergicaBase):
    pass


class ReacaoAlergicaUpdate(ReacaoAlergicaBase):
    pass


class ReacaoAlergicaOut(ReacaoAlergicaBase):
    id_reacao: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 14. CONDICAO_DE_SAUDE & CONDICAO_DO_PACIENTE
# ==========================================
NaturezaCondicaoLiteral = Literal["cronica", "aguda"]


class CondicaoDeSaudeBase(BaseModel):
    nome_condicao: str
    natureza: NaturezaCondicaoLiteral


class CondicaoDeSaudeCreate(CondicaoDeSaudeBase):
    pass


class CondicaoDeSaudeUpdate(CondicaoDeSaudeBase):
    pass


class CondicaoDeSaudeOut(CondicaoDeSaudeBase):
    id_condicao: int
    model_config = ConfigDict(from_attributes=True)


class CondicaoDoPacienteBase(BaseModel):
    data_inicio_sintomas_diagnostico: date
    cpf_paciente: str = Field(..., min_length=11, max_length=11)
    id_condicao: int


class CondicaoDoPacienteCreate(CondicaoDoPacienteBase):
    pass


class CondicaoDoPacienteUpdate(CondicaoDoPacienteBase):
    pass


class CondicaoDoPacienteOut(CondicaoDoPacienteBase):
    id_condicao_paciente: int
    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 15. RESULTADO_EXAME
# ==========================================
class ResultadoExameBase(BaseModel):
    resultado_textual: str
    cpf_paciente: str = Field(..., min_length=11, max_length=11)


class ResultadoExameCreate(ResultadoExameBase):
    pass


class ResultadoExameUpdate(ResultadoExameBase):
    pass


class ResultadoExameOut(ResultadoExameBase):
    id_resultado: int
    model_config = ConfigDict(from_attributes=True)
