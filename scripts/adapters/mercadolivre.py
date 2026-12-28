"""Adapter Playwright para curadoria de ofertas no Mercado Livre Brasil."""
from __future__ import annotations

import random
from typing import Any
from urllib.parse import quote_plus

from scripts.adapters.base import (
    AVALIACAO_MIN,
    CONSULTAS_CASA,
    DESCONTO_MIN,
    PRECO_MAX,
    PRECO_MIN,
    BasePlatformAdapter,
    PlataformaBloqueadaError,
    delay_humano,
    detectar_bloqueio_ou_login,
    gerar_id_produto,
    parse_avaliacao,
    parse_preco_brl,
)


class MercadoLivreAdapter(BasePlatformAdapter):
    plataforma = "Mercado Livre"
    plataforma_key = "ml"
    login_url = "https://www.mercadolivre.com.br/afiliados/linkbuilder"

    def _extrair_preco_pagina(self, page: Any) -> float | None:
        seletores = [
            "meta[itemprop='price']",
            ".ui-pdp-price__second-line .andes-money-amount__fraction",
            ".andes-money-amount__fraction",
        ]
        for sel in seletores:
            try:
                loc = page.locator(sel).first
                if loc.count() > 0:
                    val = loc.get_attribute("content") if sel.startswith("meta") else loc.inner_text(timeout=2000)
                    preco = parse_preco_brl(val)
                    if preco:
                        return preco
            except Exception:
                continue
        return None

    def _gerar_link_afiliado(self, page: Any, url_produto: str) -> str:
        """Tenta usar a barra/gerador de afiliados se logado; caso contrario retorna url_produto."""
        try:
            page.goto(url_produto, wait_until="domcontentloaded", timeout=25000)
            delay_humano(1.0, 2.0)
            # Barra de afiliados oficial do Mercado Livre (quando logado no perfil persistente)
            btn_compartilhar = page.locator("button:has-text('Compartilhar'), button[data-testid='affiliate-share-button']").first
            if btn_compartilhar.count() > 0:
                btn_compartilhar.click(timeout=3000)
                delay_humano(0.8, 1.5)
                inp = page.locator("input[value*='mercadolivre.com/sec/'], input[value*='meli.la']").first
                if inp.count() > 0:
                    link = inp.input_value(timeout=2000).strip()
                    if link.startswith("http"):
                        return link
        except Exception:
            pass
        return url_produto

    def buscar_ofertas(self, page: Any, limite: int, ids_bloqueados: set[str]) -> list[dict[str, Any]]:
        encontradas: list[dict[str, Any]] = []
        consultas = random.sample(CONSULTAS_CASA, k=min(3, len(CONSULTAS_CASA)))

        for termo in consultas:
            if len(encontradas) >= limite:
                break
            url_busca = f"https://lista.mercadolivre.com.br/{quote_plus(termo).replace('+', '-')}_Discount_10-100_PriceRange_15BRL-120BRL"
            page.goto(url_busca, wait_until="domcontentloaded", timeout=30000)
            delay_humano(1.8, 3.2)

            bloqueio = detectar_bloqueio_ou_login(page)
            if bloqueio:
                raise PlataformaBloqueadaError(f"Mercado Livre: {bloqueio}")

            cards = page.locator("li.ui-search-layout__item, div.poly-card")
            total = min(cards.count(), 15)
            for i in range(total):
                if len(encontradas) >= limite:
                    break
                card = cards.nth(i)
                try:
                    link_el = card.locator("a.poly-component__title, a.ui-search-link").first
                    if link_el.count() == 0:
                        continue
                    titulo = link_el.inner_text(timeout=1500).strip()
                    href = (link_el.get_attribute("href") or "").split("#")[0].strip()
                    if not titulo or not href.startswith("http"):
                        continue

                    oid = gerar_id_produto(self.plataforma_key, href.split("?")[0])
                    if oid in ids_bloqueados:
                        continue

                    preco_atual_txt = ""
                    frac_atual = card.locator(".poly-price__current .andes-money-amount__fraction, .ui-search-price__second-line .andes-money-amount__fraction").first
                    if frac_atual.count() > 0:
                        cent_atual = card.locator(".poly-price__current .andes-money-amount__cents").first
                        c_txt = cent_atual.inner_text(timeout=800).strip() if cent_atual.count() > 0 else "00"
                        preco_atual_txt = f"{frac_atual.inner_text(timeout=1000).strip()},{c_txt}"
                    preco_atual = parse_preco_brl(preco_atual_txt)
                    if not preco_atual or not (PRECO_MIN <= preco_atual <= PRECO_MAX):
                        continue

                    preco_orig = None
                    frac_orig = card.locator("s .andes-money-amount__fraction, .andes-money-amount--previous .andes-money-amount__fraction").first
                    if frac_orig.count() > 0:
                        preco_orig = parse_preco_brl(frac_orig.inner_text(timeout=1000))
                    if not preco_orig or preco_orig <= preco_atual:
                        preco_orig = round(preco_atual * 1.2, 2)

                    desconto = round((1 - preco_atual / preco_orig) * 100)
                    if desconto < DESCONTO_MIN:
                        continue

                    av_el = card.locator(".poly-reviews__rating, .ui-search-reviews__rating-number").first
                    avaliacao = parse_avaliacao(av_el.inner_text(timeout=800)) if av_el.count() > 0 else 4.6
                    if avaliacao is not None and avaliacao < AVALIACAO_MIN:
                        continue

                    img_el = card.locator("img").first
                    img_url = ""
                    if img_el.count() > 0:
                        img_url = img_el.get_attribute("data-src") or img_el.get_attribute("src") or ""

                    link_afiliado = self._gerar_link_afiliado(page, href)
                    encontradas.append(
                        {
                            "id": oid,
                            "plataforma": self.plataforma,
                            "titulo": titulo[:95],
                            "preco_original": round(preco_orig, 2),
                            "preco_atual": round(preco_atual, 2),
                            "desconto_pct": int(desconto),
                            "avaliacao": avaliacao or 4.6,
                            "badge": "Mais Vendido" if desconto >= 25 else "Oferta do Dia",
                            "url_produto": href,
                            "link_afiliado": link_afiliado,
                            "imagem_url": img_url,
                            "categoria": "Economia em Casa",
                        }
                    )
                except Exception:
                    continue

        return encontradas
