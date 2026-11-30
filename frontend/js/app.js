const API_BASE = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1"
    ? `http://${window.location.hostname}:8000`
    : "/api";

const state = {
    resumo: {},
    pacientes: [],
    profissionais: [],
    estagiarios: [],
    estabelecimentos: [],
    atendimentos: [],
    consultas: [],
    tiposParametro: [],
    agendamentos: [],
    medicoes: [],
    medicamentos: [],
    usosMedicamento: [],
    reacoesAlergicas: [],
    condicoesSaude: [],
    condicoesPaciente: [],
    resultadosExame: [],
};

let currentSubmitHandler = null;
let modalInstance = null;

document.addEventListener("DOMContentLoaded", () => {
    modalInstance = new bootstrap.Modal(document.getElementById("crudModal"));

    document.querySelectorAll("#main-tabs .nav-link").forEach((link) => {
        link.addEventListener("click", (e) => {
            e.preventDefault();
            document.querySelectorAll("#main-tabs .nav-link").forEach((l) => l.classList.remove("active"));
            link.classList.add("active");
            const section = link.getAttribute("data-section");
            document.querySelectorAll(".spa-section").forEach((sec) => sec.classList.add("d-none"));
            document.getElementById(`sec-${section}`).classList.remove("d-none");
        });
    });

    document.getElementById("relatorio-select").addEventListener("change", atualizarInfoRelatorio);
    document.getElementById("relatorio-executar").addEventListener("click", executarRelatorio);

    refreshAll();
    carregarRelatorios();
});

function showAlert(message, type = "success") {
    const container = document.getElementById("alert-container");
    const wrapper = document.createElement("div");
    wrapper.innerHTML = `
        <div class="alert alert-${type} alert-dismissible fade show shadow-sm" role="alert">
            <i class="bi ${type === "success" ? "bi-check-circle-fill" : "bi-exclamation-triangle-fill"} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    container.prepend(wrapper);
    setTimeout(() => {
        if (wrapper.parentNode) wrapper.remove();
    }, 6500);
}

async function apiRequest(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
    if (!response.ok) {
        let detail = `Erro HTTP ${response.status}`;
        try {
            const errJson = await response.json();
            if (typeof errJson.detail === "string") {
                detail = errJson.detail;
            } else if (Array.isArray(errJson.detail)) {
                detail = errJson.detail.map((e) => `${e.loc.join(".")}: ${e.msg}`).join("; ");
            }
        } catch (_) {}
        throw new Error(detail);
    }
    if (response.status === 204) return null;
    return response.json();
}

async function refreshAll() {
    try {
        const [
            resumo,
            pacientes,
            profissionais,
            estagiarios,
            estabelecimentos,
            atendimentos,
            consultas,
            tiposParametro,
            agendamentos,
            medicoes,
            medicamentos,
            usosMedicamento,
            reacoesAlergicas,
            condicoesSaude,
            condicoesPaciente,
            resultadosExame,
        ] = await Promise.all([
            apiRequest("/resumo"),
            apiRequest("/pacientes"),
            apiRequest("/profissionais"),
            apiRequest("/estagiarios"),
            apiRequest("/estabelecimentos"),
            apiRequest("/atendimentos"),
            apiRequest("/consultas"),
            apiRequest("/tipos-parametro"),
            apiRequest("/agendamentos"),
            apiRequest("/medicoes"),
            apiRequest("/medicamentos"),
            apiRequest("/uso-medicamentos"),
            apiRequest("/reacoes-alergicas"),
            apiRequest("/condicoes-saude"),
            apiRequest("/condicoes-paciente"),
            apiRequest("/resultados-exame"),
        ]);

        Object.assign(state, {
            resumo,
            pacientes,
            profissionais,
            estagiarios,
            estabelecimentos,
            atendimentos,
            consultas,
            tiposParametro,
            agendamentos,
            medicoes,
            medicamentos,
            usosMedicamento,
            reacoesAlergicas,
            condicoesSaude,
            condicoesPaciente,
            resultadosExame,
        });

        renderDashboard();
        renderPacientes();
        renderProfissionais();
        renderEstagiarios();
        renderEstabelecimentos();
        renderAtendimentos();
        renderConsultas();
        renderAgendamentos();
        renderTiposParametro();
        renderMedicoes();
        renderUsosMedicamento();
        renderMedicamentos();
        renderResultadosExame();
        renderReacoesAlergicas();
        renderCondicoesSaude();
        renderCondicoesPaciente();
        renderFiltroPacienteRelatorio();
    } catch (err) {
        showAlert(`Falha ao comunicar com a API (${API_BASE}): ${err.message}`, "danger");
    }
}

function nomePaciente(cpf) {
    const p = state.pacientes.find((x) => x.cpf === cpf);
    return p ? `${p.nome_completo} (${cpf})` : cpf;
}

function nomeProfissional(cpf) {
    const p = state.profissionais.find((x) => x.cpf === cpf);
    return p ? `${p.nome_completo} (${p.conselho_registro} ${p.numero_registro})` : cpf;
}

function nomeEstagiario(cpf) {
    if (!cpf) return "<span class='text-muted'>Nenhum</span>";
    const e = state.estagiarios.find((x) => x.cpf === cpf);
    return e ? `${e.nome_completo} (${e.curso_formacao})` : cpf;
}

function nomeEstabelecimento(id) {
    const e = state.estabelecimentos.find((x) => x.id_estabelecimento === id);
    return e ? e.nome : `#${id}`;
}

function nomeMedicamento(id) {
    if (!id) return "<span class='text-muted'>Não especificado</span>";
    const m = state.medicamentos.find((x) => x.id_medicamento === id);
    return m ? m.nome_medicamento : `#${id}`;
}

function nomeTipoParametro(id) {
    const t = state.tiposParametro.find((x) => x.id_tipo_parametro === id);
    return t ? `${t.tipo_nome} (${t.unidade_medida})` : `#${id}`;
}

function nomeCondicao(id) {
    const c = state.condicoesSaude.find((x) => x.id_condicao === id);
    return c ? `${c.nome_condicao} (${c.natureza})` : `#${id}`;
}

function openModal(title, bodyHtml, onSubmit) {
    document.getElementById("crudModalTitle").innerText = title;
    document.getElementById("crudModalBody").innerHTML = bodyHtml;
    currentSubmitHandler = onSubmit;
    modalInstance.show();
}

async function handleFormSubmit(event) {
    event.preventDefault();
    if (!currentSubmitHandler) return;
    try {
        await currentSubmitHandler(new FormData(event.target));
        modalInstance.hide();
        await refreshAll();
    } catch (err) {
        showAlert(err.message, "danger");
    }
}

async function confirmDelete(url, label) {
    if (!confirm(`Confirma a exclusão de ${label}?`)) return;
    try {
        await apiRequest(url, { method: "DELETE" });
        showAlert(`${label} removido com sucesso!`);
        await refreshAll();
    } catch (err) {
        showAlert(err.message, "danger");
    }
}

// ==========================================
// 1. RENDER DASHBOARD
// ==========================================
function renderDashboard() {
    const r = state.resumo;
    const cards = [
        { label: "Pacientes", value: r.pacientes ?? 0, icon: "bi-people" },
        { label: "Profissionais", value: r.profissionais ?? 0, icon: "bi-person-badge" },
        { label: "Estagiários", value: r.estagiarios ?? 0, icon: "bi-mortarboard" },
        { label: "Estabelecimentos", value: r.estabelecimentos ?? 0, icon: "bi-hospital" },
        { label: "Atendimentos", value: r.atendimentos ?? 0, icon: "bi-clipboard2-pulse" },
        { label: "Consultas (Histórico)", value: r.consultas_historico ?? 0, icon: "bi-journal-medical" },
        { label: "Agendamentos", value: r.agendamentos ?? 0, icon: "bi-calendar-check" },
        { label: "Medições Clínicas", value: r.medicoes_clinicas ?? 0, icon: "bi-activity" },
        { label: "Medicamentos", value: r.medicamentos ?? 0, icon: "bi-capsule" },
        { label: "Usos de Medicamento", value: r.usos_medicamento ?? 0, icon: "bi-prescription2" },
        { label: "Reações Alérgicas", value: r.reacoes_alergicas ?? 0, icon: "bi-exclamation-octagon" },
        { label: "Resultados de Exame", value: r.resultados_exame ?? 0, icon: "bi-file-earmark-medical" },
    ];
    document.getElementById("dashboard-counters").innerHTML = cards
        .map(
            (c) => `
        <div class="col-6 col-md-3 col-xl-2">
            <div class="card stat-card p-3 bg-white h-100">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <div class="fs-4 fw-bold text-primary">${c.value}</div>
                        <div class="small text-muted">${c.label}</div>
                    </div>
                    <i class="bi ${c.icon} fs-3 text-primary opacity-50"></i>
                </div>
            </div>
        </div>
    `
        )
        .join("");
}

// ==========================================
// 2. PACIENTES
// ==========================================
function renderPacientes() {
    const tbody = document.getElementById("tbody-pacientes");
    tbody.innerHTML = state.pacientes
        .map(
            (p) => `
        <tr>
            <td><span class="badge-pk">${p.cpf}</span></td>
            <td>
                <div class="fw-semibold">${p.nome_completo || "-"}</div>
                <small class="text-muted">${p.email || ""} ${p.telefone ? "• " + p.telefone : ""}</small>
            </td>
            <td>${p.data_nascimento || "-"}<br><small class="text-muted">${p.sexo_biologico || ""}</small></td>
            <td><span class="badge bg-secondary">${p.raca_cor}</span> <span class="badge bg-info text-dark">${p.estado_civil}</span></td>
            <td>SUS: ${p.cartao_sus || "-"}<br><small class="text-muted">${p.possui_plano_saude ? "Plano: " + (p.operadora_plano || "Sim") : "Sem plano privado"}</small></td>
            <td>${p.endereco_cidade || "-"}/${p.endereco_estado || "-"}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openPacienteModal(${JSON.stringify(p)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/pacientes/${p.cpf}', 'Paciente ${p.cpf}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openPacienteModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Paciente (${item.cpf})` : "Novo Paciente",
        `
        <div class="row g-3">
            <div class="col-md-4">
                <label class="form-label">CPF (11 dígitos) *</label>
                <input type="text" name="cpf" class="form-control" maxlength="11" minlength="11" value="${item?.cpf || ""}" ${isEdit ? "readonly" : "required"}>
            </div>
            <div class="col-md-8">
                <label class="form-label">Nome Completo *</label>
                <input type="text" name="nome_completo" class="form-control" value="${item?.nome_completo || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Data de Nascimento *</label>
                <input type="date" name="data_nascimento" class="form-control" value="${item?.data_nascimento || "1980-01-01"}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Sexo Biológico *</label>
                <select name="sexo_biologico" class="form-select" required>
                    <option value="Feminino" ${item?.sexo_biologico === "Feminino" ? "selected" : ""}>Feminino</option>
                    <option value="Masculino" ${item?.sexo_biologico === "Masculino" ? "selected" : ""}>Masculino</option>
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">RG</label>
                <input type="text" name="rg" class="form-control" value="${item?.rg || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">Raça/Cor (CHECK) *</label>
                <select name="raca_cor" class="form-select" required>
                    ${["branca", "preta", "parda", "amarela", "indigena"]
                        .map((v) => `<option value="${v}" ${item?.raca_cor === v ? "selected" : ""}>${v}</option>`)
                        .join("")}
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Estado Civil (CHECK) *</label>
                <select name="estado_civil" class="form-select" required>
                    ${["solteiro", "casado", "uniao_estavel", "divorciado", "viuvo"]
                        .map((v) => `<option value="${v}" ${item?.estado_civil === v ? "selected" : ""}>${v}</option>`)
                        .join("")}
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Cartão SUS</label>
                <input type="text" name="cartao_sus" class="form-control" value="${item?.cartao_sus || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">Telefone</label>
                <input type="text" name="telefone" class="form-control" value="${item?.telefone || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">E-mail</label>
                <input type="email" name="email" class="form-control" value="${item?.email || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">Ocupação</label>
                <input type="text" name="ocupacao" class="form-control" value="${item?.ocupacao || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">Possui Plano de Saúde?</label>
                <select name="possui_plano_saude" class="form-select">
                    <option value="false" ${!item?.possui_plano_saude ? "selected" : ""}>Não</option>
                    <option value="true" ${item?.possui_plano_saude ? "selected" : ""}>Sim</option>
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Operadora do Plano</label>
                <input type="text" name="operadora_plano" class="form-control" value="${item?.operadora_plano || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">Cidade / UF</label>
                <div class="input-group">
                    <input type="text" name="endereco_cidade" class="form-control" placeholder="Cidade" value="${item?.endereco_cidade || "Recife"}">
                    <input type="text" name="endereco_estado" class="form-control" style="max-width: 70px" maxlength="2" placeholder="UF" value="${item?.endereco_estado || "PE"}">
                </div>
            </div>
            <div class="col-md-6">
                <label class="form-label">Logradouro</label>
                <input type="text" name="endereco_logradouro" class="form-control" value="${item?.endereco_logradouro || ""}">
            </div>
            <div class="col-md-3">
                <label class="form-label">Bairro</label>
                <input type="text" name="endereco_bairro" class="form-control" value="${item?.endereco_bairro || ""}">
            </div>
            <div class="col-md-3">
                <label class="form-label">Contato Emergência</label>
                <input type="text" name="contato_emerg_nome" class="form-control" value="${item?.contato_emerg_nome || ""}">
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            payload.possui_plano_saude = payload.possui_plano_saude === "true";
            if (isEdit) {
                await apiRequest(`/pacientes/${item.cpf}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Paciente atualizado com sucesso!");
            } else {
                await apiRequest("/pacientes", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Paciente cadastrado com sucesso!");
            }
        }
    );
}

// ==========================================
// 3. PROFISSIONAIS E ESTAGIÁRIOS
// ==========================================
function renderProfissionais() {
    document.getElementById("tbody-profissionais").innerHTML = state.profissionais
        .map(
            (p) => `
        <tr>
            <td><span class="badge-pk">${p.cpf}</span></td>
            <td class="fw-semibold">${p.nome_completo || "-"}</td>
            <td><span class="badge bg-primary">${p.conselho_registro} ${p.numero_registro}</span></td>
            <td>${p.especialidade_area}</td>
            <td>${p.instituicao_vinculo_principal || "-"}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openProfissionalModal(${JSON.stringify(p)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/profissionais/${p.cpf}', 'Profissional ${p.cpf}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openProfissionalModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Profissional (${item.cpf})` : "Novo Profissional de Saúde",
        `
        <div class="row g-3">
            <div class="col-md-4">
                <label class="form-label">CPF (11 dígitos) *</label>
                <input type="text" name="cpf" class="form-control" maxlength="11" minlength="11" value="${item?.cpf || ""}" ${isEdit ? "readonly" : "required"}>
            </div>
            <div class="col-md-8">
                <label class="form-label">Nome Completo *</label>
                <input type="text" name="nome_completo" class="form-control" value="${item?.nome_completo || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Data de Nascimento *</label>
                <input type="date" name="data_nascimento" class="form-control" value="${item?.data_nascimento || "1985-05-15"}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Sexo Biológico *</label>
                <select name="sexo_biologico" class="form-select" required>
                    <option value="Feminino" ${item?.sexo_biologico === "Feminino" ? "selected" : ""}>Feminino</option>
                    <option value="Masculino" ${item?.sexo_biologico === "Masculino" ? "selected" : ""}>Masculino</option>
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Conselho Registro *</label>
                <input type="text" name="conselho_registro" class="form-control" placeholder="Ex: CRF-PE, CRM-PE" value="${item?.conselho_registro || "CRF-PE"}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Número Registro *</label>
                <input type="text" name="numero_registro" class="form-control" value="${item?.numero_registro || ""}" required>
            </div>
            <div class="col-md-8">
                <label class="form-label">Especialidade / Área *</label>
                <input type="text" name="especialidade_area" class="form-control" value="${item?.especialidade_area || ""}" required>
            </div>
            <div class="col-md-12">
                <label class="form-label">Instituição de Vínculo Principal</label>
                <input type="text" name="instituicao_vinculo_principal" class="form-control" value="${item?.instituicao_vinculo_principal || "Hospital das Clínicas UFPE"}">
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/profissionais/${item.cpf}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Profissional atualizado com sucesso!");
            } else {
                await apiRequest("/profissionais", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Profissional cadastrado com sucesso!");
            }
        }
    );
}

function renderEstagiarios() {
    document.getElementById("tbody-estagiarios").innerHTML = state.estagiarios
        .map(
            (e) => `
        <tr>
            <td><span class="badge-pk">${e.cpf}</span></td>
            <td class="fw-semibold">${e.nome_completo || "-"}</td>
            <td>${e.telefone || "-"}</td>
            <td>${e.instituicao_ensino}</td>
            <td>${e.curso_formacao}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openEstagiarioModal(${JSON.stringify(e)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/estagiarios/${e.cpf}', 'Estagiário ${e.cpf}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openEstagiarioModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Estagiário (${item.cpf})` : "Novo Estagiário",
        `
        <div class="row g-3">
            <div class="col-md-4">
                <label class="form-label">CPF (11 dígitos) *</label>
                <input type="text" name="cpf" class="form-control" maxlength="11" minlength="11" value="${item?.cpf || ""}" ${isEdit ? "readonly" : "required"}>
            </div>
            <div class="col-md-8">
                <label class="form-label">Nome Completo *</label>
                <input type="text" name="nome_completo" class="form-control" value="${item?.nome_completo || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Data de Nascimento *</label>
                <input type="date" name="data_nascimento" class="form-control" value="${item?.data_nascimento || "2002-01-01"}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Sexo Biológico *</label>
                <select name="sexo_biologico" class="form-select" required>
                    <option value="Feminino" ${item?.sexo_biologico === "Feminino" ? "selected" : ""}>Feminino</option>
                    <option value="Masculino" ${item?.sexo_biologico === "Masculino" ? "selected" : ""}>Masculino</option>
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Telefone</label>
                <input type="text" name="telefone" class="form-control" value="${item?.telefone || ""}">
            </div>
            <div class="col-md-6">
                <label class="form-label">Instituição de Ensino *</label>
                <input type="text" name="instituicao_ensino" class="form-control" value="${item?.instituicao_ensino || "UFPE"}" required>
            </div>
            <div class="col-md-6">
                <label class="form-label">Curso de Formação *</label>
                <input type="text" name="curso_formacao" class="form-control" value="${item?.curso_formacao || "Farmácia"}" required>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/estagiarios/${item.cpf}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Estagiário atualizado com sucesso!");
            } else {
                await apiRequest("/estagiarios", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Estagiário cadastrado com sucesso!");
            }
        }
    );
}

// ==========================================
// 4. ESTABELECIMENTOS DE SAÚDE
// ==========================================
function renderEstabelecimentos() {
    document.getElementById("tbody-estabelecimentos").innerHTML = state.estabelecimentos
        .map(
            (e) => `
        <tr>
            <td><span class="badge-pk">#${e.id_estabelecimento}</span></td>
            <td class="fw-semibold">${e.nome}</td>
            <td><span class="badge ${e.tipo_atendimento === "publico" ? "bg-success" : "bg-primary"}">${e.tipo_atendimento}</span></td>
            <td>${e.endereco_logradouro || ""}, ${e.endereco_numero || ""}</td>
            <td>${e.endereco_bairro || ""} • ${e.endereco_cidade || ""}/${e.endereco_estado || ""}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openEstabelecimentoModal(${JSON.stringify(e)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/estabelecimentos/${e.id_estabelecimento}', 'Estabelecimento #${e.id_estabelecimento}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openEstabelecimentoModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Estabelecimento (#${item.id_estabelecimento})` : "Novo Estabelecimento de Saúde",
        `
        <div class="row g-3">
            <div class="col-md-8">
                <label class="form-label">Nome do Estabelecimento *</label>
                <input type="text" name="nome" class="form-control" value="${item?.nome || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Tipo Atendimento (CHECK) *</label>
                <select name="tipo_atendimento" class="form-select" required>
                    <option value="publico" ${item?.tipo_atendimento === "publico" ? "selected" : ""}>publico</option>
                    <option value="privado" ${item?.tipo_atendimento === "privado" ? "selected" : ""}>privado</option>
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Logradouro</label>
                <input type="text" name="endereco_logradouro" class="form-control" value="${item?.endereco_logradouro || ""}">
            </div>
            <div class="col-md-2">
                <label class="form-label">Número</label>
                <input type="text" name="endereco_numero" class="form-control" value="${item?.endereco_numero || ""}">
            </div>
            <div class="col-md-4">
                <label class="form-label">Bairro</label>
                <input type="text" name="endereco_bairro" class="form-control" value="${item?.endereco_bairro || ""}">
            </div>
            <div class="col-md-5">
                <label class="form-label">Cidade</label>
                <input type="text" name="endereco_cidade" class="form-control" value="${item?.endereco_cidade || "Recife"}">
            </div>
            <div class="col-md-3">
                <label class="form-label">Estado (UF)</label>
                <input type="text" name="endereco_estado" class="form-control" maxlength="2" value="${item?.endereco_estado || "PE"}">
            </div>
            <div class="col-md-4">
                <label class="form-label">CEP</label>
                <input type="text" name="endereco_cep" class="form-control" value="${item?.endereco_cep || ""}">
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/estabelecimentos/${item.id_estabelecimento}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Estabelecimento atualizado com sucesso!");
            } else {
                await apiRequest("/estabelecimentos", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Estabelecimento criado com sucesso!");
            }
        }
    );
}

// ==========================================
// 5. ATENDIMENTOS (Antiga CONSULTA)
// ==========================================
function renderAtendimentos() {
    document.getElementById("tbody-atendimentos").innerHTML = state.atendimentos
        .map(
            (a) => `
        <tr>
            <td><span class="badge-pk">#${a.id_atendimento}</span></td>
            <td>${a.data_realizacao.replace("T", " ").slice(0, 16)}</td>
            <td class="fw-semibold">${a.especialidade_medica}</td>
            <td>${nomePaciente(a.cpf_paciente)}</td>
            <td>${nomeProfissional(a.cpf_profissional_resp)}</td>
            <td>${nomeEstagiario(a.cpf_estagiario)}</td>
            <td>${nomeEstabelecimento(a.id_estabelecimento)}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openAtendimentoModal(${JSON.stringify(a)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/atendimentos/${a.id_atendimento}', 'Atendimento #${a.id_atendimento}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openAtendimentoModal(item = null) {
    const isEdit = !!item;
    const dtVal = item?.data_realizacao ? item.data_realizacao.slice(0, 16) : "2026-11-18T09:00";
    openModal(
        isEdit ? `Editar Atendimento (#${item.id_atendimento})` : "Novo Atendimento Clínico (Tabela ATENDIMENTO)",
        `
        <div class="row g-3">
            <div class="col-md-5">
                <label class="form-label">Data e Hora de Realização *</label>
                <input type="datetime-local" name="data_realizacao" class="form-control" value="${dtVal}" required>
            </div>
            <div class="col-md-7">
                <label class="form-label">Especialidade Médica / Clínica *</label>
                <input type="text" name="especialidade_medica" class="form-control" value="${item?.especialidade_medica || "Farmácia Clínica"}" required>
            </div>
            <div class="col-md-6">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Profissional Responsável *</label>
                <select name="cpf_profissional_resp" class="form-select" required>
                    ${state.profissionais.map((p) => `<option value="${p.cpf}" ${item?.cpf_profissional_resp === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.conselho_registro})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Estagiário (Opcional)</label>
                <select name="cpf_estagiario" class="form-select">
                    <option value="">-- Sem estagiário --</option>
                    ${state.estagiarios.map((e) => `<option value="${e.cpf}" ${item?.cpf_estagiario === e.cpf ? "selected" : ""}>${e.nome_completo} (${e.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Estabelecimento de Saúde *</label>
                <select name="id_estabelecimento" class="form-select" required>
                    ${state.estabelecimentos.map((e) => `<option value="${e.id_estabelecimento}" ${item?.id_estabelecimento === e.id_estabelecimento ? "selected" : ""}>${e.nome}</option>`).join("")}
                </select>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            payload.id_estabelecimento = Number(payload.id_estabelecimento);
            if (!payload.cpf_estagiario) payload.cpf_estagiario = null;
            if (isEdit) {
                await apiRequest(`/atendimentos/${item.id_atendimento}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Atendimento atualizado com sucesso!");
            } else {
                await apiRequest("/atendimentos", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Atendimento registrado com sucesso!");
            }
        }
    );
}

// ==========================================
// 6. HISTÓRICO DE CONSULTAS (Nova CONSULTA)
// ==========================================
function renderConsultas() {
    document.getElementById("tbody-consultas").innerHTML = state.consultas
        .map(
            (c) => `
        <tr>
            <td><span class="badge-pk">#${c.id_consulta}</span></td>
            <td>${c.data_consulta}</td>
            <td class="fw-semibold">${nomePaciente(c.cpf_paciente)}</td>
            <td>${c.resumo_historico}</td>
            <td>${c.observacoes || "-"}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openConsultaModal(${JSON.stringify(c)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/consultas/${c.id_consulta}', 'Consulta #${c.id_consulta}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openConsultaModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Consulta Histórica (#${item.id_consulta})` : "Novo Registro de Histórico Clínico (Tabela CONSULTA)",
        `
        <div class="row g-3">
            <div class="col-md-7">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-5">
                <label class="form-label">Data da Consulta *</label>
                <input type="date" name="data_consulta" class="form-control" value="${item?.data_consulta || "2026-11-18"}" required>
            </div>
            <div class="col-md-12">
                <label class="form-label">Resumo do Histórico Clínico *</label>
                <textarea name="resumo_historico" class="form-control" rows="3" required>${item?.resumo_historico || ""}</textarea>
            </div>
            <div class="col-md-12">
                <label class="form-label">Observações e Conduta</label>
                <textarea name="observacoes" class="form-control" rows="2">${item?.observacoes || ""}</textarea>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/consultas/${item.id_consulta}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Histórico de consulta atualizado com sucesso!");
            } else {
                await apiRequest("/consultas", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Histórico de consulta registrado com sucesso!");
            }
        }
    );
}

// ==========================================
// 7. AGENDAMENTOS E TIPOS DE PARÂMETRO
// ==========================================
function renderAgendamentos() {
    document.getElementById("tbody-agendamentos").innerHTML = state.agendamentos
        .map((ag) => {
            const badgeClass =
                ag.status === "realizado" ? "bg-success" : ag.status === "pendente" ? "bg-warning text-dark" : "bg-secondary";
            const paramsBadges = (ag.ids_tipos_parametro || [])
                .map((id) => `<span class="badge bg-light text-dark border me-1">${nomeTipoParametro(id)}</span>`)
                .join("");
            return `
            <tr>
                <td><span class="badge-pk">#${ag.id_agendamento}</span></td>
                <td>${ag.data_hora_prevista.replace("T", " ").slice(0, 16)}</td>
                <td><span class="badge ${badgeClass}">${ag.status}</span></td>
                <td>${nomePaciente(ag.cpf_paciente)}</td>
                <td>${nomeProfissional(ag.cpf_profissional)}</td>
                <td>${paramsBadges || "<span class='text-muted small'>Nenhum</span>"}</td>
                <td>${ag.observacoes_orientacoes || "-"}</td>
                <td class="text-end">
                    <button class="btn btn-sm btn-outline-primary me-1" onclick='openAgendamentoModal(${JSON.stringify(ag)})'><i class="bi bi-pencil"></i></button>
                    <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/agendamentos/${ag.id_agendamento}', 'Agendamento #${ag.id_agendamento}')"><i class="bi bi-trash"></i></button>
                </td>
            </tr>
        `;
        })
        .join("");
}

function openAgendamentoModal(item = null) {
    const isEdit = !!item;
    const dtVal = item?.data_hora_prevista ? item.data_hora_prevista.slice(0, 16) : "2026-11-20T08:30";
    const selectedIds = new Set(item?.ids_tipos_parametro || []);
    openModal(
        isEdit ? `Editar Agendamento (#${item.id_agendamento})` : "Novo Agendamento de Medição",
        `
        <div class="row g-3">
            <div class="col-md-6">
                <label class="form-label">Data/Hora Prevista *</label>
                <input type="datetime-local" name="data_hora_prevista" class="form-control" value="${dtVal}" required>
            </div>
            <div class="col-md-6">
                <label class="form-label">Status (CHECK) *</label>
                <select name="status" class="form-select" required>
                    ${["pendente", "realizado", "cancelado"]
                        .map((s) => `<option value="${s}" ${item?.status === s ? "selected" : ""}>${s}</option>`)
                        .join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Profissional *</label>
                <select name="cpf_profissional" class="form-select" required>
                    ${state.profissionais.map((p) => `<option value="${p.cpf}" ${item?.cpf_profissional === p.cpf ? "selected" : ""}>${p.nome_completo}</option>`).join("")}
                </select>
            </div>
            <div class="col-md-12">
                <label class="form-label">Parâmetros Clínicos a Aferir (AGENDAMENTO_TIPO_PARAMETRO N:N)</label>
                <div class="border rounded p-2 bg-light">
                    ${state.tiposParametro
                        .map(
                            (tp) => `
                        <div class="form-check form-check-inline">
                            <input class="form-check-input param-checkbox" type="checkbox" value="${tp.id_tipo_parametro}" id="tp_${tp.id_tipo_parametro}" ${selectedIds.has(tp.id_tipo_parametro) ? "checked" : ""}>
                            <label class="form-check-label" for="tp_${tp.id_tipo_parametro}">${tp.tipo_nome} (${tp.unidade_medida})</label>
                        </div>
                    `
                        )
                        .join("")}
                </div>
            </div>
            <div class="col-md-12">
                <label class="form-label">Observações / Orientações</label>
                <textarea name="observacoes_orientacoes" class="form-control" rows="2">${item?.observacoes_orientacoes || ""}</textarea>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            payload.ids_tipos_parametro = Array.from(document.querySelectorAll(".param-checkbox:checked")).map((cb) => Number(cb.value));
            if (isEdit) {
                await apiRequest(`/agendamentos/${item.id_agendamento}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Agendamento atualizado com sucesso!");
            } else {
                await apiRequest("/agendamentos", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Agendamento criado com sucesso!");
            }
        }
    );
}

function renderTiposParametro() {
    document.getElementById("tbody-tipos-parametro").innerHTML = state.tiposParametro
        .map(
            (tp) => `
        <tr>
            <td><span class="badge-pk">#${tp.id_tipo_parametro}</span></td>
            <td class="fw-semibold">${tp.tipo_nome}</td>
            <td><code>${tp.unidade_medida}</code></td>
            <td>${tp.faixa_referencia || "-"}</td>
            <td>${nomeProfissional(tp.cpf_profissional_cadastrou)}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openTipoParametroModal(${JSON.stringify(tp)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/tipos-parametro/${tp.id_tipo_parametro}', 'Tipo de Parâmetro #${tp.id_tipo_parametro}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openTipoParametroModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Tipo de Parâmetro (#${item.id_tipo_parametro})` : "Novo Tipo de Parâmetro",
        `
        <div class="row g-3">
            <div class="col-md-6">
                <label class="form-label">Nome do Parâmetro *</label>
                <input type="text" name="tipo_nome" class="form-control" value="${item?.tipo_nome || ""}" required>
            </div>
            <div class="col-md-3">
                <label class="form-label">Unidade *</label>
                <input type="text" name="unidade_medida" class="form-control" value="${item?.unidade_medida || "mg/dL"}" required>
            </div>
            <div class="col-md-3">
                <label class="form-label">Faixa Referência</label>
                <input type="text" name="faixa_referencia" class="form-control" value="${item?.faixa_referencia || ""}">
            </div>
            <div class="col-md-12">
                <label class="form-label">Profissional que Cadastrou *</label>
                <select name="cpf_profissional_cadastrou" class="form-select" required>
                    ${state.profissionais.map((p) => `<option value="${p.cpf}" ${item?.cpf_profissional_cadastrou === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/tipos-parametro/${item.id_tipo_parametro}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Tipo de parâmetro atualizado!");
            } else {
                await apiRequest("/tipos-parametro", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Tipo de parâmetro criado!");
            }
        }
    );
}

// ==========================================
// 8. MEDIÇÕES CLÍNICAS (FK id_atendimento)
// ==========================================
function renderMedicoes() {
    document.getElementById("tbody-medicoes").innerHTML = state.medicoes
        .map(
            (m) => `
        <tr>
            <td><span class="badge-pk">#${m.id_medicao}</span></td>
            <td>${m.data_hora.replace("T", " ").slice(0, 16)}</td>
            <td>${nomePaciente(m.cpf_paciente)}</td>
            <td>${nomeTipoParametro(m.id_tipo_parametro)}</td>
            <td class="fw-bold text-primary">${m.valor}</td>
            <td>${m.id_agendamento ? `<span class="badge bg-light text-dark border">Agend. #${m.id_agendamento}</span>` : "-"}</td>
            <td>${m.id_atendimento ? `<span class="badge bg-info text-dark">Atend. #${m.id_atendimento}</span>` : "-"}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openMedicaoModal(${JSON.stringify(m)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/medicoes/${m.id_medicao}', 'Medição #${m.id_medicao}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openMedicaoModal(item = null) {
    const isEdit = !!item;
    const dtVal = item?.data_hora ? item.data_hora.slice(0, 16) : "2026-11-18T10:00";
    openModal(
        isEdit ? `Editar Medição Clínica (#${item.id_medicao})` : "Nova Medição Clínica",
        `
        <div class="row g-3">
            <div class="col-md-6">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Tipo de Parâmetro *</label>
                <select name="id_tipo_parametro" class="form-select" required>
                    ${state.tiposParametro.map((tp) => `<option value="${tp.id_tipo_parametro}" ${item?.id_tipo_parametro === tp.id_tipo_parametro ? "selected" : ""}>${tp.tipo_nome} (${tp.unidade_medida})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Valor Aferido *</label>
                <input type="text" name="valor" class="form-control" value="${item?.valor || ""}" required>
            </div>
            <div class="col-md-6">
                <label class="form-label">Data e Hora *</label>
                <input type="datetime-local" name="data_hora" class="form-control" value="${dtVal}" required>
            </div>
            <div class="col-md-6">
                <label class="form-label">Agendamento Vinculado (Opcional)</label>
                <select name="id_agendamento" class="form-select">
                    <option value="">-- Nenhum --</option>
                    ${state.agendamentos.map((ag) => `<option value="${ag.id_agendamento}" ${item?.id_agendamento === ag.id_agendamento ? "selected" : ""}>#${ag.id_agendamento} - ${ag.data_hora_prevista.slice(0, 10)} (${ag.cpf_paciente})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Atendimento Vinculado (FK id_atendimento, Opcional)</label>
                <select name="id_atendimento" class="form-select">
                    <option value="">-- Nenhum --</option>
                    ${state.atendimentos.map((at) => `<option value="${at.id_atendimento}" ${item?.id_atendimento === at.id_atendimento ? "selected" : ""}>#${at.id_atendimento} - ${at.especialidade_medica} (${at.cpf_paciente})</option>`).join("")}
                </select>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            payload.id_tipo_parametro = Number(payload.id_tipo_parametro);
            payload.id_agendamento = payload.id_agendamento ? Number(payload.id_agendamento) : null;
            payload.id_atendimento = payload.id_atendimento ? Number(payload.id_atendimento) : null;
            if (isEdit) {
                await apiRequest(`/medicoes/${item.id_medicao}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Medição clínica atualizada!");
            } else {
                await apiRequest("/medicoes", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Medição clínica criada!");
            }
        }
    );
}

// ==========================================
// 9. MEDICAMENTOS E USO DE MEDICAMENTO (PK COMPOSTA)
// ==========================================
function renderUsosMedicamento() {
    document.getElementById("tbody-uso-medicamentos").innerHTML = state.usosMedicamento
        .map(
            (u) => `
        <tr>
            <td>
                <div class="fw-semibold">${nomePaciente(u.cpf_paciente)}</div>
                <div class="text-primary small fw-semibold">${nomeMedicamento(u.id_medicamento)}</div>
                <span class="badge-pk">Início: ${u.data_inicio}</span>
            </td>
            <td>${u.dose_prescrita} • ${u.forma_farmaceutica} (${u.via_administracao})</td>
            <td>${u.frequencia_uso}</td>
            <td><span class="badge ${u.origem_uso === "prescrito" ? "bg-success" : "bg-warning text-dark"}">${u.origem_uso}</span></td>
            <td>${u.data_termino || "<span class='text-success small fw-semibold'>Em uso contínuo</span>"}</td>
            <td>${u.instrucoes_adicionais || "-"}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openUsoMedicamentoModal(${JSON.stringify(u)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/uso-medicamentos/${u.cpf_paciente}/${u.id_medicamento}/${u.data_inicio}', 'Uso (${u.cpf_paciente}, Med #${u.id_medicamento}, ${u.data_inicio})')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openUsoMedicamentoModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit
            ? `Editar Uso de Medicamento [PK: ${item.cpf_paciente} / #${item.id_medicamento} / ${item.data_inicio}]`
            : "Novo Uso de Medicamento (PK Composta)",
        `
        <div class="row g-3">
            <div class="col-md-5">
                <label class="form-label">Paciente (PK) *</label>
                <select name="cpf_paciente" class="form-select" ${isEdit ? "disabled" : "required"}>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Medicamento (PK) *</label>
                <select name="id_medicamento" class="form-select" ${isEdit ? "disabled" : "required"}>
                    ${state.medicamentos.map((m) => `<option value="${m.id_medicamento}" ${item?.id_medicamento === m.id_medicamento ? "selected" : ""}>${m.nome_medicamento}</option>`).join("")}
                </select>
            </div>
            <div class="col-md-3">
                <label class="form-label">Data Início (PK) *</label>
                <input type="date" name="data_inicio" class="form-control" value="${item?.data_inicio || "2026-11-18"}" ${isEdit ? "readonly" : "required"}>
            </div>
            <div class="col-md-4">
                <label class="form-label">Dose Prescrita *</label>
                <input type="text" name="dose_prescrita" class="form-control" placeholder="Ex: 50 mg" value="${item?.dose_prescrita || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Forma Farmacêutica *</label>
                <input type="text" name="forma_farmaceutica" class="form-control" placeholder="Ex: Comprimido" value="${item?.forma_farmaceutica || "Comprimido"}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Via de Administração *</label>
                <input type="text" name="via_administracao" class="form-control" placeholder="Ex: Oral" value="${item?.via_administracao || "Oral"}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Frequência de Uso *</label>
                <input type="text" name="frequencia_uso" class="form-control" placeholder="Ex: 12 em 12 horas" value="${item?.frequencia_uso || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Origem do Uso (CHECK) *</label>
                <select name="origem_uso" class="form-select" required>
                    <option value="prescrito" ${item?.origem_uso === "prescrito" ? "selected" : ""}>prescrito</option>
                    <option value="conta_propria" ${item?.origem_uso === "conta_propria" ? "selected" : ""}>conta_propria</option>
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Data de Término (Opcional)</label>
                <input type="date" name="data_termino" class="form-control" value="${item?.data_termino || ""}">
            </div>
            <div class="col-md-12">
                <label class="form-label">Instruções Adicionais</label>
                <textarea name="instrucoes_adicionais" class="form-control" rows="2">${item?.instrucoes_adicionais || ""}</textarea>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (!payload.data_termino) payload.data_termino = null;
            if (isEdit) {
                await apiRequest(`/uso-medicamentos/${item.cpf_paciente}/${item.id_medicamento}/${item.data_inicio}`, {
                    method: "PUT",
                    body: JSON.stringify(payload),
                });
                showAlert("Uso de medicamento atualizado com sucesso!");
            } else {
                payload.id_medicamento = Number(payload.id_medicamento);
                await apiRequest("/uso-medicamentos", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Uso de medicamento cadastrado com sucesso!");
            }
        }
    );
}

function renderMedicamentos() {
    document.getElementById("tbody-medicamentos").innerHTML = state.medicamentos
        .map(
            (m) => `
        <tr>
            <td><span class="badge-pk">#${m.id_medicamento}</span></td>
            <td class="fw-semibold">${m.nome_medicamento}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openMedicamentoModal(${JSON.stringify(m)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/medicamentos/${m.id_medicamento}', 'Medicamento #${m.id_medicamento}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openMedicamentoModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Medicamento (#${item.id_medicamento})` : "Novo Medicamento",
        `
        <div class="mb-3">
            <label class="form-label">Nome do Medicamento *</label>
            <input type="text" name="nome_medicamento" class="form-control" value="${item?.nome_medicamento || ""}" required>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/medicamentos/${item.id_medicamento}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Medicamento atualizado!");
            } else {
                await apiRequest("/medicamentos", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Medicamento criado!");
            }
        }
    );
}

// ==========================================
// 10. EXAMES, ALERGIAS E CONDIÇÕES
// ==========================================
function renderResultadosExame() {
    document.getElementById("tbody-resultados-exame").innerHTML = state.resultadosExame
        .map(
            (r) => `
        <tr>
            <td><span class="badge-pk">#${r.id_resultado}</span></td>
            <td class="fw-semibold">${nomePaciente(r.cpf_paciente)}</td>
            <td>${r.resultado_textual}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openResultadoExameModal(${JSON.stringify(r)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/resultados-exame/${r.id_resultado}', 'Resultado #${r.id_resultado}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openResultadoExameModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Resultado de Exame (#${item.id_resultado})` : "Novo Resultado de Exame",
        `
        <div class="row g-3">
            <div class="col-md-12">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-12">
                <label class="form-label">Resultado Textual *</label>
                <textarea name="resultado_textual" class="form-control" rows="3" required>${item?.resultado_textual || ""}</textarea>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/resultados-exame/${item.id_resultado}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Resultado de exame atualizado!");
            } else {
                await apiRequest("/resultados-exame", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Resultado de exame criado!");
            }
        }
    );
}

function renderReacoesAlergicas() {
    document.getElementById("tbody-reacoes-alergicas").innerHTML = state.reacoesAlergicas
        .map(
            (r) => `
        <tr>
            <td><span class="badge-pk">#${r.id_reacao}</span></td>
            <td>${nomePaciente(r.cpf_paciente)}</td>
            <td>${nomeMedicamento(r.id_medicamento)}</td>
            <td>${r.data_ocorrencia || "-"}</td>
            <td>${r.descricao_reacao}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openReacaoAlergicaModal(${JSON.stringify(r)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/reacoes-alergicas/${r.id_reacao}', 'Reação Alérgica #${r.id_reacao}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openReacaoAlergicaModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Reação Alérgica (#${item.id_reacao})` : "Nova Reação Alérgica",
        `
        <div class="row g-3">
            <div class="col-md-6">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Medicamento Associado (Opcional)</label>
                <select name="id_medicamento" class="form-select">
                    <option value="">-- Não especificado --</option>
                    ${state.medicamentos.map((m) => `<option value="${m.id_medicamento}" ${item?.id_medicamento === m.id_medicamento ? "selected" : ""}>${m.nome_medicamento}</option>`).join("")}
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label">Data de Ocorrência</label>
                <input type="date" name="data_ocorrencia" class="form-control" value="${item?.data_ocorrencia || "2026-11-01"}">
            </div>
            <div class="col-md-8">
                <label class="form-label">Descrição da Reação *</label>
                <input type="text" name="descricao_reacao" class="form-control" value="${item?.descricao_reacao || ""}" required>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            payload.id_medicamento = payload.id_medicamento ? Number(payload.id_medicamento) : null;
            if (!payload.data_ocorrencia) payload.data_ocorrencia = null;
            if (isEdit) {
                await apiRequest(`/reacoes-alergicas/${item.id_reacao}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Reação alérgica atualizada!");
            } else {
                await apiRequest("/reacoes-alergicas", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Reação alérgica registrada!");
            }
        }
    );
}

function renderCondicoesSaude() {
    document.getElementById("tbody-condicoes-saude").innerHTML = state.condicoesSaude
        .map(
            (c) => `
        <tr>
            <td><span class="badge-pk">#${c.id_condicao}</span></td>
            <td class="fw-semibold">${c.nome_condicao}</td>
            <td><span class="badge ${c.natureza === "cronica" ? "bg-danger" : "bg-warning text-dark"}">${c.natureza}</span></td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openCondicaoSaudeModal(${JSON.stringify(c)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/condicoes-saude/${c.id_condicao}', 'Condição #${c.id_condicao}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openCondicaoSaudeModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Condição de Saúde (#${item.id_condicao})` : "Nova Condição de Saúde",
        `
        <div class="row g-3">
            <div class="col-md-8">
                <label class="form-label">Nome da Condição *</label>
                <input type="text" name="nome_condicao" class="form-control" value="${item?.nome_condicao || ""}" required>
            </div>
            <div class="col-md-4">
                <label class="form-label">Natureza (CHECK) *</label>
                <select name="natureza" class="form-select" required>
                    <option value="cronica" ${item?.natureza === "cronica" ? "selected" : ""}>cronica</option>
                    <option value="aguda" ${item?.natureza === "aguda" ? "selected" : ""}>aguda</option>
                </select>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            if (isEdit) {
                await apiRequest(`/condicoes-saude/${item.id_condicao}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Condição de saúde atualizada!");
            } else {
                await apiRequest("/condicoes-saude", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Condição de saúde criada!");
            }
        }
    );
}

function renderCondicoesPaciente() {
    document.getElementById("tbody-condicoes-paciente").innerHTML = state.condicoesPaciente
        .map(
            (cp) => `
        <tr>
            <td><span class="badge-pk">#${cp.id_condicao_paciente}</span></td>
            <td>${nomePaciente(cp.cpf_paciente)}</td>
            <td>${nomeCondicao(cp.id_condicao)}</td>
            <td>${cp.data_inicio_sintomas_diagnostico}</td>
            <td class="text-end">
                <button class="btn btn-sm btn-outline-primary me-1" onclick='openCondicaoPacienteModal(${JSON.stringify(cp)})'><i class="bi bi-pencil"></i></button>
                <button class="btn btn-sm btn-outline-danger" onclick="confirmDelete('/condicoes-paciente/${cp.id_condicao_paciente}', 'Condição do Paciente #${cp.id_condicao_paciente}')"><i class="bi bi-trash"></i></button>
            </td>
        </tr>
    `
        )
        .join("");
}

function openCondicaoPacienteModal(item = null) {
    const isEdit = !!item;
    openModal(
        isEdit ? `Editar Condição do Paciente (#${item.id_condicao_paciente})` : "Vincular Condição ao Paciente",
        `
        <div class="row g-3">
            <div class="col-md-6">
                <label class="form-label">Paciente *</label>
                <select name="cpf_paciente" class="form-select" required>
                    ${state.pacientes.map((p) => `<option value="${p.cpf}" ${item?.cpf_paciente === p.cpf ? "selected" : ""}>${p.nome_completo} (${p.cpf})</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Condição de Saúde *</label>
                <select name="id_condicao" class="form-select" required>
                    ${state.condicoesSaude.map((c) => `<option value="${c.id_condicao}" ${item?.id_condicao === c.id_condicao ? "selected" : ""}>${c.nome_condicao}</option>`).join("")}
                </select>
            </div>
            <div class="col-md-6">
                <label class="form-label">Data de Início / Diagnóstico *</label>
                <input type="date" name="data_inicio_sintomas_diagnostico" class="form-control" value="${item?.data_inicio_sintomas_diagnostico || "2026-01-10"}" required>
            </div>
        </div>
        `,
        async (fd) => {
            const payload = Object.fromEntries(fd.entries());
            payload.id_condicao = Number(payload.id_condicao);
            if (isEdit) {
                await apiRequest(`/condicoes-paciente/${item.id_condicao_paciente}`, { method: "PUT", body: JSON.stringify(payload) });
                showAlert("Vínculo atualizado!");
            } else {
                await apiRequest("/condicoes-paciente", { method: "POST", body: JSON.stringify(payload) });
                showAlert("Condição vinculada ao paciente!");
            }
        }
    );
}

// ==========================================
// 11. CONSULTAS & RELATÓRIOS (GET /relatorios)
// ==========================================
let relatorios = [];

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

function formatarCelula(value) {
    if (value === null || value === undefined) return "<span class='text-muted'>—</span>";
    if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(value)) {
        return escapeHtml(new Date(value).toLocaleString("pt-BR"));
    }
    if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
        const [y, m, d] = value.split("-");
        return `${d}/${m}/${y}`;
    }
    return escapeHtml(value);
}

function rotuloColuna(col) {
    const texto = col.replace(/_/g, " ");
    return texto.charAt(0).toUpperCase() + texto.slice(1);
}

async function carregarRelatorios() {
    try {
        relatorios = await apiRequest("/relatorios");
        document.getElementById("relatorio-select").innerHTML = relatorios
            .map((r) => `<option value="${r.id}">${escapeHtml(r.titulo)}</option>`)
            .join("");
        atualizarInfoRelatorio();
        await executarRelatorio();
    } catch (err) {
        showAlert(`Falha ao carregar as consultas: ${err.message}`, "danger");
    }
}

function renderFiltroPacienteRelatorio() {
    const select = document.getElementById("relatorio-paciente");
    const atual = select.value;
    select.innerHTML =
        `<option value="">Todos os pacientes</option>` +
        state.pacientes
            .map((p) => `<option value="${p.cpf}">${escapeHtml(p.nome_completo)} (${p.cpf})</option>`)
            .join("");
    select.value = state.pacientes.some((p) => p.cpf === atual) ? atual : "";
}

function relatorioSelecionado() {
    const id = document.getElementById("relatorio-select").value;
    return relatorios.find((r) => r.id === id);
}

function atualizarInfoRelatorio() {
    const rel = relatorioSelecionado();
    if (!rel) return;
    document.getElementById("relatorio-descricao").textContent = rel.descricao;
    document.getElementById("relatorio-sql").textContent = rel.sql;
    document.getElementById("relatorio-filtro-wrapper").classList.toggle("d-none", !rel.filtra_paciente);
    document.getElementById("relatorio-thead").innerHTML = "";
    document.getElementById("relatorio-tbody").innerHTML = "";
}

async function executarRelatorio() {
    const rel = relatorioSelecionado();
    if (!rel) return;
    const cpf = document.getElementById("relatorio-paciente").value;
    const query = rel.filtra_paciente && cpf ? `?cpf_paciente=${encodeURIComponent(cpf)}` : "";
    try {
        const resultado = await apiRequest(`/relatorios/${rel.id}${query}`);
        document.getElementById("relatorio-thead").innerHTML =
            "<tr>" + resultado.colunas.map((c) => `<th>${escapeHtml(rotuloColuna(c))}</th>`).join("") + "</tr>";
        document.getElementById("relatorio-tbody").innerHTML = resultado.linhas.length
            ? resultado.linhas
                  .map((linha) => "<tr>" + resultado.colunas.map((c) => `<td>${formatarCelula(linha[c])}</td>`).join("") + "</tr>")
                  .join("")
            : `<tr><td colspan="${resultado.colunas.length}" class="text-center text-muted py-4">Nenhum registro encontrado.</td></tr>`;
    } catch (err) {
        showAlert(`Erro ao executar a consulta: ${err.message}`, "danger");
    }
}
