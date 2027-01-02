"""ANDROMEDA OS — Global Multi-Country Scientific Research & Investigation Lab.

Unites real open scientific databases across China, Asia, Europe, and the Americas:
- PubMed / NCBI E-utilities (oncology, biomedicine, genomics, PMIDs)
- ClinicalTrials.gov API v2 (active/completed clinical trials, drugs, molecules, phases, countries, NCT IDs)
- OpenAlex API segmented by region (China/Asia: CN|JP|KR|SG|IN|TW, Europe: DE|FR|GB|CH|ES|IT|NL|SE,
  Americas: US|CA|BR|MX|CO|AR|CL, and Global Multilingual — DOIs, citations, original languages)
- arXiv API (physics, astrophysics, exoplanets, q-bio, computational chemistry, AI)
- Europe PMC API (biomedical & clinical European research)
- Crossref API (engineering, materials, energy, global scholarly DOIs)
- Multilingual Web + Blood Browser + Baidu (ZH) + Wikipedia + PDFs + YouTube

Synthesizes cross-country breakthrough dossiers, translated scientific SKILL.md skills,
specialized R&D Lab Bot Teams (NOT corporate CEO/Sales teams), and supports continuous
iterative evolution (v1 -> v2 -> v3...) with guaranteed 100% temp-file cleanup.
"""

from __future__ import annotations

import json
import re
import threading
import time
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import httpx

from freefall.andromeda_openclaw_dsh import _quick_llm_call
from freefall.bot_factory import write_bot_files
from freefall.multilingual_researcher import (
    RESEARCH_TMP_ROOT,
    SUPPORTED_LANGUAGES,
    guaranteed_cleanup,
    normalize_lang_code,
    run_multilingual_research,
    translate_queries_multilingual,
)
from freefall.skill_learner import (
    AGENTS_SKILLS_DIR,
    REPO_ROOT,
    _slugify,
    inject_skill_to_bots,
    synthesize_skill_with_llm,
)

RESEARCH_LABS_DIR = REPO_ROOT / "downloads" / "andromeda_research_labs"
RESEARCH_SCHEDULES_FILE = RESEARCH_LABS_DIR / "research_schedules.json"

_JOBS_LOCK = threading.RLock()
_JOBS: dict[str, dict[str, Any]] = {}

_HEADERS = {"User-Agent": "ANDROMEDA-OS-ResearchLab/2.0.6 (https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS)"}

REGION_CONFIG: dict[str, dict[str, str]] = {
    "china_asia": {"label": "🇨🇳 China & Asia", "codes": "CN|JP|KR|SG|IN|TW"},
    "europe": {"label": "🇪🇺 Europa", "codes": "DE|FR|GB|CH|ES|IT|NL|SE"},
    "americas": {"label": "🌎 América", "codes": "US|CA|BR|MX|CO|AR|CL"},
    "global": {"label": "🌍 Global Multilingüe", "codes": ""},
}

RESEARCH_PRESETS: list[dict[str, Any]] = [
    {
        "id": "custom-any-topic",
        "label": "Tema Libre — Cualquier Disciplina o Industria",
        "description": "Investiga cualquier tema del mundo (negocios, ciencia, ingeniería, derecho, energía, salud, historia, finanzas, IA, agricultura, etc.) cruzando literatura global multilingüe.",
        "defaultTopic": "",
        "sources": ["openalex", "arxiv", "crossref", "pubmed", "europepmc", "multilingual_web"],
        "roles": [
            ("LEAD-RESEARCHER", "Investigador Principal Multidisciplinario", "Define hipótesis, sintetiza hallazgos globales de China, Asia, Europa y América, y estructura conclusiones accionables."),
            ("DOMAIN-SPECIALIST", "Especialista Técnico del Tema", "Profundiza en mecanismos, metodologías, patentes, casos reales y estado del arte del tema elegido por el usuario."),
            ("DATA-ANALYST", "Analista Cuantitativo y Evidencia", "Evalúa métricas, datos empíricos, comparativas internacionales y rigor de las fuentes."),
            ("GLOBAL-LIT-MINER", "Minero de Fuentes Multilingües", "Busca investigaciones, papers y reportes en español, inglés, chino (Baidu), francés, alemán y japonés."),
            ("STRATEGY-ARCHITECT", "Arquitecto de Aplicaciones y Avances", "Convierte los descubrimientos en innovaciones prácticas, prototipos o skills ejecutables."),
            ("VERIFICATION-AUDITOR", "Auditor de Fuentes y Reproducibilidad", "Verifica citas DOI/PMID/arXiv/URLs, detecta brechas y propone la siguiente iteración de investigación."),
        ],
    },
    {
        "id": "oncology-medicine",
        "label": "🧬 Oncología, Curas y Biomedicina",
        "description": "Cáncer, inmunoterapia, CAR-T, biomarcadores, ensayos clínicos globales (China/Asia, Europa, América).",
        "defaultTopic": "inmunoterapia dirigida y moleculas prometedoras contra el cancer",
        "sources": ["pubmed", "clinicaltrials", "openalex", "europepmc", "arxiv", "multilingual_web"],
        "roles": [
            ("PI-DIRECTOR", "Investigador Principal y Coordinador de Hipótesis", "Coordina la síntesis cruzada entre hallazgos de China, Asia, Europa y América, prioriza hipótesis y define el siguiente ciclo de investigación."),
            ("CLINICAL-ONCOLOGIST", "Especialista en Oncología Clínica y Ensayos", "Evalúa ensayos clínicos NCT Fase I/II/III, mecanismos de respuesta, eficacia y seguridad reportados por país."),
            ("MOLECULAR-CHEMIST", "Químico Molecular y Diseño de Fármacos", "Analiza moléculas candidatas, dianas terapéuticas, vías de señalización y sinergias farmacológicas."),
            ("SAMPLE-BIOINFORMATICS", "Analista de Muestras y Bioinformática", "Revisa datos ómicos, biomarcadores, cohorts, diseños experimentales y rigor estadístico."),
            ("GLOBAL-LIT-MINER", "Minero de Literatura Multilingüe", "Rastrea publicaciones chinas, japonesas, europeas y americanas en PubMed, OpenAlex, Baidu y arXiv."),
            ("REPRODUCIBILITY-AUDITOR", "Auditor de Reproducibilidad y Evidencia", "Verifica citas PMID/NCT/DOI/arXiv, detecta sesgos o brechas y propone experimentos de validación."),
        ],
    },
    {
        "id": "molecular-pharma",
        "label": "⚗️ Diseño Molecular y Farmacología",
        "description": "Optimización molecular, docking, ADMET, nuevos fármacos, síntesis y ensayos internacionales.",
        "defaultTopic": "optimizacion molecular y diseno de farmacos asistido por IA",
        "sources": ["pubmed", "clinicaltrials", "openalex", "europepmc", "crossref", "arxiv"],
        "roles": [
            ("DRUG-DISCOVERY-PI", "Director de Descubrimiento Molecular", "Integra hallazgos químicos y biológicos globales en estrategias de optimización."),
            ("COMP-CHEMIST", "Químico Computacional (QSAR/Docking)", "Analiza afinidad, conformaciones, energía de enlace y propiedades fisicoquímicas."),
            ("ADMET-SPECIALIST", "Especialista ADMET y Toxicología", "Evalúa biodisponibilidad, metabolismo, selectividad y perfiles de seguridad."),
            ("SYNTHESIS-CHEMIST", "Químico de Síntesis Orgánica", "Evalúa viabilidad sintética, rutas catalíticas y escalado de laboratorio."),
            ("PATENT-GLOBAL-SCOUT", "Rastreador de Literatura y Ensayos Globales", "Compara avances de China, Japón, Europa y EE. UU."),
            ("DATA-AUDITOR", "Auditor Cuantitativo y Reproducibilidad", "Valida métricas, datasets y controles experimentales."),
        ],
    },
    {
        "id": "planetary-astro",
        "label": "🪐 Ciencia Planetaria y Astrofísica",
        "description": "Exoplanetas, biofirmas atmosféricas, propulsión, exploración espacial y telescopios globales.",
        "defaultTopic": "deteccion de exoplanetas habitables y biofirmas atmosfericas",
        "sources": ["arxiv", "openalex", "crossref", "multilingual_web"],
        "roles": [
            ("ASTRO-PI", "Investigador Principal en Astrofísica", "Sintetiza modelos orbitales, habitabilidad y campañas de observación internacionales."),
            ("EXOPLANET-SPECTROSCOPIST", "Espectroscopista de Atmósferas Planetarias", "Analiza espectros JWST/ARIEL, biofirmas químicas y fotometría."),
            ("PLANETARY-GEOLOGIST", "Geólogo Planetario y Astrobiólogo", "Evalúa composición interior, agua líquida, magnetosferas y química prebiótica."),
            ("PROPULSION-ENGINEER", "Ingeniero de Propulsión y Misiones", "Revisa arquitecturas espaciales, velas solares, propulsión eléctrica/nuclear."),
            ("GLOBAL-OBSERVATORY-MINER", "Minero de Preprints y Observatorios", "Integra arXiv, publicaciones asiáticas, europeas (ESA) y americanas (NASA)."),
            ("MODEL-AUDITOR", "Auditor Físico-Estadístico", "Evalúa incertidumbres, falsos positivos y robustez de los modelos."),
        ],
    },
    {
        "id": "engineering-tech",
        "label": "⚙️ Ingeniería Avanzada y Robótica",
        "description": "Aeroespacial, semiconductores, fotónica, robótica autónoma y manufactura de precisión.",
        "defaultTopic": "avances en chips fotonicos y robotica autonoma industrial",
        "sources": ["arxiv", "openalex", "crossref", "multilingual_web"],
        "roles": [
            ("CHIEF-SCIENTIST", "Científico Jefe de Ingeniería", "Conecta arquitectura de sistemas, desempeño y hoja de ruta de prototipos."),
            ("SYSTEMS-ENGINEER", "Ingeniero de Sistemas y Control", "Modela integración hardware/software, latencia y tolerancia a fallos."),
            ("SEMICONDUCTOR-PHYSICIST", "Especialista en Hardware y Nanofabricación", "Evalúa nodos, materiales, eficiencia térmica y fabricación."),
            ("SIMULATION-ANALYST", "Analista de Simulación y CAD/FEA", "Propone benchmarks, simulaciones multifísica y validación numérica."),
            ("GLOBAL-TECH-SCOUT", "Rastreador Técnico China/Asia/EU/US", "Detecta patentes, papers y avances industriales multilingües."),
            ("VALIDATION-AUDITOR", "Auditor de Estándares y Seguridad", "Contrasta TRL, métricas reales y reproducibilidad."),
        ],
    },
    {
        "id": "materials-energy",
        "label": "🔋 Materiales y Energía Limpia",
        "description": "Baterías de estado sólido, superconductores, catalizadores, fusión e hidrógeno verde.",
        "defaultTopic": "baterias de estado solido de alta densidad energetica",
        "sources": ["arxiv", "openalex", "crossref", "multilingual_web"],
        "roles": [
            ("MATERIALS-PI", "Investigador Principal de Materiales", "Consolida estructuras cristalinas, electrolitos y desempeño cíclico."),
            ("ELECTROCHEMIST", "Electroquímico Especialista en Celdas", "Analiza densidad energética, dendritas, interfaces y carga rápida."),
            ("ENERGY-SYSTEMS", "Ingeniero de Escalado Energético", "Evalúa costos por kWh, cadena de suministro y fabricación global."),
            ("COMPUTATIONAL-MAT", "Modelador Computacional de Materiales", "Revisa simulaciones DFT y cribado de nuevos compuestos."),
            ("GLOBAL-LAB-MINER", "Minero Global CN/JP/KR/EU/US", "Cruza avances de CATL/NIMS/Fraunhofer/MIT y laboratorios públicos."),
            ("LIFECYCLE-AUDITOR", "Auditor de Sostenibilidad y Seguridad", "Verifica estabilidad térmica, reciclaje y métricas comparativas."),
        ],
    },
    {
        "id": "neuro-ai-longevity",
        "label": "🧠 Neurociencia, Longevidad e IA",
        "description": "Envejecimiento celular, epigenética, interfaces cerebro-computadora y modelos científicos.",
        "defaultTopic": "reprogramacion celular epigenetica y longevidad saludable",
        "sources": ["pubmed", "clinicaltrials", "openalex", "europepmc", "arxiv", "multilingual_web"],
        "roles": [
            ("LONGEVITY-PI", "Investigador Principal en Longevidad/IA", "Orquesta hipótesis entre biología del envejecimiento e IA biomédica."),
            ("NEURO-BIOLOGIST", "Neurobiólogo y Especialista Celular", "Evalúa plasticidad, senescencia, biomarcadores y rutas metabólicas."),
            ("AI-SCIENTIST", "Investigador en IA Científica", "Integra modelos fundacionales, redes de grafos biológicos y predicción."),
            ("CLINICAL-TRANSLATOR", "Especialista en Traducción Clínica", "Mapea hallazgos preclínicos hacia ensayos humanos seguros."),
            ("GLOBAL-MINER", "Minero de Literatura Internacional", "Compara grupos de Asia, Europa y América en múltiples idiomas."),
            ("ETHICS-AUDITOR", "Auditor Científico y de Seguridad", "Verifica validez estadística, ética y evidencia reproducible."),
        ],
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _reconstruct_openalex_abstract(inv: dict[str, list[int]] | None) -> str:
    if not inv or not isinstance(inv, dict):
        return ""
    pos_map: dict[int, str] = {}
    for word, positions in inv.items():
        if isinstance(positions, list):
            for p in positions:
                if isinstance(p, int):
                    pos_map[p] = word
    if not pos_map:
        return ""
    max_pos = min(max(pos_map.keys()), 260)
    return " ".join(pos_map.get(i, "") for i in range(max_pos + 1)).strip()[:1600]


def search_pubmed(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_HEADERS) as client:
            sr = client.get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
                params={"db": "pubmed", "term": query, "retmax": max_results, "sort": "relevance", "retmode": "json"},
            )
            if sr.status_code != 200:
                return []
            ids = (sr.json().get("esearchresult") or {}).get("idlist") or []
            if not ids:
                return []
            ef = client.get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
                params={"db": "pubmed", "id": ",".join(ids[:max_results]), "retmode": "xml"},
            )
            if ef.status_code != 200:
                return []
            root = ET.fromstring(ef.text)
            for art in root.findall(".//PubmedArticle"):
                pmid = (art.findtext(".//MedlineCitation/PMID") or "").strip()
                title = "".join(art.find(".//ArticleTitle").itertext()).strip() if art.find(".//ArticleTitle") is not None else ""
                abs_parts = ["".join(ab.itertext()).strip() for ab in art.findall(".//AbstractText")]
                abstract = " ".join(p for p in abs_parts if p)[:1500]
                year = (art.findtext(".//JournalIssue/PubDate/Year") or art.findtext(".//JournalIssue/PubDate/MedlineDate") or "")[:4]
                journal = (art.findtext(".//Journal/Title") or "").strip()
                lang = (art.findtext(".//Language") or "eng").strip()[:2].lower()
                countries = list({c.text.strip() for c in art.findall(".//AffiliationInfo/Affiliation") if c.text})[:2]
                region = "global"
                aff_join = " ".join(countries).lower()
                if any(k in aff_join for k in ("china", "japan", "korea", "singapore", "beijing", "shanghai", "tokyo")):
                    region = "china_asia"
                elif any(k in aff_join for k in ("germany", "france", "uk", "united kingdom", "spain", "italy", "switzerland", "netherlands")):
                    region = "europe"
                elif any(k in aff_join for k in ("usa", "united states", "canada", "brazil", "mexico", "colombia", "argentina")):
                    region = "americas"
                if title:
                    items.append({
                        "source": "PubMed",
                        "id": f"PMID:{pmid}",
                        "title": title,
                        "year": year,
                        "journal": journal,
                        "abstract": abstract,
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
                        "lang": lang if len(lang) == 2 else "en",
                        "region": region,
                        "countries": [],
                        "citations": 0,
                        "kind": "peer-reviewed",
                    })
    except Exception:
        pass
    return items


def search_clinical_trials(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_HEADERS) as client:
            r = client.get(
                "https://clinicaltrials.gov/api/v2/studies",
                params={"query.term": query, "pageSize": max_results},
            )
            if r.status_code != 200:
                return []
            studies = r.json().get("studies") or []
            for st in studies[:max_results]:
                ps = st.get("protocolSection") or {}
                ident = ps.get("identificationModule") or {}
                status_m = ps.get("statusModule") or {}
                design_m = ps.get("designModule") or {}
                desc_m = ps.get("descriptionModule") or {}
                arms_m = ps.get("armsInterventionsModule") or {}
                locs_m = ps.get("contactsLocationsModule") or {}
                nct = str(ident.get("nctId") or "").strip()
                title = str(ident.get("briefTitle") or ident.get("officialTitle") or "").strip()
                phases = design_m.get("phases") or []
                interventions = [str(i.get("name") or "") for i in (arms_m.get("interventions") or []) if i.get("name")]
                countries = sorted({str(l.get("country") or "") for l in (locs_m.get("locations") or []) if l.get("country")})
                c_low = " ".join(countries).lower()
                region = "global"
                if any(k in c_low for k in ("china", "japan", "korea", "singapore", "taiwan", "india")):
                    region = "china_asia"
                elif any(k in c_low for k in ("germany", "france", "spain", "italy", "united kingdom", "switzerland", "netherlands")):
                    region = "europe"
                elif any(k in c_low for k in ("united states", "canada", "brazil", "mexico", "argentina", "colombia")):
                    region = "americas"
                summary = str(desc_m.get("briefSummary") or "")[:1200]
                if title:
                    items.append({
                        "source": "ClinicalTrials.gov",
                        "id": nct,
                        "title": f"{title} [{status_m.get('overallStatus', 'UNKNOWN')} | {', '.join(phases) or 'N/A'}]",
                        "year": str((status_m.get("startDateStruct") or {}).get("date") or "")[:4],
                        "journal": f"Intervenciones: {', '.join(interventions[:4])}" if interventions else "Ensayo Clínico",
                        "abstract": summary,
                        "url": f"https://clinicaltrials.gov/study/{nct}" if nct else "",
                        "lang": "en",
                        "region": region,
                        "countries": countries[:6],
                        "interventions": interventions[:6],
                        "citations": 0,
                        "kind": "clinical-trial",
                    })
    except Exception:
        pass
    return items


def search_openalex_by_region(query: str, region_key: str, max_results: int = 4) -> list[dict[str, Any]]:
    cfg = REGION_CONFIG.get(region_key, REGION_CONFIG["global"])
    params: dict[str, Any] = {"search": query, "per-page": max_results, "sort": "relevance_score:desc"}
    if cfg["codes"]:
        params["filter"] = f"authorships.institutions.country_code:{cfg['codes']}"
    items: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_HEADERS) as client:
            r = client.get("https://api.openalex.org/works", params=params)
            if r.status_code != 200:
                return []
            works = r.json().get("results") or []
            for w in works[:max_results]:
                title = str(w.get("title") or w.get("display_name") or "").strip()
                if not title:
                    continue
                doi = str(w.get("doi") or "").replace("https://doi.org/", "").strip()
                url = str(w.get("doi") or (w.get("primary_location") or {}).get("landing_page_url") or w.get("id") or "")
                countries: set[str] = set()
                for a in (w.get("authorships") or [])[:6]:
                    for inst in (a.get("institutions") or [])[:2]:
                        cc = str(inst.get("country_code") or "").strip()
                        if cc:
                            countries.add(cc)
                abstract = _reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
                venue = str(((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "OpenAlex")
                items.append({
                    "source": f"OpenAlex ({cfg['label']})",
                    "id": f"DOI:{doi}" if doi else str(w.get("id") or "").split("/")[-1],
                    "title": title,
                    "year": str(w.get("publication_year") or ""),
                    "journal": venue,
                    "abstract": abstract,
                    "url": url,
                    "lang": str(w.get("language") or "en")[:2].lower(),
                    "region": region_key,
                    "countries": sorted(countries)[:6],
                    "citations": int(w.get("cited_by_count") or 0),
                    "kind": "peer-reviewed",
                })
    except Exception:
        pass
    return items


def search_arxiv(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_HEADERS) as client:
            r = client.get(
                "https://export.arxiv.org/api/query",
                params={"search_query": f"all:{query}", "start": 0, "max_results": max_results},
            )
            if r.status_code != 200:
                return []
            ns = {"a": "http://www.w3.org/2005/Atom"}
            root = ET.fromstring(r.text)
            for entry in root.findall("a:entry", ns):
                aid_url = (entry.findtext("a:id", "", ns) or "").strip()
                aid = aid_url.split("/abs/")[-1] if "/abs/" in aid_url else aid_url
                title = re.sub(r"\s+", " ", (entry.findtext("a:title", "", ns) or "")).strip()
                summary = re.sub(r"\s+", " ", (entry.findtext("a:summary", "", ns) or "")).strip()[:1500]
                pub = (entry.findtext("a:published", "", ns) or "")[:4]
                if title:
                    items.append({
                        "source": "arXiv",
                        "id": f"arXiv:{aid}",
                        "title": title,
                        "year": pub,
                        "journal": "arXiv Preprint",
                        "abstract": summary,
                        "url": aid_url,
                        "lang": "en",
                        "region": "global",
                        "countries": [],
                        "citations": 0,
                        "kind": "preprint",
                    })
    except Exception:
        pass
    return items


def search_europe_pmc(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_HEADERS) as client:
            r = client.get(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                params={"query": query, "pageSize": max_results, "format": "json"},
            )
            if r.status_code != 200:
                return []
            rows = ((r.json().get("resultList") or {}).get("result")) or []
            for row in rows[:max_results]:
                title = str(row.get("title") or "").strip()
                if not title:
                    continue
                pmid = str(row.get("pmid") or "").strip()
                doi = str(row.get("doi") or "").strip()
                items.append({
                    "source": "Europe PMC",
                    "id": f"PMID:{pmid}" if pmid else (f"DOI:{doi}" if doi else str(row.get("id") or "")),
                    "title": title,
                    "year": str(row.get("pubYear") or ""),
                    "journal": str(row.get("journalTitle") or "Europe PMC"),
                    "abstract": str(row.get("abstractText") or "")[:1400],
                    "url": f"https://europepmc.org/article/MED/{pmid}" if pmid else (f"https://doi.org/{doi}" if doi else ""),
                    "lang": str(row.get("language") or "en")[:2].lower(),
                    "region": "europe",
                    "countries": [],
                    "citations": int(row.get("citedByCount") or 0),
                    "kind": "peer-reviewed",
                })
    except Exception:
        pass
    return items


def search_crossref(query: str, max_results: int = 4) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0, follow_redirects=True, headers=_HEADERS) as client:
            r = client.get("https://api.crossref.org/works", params={"query": query, "rows": max_results})
            if r.status_code != 200:
                return []
            rows = ((r.json().get("message") or {}).get("items")) or []
            for row in rows[:max_results]:
                titles = row.get("title") or []
                title = str(titles[0] if titles else "").strip()
                if not title:
                    continue
                doi = str(row.get("DOI") or "").strip()
                abstract = re.sub(r"<[^>]+>", "", str(row.get("abstract") or "")).strip()[:1200]
                yr = ""
                try:
                    yr = str(row["issued"]["date-parts"][0][0])
                except Exception:
                    pass
                items.append({
                    "source": "Crossref",
                    "id": f"DOI:{doi}" if doi else "",
                    "title": title,
                    "year": yr,
                    "journal": str((row.get("container-title") or ["Crossref"])[0]),
                    "abstract": abstract,
                    "url": f"https://doi.org/{doi}" if doi else "",
                    "lang": str(row.get("language") or "en")[:2].lower(),
                    "region": "global",
                    "countries": [],
                    "citations": int(row.get("is-referenced-by-count") or 0),
                    "kind": "scholarly-doi",
                })
    except Exception:
        pass
    return items


def _find_preset(domain_id: str) -> dict[str, Any]:
    for p in RESEARCH_PRESETS:
        if p["id"] == domain_id:
            return p
    return RESEARCH_PRESETS[0]


def _build_research_team(topic: str, domain_id: str, team_size: int, target_lang: str, skill_slugs: list[str]) -> list[dict[str, Any]]:
    preset = _find_preset(domain_id)
    roles = list(preset["roles"])
    target_n = max(3, min(10, int(team_size or len(roles))))
    lang_name = SUPPORTED_LANGUAGES.get(target_lang, SUPPORTED_LANGUAGES["es"])["name"]

    # Pad cleanly if user requests > 6 specialists
    extra_roles = [
        ("PATENT-SYNTHESIS", "Especialista en Patentes y Transferencia Tecnológica", "Rastrea patentes abiertas y viabilidad de transferencia."),
        ("STATISTICAL-MODELER", "Bioestadístico / Modelador Cuantitativo", "Diseña potencia estadística, ablaciones y validación cruzada."),
        ("PROTOCOLS-ENGINEER", "Ingeniero de Protocolos Experimentales", "Traduce hallazgos en protocolos reproducibles paso a paso."),
        ("ETHICS-SAFETY", "Auditor Ético y de Seguridad de Investigación", "Revisa riesgos, bioseguridad y cumplimiento regulatorio internacional."),
    ]
    while len(roles) < target_n and extra_roles:
        roles.append(extra_roles.pop(0))

    skills_ref = "\n".join(f"- `/{s}` (skill científica global verificada)" for s in skill_slugs)
    team: list[dict[str, Any]] = []
    for idx, (code, role_title, focus) in enumerate(roles[:target_n]):
        prompt = (
            f"Eres **{code} ({role_title})** del Equipo de Investigación Científica ANDROMEDA.\n"
            f"Idioma de trabajo obligatorio: **{lang_name}**.\n"
            f"Línea de investigación activa: **{topic}**\n"
            f"Tu especialidad: {focus}\n\n"
            f"REGLAS CIENTÍFICAS:\n"
            f"- Fundamenta cada afirmación en citas verificables (PMID, NCT, DOI, arXiv, país e idioma original).\n"
            f"- Cruza avances de China/Asia, Europa y América para proponer hipótesis novedosas.\n"
            f"- Distingue claramente entre evidencia clínica confirmada, resultados preclínicos y especulación.\n\n"
            f"SKILLS CIENTÍFICAS INYECTADAS:\n{skills_ref}"
        )
        team.append({
            "index": idx + 1,
            "name": code,
            "nickname": role_title,
            "displayName": f"{code} — {role_title}"[:64],
            "slug": _slugify(f"res-{code}"),
            "focus": focus,
            "prompt": prompt,
            "skills": list(skill_slugs),
            "avatar": f"mascot:M{(idx % 12) + 1}",
        })
    return team


def _synthesize_dossier_and_matrix(
    topic: str,
    target_lang: str,
    papers: list[dict[str, Any]],
    ml_summary: str,
    iteration: int = 1,
    prev_dossier: str = "",
) -> dict[str, Any]:
    lang_name = SUPPORTED_LANGUAGES.get(target_lang, SUPPORTED_LANGUAGES["es"])["name"]
    by_region: dict[str, list[dict[str, Any]]] = {"china_asia": [], "europe": [], "americas": [], "global": []}
    for p in papers:
        rk = p.get("region") if p.get("region") in by_region else "global"
        by_region[rk].append(p)

    # Build grounded bibliography text for LLM
    evidence_blocks: list[str] = []
    for rk in ("china_asia", "europe", "americas", "global"):
        label = REGION_CONFIG[rk]["label"]
        rows = by_region[rk][:8]
        if not rows:
            continue
        evidence_blocks.append(f"## {label} ({len(rows)} registros)")
        for it in rows:
            c_str = f" países={','.join(it['countries'])}" if it.get("countries") else ""
            cit = f" citas={it['citations']}" if it.get("citations") else ""
            evidence_blocks.append(
                f"- [{it['source']} | {it['id']} | {it['year']} | lang={it['lang']}{c_str}{cit}] "
                f"**{it['title']}** ({it['journal']}) — {it['abstract'][:360]} URL: {it['url']}"
            )
    if ml_summary:
        evidence_blocks.append(f"## Síntesis Web Multilingüe / Baidu / YouTube / PDF\n{ml_summary[:3000]}")

    prev_note = f"\n\nDOSSIER DE LA ITERACIÓN ANTERIOR (amplía y evoluciona sobre esto sin repetir lo ya cubierto):\n{prev_dossier[:2500]}" if prev_dossier else ""

    sys_p = (
        f"Eres el Director Científico Global de ANDROMEDA OS Research Lab. "
        f"Redacta TODO el dossier íntegramente en **{lang_name}**, traduciendo hallazgos de otros idiomas/países. "
        "Conecta rigurosamente descubrimientos de China/Asia, Europa y América usando SOLO los identificadores reales entregados (PMID, NCT, DOI, arXiv). "
        "Estructura obligatoria en Markdown:\n"
        "1. # Dossier Científico Global (Iteración v" + str(iteration) + ")\n"
        "2. ## Resumen Ejecutivo de Avances\n"
        "3. ## Matriz Comparativa por País / Región (tabla: Región/Países | Idioma | Descubrimiento / Fármaco / Tecnología | Cita Real)\n"
        "4. ## Hipótesis Cruzadas e Innovación (cómo combinar hallazgos entre regiones)\n"
        "5. ## Moléculas, Fármacos, Ensayos o Tecnologías Candidatas\n"
        "6. ## Brechas Abiertas y Próximas Consultas de Investigación (lista de 3-5 líneas concretas)\n"
        "7. ## Bibliografía Verificada (URLs y IDs exactos)\n"
        "Al final añade un bloque JSON con exactamente esta clave:\n"
        '```json\n{"nextIterationQueries":["consulta 1","consulta 2","consulta 3"]}\n```'
    )
    user_p = f"Tema científico: {topic}\nIteración: v{iteration}\n\nEVIDENCIA GLOBAL REAL:\n" + "\n".join(evidence_blocks) + prev_note

    llm_used = "deterministic-fallback"
    dossier_md = ""
    try:
        provider, raw = _quick_llm_call(sys_p, user_p)
        if raw and len(raw.strip()) > 200:
            llm_used = provider
            dossier_md = raw.strip()
    except Exception:
        pass

    next_queries: list[str] = []
    m = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", dossier_md)
    if m:
        try:
            jq = json.loads(m.group(1))
            next_queries = [str(x).strip() for x in (jq.get("nextIterationQueries") or []) if str(x).strip()][:5]
        except Exception:
            pass
    if not next_queries:
        next_queries = [
            f"{topic} clinical outcomes combination therapy",
            f"{topic} molecular mechanism resistance biomarkers",
            f"{topic} latest breakthroughs China Europe phase 2 3",
        ]

    if not dossier_md:
        lines = [
            f"# Dossier Científico Global — {topic} (v{iteration})",
            "",
            f"- Idioma destino: **{lang_name}**",
            f"- Total de registros científicos reales analizados: **{len(papers)}**",
            "",
            "## Matriz Comparativa por País / Región",
            "| Región | Idioma | Fuente / ID | Hallazgo / Título | Citas |",
            "|---|---|---|---|---|",
        ]
        for it in papers[:24]:
            rk = REGION_CONFIG.get(it.get("region", "global"), REGION_CONFIG["global"])["label"]
            lines.append(f"| {rk} | {it['lang']} | {it['source']} `{it['id']}` | {it['title'][:95]} | {it.get('citations', 0)} |")
        lines.extend(["", "## Próximas Consultas de Evolución", *[f"- {q}" for q in next_queries]])
        dossier_md = "\n".join(lines)

    region_counts = {k: len(v) for k, v in by_region.items()}
    return {
        "dossier": dossier_md,
        "llmUsed": llm_used,
        "regionCounts": region_counts,
        "nextIterationQueries": next_queries,
    }


def _update_job(job_id: str, **fields: Any) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        job.update(fields)
        elapsed = max(0.1, time.monotonic() - job["_startedMono"])
        pct = max(1, min(100, int(job.get("progress", 1))))
        if job.get("status") in ("completed", "failed"):
            eta = 0
        else:
            est_total = max(job.get("_baseEstSec", 40.0), elapsed / (pct / 100.0))
            eta = max(2, int(round(est_total - elapsed)))
        job["elapsedSeconds"] = int(round(elapsed))
        job["etaSeconds"] = eta


def _append_log(job_id: str, msg: str) -> None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return
        ts = datetime.now().strftime("%H:%M:%S")
        job.setdefault("logs", []).append(f"[{ts}] {msg}")


def _save_lab_record(record: dict[str, Any]) -> None:
    RESEARCH_LABS_DIR.mkdir(parents=True, exist_ok=True)
    lab_dir = RESEARCH_LABS_DIR / record["labId"]
    lab_dir.mkdir(parents=True, exist_ok=True)
    (lab_dir / "lab.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    (lab_dir / f"dossier_v{record.get('iteration', 1)}.md").write_text(record.get("dossier", ""), encoding="utf-8")
    (lab_dir / "dossier.md").write_text(record.get("dossier", ""), encoding="utf-8")


def _load_lab_record(lab_id: str) -> dict[str, Any] | None:
    safe = _slugify(lab_id)
    p = RESEARCH_LABS_DIR / safe / "lab.json"
    if not p.exists():
        # Try exact directory name
        p = RESEARCH_LABS_DIR / lab_id / "lab.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _run_research_pipeline(
    job_id: str,
    lab_id: str,
    topic: str,
    domain_id: str,
    lab_name: str,
    team_size: int,
    target_language: str,
    regions: list[str],
    sources: list[str],
    search_languages: list[str],
    include_baidu: bool,
    use_browser: bool,
    iteration: int = 1,
    prev_record: dict[str, Any] | None = None,
) -> None:
    temp_dir = RESEARCH_TMP_ROOT / f"rlab_{job_id}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    t_lang = normalize_lang_code(target_language, "es")
    active_regions = [r for r in regions if r in REGION_CONFIG] or list(REGION_CONFIG.keys())
    active_sources = set(sources or ["pubmed", "clinicaltrials", "openalex", "europepmc", "arxiv", "crossref", "multilingual_web"])

    papers: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    synthesized_skills: list[dict[str, Any]] = []
    ml_summary = ""
    total_cleanup = {"removed_files": 0, "freed_mb": 0.0, "temp_dir_deleted": True, "engine": "shutil"}

    try:
        _update_job(job_id, phase="Fase 1/5 · Traduciendo consultas científicas a múltiples idiomas", progress=12)
        qmap = translate_queries_multilingual(topic, list(dict.fromkeys(["en", t_lang, *search_languages])))
        en_query = qmap.get("en") or topic
        _append_log(job_id, f"🌐 Consultas científicas listas (EN='{en_query}', idiomas={','.join(search_languages)})")

        # Phase 2: Parallel Global Scientific Database Harvest
        _update_job(job_id, phase="Fase 2/5 · Consultando bases científicas reales (China/Asia, Europa, América)", progress=26)
        from freefall.persistent_swarm_queue import run_parallel_tasks

        tasks: list[dict[str, Any]] = []
        if "pubmed" in active_sources:
            tasks.append({"kind": "pubmed", "q": en_query, "role": "pubmed"})
        if "clinicaltrials" in active_sources:
            tasks.append({"kind": "clinicaltrials", "q": en_query, "role": "clinicaltrials"})
        if "arxiv" in active_sources:
            tasks.append({"kind": "arxiv", "q": en_query, "role": "arxiv"})
        if "europepmc" in active_sources:
            tasks.append({"kind": "europepmc", "q": en_query, "role": "europepmc"})
        if "crossref" in active_sources:
            tasks.append({"kind": "crossref", "q": en_query, "role": "crossref"})
        if "openalex" in active_sources:
            for rk in active_regions:
                tasks.append({"kind": "openalex", "region": rk, "q": en_query, "role": f"openalex-{rk}"})

        def _db_worker(task: dict[str, Any]) -> list[dict[str, Any]]:
            k = task["kind"]
            q = task["q"]
            if k == "pubmed":
                return search_pubmed(q, max_results=5)
            if k == "clinicaltrials":
                return search_clinical_trials(q, max_results=5)
            if k == "arxiv":
                return search_arxiv(q, max_results=5)
            if k == "europepmc":
                return search_europe_pmc(q, max_results=5)
            if k == "crossref":
                return search_crossref(q, max_results=4)
            if k == "openalex":
                return search_openalex_by_region(q, task["region"], max_results=4)
            return []

        swarm = run_parallel_tasks(
            kind="scientific_db_harvest",
            title=f"Research Lab v{iteration}: {topic[:70]}",
            tasks=tasks,
            worker_fn=_db_worker,
            job_id=f"rl_{job_id}",
            max_workers=min(6, max(1, len(tasks))),
            max_retries=1,
            ram_limit_mb=1536,
        )

        db_counts: dict[str, int] = {}
        for tinfo in swarm.get("tasks") or []:
            role = str(tinfo.get("role") or "")
            out = tinfo.get("output") or []
            if tinfo.get("status") == "completed" and isinstance(out, list):
                db_counts[role] = len(out)
                for row in out:
                    key = row.get("id") or row.get("title")
                    if key and key not in seen_ids:
                        seen_ids.add(key)
                        papers.append(row)
        _append_log(job_id, f"📚 Registros científicos únicos recolectados: {len(papers)} ({json.dumps(db_counts)})")

        # Phase 3: Multilingual Web + Baidu + Blood Browser + PDFs + YouTube
        if "multilingual_web" in active_sources:
            _update_job(job_id, phase="Fase 3/5 · Rastreo Web Multilingüe (Blood Browser + Baidu + Wikipedia + PDF + YT)", progress=52)
            ml = run_multilingual_research(
                topic=topic,
                target_language=t_lang,
                search_languages=search_languages,
                include_web=True,
                include_baidu=include_baidu,
                include_youtube=True,
                include_pdfs=True,
                use_browser=use_browser,
                max_per_lang=2,
                category="scientific-research",
                extra_instructions="Prioriza evidencia científica, fármacos, moléculas, ensayos, instituciones y avances por país.",
            )
            if ml.get("ok"):
                ml_summary = str(ml.get("markdown") or "")
                synthesized_skills.append({
                    "slug": ml.get("skillSlug", ""),
                    "title": f"Investigación Multilingüe Global — {topic[:40]}",
                    "path": ml.get("skillPath", ""),
                    "sourcesCount": ml.get("sourcesAnalyzed", 0),
                    "markdown": ml_summary,
                })
                cl = ml.get("cleanup") or {}
                total_cleanup["removed_files"] += int(cl.get("removed_files", 0) or 0)
                total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(cl.get("freed_mb", 0.0) or 0.0), 4)
                _append_log(job_id, f"🧠 Skill multilingüe sintetizada: `{ml.get('skillSlug')}` (limpieza={cl.get('removed_files', 0)} arch., {cl.get('freed_mb', 0)} MB)")

        # Phase 4: Cross-Country Breakthrough Dossier & Scientific SKILL.md
        _update_job(job_id, phase="Fase 4/5 · Traduciendo hallazgos y generando Dossier Científico + Skills", progress=74)
        prev_dossier = str((prev_record or {}).get("dossier") or "")
        dos = _synthesize_dossier_and_matrix(
            topic=topic,
            target_lang=t_lang,
            papers=papers,
            ml_summary=ml_summary,
            iteration=iteration,
            prev_dossier=prev_dossier,
        )

        # Save core scientific dossier skill
        sci_text = (
            f"Tema: {topic}\nIteración: v{iteration}\n"
            f"Distribución por región: {json.dumps(dos['regionCounts'])}\n\n"
            + dos["dossier"]
        )
        sci_sources = [f"[{p['source']} {p['id']}] {p['url']}" for p in papers[:20]]
        sci_synth = synthesize_skill_with_llm(
            sci_text,
            topic_hint=f"research-{domain_id}-{topic[:30]}-v{iteration}",
            sources_summary=sci_sources,
            target_language=t_lang,
            category="scientific-research",
            extra_instructions="Conserva intactos los identificadores reales PMID, NCT, DOI, arXiv y países de origen.",
        )
        AGENTS_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
        sk_dir = AGENTS_SKILLS_DIR / sci_synth["slug"]
        sk_dir.mkdir(parents=True, exist_ok=True)
        sk_file = sk_dir / "SKILL.md"
        sk_file.write_text(sci_synth["markdown"], encoding="utf-8")
        synthesized_skills.append({
            "slug": sci_synth["slug"],
            "title": f"Dossier Científico v{iteration} — {topic[:40]}",
            "path": str(sk_file),
            "sourcesCount": len(papers),
            "markdown": sci_synth["markdown"],
        })

        # Phase 5: Build specialized Scientific Research Team
        _update_job(job_id, phase="Fase 5/5 · Construyendo Equipo de Investigación Científica", progress=90)
        skill_slugs = [s["slug"] for s in synthesized_skills if s.get("slug")]
        team = _build_research_team(topic, domain_id, team_size, t_lang, skill_slugs)

        # Merge previous citations across iterations
        merged_citations = list(papers)
        if prev_record and isinstance(prev_record.get("papers"), list):
            for op in prev_record["papers"]:
                oid = op.get("id") or op.get("title")
                if oid and oid not in seen_ids:
                    seen_ids.add(oid)
                    merged_citations.append(op)

        record = {
            "labId": lab_id,
            "labName": lab_name or f"Lab-{_slugify(topic[:28]).upper()}",
            "topic": topic,
            "domainId": domain_id,
            "domainLabel": _find_preset(domain_id)["label"],
            "targetLanguage": t_lang,
            "regions": active_regions,
            "sources": sorted(active_sources),
            "searchLanguages": search_languages,
            "iteration": iteration,
            "updatedAt": _now_iso(),
            "createdAt": (prev_record or {}).get("createdAt") or _now_iso(),
            "papersCount": len(merged_citations),
            "newPapersCount": len(papers),
            "dbCounts": db_counts,
            "regionCounts": dos["regionCounts"],
            "papers": merged_citations[:60],
            "dossier": dos["dossier"],
            "nextIterationQueries": dos["nextIterationQueries"],
            "skills": [{"slug": s["slug"], "title": s["title"], "path": s["path"], "sourcesCount": s["sourcesCount"]} for s in synthesized_skills],
            "team": team,
            "llmUsed": dos["llmUsed"],
            "deployed": bool((prev_record or {}).get("deployed", False)),
            "history": list((prev_record or {}).get("history") or []) + [
                {"iteration": iteration, "at": _now_iso(), "topic": topic, "newPapers": len(papers)}
            ],
        }
        _save_lab_record(record)
        _update_job(
            job_id,
            status="completed",
            progress=100,
            phase=f"Completado · Iteración v{iteration} ({len(papers)} registros reales, {len(team)} investigadores)",
            result=record,
        )
        _append_log(job_id, f"✅ Laboratorio `{lab_id}` v{iteration} listo con {len(papers)} papers/ensayos reales y {len(synthesized_skills)} skills científicas.")
    except Exception as exc:
        _update_job(job_id, status="failed", progress=100, phase=f"Error: {exc}", error=str(exc))
        _append_log(job_id, f"❌ Error: {exc}")
    finally:
        cl_own = guaranteed_cleanup(temp_dir)
        total_cleanup["removed_files"] += int(cl_own.get("removed_files", 0) or 0)
        total_cleanup["freed_mb"] = round(total_cleanup["freed_mb"] + float(cl_own.get("freed_mb", 0.0) or 0.0), 4)
        total_cleanup["temp_dir_deleted"] = bool(cl_own.get("temp_dir_deleted", True))
        _update_job(job_id, cleanup=total_cleanup)
        # Also attach cleanup inside result if completed
        with _JOBS_LOCK:
            job = _JOBS.get(job_id)
            if job and isinstance(job.get("result"), dict):
                job["result"]["cleanup"] = total_cleanup


def get_research_lab_presets() -> dict[str, Any]:
    return {
        "ok": True,
        "presets": RESEARCH_PRESETS,
        "regions": [{"id": k, **v} for k, v in REGION_CONFIG.items()],
        "languages": [{"code": k, **v} for k, v in SUPPORTED_LANGUAGES.items()],
        "databases": [
            {"id": "pubmed", "label": "PubMed / NCBI (PMID)"},
            {"id": "clinicaltrials", "label": "ClinicalTrials.gov v2 (NCT)"},
            {"id": "openalex", "label": "OpenAlex Multi-País (CN/JP/KR/EU/US)"},
            {"id": "europepmc", "label": "Europe PMC (Biomedicina EU)"},
            {"id": "arxiv", "label": "arXiv (Física/Astro/IA/q-bio)"},
            {"id": "crossref", "label": "Crossref (Ingeniería/DOI)"},
            {"id": "multilingual_web", "label": "Web Multilingüe + Baidu + Blood Browser + PDF + YT"},
        ],
    }


def start_research_lab_job(
    topic: str,
    domain_id: str = "oncology-medicine",
    lab_name: str = "",
    team_size: int = 6,
    target_language: str = "es",
    regions: list[str] | None = None,
    sources: list[str] | None = None,
    search_languages: list[str] | None = None,
    include_baidu: bool = True,
    use_browser: bool = True,
) -> dict[str, Any]:
    clean_topic = (topic or "").strip()
    if not clean_topic:
        return {"ok": False, "error": "Escribe un tema científico o pregunta de investigación."}

    job_id = uuid.uuid4().hex[:10]
    lab_id = _slugify(lab_name or f"lab-{clean_topic[:24]}") + f"-{job_id[:5]}"
    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "ok": True,
            "jobId": job_id,
            "labId": lab_id,
            "status": "running",
            "phase": "Inicializando laboratorio científico global...",
            "progress": 5,
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] 🔬 Iniciando investigación global para: {clean_topic}"],
            "elapsedSeconds": 0,
            "etaSeconds": 45,
            "_startedMono": time.monotonic(),
            "_baseEstSec": 45.0,
            "cleanup": None,
            "result": None,
            "error": None,
        }

    t = threading.Thread(
        target=_run_research_pipeline,
        kwargs={
            "job_id": job_id,
            "lab_id": lab_id,
            "topic": clean_topic,
            "domain_id": domain_id,
            "lab_name": lab_name,
            "team_size": max(3, min(10, int(team_size or 6))),
            "target_language": target_language,
            "regions": regions or list(REGION_CONFIG.keys()),
            "sources": sources or ["pubmed", "clinicaltrials", "openalex", "europepmc", "arxiv", "crossref", "multilingual_web"],
            "search_languages": search_languages or ["es", "en", "zh", "fr", "de"],
            "include_baidu": include_baidu,
            "use_browser": use_browser,
            "iteration": 1,
            "prev_record": None,
        },
        daemon=True,
    )
    t.start()
    return {"ok": True, "jobId": job_id, "labId": lab_id}


def evolve_research_lab_job(
    lab_id: str,
    focus_prompt: str = "",
    target_language: str = "",
    include_baidu: bool = True,
    use_browser: bool = True,
) -> dict[str, Any]:
    prev = _load_lab_record(lab_id)
    if not prev:
        return {"ok": False, "error": f"Laboratorio no encontrado: {lab_id}"}
    next_iter = int(prev.get("iteration", 1)) + 1
    next_q = (focus_prompt or "").strip()
    if not next_q:
        qs = prev.get("nextIterationQueries") or []
        next_q = qs[0] if qs else f"{prev.get('topic', '')} latest breakthrough"

    job_id = uuid.uuid4().hex[:10]
    with _JOBS_LOCK:
        _JOBS[job_id] = {
            "ok": True,
            "jobId": job_id,
            "labId": prev["labId"],
            "iteration": next_iter,
            "status": "running",
            "phase": f"Evolucionando laboratorio a v{next_iter}...",
            "progress": 5,
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] 🔄 Iteración v{next_iter}: profundizando en '{next_q}'"],
            "elapsedSeconds": 0,
            "etaSeconds": 40,
            "_startedMono": time.monotonic(),
            "_baseEstSec": 40.0,
            "cleanup": None,
            "result": None,
            "error": None,
        }

    t = threading.Thread(
        target=_run_research_pipeline,
        kwargs={
            "job_id": job_id,
            "lab_id": prev["labId"],
            "topic": next_q,
            "domain_id": str(prev.get("domainId") or "oncology-medicine"),
            "lab_name": str(prev.get("labName") or ""),
            "team_size": len(prev.get("team") or []) or 6,
            "target_language": target_language or str(prev.get("targetLanguage") or "es"),
            "regions": list(prev.get("regions") or REGION_CONFIG.keys()),
            "sources": list(prev.get("sources") or ["pubmed", "clinicaltrials", "openalex", "europepmc", "arxiv", "crossref", "multilingual_web"]),
            "search_languages": list(prev.get("searchLanguages") or ["es", "en", "zh", "fr", "de"]),
            "include_baidu": include_baidu,
            "use_browser": use_browser,
            "iteration": next_iter,
            "prev_record": prev,
        },
        daemon=True,
    )
    t.start()
    return {"ok": True, "jobId": job_id, "labId": prev["labId"], "iteration": next_iter}


def get_research_lab_job(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return {"ok": False, "error": "Job no encontrado"}
        return {k: v for k, v in job.items() if not k.startswith("_")}


def cancel_research_job(job_id: str) -> dict[str, Any]:
    jid = (job_id or "").strip()
    with _JOBS_LOCK:
        job = _JOBS.get(jid)
        if not job:
            return {"ok": False, "statusCode": 404, "error": "Job no encontrado"}
        if job.get("status") == "running":
            job["status"] = "cancelled"
            job["phase"] = "Cancelado por el usuario"
            job["progress"] = 100
        return {"ok": True, "jobId": jid, "status": job.get("status")}


def delete_research_lab(lab_id: str) -> dict[str, Any]:
    lid = re.sub(r"[^a-zA-Z0-9_\-]", "", (lab_id or "").strip())
    if not lid:
        return {"ok": False, "statusCode": 400, "error": "labId requerido"}
    removed = False
    ldir = RESEARCH_LABS_DIR / lid
    if ldir.exists() and ldir.resolve().parent == RESEARCH_LABS_DIR.resolve():
        shutil.rmtree(ldir, ignore_errors=True)
        removed = True
    try:
        delete_research_refresh_schedule(lid)
    except Exception:
        pass
    with _JOBS_LOCK:
        for k, v in list(_JOBS.items()):
            if v.get("labId") == lid or k == lid:
                _JOBS.pop(k, None)
                removed = True
    return {"ok": True, "labId": lid, "deleted": removed}


def list_research_labs() -> dict[str, Any]:
    labs: list[dict[str, Any]] = []
    if RESEARCH_LABS_DIR.exists():
        for lp in sorted(RESEARCH_LABS_DIR.glob("*/lab.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                data = json.loads(lp.read_text(encoding="utf-8"))
                labs.append({
                    "labId": data.get("labId"),
                    "labName": data.get("labName"),
                    "topic": data.get("topic"),
                    "domainId": data.get("domainId"),
                    "domainLabel": data.get("domainLabel"),
                    "iteration": data.get("iteration", 1),
                    "papersCount": data.get("papersCount", 0),
                    "regionCounts": data.get("regionCounts", {}),
                    "targetLanguage": data.get("targetLanguage", "es"),
                    "deployed": data.get("deployed", False),
                    "updatedAt": data.get("updatedAt"),
                    "skillsCount": len(data.get("skills") or []),
                    "teamSize": len(data.get("team") or []),
                })
            except Exception:
                pass
    return {"ok": True, "labs": labs[:30]}


def deploy_research_lab(lab_id_or_job_id: str) -> dict[str, Any]:
    """Create all specialist research bots and inject synthesized scientific SKILL.md skills."""
    record = _load_lab_record(lab_id_or_job_id)
    if not record:
        with _JOBS_LOCK:
            j = _JOBS.get(lab_id_or_job_id)
            if j and isinstance(j.get("result"), dict):
                record = j["result"]
    if not record:
        return {"ok": False, "error": f"Laboratorio/job no encontrado: {lab_id_or_job_id}"}

    created_bots: list[dict[str, Any]] = []
    bot_folders: list[str] = []
    for member in record.get("team") or []:
        folder = _slugify(f"{record['labId'][:16]}-{member['name']}")
        res = write_bot_files(
            folder=folder,
            name=member["name"],
            nickname=member.get("nickname", ""),
            prompt=member.get("prompt", ""),
            skills=member.get("skills") or [],
            avatar=member.get("avatar", "mascot:M1"),
        )
        created_bots.append({"folder": folder, "name": member["name"], "role": member.get("nickname", ""), "ok": bool(res.get("ok", True))})
        bot_folders.append(folder)

    # Inject every synthesized scientific skill into all lab bots
    injected = 0
    for sk in record.get("skills") or []:
        sk_path = Path(str(sk.get("path") or ""))
        if sk_path.exists():
            inject_skill_to_bots(
                skill_slug=sk["slug"],
                skill_markdown=sk_path.read_text(encoding="utf-8", errors="replace"),
                bot_folders=bot_folders,
            )
            injected += 1

    record["deployed"] = True
    record["deployedBots"] = bot_folders
    _save_lab_record(record)
    return {"ok": True, "labId": record["labId"], "botsCreated": len(created_bots), "skillsInjected": injected, "bots": created_bots}


_RL_SCHED_LOCK = threading.RLock()
_RL_RUNNING: set[str] = set()


def _load_research_schedules() -> list[dict[str, Any]]:
    with _RL_SCHED_LOCK:
        if not RESEARCH_SCHEDULES_FILE.exists():
            return []
        try:
            data = json.loads(RESEARCH_SCHEDULES_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []


def _save_research_schedules(items: list[dict[str, Any]]) -> None:
    with _RL_SCHED_LOCK:
        RESEARCH_LABS_DIR.mkdir(parents=True, exist_ok=True)
        RESEARCH_SCHEDULES_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def set_research_auto_refresh(lab_id: str, interval_hours: int = 24) -> dict[str, Any]:
    now_ep = time.time()
    hrs = int(interval_hours or 0)
    rec = _load_lab_record(lab_id) or {}
    t_lang = str(rec.get("targetLanguage") or "es")
    with _RL_SCHED_LOCK:
        items = [x for x in _load_research_schedules() if x.get("labId") != lab_id]
        if hrs > 0:
            next_ep = now_ep + hrs * 3600
            items.append({
                "labId": lab_id,
                "intervalHours": hrs,
                "targetLanguage": t_lang,
                "updatedAt": _now_iso(),
                "lastRunAt": _now_iso(),
                "nextRunEpoch": next_ep,
                "nextRunAt": datetime.fromtimestamp(next_ep, tz=timezone.utc).isoformat(),
                "runsCount": 1,
                "lastStatus": "scheduled",
                "enabled": True,
            })
        _save_research_schedules(items)
    return {"ok": True, "labId": lab_id, "intervalHours": hrs, "schedules": items}


def list_research_refresh_schedules() -> dict[str, Any]:
    return {"ok": True, "schedules": _load_research_schedules()}


def delete_research_refresh_schedule(lab_id: str) -> dict[str, Any]:
    lid = (lab_id or "").strip()
    with _RL_SCHED_LOCK:
        items = _load_research_schedules()
        kept = [x for x in items if x.get("labId") != lid]
        _save_research_schedules(kept)
    return {"ok": True, "deleted": len(items) - len(kept), "schedules": kept}


def run_research_refresh_now(lab_id: str, focus_prompt: str = "") -> dict[str, Any]:
    lid = (lab_id or "").strip()
    with _RL_SCHED_LOCK:
        if lid in _RL_RUNNING:
            return {"ok": False, "error": "Research refresh already running", "busy": True}
        _RL_RUNNING.add(lid)
    try:
        ev = evolve_research_lab_job(
            lab_id=lid,
            focus_prompt=focus_prompt or "Latest 2026 breakthroughs, clinical/experimental results, patents, and global updates",
        )
        if not ev.get("ok"):
            return ev
        jid = str(ev["jobId"])
        deadline = time.time() + 180.0
        final_job: dict[str, Any] = {}
        while time.time() < deadline:
            snap = get_research_lab_job(jid)
            if snap.get("status") in ("completed", "failed"):
                final_job = snap
                break
            time.sleep(2.0)

        now_ep = time.time()
        with _RL_SCHED_LOCK:
            items = _load_research_schedules()
            entry = next((x for x in items if x.get("labId") == lid), None)
            if entry:
                hrs = max(1, int(entry.get("intervalHours", 24) or 24))
                next_ep = now_ep + hrs * 3600
                entry["lastRunAt"] = _now_iso()
                entry["nextRunEpoch"] = next_ep
                entry["nextRunAt"] = datetime.fromtimestamp(next_ep, tz=timezone.utc).isoformat()
                entry["runsCount"] = int(entry.get("runsCount", 0)) + 1
                entry["lastStatus"] = str(final_job.get("status") or "running")
                entry["lastJobId"] = jid
                _save_research_schedules(items)

        return {
            "ok": final_job.get("status") == "completed",
            "labId": lid,
            "jobId": jid,
            "iteration": ev.get("iteration"),
            "status": final_job.get("status", "running"),
            "runsCount": int(entry.get("runsCount", 1)) if entry else 1,
            "result": final_job.get("result"),
        }
    finally:
        with _RL_SCHED_LOCK:
            _RL_RUNNING.discard(lid)


class ResearchLabRefreshDaemon:
    def __init__(self) -> None:
        self._started = False

    def tick_once(self) -> list[dict[str, Any]]:
        now = time.time()
        out: list[dict[str, Any]] = []
        for item in _load_research_schedules():
            lid = str(item.get("labId") or "")
            if lid and item.get("enabled", True) and now >= float(item.get("nextRunEpoch", now + 3600)):
                out.append(run_research_refresh_now(lid))
        return out

    def start(self) -> None:
        if self._started:
            return
        self._started = True

        def _loop() -> None:
            while True:
                try:
                    now = time.time()
                    for item in _load_research_schedules():
                        lid = str(item.get("labId") or "")
                        if lid and item.get("enabled", True) and now >= float(item.get("nextRunEpoch", now + 3600)):
                            threading.Thread(target=run_research_refresh_now, args=(lid,), daemon=True).start()
                except Exception:
                    pass
                time.sleep(60)

        threading.Thread(target=_loop, daemon=True).start()


RESEARCH_REFRESH_DAEMON = ResearchLabRefreshDaemon()
