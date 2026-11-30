# Frontend — Sistema de Acompanhamento Farmacoterapêutico (Grupo 5)

Interface Single Page Application (SPA) servida via **Nginx** e construída com **HTML5**, **JavaScript (ES6+)** e **Bootstrap 5**.

## Estrutura
- `index.html`: Layout SPA com navegação lateral e modais dinâmicos para criação e edição.
- `js/app.js`: Integração completa via `fetch` consumindo os endpoints `GET`, `POST`, `PUT` e `DELETE` do backend FastAPI (`http://localhost:8000`), incluindo suporte à chave primária composta de `USO_MEDICAMENTO`, e a aba **Consultas & Relatórios**, que executa as consultas de `/relatorios` e exibe o SQL de cada uma.
- `css/styles.css`: Estilização customizada do painel clínico.
- `nginx.conf`: Configuração do servidor Nginx com suporte a SPA e proxy reverso `/api/`.

## Acesso
Com os containers em execução (`docker compose up --build`), acesse:
- `http://localhost:8080`
