from datetime import date, datetime
from sqlalchemy import text
from sqlalchemy.orm import Session
from . import models


DISJUNCAO_SQL = """
CREATE OR REPLACE FUNCTION verificar_heranca_disjunta_pessoa()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_TABLE_NAME = 'paciente' THEN
        IF EXISTS (SELECT 1 FROM profissional_de_saude WHERE cpf = NEW.cpf)
           OR EXISTS (SELECT 1 FROM estagiario WHERE cpf = NEW.cpf) THEN
            RAISE EXCEPTION 'Violação de herança disjunta: O CPF % já pertence a Profissional de Saúde ou Estagiário.', NEW.cpf;
        END IF;
    ELSIF TG_TABLE_NAME = 'profissional_de_saude' THEN
        IF EXISTS (SELECT 1 FROM paciente WHERE cpf = NEW.cpf)
           OR EXISTS (SELECT 1 FROM estagiario WHERE cpf = NEW.cpf) THEN
            RAISE EXCEPTION 'Violação de herança disjunta: O CPF % já pertence a Paciente ou Estagiário.', NEW.cpf;
        END IF;
    ELSIF TG_TABLE_NAME = 'estagiario' THEN
        IF EXISTS (SELECT 1 FROM paciente WHERE cpf = NEW.cpf)
           OR EXISTS (SELECT 1 FROM profissional_de_saude WHERE cpf = NEW.cpf) THEN
            RAISE EXCEPTION 'Violação de herança disjunta: O CPF % já pertence a Paciente ou Profissional de Saúde.', NEW.cpf;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_disjuncao_paciente ON paciente;
CREATE TRIGGER trg_disjuncao_paciente
BEFORE INSERT OR UPDATE ON paciente
FOR EACH ROW EXECUTE FUNCTION verificar_heranca_disjunta_pessoa();

DROP TRIGGER IF EXISTS trg_disjuncao_profissional ON profissional_de_saude;
CREATE TRIGGER trg_disjuncao_profissional
BEFORE INSERT OR UPDATE ON profissional_de_saude
FOR EACH ROW EXECUTE FUNCTION verificar_heranca_disjunta_pessoa();

DROP TRIGGER IF EXISTS trg_disjuncao_estagiario ON estagiario;
CREATE TRIGGER trg_disjuncao_estagiario
BEFORE INSERT OR UPDATE ON estagiario
FOR EACH ROW EXECUTE FUNCTION verificar_heranca_disjunta_pessoa();
"""


def run_seed(db: Session):
    # Instala as triggers de herança disjunta no PostgreSQL
    db.execute(text(DISJUNCAO_SQL))
    db.commit()

    # Verifica se já há dados semeados
    if db.query(models.Pessoa).count() > 0:
        return

    # 1. PESSOAS (3 Pacientes, 2 Profissionais, 2 Estagiários — CPFs disjuntos)
    pessoas = [
        # Pacientes
        models.Pessoa(
            cpf="11122233344",
            nome_completo="Maria Helena de Souza",
            data_nascimento=date(1958, 4, 12),
            sexo_biologico="Feminino",
            genero="Mulher Cis",
            rg="4589123-SDS/PE",
        ),
        models.Pessoa(
            cpf="22233344455",
            nome_completo="Severino Ramos da Silva",
            data_nascimento=date(1965, 9, 23),
            sexo_biologico="Masculino",
            genero="Homem Cis",
            rg="3216549-SDS/PE",
        ),
        models.Pessoa(
            cpf="33344455566",
            nome_completo="Ana Beatriz Cavalcanti",
            data_nascimento=date(1989, 11, 5),
            sexo_biologico="Feminino",
            genero="Mulher Cis",
            rg="7894561-SDS/PE",
        ),
        # Profissionais de Saúde
        models.Pessoa(
            cpf="44455566677",
            nome_completo="Dra. Camila Albuquerque Melo",
            data_nascimento=date(1982, 2, 18),
            sexo_biologico="Feminino",
            genero="Mulher Cis",
            rg="6549872-SDS/PE",
        ),
        models.Pessoa(
            cpf="55566677788",
            nome_completo="Dr. Roberto Vasconcelos Lira",
            data_nascimento=date(1976, 7, 30),
            sexo_biologico="Masculino",
            genero="Homem Cis",
            rg="5123789-SDS/PE",
        ),
        # Estagiários
        models.Pessoa(
            cpf="66677788899",
            nome_completo="Lucas Gabriel Monteiro",
            data_nascimento=date(2002, 5, 14),
            sexo_biologico="Masculino",
            genero="Homem Cis",
            rg="9871234-SDS/PE",
        ),
        models.Pessoa(
            cpf="77788899900",
            nome_completo="Juliana Ferreira Costa",
            data_nascimento=date(2003, 8, 21),
            sexo_biologico="Feminino",
            genero="Mulher Cis",
            rg="9982345-SDS/PE",
        ),
    ]
    db.add_all(pessoas)
    db.flush()

    # 2. PACIENTES
    pacientes = [
        models.Paciente(
            cpf="11122233344",
            cartao_sus="898001122334455",
            telefone="(81) 99811-2233",
            email="maria.helena@email.com",
            raca_cor="parda",
            estado_civil="viuvo",
            escolaridade="Ensino Médio Completo",
            ocupacao="Aposentada",
            faixa_renda_familiar="2 a 3 salários mínimos",
            possui_plano_saude=False,
            operadora_plano=None,
            endereco_logradouro="Rua Real da Torre",
            endereco_numero="410",
            endereco_complemento="Apto 102",
            endereco_bairro="Madalena",
            endereco_cidade="Recife",
            endereco_estado="PE",
            endereco_cep="50610-000",
            contato_emerg_nome="Fernanda de Souza (Filha)",
            contato_emerg_numero="(81) 99744-5566",
            contato_emerg_relacao="Filha",
        ),
        models.Paciente(
            cpf="22233344455",
            cartao_sus="898005566778899",
            telefone="(81) 98722-3344",
            email="severino.ramos@email.com",
            raca_cor="branca",
            estado_civil="casado",
            escolaridade="Ensino Fundamental Incompleto",
            ocupacao="Comerciante",
            faixa_renda_familiar="1 a 2 salários mínimos",
            possui_plano_saude=True,
            operadora_plano="Hapvida",
            endereco_logradouro="Av. Caxangá",
            endereco_numero="1820",
            endereco_complemento="Casa B",
            endereco_bairro="Cordeiro",
            endereco_cidade="Recife",
            endereco_estado="PE",
            endereco_cep="50721-000",
            contato_emerg_nome="Josefa da Silva",
            contato_emerg_numero="(81) 98611-0099",
            contato_emerg_relacao="Esposa",
        ),
        models.Paciente(
            cpf="33344455566",
            cartao_sus="898009988776655",
            telefone="(81) 99133-4455",
            email="ana.beatriz@email.com",
            raca_cor="preta",
            estado_civil="solteiro",
            escolaridade="Ensino Superior Completo",
            ocupacao="Professora",
            faixa_renda_familiar="3 a 5 salários mínimos",
            possui_plano_saude=True,
            operadora_plano="Unimed Recife",
            endereco_logradouro="Rua das Graças",
            endereco_numero="215",
            endereco_complemento="Apto 501",
            endereco_bairro="Graças",
            endereco_cidade="Recife",
            endereco_estado="PE",
            endereco_cep="52011-200",
            contato_emerg_nome="Marcos Cavalcanti",
            contato_emerg_numero="(81) 99222-8877",
            contato_emerg_relacao="Irmão",
        ),
    ]
    db.add_all(pacientes)

    # 3. PROFISSIONAIS DE SAÚDE
    profissionais = [
        models.ProfissionalDeSaude(
            cpf="44455566677",
            conselho_registro="CRF-PE",
            numero_registro="08452",
            especialidade_area="Farmácia Clínica e Atenção Farmacêutica",
            instituicao_vinculo_principal="Hospital das Clínicas UFPE",
        ),
        models.ProfissionalDeSaude(
            cpf="55566677788",
            conselho_registro="CRM-PE",
            numero_registro="14920",
            especialidade_area="Cardiologia e Clínica Médica",
            instituicao_vinculo_principal="Hospital das Clínicas UFPE",
        ),
    ]
    db.add_all(profissionais)

    # 4. ESTAGIÁRIOS
    estagiarios = [
        models.Estagiario(
            cpf="66677788899",
            telefone="(81) 99555-1212",
            instituicao_ensino="Universidade Federal de Pernambuco (UFPE)",
            curso_formacao="Farmácia",
        ),
        models.Estagiario(
            cpf="77788899900",
            telefone="(81) 99666-3434",
            instituicao_ensino="Universidade de Pernambuco (UPE)",
            curso_formacao="Enfermagem",
        ),
    ]
    db.add_all(estagiarios)
    db.flush()

    # 5. ESTABELECIMENTOS DE SAÚDE
    estabelecimentos = [
        models.EstabelecimentoDeSaude(
            nome="Hospital das Clínicas - UFPE (Ambulatório de Farmácia Clínica)",
            tipo_atendimento="publico",
            endereco_logradouro="Av. Prof. Moraes Rego",
            endereco_numero="1235",
            endereco_complemento="Bloco B",
            endereco_bairro="Cidade Universitária",
            endereco_cidade="Recife",
            endereco_estado="PE",
            endereco_cep="50670-901",
        ),
        models.EstabelecimentoDeSaude(
            nome="Clínica Integrada Cuidado Farmacêutico Recife",
            tipo_atendimento="privado",
            endereco_logradouro="Av. Agamenon Magalhães",
            endereco_numero="2900",
            endereco_complemento="Sala 804",
            endereco_bairro="Espinheiro",
            endereco_cidade="Recife",
            endereco_estado="PE",
            endereco_cep="52020-000",
        ),
    ]
    db.add_all(estabelecimentos)
    db.flush()

    # 6. ATENDIMENTOS (Antiga CONSULTA renomeada para ATENDIMENTO)
    atendimentos = [
        models.Atendimento(
            data_realizacao=datetime(2026, 10, 15, 9, 30),
            especialidade_medica="Farmácia Clínica - Revisão da Farmacoterapia",
            cpf_paciente="11122233344",
            cpf_profissional_resp="44455566677",
            cpf_estagiario="66677788899",
            id_estabelecimento=estabelecimentos[0].id_estabelecimento,
        ),
        models.Atendimento(
            data_realizacao=datetime(2026, 10, 22, 14, 0),
            especialidade_medica="Cardiologia e Ajuste Anti-hipertensivo",
            cpf_paciente="22233344455",
            cpf_profissional_resp="55566677788",
            cpf_estagiario="77788899900",
            id_estabelecimento=estabelecimentos[0].id_estabelecimento,
        ),
        models.Atendimento(
            data_realizacao=datetime(2026, 11, 5, 10, 15),
            especialidade_medica="Acompanhamento Farmacoterapêutico Ambulatorial",
            cpf_paciente="33344455566",
            cpf_profissional_resp="44455566677",
            cpf_estagiario=None,
            id_estabelecimento=estabelecimentos[1].id_estabelecimento,
        ),
    ]
    db.add_all(atendimentos)
    db.flush()

    # 7. CONSULTAS (Nova tabela de Histórico Clínico do Paciente, separada de RESULTADO_EXAME)
    consultas = [
        models.Consulta(
            cpf_paciente="11122233344",
            data_consulta=date(2026, 10, 15),
            resumo_historico="Paciente idosa com hipertensão arterial sistêmica e diabetes mellitus tipo 2 há 12 anos. Relata episódios leves de tontura matinal após uso de anti-hipertensivo em jejum.",
            observacoes="Orientada a administrar Losartana após o café da manhã e manter mapa residencial de pressão arterial.",
        ),
        models.Consulta(
            cpf_paciente="22233344455",
            data_consulta=date(2026, 10, 22),
            resumo_historico="Paciente com dislipidemia mista e hipertensão arterial. Refere automedicação eventual com anti-inflamatórios não esteroidais para lombalgia.",
            observacoes="Suspenso uso por conta própria de Ibuprofeno devido ao risco de elevação pressórica e sobrecarga renal.",
        ),
        models.Consulta(
            cpf_paciente="33344455566",
            data_consulta=date(2026, 11, 5),
            resumo_historico="Paciente com asma intermitente e hipotireoidismo controlado. Boa adesão ao uso de Levotiroxina em jejum.",
            observacoes="Manter esquema atual e repetir TSH/T4 livre em 90 dias.",
        ),
    ]
    db.add_all(consultas)
    db.flush()

    # 8. TIPOS DE PARÂMETRO CLÍNICO
    tipos_parametro = [
        models.TipoParametro(
            tipo_nome="Pressão Arterial Sistólica",
            unidade_medida="mmHg",
            faixa_referencia="90 - 129 mmHg",
            cpf_profissional_cadastrou="55566677788",
        ),
        models.TipoParametro(
            tipo_nome="Pressão Arterial Diastólica",
            unidade_medida="mmHg",
            faixa_referencia="60 - 84 mmHg",
            cpf_profissional_cadastrou="55566677788",
        ),
        models.TipoParametro(
            tipo_nome="Glicemia Capilar em Jejum",
            unidade_medida="mg/dL",
            faixa_referencia="70 - 99 mg/dL",
            cpf_profissional_cadastrou="44455566677",
        ),
        models.TipoParametro(
            tipo_nome="Frequência Cardíaca",
            unidade_medida="bpm",
            faixa_referencia="60 - 100 bpm",
            cpf_profissional_cadastrou="55566677788",
        ),
    ]
    db.add_all(tipos_parametro)
    db.flush()

    # 9. AGENDAMENTO DE MEDIÇÃO E VÍNCULO N:N COM TIPO_PARAMETRO
    agendamentos = [
        models.AgendamentoMedicao(
            data_hora_prevista=datetime(2026, 10, 15, 9, 45),
            status="realizado",
            observacoes_orientacoes="Aferição em repouso de 10 minutos e jejum de 8h para glicemia.",
            cpf_paciente="11122233344",
            cpf_profissional="44455566677",
        ),
        models.AgendamentoMedicao(
            data_hora_prevista=datetime(2026, 11, 25, 8, 30),
            status="pendente",
            observacoes_orientacoes="Retorno para reavaliação pressórica e glicêmica.",
            cpf_paciente="11122233344",
            cpf_profissional="44455566677",
        ),
        models.AgendamentoMedicao(
            data_hora_prevista=datetime(2026, 10, 22, 14, 15),
            status="realizado",
            observacoes_orientacoes="Controle de pressão arterial durante consulta cardiológica.",
            cpf_paciente="22233344455",
            cpf_profissional="55566677788",
        ),
    ]
    db.add_all(agendamentos)
    db.flush()

    ag_parametros = [
        models.AgendamentoTipoParametro(
            id_agendamento=agendamentos[0].id_agendamento,
            id_tipo_parametro=tipos_parametro[0].id_tipo_parametro,
        ),
        models.AgendamentoTipoParametro(
            id_agendamento=agendamentos[0].id_agendamento,
            id_tipo_parametro=tipos_parametro[2].id_tipo_parametro,
        ),
        models.AgendamentoTipoParametro(
            id_agendamento=agendamentos[1].id_agendamento,
            id_tipo_parametro=tipos_parametro[0].id_tipo_parametro,
        ),
        models.AgendamentoTipoParametro(
            id_agendamento=agendamentos[1].id_agendamento,
            id_tipo_parametro=tipos_parametro[2].id_tipo_parametro,
        ),
        models.AgendamentoTipoParametro(
            id_agendamento=agendamentos[2].id_agendamento,
            id_tipo_parametro=tipos_parametro[0].id_tipo_parametro,
        ),
        models.AgendamentoTipoParametro(
            id_agendamento=agendamentos[2].id_agendamento,
            id_tipo_parametro=tipos_parametro[1].id_tipo_parametro,
        ),
    ]
    db.add_all(ag_parametros)
    db.flush()

    # 10. MEDIÇÕES CLÍNICAS (com FK id_atendimento atualizada)
    medicoes = [
        models.MedicaoClinica(
            valor="138",
            data_hora=datetime(2026, 10, 15, 9, 50),
            cpf_paciente="11122233344",
            id_tipo_parametro=tipos_parametro[0].id_tipo_parametro,
            id_agendamento=agendamentos[0].id_agendamento,
            id_atendimento=atendimentos[0].id_atendimento,
        ),
        models.MedicaoClinica(
            valor="114",
            data_hora=datetime(2026, 10, 15, 9, 52),
            cpf_paciente="11122233344",
            id_tipo_parametro=tipos_parametro[2].id_tipo_parametro,
            id_agendamento=agendamentos[0].id_agendamento,
            id_atendimento=atendimentos[0].id_atendimento,
        ),
        models.MedicaoClinica(
            valor="145",
            data_hora=datetime(2026, 10, 22, 14, 20),
            cpf_paciente="22233344455",
            id_tipo_parametro=tipos_parametro[0].id_tipo_parametro,
            id_agendamento=agendamentos[2].id_agendamento,
            id_atendimento=atendimentos[1].id_atendimento,
        ),
        models.MedicaoClinica(
            valor="92",
            data_hora=datetime(2026, 10, 22, 14, 20),
            cpf_paciente="22233344455",
            id_tipo_parametro=tipos_parametro[1].id_tipo_parametro,
            id_agendamento=agendamentos[2].id_agendamento,
            id_atendimento=atendimentos[1].id_atendimento,
        ),
    ]
    db.add_all(medicoes)
    db.flush()

    # 11. MEDICAMENTOS
    medicamentos = [
        models.Medicamento(nome_medicamento="Losartana Potássica 50mg"),
        models.Medicamento(nome_medicamento="Cloridrato de Metformina 850mg"),
        models.Medicamento(nome_medicamento="Sinvastatina 20mg"),
        models.Medicamento(nome_medicamento="Ibuprofeno 600mg"),
        models.Medicamento(nome_medicamento="Levotiroxina Sódica 50mcg"),
        models.Medicamento(nome_medicamento="Dipirona Monoidratada 500mg"),
    ]
    db.add_all(medicamentos)
    db.flush()

    # 12. USO_MEDICAMENTO (Associativa N:N com PK Composta: cpf_paciente, id_medicamento, data_inicio)
    usos = [
        models.UsoMedicamento(
            cpf_paciente="11122233344",
            id_medicamento=medicamentos[0].id_medicamento,
            data_inicio=date(2025, 3, 10),
            dose_prescrita="50 mg",
            forma_farmaceutica="Comprimido revestido",
            via_administracao="Oral",
            frequencia_uso="12 em 12 horas",
            instrucoes_adicionais="Tomar após as refeições principais.",
            origem_uso="prescrito",
            data_termino=None,
        ),
        models.UsoMedicamento(
            cpf_paciente="11122233344",
            id_medicamento=medicamentos[1].id_medicamento,
            data_inicio=date(2025, 6, 1),
            dose_prescrita="850 mg",
            forma_farmaceutica="Comprimido",
            via_administracao="Oral",
            frequencia_uso="2 vezes ao dia (almoço e jantar)",
            instrucoes_adicionais="Ingerir junto com alimentos para reduzir desconforto gástrico.",
            origem_uso="prescrito",
            data_termino=None,
        ),
        models.UsoMedicamento(
            cpf_paciente="22233344455",
            id_medicamento=medicamentos[2].id_medicamento,
            data_inicio=date(2026, 1, 15),
            dose_prescrita="20 mg",
            forma_farmaceutica="Comprimido",
            via_administracao="Oral",
            frequencia_uso="1 vez ao dia (à noite)",
            instrucoes_adicionais="Administrar preferencialmente antes de dormir.",
            origem_uso="prescrito",
            data_termino=None,
        ),
        models.UsoMedicamento(
            cpf_paciente="22233344455",
            id_medicamento=medicamentos[3].id_medicamento,
            data_inicio=date(2026, 10, 1),
            dose_prescrita="600 mg",
            forma_farmaceutica="Comprimido",
            via_administracao="Oral",
            frequencia_uso="8 em 8 horas quando dor lombar",
            instrucoes_adicionais="Descontinuado após orientação farmacêutica devido à hipertensão.",
            origem_uso="conta_propria",
            data_termino=date(2026, 10, 22),
        ),
        models.UsoMedicamento(
            cpf_paciente="33344455566",
            id_medicamento=medicamentos[4].id_medicamento,
            data_inicio=date(2024, 8, 20),
            dose_prescrita="50 mcg",
            forma_farmaceutica="Comprimido",
            via_administracao="Oral",
            frequencia_uso="1 vez ao dia em jejum",
            instrucoes_adicionais="Aguardar 30 minutos antes do café da manhã.",
            origem_uso="prescrito",
            data_termino=None,
        ),
    ]
    db.add_all(usos)

    # 13. REAÇÕES ALÉRGICAS
    reacoes = [
        models.ReacaoAlergica(
            descricao_reacao="Urticária leve e prurido cutâneo generalizado após uso de Dipirona.",
            data_ocorrencia=date(2023, 5, 18),
            cpf_paciente="11122233344",
            id_medicamento=medicamentos[5].id_medicamento,
        ),
        models.ReacaoAlergica(
            descricao_reacao="Edema palpebral discreto desencadeado por anti-inflamatórios não esteroidais.",
            data_ocorrencia=date(2026, 10, 10),
            cpf_paciente="22233344455",
            id_medicamento=medicamentos[3].id_medicamento,
        ),
    ]
    db.add_all(reacoes)

    # 14. CONDIÇÕES DE SAÚDE E CONDIÇÕES DO PACIENTE
    condicoes = [
        models.CondicaoDeSaude(
            nome_condicao="Hipertensão Arterial Sistêmica (HAS)",
            natureza="cronica",
        ),
        models.CondicaoDeSaude(
            nome_condicao="Diabetes Mellitus Tipo 2 (DM2)",
            natureza="cronica",
        ),
        models.CondicaoDeSaude(
            nome_condicao="Dislipidemia Mista",
            natureza="cronica",
        ),
        models.CondicaoDeSaude(
            nome_condicao="Lombalgia Mecânica Aguda",
            natureza="aguda",
        ),
        models.CondicaoDeSaude(
            nome_condicao="Hipotireoidismo Primário",
            natureza="cronica",
        ),
    ]
    db.add_all(condicoes)
    db.flush()

    condicoes_paciente = [
        models.CondicaoDoPaciente(
            data_inicio_sintomas_diagnostico=date(2014, 2, 10),
            cpf_paciente="11122233344",
            id_condicao=condicoes[0].id_condicao,
        ),
        models.CondicaoDoPaciente(
            data_inicio_sintomas_diagnostico=date(2016, 7, 22),
            cpf_paciente="11122233344",
            id_condicao=condicoes[1].id_condicao,
        ),
        models.CondicaoDoPaciente(
            data_inicio_sintomas_diagnostico=date(2020, 11, 3),
            cpf_paciente="22233344455",
            id_condicao=condicoes[2].id_condicao,
        ),
        models.CondicaoDoPaciente(
            data_inicio_sintomas_diagnostico=date(2026, 9, 28),
            cpf_paciente="22233344455",
            id_condicao=condicoes[3].id_condicao,
        ),
        models.CondicaoDoPaciente(
            data_inicio_sintomas_diagnostico=date(2024, 8, 1),
            cpf_paciente="33344455566",
            id_condicao=condicoes[4].id_condicao,
        ),
    ]
    db.add_all(condicoes_paciente)

    # 15. RESULTADOS DE EXAME (Separados de CONSULTA)
    exames = [
        models.ResultadoExame(
            resultado_textual="Hemoglobina Glicada (HbA1c): 6,8% | Glicemia de Jejum: 112 mg/dL | Creatinina Sérica: 0,9 mg/dL",
            cpf_paciente="11122233344",
        ),
        models.ResultadoExame(
            resultado_textual="Colesterol Total: 228 mg/dL | LDL-c: 142 mg/dL | HDL-c: 44 mg/dL | Triglicerídeos: 210 mg/dL",
            cpf_paciente="22233344455",
        ),
        models.ResultadoExame(
            resultado_textual="TSH Ultra-sensível: 2,4 mUI/L (Ref: 0,4 - 4,5) | T4 Livre: 1,2 ng/dL",
            cpf_paciente="33344455566",
        ),
    ]
    db.add_all(exames)

    db.commit()
