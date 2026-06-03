const fields = {
  ocorrencia: document.querySelector("#ocorrenciaTexto"),
  depoimento: document.querySelector("#depoimentoTexto"),
  antecedentes: document.querySelector("#antecedentesTexto"),
};

const resultado = document.querySelector("#resultado");
const textoBaseSaida = document.querySelector("#textoBaseSaida");
const analiseJuridicaSaida = document.querySelector("#analiseJuridicaSaida");
const processingPercent = document.querySelector("#processingPercent");
const processingBar = document.querySelector("#processingBar");
const agentCards = Array.from(document.querySelectorAll(".agent-flow article"));

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "Falha ao executar acao.");
  }
  return data;
}

function showResult(message) {
  resultado.value = typeof message === "string" ? message : JSON.stringify(message, null, 2);
}

function setFileStatus(id, text) {
  const el = document.querySelector(id);
  if (el) el.textContent = text;
}

function setProcessingProgress(percent) {
  const safePercent = Math.max(0, Math.min(100, percent));
  if (processingPercent) processingPercent.textContent = `${safePercent}%`;
  if (processingBar) processingBar.style.width = `${safePercent}%`;

  agentCards.forEach((card, index) => {
    const start = index * 25;
    const stagePercent = Math.max(0, Math.min(100, (safePercent - start) * 4));
    card.classList.toggle("done", stagePercent === 100);
    card.classList.toggle("running", stagePercent > 0 && stagePercent < 100);
    card.querySelector("small").textContent = `${Math.round(stagePercent)}%`;
  });
}

async function checkStatus() {
  const status = document.querySelector("#backendStatus");
  try {
    const data = await requestJson("/status");
    status.textContent = `${data.sistema} ativo | ambiente ${data.ambiente}`;
  } catch {
    status.textContent = "Backend indisponivel";
    status.style.color = "#e95d5d";
  }
}

async function uploadPdfFile(file, endpoint, targetField, statusId) {
  if (!file) return;

  const response = await fetch(endpoint, {
    method: "POST",
    headers: {
      "Content-Type": "application/pdf",
      "X-Filename": encodeURIComponent(file.name),
    },
    body: await file.arrayBuffer(),
  });
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || "Falha ao extrair texto do PDF.");
  }

  targetField.value = data.texto || "";
  setFileStatus(statusId, `${file.name} | ${data.caracteres} caracteres`);
  showResult(`PDF lido com sucesso.\nTexto extraido: ${data.caracteres} caracteres.`);
}

async function uploadPdf(input, endpoint, targetField, statusId) {
  await uploadPdfFile(input.files?.[0], endpoint, targetField, statusId);
}

fields.depoimento.addEventListener("input", () => {
  if (!fields.depoimento.value.trim()) return;
  analiseJuridicaSaida.value = "Texto de oitiva recebido. A Etapa 3 fara a analise juridica e a tipificacao penal.";
});

document.querySelector("#ocorrenciaPdf").addEventListener("change", async (event) => {
  try {
    await uploadPdf(event.target, "/ocorrencia/pdf", fields.ocorrencia, "#ocorrenciaPdfStatus");
  } catch (error) {
    showResult(error.message);
  }
});

document.querySelector("#antecedentesPdf").addEventListener("change", async (event) => {
  try {
    await uploadPdf(event.target, "/antecedentes/pdf", fields.antecedentes, "#antecedentesPdfStatus");
  } catch (error) {
    showResult(error.message);
  }
});

document.querySelector("#depoimentoMidia").addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  if (file) {
    transcribeMedia(file);
  }
});

document.querySelector("#anexos").addEventListener("change", (event) => {
  const files = Array.from(event.target.files || []);
  const text = files.length ? files.map((file) => file.name).join(", ") : "Nenhum anexo selecionado";
  setFileStatus("#anexosLista", text);
});

document.querySelectorAll("[data-drop-target]").forEach((card) => {
  const input = document.querySelector(`#${card.dataset.dropTarget}`);

  ["dragenter", "dragover"].forEach((eventName) => {
    card.addEventListener(eventName, (event) => {
      event.preventDefault();
      card.classList.add("dragging");
    });
  });

  ["dragleave", "drop"].forEach((eventName) => {
    card.addEventListener(eventName, (event) => {
      event.preventDefault();
      card.classList.remove("dragging");
    });
  });

  card.addEventListener("drop", (event) => {
    event.stopPropagation();
    const files = event.dataTransfer?.files;
    if (!files?.length) return;
    input.files = files;
    input.dispatchEvent(new Event("change", { bubbles: true }));
  });
});

["dragenter", "dragover"].forEach((eventName) => {
  window.addEventListener(eventName, (event) => {
    event.preventDefault();
  });
});

window.addEventListener("drop", async (event) => {
  event.preventDefault();

  if (event.target.closest("[data-drop-target]")) return;

  const file = event.dataTransfer?.files?.[0];
  if (!file) return;

  if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) {
    try {
      await uploadPdfFile(file, "/ocorrencia/pdf", fields.ocorrencia, "#ocorrenciaPdfStatus");
      showResult(`PDF recebido no painel como ocorrencia.\n${file.name}`);
    } catch (error) {
      showResult(error.message);
    }
    return;
  }

  showResult("Arquivo recebido fora dos cards. Para audio, video, antecedentes ou anexos, solte diretamente no card correspondente.");
});

document.querySelector("#montarTextoBase").addEventListener("click", async () => {
  try {
    const data = await requestJson("/texto-base/montar", {
      method: "POST",
      body: JSON.stringify({
        ocorrencia: fields.ocorrencia.value,
        depoimento: fields.depoimento.value,
        antecedentes: fields.antecedentes.value,
        observacoes: document.querySelector("#observacoes").value,
      }),
    });
    textoBaseSaida.textContent = data.texto_base;
    setProcessingProgress(25);
    showResult("Textos copiados e consolidados para analise conjunta.");
  } catch (error) {
    showResult(error.message);
  }
});

document.querySelector("#analisar").addEventListener("click", () => {
  runLegalAnalysis();
});

document.querySelector("#consultarIa").addEventListener("click", () => {
  const question = document.querySelector("#consultaIa").value.trim();
  if (!question) {
    showResult("Digite uma pergunta para consultar a IA sobre a analise juridica.");
    return;
  }

  const currentAnalysis = analiseJuridicaSaida.value.trim();
  const answer = [
    "CONSULTA IA - RESPOSTA PREPARADA PARA INTEGRACAO FUTURA",
    "",
    `Pergunta: ${question}`,
    "",
    "Nesta versao, a consulta generativa ainda nao esta conectada. Quando integrada, a IA respondera usando o texto consolidado, a analise juridica da Etapa 3 e os modelos juridico-policiais configurados.",
    "",
    currentAnalysis ? "Analise atual considerada:\n" + currentAnalysis : "Ainda nao ha analise juridica preenchida pela Etapa 3.",
  ].join("\n");

  analiseJuridicaSaida.value = currentAnalysis ? `${currentAnalysis}\n\n${answer}` : answer;
  showResult("Consulta registrada no campo Analise Juridica. Integracao generativa real fica para a proxima etapa.");
});

document.querySelectorAll("[data-piece]").forEach((button) => {
  button.addEventListener("click", async () => {
    try {
      const data = await requestJson("/pecas/simular", {
        method: "POST",
        body: JSON.stringify({ tipo: button.dataset.piece }),
      });
      setProcessingProgress(100);
      showResult(data.conteudo);
    } catch (error) {
      showResult(error.message);
    }
  });
});

document.querySelector("#copiarPeca").addEventListener("click", async () => {
  const text = resultado.value.trim();
  if (!text) {
    showResult("Nao ha peca gerada para copiar.");
    return;
  }

  const originalText = resultado.value;
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text);
      showCopyFeedback();
      return;
    }
    throw new Error("Clipboard API indisponivel.");
  } catch {
    if (copyWithSelection()) {
      showCopyFeedback();
      return;
    }

    resultado.select();
    resultado.value = `${originalText}\n\n[O navegador bloqueou a copia automatica. O texto foi selecionado; use Ctrl+C.]`;
  }
});

function copyWithSelection() {
  resultado.focus();
  resultado.select();
  resultado.setSelectionRange(0, resultado.value.length);
  try {
    return document.execCommand("copy");
  } catch {
    return false;
  }
}

function showCopyFeedback() {
  const button = document.querySelector("#copiarPeca");
  button.classList.add("copied");
  button.title = "Copiado";
  setTimeout(() => {
    button.classList.remove("copied");
    button.title = "Copiar peca gerada";
  }, 1200);
}

checkStatus();
setProcessingProgress(0);

async function transcribeMedia(file) {
  setFileStatus("#depoimentoMidiaStatus", `${file.name} | transcrevendo...`);
  analiseJuridicaSaida.value = `Transcrevendo midia: ${file.name}\nAguarde.`;
  showResult("Transcricao de audio/video iniciada. Dependendo do tamanho do arquivo, pode demorar.");

  try {
    const response = await fetch("/depoimento/midia", {
      method: "POST",
      headers: {
        "Content-Type": "application/octet-stream",
        "X-Filename": encodeURIComponent(file.name),
      },
      body: await file.arrayBuffer(),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || "Falha ao transcrever a midia.");
    }

    fields.depoimento.value = data.texto;
    analiseJuridicaSaida.value = "Transcricao concluida. Execute a Etapa 3 para analise juridica e tipificacao penal.";
    setFileStatus("#depoimentoMidiaStatus", `${file.name} | ${data.caracteres} caracteres`);
    showResult("Transcricao concluida e copiada para o campo de oitiva.");
  } catch (error) {
    setFileStatus("#depoimentoMidiaStatus", `${file.name} | falha na transcricao`);
    analiseJuridicaSaida.value = error.message;
    showResult(error.message);
  }
}

async function runLegalAnalysis() {
  try {
    setProcessingProgress(15);
    showResult("Lendo ocorrencia, depoimentos, antecedentes e observacoes.");

    const payload = {
      ocorrencia: fields.ocorrencia.value,
      depoimento: fields.depoimento.value,
      antecedentes: fields.antecedentes.value,
      observacoes: document.querySelector("#observacoes").value,
    };

    const textBase = await requestJson("/texto-base/montar", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    textoBaseSaida.textContent = textBase.texto_base;
    setProcessingProgress(55);

    const analysis = await requestJson("/analise-juridica", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    analiseJuridicaSaida.value = analysis.analise;
    setProcessingProgress(100);
    showResult("Etapa 3 concluida. A tipificacao penal foi inserida no campo proprio.");
  } catch (error) {
    showResult(error.message);
  }
}
