from contextlib import asynccontextmanager
from datetime import date
from typing import List
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError, DBAPIError
from sqlalchemy.orm import Session

from . import models, schemas
from .database import Base, SessionLocal, engine, get_db
from .relatorios import router as relatorios_router
from .seed import run_seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        run_seed(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="Sistema de Acompanhamento Farmacoterapêutico - Grupo 5",
    description=(
        "API RESTful completa (Etapas 3 e 4 - Banco de Dados CIn/UFPE, Prof. Flavio Arthur Oliveira Santos). "
        "Inclui todas as correções da revisão da Etapa 2: tabela ATENDIMENTO, nova tabela CONSULTA (histórico clínico), "
        "USO_MEDICAMENTO associativa N:N com PK composta (cpf_paciente, id_medicamento, data_inicio), "
        "herança disjunta de PESSOA, ON DELETE RESTRICT, UNIQUE(conselho_registro, numero_registro) e restrições CHECK."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(relatorios_router)


def handle_db_error(db: Session, exc: Exception):
    db.rollback()
    msg = str(getattr(exc, "orig", exc))
    if "RESTRICT" in msg or "foreign key constraint" in msg or "still referenced" in msg or "violates foreign key" in msg:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Violação de integridade referencial (ON DELETE RESTRICT / FK): {msg}",
        )
    if "uq_profissional_conselho_numero" in msg or "unique constraint" in msg or "duplicate key" in msg:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Registro duplicado (violação de PK ou UNIQUE): {msg}",
        )
    if "herança disjunta" in msg:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg,
        )
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Erro de integridade no banco de dados: {msg}",
    )


def ensure_pessoa(
    db: Session,
    cpf: str,
    nome_completo: str | None,
    data_nascimento: date | None,
    sexo_biologico: str | None,
    genero: str | None,
    rg: str | None,
):
    pessoa = db.query(models.Pessoa).filter(models.Pessoa.cpf == cpf).first()
    if not pessoa:
        if not nome_completo or not data_nascimento or not sexo_biologico:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CPF não encontrado em PESSOA. Informe nome_completo, data_nascimento e sexo_biologico para cadastrar automaticamente.",
            )
        pessoa = models.Pessoa(
            cpf=cpf,
            nome_completo=nome_completo,
            data_nascimento=data_nascimento,
            sexo_biologico=sexo_biologico,
            genero=genero,
            rg=rg,
        )
        db.add(pessoa)
        db.flush()
    else:
        if nome_completo is not None:
            pessoa.nome_completo = nome_completo
        if data_nascimento is not None:
            pessoa.data_nascimento = data_nascimento
        if sexo_biologico is not None:
            pessoa.sexo_biologico = sexo_biologico
        if genero is not None:
            pessoa.genero = genero
        if rg is not None:
            pessoa.rg = rg
        db.flush()
    return pessoa


def check_disjoint_role(db: Session, cpf: str, target_role: str):
    if target_role != "paciente":
        if db.query(models.Paciente).filter(models.Paciente.cpf == cpf).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Violação de herança disjunta de PESSOA: o CPF {cpf} já está cadastrado como PACIENTE.",
            )
    if target_role != "profissional":
        if (
            db.query(models.ProfissionalDeSaude)
            .filter(models.ProfissionalDeSaude.cpf == cpf)
            .first()
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Violação de herança disjunta de PESSOA: o CPF {cpf} já está cadastrado como PROFISSIONAL_DE_SAUDE.",
            )
    if target_role != "estagiario":
        if db.query(models.Estagiario).filter(models.Estagiario.cpf == cpf).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Violação de herança disjunta de PESSOA: o CPF {cpf} já está cadastrado como ESTAGIARIO.",
            )


def remover_pessoa_do_subtipo(db: Session, cpf: str):
    """
    Como a especialização de PESSOA é disjunta, ao remover o único subtipo
    (PACIENTE, PROFISSIONAL_DE_SAUDE ou ESTAGIARIO) a linha em PESSOA ficaria
    órfã. Ela é removida na mesma transação do subtipo.
    """
    db.flush()
    db.query(models.Pessoa).filter(models.Pessoa.cpf == cpf).delete(
        synchronize_session=False
    )


# =========================================================
# DASHBOARD / RESUMO
# =========================================================
@app.get("/resumo", tags=["Dashboard"])
def obter_resumo(db: Session = Depends(get_db)):
    return {
        "pessoas": db.query(models.Pessoa).count(),
        "pacientes": db.query(models.Paciente).count(),
        "profissionais": db.query(models.ProfissionalDeSaude).count(),
        "estagiarios": db.query(models.Estagiario).count(),
        "estabelecimentos": db.query(models.EstabelecimentoDeSaude).count(),
        "atendimentos": db.query(models.Atendimento).count(),
        "consultas_historico": db.query(models.Consulta).count(),
        "agendamentos": db.query(models.AgendamentoMedicao).count(),
        "medicoes_clinicas": db.query(models.MedicaoClinica).count(),
        "medicamentos": db.query(models.Medicamento).count(),
        "usos_medicamento": db.query(models.UsoMedicamento).count(),
        "reacoes_alergicas": db.query(models.ReacaoAlergica).count(),
        "condicoes_saude": db.query(models.CondicaoDeSaude).count(),
        "resultados_exame": db.query(models.ResultadoExame).count(),
    }


# =========================================================
# 1. PESSOA
# =========================================================
@app.get("/pessoas", response_model=List[schemas.PessoaOut], tags=["1. Pessoas"])
def listar_pessoas(db: Session = Depends(get_db)):
    return db.query(models.Pessoa).order_by(models.Pessoa.nome_completo).all()


@app.get("/pessoas/{cpf}", response_model=schemas.PessoaOut, tags=["1. Pessoas"])
def obter_pessoa(cpf: str, db: Session = Depends(get_db)):
    obj = db.query(models.Pessoa).filter(models.Pessoa.cpf == cpf).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada.")
    return obj


@app.post(
    "/pessoas",
    response_model=schemas.PessoaOut,
    status_code=status.HTTP_201_CREATED,
    tags=["1. Pessoas"],
)
def criar_pessoa(payload: schemas.PessoaCreate, db: Session = Depends(get_db)):
    try:
        obj = models.Pessoa(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put("/pessoas/{cpf}", response_model=schemas.PessoaOut, tags=["1. Pessoas"])
def atualizar_pessoa(
    cpf: str, payload: schemas.PessoaUpdate, db: Session = Depends(get_db)
):
    obj = db.query(models.Pessoa).filter(models.Pessoa.cpf == cpf).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada.")
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/pessoas/{cpf}", tags=["1. Pessoas"])
def deletar_pessoa(cpf: str, db: Session = Depends(get_db)):
    obj = db.query(models.Pessoa).filter(models.Pessoa.cpf == cpf).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Pessoa não encontrada.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Pessoa {cpf} removida com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 2. PACIENTE (Herança Disjunta de PESSOA)
# =========================================================
def serialize_paciente(p: models.Paciente) -> schemas.PacienteOut:
    data = {
        c.name: getattr(p, c.name) for c in models.Paciente.__table__.columns
    }
    if p.pessoa:
        data["nome_completo"] = p.pessoa.nome_completo
        data["data_nascimento"] = p.pessoa.data_nascimento
        data["sexo_biologico"] = p.pessoa.sexo_biologico
        data["genero"] = p.pessoa.genero
        data["rg"] = p.pessoa.rg
    return schemas.PacienteOut(**data)


@app.get("/pacientes", response_model=List[schemas.PacienteOut], tags=["2. Pacientes"])
def listar_pacientes(db: Session = Depends(get_db)):
    pacientes = db.query(models.Paciente).all()
    return [serialize_paciente(p) for p in pacientes]


@app.get(
    "/pacientes/{cpf}", response_model=schemas.PacienteOut, tags=["2. Pacientes"]
)
def obter_paciente(cpf: str, db: Session = Depends(get_db)):
    p = db.query(models.Paciente).filter(models.Paciente.cpf == cpf).first()
    if not p:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    return serialize_paciente(p)


@app.post(
    "/pacientes",
    response_model=schemas.PacienteOut,
    status_code=status.HTTP_201_CREATED,
    tags=["2. Pacientes"],
)
def criar_paciente(payload: schemas.PacienteCreate, db: Session = Depends(get_db)):
    check_disjoint_role(db, payload.cpf, "paciente")
    if db.query(models.Paciente).filter(models.Paciente.cpf == payload.cpf).first():
        raise HTTPException(
            status_code=409, detail=f"Paciente com CPF {payload.cpf} já existe."
        )
    try:
        ensure_pessoa(
            db,
            cpf=payload.cpf,
            nome_completo=payload.nome_completo,
            data_nascimento=payload.data_nascimento,
            sexo_biologico=payload.sexo_biologico,
            genero=payload.genero,
            rg=payload.rg,
        )
        pac_data = payload.model_dump(
            exclude={
                "nome_completo",
                "data_nascimento",
                "sexo_biologico",
                "genero",
                "rg",
            }
        )
        pac = models.Paciente(**pac_data)
        db.add(pac)
        db.commit()
        db.refresh(pac)
        return serialize_paciente(pac)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/pacientes/{cpf}", response_model=schemas.PacienteOut, tags=["2. Pacientes"]
)
def atualizar_paciente(
    cpf: str, payload: schemas.PacienteUpdate, db: Session = Depends(get_db)
):
    pac = db.query(models.Paciente).filter(models.Paciente.cpf == cpf).first()
    if not pac:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    try:
        ensure_pessoa(
            db,
            cpf=cpf,
            nome_completo=payload.nome_completo,
            data_nascimento=payload.data_nascimento,
            sexo_biologico=payload.sexo_biologico,
            genero=payload.genero,
            rg=payload.rg,
        )
        pac_data = payload.model_dump(
            exclude={
                "nome_completo",
                "data_nascimento",
                "sexo_biologico",
                "genero",
                "rg",
            }
        )
        for k, v in pac_data.items():
            setattr(pac, k, v)
        db.commit()
        db.refresh(pac)
        return serialize_paciente(pac)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/pacientes/{cpf}", tags=["2. Pacientes"])
def deletar_paciente(cpf: str, db: Session = Depends(get_db)):
    pac = db.query(models.Paciente).filter(models.Paciente.cpf == cpf).first()
    if not pac:
        raise HTTPException(status_code=404, detail="Paciente não encontrado.")
    try:
        db.delete(pac)
        remover_pessoa_do_subtipo(db, cpf)
        db.commit()
        return {"mensagem": f"Paciente {cpf} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 3. PROFISSIONAL_DE_SAUDE (Herança Disjunta + UNIQUE conselho+numero)
# =========================================================
def serialize_profissional(p: models.ProfissionalDeSaude) -> schemas.ProfissionalOut:
    data = {
        c.name: getattr(p, c.name)
        for c in models.ProfissionalDeSaude.__table__.columns
    }
    if p.pessoa:
        data["nome_completo"] = p.pessoa.nome_completo
        data["data_nascimento"] = p.pessoa.data_nascimento
        data["sexo_biologico"] = p.pessoa.sexo_biologico
        data["genero"] = p.pessoa.genero
        data["rg"] = p.pessoa.rg
    return schemas.ProfissionalOut(**data)


@app.get(
    "/profissionais",
    response_model=List[schemas.ProfissionalOut],
    tags=["3. Profissionais de Saúde"],
)
def listar_profissionais(db: Session = Depends(get_db)):
    profs = db.query(models.ProfissionalDeSaude).all()
    return [serialize_profissional(p) for p in profs]


@app.get(
    "/profissionais/{cpf}",
    response_model=schemas.ProfissionalOut,
    tags=["3. Profissionais de Saúde"],
)
def obter_profissional(cpf: str, db: Session = Depends(get_db)):
    p = (
        db.query(models.ProfissionalDeSaude)
        .filter(models.ProfissionalDeSaude.cpf == cpf)
        .first()
    )
    if not p:
        raise HTTPException(
            status_code=404, detail="Profissional de saúde não encontrado."
        )
    return serialize_profissional(p)


@app.post(
    "/profissionais",
    response_model=schemas.ProfissionalOut,
    status_code=status.HTTP_201_CREATED,
    tags=["3. Profissionais de Saúde"],
)
def criar_profissional(
    payload: schemas.ProfissionalCreate, db: Session = Depends(get_db)
):
    check_disjoint_role(db, payload.cpf, "profissional")
    if (
        db.query(models.ProfissionalDeSaude)
        .filter(models.ProfissionalDeSaude.cpf == payload.cpf)
        .first()
    ):
        raise HTTPException(
            status_code=409,
            detail=f"Profissional com CPF {payload.cpf} já está cadastrado.",
        )
    try:
        ensure_pessoa(
            db,
            cpf=payload.cpf,
            nome_completo=payload.nome_completo,
            data_nascimento=payload.data_nascimento,
            sexo_biologico=payload.sexo_biologico,
            genero=payload.genero,
            rg=payload.rg,
        )
        prof_data = payload.model_dump(
            exclude={
                "nome_completo",
                "data_nascimento",
                "sexo_biologico",
                "genero",
                "rg",
            }
        )
        prof = models.ProfissionalDeSaude(**prof_data)
        db.add(prof)
        db.commit()
        db.refresh(prof)
        return serialize_profissional(prof)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/profissionais/{cpf}",
    response_model=schemas.ProfissionalOut,
    tags=["3. Profissionais de Saúde"],
)
def atualizar_profissional(
    cpf: str, payload: schemas.ProfissionalUpdate, db: Session = Depends(get_db)
):
    prof = (
        db.query(models.ProfissionalDeSaude)
        .filter(models.ProfissionalDeSaude.cpf == cpf)
        .first()
    )
    if not prof:
        raise HTTPException(
            status_code=404, detail="Profissional de saúde não encontrado."
        )
    try:
        ensure_pessoa(
            db,
            cpf=cpf,
            nome_completo=payload.nome_completo,
            data_nascimento=payload.data_nascimento,
            sexo_biologico=payload.sexo_biologico,
            genero=payload.genero,
            rg=payload.rg,
        )
        prof_data = payload.model_dump(
            exclude={
                "nome_completo",
                "data_nascimento",
                "sexo_biologico",
                "genero",
                "rg",
            }
        )
        for k, v in prof_data.items():
            setattr(prof, k, v)
        db.commit()
        db.refresh(prof)
        return serialize_profissional(prof)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/profissionais/{cpf}", tags=["3. Profissionais de Saúde"])
def deletar_profissional(cpf: str, db: Session = Depends(get_db)):
    prof = (
        db.query(models.ProfissionalDeSaude)
        .filter(models.ProfissionalDeSaude.cpf == cpf)
        .first()
    )
    if not prof:
        raise HTTPException(
            status_code=404, detail="Profissional de saúde não encontrado."
        )
    try:
        db.delete(prof)
        remover_pessoa_do_subtipo(db, cpf)
        db.commit()
        return {"mensagem": f"Profissional {cpf} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 4. ESTAGIARIO (Herança Disjunta de PESSOA)
# =========================================================
def serialize_estagiario(e: models.Estagiario) -> schemas.EstagiarioOut:
    data = {
        c.name: getattr(e, c.name) for c in models.Estagiario.__table__.columns
    }
    if e.pessoa:
        data["nome_completo"] = e.pessoa.nome_completo
        data["data_nascimento"] = e.pessoa.data_nascimento
        data["sexo_biologico"] = e.pessoa.sexo_biologico
        data["genero"] = e.pessoa.genero
        data["rg"] = e.pessoa.rg
    return schemas.EstagiarioOut(**data)


@app.get(
    "/estagiarios",
    response_model=List[schemas.EstagiarioOut],
    tags=["4. Estagiários"],
)
def listar_estagiarios(db: Session = Depends(get_db)):
    ests = db.query(models.Estagiario).all()
    return [serialize_estagiario(e) for e in ests]


@app.get(
    "/estagiarios/{cpf}",
    response_model=schemas.EstagiarioOut,
    tags=["4. Estagiários"],
)
def obter_estagiario(cpf: str, db: Session = Depends(get_db)):
    est = db.query(models.Estagiario).filter(models.Estagiario.cpf == cpf).first()
    if not est:
        raise HTTPException(status_code=404, detail="Estagiário não encontrado.")
    return serialize_estagiario(est)


@app.post(
    "/estagiarios",
    response_model=schemas.EstagiarioOut,
    status_code=status.HTTP_201_CREATED,
    tags=["4. Estagiários"],
)
def criar_estagiario(
    payload: schemas.EstagiarioCreate, db: Session = Depends(get_db)
):
    check_disjoint_role(db, payload.cpf, "estagiario")
    if (
        db.query(models.Estagiario)
        .filter(models.Estagiario.cpf == payload.cpf)
        .first()
    ):
        raise HTTPException(
            status_code=409,
            detail=f"Estagiário com CPF {payload.cpf} já está cadastrado.",
        )
    try:
        ensure_pessoa(
            db,
            cpf=payload.cpf,
            nome_completo=payload.nome_completo,
            data_nascimento=payload.data_nascimento,
            sexo_biologico=payload.sexo_biologico,
            genero=payload.genero,
            rg=payload.rg,
        )
        est_data = payload.model_dump(
            exclude={
                "nome_completo",
                "data_nascimento",
                "sexo_biologico",
                "genero",
                "rg",
            }
        )
        est = models.Estagiario(**est_data)
        db.add(est)
        db.commit()
        db.refresh(est)
        return serialize_estagiario(est)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/estagiarios/{cpf}",
    response_model=schemas.EstagiarioOut,
    tags=["4. Estagiários"],
)
def atualizar_estagiario(
    cpf: str, payload: schemas.EstagiarioUpdate, db: Session = Depends(get_db)
):
    est = db.query(models.Estagiario).filter(models.Estagiario.cpf == cpf).first()
    if not est:
        raise HTTPException(status_code=404, detail="Estagiário não encontrado.")
    try:
        ensure_pessoa(
            db,
            cpf=cpf,
            nome_completo=payload.nome_completo,
            data_nascimento=payload.data_nascimento,
            sexo_biologico=payload.sexo_biologico,
            genero=payload.genero,
            rg=payload.rg,
        )
        est_data = payload.model_dump(
            exclude={
                "nome_completo",
                "data_nascimento",
                "sexo_biologico",
                "genero",
                "rg",
            }
        )
        for k, v in est_data.items():
            setattr(est, k, v)
        db.commit()
        db.refresh(est)
        return serialize_estagiario(est)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/estagiarios/{cpf}", tags=["4. Estagiários"])
def deletar_estagiario(cpf: str, db: Session = Depends(get_db)):
    est = db.query(models.Estagiario).filter(models.Estagiario.cpf == cpf).first()
    if not est:
        raise HTTPException(status_code=404, detail="Estagiário não encontrado.")
    try:
        db.delete(est)
        remover_pessoa_do_subtipo(db, cpf)
        db.commit()
        return {"mensagem": f"Estagiário {cpf} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 5. ESTABELECIMENTO_DE_SAUDE
# =========================================================
@app.get(
    "/estabelecimentos",
    response_model=List[schemas.EstabelecimentoOut],
    tags=["5. Estabelecimentos de Saúde"],
)
def listar_estabelecimentos(db: Session = Depends(get_db)):
    return (
        db.query(models.EstabelecimentoDeSaude)
        .order_by(models.EstabelecimentoDeSaude.id_estabelecimento)
        .all()
    )


@app.get(
    "/estabelecimentos/{id_estabelecimento}",
    response_model=schemas.EstabelecimentoOut,
    tags=["5. Estabelecimentos de Saúde"],
)
def obter_estabelecimento(id_estabelecimento: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.EstabelecimentoDeSaude)
        .filter(models.EstabelecimentoDeSaude.id_estabelecimento == id_estabelecimento)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Estabelecimento de saúde não encontrado."
        )
    return obj


@app.post(
    "/estabelecimentos",
    response_model=schemas.EstabelecimentoOut,
    status_code=status.HTTP_201_CREATED,
    tags=["5. Estabelecimentos de Saúde"],
)
def criar_estabelecimento(
    payload: schemas.EstabelecimentoCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.EstabelecimentoDeSaude(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/estabelecimentos/{id_estabelecimento}",
    response_model=schemas.EstabelecimentoOut,
    tags=["5. Estabelecimentos de Saúde"],
)
def atualizar_estabelecimento(
    id_estabelecimento: int,
    payload: schemas.EstabelecimentoUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.EstabelecimentoDeSaude)
        .filter(models.EstabelecimentoDeSaude.id_estabelecimento == id_estabelecimento)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Estabelecimento de saúde não encontrado."
        )
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/estabelecimentos/{id_estabelecimento}",
    tags=["5. Estabelecimentos de Saúde"],
)
def deletar_estabelecimento(id_estabelecimento: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.EstabelecimentoDeSaude)
        .filter(models.EstabelecimentoDeSaude.id_estabelecimento == id_estabelecimento)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Estabelecimento de saúde não encontrado."
        )
    try:
        db.delete(obj)
        db.commit()
        return {
            "mensagem": f"Estabelecimento {id_estabelecimento} removido com sucesso."
        }
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 6. ATENDIMENTO (Correção 1 da Etapa 2 - Antiga CONSULTA)
# =========================================================
@app.get(
    "/atendimentos",
    response_model=List[schemas.AtendimentoOut],
    tags=["6. Atendimentos Clínicos (Antiga CONSULTA)"],
)
def listar_atendimentos(db: Session = Depends(get_db)):
    return (
        db.query(models.Atendimento)
        .order_by(models.Atendimento.data_realizacao.desc())
        .all()
    )


@app.get(
    "/atendimentos/{id_atendimento}",
    response_model=schemas.AtendimentoOut,
    tags=["6. Atendimentos Clínicos (Antiga CONSULTA)"],
)
def obter_atendimento(id_atendimento: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.Atendimento)
        .filter(models.Atendimento.id_atendimento == id_atendimento)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Atendimento não encontrado.")
    return obj


@app.post(
    "/atendimentos",
    response_model=schemas.AtendimentoOut,
    status_code=status.HTTP_201_CREATED,
    tags=["6. Atendimentos Clínicos (Antiga CONSULTA)"],
)
def criar_atendimento(
    payload: schemas.AtendimentoCreate, db: Session = Depends(get_db)
):
    try:
        data = payload.model_dump()
        if not data.get("cpf_estagiario"):
            data["cpf_estagiario"] = None
        obj = models.Atendimento(**data)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/atendimentos/{id_atendimento}",
    response_model=schemas.AtendimentoOut,
    tags=["6. Atendimentos Clínicos (Antiga CONSULTA)"],
)
def atualizar_atendimento(
    id_atendimento: int,
    payload: schemas.AtendimentoUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.Atendimento)
        .filter(models.Atendimento.id_atendimento == id_atendimento)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Atendimento não encontrado.")
    try:
        data = payload.model_dump()
        if not data.get("cpf_estagiario"):
            data["cpf_estagiario"] = None
        for k, v in data.items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/atendimentos/{id_atendimento}",
    tags=["6. Atendimentos Clínicos (Antiga CONSULTA)"],
)
def deletar_atendimento(id_atendimento: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.Atendimento)
        .filter(models.Atendimento.id_atendimento == id_atendimento)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Atendimento não encontrado.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Atendimento {id_atendimento} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 7. CONSULTA (Correção 2 da Etapa 2 - Histórico Clínico do Paciente)
# =========================================================
@app.get(
    "/consultas",
    response_model=List[schemas.ConsultaOut],
    tags=["7. Consultas (Histórico Clínico do Paciente)"],
)
def listar_consultas(db: Session = Depends(get_db)):
    return (
        db.query(models.Consulta)
        .order_by(models.Consulta.data_consulta.desc())
        .all()
    )


@app.get(
    "/consultas/{id_consulta}",
    response_model=schemas.ConsultaOut,
    tags=["7. Consultas (Histórico Clínico do Paciente)"],
)
def obter_consulta(id_consulta: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.Consulta)
        .filter(models.Consulta.id_consulta == id_consulta)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Registro de consulta histórica não encontrado."
        )
    return obj


@app.post(
    "/consultas",
    response_model=schemas.ConsultaOut,
    status_code=status.HTTP_201_CREATED,
    tags=["7. Consultas (Histórico Clínico do Paciente)"],
)
def criar_consulta(payload: schemas.ConsultaCreate, db: Session = Depends(get_db)):
    try:
        obj = models.Consulta(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/consultas/{id_consulta}",
    response_model=schemas.ConsultaOut,
    tags=["7. Consultas (Histórico Clínico do Paciente)"],
)
def atualizar_consulta(
    id_consulta: int,
    payload: schemas.ConsultaUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.Consulta)
        .filter(models.Consulta.id_consulta == id_consulta)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Registro de consulta histórica não encontrado."
        )
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/consultas/{id_consulta}",
    tags=["7. Consultas (Histórico Clínico do Paciente)"],
)
def deletar_consulta(id_consulta: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.Consulta)
        .filter(models.Consulta.id_consulta == id_consulta)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Registro de consulta histórica não encontrado."
        )
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Consulta histórica {id_consulta} removida com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 8. TIPO_PARAMETRO
# =========================================================
@app.get(
    "/tipos-parametro",
    response_model=List[schemas.TipoParametroOut],
    tags=["8. Tipos de Parâmetro"],
)
def listar_tipos_parametro(db: Session = Depends(get_db)):
    return (
        db.query(models.TipoParametro)
        .order_by(models.TipoParametro.id_tipo_parametro)
        .all()
    )


@app.get(
    "/tipos-parametro/{id_tipo_parametro}",
    response_model=schemas.TipoParametroOut,
    tags=["8. Tipos de Parâmetro"],
)
def obter_tipo_parametro(id_tipo_parametro: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.TipoParametro)
        .filter(models.TipoParametro.id_tipo_parametro == id_tipo_parametro)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Tipo de parâmetro não encontrado.")
    return obj


@app.post(
    "/tipos-parametro",
    response_model=schemas.TipoParametroOut,
    status_code=status.HTTP_201_CREATED,
    tags=["8. Tipos de Parâmetro"],
)
def criar_tipo_parametro(
    payload: schemas.TipoParametroCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.TipoParametro(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/tipos-parametro/{id_tipo_parametro}",
    response_model=schemas.TipoParametroOut,
    tags=["8. Tipos de Parâmetro"],
)
def atualizar_tipo_parametro(
    id_tipo_parametro: int,
    payload: schemas.TipoParametroUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.TipoParametro)
        .filter(models.TipoParametro.id_tipo_parametro == id_tipo_parametro)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Tipo de parâmetro não encontrado.")
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/tipos-parametro/{id_tipo_parametro}",
    tags=["8. Tipos de Parâmetro"],
)
def deletar_tipo_parametro(id_tipo_parametro: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.TipoParametro)
        .filter(models.TipoParametro.id_tipo_parametro == id_tipo_parametro)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Tipo de parâmetro não encontrado.")
    try:
        db.delete(obj)
        db.commit()
        return {
            "mensagem": f"Tipo de parâmetro {id_tipo_parametro} removido com sucesso."
        }
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 9. AGENDAMENTO_MEDICAO & AGENDAMENTO_TIPO_PARAMETRO
# =========================================================
def serialize_agendamento(
    db: Session, ag: models.AgendamentoMedicao
) -> schemas.AgendamentoOut:
    vinculos = (
        db.query(models.AgendamentoTipoParametro)
        .filter(models.AgendamentoTipoParametro.id_agendamento == ag.id_agendamento)
        .all()
    )
    return schemas.AgendamentoOut(
        id_agendamento=ag.id_agendamento,
        data_hora_prevista=ag.data_hora_prevista,
        status=ag.status,
        observacoes_orientacoes=ag.observacoes_orientacoes,
        cpf_paciente=ag.cpf_paciente,
        cpf_profissional=ag.cpf_profissional,
        ids_tipos_parametro=[v.id_tipo_parametro for v in vinculos],
    )


@app.get(
    "/agendamentos",
    response_model=List[schemas.AgendamentoOut],
    tags=["9. Agendamentos de Medição"],
)
def listar_agendamentos(db: Session = Depends(get_db)):
    ags = (
        db.query(models.AgendamentoMedicao)
        .order_by(models.AgendamentoMedicao.data_hora_prevista.desc())
        .all()
    )
    return [serialize_agendamento(db, ag) for ag in ags]


@app.get(
    "/agendamentos/{id_agendamento}",
    response_model=schemas.AgendamentoOut,
    tags=["9. Agendamentos de Medição"],
)
def obter_agendamento(id_agendamento: int, db: Session = Depends(get_db)):
    ag = (
        db.query(models.AgendamentoMedicao)
        .filter(models.AgendamentoMedicao.id_agendamento == id_agendamento)
        .first()
    )
    if not ag:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado.")
    return serialize_agendamento(db, ag)


@app.post(
    "/agendamentos",
    response_model=schemas.AgendamentoOut,
    status_code=status.HTTP_201_CREATED,
    tags=["9. Agendamentos de Medição"],
)
def criar_agendamento(
    payload: schemas.AgendamentoCreate, db: Session = Depends(get_db)
):
    try:
        ag_data = payload.model_dump(exclude={"ids_tipos_parametro"})
        ag = models.AgendamentoMedicao(**ag_data)
        db.add(ag)
        db.flush()
        if payload.ids_tipos_parametro:
            for id_tp in set(payload.ids_tipos_parametro):
                db.add(
                    models.AgendamentoTipoParametro(
                        id_agendamento=ag.id_agendamento,
                        id_tipo_parametro=id_tp,
                    )
                )
        db.commit()
        db.refresh(ag)
        return serialize_agendamento(db, ag)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/agendamentos/{id_agendamento}",
    response_model=schemas.AgendamentoOut,
    tags=["9. Agendamentos de Medição"],
)
def atualizar_agendamento(
    id_agendamento: int,
    payload: schemas.AgendamentoUpdate,
    db: Session = Depends(get_db),
):
    ag = (
        db.query(models.AgendamentoMedicao)
        .filter(models.AgendamentoMedicao.id_agendamento == id_agendamento)
        .first()
    )
    if not ag:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado.")
    try:
        ag_data = payload.model_dump(exclude={"ids_tipos_parametro"})
        for k, v in ag_data.items():
            setattr(ag, k, v)
        if payload.ids_tipos_parametro is not None:
            db.query(models.AgendamentoTipoParametro).filter(
                models.AgendamentoTipoParametro.id_agendamento == id_agendamento
            ).delete()
            for id_tp in set(payload.ids_tipos_parametro):
                db.add(
                    models.AgendamentoTipoParametro(
                        id_agendamento=id_agendamento,
                        id_tipo_parametro=id_tp,
                    )
                )
        db.commit()
        db.refresh(ag)
        return serialize_agendamento(db, ag)
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/agendamentos/{id_agendamento}", tags=["9. Agendamentos de Medição"])
def deletar_agendamento(id_agendamento: int, db: Session = Depends(get_db)):
    ag = (
        db.query(models.AgendamentoMedicao)
        .filter(models.AgendamentoMedicao.id_agendamento == id_agendamento)
        .first()
    )
    if not ag:
        raise HTTPException(status_code=404, detail="Agendamento não encontrado.")
    try:
        # Remove primeiro os vínculos N:N com TIPO_PARAMETRO: como a FK usa
        # ON DELETE RESTRICT, o agendamento não pode ser removido enquanto existirem.
        db.query(models.AgendamentoTipoParametro).filter(
            models.AgendamentoTipoParametro.id_agendamento == id_agendamento
        ).delete(synchronize_session=False)
        db.delete(ag)
        db.commit()
        return {"mensagem": f"Agendamento {id_agendamento} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.get(
    "/agendamentos-parametros",
    response_model=List[schemas.AgendamentoTipoParametroSchema],
    tags=["9. Agendamentos de Medição"],
)
def listar_agendamentos_parametros(db: Session = Depends(get_db)):
    return db.query(models.AgendamentoTipoParametro).all()


@app.post(
    "/agendamentos-parametros",
    response_model=schemas.AgendamentoTipoParametroSchema,
    status_code=status.HTTP_201_CREATED,
    tags=["9. Agendamentos de Medição"],
)
def vincular_agendamento_parametro(
    payload: schemas.AgendamentoTipoParametroSchema, db: Session = Depends(get_db)
):
    try:
        obj = models.AgendamentoTipoParametro(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/agendamentos-parametros/{id_agendamento}/{id_tipo_parametro}",
    tags=["9. Agendamentos de Medição"],
)
def desvincular_agendamento_parametro(
    id_agendamento: int, id_tipo_parametro: int, db: Session = Depends(get_db)
):
    obj = (
        db.query(models.AgendamentoTipoParametro)
        .filter(
            models.AgendamentoTipoParametro.id_agendamento == id_agendamento,
            models.AgendamentoTipoParametro.id_tipo_parametro == id_tipo_parametro,
        )
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Vínculo N:N não encontrado.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": "Vínculo entre agendamento e parâmetro removido."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 10. MEDICAO_CLINICA (FK id_atendimento atualizada)
# =========================================================
@app.get(
    "/medicoes",
    response_model=List[schemas.MedicaoClinicaOut],
    tags=["10. Medições Clínicas"],
)
def listar_medicoes(db: Session = Depends(get_db)):
    return (
        db.query(models.MedicaoClinica)
        .order_by(models.MedicaoClinica.data_hora.desc())
        .all()
    )


@app.get(
    "/medicoes/{id_medicao}",
    response_model=schemas.MedicaoClinicaOut,
    tags=["10. Medições Clínicas"],
)
def obter_medicao(id_medicao: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.MedicaoClinica)
        .filter(models.MedicaoClinica.id_medicao == id_medicao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Medição clínica não encontrada.")
    return obj


@app.post(
    "/medicoes",
    response_model=schemas.MedicaoClinicaOut,
    status_code=status.HTTP_201_CREATED,
    tags=["10. Medições Clínicas"],
)
def criar_medicao(
    payload: schemas.MedicaoClinicaCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.MedicaoClinica(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/medicoes/{id_medicao}",
    response_model=schemas.MedicaoClinicaOut,
    tags=["10. Medições Clínicas"],
)
def atualizar_medicao(
    id_medicao: int,
    payload: schemas.MedicaoClinicaUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.MedicaoClinica)
        .filter(models.MedicaoClinica.id_medicao == id_medicao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Medição clínica não encontrada.")
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/medicoes/{id_medicao}", tags=["10. Medições Clínicas"])
def deletar_medicao(id_medicao: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.MedicaoClinica)
        .filter(models.MedicaoClinica.id_medicao == id_medicao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Medição clínica não encontrada.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Medição clínica {id_medicao} removida com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 11. MEDICAMENTO
# =========================================================
@app.get(
    "/medicamentos",
    response_model=List[schemas.MedicamentoOut],
    tags=["11. Medicamentos"],
)
def listar_medicamentos(db: Session = Depends(get_db)):
    return (
        db.query(models.Medicamento)
        .order_by(models.Medicamento.id_medicamento)
        .all()
    )


@app.get(
    "/medicamentos/{id_medicamento}",
    response_model=schemas.MedicamentoOut,
    tags=["11. Medicamentos"],
)
def obter_medicamento(id_medicamento: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.Medicamento)
        .filter(models.Medicamento.id_medicamento == id_medicamento)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Medicamento não encontrado.")
    return obj


@app.post(
    "/medicamentos",
    response_model=schemas.MedicamentoOut,
    status_code=status.HTTP_201_CREATED,
    tags=["11. Medicamentos"],
)
def criar_medicamento(
    payload: schemas.MedicamentoCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.Medicamento(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/medicamentos/{id_medicamento}",
    response_model=schemas.MedicamentoOut,
    tags=["11. Medicamentos"],
)
def atualizar_medicamento(
    id_medicamento: int,
    payload: schemas.MedicamentoUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.Medicamento)
        .filter(models.Medicamento.id_medicamento == id_medicamento)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Medicamento não encontrado.")
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/medicamentos/{id_medicamento}", tags=["11. Medicamentos"])
def deletar_medicamento(id_medicamento: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.Medicamento)
        .filter(models.Medicamento.id_medicamento == id_medicamento)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Medicamento não encontrado.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Medicamento {id_medicamento} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 12. USO_MEDICAMENTO (Correção 3 da Etapa 2 - Associativa N:N PK Composta)
# =========================================================
@app.get(
    "/uso-medicamentos",
    response_model=List[schemas.UsoMedicamentoOut],
    tags=["12. Uso de Medicamentos (N:N PK Composta)"],
)
def listar_usos_medicamento(db: Session = Depends(get_db)):
    return (
        db.query(models.UsoMedicamento)
        .order_by(models.UsoMedicamento.data_inicio.desc())
        .all()
    )


@app.get(
    "/uso-medicamentos/{cpf_paciente}/{id_medicamento}/{data_inicio}",
    response_model=schemas.UsoMedicamentoOut,
    tags=["12. Uso de Medicamentos (N:N PK Composta)"],
)
def obter_uso_medicamento(
    cpf_paciente: str,
    id_medicamento: int,
    data_inicio: date,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.UsoMedicamento)
        .filter(
            models.UsoMedicamento.cpf_paciente == cpf_paciente,
            models.UsoMedicamento.id_medicamento == id_medicamento,
            models.UsoMedicamento.data_inicio == data_inicio,
        )
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404,
            detail="Registro de uso de medicamento não encontrado para a chave composta informada.",
        )
    return obj


@app.post(
    "/uso-medicamentos",
    response_model=schemas.UsoMedicamentoOut,
    status_code=status.HTTP_201_CREATED,
    tags=["12. Uso de Medicamentos (N:N PK Composta)"],
)
def criar_uso_medicamento(
    payload: schemas.UsoMedicamentoCreate, db: Session = Depends(get_db)
):
    existente = (
        db.query(models.UsoMedicamento)
        .filter(
            models.UsoMedicamento.cpf_paciente == payload.cpf_paciente,
            models.UsoMedicamento.id_medicamento == payload.id_medicamento,
            models.UsoMedicamento.data_inicio == payload.data_inicio,
        )
        .first()
    )
    if existente:
        raise HTTPException(
            status_code=409,
            detail="Já existe um registro de uso para este paciente, medicamento e data_inicio (PK composta).",
        )
    try:
        obj = models.UsoMedicamento(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/uso-medicamentos/{cpf_paciente}/{id_medicamento}/{data_inicio}",
    response_model=schemas.UsoMedicamentoOut,
    tags=["12. Uso de Medicamentos (N:N PK Composta)"],
)
def atualizar_uso_medicamento(
    cpf_paciente: str,
    id_medicamento: int,
    data_inicio: date,
    payload: schemas.UsoMedicamentoUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.UsoMedicamento)
        .filter(
            models.UsoMedicamento.cpf_paciente == cpf_paciente,
            models.UsoMedicamento.id_medicamento == id_medicamento,
            models.UsoMedicamento.data_inicio == data_inicio,
        )
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404,
            detail="Registro de uso de medicamento não encontrado para a chave composta informada.",
        )
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/uso-medicamentos/{cpf_paciente}/{id_medicamento}/{data_inicio}",
    tags=["12. Uso de Medicamentos (N:N PK Composta)"],
)
def deletar_uso_medicamento(
    cpf_paciente: str,
    id_medicamento: int,
    data_inicio: date,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.UsoMedicamento)
        .filter(
            models.UsoMedicamento.cpf_paciente == cpf_paciente,
            models.UsoMedicamento.id_medicamento == id_medicamento,
            models.UsoMedicamento.data_inicio == data_inicio,
        )
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404,
            detail="Registro de uso de medicamento não encontrado para a chave composta informada.",
        )
    try:
        db.delete(obj)
        db.commit()
        return {
            "mensagem": f"Uso de medicamento ({cpf_paciente}, {id_medicamento}, {data_inicio}) removido com sucesso."
        }
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 13. REACAO_ALERGICA
# =========================================================
@app.get(
    "/reacoes-alergicas",
    response_model=List[schemas.ReacaoAlergicaOut],
    tags=["13. Reações Alérgicas"],
)
def listar_reacoes_alergicas(db: Session = Depends(get_db)):
    return (
        db.query(models.ReacaoAlergica)
        .order_by(models.ReacaoAlergica.id_reacao.desc())
        .all()
    )


@app.get(
    "/reacoes-alergicas/{id_reacao}",
    response_model=schemas.ReacaoAlergicaOut,
    tags=["13. Reações Alérgicas"],
)
def obter_reacao_alergica(id_reacao: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.ReacaoAlergica)
        .filter(models.ReacaoAlergica.id_reacao == id_reacao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Reação alérgica não encontrada.")
    return obj


@app.post(
    "/reacoes-alergicas",
    response_model=schemas.ReacaoAlergicaOut,
    status_code=status.HTTP_201_CREATED,
    tags=["13. Reações Alérgicas"],
)
def criar_reacao_alergica(
    payload: schemas.ReacaoAlergicaCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.ReacaoAlergica(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/reacoes-alergicas/{id_reacao}",
    response_model=schemas.ReacaoAlergicaOut,
    tags=["13. Reações Alérgicas"],
)
def atualizar_reacao_alergica(
    id_reacao: int,
    payload: schemas.ReacaoAlergicaUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.ReacaoAlergica)
        .filter(models.ReacaoAlergica.id_reacao == id_reacao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Reação alérgica não encontrada.")
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/reacoes-alergicas/{id_reacao}", tags=["13. Reações Alérgicas"])
def deletar_reacao_alergica(id_reacao: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.ReacaoAlergica)
        .filter(models.ReacaoAlergica.id_reacao == id_reacao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Reação alérgica não encontrada.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Reação alérgica {id_reacao} removida com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 14. CONDICAO_DE_SAUDE & CONDICAO_DO_PACIENTE
# =========================================================
@app.get(
    "/condicoes-saude",
    response_model=List[schemas.CondicaoDeSaudeOut],
    tags=["14. Condições de Saúde"],
)
def listar_condicoes_saude(db: Session = Depends(get_db)):
    return (
        db.query(models.CondicaoDeSaude)
        .order_by(models.CondicaoDeSaude.id_condicao)
        .all()
    )


@app.get(
    "/condicoes-saude/{id_condicao}",
    response_model=schemas.CondicaoDeSaudeOut,
    tags=["14. Condições de Saúde"],
)
def obter_condicao_saude(id_condicao: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.CondicaoDeSaude)
        .filter(models.CondicaoDeSaude.id_condicao == id_condicao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Condição de saúde não encontrada.")
    return obj


@app.post(
    "/condicoes-saude",
    response_model=schemas.CondicaoDeSaudeOut,
    status_code=status.HTTP_201_CREATED,
    tags=["14. Condições de Saúde"],
)
def criar_condicao_saude(
    payload: schemas.CondicaoDeSaudeCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.CondicaoDeSaude(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/condicoes-saude/{id_condicao}",
    response_model=schemas.CondicaoDeSaudeOut,
    tags=["14. Condições de Saúde"],
)
def atualizar_condicao_saude(
    id_condicao: int,
    payload: schemas.CondicaoDeSaudeUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.CondicaoDeSaude)
        .filter(models.CondicaoDeSaude.id_condicao == id_condicao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Condição de saúde não encontrada.")
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/condicoes-saude/{id_condicao}", tags=["14. Condições de Saúde"])
def deletar_condicao_saude(id_condicao: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.CondicaoDeSaude)
        .filter(models.CondicaoDeSaude.id_condicao == id_condicao)
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Condição de saúde não encontrada.")
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Condição de saúde {id_condicao} removida com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.get(
    "/condicoes-paciente",
    response_model=List[schemas.CondicaoDoPacienteOut],
    tags=["14. Condições de Saúde"],
)
def listar_condicoes_paciente(db: Session = Depends(get_db)):
    return (
        db.query(models.CondicaoDoPaciente)
        .order_by(models.CondicaoDoPaciente.id_condicao_paciente.desc())
        .all()
    )


@app.get(
    "/condicoes-paciente/{id_condicao_paciente}",
    response_model=schemas.CondicaoDoPacienteOut,
    tags=["14. Condições de Saúde"],
)
def obter_condicao_paciente(
    id_condicao_paciente: int, db: Session = Depends(get_db)
):
    obj = (
        db.query(models.CondicaoDoPaciente)
        .filter(
            models.CondicaoDoPaciente.id_condicao_paciente == id_condicao_paciente
        )
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Condição do paciente não encontrada."
        )
    return obj


@app.post(
    "/condicoes-paciente",
    response_model=schemas.CondicaoDoPacienteOut,
    status_code=status.HTTP_201_CREATED,
    tags=["14. Condições de Saúde"],
)
def criar_condicao_paciente(
    payload: schemas.CondicaoDoPacienteCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.CondicaoDoPaciente(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/condicoes-paciente/{id_condicao_paciente}",
    response_model=schemas.CondicaoDoPacienteOut,
    tags=["14. Condições de Saúde"],
)
def atualizar_condicao_paciente(
    id_condicao_paciente: int,
    payload: schemas.CondicaoDoPacienteUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.CondicaoDoPaciente)
        .filter(
            models.CondicaoDoPaciente.id_condicao_paciente == id_condicao_paciente
        )
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Condição do paciente não encontrada."
        )
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete(
    "/condicoes-paciente/{id_condicao_paciente}",
    tags=["14. Condições de Saúde"],
)
def deletar_condicao_paciente(
    id_condicao_paciente: int, db: Session = Depends(get_db)
):
    obj = (
        db.query(models.CondicaoDoPaciente)
        .filter(
            models.CondicaoDoPaciente.id_condicao_paciente == id_condicao_paciente
        )
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Condição do paciente não encontrada."
        )
    try:
        db.delete(obj)
        db.commit()
        return {
            "mensagem": f"Condição do paciente {id_condicao_paciente} removida com sucesso."
        }
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


# =========================================================
# 15. RESULTADO_EXAME (Separado de CONSULTA)
# =========================================================
@app.get(
    "/resultados-exame",
    response_model=List[schemas.ResultadoExameOut],
    tags=["15. Resultados de Exames"],
)
def listar_resultados_exame(db: Session = Depends(get_db)):
    return (
        db.query(models.ResultadoExame)
        .order_by(models.ResultadoExame.id_resultado.desc())
        .all()
    )


@app.get(
    "/resultados-exame/{id_resultado}",
    response_model=schemas.ResultadoExameOut,
    tags=["15. Resultados de Exames"],
)
def obter_resultado_exame(id_resultado: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.ResultadoExame)
        .filter(models.ResultadoExame.id_resultado == id_resultado)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Resultado de exame não encontrado."
        )
    return obj


@app.post(
    "/resultados-exame",
    response_model=schemas.ResultadoExameOut,
    status_code=status.HTTP_201_CREATED,
    tags=["15. Resultados de Exames"],
)
def criar_resultado_exame(
    payload: schemas.ResultadoExameCreate, db: Session = Depends(get_db)
):
    try:
        obj = models.ResultadoExame(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.put(
    "/resultados-exame/{id_resultado}",
    response_model=schemas.ResultadoExameOut,
    tags=["15. Resultados de Exames"],
)
def atualizar_resultado_exame(
    id_resultado: int,
    payload: schemas.ResultadoExameUpdate,
    db: Session = Depends(get_db),
):
    obj = (
        db.query(models.ResultadoExame)
        .filter(models.ResultadoExame.id_resultado == id_resultado)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Resultado de exame não encontrado."
        )
    try:
        for k, v in payload.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)


@app.delete("/resultados-exame/{id_resultado}", tags=["15. Resultados de Exames"])
def deletar_resultado_exame(id_resultado: int, db: Session = Depends(get_db)):
    obj = (
        db.query(models.ResultadoExame)
        .filter(models.ResultadoExame.id_resultado == id_resultado)
        .first()
    )
    if not obj:
        raise HTTPException(
            status_code=404, detail="Resultado de exame não encontrado."
        )
    try:
        db.delete(obj)
        db.commit()
        return {"mensagem": f"Resultado de exame {id_resultado} removido com sucesso."}
    except (IntegrityError, DBAPIError) as exc:
        handle_db_error(db, exc)
