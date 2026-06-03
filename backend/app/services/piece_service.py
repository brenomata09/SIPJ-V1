import re
from pathlib import Path


PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"

PROMPT_FILES = {
    "despacho ordinatorio": "despacho_ordinatorio.md",
    "relatorio final": "relatorio_final.md",
    "representacao": "representacao_prisao_preventiva_sigilo.md",
    "deliberacao do delegado historico": "deliberacao_delegado_historico.md",
}


def build_piece(kind: str, text_base: str, legal_analysis: str = "") -> tuple[str, str]:
    normalized = _normalize_kind(kind)
    prompt_file = PROMPT_FILES.get(normalized)
    if not prompt_file:
        return _build_unconfigured_piece(kind, text_base), "sem_prompt_configurado"

    prompt = (PROMPTS_DIR / prompt_file).read_text(encoding="utf-8")
    generator = {
        "despacho ordinatorio": _build_ordinatory_order,
        "relatorio final": _build_final_report,
        "representacao": _build_preventive_detention_representation,
        "deliberacao do delegado historico": _build_delegate_deliberation,
    }[normalized]
    source_text = text_base if normalized == "representacao" else _limit_to_occurrence_and_testimony(text_base)
    return generator(source_text, legal_analysis, prompt), prompt_file


def _normalize_kind(kind: str) -> str:
    text = kind.lower().strip()
    replacements = {
        "ó": "o",
        "ô": "o",
        "õ": "o",
        "á": "a",
        "ã": "a",
        "â": "a",
        "é": "e",
        "ê": "e",
        "í": "i",
        "ú": "u",
        "ç": "c",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return " ".join(text.split())


def _build_ordinatory_order(text_base: str, legal_analysis: str, prompt: str) -> str:
    facts = _extract_case_facts(text_base)
    procedure = facts.get("ip") or "procedimento policial"
    occurrence = facts.get("occurrence") or "ocorrencia policial"
    investigated = facts.get("investigated") or "o investigado identificado nos autos"
    victim = facts.get("victim") or "a vitima"
    nature = facts.get("nature") or "infracao penal apurada"
    location = facts.get("location") or "local indicado nos autos"
    fact_date = facts.get("fact_date") or "data indicada nos autos"
    typification = _extract_typification(legal_analysis) or "tipificacao penal cabivel"

    return (
        f"Trata-se de procedimento policial consubstanciado no {procedure}, decorrente do registro da {occurrence}, instaurado em desfavor de {investigated}, destinado a apuracao, em tese, de {nature}, em fatos ocorridos em {fact_date}, no {location}.\n\n"
        f"Segundo se extrai dos elementos reunidos, a vitima {victim} teria sido envolvida em contexto de agressao, ameaca e ofensa no ambito narrado nos autos, havendo conducao das partes a unidade policial para adocao das providencias cabiveis. O material consolidado indica que a guarnicao policial foi acionada para atendimento da ocorrencia, tendo o policial militar responsavel figurado formalmente como condutor do flagrante.\n\n"
        "A analise dos elementos informativos ate entao colhidos, a luz dos dados disponiveis nesta fase procedimental, revela suporte minimo para o prosseguimento do feito, considerada a necessidade de controle de legalidade, verificacao de justa causa, exame da materialidade delitiva e valoracao dos indicios de autoria.\n\n"
        "A materialidade delitiva encontra respaldo nos elementos constantes da ocorrencia policial, notadamente na noticia de lesao aparente, na narrativa da vitima acerca da agressao e da ameaca, no depoimento do policial militar responsavel pela guarnicao que atendeu a ocorrencia e figurou como condutor do flagrante, bem como nos relatos de testemunhas eventualmente ouvidas, sejam elas outros policiais integrantes da equipe ou pessoas civis que tenham presenciado ou comunicado aspectos relevantes dos fatos. Tais elementos, em conjunto, conferem suporte informativo minimo quanto a existencia dos fatos apurados, sem prejuizo da posterior incorporacao dos exames e documentos pertinentes.\n\n"
        "Os indicios de autoria, por sua vez, decorrem da convergencia entre o relato da vitima, o depoimento do policial militar condutor do flagrante e os relatos testemunhais eventualmente colhidos, especialmente quanto a localizacao do investigado, as circunstâncias da abordagem, a noticia de que estaria de posse de faca e a conducao das partes a unidade policial, observados os limites proprios da cognicao sumaria da fase investigativa.\n\n"
        f"A conduta amolda-se, em tese, as infracoes penais indicadas na analise juridica preliminar, especialmente {typification}, sem prejuizo de posterior reavaliacao juridica a partir de outros elementos que venham a ser incorporados ao procedimento.\n\n"
        "As demais circunstâncias, condicoes e nuances relacionadas a dinamica dos fatos encontram-se devidamente delineadas no bojo do procedimento policial.\n\n"
        f"Diante do exposto, presentes elementos minimos de materialidade delitiva e indicios suficientes de autoria, indicio formalmente {investigated} como incurso, em tese, nas sancoes penais cabiveis, observada a adequacao tipica extraida do conjunto informativo constante dos autos.\n\n"
        "Formalizado o presente indiciamento, a escrivania para adocao das providencias cartorarias cabiveis, inclusive juntadas, certificacoes, comunicacoes, expedicoes, encaminhamentos necessarios e regular prosseguimento do feito."
    )


def _build_final_report(text_base: str, legal_analysis: str, prompt: str) -> str:
    return (
        "RELATORIO FINAL\n\n"
        "1. DOS FATOS\n\n"
        "Conforme elementos consolidados nos autos, a presente apuracao decorre dos fatos descritos na ocorrencia policial e nos demais textos de entrada reunidos pelo procedimento, os quais devem ser considerados em conjunto para a compreensao da dinamica investigada.\n\n"
        "2. DA AUTORIA E MATERIALIDADE\n\n"
        "A materialidade e os indicios de autoria devem ser examinados a partir da ocorrencia policial e das oitivas/depoimentos efetivamente constantes do procedimento, sem extrapolacao dos elementos informativos disponiveis.\n\n"
        "3. DA TIPIFICACAO PENAL E CIRCUNSTANCIAS RELEVANTES\n\n"
        f"{legal_analysis or 'A tipificacao penal devera ser confirmada a partir da analise juridica conjunta do caso concreto.'}\n\n"
        "4. DAS PROVIDENCIAS REALIZADAS\n\n"
        "As providencias de policia judiciaria constantes do procedimento deverao ser registradas conforme efetivamente documentadas nos autos, incluindo oitivas, juntadas, consultas, laudos, apreensoes, restituicoes, comunicacoes e demais atos praticados.\n\n"
        "5. CONCLUSAO\n\n"
        "Diante do conjunto informativo coligido, o procedimento devera ser encaminhado a autoridade competente com a conclusao tecnico-juridica cabivel, observada a tipificacao penal apurada, a existencia de justa causa e os limites da cognicao propria da fase inquisitorial.\n\n"
        ""
    )


def _build_preventive_detention_representation(text_base: str, legal_analysis: str, prompt: str) -> str:
    facts = _extract_case_facts(text_base)
    investigated = facts.get("investigated") or "o investigado identificado nos autos"
    victim = facts.get("victim") or "a vitima"
    occurrence = facts.get("occurrence") or "ocorrencia policial"
    procedure = facts.get("ip") or "procedimento policial"
    nature = facts.get("nature") or "infracao penal apurada"
    location = facts.get("location") or "local indicado nos autos"
    fact_date = facts.get("fact_date") or "data indicada nos autos"
    typification = _extract_typification(legal_analysis) or nature
    sigilo_needed = _should_request_secrecy_break(text_base)
    risk_basis = _preventive_risk_basis(text_base)
    admissibility_note = _preventive_admissibility_note(text_base, typification)
    if _preventive_appears_inadmissible(text_base, typification):
        return (
            "OBSERVACAO TECNICA PRELIMINAR\n\n"
            f"{admissibility_note}\n\n"
            "ENCAMINHAMENTO TECNICO\n\n"
            "Diante da ausencia, em tese, de suporte legal suficiente para a formulacao imediata de pedido de prisao preventiva, recomenda-se nao produzir representacao pela medida extrema neste momento, sem prejuizo da avaliacao de medidas cautelares diversas, diligencias complementares ou outro encaminhamento juridicamente adequado, conforme os elementos efetivamente constantes dos autos."
        )
    antecedents = _section(text_base, "ANTECEDENTES").strip()
    antecedents_section = ""
    if antecedents:
        antecedents_summary = _clean_space(antecedents[:1400])
        antecedents_section = (
            "\n\nDOS ANTECEDENTES CRIMINAIS\n\n"
            "A folha de antecedentes criminais fornecida deve ser considerada exclusivamente para a analise cautelar, sem servir como prova de autoria ou materialidade do fato atual. Em sede de cognicao sumaria, os registros informados indicam historico que pode revelar reiteração delitiva, habitualidade criminosa, ineficacia de medidas cautelares anteriores ou risco concreto a ordem publica, conforme sua pertinencia com os fatos ora apurados. "
            f"Dos elementos apresentados, extrai-se, em sintese, que {antecedents_summary}."
        )

    secrecy_section = ""
    secrecy_request = ""
    title = "REPRESENTACAO PELA DECRETACAO DA PRISAO PREVENTIVA"
    if sigilo_needed:
        title += " COM PEDIDO DE QUEBRA DE SIGILO"
        secrecy_section = (
            "\n\nDO PEDIDO DE QUEBRA DE SIGILO\n\n"
            "Havendo elementos nos autos que indicam a necessidade de aprofundamento investigativo por meio de dados tecnicos, representa-se tambem pela quebra de sigilo estritamente delimitada aos dados, titulares, identificadores e periodo efetivamente constantes do procedimento, vedada qualquer devassa generica ou desvinculada dos fatos apurados.\n\n"
            "A medida devera observar os criterios de necessidade, adequacao e proporcionalidade, destinando-se exclusivamente ao esclarecimento da autoria, da materialidade, da dinamica dos fatos, da localizacao de envolvidos, da preservacao de provas ou da identificacao de usuarios, conforme o dado concreto indicado nos autos."
        )
        secrecy_request = (
            "\n\nRequer-se, ainda, se assim entender o Juizo, o deferimento da quebra de sigilo dos dados expressamente vinculados aos fatos investigados, com delimitacao de objeto, titular ou identificador, periodo e finalidade, determinando-se a remessa das informacoes ao Juizo ou a Autoridade Policial, conforme a decisao judicial."
        )

    return (
        "OBSERVACAO TECNICA PRELIMINAR\n\n"
        f"{admissibility_note}\n\n"
        "AO JUIZO DE DIREITO COMPETENTE\n\n"
        f"{title}\n\n"
        f"Trata-se de {procedure}, decorrente do registro da {occurrence}, instaurado para apurar, em tese, {typification}, envolvendo {investigated} e {victim}, em fatos ocorridos em {fact_date}, no {location}.\n\n"
        "DOS FATOS\n\n"
        "Segundo se extrai da ocorrencia policial e das oitivas/depoimentos efetivamente reunidos, os fatos foram apresentados a unidade policial para adocao das providencias de policia judiciaria cabiveis. A narrativa deve ser compreendida a partir do relato do condutor, das declaracoes da vitima e das testemunhas eventualmente ouvidas, observada a distincao entre condutor policial, testemunha policial, testemunha civil, vitima e investigado.\n\n"
        "DA MATERIALIDADE E DOS INDICIOS DE AUTORIA\n\n"
        "A materialidade delitiva, ao menos em juizo preliminar proprio desta fase, encontra amparo nos elementos constantes da ocorrencia policial e das oitivas/depoimentos fornecidos. Os indicios de autoria decorrem da convergencia minima entre os relatos colhidos e das circunstancias documentadas no procedimento, sem prejuizo da apreciacao judicial e ministerial propria.\n\n"
        "DO CABIMENTO DA PRISAO PREVENTIVA\n\n"
        "A hipotese comporta analise da prisao preventiva nos termos dos arts. 312 e 313 do Codigo de Processo Penal, desde que reconhecida a existencia de crime, a presenca de indicios suficientes de autoria e a necessidade concreta da custodia cautelar. A medida nao pode decorrer da gravidade abstrata do delito, mas das circunstancias especificas documentadas nos autos.\n\n"
        "DA NECESSIDADE CONCRETA DA CUSTODIA CAUTELAR\n\n"
        f"No caso concreto, a necessidade da custodia cautelar deve ser aferida a partir dos elementos efetivamente narrados, especialmente {risk_basis}. Tais circunstancias, se reconhecidas pelo Juizo, podem evidenciar risco concreto a ordem publica, a vitima, a instrucao criminal ou a efetividade das medidas protetivas eventualmente cabiveis.\n\n"
        "DA INSUFICIENCIA DAS MEDIDAS CAUTELARES DIVERSAS DA PRISAO\n\n"
        "As medidas cautelares diversas da prisao somente devem ser consideradas insuficientes quando, diante dos fatos concretos, nao forem capazes de neutralizar o risco identificado. A avaliacao deve observar a proporcionalidade da medida extrema e a necessidade de protecao da vitima, da instrucao e da ordem publica."
        f"{antecedents_section}{secrecy_section}\n\n"
        "DOS PEDIDOS\n\n"
        f"Diante do exposto, representa a Autoridade Policial pela decretacao da prisao preventiva de {investigated}, com fundamento nos arts. 312 e 313 do Codigo de Processo Penal, expedindo-se o competente mandado de prisao, com as comunicacoes legais cabiveis e ciencia ao Ministerio Publico.{secrecy_request}"
    )


def _build_delegate_deliberation(text_base: str, legal_analysis: str, prompt: str) -> str:
    return (
        "III - DELIBERACAO DA AUTORIDADE POLICIAL\n\n"
        "Apos analise dos elementos de informacao inicialmente consolidados, verifica-se que a presente apreciacao demanda controle de legalidade, exame de justa causa e adequacao juridica da providencia de policia judiciaria cabivel ao caso concreto.\n\n"
        "Em sede de cognicao sumaria, a avaliacao da materialidade e dos indicios de autoria deve observar a coerencia entre a ocorrencia policial e as oitivas/depoimentos reunidos, sem prejuizo de eventual complementacao por diligencias necessarias.\n\n"
        f"{legal_analysis or 'A tipificacao penal preliminar devera ser aferida a partir do conjunto de elementos colhidos no procedimento.'}\n\n"
        "As demais circunstâncias, condicoes e nuances relacionadas a dinamica dos fatos encontram-se delineadas no bojo do procedimento policial, devendo ser consideradas para a definicao da providencia juridicamente adequada.\n\n"
        "Assim, determino a adocao das providencias legais cabiveis, conforme a analise acima e os elementos efetivamente constantes dos autos."
    )


def _build_unconfigured_piece(kind: str, text_base: str) -> str:
    return (
        f"[{kind.upper()}]\n\n"
        "Ainda nao ha prompt especifico configurado para esta peca.\n\n"
        "Texto consolidado disponivel para futura geracao:\n\n"
        f"{text_base}"
    )


def _extract_case_facts(text: str) -> dict[str, str]:
    facts = {}
    patterns = {
        "occurrence": r"Ocorr[êe]ncia N[ºo°:\s]*\s*([^\n]+)",
        "ip": r"INQU[ÉE]RITO POLICIAL[:\s]+IP N[ºo°\s]*([^\n]+)",
        "nature": r"Natureza da Ocorr[êe]ncia:\s*([^\n]+(?:\n\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ,\s\.\(\)0-9/º-]+)?)",
        "fact_date": r"Data do Fato:\s*([^\n]+)",
        "location": r"Endere[çc]o do Fato:\s*([^\n]+)",
        "investigated": r"INDICIADO\(S\):\s*([^\n]+)",
        "victim": r"V[ÍI]TIMA\(S\):\s*([^\n]+)",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            facts[key] = _clean_space(match.group(1))
    return facts


def _limit_to_occurrence_and_testimony(text: str) -> str:
    occurrence = _section(text, "OCORRENCIA")
    testimony = _section(text, "DEPOIMENTOS / OITIVAS")
    return (
        "[OCORRENCIA]\n"
        f"{occurrence.strip()}\n\n"
        "[DEPOIMENTOS / OITIVAS]\n"
        f"{testimony.strip()}"
    ).strip()


def _section(text: str, title: str) -> str:
    pattern = rf"\[{re.escape(title)}\][^\S\r\n]*(?:\r?\n)?(.*?)(?=\r?\n\[[^\]]+\]|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    return match.group(1) if match else ""


def _extract_typification(analysis: str) -> str:
    matches = re.findall(r"\d+\.\s*([^-]+-\s*[^\n]+)", analysis)
    if not matches:
        return ""
    return "; ".join(_clean_space(match) for match in matches)


def _should_request_secrecy_break(text: str) -> bool:
    terms = (
        "sigilo",
        "quebra",
        "telefone",
        "celular",
        "whatsapp",
        "telegram",
        "instagram",
        "facebook",
        "email",
        "e-mail",
        "imei",
        "endereco ip",
        "dados cadastrais",
        "registros de conexao",
        "registros de acesso",
        "banco",
        "pix",
        "conta bancaria",
        "operadora",
    )
    lowered = text.lower()
    return any(term in lowered for term in terms)


def _preventive_admissibility_note(text: str, typification: str) -> str:
    combined = f"{text}\n{typification}".lower()
    has_antecedents = bool(_section(text, "ANTECEDENTES").strip())
    has_domestic_context = any(term in combined for term in ("violencia domestica", "lei maria da penha", "medida protetiva", "art. 129, §13", "art. 129 §13"))
    high_penalty_markers = (
        "roubo",
        "art. 157",
        "trafico",
        "tráfico",
        "art. 33",
        "homicidio",
        "homicídio",
        "art. 121",
        "estupro",
        "art. 213",
        "extorsao",
        "extorsão",
        "art. 158",
        "lei 10826/03 art. 16",
        "lei 10.826/03 art. 16",
        "art. 16",
        "organizacao criminosa",
        "organização criminosa",
        "lei 12.850",
    )
    low_penalty_markers = (
        "vias de fato",
        "art. 21 da lei de contravencoes",
        "art. 21 da lei de contravenções",
        "injuria",
        "injúria",
        "ameaca",
        "ameaça",
        "desacato",
        "dano",
        "furto simples",
        "art. 155 caput",
        "art. 155, caput",
    )

    if any(term in combined for term in high_penalty_markers):
        return (
            "Em tese, ha cabimento juridico para avaliacao de pedido de prisao preventiva, pois a natureza penal indicada aparenta se amoldar a hipotese de admissibilidade do art. 313 do Codigo de Processo Penal, sem prejuizo da demonstracao concreta do periculum libertatis exigido pelo art. 312 do mesmo diploma. A medida, portanto, somente se sustenta se os autos revelarem risco concreto a ordem publica, a instrucao criminal, a aplicacao da lei penal, a vitima ou a continuidade delitiva."
        )
    if has_domestic_context:
        return (
            "Em tese, pode haver cabimento juridico para avaliacao de prisao preventiva em contexto de violencia domestica e familiar, especialmente quando a medida se mostrar necessaria para garantir a execucao de medidas protetivas de urgencia ou resguardar a integridade da vitima, nos termos dos arts. 312 e 313 do Codigo de Processo Penal. Ainda assim, a prisao preventiva nao e automatica e exige fundamento cautelar concreto extraido dos autos."
        )
    if has_antecedents:
        return (
            "Em tese, o cabimento da prisao preventiva dependera da verificacao concreta da hipotese do art. 313 do Codigo de Processo Penal, especialmente eventual reincidencia em crime doloso ou outra condicao legal de admissibilidade, alem da presenca de fundamento cautelar do art. 312. Os antecedentes informados podem ser considerados apenas para analise cautelar de reiteração delitiva ou ordem publica, jamais como prova de autoria ou materialidade do fato atual."
        )
    if any(term in combined for term in low_penalty_markers):
        return (
            "Em tese, os dados atualmente identificados recomendam cautela quanto ao cabimento de prisao preventiva, pois a natureza penal aparente pode nao se enquadrar nas hipoteses de admissibilidade do art. 313 do Codigo de Processo Penal, salvo se houver reincidencia em crime doloso, contexto de violencia domestica para garantia de medidas protetivas, duvida sobre identidade civil ou outra hipotese legal concreta. Ausente essa base, nao se deve formular pedido de preventiva, cabendo avaliar medidas cautelares diversas, diligencias ou outro encaminhamento juridicamente adequado."
        )
    return (
        "Em tese, o cabimento da prisao preventiva nao pode ser afirmado automaticamente com os dados atualmente identificados. Antes da formulacao do pedido, e necessario verificar se ha hipotese de admissibilidade do art. 313 do Codigo de Processo Penal e fundamento cautelar concreto do art. 312, pois ha crimes que nao comportam prisao preventiva e a medida extrema nao pode ser fundada apenas na existencia do flagrante ou na gravidade abstrata do fato."
    )


def _preventive_appears_inadmissible(text: str, typification: str) -> bool:
    combined = f"{text}\n{typification}".lower()
    if _section(text, "ANTECEDENTES").strip():
        return False
    if any(term in combined for term in ("violencia domestica", "lei maria da penha", "medida protetiva")):
        return False
    if any(term in combined for term in ("roubo", "art. 157", "trafico", "tráfico", "art. 33", "homicidio", "homicídio", "art. 121", "estupro", "art. 213", "extorsao", "extorsão", "art. 158", "lei 12.850", "organizacao criminosa", "organização criminosa")):
        return False
    return any(term in combined for term in ("vias de fato", "injuria", "injúria", "ameaca", "ameaça", "desacato", "dano", "furto simples", "art. 155 caput", "art. 155, caput"))


def _preventive_risk_basis(text: str) -> str:
    lowered = text.lower()
    bases = []
    if "ameac" in lowered:
        bases.append("a noticia de ameaca dirigida a vitima ou a terceiros")
    if "faca" in lowered or "arma" in lowered:
        bases.append("a indicacao de emprego ou posse de instrumento vulnerante")
    if "violencia domestica" in lowered or "lei maria da penha" in lowered or "medida protetiva" in lowered:
        bases.append("o contexto de violencia domestica e familiar e a necessidade de protecao da vitima")
    if "lesao" in lowered or "hematoma" in lowered or "agress" in lowered:
        bases.append("a noticia de agressao fisica ou lesao aparente")
    if "testemunha" in lowered:
        bases.append("a necessidade de preservar a instrucao e a tranquilidade das pessoas ouvidas")
    if not bases:
        return "as circunstancias concretas descritas na ocorrencia policial e nas oitivas/depoimentos"
    return ", ".join(bases)


def _clean_space(text: str) -> str:
    return " ".join(text.replace("\r", " ").replace("\n", " ").split()).strip(" .")
