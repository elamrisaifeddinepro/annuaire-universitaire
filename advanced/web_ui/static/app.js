const statusEl = document.getElementById("status");
const tbody = document.querySelector("#results tbody");
const emptyState = document.getElementById("emptyState");
const resultsWrap = document.getElementById("resultsWrap");
const adminPanel = document.getElementById("adminPanel");
const adminContent = document.getElementById("adminContent");
const btnAdminLogout = document.getElementById("btnAdminLogout");
const btnAdminAdd = document.getElementById("btnAdminAdd");

let adminMode = false;
let allAdminMembers = [];
let editingMemberId = null;

function setStatus(msg) {
  statusEl.textContent = msg || "";
}

function showEmpty(show = true) {
  emptyState.classList.toggle("hidden", !show);
  resultsWrap.classList.toggle("hidden", show);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatCategory(cat) {
  const value = (cat || "").toLowerCase();
  if (value === "professeur") return "Professeur";
  if (value === "auxiliaire") return "Auxiliaire";
  if (value === "etudiant") return "Étudiant";
  return value || "-";
}

function categoryBadge(cat) {
  const value = (cat || "").toLowerCase();
  const safeClass = ["professeur", "auxiliaire", "etudiant"].includes(value)
    ? value
    : "professeur";
  return `<span class="badge badge-${safeClass}">${escapeHtml(formatCategory(value))}</span>`;
}

function redlistBadge(isRed) {
  return isRed
    ? `<span class="badge badge-red">Masqué</span>`
    : `<span class="badge badge-ok">Visible</span>`;
}

function updateAdminColumns(show) {
  document.querySelectorAll(".admin-only-col").forEach((el) => {
    el.classList.toggle("hidden", !show);
  });
}

function renderRows(rows, isAdmin = false) {
  tbody.innerHTML = "";

  if (!rows || rows.length === 0) {
    showEmpty(true);
    updateAdminColumns(isAdmin);
    return;
  }

  showEmpty(false);

  for (const m of rows) {
    const tr = document.createElement("tr");

    const isFilteredRecord =
      m &&
      typeof m === "object" &&
      "status" in m &&
      !("categorie" in m);

    if (isFilteredRecord) {
      tr.innerHTML = `
        <td>${escapeHtml(m.nom || "")}</td>
        <td>${escapeHtml(m.prenom || "")}</td>
        <td>-</td>
        <td>-</td>
        <td>-</td>
        <td>-</td>
        <td>-</td>
        ${
          isAdmin
            ? `<td>-</td><td>${redlistBadge(true)}</td><td>-</td>`
            : ""
        }
      `;
    } else {
      tr.innerHTML = `
        <td>${escapeHtml(m.nom ?? "")}</td>
        <td>${escapeHtml(m.prenom ?? "")}</td>
        <td>${categoryBadge(m.categorie ?? "")}</td>
        <td>${escapeHtml(m.matricule ?? "")}</td>
        <td>${escapeHtml(m.email ?? "")}</td>
        <td>${escapeHtml(m.tel_bureau ?? "")}</td>
        <td>${escapeHtml(m.domaine ?? "")}</td>
        ${
          isAdmin
            ? `
              <td>${escapeHtml(m.id ?? "")}</td>
              <td>${redlistBadge(Boolean(m.redlist))}</td>
              <td>
                <div class="row-actions">
                  <button class="btn btn-secondary btn-edit" data-id="${escapeHtml(m.id ?? "")}">
                    Modifier
                  </button>
                  <button
                    class="btn btn-warning btn-redlist"
                    data-id="${escapeHtml(m.id ?? "")}"
                    data-red="${m.redlist ? "0" : "1"}"
                  >
                    ${m.redlist ? "Redlist OFF" : "Redlist ON"}
                  </button>
                  <button class="btn btn-danger btn-delete" data-id="${escapeHtml(m.id ?? "")}">
                    Supprimer
                  </button>
                </div>
              </td>
            `
            : ""
        }
      `;
    }

    tbody.appendChild(tr);
  }

  updateAdminColumns(isAdmin);
}

async function apiGet(url) {
  const res = await fetch(url);
  const data = await res.json().catch(() => ({
    ok: false,
    error: "Réponse JSON invalide"
  }));

  if (!res.ok) {
    const detail = data.detail || data.error || res.statusText;
    throw new Error(detail);
  }

  if (!data.ok) {
    throw new Error(data.error || "Erreur API");
  }

  return data;
}

async function apiAdmin(url, method = "GET", body = null) {
  const pass = document.getElementById("adminPass").value.trim();

  if (!pass) {
    throw new Error("Veuillez saisir le mot de passe administrateur.");
  }

  const headers = { "X-Admin-Password": pass };
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(url, {
    method,
    headers,
    body: body ? JSON.stringify(body) : null
  });

  const data = await res.json().catch(() => ({
    ok: false,
    error: "Réponse JSON invalide"
  }));

  if (!res.ok) {
    const detail = data.detail || data.error || res.statusText;
    throw new Error(detail);
  }

  if (!data.ok) {
    throw new Error(data.error || "Erreur API");
  }

  return data;
}

async function loadDomains() {
  const domainSelect = document.getElementById("domain");
  domainSelect.innerHTML = "";

  try {
    const r = await apiGet("/api/domains");
    const domains = r.data || [];

    if (domains.length === 0) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "Aucun domaine";
      domainSelect.appendChild(opt);
      return;
    }

    for (const d of domains) {
      const opt = document.createElement("option");
      opt.value = d;
      opt.textContent = d;
      domainSelect.appendChild(opt);
    }
  } catch (e) {
    setStatus("Erreur domaines : " + e.message);
  }
}

function clearAddForm() {
  document.getElementById("a_nom").value = "";
  document.getElementById("a_prenom").value = "";
  document.getElementById("a_email").value = "";
  document.getElementById("a_domaine").value = "";
  document.getElementById("a_matricule").value = "";
  document.getElementById("a_tel").value = "";
  document.getElementById("a_categorie").value = "professeur";

  editingMemberId = null;
  btnAdminAdd.textContent = "Ajouter";
}

function fillAddForm(member) {
  document.getElementById("a_nom").value = member.nom ?? "";
  document.getElementById("a_prenom").value = member.prenom ?? "";
  document.getElementById("a_email").value = member.email ?? "";
  document.getElementById("a_domaine").value = member.domaine ?? "";
  document.getElementById("a_matricule").value = member.matricule ?? "";
  document.getElementById("a_tel").value = member.tel_bureau ?? "";
  document.getElementById("a_categorie").value = member.categorie ?? "professeur";

  editingMemberId = member.id;
  btnAdminAdd.textContent = "Enregistrer les modifications";
}

function getAddFormPayload() {
  return {
    nom: document.getElementById("a_nom").value.trim(),
    prenom: document.getElementById("a_prenom").value.trim(),
    categorie: document.getElementById("a_categorie").value,
    email: document.getElementById("a_email").value.trim(),
    domaine: document.getElementById("a_domaine").value.trim(),
    matricule: document.getElementById("a_matricule").value.trim() || null,
    tel_bureau: document.getElementById("a_tel").value.trim() || null
  };
}

async function refreshAdminList() {
  const r = await apiAdmin("/api/admin/members");
  allAdminMembers = r.data || [];
  renderRows(allAdminMembers, true);
  setStatus(`Administration : ${allAdminMembers.length} membre(s) chargés.`);
}

function openAdminPanel() {
  adminPanel.classList.remove("hidden");
  adminPanel.scrollIntoView({ behavior: "smooth", block: "start" });
}

function closeAdminPanel() {
  adminPanel.classList.add("hidden");
}

function setAdminLoggedIn(logged) {
  adminMode = logged;
  adminContent.classList.toggle("hidden", !logged);
  btnAdminLogout.classList.toggle("hidden", !logged);

  if (!logged) {
    updateAdminColumns(false);
    editingMemberId = null;
    btnAdminAdd.textContent = "Ajouter";
  }
}

function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));

      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });
}

document.getElementById("btnFind").addEventListener("click", async () => {
  const q = document.getElementById("q").value.trim();

  if (!q) {
    setStatus("Veuillez entrer une valeur à rechercher.");
    return;
  }

  try {
    setStatus("Recherche en cours...");
    const r = await apiGet("/api/find?q=" + encodeURIComponent(q));
    renderRows(r.data, false);
    setStatus(`${r.data.length} résultat(s) trouvé(s).`);
  } catch (e) {
    showEmpty(true);
    tbody.innerHTML = "";
    setStatus("Recherche : " + e.message);
  }
});

document.getElementById("btnListCategory").addEventListener("click", async () => {
  const cat = document.getElementById("category").value;

  try {
    setStatus("Chargement...");
    const r = await apiGet("/api/members?category=" + encodeURIComponent(cat));
    renderRows(r.data, false);
    setStatus(`Catégorie "${formatCategory(cat)}" : ${r.data.length} résultat(s).`);
  } catch (e) {
    showEmpty(true);
    tbody.innerHTML = "";
    setStatus("Catégorie : " + e.message);
  }
});

document.getElementById("btnListDomain").addEventListener("click", async () => {
  const d = document.getElementById("domain").value;

  if (!d) {
    setStatus("Aucun domaine disponible.");
    return;
  }

  try {
    setStatus("Chargement...");
    const r = await apiGet("/api/professors?domain=" + encodeURIComponent(d));
    renderRows(r.data, false);
    setStatus(`Domaine "${d}" : ${r.data.length} professeur(s).`);
  } catch (e) {
    showEmpty(true);
    tbody.innerHTML = "";
    setStatus("Domaine : " + e.message);
  }
});

document.getElementById("btnReset").addEventListener("click", () => {
  document.getElementById("q").value = "";
  document.getElementById("category").value = "professeur";
  showEmpty(true);
  tbody.innerHTML = "";
  setStatus("Filtres réinitialisés.");
});

document.querySelectorAll(".quick-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.getElementById("category").value = btn.dataset.category;
    document.getElementById("btnListCategory").click();
  });
});

document.getElementById("btnToggleAdmin").addEventListener("click", openAdminPanel);
document.getElementById("btnCloseAdmin").addEventListener("click", closeAdminPanel);

document.getElementById("btnAdminLogin").addEventListener("click", async () => {
  try {
    setStatus("Connexion administrateur...");
    await refreshAdminList();
    setAdminLoggedIn(true);
  } catch (e) {
    setAdminLoggedIn(false);
    setStatus("Administration : " + e.message);
  }
});

btnAdminLogout.addEventListener("click", () => {
  setAdminLoggedIn(false);
  clearAddForm();
  setStatus("Déconnexion administrateur effectuée.");
});

document.getElementById("btnAdminList").addEventListener("click", async () => {
  try {
    await refreshAdminList();
  } catch (e) {
    setStatus("Administration : " + e.message);
  }
});

btnAdminAdd.addEventListener("click", async () => {
  try {
    const payload = getAddFormPayload();

    if (editingMemberId) {
      setStatus("Modification du membre...");
      await apiAdmin(
        "/api/admin/members/" + encodeURIComponent(editingMemberId),
        "PUT",
        payload
      );
      setStatus("Membre modifié avec succès.");
    } else {
      setStatus("Ajout du membre...");
      const r = await apiAdmin("/api/admin/members", "POST", payload);
      setStatus(`Membre ajouté avec succès. ID : ${r.data.id}`);
    }

    clearAddForm();
    await refreshAdminList();
    document.querySelector('[data-tab="tab-list"]').click();
  } catch (e) {
    setStatus("Administration : " + e.message);
  }
});

document.getElementById("btnClearAddForm").addEventListener("click", clearAddForm);

tbody.addEventListener("click", async (event) => {
  const target = event.target;

  if (target.classList.contains("btn-delete")) {
    const id = target.dataset.id;

    if (!confirm("Voulez-vous vraiment supprimer ce membre ?")) {
      return;
    }

    try {
      await apiAdmin("/api/admin/members/" + encodeURIComponent(id), "DELETE");
      setStatus("Membre supprimé avec succès.");
      await refreshAdminList();
    } catch (e) {
      setStatus("Administration : " + e.message);
    }
    return;
  }

  if (target.classList.contains("btn-redlist")) {
    const id = target.dataset.id;
    const redlisted = target.dataset.red === "1";

    try {
      await apiAdmin(
        "/api/admin/members/" + encodeURIComponent(id) + "/redlist",
        "POST",
        { redlisted }
      );
      setStatus("Redlist mise à jour.");
      await refreshAdminList();
    } catch (e) {
      setStatus("Administration : " + e.message);
    }
    return;
  }

  if (target.classList.contains("btn-edit")) {
    const id = target.dataset.id;
    const member = allAdminMembers.find((m) => String(m.id) === String(id));

    if (!member) {
      setStatus("Membre introuvable pour modification.");
      return;
    }

    fillAddForm(member);
    document.querySelector('[data-tab="tab-add"]').click();
    setStatus(`Modification du membre : ${member.nom} ${member.prenom}`);
  }
});

document.getElementById("q").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    document.getElementById("btnFind").click();
  }
});

setupTabs();
loadDomains();
showEmpty(true);
updateAdminColumns(false);