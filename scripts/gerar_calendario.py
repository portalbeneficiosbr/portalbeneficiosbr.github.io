"""Gera data/calendario.json com o calendario do Bolsa Familia 2026/2027.

Regra oficial da Caixa Economica Federal:
- Meses de janeiro a novembro: ultimos 10 dias uteis bancarios do mes (NIS 1 a 9, depois 0).
- Dezembro: antecipado para encerrar antes do Natal (10 dias uteis encerrando ate 23/12).
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

MESES_PT = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro",
}

DIAS_SEMANA_PT = {
    0: "segunda-feira",
    1: "terça-feira",
    2: "quarta-feira",
    3: "quinta-feira",
    4: "sexta-feira",
    5: "sábado",
    6: "domingo",
}

# Feriados bancarios nacionais no Brasil (FEBRABAN) para 2026 e 2027
FERIADOS_BANCARIOS: set[dt.date] = {
    # 2026
    dt.date(2026, 1, 1),   # Confraternizacao Universal
    dt.date(2026, 2, 16),  # Carnaval (segunda)
    dt.date(2026, 2, 17),  # Carnaval (terca)
    dt.date(2026, 4, 3),   # Sexta-feira Santa
    dt.date(2026, 4, 21),  # Tiradentes
    dt.date(2026, 5, 1),   # Dia do Trabalho
    dt.date(2026, 6, 4),   # Corpus Christi
    dt.date(2026, 9, 7),   # Independencia do Brasil
    dt.date(2026, 10, 12), # Nossa Senhora Aparecida
    dt.date(2026, 11, 2),  # Finados
    dt.date(2026, 11, 15), # Proclamacao da Republica
    dt.date(2026, 11, 20), # Dia Nacional de Zumbi e da Consciencia Negra
    dt.date(2026, 12, 25), # Natal
    # 2027
    dt.date(2027, 1, 1),   # Confraternizacao Universal
    dt.date(2027, 2, 8),   # Carnaval (segunda)
    dt.date(2027, 2, 9),   # Carnaval (terca)
    dt.date(2027, 3, 26),  # Sexta-feira Santa
    dt.date(2027, 4, 21),  # Tiradentes
    dt.date(2027, 5, 1),   # Dia do Trabalho
    dt.date(2027, 5, 27),  # Corpus Christi
    dt.date(2027, 9, 7),   # Independencia do Brasil
    dt.date(2027, 10, 12), # Nossa Senhora Aparecida
    dt.date(2027, 11, 2),  # Finados
    dt.date(2027, 11, 15), # Proclamacao da Republica
    dt.date(2027, 11, 20), # Dia Nacional de Zumbi e da Consciencia Negra
    dt.date(2027, 12, 25), # Natal
}

ORDEM_NIS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]


def eh_dia_util(data: dt.date) -> bool:
    return data.weekday() < 5 and data not in FERIADOS_BANCARIOS


def dias_uteis_do_mes(ano: int, mes: int, limite_dia: int | None = None) -> list[dt.date]:
    if mes == 12:
        ultimo_dia = 31
    else:
        ultimo_dia = (dt.date(ano, mes + 1, 1) - dt.timedelta(days=1)).day
    if limite_dia is not None:
        ultimo_dia = min(ultimo_dia, limite_dia)
    return [
        dt.date(ano, mes, dia)
        for dia in range(1, ultimo_dia + 1)
        if eh_dia_util(dt.date(ano, mes, dia))
    ]


def gerar_calendario(anos: tuple[int, ...] = (2026, 2027)) -> dict:
    meses_lista = []
    for ano in anos:
        for mes in range(1, 13):
            if mes == 12:
                # Antecipacao tradicional de dezembro: encerra ate 23/12
                uteis = dias_uteis_do_mes(ano, mes, limite_dia=23)[-10:]
                observacao = "Calendário antecipado de dezembro (encerra antes do Natal)."
            else:
                uteis = dias_uteis_do_mes(ano, mes)[-10:]
                observacao = "Últimos 10 dias úteis do mês, conforme regra oficial da Caixa."

            pagamentos = {}
            for nis, data_pg in zip(ORDEM_NIS, uteis):
                pagamentos[nis] = {
                    "data_iso": data_pg.isoformat(),
                    "data_br": data_pg.strftime("%d/%m/%Y"),
                    "dia_semana": DIAS_SEMANA_PT[data_pg.weekday()],
                }

            meses_lista.append(
                {
                    "chave": f"{ano}-{mes:02d}",
                    "ano": ano,
                    "mes": mes,
                    "nome_mes": MESES_PT[mes],
                    "rotulo": f"{MESES_PT[mes]} de {ano}",
                    "inicio_br": uteis[0].strftime("%d/%m/%Y"),
                    "fim_br": uteis[-1].strftime("%d/%m/%Y"),
                    "antecipado": mes == 12,
                    "observacao": observacao,
                    "pagamentos": pagamentos,
                }
            )

    return {
        "fonte_regra": "Regra oficial da Caixa Econômica Federal / MDS (últimos 10 dias úteis do mês e antecipação em dezembro).",
        "aviso": "As datas seguem o calendário bancário nacional (FEBRABAN). Em municípios em situação de emergência reconhecida pelo Governo Federal, o pagamento pode ser unificado no 1º dia do calendário.",
        "anos": list(anos),
        "meses": meses_lista,
    }


def salvar_atomico(caminho: Path, payload: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    conteudo = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp.write_text(conteudo, encoding="utf-8")
    # Valida JSON antes de substituir
    json.loads(tmp.read_text(encoding="utf-8"))
    tmp.replace(caminho)


if __name__ == "__main__":
    destino = DATA_DIR / "calendario.json"
    cal = gerar_calendario((2026, 2027))
    salvar_atomico(destino, cal)
    print(f"Calendario gerado com sucesso em {destino} ({len(cal['meses'])} meses).")
