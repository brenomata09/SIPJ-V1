from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.services.pdf_service import extract_text_from_pdf
from app.services.piece_service import build_piece
from app.services.storage_service import read_text, save_piece, save_text
from app.services.transcription_service import SUPPORTED_MEDIA, transcribe_media


BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="SIPJ-V1", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

CURRENT_TEXT_BASE = ""
CURRENT_LEGAL_ANALYSIS = ""
CURRENT_PIECE_SOURCE = ""


class TextPayload(BaseModel):
    texto: str = ""


class TextBasePayload(BaseModel):
    ocorrencia: str = ""
    depoimento: str = ""
    antecedentes: str = ""
    observacoes: str = ""


class PiecePayload(BaseModel):
    tipo: str


@app.get("/")
def dashboard() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/status")
def status() -> dict:
    return {"status": "ok", "sistema": "SIPJ-V1", "ambiente": "local"}


@app.post("/ocorrencia/texto")
def salvar_ocorrencia(payload: TextPayload) -> dict:
    path = save_text("ocorrencia.txt", payload.texto)
    return {"ok": True, "arquivo": str(path)}


@app.post("/ocorrencia/pdf")
async def salvar_ocorrencia_pdf(request: Request) -> dict:
    text = await _extract_uploaded_pdf(request)
    return {"ok": True, "caracteres": len(text), "texto": text}


@app.post("/depoimento/texto")
def salvar_depoimento(payload: TextPayload) -> dict:
    path = save_text("depoimento.txt", payload.texto)
    return {"ok": True, "arquivo": str(path)}


@app.post("/depoimento/midia")
async def transcrever_depoimento_midia(request: Request) -> dict:
    filename = request.headers.get("x-filename", "depoimento_midia")
    safe_name = Path(filename).name
    suffix = Path(safe_name).suffix.lower()
    if suffix not in SUPPORTED_MEDIA:
        raise HTTPException(status_code=400, detail="Formato de audio/video nao suportado.")

    content = await request.body()
    if not content:
        raise HTTPException(status_code=400, detail="Arquivo de midia vazio.")

    temp_dir = BASE_DIR.parent / "storage" / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / safe_name
    temp_path.write_bytes(content)

    try:
        text = transcribe_media(temp_path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Nao foi possivel transcrever a midia: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)

    return {"ok": True, "texto": text, "caracteres": len(text)}


@app.post("/antecedentes/texto")
def salvar_antecedentes(payload: TextPayload) -> dict:
    path = save_text("antecedentes.txt", payload.texto)
    return {"ok": True, "arquivo": str(path)}


@app.post("/antecedentes/pdf")
async def salvar_antecedentes_pdf(request: Request) -> dict:
    text = await _extract_uploaded_pdf(request)
    return {"ok": True, "caracteres": len(text), "texto": text}


@app.post("/texto-base/montar")
def montar_texto_base(payload: TextBasePayload) -> dict:
    global CURRENT_TEXT_BASE, CURRENT_PIECE_SOURCE
    texto_base = (
        "[OCORRENCIA]\n"
        f"{payload.ocorrencia.strip()}\n\n"
        "[DEPOIMENTOS / OITIVAS]\n"
        f"{payload.depoimento.strip()}\n\n"
        "[ANTECEDENTES]\n"
        f"{payload.antecedentes.strip()}\n\n"
        "[ANEXOS RELEVANTES]\n"
        "Campo preparado para anexos futuros.\n\n"
        "[OBSERVACOES DO USUARIO]\n"
        f"{payload.observacoes.strip()}"
    )
    CURRENT_TEXT_BASE = texto_base
    CURRENT_PIECE_SOURCE = (
        "[OCORRENCIA]\n"
        f"{payload.ocorrencia.strip()}\n\n"
        "[DEPOIMENTOS / OITIVAS]\n"
        f"{payload.depoimento.strip()}"
    )
    return {"ok": True, "texto_base": texto_base}


@app.get("/texto-base")
def obter_texto_base() -> dict:
    return {"texto_base": CURRENT_TEXT_BASE}


@app.post("/analise-juridica")
def analisar_juridicamente(payload: TextBasePayload) -> dict:
    global CURRENT_LEGAL_ANALYSIS
    texto = "\n\n".join(
        [
            payload.ocorrencia,
            payload.depoimento,
        ]
    )
    CURRENT_LEGAL_ANALYSIS = _build_legal_analysis(texto)
    return {"ok": True, "analise": CURRENT_LEGAL_ANALYSIS}


@app.post("/pecas/simular")
def simular_peca(payload: PiecePayload) -> dict:
    piece_source = CURRENT_TEXT_BASE.strip() if payload.tipo.lower().strip() == "representacao" else CURRENT_PIECE_SOURCE.strip()
    if not piece_source:
        raise HTTPException(status_code=400, detail="Consolide os textos antes de gerar uma peca.")

    content, prompt_file = build_piece(payload.tipo, piece_source, CURRENT_LEGAL_ANALYSIS)
    path = save_piece(payload.tipo, content)
    return {"ok": True, "tipo": payload.tipo, "prompt": prompt_file, "arquivo": str(path), "conteudo": content}


def _build_legal_analysis(text: str) -> str:
    normalized = text.lower()
    findings = _infer_typifications(normalized)
    header = "TIPIFICACAO SUGERIDA\n\n"
    if not text.strip():
        return header + "Nenhum texto de ocorrencia policial ou depoimento/oitiva foi disponibilizado para analise."

    if not findings:
        return (
            header
            + "Nao foram identificados elementos minimos suficientes, nesta leitura preliminar, para capitulacao penal segura.\n\n"
            + "FUNDAMENTO RESUMIDO\n\n"
            + "A ocorrencia e as oitivas devem ser revistas para extracao da dinamica factual, individualizacao de autor, vitima, conduta, materialidade e indicios de autoria.\n\n"
            + "PONTOS DE ATENCAO\n\n"
            + "Necessario verificar se ha narrativa minimamente concreta de conduta humana penalmente relevante.\n\n"
            + "TIPIFICACAO EM LINHA\n\n"
            + "Sem tipificacao segura nesta etapa."
        )

    subject = _extract_subject_for_analysis(text)
    victim = _extract_victim_for_analysis(text)
    typification_line = "; ".join(f"{article}" for _, article in findings)
    lines = [header + f"{subject}: {typification_line}" + (f", em relacao a vitima {victim}." if victim else ".")]
    lines.append("\nFUNDAMENTO RESUMIDO\n")
    lines.append(_analysis_foundation(findings, normalized))
    lines.append("\nPONTOS DE ATENCAO\n")
    lines.append(_analysis_attention_points(findings, normalized))
    lines.append("\nTIPIFICACAO EM LINHA\n")
    lines.append(f"{subject}, {typification_line}" + (f", em relacao a vitima {victim}." if victim else "."))
    return "\n".join(lines)


def _infer_typifications(normalized: str) -> list[tuple[str, str]]:
    findings = []
    maria_da_penha = any(term in normalized for term in ["violencia domestica", "violência doméstica", "maria da penha", "genitora", "mae", "mãe", "filho", "condicao do sexo feminino", "condição do sexo feminino"])
    has_apparent_injury = any(term in normalized for term in ["lesao", "lesão", "agress", "hematoma", "ferimento", "olho", "iml", "corpo de delito"])
    has_threat = any(term in normalized for term in ["ameac", "ameaç", "matar", "mal injusto", "faca"]) and any(term in normalized for term in ["relatou", "informou", "disse", "noticia", "notícia"])
    has_injury = any(term in normalized for term in ["injuria", "injúria", "ofensa", "ofendeu", "xing"])

    if has_apparent_injury:
        article = "art. 129, §13, do Codigo Penal" if maria_da_penha else "art. 129 do Codigo Penal"
        findings.append(("Lesao corporal", article))
    if has_threat:
        findings.append(("Ameaca", "art. 147, caput, do Codigo Penal"))
    if has_injury:
        article = "art. 140, caput, c/c art. 141, §3º, do Codigo Penal" if maria_da_penha else "art. 140, caput, do Codigo Penal"
        findings.append(("Injuria", article))
    if "roub" in normalized:
        findings.append(("Roubo", "art. 157 do Codigo Penal"))
    if any(term in normalized for term in ["furt", "subtrai", "subtracao", "subtração"]):
        findings.append(("Furto", "art. 155 do Codigo Penal"))
    if maria_da_penha and findings:
        findings.append(("Contexto de violencia domestica", "c/c art. 5º da Lei n. 11.340/2006"))

    unique = []
    seen = set()
    for finding in findings:
        if finding[1] not in seen:
            unique.append(finding)
            seen.add(finding[1])
    return unique


def _extract_subject_for_analysis(text: str) -> str:
    import re

    match = re.search(r"INDICIADO\(S\):\s*([^\n]+)", text, re.IGNORECASE)
    if match:
        return " ".join(match.group(1).split()).strip()
    match = re.search(r"Nome:\s*([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+)\s*\nEnvolvimento:\s*AUTORIA", text, re.IGNORECASE)
    if match:
        return " ".join(match.group(1).split()).strip()
    return "INVESTIGADO IDENTIFICADO NOS AUTOS"


def _extract_victim_for_analysis(text: str) -> str:
    import re

    match = re.search(r"V[ÍI]TIMA\(S\):\s*([^\n]+)", text, re.IGNORECASE)
    if match:
        return " ".join(match.group(1).split()).strip()
    match = re.search(r"Nome:\s*([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+)\s*\nEnvolvimento:\s*V[ÍI]TIMA", text, re.IGNORECASE)
    if match:
        return " ".join(match.group(1).split()).strip()
    return ""


def _analysis_foundation(findings: list[tuple[str, str]], normalized: str) -> str:
    crimes = {crime for crime, _ in findings}
    parts = []
    if "Lesao corporal" in crimes:
        parts.append("A agressao fisica narrada, associada a noticia de lesao aparente, hematoma, encaminhamento ao IML ou relato da vitima, fornece elementos minimos de materialidade para lesao corporal em juizo preliminar proprio desta fase.")
    if "Ameaca" in crimes:
        parts.append("A ameaca deve ser considerada quando houver relato minimo de promessa de mal injusto e grave ou circunstancia intimidatoria suficientemente descrita, nao sendo a mera posse de faca convertida automaticamente em crime autonomo.")
    if "Injuria" in crimes:
        parts.append("A injuria depende de ofensa minimamente descrita a dignidade ou ao decoro, especialmente quando narrada no contexto das oitivas ou da ocorrencia.")
    if "Contexto de violencia domestica" in crimes:
        parts.append("O contexto domestico ou familiar e extraido da relacao entre autor e vitima e da dinamica narrada, autorizando a avaliacao da Lei Maria da Penha quando houver suporte concreto.")
    return "\n\n".join(parts) if parts else "Os fatos devem ser confrontados com as elementares dos tipos penais a partir da ocorrencia e das oitivas."


def _analysis_attention_points(findings: list[tuple[str, str]], normalized: str) -> str:
    points = []
    if any(term in normalized for term in ["faca", "canivete", "facão", "facao"]):
        points.append("A faca deve ser tratada como circunstancia fática relevante para ameaça, gravidade concreta, risco ou abordagem, mas nao como crime autonomo sem tipo penal especifico narrado.")
    if "ameac" in normalized or "ameaç" in normalized:
        points.append("Confirmar se a ameaca descreve promessa de mal injusto e grave e identificar a vitima correspondente.")
    if "injuria" in normalized or "injúria" in normalized:
        points.append("Confirmar se a ofensa verbal foi concretamente descrita nas oitivas para sustentar injuria.")
    return "\n".join(points) if points else "Sem ponto de atencao adicional identificado nesta leitura preliminar."


async def _extract_uploaded_pdf(request: Request) -> str:
    content_type = request.headers.get("content-type", "")
    if "application/pdf" not in content_type:
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF.")

    content = await request.body()
    try:
        text = extract_text_from_pdf(content)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Nao foi possivel extrair texto do PDF.") from exc

    if not text:
        raise HTTPException(status_code=422, detail="PDF sem texto selecionavel detectado.")
    return text
