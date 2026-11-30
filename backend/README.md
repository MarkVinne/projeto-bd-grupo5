# Backend — Sistema de Acompanhamento Farmacoterapêutico (Grupo 5)

Backend desenvolvido em **Python 3.12**, **FastAPI** e **SQLAlchemy 2.0**, conectado ao **PostgreSQL 16**.

## Estrutura
- `app/database.py`: Configuração da engine SQLAlchemy e sessão do banco.
- `app/models.py`: Mapeamento relacional das 17 tabelas com `ON DELETE RESTRICT`, `CheckConstraint`, `UniqueConstraint` e chave composta em `USO_MEDICAMENTO`.
- `app/schemas.py`: Validação de dados com Pydantic v2.
- `app/seed.py`: Instalação das triggers de herança disjunta de `PESSOA` e carga inicial automática de dados realistas.
- `app/relatorios.py`: Consultas SQL (JOINs, agregações, subconsultas, `DISTINCT ON`, `STRING_AGG`) expostas em `/relatorios`.
- `app/main.py`: Endpoints CRUD (`GET`, `POST`, `PUT`, `DELETE`) com CORS habilitado.

## Documentação da API
Com os containers em execução (`docker compose up --build`), acesse:
- `http://localhost:8000/docs`
