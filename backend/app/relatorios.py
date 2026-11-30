"""
Consultas (relatórios) sobre o banco de dados — Etapa 4.

Cada relatório é uma consulta SQL escrita explicitamente (JOINs, agregações,
subconsultas, DISTINCT ON, STRING_AGG etc.) e executada via SQLAlchemy `text()`.
O SQL de cada consulta também é devolvido pela API para ser exibido no frontend.
"""

from enum import Enum
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from .database import get_db

router = APIRouter(prefix="/relatorios", tags=["16. Consultas e Relatórios"])

# Filtro opcional por paciente reutilizado nas consultas que o aceitam.
# O CAST é necessário para o PostgreSQL inferir o tipo quando o parâmetro é NULL.
FILTRO_PACIENTE = "(CAST(:cpf_paciente AS VARCHAR) IS NULL OR {col} = :cpf_paciente)"

RELATORIOS = {
    "medicamentos-em-uso": {
        "titulo": "Medicamentos em uso por paciente",
        "descricao": (
            "Lista os medicamentos que cada paciente está usando atualmente "
            "(sem data de término ou com término futuro), com dose, frequência e origem do uso."
        ),
        "filtra_paciente": True,
        "sql": f"""
SELECT pe.nome_completo        AS paciente,
       u.cpf_paciente,
       m.nome_medicamento      AS medicamento,
       u.dose_prescrita,
       u.frequencia_uso,
       u.via_administracao,
       u.origem_uso,
       u.data_inicio,
       u.data_termino
FROM uso_medicamento u
JOIN paciente    pa ON pa.cpf = u.cpf_paciente
JOIN pessoa      pe ON pe.cpf = pa.cpf
JOIN medicamento m  ON m.id_medicamento = u.id_medicamento
WHERE (u.data_termino IS NULL OR u.data_termino >= CURRENT_DATE)
  AND {FILTRO_PACIENTE.format(col="u.cpf_paciente")}
ORDER BY pe.nome_completo, u.data_inicio DESC
""",
    },
    "alertas-alergia": {
        "titulo": "Alerta: uso de medicamento com reação alérgica registrada",
        "descricao": (
            "Cruza USO_MEDICAMENTO com REACAO_ALERGICA para encontrar pacientes que "
            "estão usando um medicamento ao qual já tiveram reação alérgica."
        ),
        "filtra_paciente": True,
        "sql": f"""
SELECT pe.nome_completo   AS paciente,
       u.cpf_paciente,
       m.nome_medicamento AS medicamento,
       r.descricao_reacao,
       r.data_ocorrencia  AS data_reacao,
       u.data_inicio      AS em_uso_desde,
       u.origem_uso
FROM uso_medicamento u
JOIN reacao_alergica r ON r.cpf_paciente   = u.cpf_paciente
                      AND r.id_medicamento = u.id_medicamento
JOIN medicamento m     ON m.id_medicamento = u.id_medicamento
JOIN pessoa pe         ON pe.cpf = u.cpf_paciente
WHERE (u.data_termino IS NULL OR u.data_termino >= CURRENT_DATE)
  AND {FILTRO_PACIENTE.format(col="u.cpf_paciente")}
ORDER BY pe.nome_completo, m.nome_medicamento
""",
    },
    "perfil-pacientes": {
        "titulo": "Perfil farmacoterapêutico dos pacientes",
        "descricao": (
            "Para cada paciente: idade, número de condições crônicas, medicamentos ativos, "
            "reações alérgicas, data do último atendimento e indicação de polifarmácia "
            "(5 ou mais medicamentos em uso)."
        ),
        "filtra_paciente": True,
        "sql": f"""
SELECT perfil.*,
       CASE WHEN perfil.medicamentos_ativos >= 5 THEN 'sim' ELSE 'não' END AS polifarmacia
FROM (
    SELECT pe.nome_completo AS paciente,
           pa.cpf,
           DATE_PART('year', AGE(pe.data_nascimento))::int AS idade,
           (SELECT COUNT(*)
              FROM condicao_do_paciente cp
              JOIN condicao_de_saude cs ON cs.id_condicao = cp.id_condicao
             WHERE cp.cpf_paciente = pa.cpf
               AND cs.natureza = 'cronica')                   AS condicoes_cronicas,
           (SELECT COUNT(*)
              FROM uso_medicamento u
             WHERE u.cpf_paciente = pa.cpf
               AND (u.data_termino IS NULL OR u.data_termino >= CURRENT_DATE)) AS medicamentos_ativos,
           (SELECT COUNT(*)
              FROM reacao_alergica r
             WHERE r.cpf_paciente = pa.cpf)                   AS reacoes_alergicas,
           (SELECT MAX(a.data_realizacao)
              FROM atendimento a
             WHERE a.cpf_paciente = pa.cpf)                   AS ultimo_atendimento
    FROM paciente pa
    JOIN pessoa pe ON pe.cpf = pa.cpf
    WHERE {FILTRO_PACIENTE.format(col="pa.cpf")}
) AS perfil
ORDER BY perfil.medicamentos_ativos DESC, perfil.paciente
""",
    },
    "ultimas-medicoes": {
        "titulo": "Última medição de cada parâmetro por paciente",
        "descricao": (
            "Usa DISTINCT ON para trazer apenas a medição mais recente de cada "
            "tipo de parâmetro para cada paciente, junto da faixa de referência."
        ),
        "filtra_paciente": True,
        "sql": f"""
SELECT DISTINCT ON (mc.cpf_paciente, mc.id_tipo_parametro)
       pe.nome_completo   AS paciente,
       mc.cpf_paciente,
       tp.tipo_nome       AS parametro,
       mc.valor,
       tp.unidade_medida,
       tp.faixa_referencia,
       mc.data_hora       AS medido_em
FROM medicao_clinica mc
JOIN tipo_parametro tp ON tp.id_tipo_parametro = mc.id_tipo_parametro
JOIN pessoa pe         ON pe.cpf = mc.cpf_paciente
WHERE {FILTRO_PACIENTE.format(col="mc.cpf_paciente")}
ORDER BY mc.cpf_paciente, mc.id_tipo_parametro, mc.data_hora DESC
""",
    },
    "agendamentos-pendentes": {
        "titulo": "Agendamentos de medição pendentes",
        "descricao": (
            "Agendamentos com status 'pendente', com os parâmetros a medir agregados "
            "(STRING_AGG sobre a tabela N:N) e indicação de atraso."
        ),
        "filtra_paciente": True,
        "sql": f"""
SELECT ag.id_agendamento,
       ag.data_hora_prevista,
       CASE WHEN ag.data_hora_prevista < NOW() THEN 'sim' ELSE 'não' END AS atrasado,
       pac.nome_completo  AS paciente,
       prof.nome_completo AS profissional,
       STRING_AGG(tp.tipo_nome, ', ' ORDER BY tp.tipo_nome) AS parametros,
       ag.observacoes_orientacoes
FROM agendamento_medicao ag
JOIN pessoa pac  ON pac.cpf  = ag.cpf_paciente
JOIN pessoa prof ON prof.cpf = ag.cpf_profissional
LEFT JOIN agendamento_tipo_parametro atp ON atp.id_agendamento   = ag.id_agendamento
LEFT JOIN tipo_parametro tp              ON tp.id_tipo_parametro = atp.id_tipo_parametro
WHERE ag.status = 'pendente'
  AND {FILTRO_PACIENTE.format(col="ag.cpf_paciente")}
GROUP BY ag.id_agendamento, pac.nome_completo, prof.nome_completo
ORDER BY ag.data_hora_prevista
""",
    },
    "atendimentos-por-estabelecimento": {
        "titulo": "Atendimentos por estabelecimento",
        "descricao": (
            "Agrupa os atendimentos por estabelecimento de saúde (LEFT JOIN, para incluir "
            "estabelecimentos sem atendimentos), com pacientes distintos e participação de estagiários."
        ),
        "filtra_paciente": False,
        "sql": """
SELECT e.nome                              AS estabelecimento,
       e.tipo_atendimento,
       e.endereco_cidade                   AS cidade,
       COUNT(a.id_atendimento)             AS total_atendimentos,
       COUNT(DISTINCT a.cpf_paciente)      AS pacientes_distintos,
       COUNT(a.cpf_estagiario)             AS com_estagiario,
       MAX(a.data_realizacao)              AS ultimo_atendimento
FROM estabelecimento_de_saude e
LEFT JOIN atendimento a ON a.id_estabelecimento = e.id_estabelecimento
GROUP BY e.id_estabelecimento, e.nome, e.tipo_atendimento, e.endereco_cidade
ORDER BY total_atendimentos DESC, e.nome
""",
    },
    "atividade-profissionais": {
        "titulo": "Atividade dos profissionais de saúde",
        "descricao": (
            "Para cada profissional: atendimentos realizados, pacientes distintos atendidos, "
            "agendamentos (total e pendentes) e tipos de parâmetro que cadastrou."
        ),
        "filtra_paciente": False,
        "sql": """
SELECT pe.nome_completo AS profissional,
       ps.conselho_registro || ' ' || ps.numero_registro AS registro,
       ps.especialidade_area,
       (SELECT COUNT(*) FROM atendimento a
         WHERE a.cpf_profissional_resp = ps.cpf)                    AS atendimentos,
       (SELECT COUNT(DISTINCT a.cpf_paciente) FROM atendimento a
         WHERE a.cpf_profissional_resp = ps.cpf)                    AS pacientes_atendidos,
       (SELECT COUNT(*) FROM agendamento_medicao ag
         WHERE ag.cpf_profissional = ps.cpf)                        AS agendamentos,
       (SELECT COUNT(*) FROM agendamento_medicao ag
         WHERE ag.cpf_profissional = ps.cpf AND ag.status = 'pendente') AS agendamentos_pendentes,
       (SELECT COUNT(*) FROM tipo_parametro tp
         WHERE tp.cpf_profissional_cadastrou = ps.cpf)              AS parametros_cadastrados
FROM profissional_de_saude ps
JOIN pessoa pe ON pe.cpf = ps.cpf
ORDER BY atendimentos DESC, pe.nome_completo
""",
    },
}

RelatorioId = Enum("RelatorioId", {k.replace("-", "_"): k for k in RELATORIOS}, type=str)


def _metadados(rid: str) -> dict:
    r = RELATORIOS[rid]
    return {
        "id": rid,
        "titulo": r["titulo"],
        "descricao": r["descricao"],
        "filtra_paciente": r["filtra_paciente"],
        "sql": r["sql"].strip(),
    }


@router.get("", summary="Listar consultas disponíveis")
def listar_relatorios():
    return [_metadados(rid) for rid in RELATORIOS]


@router.get("/{relatorio_id}", summary="Executar uma consulta")
def executar_relatorio(
    relatorio_id: RelatorioId,
    cpf_paciente: Optional[str] = Query(
        None,
        min_length=11,
        max_length=11,
        description="Filtra pelo paciente (somente nas consultas que aceitam esse filtro).",
    ),
    db: Session = Depends(get_db),
):
    rid = relatorio_id.value
    rel = RELATORIOS[rid]
    if cpf_paciente and not rel["filtra_paciente"]:
        raise HTTPException(
            status_code=400,
            detail="Esta consulta não aceita filtro por paciente.",
        )
    params = {"cpf_paciente": cpf_paciente} if rel["filtra_paciente"] else {}
    result = db.execute(text(rel["sql"]), params)
    colunas = list(result.keys())
    linhas = [dict(row) for row in result.mappings().all()]
    return {**_metadados(rid), "colunas": colunas, "linhas": linhas}
