# Sistema de Acompanhamento Farmacoterapêutico — Grupo 5

**Universidade Federal de Pernambuco (UFPE) — Centro de Informática (CIn)**  
**Disciplina:** Banco de Dados  
**Professor:** Flavio Arthur Oliveira Santos  
**Entregas:** Etapas 3 e 4 (Modelagem Física, API Backend e Aplicação Frontend SPA)

---

## Integrantes do Grupo 5

1. **Luan Romero Leite Cavalcanti Cabral**
2. **Paulo Cesar do Nascimento Pereira**
3. **Thaphylla Ayanny Tude Pinto**
4. **Marcus Vinicius Silva Lima**
5. **Vinicius Caldas de Oliveira**
6. **Matheus Sobreira dos Santos**
7. **Tiago Albuquerque Ferreira**
8. **Cleyton Junior da Silva Cardoso**

---

## Resumo das Revisões da Etapa 2 Aplicadas neste Banco

Conforme solicitado pelo professor na revisão da Etapa 2, as seguintes correções de mapeamento relacional e modelagem física foram aplicadas:

1. **Renomeação de `CONSULTA` para `ATENDIMENTO`:**
   - A tabela de atendimento clínico presencial/ambulatorial (`cpf_paciente`, `cpf_profissional_resp`, `cpf_estagiario`, `id_estabelecimento`, `data_realizacao`, `especialidade_medica`) foi renomeada para **`ATENDIMENTO`** (`id_atendimento` PK).
   - Na tabela **`MEDICAO_CLINICA`**, a chave estrangeira foi atualizada de `id_consulta` para **`id_atendimento`** (`FK ATENDIMENTO, NULL, ON DELETE RESTRICT`).

2. **Criação da nova tabela `CONSULTA` (Histórico Clínico do Paciente):**
   - Criada a tabela **`CONSULTA`** (`id_consulta` PK, `cpf_paciente` FK `PACIENTE` `NOT NULL`, `data_consulta`, `resumo_historico`, `observacoes`) dedicada ao registro do histórico clínico de consultas do paciente, mantendo-a **separada** da tabela **`RESULTADO_EXAME`**.

3. **Transformação de `USO_MEDICAMENTO` em Associativa N:N com Chave Primária Composta:**
   - A tabela **`USO_MEDICAMENTO`** foi transformada em entidade associativa N:N diretamente entre `PACIENTE` e `MEDICAMENTO`, com **chave primária composta `(cpf_paciente, id_medicamento, data_inicio)`** (removendo o identificador artificial `id_uso`).
   - Foram mantidos todos os atributos descritivos (`dose_prescrita`, `forma_farmaceutica`, `via_administracao`, `frequencia_uso`, `instrucoes_adicionais`, `origem_uso` com `CHECK (origem_uso IN ('prescrito', 'conta_propria'))` e `data_termino`).

4. **Manutenção Integral das Restrições de Integridade:**
   - **Herança disjunta de `PESSOA`** (`PACIENTE`, `PROFISSIONAL_DE_SAUDE`, `ESTAGIARIO`) garantida por *triggers* PL/pgSQL no PostgreSQL (`verificar_heranca_disjunta_pessoa`) e validação na camada da API.
   - **`ON DELETE RESTRICT`** em todas as chaves estrangeiras do banco de dados.
   - **`UNIQUE (conselho_registro, numero_registro)`** em `PROFISSIONAL_DE_SAUDE`.
   - **Restrições `CHECK`** em `PACIENTE` (`raca_cor`, `estado_civil`), `ESTABELECIMENTO_DE_SAUDE` (`tipo_atendimento`), `AGENDAMENTO_MEDICAO` (`status`), `USO_MEDICAMENTO` (`origem_uso`) e `CONDICAO_DE_SAUDE` (`natureza`).

---

## Estrutura de Pastas do Projeto

```text
projeto-bd-grupo5/
├── docker-compose.yml          # Orquestração PostgreSQL 16 + Backend FastAPI + Frontend Nginx
├── README.md                   # Documentação geral do projeto (Grupo 5)
├── requisicoes.http            # Exemplos prontos de requisições CRUD para todos os endpoints
├── docs/                       # Artefatos de referência das etapas anteriores
│   ├── Entrega 2 - Modelo Relacional.drawio.xml
│   └── [CONTINUAÇÃO] Projeto - BANCO DE DADOS .pdf
├── backend/                    # API Backend (Python 3.12 + FastAPI + SQLAlchemy 2.0)
│   ├── Dockerfile
│   ├── README.md
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py
│       ├── database.py         # Conexão SQLAlchemy e sessão do PostgreSQL
│       ├── models.py           # Mapeamento ORM das 17 tabelas e restrições físicas
│       ├── schemas.py          # Schemas Pydantic v2 (Create, Update, Out)
│       ├── seed.py             # Triggers de disjunção + Seed automático realista
│       └── main.py             # Aplicação FastAPI com CORS e rotas CRUD completas
└── frontend/                   # Aplicação Frontend SPA (HTML5 + JS + Bootstrap 5 + Nginx)
    ├── Dockerfile
    ├── README.md
    ├── nginx.conf
    ├── index.html              # Interface SPA responsiva para todas as entidades
    ├── css/
    │   └── styles.css
    └── js/
        └── app.js              # Consumo obrigatório dos endpoints CRUD da API
```

---

## Como Executar o Projeto

### Pré-requisitos
- **Docker** e **Docker Compose** instalados.

### Passo a Passo

1. Na raiz do projeto (`projeto-bd-grupo5/`), execute o comando:

```bash
docker compose up --build -d
```

2. O Docker Compose irá:
   - Subir o container **`farmaco_db`** (PostgreSQL 16) na porta `5432` e aguardar o *healthcheck*;
   - Subir o container **`farmaco_backend`** (FastAPI + SQLAlchemy) na porta `8000`, criando automaticamente todas as 17 tabelas, instalando as *triggers* de herança disjunta e populando o banco com dados realistas de demonstração (*seed*);
   - Subir o container **`farmaco_frontend`** (Nginx + SPA) na porta `8080`.

3. Acesse os serviços no navegador:
   - **Frontend SPA (Interface Gráfica):** [http://localhost:8080](http://localhost:8080)
   - **Documentação Interativa da API (Swagger UI):** [http://localhost:8000/docs](http://localhost:8000/docs)
   - **Especificação OpenAPI (Redoc):** [http://localhost:8000/redoc](http://localhost:8000/redoc)

4. Para testar os endpoints via arquivo de requisições:
   - Utilize o arquivo [`requisicoes.http`](file:///home/marcus/Projetos/projeto-bd-grupo5/requisicoes.http) com a extensão *REST Client* do VS Code ou importe as chamadas no Insomnia/Postman.

5. Para encerrar os containers:

```bash
docker compose down
```
