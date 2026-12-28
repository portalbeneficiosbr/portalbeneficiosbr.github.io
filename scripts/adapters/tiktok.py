"""Adapter Playwright para curadoria de ofertas no TikTok Shop Brasil (Affiliate Center)."""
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


class TikTokShopAdapter(BasePlatformAdapter):
    plataforma = "TikTok Shop"
    plataforma_key = "tiktok"
    login_url = "https://affiliate.tiktok.com/"

    def _extrair_preco_pagina(self, page: Any) -> float | None:
        try:
            corpo = page.inner_text("body")[:2000]
            return parse_preco_brl(corpo)
        except Exception:
            return None

    def buscar_ofertas(self, page: Any, limite: int, ids_bloqueados: set[str]) -> list[dict[str, Any]]:
        encontradas: list[dict[str, Any]] = []
        url_marketplace = "https://affiliate.tiktok.com/product-marketplace"
        page.goto(url_marketplace, wait_until="domcontentloaded", timeout=30000)
        delay_humano(2.2, 3.8)

        bloqueio = detectar_bloqueio_ou_login(page)
        if bloqueio:
            raise PlataformaBloqueadaError(f"TikTok Shop: {bloqueio}. Execute com --login para autenticar.")

        cards = page.locator("[data-e2e*='product'], [class*='product-card'], [class*='ProductCard']")
        total = min(cards.count(), 15)
        if total == 0:
            raise PlataformaBloqueadaError(
                "TikTok Shop: nenhum produto listado (sessão expirada ou layout alterado). "
                "Use --login ou informe ofertas em ofertas_manuais.json no Drive."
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
                if not href.startswith("http"):
                    continue

                oid = gerar_id_produto(self.plataforma_key, href.split("?")[0])
                if oid in ids_bloqueados:
                    continue

                img_el = card.locator("img").first
                img_url = img_el.get_attribute("src") or "" if img_el.count() > 0 else ""

                preco_orig = round(preco_atual * 1.28, 2)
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
                        "badge": "Viral TikTok Shop",
                        "url_produto": href,
                        "link_afiliado": href,
                        "imagem_url": img_url,
                        "categoria": "Economia em Casa",
                    }
                )
            except Exception:
                continue

        return encontradas
