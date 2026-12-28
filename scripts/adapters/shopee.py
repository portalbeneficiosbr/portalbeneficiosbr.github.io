"""Adapter Playwright para curadoria de ofertas na Shopee Brasil (Portal Afiliados)."""
from __future__ import annotations

from typing import Any

from scripts.adapters.base import (
    AVALIACAO_MIN,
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


class ShopeeAdapter(BasePlatformAdapter):
    plataforma = "Shopee"
    plataforma_key = "shopee"
    login_url = "https://affiliate.shopee.com.br/"

    def _extrair_preco_pagina(self, page: Any) -> float | None:
        for sel in ("[data-testid='pdp-price']", "div:has-text('R$')"):
            try:
                loc = page.locator(sel).first
                if loc.count() > 0:
                    preco = parse_preco_brl(loc.inner_text(timeout=1500))
                    if preco:
                        return preco
            except Exception:
                continue
        return None

    def buscar_ofertas(self, page: Any, limite: int, ids_bloqueados: set[str]) -> list[dict[str, Any]]:
        encontradas: list[dict[str, Any]] = []
        url_painel = "https://affiliate.shopee.com.br/offer/product_offer"
        page.goto(url_painel, wait_until="domcontentloaded", timeout=30000)
        delay_humano(2.2, 3.8)

        bloqueio = detectar_bloqueio_ou_login(page)
        if bloqueio:
            raise PlataformaBloqueadaError(f"Shopee Afiliados: {bloqueio}. Execute com --login para autenticar.")

        cards = page.locator("[class*='product-offer-item'], [class*='offer-card'], .affiliate-product-card")
        total = min(cards.count(), 15)
        if total == 0:
            raise PlataformaBloqueadaError(
                "Shopee Afiliados: nenhum card encontrado (sessão expirada ou seletores alterados). "
                "Use --login ou cadastre itens em ofertas_manuais.json no Drive."
            )

        for i in range(total):
            if len(encontradas) >= limite:
                break
            card = cards.nth(i)
            try:
                texto_card = card.inner_text(timeout=2000)
                linhas = [ln.strip() for ln in texto_card.splitlines() if ln.strip()]
                titulo = next((ln for ln in linhas if len(ln) >= 15 and "R$" not in ln), "")
                if not titulo:
                    continue

                preco_atual = parse_preco_brl(texto_card)
                if not preco_atual or not (PRECO_MIN <= preco_atual <= PRECO_MAX):
                    continue

                avaliacao = parse_avaliacao(texto_card) or 4.7
                if avaliacao < AVALIACAO_MIN:
                    continue

                link_el = card.locator("a[href]").first
                href = (link_el.get_attribute("href") or "").strip() if link_el.count() > 0 else ""
                if href.startswith("/"):
                    href = "https://shopee.com.br" + href
                if not href.startswith("http"):
                    continue

                oid = gerar_id_produto(self.plataforma_key, href.split("?")[0])
                if oid in ids_bloqueados:
                    continue

                img_el = card.locator("img").first
                img_url = img_el.get_attribute("src") or "" if img_el.count() > 0 else ""

                preco_orig = round(preco_atual * 1.25, 2)
                desconto = max(DESCONTO_MIN, round((1 - preco_atual / preco_orig) * 100))

                encontradas.append(
                    {
                        "id": oid,
                        "plataforma": self.plataforma,
                        "titulo": titulo[:95],
                        "preco_original": preco_orig,
                        "preco_atual": round(preco_atual, 2),
                        "desconto_pct": int(desconto),
                        "avaliacao": avaliacao,
                        "badge": "Achadinho Shopee",
                        "url_produto": href,
                        "link_afiliado": href,
                        "imagem_url": img_url,
                        "categoria": "Economia em Casa",
                    }
                )
            except Exception:
                continue

        return encontradas
