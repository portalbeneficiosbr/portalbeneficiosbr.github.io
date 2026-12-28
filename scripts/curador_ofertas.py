"""Robo local autonomo de curadoria e rotacao de ofertas afiliadas (Fase 4).

Uso:
    python scripts/curador_ofertas.py          # Executa auditoria, curadoria, render e git sync
    python scripts/curador_ofertas.py --login  # Abre Chromium visivel no perfil persistente para autenticar contas
    python scripts/curador_ofertas.py --sem-push  # Roda fluxo local sem executar git push
"""
from __future__ import annotations

import argparse
import datetime as dt
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent))

from scripts.adapters.base import (  # noqa: E402
    PlataformaBloqueadaError,
    baixar_e_otimizar_imagem,
    gerar_id_produto,
)
from scripts.adapters.mercadolivre import MercadoLivreAdapter  # noqa: E402
from scripts.adapters.shopee import ShopeeAdapter  # noqa: E402
from scripts.common import (  # noqa: E402
    BASE_DIR,
    DATA_DIR,
    DOCS_DIR,
    LOGS_DIR,
    agora_brasilia,
    carregar_json,
    espelhar_para_drive,
    formatar_brl,
    ler_ofertas_manuais_drive,
    normalizar_plataforma,
    preparar_ofertas_para_vitrine,
    salvar_json_atomico,
)

BROWSER_PROFILE_DIR = BASE_DIR / "browser_profile"
PASTA_IMG_OFERTAS = DOCS_DIR / "assets" / "ofertas"

MIN_ATIVAS = 4
MAX_ATIVAS = 6
DIAS_MAX_NO_AR = 3
DIAS_BLOQUEIO_REPETICAO = 15
LIMITE_AUMENTO_PRECO = 1.20


def detectar_chrome_exe() -> str | None:
    candidatos = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ]
    for c in candidatos:
        if c.exists():
            return str(c)
    return None


def abrir_modo_login() -> None:
    """Abre o Google Chrome real (ou Chromium) usando ./browser_profile para login seguro."""
    BROWSER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    adapters = [MercadoLivreAdapter(), ShopeeAdapter()]
    urls = [a.login_url for a in adapters]

    chrome_exe = detectar_chrome_exe()
    if chrome_exe:
        print("[LOGIN] Abrindo Google Chrome oficial com perfil persistente em:", BROWSER_PROFILE_DIR)
        print("[LOGIN] Faça login/cadastro no Mercado Livre e na Shopee e feche o Chrome quando concluir.")
        cmd = [
            chrome_exe,
            f"--user-data-dir={BROWSER_PROFILE_DIR}",
            "--no-first-run",
            "--no-default-browser-check",
            *urls,
        ]
        proc = subprocess.Popen(cmd)
        proc.wait()
        print("[OK] Sessões salvas em browser_profile/.")
        return

    print("[LOGIN] Abrindo Chromium com perfil persistente em:", BROWSER_PROFILE_DIR)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(BROWSER_PROFILE_DIR),
            headless=False,
            viewport={"width": 1366, "height": 768},
            locale="pt-BR",
            timezone_id="America/Sao_Paulo",
        )
        for idx, url in enumerate(urls):
            page = ctx.pages[0] if idx == 0 and ctx.pages else ctx.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
            except Exception as exc:
                print(f"[AVISO] Não foi possível abrir {url}: {exc}")
        print("[LOGIN] Navegador aberto! Conclua os logins/cadastros e feche a janela ao terminar.")
        try:
            while len(ctx.pages) > 0:
                ctx.pages[0].wait_for_timeout(1000)
        except Exception:
            pass
        try:
            ctx.close()
        except Exception:
            pass
    print("[OK] Sessões salvas em browser_profile/.")


def obter_ids_bloqueados(historico: list[dict[str, Any]], agora: dt.datetime) -> set[str]:
    bloqueados: set[str] = set()
    limite = agora - dt.timedelta(days=DIAS_BLOQUEIO_REPETICAO)
    for item in historico:
        oid = item.get("id")
        data_str = item.get("desativado_em")
        if not oid or not data_str:
            continue
        try:
            dt_des = dt.datetime.fromisoformat(data_str)
            if dt_des.tzinfo is None:
                dt_des = agora.tzinfo.localize(dt_des) if agora.tzinfo else dt_des
            if dt_des >= limite:
                bloqueados.add(oid)
        except ValueError:
            continue
    return bloqueados


def limpar_imagens_orfas(ofertas: list[dict[str, Any]]) -> int:
    ids_ativos = {o.get("id") for o in ofertas if o.get("ativo", False) and o.get("id")}
    removidas = 0
    if not PASTA_IMG_OFERTAS.exists():
        return 0
    for arq in PASTA_IMG_OFERTAS.glob("*.webp"):
        if arq.stem not in ids_ativos:
            arq.unlink(missing_ok=True)
            removidas += 1
    return removidas


def incorporar_ofertas_manuais(
    ofertas_existentes: list[dict[str, Any]],
    ids_bloqueados: set[str],
    agora: dt.datetime,
    avisos: list[str],
) -> list[dict[str, Any]]:
    manuais = ler_ofertas_manuais_drive()
    if not manuais:
        return ofertas_existentes

    ids_atuais = {o.get("id") for o in ofertas_existentes}
    adicionadas = 0
    for idx, item in enumerate(manuais):
        link = (item.get("link_afiliado") or "").strip()
        titulo = (item.get("titulo") or "").strip()
        if not link or not titulo:
            continue
        plat = normalizar_plataforma(item.get("plataforma", "Mercado Livre"))
        oid = item.get("id") or gerar_id_produto("manual", link)
        if oid in ids_atuais or oid in ids_bloqueados:
            continue

        preco_atual = float(item.get("preco_atual") or 0)
        preco_orig = float(item.get("preco_original") or preco_atual)
        desconto = int(item.get("desconto_pct") or (round((1 - preco_atual / preco_orig) * 100) if preco_orig > preco_atual > 0 else 0))

        img_url = (item.get("imagem_url") or "").strip()
        if img_url:
            baixar_e_otimizar_imagem(img_url, PASTA_IMG_OFERTAS / f"{oid}.webp")

        ofertas_existentes.insert(
            0,
            {
                "id": oid,
                "plataforma": plat,
                "titulo": titulo[:95],
                "preco_original": round(preco_orig, 2),
                "preco_atual": round(preco_atual, 2),
                "desconto_pct": desconto,
                "avaliacao": float(item.get("avaliacao") or 4.8),
                "badge": item.get("badge") or "Seleção Especial",
                "url_produto": item.get("url_produto") or link,
                "link_afiliado": link,
                "ativo": True,
                "prioridade": int(item.get("prioridade") or (1 + idx)),
                "origem": "manual_drive",
                "adicionado_em": agora.isoformat(),
                "verificado_em": agora.isoformat(),
                "categoria": item.get("categoria") or "Economia em Casa",
            },
        )
        ids_atuais.add(oid)
        adicionadas += 1

    if adicionadas:
        avisos.append(f"Incorporadas {adicionadas} oferta(s) prioritária(s) de ofertas_manuais.json.")
    return ofertas_existentes


def exportar_pauta_redes(ofertas_ativas: list[dict[str, Any]], agora: dt.datetime) -> None:
    itens_pauta = []
    for o in ofertas_ativas:
        itens_pauta.append(
            {
                "id": o["id"],
                "plataforma": o["plataforma"],
                "produto": o["titulo"],
                "preco_atual": o["preco_atual_fmt"],
                "preco_original": o["preco_original_fmt"],
                "desconto_pct": o["desconto_pct"],
                "link_afiliado": o["link_afiliado"],
                "imagem_local": f"docs/assets/ofertas/{o['id']}.webp",
                "gancho_video": (
                    f"Olha esse achadinho da {o['plataforma']} com {o['desconto_pct']}% de desconto "
                    f"para economizar em casa por {o['preco_atual_fmt']}!"
                ),
                "legenda_sugerida": (
                    f"{o['titulo']} por apenas {o['preco_atual_fmt']} ({o['desconto_pct']}% OFF na {o['plataforma']}). "
                    "Link na bio / comentários! #achadinhos #economiadomestica #casa #ofertas"
                ),
            }
        )

    payload = {
        "gerado_em": agora.strftime("%d/%m/%Y às %H:%M (Brasília)"),
        "total_ofertas": len(itens_pauta),
        "pauta": itens_pauta,
    }
    destino = DATA_DIR / "pauta_redes.json"
    salvar_json_atomico(destino, payload)
    espelhar_para_drive(destino)


def registrar_status(linhas: list[str], agora: dt.datetime) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    status_path = LOGS_DIR / "status_ultimo_run.txt"
    cabecalho = f"=== Curador de Ofertas — {agora.strftime('%d/%m/%Y %H:%M:%S (Brasília)')} ==="
    conteudo = "\n".join([cabecalho, *linhas]) + "\n"
    status_path.write_text(conteudo, encoding="utf-8")
    espelhar_para_drive(status_path, nome_destino="status_ultimo_run.txt")
    print(conteudo)


def detectar_git_exe() -> str | None:
    encontrado = shutil.which("git")
    if encontrado:
        return encontrado
    for candidato in (
        Path(r"C:\Program Files\Git\cmd\git.exe"),
        Path(r"C:\Program Files (x86)\Git\cmd\git.exe"),
    ):
        if candidato.exists():
            return str(candidato)
    return None


def executar_git_sync(avisos: list[str], sem_push: bool = False) -> None:
    if not (BASE_DIR / ".git").exists():
        avisos.append("Git: repositório .git ainda não inicializado — pulando sync automático.")
        return

    git_exe = detectar_git_exe()
    if not git_exe:
        avisos.append("Git: executável git não encontrado no sistema — pulando sync automático.")
        return

    def run_git(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [git_exe, *args],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    remote_check = run_git(["remote"])
    tem_remote = bool(remote_check.stdout.strip())

    if tem_remote:
        pull = run_git(["pull", "--rebase", "--autostash"])
        if pull.returncode != 0:
            avisos.append(f"Git pull --rebase aviso: {pull.stderr.strip()}")

    run_git(["add", "data/", "docs/"])
    diff_check = run_git(["diff", "--cached", "--quiet"])
    if diff_check.returncode == 0:
        avisos.append("Git: nenhuma alteração em data/ ou docs/ para commitar.")
        return

    commit = run_git(["commit", "-m", "chore: rotacao automatica de ofertas"])
    if commit.returncode != 0:
        avisos.append(f"Git commit falhou: {commit.stderr.strip()}")
        return

    if sem_push or not tem_remote:
        avisos.append("Git: commit criado localmente (sem remote configurado ou --sem-push).")
        return

    push = run_git(["push"])
    if push.returncode == 0:
        avisos.append("Git: push publicado com sucesso no GitHub.")
    else:
        avisos.append(f"Git push falhou: {push.stderr.strip()}")


def executar_curadoria(sem_push: bool = False) -> None:
    agora = agora_brasilia()
    avisos: list[str] = []

    ofertas_path = DATA_DIR / "ofertas.json"
    historico_path = DATA_DIR / "historico_ofertas.json"

    ofertas: list[dict[str, Any]] = carregar_json(ofertas_path, [])
    historico: list[dict[str, Any]] = carregar_json(historico_path, [])
    ids_bloqueados = obter_ids_bloqueados(historico, agora)

    # Prioriza ofertas manuais do Google Drive se existirem
    ofertas = incorporar_ofertas_manuais(ofertas, ids_bloqueados, agora, avisos)

    adapters_mapa = {
        "Mercado Livre": MercadoLivreAdapter(),
        "Shopee": ShopeeAdapter(),
    }

    BROWSER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    chrome_disponivel = detectar_chrome_exe() is not None
    with sync_playwright() as p:
        launch_kwargs: dict[str, Any] = {
            "user_data_dir": str(BROWSER_PROFILE_DIR),
            "headless": True,
            "viewport": {"width": 1366, "height": 768},
            "locale": "pt-BR",
            "timezone_id": "America/Sao_Paulo",
        }
        if chrome_disponivel:
            launch_kwargs["channel"] = "chrome"
        ctx = p.chromium.launch_persistent_context(**launch_kwargs)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()

        # 1. Auditoria e rotacao das ofertas ativas
        for oferta in ofertas:
            if not oferta.get("ativo", False):
                continue
            oid = oferta.get("id", "")
            motivo_desativar = ""

            # Verifica idade > 3 dias (exceto exemplos iniciais quando ainda nao ha ofertas reais)
            adicionado_str = oferta.get("adicionado_em")
            if adicionado_str and oferta.get("origem") != "exemplo_inicial":
                try:
                    dt_add = dt.datetime.fromisoformat(adicionado_str)
                    if dt_add.tzinfo is None:
                        dt_add = agora.tzinfo.localize(dt_add)
                    if (agora - dt_add).days >= DIAS_MAX_NO_AR:
                        motivo_desativar = f"No ar há mais de {DIAS_MAX_NO_AR} dias (rotação)"
                except ValueError:
                    pass

            if not motivo_desativar and oferta.get("origem") != "exemplo_inicial":
                plat = normalizar_plataforma(oferta.get("plataforma", ""))
                adapter = adapters_mapa.get(plat)
                if not adapter:
                    motivo_desativar = f"Plataforma '{plat}' desativada"
                else:
                    try:
                        res = adapter.auditar_oferta(page, oferta)
                        if not res.disponivel:
                            motivo_desativar = f"Link indisponível ({res.motivo})"
                        elif res.preco_atual and oferta.get("preco_atual"):
                            if res.preco_atual > float(oferta["preco_atual"]) * LIMITE_AUMENTO_PRECO:
                                motivo_desativar = (
                                    f"Preço subiu >20% ({formatar_brl(oferta['preco_atual'])} -> {formatar_brl(res.preco_atual)})"
                                )
                            else:
                                oferta["preco_atual"] = round(res.preco_atual, 2)
                                oferta["verificado_em"] = agora.isoformat()
                    except PlataformaBloqueadaError as exc:
                        avisos.append(f"[AVISO AUDITORIA] {exc}")

            if motivo_desativar:
                oferta["ativo"] = False
                oferta["desativado_em"] = agora.isoformat()
                oferta["motivo_desativacao"] = motivo_desativar
                historico.append(
                    {
                        "id": oid,
                        "plataforma": oferta.get("plataforma"),
                        "titulo": oferta.get("titulo"),
                        "desativado_em": agora.isoformat(),
                        "motivo": motivo_desativar,
                    }
                )
                ids_bloqueados.add(oid)
                avisos.append(f"Desativada '{oferta.get('titulo', oid)}': {motivo_desativar}")

        # 2. Curadoria autonoma para manter 4 a 6 ofertas equilibradas entre as 3 plataformas
        ativas = [o for o in ofertas if o.get("ativo", False)]
        faltam = max(0, MAX_ATIVAS - len(ativas))

        if faltam > 0:
            contagem_plat = {k: 0 for k in adapters_mapa}
            for o in ativas:
                p_norm = normalizar_plataforma(o.get("plataforma", ""))
                if p_norm in contagem_plat:
                    contagem_plat[p_norm] += 1

            # Ordena plataformas com menos ofertas ativas primeiro
            ordem_busca = sorted(adapters_mapa.keys(), key=lambda k: contagem_plat[k])
            for plat_nome in ordem_busca:
                if len([o for o in ofertas if o.get("ativo", False)]) >= MAX_ATIVAS:
                    break
                adapter = adapters_mapa[plat_nome]
                cota_plat = max(1, min(2, MAX_ATIVAS - len([o for o in ofertas if o.get("ativo", False)])))
                try:
                    novas = adapter.buscar_ofertas(page, limite=cota_plat, ids_bloqueados=ids_bloqueados)
                    adicionadas_plat = 0
                    for nova in novas:
                        destino_img = PASTA_IMG_OFERTAS / f"{nova['id']}.webp"
                        img_ok = baixar_e_otimizar_imagem(nova.get("imagem_url", ""), destino_img)
                        if not img_ok:
                            avisos.append(f"Imagem ignorada para {nova['id']} (sem foto oficial válida).")
                            continue
                        nova.pop("imagem_url", None)
                        nova["ativo"] = True
                        nova["prioridade"] = 10 + adicionadas_plat
                        nova["origem"] = "curador_playwright"
                        nova["adicionado_em"] = agora.isoformat()
                        nova["verificado_em"] = agora.isoformat()
                        ofertas.append(nova)
                        ids_bloqueados.add(nova["id"])
                        adicionadas_plat += 1
                    avisos.append(f"{plat_nome}: {adicionadas_plat} nova(s) oferta(s) adicionada(s).")
                except PlataformaBloqueadaError as exc:
                    avisos.append(f"[RESILIÊNCIA] {exc}")
                except Exception as exc:
                    avisos.append(f"[ERRO] {plat_nome}: {exc}")

        ctx.close()

    # Limita historico recente e protege vitrine para nunca ficar zerada por bloqueio transitorio
    if not any(o.get("ativo", False) for o in ofertas) and ofertas:
        avisos.append("[PROTEÇÃO] Nenhuma nova oferta obtida nesta execução; preservando ofertas anteriores para não zerar a vitrine.")
        for o in ofertas[:MAX_ATIVAS]:
            o["ativo"] = True
            o.pop("desativado_em", None)
            o.pop("motivo_desativacao", None)

    removidas = limpar_imagens_orfas(ofertas)
    if removidas:
        avisos.append(f"Removidas {removidas} imagem(ns) .webp antiga(s) fora de uso.")

    salvar_json_atomico(ofertas_path, ofertas)
    salvar_json_atomico(historico_path, historico[-200:])
    espelhar_para_drive(ofertas_path)

    ofertas_vitrine = preparar_ofertas_para_vitrine(ofertas)
    exportar_pauta_redes(ofertas_vitrine, agora)
    avisos.append(f"Total de ofertas ativas na vitrine: {len(ofertas_vitrine)} (meta: {MIN_ATIVAS} a {MAX_ATIVAS}).")

    # 3. Re-renderiza o site estatico rapidamente
    render_cmd = [sys.executable, str(SCRIPT_DIR / "atualizar_site.py"), "--apenas-render"]
    res_render = subprocess.run(render_cmd, cwd=str(BASE_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res_render.returncode == 0:
        avisos.append("Render HTML/sitemap concluído com sucesso.")
    else:
        avisos.append(f"Falha no render: {res_render.stderr.strip()}")

    # 4. Git sync seguro
    executar_git_sync(avisos, sem_push=sem_push)

    # 5. Grava status_ultimo_run.txt local e no Google Drive
    registrar_status(avisos, agora)


def main() -> None:
    parser = argparse.ArgumentParser(description="Curador autonomo de ofertas afiliadas (Mercado Livre e Shopee).")
    parser.add_argument("--login", action="store_true", help="Abre navegador visivel para login inicial nas contas.")
    parser.add_argument("--sem-push", action="store_true", help="Nao executa git push ao final.")
    args = parser.parse_args()

    if args.login:
        abrir_modo_login()
    else:
        executar_curadoria(sem_push=args.sem_push)


if __name__ == "__main__":
    main()
