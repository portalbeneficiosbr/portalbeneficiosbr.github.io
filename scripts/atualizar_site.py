"""Robo de noticias na nuvem + gerador do portal estatico (Fase 2 e Fase 3).

Uso:
    python scripts/atualizar_site.py                 # Coleta RSS + Gemini (ou fallback) + renderiza docs/
    python scripts/atualizar_site.py --apenas-render # Apenas re-renderiza docs/ usando data/ atual
"""
from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import html
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

import feedparser
import pytz
import requests
from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image, ImageDraw, ImageFont

# Garante importacao relativa a partir de scripts/ ou raiz
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent))

from scripts.common import (  # noqa: E402
    BASE_DIR,
    DATA_DIR,
    DOCS_DIR,
    PLATAFORMA_CONFIG,
    TEMPLATES_DIR,
    TZ_BRASILIA,
    agora_brasilia,
    carregar_json,
    espelhar_para_drive,
    obter_site_url,
    preparar_ofertas_para_vitrine,
    salvar_json_atomico,
    slugify,
)
from scripts.conteudo_estatico import GUIAS_EVERGREEN, PAGINAS_INSTITUCIONAIS  # noqa: E402
from scripts.gerar_calendario import gerar_calendario  # noqa: E402

SITE_NAME = "Portal Benefícios BR"
MAX_HISTORICO_NOTICIAS = 30
MAX_NOVAS_POR_EXECUCAO = 8
HORAS_JANELA_RSS = 48

TERMOS_RELEVANCIA = [
    ("Bolsa Família", ["bolsa família", "bolsa familia", "auxílio brasil", "benefício único"]),
    ("CadÚnico", ["cadúnico", "cadunico", "cadastro único", "cadastro unico", "cras"]),
    ("Pé-de-Meia", ["pé-de-meia", "pe-de-meia", "pe de meia", "pé de meia"]),
    ("BPC/LOAS", ["bpc", "loas", "benefício de prestação continuada", "benefícios assistenciais", "beneficio assistencial"]),
    ("Auxílio Gás", ["auxílio gás", "auxilio gas", "vale-gás", "vale gas", "gás do povo", "gas do povo"]),
    ("Tarifa Social", ["tarifa social", "desconto na conta de luz", "energia elétrica baixa renda"]),
    ("PIS/PASEP", ["pis/pasep", "pis pasep", "abono salarial"]),
    ("FGTS", ["fgts", "saque-aniversário", "saque aniversario"]),
    ("INSS", ["inss", "aposentadoria", "meu inss", "salário mínimo", "salario minimo", "seguro-desemprego", "previdência social"]),
]

GOOGLE_NEWS_QUERIES = [
    "Bolsa Família",
    "CadÚnico",
    "Pé-de-Meia",
    "BPC LOAS",
    "Auxílio Gás",
    "PIS PASEP FGTS",
    "INSS Tarifa Social",
]

AGENCIA_BRASIL_FEEDS = [
    "https://agenciabrasil.ebc.com.br/rss/economia/feed.xml",
    "https://agenciabrasil.ebc.com.br/rss/geral/feed.xml",
    "https://agenciabrasil.ebc.com.br/rss/direitos-humanos/feed.xml",
]

HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PortalBeneficiosBR/1.0; +https://github.com)"
}


def classificar_categoria(texto: str) -> str | None:
    low = texto.lower()
    for categoria, palavras in TERMOS_RELEVANCIA:
        if any(p in low for p in palavras):
            return categoria
    return None


def limpar_html(texto: str) -> str:
    if not texto:
        return ""
    soup = BeautifulSoup(html.unescape(texto), "html.parser")
    limpo = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return limpo.strip()


def parse_data_rss(entry: Any) -> dt.datetime:
    for campo in ("published_parsed", "updated_parsed"):
        parsed = getattr(entry, campo, None)
        if parsed:
            try:
                utc_dt = dt.datetime(*parsed[:6], tzinfo=pytz.UTC)
                return utc_dt.astimezone(TZ_BRASILIA)
            except Exception:
                pass
    for campo in ("published", "updated"):
        raw = entry.get(campo)
        if raw:
            try:
                parsed_dt = email.utils.parsedate_to_datetime(raw)
                if parsed_dt.tzinfo is None:
                    parsed_dt = pytz.UTC.localize(parsed_dt)
                return parsed_dt.astimezone(TZ_BRASILIA)
            except Exception:
                pass
    return agora_brasilia()


def fetch_feed_com_retry(url: str, tentativas: int = 3, timeout: int = 15) -> feedparser.FeedParserDict | None:
    for tentativa in range(1, tentativas + 1):
        try:
            resp = requests.get(url, headers=HTTP_HEADERS, timeout=timeout)
            resp.raise_for_status()
            return feedparser.parse(resp.content)
        except Exception as exc:
            if tentativa == tentativas:
                print(f"[AVISO] Falha ao coletar RSS ({url}): {exc}")
                return None
            time.sleep(1.5 * tentativa)
    return None


def normalizar_chave_titulo(titulo: str) -> str:
    sem_fonte = re.split(r"\s+-\s+[^-]+$", titulo)[0]
    return re.sub(r"[^a-z0-9]", "", slugify(sem_fonte, max_len=120))


def coletar_noticias_rss() -> list[dict[str, Any]]:
    agora = agora_brasilia()
    limite = agora - dt.timedelta(hours=HORAS_JANELA_RSS)
    candidatos: list[dict[str, Any]] = []

    fontes: list[tuple[str, str, bool]] = []
    for url in AGENCIA_BRASIL_FEEDS:
        fontes.append((url, "Agência Brasil (EBC)", True))
    for q in GOOGLE_NEWS_QUERIES:
        g_url = f"https://news.google.com/rss/search?q={quote_plus(q + ' Brasil')}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
        fontes.append((g_url, "Google News Brasil", False))

    vistos_chave: set[str] = set()
    vistos_url: set[str] = set()

    for url, origem_padrao, exige_filtro_relevancia in fontes:
        feed = fetch_feed_com_retry(url)
        if not feed or not getattr(feed, "entries", None):
            continue

        for entry in feed.entries[:20]:
            titulo_bruto = limpar_html(entry.get("title", ""))
            link = (entry.get("link") or "").strip()
            resumo_bruto = limpar_html(entry.get("summary") or entry.get("description") or "")
            if not titulo_bruto or not link:
                continue

            # Extrai nome do veiculo se vier no padrao Google News "Titulo - Veiculo"
            fonte_nome = origem_padrao
            titulo_limpo = titulo_bruto
            if origem_padrao == "Google News Brasil":
                source_obj = entry.get("source")
                if isinstance(source_obj, dict) and source_obj.get("title"):
                    fonte_nome = limpar_html(source_obj["title"])
                partes = re.rsplit if hasattr(re, "rsplit") else None  # noqa: F841
                if " - " in titulo_bruto:
                    t_esq, t_dir = titulo_bruto.rsplit(" - ", 1)
                    if len(t_esq) > 20:
                        titulo_limpo = t_esq.strip()
                        if fonte_nome == "Google News Brasil":
                            fonte_nome = t_dir.strip()

            categoria = classificar_categoria(f"{titulo_limpo} {resumo_bruto}")
            if not categoria:
                continue

            pub_dt = parse_data_rss(entry)
            if pub_dt < limite:
                continue

            chave = normalizar_chave_titulo(titulo_limpo)
            if not chave or chave in vistos_chave or link in vistos_url:
                continue
            vistos_chave.add(chave)
            vistos_url.add(link)

            # Pontuacao simples para priorizar fontes oficiais/publicas e noticias recentes
            score = 0
            if "agência brasil" in fonte_nome.lower() or "ebc" in fonte_nome.lower() or ".gov.br" in link.lower():
                score += 10
            if categoria in ("Bolsa Família", "CadÚnico", "Pé-de-Meia", "BPC/LOAS", "Auxílio Gás"):
                score += 5
            idade_horas = max(0.0, (agora - pub_dt).total_seconds() / 3600.0)
            score += max(0.0, 48.0 - idade_horas) / 12.0

            candidatos.append(
                {
                    "titulo_original": titulo_limpo,
                    "resumo_original": resumo_bruto[:600],
                    "fonte_nome": fonte_nome,
                    "fonte_url": link,
                    "categoria": categoria,
                    "data_iso": pub_dt.isoformat(),
                    "data_br": pub_dt.strftime("%d/%m/%Y às %H:%M"),
                    "chave": chave,
                    "score": score,
                }
            )

    candidatos.sort(key=lambda x: (-x["score"], x["data_iso"]), reverse=False)
    return candidatos


def extrair_json_resposta(texto: str) -> Any:
    texto = texto.strip()
    bloco = re.search(r"```(?:json)?\s*([\s\S]*?)```", texto)
    if bloco:
        texto = bloco.group(1).strip()
    return json.loads(texto)


def reescrever_com_gemini(itens: list[dict[str, Any]]) -> tuple[list[dict[str, Any]] | None, str | None]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not itens:
        return None, None

    try:
        from google import genai
        from google.genai import types
    except Exception as exc:
        print(f"[AVISO] SDK google-genai indisponivel: {exc}")
        return None, None

    payload_entrada = [
        {
            "indice": idx,
            "categoria": it["categoria"],
            "titulo_original": it["titulo_original"],
            "resumo_original": it["resumo_original"],
            "fonte_nome": it["fonte_nome"],
            "data_br": it["data_br"],
        }
        for idx, it in enumerate(itens)
    ]

    prompt = (
        "Você é editor de um portal informativo brasileiro independente sobre benefícios sociais e direitos trabalhistas.\n"
        "Reescreva cada item abaixo de forma 100% ORIGINAL, em português simples, claro e confiável para leitura no celular.\n"
        "REGRAS ESTRITAS:\n"
        "1. NUNCA invente datas, valores, porcentagens, prazos ou regras que não estejam explícitos no texto de origem.\n"
        "2. Se algum detalhe não estiver na fonte, diga para confirmar nos canais oficiais (Caixa Tem, Meu INSS, Gov.br ou CRAS).\n"
        "3. Cada notícia deve ter: titulo (objetivo, <= 95 caracteres), resumo (1 a 2 frases, <= 200 caracteres), "
        "paragrafos (lista com 3 a 4 parágrafos curtos), o_que_muda (lista com 3 a 4 bullet points práticos), "
        "quem_tem_direito (1 parágrafo objetivo).\n"
        "4. Gere também 'resumo_do_dia' (2 a 3 frases sintetizando os destaques do dia sem inventar números).\n"
        "5. Retorne EXCLUSIVAMENTE JSON válido no formato:\n"
        '{"resumo_do_dia": "...", "noticias": [{"indice": 0, "titulo": "...", "resumo": "...", "paragrafos": ["..."], "o_que_muda": ["..."], "quem_tem_direito": "..."}]}\n\n'
        f"DADOS DE ORIGEM:\n{json.dumps(payload_entrada, ensure_ascii=False)}"
    )

    client = genai.Client(api_key=api_key)
    modelos_candidatos = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]
    for modelo in modelos_candidatos:
        for tentativa in range(1, 3):
            try:
                resp = client.models.generate_content(
                    model=modelo,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.3,
                        response_mime_type="application/json",
                    ),
                )
                dados = extrair_json_resposta(resp.text or "")
                if isinstance(dados, dict) and isinstance(dados.get("noticias"), list):
                    print(f"[OK] Reescrita concluida com modelo {modelo}.")
                    return dados["noticias"], str(dados.get("resumo_do_dia") or "").strip() or None
            except Exception as exc:
                msg = str(exc)
                print(f"[AVISO] Modelo {modelo} tentativa {tentativa} falhou: {msg[:180]}")
                if "404" in msg or "NOT_FOUND" in msg:
                    break
                if tentativa < 2:
                    time.sleep(2 ** tentativa)
    return None, None


def montar_fallback_rss(item: dict[str, Any]) -> dict[str, Any]:
    """Cria estrutura limpa e segura quando GEMINI_API_KEY nao esta configurada ou falha."""
    resumo_base = item["resumo_original"]
    # Remove repeticao exata do titulo no resumo do Google News
    if resumo_base.lower().startswith(item["titulo_original"].lower()):
        resumo_base = resumo_base[len(item["titulo_original"]):].lstrip(" -:—.")
    if len(resumo_base) < 35:
        resumo_base = (
            f"Atualização publicada por {item['fonte_nome']} sobre {item['categoria']}. "
            "Confira os detalhes completos na fonte oficial e verifique sua situação pelos aplicativos governamentais."
        )

    resumo_curto = resumo_base[:195].rstrip(" ,.;") + ("..." if len(resumo_base) > 195 else "")
    paragrafos = [
        f"Uma nova atualização sobre {item['categoria']} foi divulgada por {item['fonte_nome']} em {item['data_br']}. {resumo_base}",
        "Para cidadãos que dependem de programas sociais ou direitos trabalhistas, acompanhar os comunicados oficiais evita perda de prazos, bloqueios cadastrais e desinformação.",
        "Antes de tomar qualquer providência ou fornecer dados pessoais, confirme sua situação individual diretamente nos canais oficiais correspondentes, como Caixa Tem, aplicativo Bolsa Família, Meu INSS, Carteira de Trabalho Digital ou CRAS do seu município.",
    ]
    o_que_muda = [
        f"Tema em destaque: {item['categoria']} (referência: {item['fonte_nome']}).",
        "Consulte sempre o calendário oficial e o extrato atualizado pelo aplicativo oficial do benefício.",
        "Mantenha o CPF regular e o Cadastro Único (CadÚnico) atualizado a cada 24 meses ou sempre que houver mudança na família.",
    ]
    quem_tem_direito = (
        f"Os critérios específicos ligados a {item['categoria']} seguem as normas oficiais divulgadas na matéria original de {item['fonte_nome']}. "
        "Verifique no link da fonte oficial ao final desta página se a atualização se aplica ao seu perfil."
    )
    return {
        "titulo": item["titulo_original"][:110],
        "resumo": resumo_curto,
        "paragrafos": paragrafos,
        "o_que_muda": o_que_muda,
        "quem_tem_direito": quem_tem_direito,
    }


def atualizar_base_noticias() -> dict[str, Any]:
    arquivo_noticias = DATA_DIR / "noticias.json"
    atual = carregar_json(arquivo_noticias, {"atualizado_em": "", "resumo_do_dia": "", "noticias": []})
    historico: list[dict[str, Any]] = atual.get("noticias", []) if isinstance(atual, dict) else []

    chaves_existentes = {normalizar_chave_titulo(n.get("titulo_original") or n.get("titulo", "")) for n in historico}
    urls_existentes = {n.get("fonte_url", "") for n in historico}
    slugs_existentes = {n.get("slug", "") for n in historico}

    coletadas = coletar_noticias_rss()
    novas_brutas = [
        c for c in coletadas
        if c["chave"] not in chaves_existentes and c["fonte_url"] not in urls_existentes
    ][:MAX_NOVAS_POR_EXECUCAO]

    # Se historico estiver vazio e a janela de 48h trouxe poucas, aceita o que tiver sem quebrar
    rewritten_list, resumo_ia = reescrever_com_gemini(novas_brutas)
    mapa_ia: dict[int, dict[str, Any]] = {}
    if rewritten_list:
        for item_ia in rewritten_list:
            if isinstance(item_ia, dict) and "indice" in item_ia:
                mapa_ia[int(item_ia["indice"])] = item_ia

    agora = agora_brasilia()
    novas_prontas: list[dict[str, Any]] = []
    for idx, raw in enumerate(novas_brutas):
        ia = mapa_ia.get(idx)
        if ia and ia.get("titulo") and isinstance(ia.get("paragrafos"), list) and len(ia["paragrafos"]) >= 2:
            editorial = {
                "titulo": str(ia["titulo"]).strip(),
                "resumo": str(ia.get("resumo") or "").strip(),
                "paragrafos": [str(p).strip() for p in ia["paragrafos"] if str(p).strip()][:5],
                "o_que_muda": [str(b).strip() for b in (ia.get("o_que_muda") or []) if str(b).strip()][:5],
                "quem_tem_direito": str(ia.get("quem_tem_direito") or "").strip(),
                "reescrito_ia": True,
            }
        else:
            editorial = montar_fallback_rss(raw)
            editorial["reescrito_ia"] = False

        base_slug = slugify(editorial["titulo"])
        slug = base_slug
        sufixo = 2
        while slug in slugs_existentes:
            slug = f"{base_slug}-{sufixo}"
            sufixo += 1
        slugs_existentes.add(slug)

        novas_prontas.append(
            {
                "slug": slug,
                "categoria": raw["categoria"],
                "titulo": editorial["titulo"],
                "titulo_original": raw["titulo_original"],
                "resumo": editorial["resumo"],
                "paragrafos": editorial["paragrafos"],
                "o_que_muda": editorial["o_que_muda"],
                "quem_tem_direito": editorial["quem_tem_direito"],
                "fonte_nome": raw["fonte_nome"],
                "fonte_url": raw["fonte_url"],
                "data_iso": raw["data_iso"],
                "data_br": raw["data_br"],
                "atualizado_iso": agora.isoformat(),
                "reescrito_ia": editorial["reescrito_ia"],
            }
        )

    combinadas = novas_prontas + historico
    combinadas.sort(key=lambda n: n.get("data_iso", ""), reverse=True)
    combinadas = combinadas[:MAX_HISTORICO_NOTICIAS]

    if resumo_ia:
        resumo_do_dia = resumo_ia
    elif combinadas:
        destaques = "; ".join(n["titulo"] for n in combinadas[:3])
        resumo_do_dia = (
            f"Principais destaques de hoje em benefícios sociais e direitos trabalhistas: {destaques}. "
            "Use abaixo o Calendário NIS e a Calculadora do Bolsa Família para planejar seus recebimentos."
        )
    else:
        resumo_do_dia = (
            "Acompanhe diariamente as atualizações sobre Bolsa Família, CadÚnico, Pé-de-Meia, BPC/LOAS, "
            "Auxílio Gás, Tarifa Social, PIS/PASEP, FGTS e INSS."
        )

    novo_payload = {
        "atualizado_em": agora.strftime("%d/%m/%Y às %H:%M (Brasília)"),
        "atualizado_iso": agora.isoformat(),
        "resumo_do_dia": resumo_do_dia,
        "noticias": combinadas,
    }
    salvar_json_atomico(arquivo_noticias, novo_payload)
    print(f"[OK] Base de noticias atualizada: {len(novas_prontas)} novas, {len(combinadas)} no historico.")
    return novo_payload


def garantir_imagens_ofertas(ofertas: list[dict[str, Any]]) -> None:
    """Garante imagens .webp limpas para ofertas iniciais de exemplo caso nao existam."""
    pasta_img = DOCS_DIR / "assets" / "ofertas"
    pasta_img.mkdir(parents=True, exist_ok=True)
    for oferta in ofertas:
        oid = oferta.get("id")
        if not oid:
            continue
        destino = pasta_img / f"{oid}.webp"
        if destino.exists():
            continue
        plat = oferta.get("plataforma", "Mercado Livre")
        cfg = PLATAFORMA_CONFIG.get(plat, PLATAFORMA_CONFIG["Mercado Livre"])
        img = Image.new("RGB", (400, 400), (248, 250, 252))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([(24, 24), (376, 376)], radius=24, fill=(255, 255, 255), outline=(226, 232, 240), width=4)
        draw.rounded_rectangle([(48, 48), (352, 118)], radius=14, fill=cfg["cor_bg"])
        font = ImageFont.load_default()
        draw.text((70, 76), plat.upper(), fill=cfg["cor_fg"], font=font)
        titulo = (oferta.get("titulo") or "Oferta Verificada")[:42]
        draw.text((48, 170), "ACHADINHO PARA CASA", fill=(5, 150, 105), font=font)
        draw.text((48, 200), titulo, fill=(15, 41, 66), font=font)
        preco = oferta.get("preco_atual_fmt") or ""
        if preco:
            draw.text((48, 250), f"Oferta: {preco}", fill=(4, 120, 87), font=font)
        draw.text((48, 320), "Substituida automaticamente pelo curador", fill=(100, 116, 139), font=font)
        img.save(destino, "WEBP", quality=82, method=6)


def copiar_assets_estaticos(calendario: dict[str, Any]) -> None:
    assets_dst = DOCS_DIR / "assets"
    assets_dst.mkdir(parents=True, exist_ok=True)
    static_src = TEMPLATES_DIR / "static"
    for arq in static_src.iterdir():
        if arq.is_file():
            shutil.copy2(arq, assets_dst / arq.name)

    # Copia calendario.json para docs/data/calendario.json para leitura via fetch() no GitHub Pages
    salvar_json_atomico(DOCS_DIR / "data" / "calendario.json", calendario)


def renderizar_site() -> None:
    site_url = obter_site_url()
    agora = agora_brasilia()
    atualizado_em = agora.strftime("%d/%m/%Y às %H:%M (Brasília)")
    lastmod_iso = agora.strftime("%Y-%m-%d")

    # 1. Calendario
    cal_path = DATA_DIR / "calendario.json"
    if not cal_path.exists():
        calendario = gerar_calendario((2026, 2027))
        salvar_json_atomico(cal_path, calendario)
    else:
        calendario = carregar_json(cal_path, {})

    # 2. Noticias
    base_noticias = carregar_json(DATA_DIR / "noticias.json", {"noticias": [], "resumo_do_dia": ""})
    noticias: list[dict[str, Any]] = base_noticias.get("noticias", [])[:MAX_HISTORICO_NOTICIAS]
    resumo_do_dia = base_noticias.get("resumo_do_dia") or (
        "Confira as principais novidades de hoje sobre benefícios sociais e direitos trabalhistas no Brasil."
    )
    atualizado_noticias = base_noticias.get("atualizado_em") or atualizado_em

    # 3. Ofertas ativas ordenadas e alternadas por plataforma
    ofertas_raw = carregar_json(DATA_DIR / "ofertas.json", [])
    if isinstance(ofertas_raw, dict):
        ofertas_raw = ofertas_raw.get("ofertas", [])
    ofertas_ativas = preparar_ofertas_para_vitrine(ofertas_raw)
    garantir_imagens_ofertas(ofertas_ativas)

    oferta_destaque = ofertas_ativas[0] if ofertas_ativas else None
    oferta_mobile = ofertas_ativas[0] if ofertas_ativas else None
    ofertas_sidebar = ofertas_ativas[:3]

    # 4. Prepara Jinja2 e assets
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    copiar_assets_estaticos(calendario)

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    contexto_comum = {
        "site_name": SITE_NAME,
        "site_url": site_url,
        "ano_atual": agora.year,
        "atualizado_em": atualizado_noticias,
        "oferta_mobile": oferta_mobile,
        "guias": GUIAS_EVERGREEN,
    }

    urls_sitemap: list[dict[str, str]] = []

    # 5. index.html
    categorias_disponiveis = []
    for n in noticias:
        c = n.get("categoria")
        if c and c not in categorias_disponiveis:
            categorias_disponiveis.append(c)

    ponto_corte = min(4, len(noticias))
    tmpl_index = env.get_template("index.html")
    html_index = tmpl_index.render(
        **contexto_comum,
        root_prefix="",
        page_title=f"{SITE_NAME} — Calendário Bolsa Família, Calculadora e Notícias",
        meta_description="Consulte o Calendário Bolsa Família 2026/2027 por NIS, calcule o valor estimado e acompanhe notícias diárias sobre CadÚnico, Pé-de-Meia, BPC/LOAS, FGTS e INSS.",
        canonical_url=f"{site_url}/",
        resumo_do_dia=resumo_do_dia,
        noticias=noticias,
        noticias_parte_1=noticias[:ponto_corte],
        noticias_parte_2=noticias[ponto_corte:],
        categorias_disponiveis=categorias_disponiveis,
        oferta_destaque=oferta_destaque,
        ofertas_ativas=ofertas_ativas,
        ofertas_sidebar=ofertas_sidebar,
        calendario_json=json.dumps(calendario, ensure_ascii=False),
    )
    (DOCS_DIR / "index.html").write_text(html_index, encoding="utf-8")
    urls_sitemap.append({"loc": f"{site_url}/", "lastmod": lastmod_iso, "changefreq": "daily", "priority": "1.0"})

    # 6. Paginas individuais de noticias (docs/noticias/<slug>.html)
    pasta_noticias = DOCS_DIR / "noticias"
    pasta_noticias.mkdir(parents=True, exist_ok=True)
    slugs_validos = {n["slug"] for n in noticias}
    for antigo in pasta_noticias.glob("*.html"):
        if antigo.stem not in slugs_validos:
            antigo.unlink(missing_ok=True)

    tmpl_noticia = env.get_template("noticia.html")
    for idx, noticia in enumerate(noticias):
        outras = [n for n in noticias if n["slug"] != noticia["slug"]][:5]
        # Rotaciona par de ofertas relacionadas por indice da noticia
        if len(ofertas_ativas) >= 2:
            i1 = idx % len(ofertas_ativas)
            i2 = (idx + 1) % len(ofertas_ativas)
            ofertas_rel = [ofertas_ativas[i1], ofertas_ativas[i2]]
        else:
            ofertas_rel = ofertas_ativas[:2]

        canonical = f"{site_url}/noticias/{noticia['slug']}.html"
        html_not = tmpl_noticia.render(
            **contexto_comum,
            root_prefix="../",
            og_type="article",
            page_title=f"{noticia['titulo']} | {SITE_NAME}",
            meta_description=noticia["resumo"][:160],
            canonical_url=canonical,
            noticia=noticia,
            outras_noticias=outras,
            ofertas_relacionadas=ofertas_rel,
            ofertas_sidebar=ofertas_sidebar,
        )
        (pasta_noticias / f"{noticia['slug']}.html").write_text(html_not, encoding="utf-8")
        urls_sitemap.append(
            {
                "loc": canonical,
                "lastmod": (noticia.get("data_iso") or lastmod_iso)[:10],
                "changefreq": "weekly",
                "priority": "0.8",
            }
        )

    # 7. Guias Evergreen (docs/guias/<slug>.html)
    pasta_guias = DOCS_DIR / "guias"
    pasta_guias.mkdir(parents=True, exist_ok=True)
    tmpl_guia = env.get_template("guia.html")
    for idx, guia in enumerate(GUIAS_EVERGREEN):
        ofertas_rel = ofertas_ativas[idx: idx + 2] or ofertas_ativas[:2]
        canonical = f"{site_url}/guias/{guia['slug']}.html"
        html_guia = tmpl_guia.render(
            **contexto_comum,
            root_prefix="../",
            og_type="article",
            page_title=f"{guia['titulo']} | {SITE_NAME}",
            meta_description=guia["meta_description"],
            canonical_url=canonical,
            guia=guia,
            ofertas_relacionadas=ofertas_rel,
            ofertas_sidebar=ofertas_sidebar,
        )
        (pasta_guias / f"{guia['slug']}.html").write_text(html_guia, encoding="utf-8")
        urls_sitemap.append({"loc": canonical, "lastmod": lastmod_iso, "changefreq": "monthly", "priority": "0.9"})

    # 8. Paginas institucionais
    tmpl_inst = env.get_template("institucional.html")
    for nome_arq, cfg in PAGINAS_INSTITUCIONAIS.items():
        canonical = f"{site_url}/{nome_arq}"
        html_inst = tmpl_inst.render(
            **contexto_comum,
            root_prefix="",
            page_title=f"{cfg['titulo']} | {SITE_NAME}",
            meta_description=cfg["meta_description"],
            canonical_url=canonical,
            titulo=cfg["titulo"],
            secoes=cfg["secoes"],
        )
        (DOCS_DIR / nome_arq).write_text(html_inst, encoding="utf-8")
        urls_sitemap.append({"loc": canonical, "lastmod": lastmod_iso, "changefreq": "yearly", "priority": "0.4"})

    # 9. sitemap.xml e robots.txt
    (DOCS_DIR / "sitemap.xml").write_text(
        env.get_template("sitemap.xml.j2").render(urls=urls_sitemap),
        encoding="utf-8",
    )
    (DOCS_DIR / "robots.txt").write_text(
        env.get_template("robots.txt.j2").render(site_url=site_url),
        encoding="utf-8",
    )
    # Garante .nojekyll para GitHub Pages servir arquivos estaticos sem processamento Jekyll
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")

    espelhar_para_drive(DATA_DIR / "ofertas.json")
    print(f"[OK] Site estatico gerado em {DOCS_DIR} ({len(urls_sitemap)} URLs no sitemap.xml).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Atualiza noticias e gera o site estatico em docs/.")
    parser.add_argument(
        "--apenas-render",
        action="store_true",
        help="Reconstroi HTML/sitemap rapidamente sem consultar RSS/Gemini.",
    )
    args = parser.parse_args()

    if not args.apenas_render:
        atualizar_base_noticias()
    renderizar_site()


if __name__ == "__main__":
    main()
