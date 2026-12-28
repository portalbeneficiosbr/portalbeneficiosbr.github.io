"""Classe base e utilitarios para adapters Playwright de afiliados."""
from __future__ import annotations

import hashlib
import io
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from PIL import Image

PRECO_MIN = 15.0
PRECO_MAX = 120.0
AVALIACAO_MIN = 4.5
DESCONTO_MIN = 10

CONSULTAS_CASA = [
    "organizador cozinha hermetico",
    "lampada led economica kit",
    "redutor vazao agua torneira",
    "kit potes cozinha organizador",
    "extensao eletrica filtro linha",
    "escorredor louca dobravel",
]

TERMOS_BLOQUEIO_ACESSO = [
    "captcha",
    "verify you are human",
    "verifique que você é humano",
    "verificação de segurança",
    "faça login para continuar",
    "entrar na sua conta",
    "access denied",
    "robot check",
    "slider captcha",
]

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}


class PlataformaBloqueadaError(RuntimeError):
    """Lancada quando a plataforma exige login, verificacao humana ou captcha."""


@dataclass
class ResultadoAuditoria:
    disponivel: bool
    preco_atual: float | None = None
    motivo: str = ""


def delay_humano(min_s: float = 1.4, max_s: float = 3.2) -> None:
    time.sleep(random.uniform(min_s, max_s))


def parse_preco_brl(texto: str | None) -> float | None:
    if not texto:
        return None
    limpo = texto.replace("\xa0", " ").strip()
    m = re.search(r"(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{2}))?", limpo)
    if not m:
        return None
    inteiro = m.group(1).replace(".", "")
    centavos = m.group(2) or "00"
    try:
        return float(f"{inteiro}.{centavos}")
    except ValueError:
        return None


def parse_avaliacao(texto: str | None) -> float | None:
    if not texto:
        return None
    m = re.search(r"([0-5](?:[.,]\d)?)", texto)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "."))
    except ValueError:
        return None


def detectar_bloqueio_ou_login(page: Any) -> str | None:
    """Detecta paginas de login/captcha para interromper a plataforma de forma segura."""
    try:
        url = (page.url or "").lower()
        if any(k in url for k in ("/login", "/signin", "/account/login", "verify", "captcha", "challenge")):
            return f"Redirecionamento para login/verificação ({url})"
        titulo = (page.title() or "").lower()
        corpo = (page.inner_text("body") or "")[:2500].lower()
        for termo in TERMOS_BLOQUEIO_ACESSO:
            if termo in titulo or termo in corpo:
                return f"Verificação humana ou login detectado ('{termo}')"
    except Exception:
        return None
    return None


def gerar_id_produto(plataforma_key: str, url_ou_titulo: str) -> str:
    h = hashlib.sha1(url_ou_titulo.encode("utf-8", errors="ignore")).hexdigest()[:10]
    return f"{plataforma_key}-{h}"


def baixar_e_otimizar_imagem(url_imagem: str, destino_webp: Path, largura_max: int = 400, qualidade: int = 82) -> bool:
    """Baixa a foto oficial real do produto e converte para WebP sem distorcao."""
    if not url_imagem or not url_imagem.startswith(("http://", "https://")):
        return False
    try:
        resp = requests.get(url_imagem, headers=HTTP_HEADERS, timeout=20)
        resp.raise_for_status()
        with Image.open(io.BytesIO(resp.content)) as img:
            if img.mode in ("RGBA", "LA", "P"):
                fundo = Image.new("RGB", img.size, (255, 255, 255))
                convertida = img.convert("RGBA")
                fundo.paste(convertida, mask=convertida.split()[-1])
                img_final = fundo
            else:
                img_final = img.convert("RGB")

            largura, altura = img_final.size
            if largura > largura_max:
                nova_altura = max(1, int(round(altura * (largura_max / float(largura)))))
                img_final = img_final.resize((largura_max, nova_altura), Image.Resampling.LANCZOS)

            destino_webp.parent.mkdir(parents=True, exist_ok=True)
            tmp = destino_webp.with_suffix(".webp.tmp")
            img_final.save(tmp, "WEBP", quality=qualidade, method=6)
            tmp.replace(destino_webp)
            return True
    except Exception:
        return False


class BasePlatformAdapter:
    plataforma: str = ""
    plataforma_key: str = ""
    login_url: str = ""

    def auditar_oferta(self, page: Any, oferta: dict[str, Any]) -> ResultadoAuditoria:
        """Verifica se o link continua ativo e captura preco atual se possivel."""
        url = oferta.get("url_produto") or oferta.get("link_afiliado")
        if not url or "exemplo" in url:
            return ResultadoAuditoria(disponivel=True, preco_atual=oferta.get("preco_atual"), motivo="Oferta inicial de exemplo")
        try:
            resp = page.goto(url, wait_until="domcontentloaded", timeout=25000)
            delay_humano(1.2, 2.5)
            if resp and resp.status in (404, 410):
                return ResultadoAuditoria(disponivel=False, motivo=f"HTTP {resp.status}")
            if resp and resp.status in (401, 403, 429, 503):
                raise PlataformaBloqueadaError(f"{self.plataforma}: bloqueio temporário/anti-bot (HTTP {resp.status})")
            bloqueio = detectar_bloqueio_ou_login(page)
            if bloqueio:
                raise PlataformaBloqueadaError(bloqueio)
            corpo = (page.inner_text("body") or "")[:3000].lower()
            for indisponivel in (
                "anúncio pausado",
                "anúncio finalizado",
                "este produto está esgotado",
                "parece que esta página não existe",
            ):
                if indisponivel in corpo:
                    return ResultadoAuditoria(disponivel=False, motivo=f"Texto '{indisponivel}' detectado")
            preco = self._extrair_preco_pagina(page)
            return ResultadoAuditoria(disponivel=True, preco_atual=preco, motivo="OK")
        except PlataformaBloqueadaError:
            raise
        except Exception as exc:
            return ResultadoAuditoria(disponivel=True, preco_atual=oferta.get("preco_atual"), motivo=f"Falha transitoria de auditoria: {exc}")

    def _extrair_preco_pagina(self, page: Any) -> float | None:
        return None

    def buscar_ofertas(self, page: Any, limite: int, ids_bloqueados: set[str]) -> list[dict[str, Any]]:
        raise NotImplementedError
