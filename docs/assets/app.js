(function () {
  "use strict";

  // 1. Menu mobile
  const navToggle = document.getElementById("nav-toggle");
  const mainNav = document.getElementById("main-nav");
  if (navToggle && mainNav) {
    navToggle.addEventListener("click", function () {
      const open = mainNav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
    mainNav.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        mainNav.classList.remove("open");
        navToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  // 2. Barra fechavel de oferta mobile
  const mobileBar = document.getElementById("mobile-offer-bar");
  const mobileClose = document.getElementById("mobile-offer-close");
  if (mobileBar && mobileClose) {
    try {
      if (sessionStorage.getItem("portal_mobile_offer_closed") === "1") {
        mobileBar.classList.add("hidden");
      }
    } catch (_) {}
    mobileClose.addEventListener("click", function () {
      mobileBar.classList.add("hidden");
      try {
        sessionStorage.setItem("portal_mobile_offer_closed", "1");
      } catch (_) {}
    });
  }

  // 3. Ferramenta 1: Consulta Rapida Calendario Bolsa Familia
  const selectMes = document.getElementById("cal-mes");
  const selectNis = document.getElementById("cal-nis");
  const calResultado = document.getElementById("cal-resultado");

  function renderCalendario(dados) {
    if (!selectMes || !selectNis || !calResultado || !dados || !Array.isArray(dados.meses)) {
      return;
    }
    const hoje = new Date();
    const chaveAtual = hoje.getFullYear() + "-" + String(hoje.getMonth() + 1).padStart(2, "0");

    selectMes.innerHTML = "";
    dados.meses.forEach(function (m) {
      const opt = document.createElement("option");
      opt.value = m.chave;
      opt.textContent = m.rotulo + (m.antecipado ? " (Antecipado)" : "");
      if (m.chave === chaveAtual) opt.selected = true;
      selectMes.appendChild(opt);
    });

    function atualizarConsulta() {
      const mesEscolhido = dados.meses.find(function (m) { return m.chave === selectMes.value; }) || dados.meses[0];
      const nis = selectNis.value;
      const item = mesEscolhido && mesEscolhido.pagamentos ? mesEscolhido.pagamentos[nis] : null;
      if (!item) return;

      calResultado.innerHTML =
        '<div>Pagamento previsto para <strong>NIS final ' + nis + "</strong> em <strong>" + mesEscolhido.rotulo + "</strong>:</div>" +
        '<div class="result-big">' + item.data_br + " (" + item.dia_semana + ")</div>" +
        '<div class="result-note">Período do mês: ' + mesEscolhido.inicio_br + " a " + mesEscolhido.fim_br + ". " + mesEscolhido.observacao + "</div>";
    }

    selectMes.addEventListener("change", atualizarConsulta);
    selectNis.addEventListener("change", atualizarConsulta);
    atualizarConsulta();
  }

  if (selectMes && selectNis && calResultado) {
    const fallbackEl = document.getElementById("calendario-fallback");
    let fallbackData = null;
    if (fallbackEl && fallbackEl.textContent) {
      try { fallbackData = JSON.parse(fallbackEl.textContent); } catch (_) {}
    }

    fetch("data/calendario.json")
      .then(function (resp) {
        if (!resp.ok) throw new Error("HTTP " + resp.status);
        return resp.json();
      })
      .then(function (dados) { renderCalendario(dados); })
      .catch(function () {
        if (fallbackData) {
          renderCalendario(fallbackData);
        } else {
          calResultado.textContent = "Não foi possível carregar o calendário no momento.";
        }
      });
  }

  // 4. Ferramenta 2: Calculadora Estimada do Bolsa Familia
  const formCalc = document.getElementById("calc-form");
  const calcOut = document.getElementById("calc-resultado");

  function formatarBRL(valor) {
    return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
  }

  function calcularBeneficio() {
    if (!formCalc || !calcOut) return;
    const criancas = Math.max(0, Math.min(15, parseInt(document.getElementById("calc-criancas").value || "0", 10) || 0));
    const jovens = Math.max(0, Math.min(15, parseInt(document.getElementById("calc-jovens").value || "0", 10) || 0));
    const gestantes = Math.max(0, Math.min(5, parseInt(document.getElementById("calc-gestantes").value || "0", 10) || 0));

    const base = 600;
    const addCriancas = criancas * 150;
    const addVariavel = (jovens + gestantes) * 50;
    const total = base + addCriancas + addVariavel;

    const linhas = ['<li>Benefício base familiar: <strong>' + formatarBRL(base) + "</strong></li>"];
    if (criancas > 0) {
      linhas.push("<li>Primeira Infância (" + criancas + " × R$ 150): <strong>" + formatarBRL(addCriancas) + "</strong></li>");
    }
    if (jovens + gestantes > 0) {
      linhas.push("<li>Benefício Variável Familiar (" + (jovens + gestantes) + " × R$ 50): <strong>" + formatarBRL(addVariavel) + "</strong></li>");
    }

    calcOut.innerHTML =
      '<div>Valor mensal estimado:</div>' +
      '<div class="result-big">' + formatarBRL(total) + "</div>" +
      '<ul class="calc-breakdown">' + linhas.join("") + "</ul>" +
      '<p class="result-note">Cálculo meramente educativo. O valor oficial depende do cadastro atualizado no CadÚnico, renda per capita (até R$ 218) e conferência nos aplicativos oficiais Bolsa Família ou Caixa Tem.</p>';
  }

  if (formCalc && calcOut) {
    formCalc.addEventListener("submit", function (e) {
      e.preventDefault();
      calcularBeneficio();
    });
    formCalc.querySelectorAll("input").forEach(function (inp) {
      inp.addEventListener("input", calcularBeneficio);
    });
    calcularBeneficio();
  }

  // 5. Filtro de Categorias no Feed de Noticias
  const filterBtns = document.querySelectorAll(".filter-btn");
  const newsCards = document.querySelectorAll(".news-card[data-categoria]");
  if (filterBtns.length && newsCards.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const cat = btn.getAttribute("data-filter");
        filterBtns.forEach(function (b) { b.classList.remove("active"); });
        btn.classList.add("active");
        newsCards.forEach(function (card) {
          const cardCat = card.getAttribute("data-categoria");
          card.style.display = (cat === "todas" || cardCat === cat) ? "" : "none";
        });
      });
    });
  }
})();
