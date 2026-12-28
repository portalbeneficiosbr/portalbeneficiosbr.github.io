"""Utilitarios compartilhados: escrita atomica, Google Drive, formatacao e ofertas."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import unicodedata
from pathlib import Path
from typing import Any

import pytz
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = BASE_DIR / "docs"
TEMPLATES_DIR = BASE_DIR / "templates"
LOGS_DIR = BASE_DIR / "logs"

TZ_BRASILIA = pytz.timezone("America/Sao_Paulo")
DEFAULT_DRIVE_DATA_DIR = Path(r"C:\Users\Usuario\Meu Drive\portal-beneficios-br\data")

load_dotenv(BASE_DIR / ".env")

PLATAFORMA_CONFIG = {
    "Mercado Livre": {
        "key": "mercadolivre",
        "btn_class": "btn-mercadolivre",
        "cta": "Ver no Mercado Livre",
        "cor_bg": (255, 230, 0),
        "cor_fg": (26, 26, 26),
    },
    "Shopee": {
        "key": "shopee",
        "btn_class": "btn-shopee",
        "cta": "Ver na Shopee",
        "cor_bg": (238, 77, 45),
        "cor_fg": (255, 255, 255),
    },
    "TikTok Shop": {
        "key": "tiktok",
        "btn_class": "btn-tiktok",
        "cta": "Ver no TikTok Shop",
        "cor_bg": (18, 18, 18),
        "cor_fg": (255, 255, 255),
    },
}


def agora_brasilia() -> dt.datetime:
    return dt.datetime.now(TZ_BRASILIA)


def obter_drive_data_dir() -> Path | None:
    """Retorna o diretorio de espelhamento no Google Drive se estiver acessivel."""
    env_dir = os.getenv("DRIVE_DATA_DIR", "").strip()
    candidato = Path(env_dir) if env_dir else DEFAULT_DRIVE_DATA_DIR
    try:
        # So usa o Drive se o diretorio raiz do Drive ja existir
        if candidato.exists():
            return candidato
        if candidato.parent.exists() or (candidato.parent.parent.exists() and "Meu Drive" in str(candidato)):
            candidato.mkdir(parents=True, exist_ok=True)
            return candidato
    except OSError:
        return None
    return None


def salvar_json_atomico(caminho: Path, payload: Any) -> None:
    """Grava JSON em arquivo temporario, valida sintaxe e substitui atomicamente."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    texto = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp.write_text(texto, encoding="utf-8")
    # Valida integridade antes do replace
    json.loads(tmp.read_text(encoding="utf-8"))
    tmp.replace(caminho)


def carregar_json(caminho: Path, padrao: Any) -> Any:
    if not caminho.exists():
        return padrao
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return padrao


def espelhar_para_drive(origem: Path, nome_destino: str | None = None) -> bool:
    """Espelha arquivo especifico para a pasta do Google Drive sem quebrar se indisponivel."""
    drive_dir = obter_drive_data_dir()
    if drive_dir is None or not origem.exists():
        return False
    try:
        destino = drive_dir / (nome_destino or origem.name)
        tmp = destino.with_suffix(destino.suffix + ".tmp")
        shutil.copy2(origem, tmp)
        tmp.replace(destino)
        return True
    except OSError:
        return False


def ler_ofertas_manuais_drive() -> list[dict[str, Any]]:
    """Le ofertas_manuais.json da pasta do Google Drive (ou ./data como fallback)."""
    candidatos = []
    drive_dir = obter_drive_data_dir()
    if drive_dir is not None:
        candidatos.append(drive_dir / "ofertas_manuais.json")
    candidatos.append(DATA_DIR / "ofertas_manuais.json")

    for arq in candidatos:
        if arq.exists():
            dados = carregar_json(arq, [])
            if isinstance(dados, dict) and isinstance(dados.get("ofertas"), list):
                return dados["ofertas"]
            if isinstance(dados, list):
                return dados
    return []


def slugify(texto: str, max_len: int = 80) -> str:
    norm = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"[^a-zA-Z0-9\s-]", "", norm).lower()
    norm = re.sub(r"[\s_-]+", "-", norm).strip("-")
    return (norm[:max_len].rstrip("-")) or "noticia"


def formatar_brl(valor: float | int | None) -> str:
    if valor is None:
        return ""
    v = float(valor)
    inteiro, dec = f"{v:,.2f}".split(".")
    inteiro = inteiro.replace(",", ".")
    return f"R$ {inteiro},{dec}"


def normalizar_plataforma(nome: str) -> str:
    low = (nome or "").strip().lower()
    if "mercado" in low or low == "ml":
        return "Mercado Livre"
    if "shopee" in low:
        return "Shopee"
    if "tiktok" in low or "tik tok" in low:
        return "TikTok Shop"
    return "Mercado Livre"


def preparar_ofertas_para_vitrine(ofertas_raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filtra ativas, enriquece metadados visuais e alterna plataformas por prioridade."""
    ativas = [o for o in ofertas_raw if o.get("ativo", False) and o.get("link_afiliado")]
    ativas.sort(key=lambda o: (int(o.get("prioridade", 99)), -int(o.get("desconto_pct", 0))))

    grupos: dict[str, list[dict[str, Any]]] = {
        "Mercado Livre": [],
        "Shopee": [],
        "TikTok Shop": [],
    }

    for item in ativas:
        plat = normalizar_plataforma(item.get("plataforma", ""))
        cfg = PLATAFORMA_CONFIG[plat]
        preco_orig = float(item.get("preco_original") or 0)
        preco_atual = float(item.get("preco_atual") or 0)
        desconto = item.get("desconto_pct")
        if desconto is None and preco_orig > preco_atual > 0:
            desconto = round((1 - (preco_atual / preco_orig)) * 100)
        desconto = max(0, int(desconto or 0))

        enriquecido = dict(item)
        enriquecido["plataforma"] = plat
        enriquecido["btn_class"] = cfg["btn_class"]
        enriquecido["cta_texto"] = item.get("cta_texto") or cfg["cta"]
        enriquecido["preco_original_fmt"] = formatar_brl(preco_orig) if preco_orig > preco_atual else ""
        enriquecido["preco_atual_fmt"] = formatar_brl(preco_atual) if preco_atual > 0 else "Ver preço"
        enriquecido["desconto_pct"] = desconto
        grupos[plat].append(enriquecido)

    # Alternancia round-robin entre plataformas mantendo prioridade
    ordem_plats = ["Mercado Livre", "Shopee", "TikTok Shop"]
    intercaladas: list[dict[str, Any]] = []
    while any(grupos[p] for p in ordem_plats):
        for p in ordem_plats:
            if grupos[p]:
                intercaladas.append(grupos[p].pop(0))

    return intercaladas


def obter_site_url() -> str:
    url = os.getenv("SITE_URL", "").strip().rstrip("/")
    if not url:
        return "https://SEU_USUARIO.github.io/portal-beneficios-br"
    return url
