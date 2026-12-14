#!/usr/bin/env python3
# JORNAL DO SABER - gerador RSS sem bibliotecas externas.
# Converte buscas do Google Noticias em uma pagina HTML leve.

import argparse
import email.utils
import html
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
        "name": "ASTRONOMIA E ESPAÇO",
        "query": "astronomia OR astrofisica OR telescopio OR exoplaneta OR galaxia OR universo when:14d",
        "domains": ["nasa.gov", "esa.int", "eso.org", "spacenews.com", "universetoday.com", "agencia.fapesp.br", "revistapesquisa.fapesp.br", "bbc.com", "reuters.com", "apnews.com", "phys.org"],
        "search": "astronomia OR astrofisica OR telescopio OR exoplaneta",
    },
    {
        "id": "ciencia",
        "name": "CIÊNCIA E PESQUISA",
        "query": "ciencia OR pesquisa cientifica OR descoberta cientifica OR universidade OR laboratorio when:14d",
        "domains": ["agencia.fapesp.br", "revistapesquisa.fapesp.br", "fiocruz.br", "nature.com", "science.org", "phys.org", "reuters.com", "apnews.com", "bbc.com", "theconversation.com"],
        "search": "ciencia OR pesquisa cientifica OR descoberta cientifica",
    },
    {
        "id": "natureza",
        "name": "NATUREZA E MEIO AMBIENTE",
        "query": "biodiversidade OR floresta OR clima OR oceano OR meio ambiente OR conservacao when:14d",
        "domains": ["agencia.fapesp.br", "revistapesquisa.fapesp.br", "fiocruz.br", "nature.com", "science.org", "reuters.com", "apnews.com", "bbc.com", "nationalgeographic.com", "smithsonianmag.com", "phys.org"],
        "search": "biodiversidade OR floresta OR clima OR oceanos",
    },
    {
        "id": "tecnologia",
        "name": "TECNOLOGIA E INOVAÇÃO",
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
    parts = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="pt-BR">')
    parts.append("<head>")
    parts.append('<meta http-equiv="Content-Type" content="text/html; charset=utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>O Jornal do Saber - Ciência e Descobertas</title>")
    parts.append("</head>")
    parts.append('<body bgcolor="#F4EEDC" text="#211B13" link="#153B5B" vlink="#5A3A5A">')
    parts.append('<a name="topo"></a>')
    parts.append('<center><font face="Georgia, Times New Roman" size="+3"><b>O JORNAL DO SABER</b></font></center>')
    parts.append('<center><font face="Arial" size="2"><b>ASTRONOMIA - CIÊNCIA - NATUREZA - TECNOLOGIA</b></font></center>')
    parts.append('<hr size="3" color="#4A3927">')
    parts.append(f'<center><font size="2">{html.escape(date_label(updated))} | EDIÇÃO DIGITAL</font></center>')
    parts.append('<hr size="1" color="#8B795E">')
    parts.append('<center><font size="2"><b>IR PARA:</b> <a href="#espaco">ESPAÇO</a> | <a href="#ciencia">CIÊNCIA</a> | <a href="#natureza">NATUREZA</a> | <a href="#tecnologia">TECNOLOGIA</a></font></center>')
    parts.append('<hr size="1" color="#8B795E">')
    if demo:
        parts.append('<center><font size="2"><b>EDIÇÃO DE AMOSTRA</b> - Notícias verificadas em 14/12/2026. A publicação automática atualizará esta página com os feeds.</font></center>')
        parts.append('<hr size="1" color="#8B795E">')
    total = 0
    for section in SECTIONS:
        entries = items_by_section.get(section["id"], [])
        parts.append(f'<a name="{section["id"]}"></a>')
        parts.append(f'<font face="Georgia, Times New Roman" size="+2"><b>{section["name"]}</b></font>')
        parts.append('<hr size="2" color="#4A3927">')
        if not entries:
            parts.append('<p><font size="2">Nenhuma manchete encontrada nesta atualização.</font></p>')
        for entry in entries:
            title = html.escape(entry["title"])
            url = html.escape(entry["url"], quote=True)
            source = html.escape(entry["source"])
            date = html.escape(entry["date"])
            parts.append('<p><font face="Georgia, Times New Roman" size="+1"><b><a href="' + url + '">' + title + '</a></b></font><br>')
            parts.append('<font face="Arial" size="2">' + source + ' | ' + date + '</font></p>')
            parts.append('<hr size="1" color="#C5B99F">')
            total += 1
        search_url = BASE + '?' + urllib.parse.urlencode({"q": section["search"], "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
        parts.append('<p><font size="2"><a href="' + html.escape(search_url, quote=True) + '">Abrir busca completa no Google Notícias</a></font></p>')
    parts.append('<hr size="3" color="#4A3927">')
    parts.append('<center><font face="Georgia, Times New Roman" size="+1"><b>FIM DA EDIÇÃO</b></font></center>')
    parts.append('<center><font size="2">' + str(total) + ' manchetes | Página sem imagens e sem scripts</font></center>')
    parts.append('<p><font size="2">Este jornal apresenta manchetes, fontes e links. A leitura completa acontece no site de cada publicação. As notícias são descobertas por buscas RSS do Google Notícias e filtradas por uma lista de fontes selecionadas.</font></p>')
    parts.append('<p><font size="2"><b>Fontes monitoradas:</b> Agência FAPESP, Pesquisa FAPESP, NASA, ESA, ESO, Fiocruz, Reuters, Associated Press, BBC, Nature, Science e outras publicações de ciência.</font></p>')
    parts.append('<center><font size="2"><a href="#topo">Voltar ao início</a> | <a href="">Recarregar jornal</a></font></center>')
    parts.append('<center><font size="2">O JORNAL DO SABER - leitura leve para telas pequenas</font></center>')
    parts.append('</body></html>')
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

    with open(args.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    print(f"Pagina criada: {args.output} ({len(page.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
