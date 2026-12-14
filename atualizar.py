#!/usr/bin/env python3
# JORNAL DO SABER - gerador RSS sem bibliotecas externas.
# Converte buscas do Google Noticias em uma pagina HTML leve.

import argparse
import email.utils
import html
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE = "https://news.google.com/rss/search"
PARAMS = "hl=pt-BR&gl=BR&ceid=BR:pt-419"
MAX_PER_SECTION = 6
MAX_TOTAL = 24
TIMEZONE = ZoneInfo("America/Sao_Paulo")

SECTIONS = [
    {
        "id": "espaco",
        "name": "ASTRONOMIA E ESPACO",
        "file": "espaco-01.html",
        "query": "astronomia OR astrofisica OR telescopio OR exoplaneta OR galaxia OR universo when:14d",
        "domains": ["nasa.gov", "esa.int", "eso.org", "spacenews.com", "universetoday.com", "agencia.fapesp.br", "revistapesquisa.fapesp.br", "bbc.com", "reuters.com", "apnews.com", "phys.org"],
        "search": "astronomia OR astrofisica OR telescopio OR exoplaneta",
    },
    {
        "id": "fisica",
        "name": "FISICA E UNIVERSO",
        "file": "fisica-01.html",
        "query": "fisica OR materia OR energia OR particula OR mecanica quantica OR cosmologia when:14d",
        "domains": ["nasa.gov", "esa.int", "cern.ch", "nature.com", "science.org", "phys.org", "agencia.fapesp.br", "revistapesquisa.fapesp.br", "reuters.com", "bbc.com"],
        "search": "fisica OR energia OR particulas OR universo",
    },
    {
        "id": "vida",
        "name": "BIOLOGIA E VIDA",
        "file": "vida-01.html",
        "query": "biologia OR genoma OR evolucao OR biodiversidade OR zoologia OR botânica when:14d",
        "domains": ["agencia.fapesp.br", "revistapesquisa.fapesp.br", "fiocruz.br", "nature.com", "science.org", "phys.org", "reuters.com", "apnews.com", "bbc.com", "nationalgeographic.com"],
        "search": "biologia OR genoma OR biodiversidade OR evolucao",
    },
    {
        "id": "terra",
        "name": "TERRA E CLIMA",
        "file": "terra-01.html",
        "query": "clima OR aquecimento global OR oceano OR geologia OR meio ambiente OR desmatamento when:14d",
        "domains": ["agencia.fapesp.br", "revistapesquisa.fapesp.br", "nature.com", "science.org", "reuters.com", "apnews.com", "bbc.com", "nationalgeographic.com", "smithsonianmag.com", "phys.org"],
        "search": "clima OR oceano OR meio ambiente OR geologia",
    },
    {
        "id": "saude",
        "name": "SAUDE E MEDICINA",
        "file": "saude-01.html",
        "query": "saude OR medicina OR vacina OR epidemiologia OR hospital OR pesquisa medica when:14d",
        "domains": ["agencia.fapesp.br", "revistapesquisa.fapesp.br", "fiocruz.br", "nature.com", "science.org", "reuters.com", "apnews.com", "bbc.com", "who.int", "gov.br"],
        "search": "saude OR medicina OR vacina OR epidemiologia",
    },
    {
        "id": "tecnologia",
        "name": "TECNOLOGIA E ENGENHARIA",
        "file": "tecnologia-01.html",
        "query": "tecnologia OR inteligencia artificial OR robotica OR inovacao cientifica OR computacao when:14d",
        "domains": ["agencia.fapesp.br", "revistapesquisa.fapesp.br", "nature.com", "science.org", "reuters.com", "apnews.com", "bbc.com", "technologyreview.com", "mit.edu", "phys.org"],
        "search": "tecnologia OR inteligencia artificial OR robotica OR inovacao",
    },
]

# Fontes com dominio verificavel. O RSS do Google News informa o dominio
# original no atributo url da etiqueta <source>.
ALIASES = {
    "agencia fapesp": "agencia.fapesp.br",
    "pesquisa fapesp": "revistapesquisa.fapesp.br",
    "nasa": "nasa.gov",
    "esa": "esa.int",
    "european space agency": "esa.int",
    "eso": "eso.org",
    "european southern observatory": "eso.org",
    "reuters": "reuters.com",
    "associated press": "apnews.com",
    "ap news": "apnews.com",
    "bbc": "bbc.com",
    "bbc news": "bbc.com",
    "nature": "nature.com",
    "science": "science.org",
    "fiocruz": "fiocruz.br",
    "phys.org": "phys.org",
    "space news": "spacenews.com",
    "universe today": "universetoday.com",
    "the conversation": "theconversation.com",
    "national geographic": "nationalgeographic.com",
    "smithsonian magazine": "smithsonianmag.com",
    "mit news": "mit.edu",
    "mit": "mit.edu",
    "mit technology review": "technologyreview.com",
}

# Manchetes iniciais reais para a primeira visualizacao do jornal.
# Ao publicar, o fluxo automatico substitui esta edicao por noticias do RSS.
DEMO = {
    "espaco": [
        ("Das vizinhanças às profundezas, Roman revela novas vistas do Universo", "Folha de S.Paulo", "07/12/2026", "https://www1.folha.uol.com.br/ciencia/2026/12/das-vizinhancas-as-profundezas-roman-revela-novas-vistas-do-universo.shtml"),
        ("Descobertas e eventos que marcaram a ciência em 2026", "Revista Pesquisa FAPESP", "01/12/2026", "https://revistapesquisa.fapesp.br/descobertas-e-eventos-que-marcaram-a-ciencia-em-2026/"),
    ],
    "ciencia": [
        ("Nanopartículas potencializam ação da própolis vermelha contra células tumorais", "Agência FAPESP", "14/12/2026", "https://agencia.fapesp.br/nanoparticulas-potencializam-acao-da-propolis-vermelha-contra-celulas-tumorais/59810"),
        ("Indígenas da Amazônia pré-colonial preparavam pães e usavam uma padaria subterrânea", "Agência FAPESP", "11/12/2026", "https://agencia.fapesp.br/indigenas-da-amazonia-pre-colonial-preparavam-paes-e-usavam-padaria-subterranea-para-estoca-los/59803"),
        ("Pesquisa com roedor subterrâneo investiga mudanças no ciclo de sono", "Agência FAPESP", "11/12/2026", "https://agencia.fapesp.br/pesquisa-com-roedor-subterraneo-pode-ajudar-a-entender-o-que-acontece-com-pessoas-que-trocam-o-dia-pela-noite/59802"),
    ],
    "natureza": [
        ("Nova abordagem aponta áreas prioritárias para adaptação climática na Baixada Santista", "Agência FAPESP", "14/12/2026", "https://agencia.fapesp.br/nova-abordagem-aponta-areas-prioritarias-para-adaptacao-climatica-na-baixada-santista/59809"),
        ("Na Amazônia, cultivo orgânico em meio à floresta favorece o solo e muda o perfil nutricional de frutas", "Agência FAPESP", "10/12/2026", "https://agencia.fapesp.br/na-amazonia-cultivo-organico-em-meio-a-floresta-favorece-o-solo-e-muda-perfil-nutricional-de-frutas/59796"),
    ],
    "tecnologia": [
        ("Método ajusta o comportamento de IAs sem exigir novo treinamento", "Agência FAPESP", "03/12/2026", "https://agencia.fapesp.br/metodo-ajusta-o-comportamento-de-ias-sem-exigir-novo-treinamento/59740"),
        ("Impacto da inteligência artificial na matemática é destaque de dezembro", "Agência FAPESP", "08/12/2026", "https://agencia.fapesp.br/impacto-da-ia-na-matematica-e-destaque-de-dezembro-da-revista-pesquisa-fapesp/59773"),
    ],
}

MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
WEEKDAYS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


def local_now():
    return datetime.now(TIMEZONE)


def date_label(dt=None):
    dt = dt or local_now()
    return f"{WEEKDAYS[dt.weekday()]}, {dt.day} de {MONTHS[dt.month - 1]} de {dt.year}"


def article_date(value):
    if not value:
        return "data nao informada", None
    try:
        dt = email.utils.parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt = dt.astimezone(TIMEZONE)
        return dt.strftime("%d/%m/%Y"), dt
    except Exception:
        return "data nao informada", None


def clean_text(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def host_allowed(host, allowed):
    if not host:
        return False
    host = host.lower().split(":", 1)[0].strip(".")
    return any(host == d or host.endswith("." + d) for d in allowed)


def identify_source(item):
    source_el = item.find("source")
    source_name = clean_text(source_el.text if source_el is not None else "") or "Fonte nao identificada"
    source_url = source_el.attrib.get("url", "") if source_el is not None else ""
    host = urllib.parse.urlparse(source_url).hostname or ""
    if not host:
        key = source_name.lower().strip()
        host = ALIASES.get(key, "")
    return source_name, host


def fetch_section(section):
    q = section["query"]
    url = BASE + "?" + urllib.parse.urlencode({"q": q, "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
    request = urllib.request.Request(url, headers={"User-Agent": "JornalDoSaber/1.0 (RSS reader; text-only)"})
    with urllib.request.urlopen(request, timeout=22) as response:
        raw = response.read(1_500_000)
    root = ET.fromstring(raw)
    out = []
    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title", ""))
        link = clean_text(item.findtext("link", ""))
        pub = item.findtext("pubDate", "")
        source_name, source_host = identify_source(item)
        if not title or not link or not link.startswith("https://"):
            continue
        if not host_allowed(source_host, section["domains"]):
            continue
        if title.lower().startswith("google noticias"):
            continue
        date_text, parsed = article_date(pub)
        out.append({"title": title, "source": source_name, "date": date_text, "dt": parsed, "url": link, "key": re.sub(r"[^a-z0-9]+", "", title.lower())})
    out.sort(key=lambda x: x["dt"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return out[:MAX_PER_SECTION]


def render(items_by_section, updated=None, demo=False):
    updated = updated or local_now()
    stamp = updated.strftime("%d/%m/%Y %H:%M")
    parts = [
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>Capa - O Jornal do Saber</title></head>',
        '<body bgcolor="#F4EEDC" text="#211B13" link="#173D59" vlink="#60435A">',
        '<center><font face="Georgia,Times New Roman" size="+2"><b>O JORNAL DO SABER</b></font>',
        '<br><font size="2">ASTRONOMIA - CIENCIA - NATUREZA - TECNOLOGIA</font></center>',
        '<hr color="#59452E" size="3">',
        f'<p><b>EDICAO DIGITAL | {stamp}</b><br>Jornal leve para telas pequenas.',
        ' Sem fotografias, scripts ou animacoes.</p>',
        '<p><b>SUMARIO</b><br>',
    ]
    for section in SECTIONS:
        count = len(items_by_section.get(section["id"], []))
        parts.append(
            f'<a href="{section["file"]}">{section["name"]}</a> ({count})<br>'
        )
    parts.append(
        '<a href="biblioteca.html">BIBLIOTECA DE LEITURA</a><br>'
        '<a href="atlas.html">ATLAS EM TEXTO</a><br>'
        '<a href="fontes.html">FONTES E METODO</a></p>'
    )
    parts.append('<hr><p><b>DESTAQUES DA EDICAO</b><br>')
    parts.append(
        'Escolha um caderno no sumario. Cada noticia abre uma pagina propria, '
        'com resumo do feed, explicacao de contexto e link para a reportagem original.</p>'
    )
    parts.append(
        '<hr color="#59452E"><center><font size="2">'
        '<a href="index.html">CAPA</a> | <a href="biblioteca.html">BIBLIOTECA</a> '
        '| <a href="fontes.html">FONTES</a></font></center></body></html>'
    )
    return "\n".join(parts) + "\n"


def render_section(section, entries, updated=None):
    updated = updated or local_now()
    stamp = updated.strftime("%d/%m/%Y %H:%M")
    parts = [
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        f'<title>{html.escape(section["name"])} - O Jornal do Saber</title></head>',
        '<body bgcolor="#F4EEDC" text="#211B13" link="#173D59" vlink="#60435A">',
        f'<center><font face="Georgia,Times New Roman" size="+2"><b>{html.escape(section["name"])}</b></font></center>',
        '<hr color="#59452E" size="3">',
        f'<p><b>EDICAO DIGITAL | {stamp}</b></p>',
    ]
    if not entries:
        parts.append('<p>Nenhuma manchete foi encontrada nesta edicao.</p>')
    else:
        for entry in entries:
            title = html.escape(entry["title"])
            url = html.escape(entry["url"], quote=True)
            source = html.escape(entry["source"])
            date = html.escape(entry["date"])
            parts.append(
                '<p><font face="Georgia,Times New Roman" size="+1"><b>'
                f'<a href="{url}">{title}</a></b></font><br>'
                f'<font size="2">{source} | {date}</font></p>'
            )
    parts.append(
        '<hr><center><font size="2"><a href="index.html">CAPA</a> '
        '| <a href="biblioteca.html">BIBLIOTECA</a> '
        '| <a href="fontes.html">FONTES</a></font></center></body></html>'
    )
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="index.html")
    parser.add_argument("--demo", action="store_true", help="gera a primeira edicao de exemplo")
    args = parser.parse_args()

    if args.demo:
        sections = {}
        for sid, entries in DEMO.items():
            sections[sid] = [
                {"title": t, "source": s, "date": d, "url": u}
                for (t, s, d, u) in entries
            ]
        page = render(sections, demo=True)
    else:
        sections = {}
        seen = set()
        errors = []
        for section in SECTIONS:
            try:
                entries = fetch_section(section)
                unique = []
                for entry in entries:
                    if entry["key"] in seen:
                        continue
                    seen.add(entry["key"])
                    unique.append(entry)
                    if len(unique) >= MAX_PER_SECTION:
                        break
                sections[section["id"]] = unique
            except Exception as exc:
                errors.append(section["name"] + ": " + str(exc))
                sections[section["id"]] = []
        total = sum(len(v) for v in sections.values())
        if total == 0:
            print("Aviso: nenhum item RSS foi obtido; sera publicada uma pagina de aviso.", file=sys.stderr)
        page = render(sections, demo=False)
        if errors:
            print("Avisos RSS: " + " | ".join(errors), file=sys.stderr)

    output_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(output_dir, exist_ok=True)
    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    for section in SECTIONS:
        section_output = os.path.join(output_dir, section["file"])
        section_page = render_section(section, sections.get(section["id"], []))
        with open(section_output, "w", encoding="utf-8", newline="\n") as f:
            f.write(section_page)
    print(f"Pagina criada: {args.output} ({len(page.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
