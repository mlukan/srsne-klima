#!/usr/bin/env python3
"""Vyhodnotenie teploty a vlhkosti zo 15-minútového CSV exportu."""

from __future__ import annotations

import argparse
import csv
import html
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Meranie:
    cas: datetime
    teplota: float
    vlhkost: float
    riadok: int


@dataclass(frozen=True)
class Trening:
    zaciatok: datetime
    koniec: datetime


def nacitaj_treningy(cesta: Path) -> list[Trening]:
    treningy: list[Trening] = []
    with cesta.open("r", encoding="utf-8-sig", newline="") as subor:
        citac = csv.reader(subor)
        hlavicka = next(citac, None)
        if hlavicka is None or [pole.strip() for pole in hlavicka[:3]] != [
            "Date", "Start", "End"
        ] or any(pole.strip() for pole in hlavicka[3:]):
            raise ValueError("CSV tréningov nemá očakávanú hlavičku Date, Start, End.")
        for cislo_riadku, riadok in enumerate(citac, start=2):
            if not any(pole.strip() for pole in riadok):
                continue
            try:
                if len(riadok) < 3 or any(pole.strip() for pole in riadok[3:]):
                    raise ValueError("nesprávny počet stĺpcov")
                datum, zaciatok, koniec = (pole.strip() for pole in riadok[:3])
                if not zaciatok and not koniec:
                    datetime.strptime(datum, "%m/%d/%y")
                    continue
                od = datetime.strptime(f"{datum} {zaciatok}", "%m/%d/%y %H:%M")
                do = datetime.strptime(f"{datum} {koniec}", "%m/%d/%y %H:%M")
                if do == od:
                    raise ValueError("začiatok a koniec tréningu sú rovnaké")
                if do < od:
                    do += timedelta(days=1)
                treningy.append(Trening(od, do))
            except ValueError as chyba:
                raise ValueError(f"CSV tréningov, riadok {cislo_riadku}: {chyba}") from chyba
    return sorted(treningy, key=lambda trening: trening.zaciatok)


def nacitaj_merania(cesta: Path) -> tuple[list[Meranie], list[str]]:
    merania: list[Meranie] = []
    upozornenia: list[str] = []

    with cesta.open("r", encoding="utf-8-sig", newline="") as subor:
        citac = csv.reader(subor)
        next(citac, None)  # Riadok s popisom frekvencie.
        hlavicka = next(citac, None)
        ocakavana = ["Date", "Time", "Temperature_Celsius", "Relative_Humidity(%)"]
        if hlavicka != ocakavana:
            raise ValueError(
                "CSV nemá očakávanú hlavičku: Date, Time, Temperature_Celsius, "
                "Relative_Humidity(%)"
            )

        for cislo_riadku, riadok in enumerate(citac, start=3):
            try:
                if len(riadok) < 4:
                    raise ValueError("chýbajú stĺpce")
                cas = datetime.strptime(
                    f"{riadok[0].lstrip(chr(65279)).strip()} {riadok[1].strip()}",
                    "%m/%d/%Y %H:%M",
                )
                teplota = float(riadok[2])
                vlhkost = float(riadok[3])
                if not math.isfinite(teplota) or not math.isfinite(vlhkost):
                    raise ValueError("nečíselná alebo nekonečná hodnota")
                if not 0 <= vlhkost <= 100:
                    raise ValueError("relatívna vlhkosť je mimo rozsahu 0–100 %")
                merania.append(Meranie(cas, teplota, vlhkost, cislo_riadku))
            except (ValueError, IndexError) as chyba:
                upozornenia.append(f"Riadok {cislo_riadku}: {chyba}")

    if not merania:
        raise ValueError("V CSV sa nenašli žiadne platné merania.")

    merania.sort(key=lambda zaznam: zaznam.cas)
    if any(a.cas == b.cas for a, b in zip(merania, merania[1:])):
        raise ValueError("CSV obsahuje duplicitnú časovú značku.")
    return merania, upozornenia


def trvanie_text(hodiny: float) -> str:
    celkom_minut = round(hodiny * 60)
    cele_hodiny, minuty = divmod(celkom_minut, 60)
    return f"{cele_hodiny} h {minuty:02d} min"


def percenta(cast: float, celok: float) -> float:
    return 100 * cast / celok if celok else 0.0


def poslednych_7_dni(merania: list[Meranie], datum_spustenia: date) -> list[Meranie]:
    zaciatok = datum_spustenia - timedelta(days=6)
    vybrane = [m for m in merania if zaciatok <= m.cas.date() <= datum_spustenia]
    if not vybrane:
        raise ValueError(
            "V CSV nie sú platné merania za posledných 7 kalendárnych dní "
            f"({zaciatok:%d.%m.%Y} – {datum_spustenia:%d.%m.%Y})."
        )
    return vybrane


def cislo_sk(hodnota: float, desatinne_miesta: int = 1) -> str:
    return f"{hodnota:.{desatinne_miesta}f}".replace(".", ",")


def rosný_bod(teplota: float, vlhkost: float) -> float:
    # Magnusova aproximácia pre bežné vnútorné teploty.
    a, b = 17.62, 243.12
    gama = math.log(vlhkost / 100) + a * teplota / (b + teplota)
    return b * gama / (a - gama)


def svg_graf(
    merania: list[Meranie],
    hodnoty: list[float],
    nazov: str,
    jednotka: str,
    farba: str,
    limity: list[tuple[float, str, str]],
    treningy: list[Trening],
) -> str:
    sirka, vyska = 1080, 340
    vlavo, vpravo, hore, dole = 72, 22, 38, 58
    plocha_w, plocha_h = sirka - vlavo - vpravo, vyska - hore - dole
    minimum, maximum = min(hodnoty), max(hodnoty)
    rozsah = max(maximum - minimum, 1.0)
    minimum -= rozsah * 0.12
    maximum += rozsah * 0.12
    cas_od, cas_do = merania[0].cas, merania[-1].cas
    x_span = max((cas_do - cas_od).total_seconds(), 1)

    def x_pos(cas: datetime) -> float:
        return vlavo + plocha_w * (cas - cas_od).total_seconds() / x_span

    def y_pos(value: float) -> float:
        return hore + plocha_h * (maximum - value) / (maximum - minimum)

    stride = max(1, math.ceil(len(hodnoty) / 700))
    body = [
        f'<svg class="graf" viewBox="0 0 {sirka} {vyska}" role="img" '
        f'aria-label="{html.escape(nazov)} v čase">'
    ]
    for trening in treningy:
        od = max(trening.zaciatok, cas_od)
        do = min(trening.koniec, cas_do)
        if od < do:
            body.append(
                f'<rect x="{x_pos(od):.1f}" y="{hore}" '
                f'width="{x_pos(do) - x_pos(od):.1f}" height="{plocha_h}" '
                'class="trening"><title>'
                f'Tréning: {trening.zaciatok:%d.%m.%Y %H:%M} – '
                f'{trening.koniec:%d.%m.%Y %H:%M}</title></rect>'
            )
    for tick in range(5):
        value = minimum + (maximum - minimum) * tick / 4
        y = y_pos(value)
        body.append(
            f'<line x1="{vlavo}" y1="{y:.1f}" x2="{sirka-vpravo}" y2="{y:.1f}" '
            'class="mriezka"/>'
        )
        body.append(
            f'<text x="{vlavo-10}" y="{y+4:.1f}" text-anchor="end" class="os">'
            f"{cislo_sk(value)}</text>"
        )

    for value, label, style in limity:
        y = y_pos(value)
        body.append(
            f'<line x1="{vlavo}" y1="{y:.1f}" x2="{sirka-vpravo}" y2="{y:.1f}" '
            f'class="{style}"/>'
        )
        body.append(
            f'<text x="{sirka-vpravo-4}" y="{y-5:.1f}" text-anchor="end" '
            f'class="limit-label">{html.escape(label)}</text>'
        )

    indices = list(range(0, len(hodnoty), stride))
    if indices[-1] != len(hodnoty) - 1:
        indices.append(len(hodnoty) - 1)
    body.append(
        f'<polyline fill="none" stroke="{farba}" stroke-width="1.7" '
        f'stroke-linejoin="round" stroke-linecap="round" points="'
        + " ".join(
            f"{x_pos(merania[i].cas):.1f},{y_pos(hodnoty[i]):.1f}" for i in indices
        )
        + '"/>'
    )
    body.append(
        f'<text x="{vlavo}" y="22" class="nazov-graf">{html.escape(nazov)} '
        f"({html.escape(jednotka)})</text>"
    )
    posledny = len(merania) - 1
    for index in sorted({0, posledny // 2, posledny}):
        cas = merania[index].cas.strftime("%d.%m.%Y %H:%M")
        body.append(
            f'<text x="{x_pos(merania[index].cas):.1f}" y="{vyska-20}" text-anchor="middle" '
            f'class="os">{cas}</text>'
        )
    body.append("</svg>")
    return "".join(body)


def zostav_report(
    merania: list[Meranie],
    upozornenia: list[str],
    zdroj: str,
    datum_spustenia: date,
    treningy: list[Trening],
) -> str:
    rozdiely = [
        (b.cas - a.cas).total_seconds() / 60
        for a, b in zip(merania, merania[1:])
    ]
    kladne_rozdiely = [hodnota for hodnota in rozdiely if hodnota > 0]
    krok_min = statistics.median(kladne_rozdiely) if kladne_rozdiely else 15.0
    krok = timedelta(minutes=krok_min)
    kroky_h = krok_min / 60
    intervaly = [
        min(
            (merania[i + 1].cas - zaznam.cas).total_seconds() / 3600,
            kroky_h,
        )
        if i + 1 < len(merania)
        else kroky_h
        for i, zaznam in enumerate(merania)
    ]
    celkom_h = sum(intervaly)
    vyhovujuca_teplota = [m.teplota >= 20 for m in merania]
    vyhovujuca_vlhkost = [30 <= m.vlhkost <= 70 for m in merania]
    vyhovujuca_mikroklima = [
        t and v for t, v in zip(vyhovujuca_teplota, vyhovujuca_vlhkost)
    ]
    mimo_teplota = [not stav for stav in vyhovujuca_teplota]
    mimo_vlhkost = [not stav for stav in vyhovujuca_vlhkost]
    rosne_body = [rosný_bod(m.teplota, m.vlhkost) for m in merania]

    def cas_stavu(stavy: list[bool]) -> float:
        return sum(d for d, stav in zip(intervaly, stavy) if stav)

    def epizody(stavy: list[bool]) -> list[tuple[int, int, float]]:
        vysledok: list[tuple[int, int, float]] = []
        zaciatok: int | None = None
        trvanie = 0.0
        for i, stav in enumerate(stavy):
            medzera = i > 0 and merania[i].cas - merania[i - 1].cas > krok
            if medzera and zaciatok is not None:
                vysledok.append((zaciatok, i - 1, trvanie))
                zaciatok, trvanie = None, 0.0
            if stav:
                if zaciatok is None:
                    zaciatok = i
                trvanie += intervaly[i]
            elif zaciatok is not None:
                vysledok.append((zaciatok, i - 1, trvanie))
                zaciatok, trvanie = None, 0.0
        if zaciatok is not None:
            vysledok.append((zaciatok, len(stavy) - 1, trvanie))
        return vysledok

    ep_teplota = epizody(mimo_teplota)
    ep_vlhkost = epizody([m.vlhkost > 70 for m in merania])
    ep_odchylky_teplota = epizody(mimo_teplota)
    ep_odchylky_vlhkost = epizody(mimo_vlhkost)
    ep_nevyhovujuce = epizody([not stav for stav in vyhovujuca_mikroklima])
    cas_teplota_ok = cas_stavu(vyhovujuca_teplota)
    cas_teplota_mimo = cas_stavu(mimo_teplota)
    cas_vlhkost_ok = cas_stavu(vyhovujuca_vlhkost)
    cas_vlhkost_nizka = cas_stavu([m.vlhkost < 30 for m in merania])
    cas_vlhkost_vysoka = cas_stavu([m.vlhkost > 70 for m in merania])
    cas_vlhkost_80 = cas_stavu([m.vlhkost > 80 for m in merania])
    cas_vlhkost_90 = cas_stavu([m.vlhkost > 90 for m in merania])
    cas_spolocne_ok = cas_stavu(vyhovujuca_mikroklima)
    cas_spolocne_mimo = cas_stavu([not stav for stav in vyhovujuca_mikroklima])
    cas_oboje_mimo = cas_stavu(
        [t and v for t, v in zip(mimo_teplota, mimo_vlhkost)]
    )

    # Za úplnú epizódu obnovy považujeme iba nevyhovujúce obdobie ohraničené
    # vyhovujúcimi meraniami, nezávisle od rozpisu tréningov.
    obnovy = [
        trvanie
        for zac, kon, trvanie in ep_nevyhovujuce
        if zac > 0
        and kon < len(merania) - 1
        and merania[zac].cas - merania[zac - 1].cas <= krok
        and merania[kon + 1].cas - merania[kon].cas <= krok
    ]
    pocet_medzier = sum(1 for rozdiel in rozdiely if rozdiel > krok_min)
    chybajuce_intervaly = sum(
        max(0, round(rozdiel / krok_min) - 1)
        for rozdiel in rozdiely
        if rozdiel > krok_min
    )

    def polozka(nazov: str, hodnota: str, jednotka: str = "") -> str:
        return (
            "<tr><th>"
            + html.escape(nazov)
            + "</th><td>"
            + html.escape(hodnota)
            + (f" {html.escape(jednotka)}" if jednotka else "")
            + "</td></tr>"
        )

    def hodiny(cas: float) -> str:
        return f"{cislo_sk(cas, 2)} h"

    def podiel(cas: float) -> str:
        return f"{cislo_sk(percenta(cas, celkom_h), 2)} %"

    def najdlhsia(ep: list[tuple[int, int, float]]) -> str:
        return trvanie_text(max((e[2] for e in ep), default=0.0))

    teploty = [m.teplota for m in merania]
    vlhkosti = [m.vlhkost for m in merania]
    priemer_teplota = sum(t * d for t, d in zip(teploty, intervaly)) / celkom_h
    priemer_vlhkost = sum(rh * d for rh, d in zip(vlhkosti, intervaly)) / celkom_h
    priemer_rosny = sum(td * d for td, d in zip(rosne_body, intervaly)) / celkom_h
    minimum_rozdielu = min(m.teplota - td for m, td in zip(merania, rosne_body))
    celkovy_cas = trvanie_text(celkom_h)
    medzera_text = (
        f"Zistených {pocet_medzier} časových medzier "
        f"(približne {chybajuce_intervaly} chýbajúcich 15-minútových intervalov)."
        if pocet_medzier
        else "Medzi záznamami nebol zistený výpadok."
    )

    riadky_teplota = "".join(
        [
            polozka("Minimálna teplota", cislo_sk(min(teploty)), "°C"),
            polozka("Maximálna teplota", cislo_sk(max(teploty)), "°C"),
            polozka("Časovo vážená priemerná teplota", cislo_sk(priemer_teplota, 2), "°C"),
            polozka("Čas s vyhovujúcou teplotou (T ≥ 20 °C)", hodiny(cas_teplota_ok)),
            polozka("Čas s nevyhovujúcou teplotou (T < 20 °C)", hodiny(cas_teplota_mimo)),
            polozka("Podiel času s vyhovujúcou teplotou", podiel(cas_teplota_ok)),
            polozka("Podiel času s nevyhovujúcou teplotou", podiel(cas_teplota_mimo)),
            polozka("Počet teplotných odchýlok (súvislé epizódy)", str(len(ep_odchylky_teplota))),
            polozka("Najdlhšia súvislá epizóda T < 20 °C", najdlhsia(ep_teplota)),
        ]
    )
    riadky_vlhkost = "".join(
        [
            polozka("Maximálna relatívna vlhkosť", cislo_sk(max(vlhkosti)), "%"),
            polozka("Časovo vážená priemerná relatívna vlhkosť", cislo_sk(priemer_vlhkost, 2), "%"),
            polozka("Čas s vyhovujúcou vlhkosťou (30–70 %)", hodiny(cas_vlhkost_ok)),
            polozka("Čas s nadlimitnou vlhkosťou (RH > 70 %)", hodiny(cas_vlhkost_vysoka)),
            polozka("Čas s výrazne zvýšenou vlhkosťou (RH > 80 %)", hodiny(cas_vlhkost_80)),
            polozka("Čas s extrémne vysokou vlhkosťou (RH > 90 %)", hodiny(cas_vlhkost_90)),
            polozka("Podiel času s vyhovujúcou vlhkosťou", podiel(cas_vlhkost_ok)),
            polozka("Podiel času s nevyhovujúcou vlhkosťou", podiel(celkom_h - cas_vlhkost_ok)),
            polozka("Podiel času s nadlimitnou vlhkosťou", podiel(cas_vlhkost_vysoka)),
            polozka("Podiel času s RH > 80 %", podiel(cas_vlhkost_80)),
            polozka("Podiel času s RH > 90 %", podiel(cas_vlhkost_90)),
            polozka("Počet vlhkostných odchýlok (súvislé epizódy mimo 30–70 %)", str(len(ep_odchylky_vlhkost))),
            polozka("Najdlhšia súvislá epizóda RH > 70 %", najdlhsia(ep_vlhkost)),
        ]
    )
    riadky_spolocne = "".join(
        [
            polozka("Čas s celkovo vyhovujúcou mikroklímou", hodiny(cas_spolocne_ok)),
            polozka("Podiel času s celkovo vyhovujúcou mikroklímou", podiel(cas_spolocne_ok)),
            polozka("Čas s celkovo nevyhovujúcou mikroklímou", hodiny(cas_spolocne_mimo)),
            polozka("Podiel času s celkovo nevyhovujúcou mikroklímou", podiel(cas_spolocne_mimo)),
            polozka("Podiel času so súčasne nevyhovujúcou teplotou aj vlhkosťou", podiel(cas_oboje_mimo)),
            polozka("Teplota rosného bodu – minimum / priemer / maximum", f"{cislo_sk(min(rosne_body))} / {cislo_sk(priemer_rosny)} / {cislo_sk(max(rosne_body))}", "°C"),
            polozka("Najmenší rozdiel teploty vzduchu a rosného bodu", cislo_sk(minimum_rozdielu), "°C"),
            polozka(
                "Čas obnovy (orientačný ukazovateľ)",
                (
                    f"medián {trvanie_text(statistics.median(obnovy))}; "
                    f"najdlhšie {trvanie_text(max(obnovy))}; "
                    f"{len(obnovy)} úplných epizód"
                    if obnovy
                    else "nedá sa vypočítať z úplných epizód"
                ),
            ),
        ]
    )

    odporucania: list[str] = []
    if cas_teplota_mimo:
        odporucania.append(
            f"Riešiť vykurovanie a prevádzkový režim tak, aby sa dosahovalo najmenej "
            f"20 °C; v analyzovanom okne bola teplota pod 20 °C počas "
            f"{podiel(cas_teplota_mimo)} sledovaného času. Podklad uvádza 20 °C "
            "pre šatne telovýchovno-športových zariadení v zimnom období (§ 3 ods. 1 "
            "vyhlášky MZ SR č. 525/2007 Z. z.) a najmenej 20 °C pre šatne určené "
            "na výučbu telesnej a športovej výchovy (§ 5 ods. 2 písm. b) bod 3 "
            "vyhlášky MZ SR č. 75/2023 Z. z.)."
        )
    if cas_vlhkost_vysoka or cas_vlhkost_nizka:
        odporucania.append(
            f"Upraviť a overovať vetranie a režim sušenia výstroja tak, aby sa "
            f"relatívna vlhkosť udržiavala v rozsahu 30–70 %; mimo tohto rozsahu "
            f"bola počas {podiel(celkom_h - cas_vlhkost_ok)} sledovaného času. "
            "Podklad uvádza tento rozsah a intenzitu výmeny vzduchu 5 h⁻¹ pre "
            "šatne pri telocvičniach a cvičebniach v zariadeniach pre deti a mládež "
            "(vyhláška MZ SR č. 259/2008 Z. z., príloha č. 2, tabuľka č. 5)."
        )
    odporucania.append(
        "Pri pravidelnom sušení mokrého hokejového výstroja zohľadniť zvýšenú "
        "vlhkostnú záťaž: zabezpečiť účinný odvod vlhkého vzduchu a skontrolovať "
        "skutočnú výmenu vzduchu v prevádzke. Hodnotu 5 h⁻¹ považovať za právne "
        "kritérium len po overení, že sa citované ustanovenie vzťahuje na tento "
        "konkrétny typ a účel šatne."
    )
    odporucania.append(
        "Na posúdenie kondenzácie porovnať vypočítaný rosný bod s teplotou "
        "najchladnejších vnútorných povrchov a kontrolovať známky kondenzácie "
        "alebo plesní; samotné meranie teploty a vlhkosti vzduchu tieto povrchové "
        "teploty neurčuje."
    )
    odporucania_html = "".join(
        f"<li>{html.escape(text)}</li>" for text in odporucania
    )

    datum_okna_od = (datum_spustenia - timedelta(days=6)).strftime("%d.%m.%Y")
    datum_okna_do = datum_spustenia.strftime("%d.%m.%Y")
    datum_od = merania[0].cas.strftime("%d.%m.%Y %H:%M")
    datum_do = merania[-1].cas.strftime("%d.%m.%Y %H:%M")
    chyby_html = (
        "<details><summary>Preskočené neplatné riadky "
        f"({len(upozornenia)})</summary><ul>"
        + "".join(f"<li>{html.escape(sprava)}</li>" for sprava in upozornenia)
        + "</ul></details>"
        if upozornenia
        else ""
    )
    graf_teplota = svg_graf(
        merania,
        teploty,
        "Teplota vzduchu",
        "°C",
        "#bd3b32",
        [(20, "limit 20 °C", "limit")],
        treningy,
    )
    graf_vlhkost = svg_graf(
        merania,
        vlhkosti,
        "Relatívna vlhkosť",
        "%",
        "#176f9b",
        [(30, "30 %", "limit"), (70, "70 %", "limit")],
        treningy,
    )

    return f"""<!doctype html>
<html lang="sk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vyhodnotenie tepelno-vlhkostnej mikroklímy šatne</title>
<style>
:root {{ color-scheme: light; --ink:#1f2933; --muted:#52606d; --line:#d9e2ec; --accent:#176f9b; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:#f4f7fa; color:var(--ink); font:16px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
main {{ max-width:1100px; margin:0 auto; padding:32px 22px 56px; }}
h1 {{ font-size:clamp(1.7rem,4vw,2.4rem); line-height:1.2; margin:.2em 0; }}
h2 {{ font-size:1.35rem; margin:1.8em 0 .55em; }}
p {{ margin:.45em 0; }}
.intro,.panel {{ background:#fff; border:1px solid var(--line); border-radius:12px; padding:20px; margin:16px 0; }}
.meta,.muted {{ color:var(--muted); }}
.meta {{ margin-top:10px; }}
.table-wrap {{ overflow-x:auto; background:#fff; border:1px solid var(--line); border-radius:10px; }}
table {{ width:100%; border-collapse:collapse; }}
th,td {{ text-align:left; padding:9px 13px; border-bottom:1px solid #e8edf2; vertical-align:top; }}
tr:last-child th,tr:last-child td {{ border-bottom:0; }}
th {{ font-weight:550; width:70%; }}
td {{ font-variant-numeric:tabular-nums; white-space:nowrap; }}
.graf {{ display:block; width:100%; height:auto; }}
.mriezka {{ stroke:#e7edf2; stroke-width:1; }}
.os {{ fill:#52606d; font-size:12px; }}
.nazov-graf {{ fill:#1f2933; font-size:15px; font-weight:650; }}
.limit {{ stroke:#d97706; stroke-width:1.5; stroke-dasharray:6 5; }}
.limit-label {{ fill:#9a5b05; font-size:11px; }}
.trening {{ fill:#7950a1; fill-opacity:.2; }}
.legenda-trening {{ display:inline-block; width:1em; height:1em; background:rgba(121,80,161,.2); vertical-align:middle; }}
details {{ margin-top:14px; }}
@media print {{ body {{ background:#fff; }} main {{ max-width:none; padding:0; }} .panel,.intro,.table-wrap {{ break-inside:avoid; }} }}
</style>
</head>
<body><main>
<header class="intro">
<p class="muted">Analýza kontinuálneho monitorovania</p>
<h1>Tepelno-vlhkostná mikroklíma športovej šatne</h1>
<p class="meta">Dátum spustenia reportu: <strong>{datum_spustenia:%d.%m.%Y}</strong>
 · zdroj: <strong>{html.escape(zdroj)}</strong></p>
<p class="meta">Analyzované okno (posledných 7 kalendárnych dní): <strong>{datum_okna_od} – {datum_okna_do}</strong></p>
<p class="meta">Rozsah dostupných meraní v okne: <strong>{html.escape(datum_od)} – {html.escape(datum_do)}</strong></p>
<p class="meta">{len(merania):,} platných meraní · krok {krok_min:g} min · pokrytý čas {celkovy_cas}</p>
</header>

<section class="panel">
<h2>Časový priebeh</h2>
<p class="muted"><span class="legenda-trening" aria-hidden="true"></span> Tréning podľa rozpisu; zobrazujú sa iba časti v rozsahu meraní.</p>
{graf_teplota}
{graf_vlhkost}
</section>

<section>
<h2>Teplota</h2>
<div class="table-wrap"><table><tbody>{riadky_teplota}</tbody></table></div>
</section>

<section>
<h2>Relatívna vlhkosť</h2>
<div class="table-wrap"><table><tbody>{riadky_vlhkost}</tbody></table></div>
</section>

<section>
<h2>Súhrn mikroklímy a rosný bod</h2>
<div class="table-wrap"><table><tbody>{riadky_spolocne}</tbody></table></div>
</section>

<section class="panel">
<h2>Odporúčania na základe uvedených predpisov</h2>
<ul>{odporucania_html}</ul>
<p class="muted">Odporúčania vychádzajú z citovaných ustanovení uvedených v
podklade. Ich právna uplatniteľnosť závisí od kategórie a účelu konkrétneho
priestoru; report ju samostatne neposudzuje.</p>
</section>

<section class="panel">
<h2>Metodika a interpretácia</h2>
<p>Vyhovujúce podmienky sú definované ako súčasná teplota <strong>T ≥ 20 °C</strong>
a relatívna vlhkosť <strong>30–70 % vrátane hraníc</strong>. Odchýlka je súvislá
epizóda meraní mimo príslušného rozsahu.</p>
<p>Trvanie a časovo vážené priemery vychádzajú z pokrytých meracích intervalov.
Každý záznam reprezentuje najviac jeden typický krok; chýbajúce intervaly sa
nepovažujú za namerané ani sa neinterpolujú. {html.escape(medzera_text)}</p>
<p>Rozpis tréningov je vyznačený v grafoch; údaj o obnove vyjadruje dĺžku úplných
epizód celkovo nevyhovujúcej mikroklímy, nie čas od skončenia tréningu.
Epizódy na začiatku alebo konci záznamu sa do tohto údaja nezapočítavajú.</p>
<p>Rosný bod je vypočítaný Magnusovou aproximáciou. Malý rozdiel medzi teplotou
vzduchu a rosným bodom znamená vyššiu blízkosť podmienok nasýtenia; samotný report
nenahrádza meranie povrchových teplôt ani posúdenie kondenzácie.</p>
<p class="muted">Výsledky opisujú len dodaný záznam a nastavené hodnotiace kritériá;
nejde o právne ani hygienické posúdenie priestoru.</p>
{chyby_html}
</section>
</main></body></html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Vytvorí slovenský HTML report teploty a vlhkosti z CSV exportu."
    )
    parser.add_argument(
        "csv",
        nargs="?",
        type=Path,
        default=Path(__file__).with_name("TempProSensor_Export_TP350S_12032026.csv"),
        help="cesta k CSV súboru (predvolene očakávaný export v priečinku skriptu)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).with_name("vyhodnotenie_mikroklimy.html"),
        help="cieľový HTML súbor",
    )
    parser.add_argument(
        "--training-csv",
        type=Path,
        default=Path(__file__).with_name("treningy.csv"),
        help="cesta k CSV rozpisu tréningov (predvolene treningy.csv)",
    )
    parser.add_argument(
        "--run-date",
        type=date.fromisoformat,
        default=date.today(),
        help="dátum spustenia vo formáte YYYY-MM-DD (predvolene dnešný dátum)",
    )
    args = parser.parse_args()

    try:
        merania, upozornenia = nacitaj_merania(args.csv)
        merania = poslednych_7_dni(merania, args.run_date)
        treningy = nacitaj_treningy(args.training_csv)
        report = zostav_report(merania, upozornenia, args.csv.name, args.run_date, treningy)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as chyba:
        print(f"Chyba: {chyba}", file=sys.stderr)
        return 1

    print(f"HTML report bol vytvorený: {args.output}")
    print(f"Platné merania: {len(merania)}; preskočené riadky: {len(upozornenia)}")
    print(
        "Analyzované dátumy: "
        f"{args.run_date - timedelta(days=6):%d.%m.%Y} – {args.run_date:%d.%m.%Y}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
