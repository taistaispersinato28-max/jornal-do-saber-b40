#!/usr/bin/env python3
"""Gera uma edição estática, leve e independente de JavaScript."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import email.utils
import html
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from difflib import SequenceMatcher
from html.parser import HTMLParser

CATEGORIES = [
    ("espaco", "ASTRONOMIA E ESPAÇO", [
        "astronomia OR astrofísica OR exoplaneta OR telescópio OR NASA OR ESA",
        "Lua OR Marte OR buraco negro OR galáxia OR cosmologia",
        "missão espacial OR foguete OR satélite OR observatório",
    ]),
    ("fisica", "FÍSICA E UNIVERSO", [
        "física OR partículas OR matéria escura OR energia escura",
        "quântica OR ondas gravitacionais OR relatividade",
        "Sol OR estrela OR supernova OR sistema solar",
    ]),
    ("vida", "BIOLOGIA E VIDA", [
        "biologia OR evolução OR genética OR biodiversidade",
        "animais OR plantas OR ecologia OR microbiologia",
        "oceanos OR vida marinha OR paleontologia",
    ]),
    ("terra", "TERRA E CLIMA", [
        "clima OR geologia OR vulcão OR terremoto",
        "oceanografia OR floresta OR conservação OR mudanças climáticas",
        "meio ambiente OR água OR solo OR atmosfera",
    ]),
    ("saude", "SAÚDE E MEDICINA", [
        "saúde pública OR medicina OR epidemiologia",
        "neurociência OR cérebro OR sono OR comportamento",
        "vacina OR pesquisa clínica OR células OR microbioma",
    ]),
    ("tecnologia", "TECNOLOGIA E ENGENHARIA", [
        "robótica OR inteligência artificial OR computação",
        "engenharia OR energia OR materiais OR nanotecnologia",
        "arqueologia OR história da ciência OR inovação",
    ]),
    ("anime", "ANIME E ANIMAÇÃO", [
        "anime OR animê OR animação japonesa",
        "Crunchyroll OR estreia de anime OR temporada de anime",
        "trailer de anime OR dublagem de anime OR filme de anime OR estúdio de animação",
    ]),
    ("manga", "MANGÁ E QUADRINHOS JAPONESES", [
        "mangá OR manga OR mangás OR quadrinhos japoneses",
        "Editora JBC OR Panini Mangás OR NewPOP",
        "lançamento de mangá OR novo volume de mangá OR anúncio de mangá OR reimpressão",
    ]),
    ("nova-santa-barbara", "NOVA SANTA BÁRBARA E REGIÃO", [
        '"Nova Santa Bárbara" OR "Nova Santa Barbara" Paraná notícias prefeitura',
        '"São Jerônimo da Serra" OR "Santa Cecília do Pavão" OR Assaí Paraná notícias',
        'site:nsb.pr.gov.br OR site:portalcuriuva.com.br "Nova Santa Bárbara"',
    ]),
    ("londrina", "LONDRINA E REGIÃO", [
        "Londrina OR Londrina PR notícias cidade prefeitura serviços",
        "Londrina região norte Paraná notícias economia infraestrutura clima",
        "site:folhadelondrina.com.br OR site:bonde.com.br Londrina notícias",
    ]),
]

DOMAINS = set("""
agencia.fapesp.br revistapesquisa.fapesp.br fapesp.br nasa.gov science.nasa.gov
esa.int eso.org jpl.nasa.gov noirlab.edu stsci.edu nsf.gov energy.gov noaa.gov
usgs.gov nist.gov nih.gov ncbi.nlm.nih.gov nature.com science.org
scientificamerican.com phys.org eurekalert.org sciencedaily.com space.com
skyandtelescope.com astronomy.com astronomy.org.br sbfisica.org.br sbpcnet.org.br
jornaldaciencia.org.br agencia.fiocruz.br fiocruz.br butantan.gov.br gov.br
mcti.gov.br inpe.br usp.br jornal.usp.br unicamp.br ufrj.br ufmg.br ufrgs.br
unesp.br ufscar.br ufpr.br ufrn.br ufpe.br ufba.br noticias.up.pt publico.pt
observador.pt rtp.pt bbc.com bbc.co.uk reuters.com apnews.com theguardian.com
theconversation.com pnas.org cell.com sciencemag.org scientificreports.com
frontiersin.org plos.org plosone.org arxiv.org royalsocietypublishing.org
newscientist.com livescience.com technologynetworks.com medicalxpress.com
health.harvard.edu who.int paho.org un.org unep.org wmo.int ipcc.ch iucn.org
mongabay.com carbonbrief.org climate.nasa.gov climate.gov ocean.si.edu
smithsonianmag.com smithsonian.com amnh.org nhm.ac.uk si.edu britannica.com
archaeology.org nationalacademies.org ieee.org spectrum.ieee.org acm.org
technologyreview.com wired.com arstechnica.com theverge.com mit.edu harvard.edu
stanford.edu berkeley.edu ox.ac.uk cam.ac.uk imperial.ac.uk ethz.ch
crunchyroll.com jbox.com.br anmtv.com.br animeunited.com.br animenew.com.br
omelete.com.br ign.com editorajbc.com.br jbc.com.br panini.com.br newpop.com.br
pipocaenanquim.com.br nsb.pr.gov.br camaranovasantabarbara.pr.gov.br
portalcuriuva.com.br diarionortepioneiro.com.br folhadelondrina.com.br
bonde.com.br taroba.com.br paiquere.com.br londrina.pr.gov.br uel.br
aen.pr.gov.br pr.gov.br g1.globo.com tribunadovale.com.br
jornalcidadesparana.com.br rpctv.com.br rpc.com.br
""".split())

PUBLISHER_TERMS = (
    "fapesp", "nasa", "esa", "eso", "fiocruz", "usp", "unesp", "unicamp",
    "reuters", "bbc", "nature", "science", "noaa", "usgs", "mit", "harvard",
    "the conversation", "jornal da ciência", "nsf", "nih", "who", "oms",
    "paho", "smithsonian", "inpe", "butantan", "sbpc", "universidade",
    "scientific american", "eurekalert", "phys.org",
    "crunchyroll", "jbox", "anmtv", "anime united", "anime new", "omelete",
    "ign", "editora jbc", "panini", "newpop", "pipoca & nanquim",
    "prefeitura", "câmara municipal", "portal curiúva", "diário norte pioneiro",
    "bonde", "tarobá", "paiquerê", "folha de londrina", "londrina", "aen",
)

LIBRARY = [
    ("Como sabemos a idade do Universo",
     "A idade cósmica não vem de um relógio único. Astrônomos combinam a expansão observada das galáxias, a radiação cósmica de fundo e outras evidências com modelos testáveis. No modelo cosmológico padrão, os dados apontam para cerca de 13,8 bilhões de anos. Esse número é uma estimativa, não uma observação direta do instante inicial; novas medições podem ajustar os parâmetros e revelar diferenças entre métodos."),
    ("O que existe dentro de um buraco negro",
     "O horizonte de eventos é uma fronteira causal: depois de cruzá-la, nada consegue enviar um sinal de volta a um observador distante. Não é uma parede material. A matéria que cai pode brilhar num disco quente antes de atravessar o horizonte. A relatividade geral prevê uma singularidade no centro, mas isso também indica que ainda falta uma teoria para descrever plenamente essas condições extremas."),
    ("Como nascem as estrelas",
     "Estrelas se formam quando regiões densas de nuvens de gás e poeira colapsam pela gravidade. O material aquece e forma uma protoestrela; quando o núcleo fica quente o bastante, a fusão de hidrogênio libera energia. A massa inicial determina quanto tempo a estrela vive e seu destino. Estrelas também produzem elementos que depois se espalham pelo espaço e participam da formação de novos sistemas."),
    ("Exoplanetas: mundos fora do Sistema Solar",
     "Exoplanetas orbitam outras estrelas. O método do trânsito mede pequenas quedas no brilho quando um planeta passa diante da estrela; a velocidade radial detecta o movimento que a gravidade do planeta provoca nela. A zona habitável indica condições possíveis para água líquida, não a presença de vida. Atmosferas, atividade estelar e geologia também importam, e sinais químicos exigem explicações alternativas cuidadosamente testadas."),
    ("Por que o céu é escuro à noite",
     "Num Universo eterno, estático e uniformemente cheio de estrelas, toda direção terminaria numa superfície estelar e o céu seria brilhante. Mas o Universo tem idade finita e se expande: parte da luz ainda não chegou e a luz antiga é esticada para comprimentos de onda menos energéticos. O céu também não é totalmente vazio: há radiação cósmica de fundo e brilho difuso fora da faixa visível."),
    ("A vida escondida nos oceanos profundos",
     "Em fontes hidrotermais, microrganismos obtêm energia de reações químicas em vez de depender da luz solar. Eles sustentam comunidades de animais adaptados à escuridão, à pressão e a mudanças de temperatura. Esses ecossistemas mostram que a fotossíntese não é a única base possível para a vida e ajudam a formular perguntas sobre oceanos subterrâneos em luas como Europa e Encélado."),
    ("Como funciona o sistema imunológico",
     "A imunidade inata responde rapidamente com barreiras, células e sinais inflamatórios. A imunidade adaptativa reconhece alvos específicos: linfócitos B produzem anticorpos e linfócitos T coordenam respostas ou destroem células infectadas. Células de memória podem acelerar respostas futuras. Vacinas treinam esse reconhecimento sem exigir que a pessoa enfrente a doença em sua forma mais perigosa, embora nenhuma proteção seja absoluta."),
    ("O que é inteligência artificial",
     "Inteligência artificial reúne técnicas para tarefas como reconhecer padrões, prever resultados e produzir linguagem. Muitos modelos ajustam parâmetros durante o treinamento e aplicam o que aprenderam a novos dados. Isso não significa consciência nem compreensão perfeita: sistemas podem errar com confiança, refletir vieses ou inventar informações. Avaliar dados, limites e taxas de erro é essencial, sobretudo em decisões de alto risco."),
    ("Por que os continentes se movem",
     "A litosfera está dividida em placas que se deslocam alguns centímetros por ano sobre regiões mais deformáveis do manto. Onde placas se afastam, pode surgir crosta; onde convergem, uma pode mergulhar sob a outra; onde deslizam lateralmente, podem acumular tensão e gerar terremotos. A tectônica explica padrões de vulcões, montanhas e sismos e mostra que os mapas atuais são retratos temporários."),
    ("Como os fósseis contam a história da vida",
     "Fósseis preservam restos, marcas ou outras evidências de organismos antigos, mas a fossilização é rara e favorece certos ambientes e organismos. Camadas de rocha e métodos de datação ajudam a estabelecer idades. Pegadas, pólen e microfósseis revelam comportamentos e ecossistemas. Como o registro é incompleto, paleontólogos comparam evidências de diferentes lugares; a evolução é uma árvore ramificada, não uma escada."),
    ("O que sabemos sobre matéria escura",
     "A matéria escura é inferida por efeitos gravitacionais, como a rotação de galáxias e a lente gravitacional. Ela não é a mesma coisa que energia escura, associada à expansão acelerada do Universo. Experimentos procuram possíveis partículas, mas nenhuma detecção confirmou sua identidade. A evidência gravitacional é forte; a natureza fundamental dessa matéria continua em aberto."),
    ("A água da Terra é um sistema em movimento",
     "A água circula entre oceanos, atmosfera, rios, solo, geleiras e seres vivos. O Sol impulsiona evaporação e transpiração; o vapor condensa, precipita e retorna à superfície, enquanto a gravidade conduz o escoamento. A maior parte da água é salgada e a água doce acessível é distribuída de forma desigual. Poluição, urbanização e mudanças climáticas alteram sua qualidade e disponibilidade."),
    ("Como telescópios enxergam o invisível",
     "Telescópios observam muito além da luz visível. Ondas de rádio, infravermelho, ultravioleta e raios X revelam fenômenos diferentes, e a atmosfera bloqueia algumas faixas. Por isso, certos instrumentos operam no espaço. Imagens coloridas podem atribuir cores visíveis a comprimentos de onda que os olhos não enxergam; para interpretá-las, é importante saber qual instrumento e processamento foram usados."),
    ("A origem dos elementos químicos",
     "Grande parte do hidrogênio e do hélio surgiu nos primeiros minutos do Universo. Estrelas produziram elementos mais pesados por fusão e outros processos; eventos ricos em nêutrons também formam elementos ainda mais pesados. Estrelas espalham esses materiais ao perder camadas ou explodir. O cálcio dos ossos e o ferro do sangue têm uma história cósmica anterior ao nascimento do Sol."),
    ("Por que a biodiversidade importa",
     "Biodiversidade inclui diversidade genética, de espécies e de ecossistemas. Ela participa de processos como polinização, formação do solo e purificação da água, mas não torna ecossistemas imunes a impactos extremos. Perda de habitat, poluição, exploração excessiva e mudanças climáticas pressionam a vida. Conservação duradoura combina pesquisa, proteção de habitats, restauração e participação das comunidades locais."),
    ("O que é uma onda gravitacional",
     "Ondas gravitacionais são perturbações do espaço-tempo produzidas por eventos como a fusão de buracos negros. Ao passarem pela Terra, alteram distâncias de forma minúscula. Interferômetros medem essas mudanças comparando feixes de laser. A detecção abriu uma nova forma de observar o Universo e, em alguns eventos, combinar sinais gravitacionais com observações de luz."),
    ("Como a memória funciona no cérebro",
     "A memória envolve sistemas e redes diferentes, não um arquivo único. Aprender altera a eficácia de conexões entre neurônios; sono, atenção e repetição influenciam a consolidação. Lembrar é reconstrutivo, então recordações podem mudar com novas informações e contexto. Evocar ativamente o que se estudou e espaçar revisões costuma ajudar mais do que apenas reler passivamente."),
    ("A busca por vida fora da Terra",
     "Marte preserva sinais de ambientes antigos, e luas como Europa e Encélado podem abrigar oceanos sob o gelo. Telescópios também estudam atmosferas de exoplanetas. Uma possível bioassinatura pode ter origem não biológica, por isso uma descoberta exigiria evidências independentes e repetidas. Até hoje não há confirmação científica de vida fora da Terra."),
]


def escape(value):
    return html.escape(str(value or ""), quote=True)


def clean(value):
    value = re.sub(r"<[^>]*>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def normalized_text(value):
    value = (value or "").casefold()
    value = re.sub(r"[^a-z0-9áàâãéêíóôõúüç]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def remove_repeated_title(title, description):
    description = clean(description)
    title = clean(title)
    if title and description.casefold().startswith(title.casefold()):
        remainder = description[len(title):].lstrip(" -–—:|•")
        if len(remainder) >= 35:
            return remainder
    return description


def has_useful_summary(title, description):
    description = remove_repeated_title(title, description)
    if len(description) < 55:
        return False
    title_normalized = normalized_text(title)
    description_normalized = normalized_text(description)
    if not description_normalized:
        return False
    if title_normalized:
        comparison = description_normalized[:max(len(title_normalized), 1)]
        if SequenceMatcher(None, title_normalized, comparison).ratio() > 0.88:
            if len(description_normalized) < len(title_normalized) + 75:
                return False
    return True


def clip_summary(value, limit=760):
    value = clean(value)
    if len(value) <= limit:
        return value
    clipped = value[:limit]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(" ,;:-") + "…"


def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="O Jornal do Saber: ciência, conhecimento e educação em páginas leves.">
<title>{escape(title)} - O Jornal do Saber</title>
</head>
<body bgcolor="#F4EEDC" text="#211B13" link="#173D59" vlink="#60435A">
<center><font face="Georgia,Times New Roman" size="+2"><b>O JORNAL DO SABER</b></font><br>
<font size="2">CIÊNCIA | ESPAÇO | NATUREZA | SAÚDE | TECNOLOGIA</font></center>
<hr color="#59452E" size="3">
{body}
<hr color="#59452E">
<center><font size="2"><a href="index.html">CAPA</a> |
<a href="biblioteca.html">BIBLIOTECA</a> |
<a href="atlas.html">ATLAS</a> |
<a href="fontes.html">FONTES</a></font></center>
</body>
</html>
"""


def published_timestamp(date_text):
    try:
        value = email.utils.parsedate_to_datetime(date_text)
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt.timezone.utc)
        return value.timestamp()
    except (TypeError, ValueError, OverflowError):
        return 0


def allowed_host(host):
    host = (host or "").lower().strip(".")
    return any(host == domain or host.endswith("." + domain) for domain in DOMAINS)


def allowed_source(name, source_url):
    host = (urllib.parse.urlsplit(source_url).hostname or "").lower().strip(".")
    if allowed_host(host):
        return True
    name = name.casefold()
    return any(term in name for term in PUBLISHER_TERMS)


DIRECT_FEEDS = {
    "anime": [("https://cr-news-api-service.prd.crunchyrollsvc.com/v1/pt-BR/rss",
               "Crunchyroll Notícias", "crunchyroll.com")],
    "manga": [("https://cr-news-api-service.prd.crunchyrollsvc.com/v1/pt-BR/rss",
               "Crunchyroll Notícias", "crunchyroll.com")],
}


def get_feed(url, fallback_source="", fallback_domain=""):
    request = urllib.request.Request(url, headers={
        "User-Agent": "O-Jornal-do-Saber/4.0 (leitor RSS educativo)",
        "Accept": "application/rss+xml, application/xml, text/xml, */*",
    })
    with urllib.request.urlopen(request, timeout=18) as response:
        root = ET.fromstring(response.read(1_500_000))

    items = []
    for node in root.findall(".//item"):
        title = clean(node.findtext("title"))
        link = (node.findtext("link") or "").strip()
        if not link:
            link = clean(node.findtext("guid"))
        descriptions = []
        for child in list(node):
            tag = child.tag.split("}")[-1].lower()
            if tag in ("encoded", "content", "summary", "description", "subtitle") and child.text:
                candidate = clean(child.text)
                if candidate and candidate not in descriptions:
                    descriptions.append(candidate)
        description = max(descriptions, key=len) if descriptions else ""
        date = clean(node.findtext("pubDate") or node.findtext("date"))
        source = node.find("source")
        source_name = clean(source.text if source is not None else "")
        source_url = source.attrib.get("url", "").strip() if source is not None else ""
        source_domain = (urllib.parse.urlsplit(source_url).hostname or "").lower()
        if not source_name:
            source_name = fallback_source or source_domain or fallback_domain or "Fonte não identificada"
        if not source_domain:
            source_domain = fallback_domain
        if not title or not link or urllib.parse.urlsplit(link).scheme not in ("https", "http"):
            continue
        items.append({
            "title": title,
            "link": link,
            "description": description,
            "date": date or "Data não informada",
            "source": source_name or "Fonte não identificada",
            "source_url": source_url,
            "source_domain": source_domain,
            "summary_origin": "feed" if description else "",
            "direct_feed": bool(fallback_source),
        })
    return items


def fetch_feed(query):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({
        "q": query + " when:30d",
        "hl": "pt-BR",
        "gl": "BR",
        "ceid": "BR:pt-419",
    })
    return get_feed(url)


class DescriptionParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.descriptions = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        data = {str(key).lower(): (value or "") for key, value in attrs}
        key = (data.get("property") or data.get("name") or "").lower()
        if key in ("description", "og:description", "twitter:description"):
            value = clean(data.get("content", ""))
            if value and value not in self.descriptions:
                self.descriptions.append(value)


class ApprovedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        host = (urllib.parse.urlsplit(new_url).hostname or "").lower()
        if not allowed_host(host):
            raise urllib.error.HTTPError(new_url, code, "Redirecionamento para domínio não aprovado", headers, response)
        return super().redirect_request(request, response, code, message, headers, new_url)


def fetch_public_description(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or not allowed_host(parsed.hostname):
        return ""
    request = urllib.request.Request(url, headers={
        "User-Agent": "O-Jornal-do-Saber/4.0 (resumo editorial)",
    })
    try:
        opener = urllib.request.build_opener(ApprovedRedirectHandler())
        with opener.open(request, timeout=4.5) as response:
            if "html" not in (response.headers.get("Content-Type") or "").lower():
                return ""
            raw = response.read(500_000)
        parser = DescriptionParser()
        parser.feed(raw.decode("utf-8", "replace"))
        for description in parser.descriptions:
            if len(description) >= 80:
                return clip_summary(description)
    except (OSError, ValueError, urllib.error.URLError):
        return ""
    return ""


def _is_manga_only(item):
    text = (item.get("title", "") + " " + item.get("description", "")).casefold()
    manga = any(term in text for term in (
        "mangá", "manga", "volume impresso", "volume 1", "volume 2",
        "capítulo do mangá", "quadrinho japonês",
    ))
    anime = any(term in text for term in (
        "anime", "animação", "temporada", "episódio", "trailer", "dublagem",
        "dublado", "filme animado", "estúdio de animação",
    ))
    return manga and not anime


def _is_manga_item(item):
    title = (item.get("title", "") or "").casefold()
    manga = any(term in title for term in (
        "mangá", "manga", "volume", "capítulo", "capitulo", "editora jbc", "panini",
    ))
    anime = any(term in title for term in (
        "anime", "animação", "temporada", "episódio", "trailer", "dublagem",
        "dublado", "adaptação para anime",
    ))
    return manga and not anime


def news_build():
    category_results = []
    for slug, label, queries in CATEGORIES:
        found = []
        for query in queries:
            try:
                found.extend(fetch_feed(query))
            except Exception as error:
                print(f"Feed indisponível ({slug}): {str(error)[:140]}")
        for feed_url, source_name, source_domain in DIRECT_FEEDS.get(slug, []):
            try:
                for item in get_feed(feed_url, source_name, source_domain):
                    item["feed_category"] = slug
                    found.append(item)
            except Exception as error:
                print(f"Feed direto indisponível ({slug}): {str(error)[:140]}")

        seen = set()
        accepted = []
        for item in found:
            key = re.sub(r"\W+", " ", item["title"].casefold()).strip()
            if not key or key in seen or not item.get("link"):
                continue
            seen.add(key)
            source_url = item.get("source_url") or item.get("source_domain", "")
            if not allowed_source(item.get("source", ""), source_url):
                continue
            if slug == "anime" and _is_manga_only(item):
                continue
            if slug == "manga" and not _is_manga_item(item):
                continue
            item["description"] = clip_summary(
                remove_repeated_title(item["title"], item.get("description", ""))
            )
            if not has_useful_summary(item["title"], item["description"]):
                item["description"] = ""
                item["summary_origin"] = ""
            else:
                item["summary_origin"] = item.get("summary_origin") or "feed"
            accepted.append(item)
        accepted.sort(key=lambda item: published_timestamp(item["date"]), reverse=True)
        category_results.append((slug, label, accepted[:36]))

    candidates = []
    for _slug, _label, items in category_results:
        candidates.extend(item for item in items[:8] if not item.get("description"))
    candidates = candidates[:48]
    if candidates:
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {pool.submit(fetch_public_description, item["link"]): item for item in candidates}
            for future, item in futures.items():
                try:
                    summary = remove_repeated_title(item["title"], future.result(timeout=8))
                except Exception:
                    summary = ""
                if summary and has_useful_summary(item["title"], summary):
                    item["description"] = clip_summary(summary)
                    item["summary_origin"] = "descrição pública da página original"

    for _slug, _label, items in category_results:
        for item in items:
            item["category_label"] = _label
    return category_results


def local_time_text():
    try:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo("America/Sao_Paulo"))
    except ImportError:
        now = dt.datetime.now(dt.timezone.utc).astimezone()
    return now.strftime("%d/%m/%Y às %H:%M")


def write_site(output_dir, offline=False, demo=False):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for old_page in output.glob("*.html"):
        old_page.unlink()
    (output / ".nojekyll").write_text("", encoding="utf-8")

    if demo:
        categories = [
            (slug, label, [{
                "title": f"Chamada demonstrativa: {label.lower()}",
                "link": "https://news.google.com/",
                "description": "Exemplo fictício para testar a navegação; não é uma notícia real.",
                "date": "Demonstração",
                "source": "Demonstração",
            }])
            for slug, label, _ in CATEGORIES
        ]
    elif offline:
        categories = [(slug, label, []) for slug, label, _ in CATEGORIES]
    else:
        categories = list(news_build())

    total_news = sum(len(items) for _, _, items in categories)
    cover = [
        f"<p><b>EDIÇÃO DIGITAL | {escape(local_time_text())}</b><br>",
        "Um jornal para acompanhar descobertas, compreender fenômenos e aprender algo novo.</p>",
        "<p><b>NOSSA PROPOSTA</b><br>",
        "O Jornal do Saber combina divulgação científica, cultura pop japonesa e notícias da região com uma biblioteca permanente. ",
        "A organização em cadernos e páginas lembra um jornal impresso, mas foi pensada para carregar rápido ",
        "e funcionar em telas pequenas e navegadores simples.</p>",
        "<p><b>SUMÁRIO DOS CADERNOS</b><br>",
    ]
    for slug, label, items in categories:
        cover.append(f'<a href="{slug}-caderno-01.html">{escape(label)}</a> ({len(items)} matérias)<br>')
    cover.extend([
        '<a href="biblioteca.html">BIBLIOTECA PERMANENTE</a><br>',
        '<a href="atlas.html">ATLAS EM TEXTO</a><br>',
        '<a href="fontes.html">FONTES E CRITÉRIOS EDITORIAIS</a></p>',
        f"<hr><p><b>DESTAQUES DA EDIÇÃO</b><br>Esta edição reúne {total_news} manchetes recebidas dos feeds disponíveis no momento da publicação. ",
        "Quando um caderno não recebe resultados que passem pela triagem de fontes, ele continua disponível ",
        "e informa que não houve manchetes aprovadas naquela atualização. A cobertura regional prioriza Nova Santa Bárbara, ",
        "acompanha municípios próximos e mantém um caderno próprio para Londrina.</p>",
        "<p><b>COMO LER</b><br>Escolha um caderno. Cada manchete abre uma página própria com um trecho adicional da fonte, quando disponível, ",
        "e um link para consultar a publicação original. Quando a fonte só fornece o título, o jornal não repete a manchete como se fosse resumo.</p>",
    ])
    (output / "index.html").write_text(page("Capa", "".join(cover)), encoding="utf-8")

    for slug, label, items in categories:
        chunks = [items[i:i + 12] for i in range(0, len(items), 12)] or [[]]
        for page_number, chunk in enumerate(chunks, 1):
            filename = f"{slug}-caderno-{page_number:02d}.html"
            body = [
                f"<p><b>{escape(label)}</b><br>Página {page_number} de {len(chunks)} | ",
                f"{len(items)} matérias nesta seção</p><hr>",
            ]
            if not items:
                body.append(
                    "<p>Nenhuma manchete aprovada chegou nesta atualização. "
                    "Tente novamente mais tarde; a biblioteca e o atlas continuam disponíveis.</p>"
                )
            for offset, item in enumerate(chunk, 1):
                story_number = (page_number - 1) * 12 + offset
                article_file = f"materia-{slug}-{story_number:03d}.html"
                if item.get("description"):
                    listing_summary = f'<p>{escape(item["description"][:280])}</p>'
                    summary_detail = (
                        "<p><b>RESUMO / TRECHO DISPONIBILIZADO</b></p>"
                        f'<p>{escape(item["description"])}</p>'
                        f'<p><font size="2">Origem do texto: {escape(item.get("summary_origin") or "feed da fonte")}. '
                        "Este trecho é apenas uma prévia e não substitui a reportagem original.</font></p>"
                    )
                else:
                    listing_summary = '<p><font size="2">A fonte não disponibilizou um resumo adicional.</font></p>'
                    summary_detail = (
                        "<p><b>RESUMO ADICIONAL</b></p>"
                        "<p>A fonte não disponibilizou um resumo separado do título no feed ou nos metadados públicos consultados. "
                        "Para não repetir a manchete como se fosse texto da reportagem, deixamos o acesso direto à publicação original.</p>"
                    )
                body.extend([
                    f'<p><font size="+1"><b><a href="{article_file}">{escape(item["title"])}</a></b></font><br>',
                    f'<font size="2">{escape(item["source"])} | {escape(item["date"])}</font></p>',
                    listing_summary + '<hr color="#C9BDA3">',
                ])
                article = (
                    f"<p><b>{escape(label)} | NOTÍCIA {story_number}</b></p><hr>"
                    f'<font face="Georgia,Times New Roman" size="+2"><b>{escape(item["title"])}</b></font>'
                    f'<p><font size="2">Fonte indicada pelo feed: {escape(item["source"])}<br>'
                    f'Data informada pelo feed: {escape(item["date"])}</font></p><hr>'
                    f"{summary_detail}"
                    f'<p><b>LEITURA DA FONTE</b><br><a href="{escape(item["link"])}">Abrir publicação original</a></p>'
                    f'<p><a href="{filename}">Voltar ao caderno</a></p>'
                )
                (output / article_file).write_text(page("Notícia", article), encoding="utf-8")
            body.append("<p><b>PÁGINAS DO CADERNO</b><br>")
            for page_index in range(1, len(chunks) + 1):
                body.append(f'<a href="{slug}-caderno-{page_index:02d}.html">[{page_index}]</a> ')
            body.append('</p><p><a href="index.html">Voltar à capa</a></p>')
            (output / filename).write_text(page(label, "".join(body)), encoding="utf-8")

    library_index = [
        "<p><b>BIBLIOTECA PERMANENTE</b><br>Textos para compreender ideias científicas além das notícias.</p><hr>"
    ]
    for number, (title, content) in enumerate(LIBRARY, 1):
        chapter_file = f"leitura-{number:02d}.html"
        library_index.append(
            f'<p><font size="+1"><b><a href="{chapter_file}">{number:02d}. {escape(title)}</a></b></font></p>'
        )
        chapter = (
            f"<p><b>BIBLIOTECA | CAPÍTULO {number:02d}</b></p><hr>"
            f'<font face="Georgia,Times New Roman" size="+2"><b>{escape(title)}</b></font>'
            f"<p>{escape(content)}</p><hr>"
            '<p><a href="biblioteca.html">Voltar à biblioteca</a></p>'
        )
        (output / chapter_file).write_text(page(title, chapter), encoding="utf-8")
    (output / "biblioteca.html").write_text(page("Biblioteca", "".join(library_index)), encoding="utf-8")

    atlas = """<p><b>ATLAS EM TEXTO</b><br>Esquemas explicativos, sem imagens e fora de escala.</p>
<hr><p><b>1. SISTEMA SOLAR</b></p>
<pre>Sol -- Mercúrio -- Vênus -- Terra -- Marte
                                      |
                            Cinturão de asteroides
                                      |
                         Júpiter -- Saturno -- Urano -- Netuno</pre>
<p>As distâncias reais entre os planetas são muito maiores do que o esquema sugere.</p>
<hr><p><b>2. CICLO DA ÁGUA</b></p>
<pre>       NUVENS
      (condensa)
          ^
          | vapor
OCEANO -- + ----> ATMOSFERA
   ^                  |
   |                  v chuva
   +------ RIOS <--- SOLO</pre>
<p>O Sol fornece energia para a evaporação; a gravidade conduz a chuva e o escoamento.</p>
<hr><p><b>3. CAMADAS DA TERRA</b></p>
<pre>+----------------------+
| CROSTA               |
|  +----------------+  |
|  | MANTO          |  |
|  |  +----------+  |  |
|  |  | NÚCLEO   |  |  |
|  |  | EXTERNO  |  |  |
|  |  +----------+  |  |
|  +----------------+  |
+----------------------+</pre>
<p>O núcleo interno é sólido; o externo é líquido. O manto rochoso pode deformar lentamente.</p>
<hr><p><b>4. CAMINHO DA LUZ EM UM TELESCÓPIO</b></p>
<pre>OBJETO NO CÉU
     |
     v
 [ESPELHO] ----> [INSTRUMENTO]
                       |
                       v
                  DADOS DIGITAIS
                       |
                       v
                ANÁLISE CIENTÍFICA</pre>
<p>Instrumentos registram luz; cientistas calibram os dados e testam interpretações.</p>"""
    (output / "atlas.html").write_text(page("Atlas em texto", atlas), encoding="utf-8")

    source_page = (
        "<p><b>FONTES E CRITÉRIOS EDITORIAIS</b></p>"
        "<p>As manchetes são encontradas por meio de feeds RSS e buscas temáticas em português. "
        "A triagem procura priorizar instituições científicas, veículos jornalísticos, editoras e fontes oficiais. "
        "A seleção não é um selo de infalibilidade; consulte a publicação original.</p>"
        "<p>O jornal tenta obter um resumo adicional do feed RSS. Quando o feed traz somente a manchete, "
        "consulta apenas a descrição pública da página original, sem copiar o corpo integral da reportagem. "
        "Se não houver resumo adicional, o site informa isso em vez de repetir o título. Não contorna paywalls.</p>"
        '<p><b>FONTES DE REFERÊNCIA DAS NOVAS EDITORIAS</b><br>'
        '<a href="https://www.crunchyroll.com/pt-br/news">Crunchyroll Notícias</a> | '
        '<a href="https://nsb.pr.gov.br/noticia">Prefeitura de Nova Santa Bárbara</a> | '
        '<a href="https://www.camaranovasantabarbara.pr.gov.br/noticias">Câmara Municipal</a> | '
        '<a href="https://portalcuriuva.com.br/nova-santa-barbara-pr">Portal Curiúva</a> | '
        '<a href="https://www.folhadelondrina.com.br/">Folha de Londrina</a> | '
        '<a href="https://www.bonde.com.br/">Bonde</a> | '
        '<a href="https://taroba.com.br/">Tarobá</a> | '
        '<a href="https://editorajbc.com.br/secao/noticias/lancamentos-jbc/">Editora JBC</a> | '
        '<a href="https://www.jbox.com.br/">JBox</a> | '
        '<a href="https://www.animeunited.com.br/">Anime United</a>.</p>'
        "<p>Os textos da biblioteca são conteúdos educativos permanentes; o atlas utiliza esquemas "
        "textuais simplificados, não desenhos em escala.</p>"
        "<p><b>DOMÍNIOS NA LISTA DE REFERÊNCIA</b><br>"
        + "<br>".join(escape(domain) for domain in sorted(DOMAINS))
        + f"</p><p>Total de domínios: {len(DOMAINS)}.</p>"
    )
    (output / "fontes.html").write_text(page("Fontes e método", source_page), encoding="utf-8")
    (output / "404.html").write_text(
        page("Página não encontrada", '<p>Esta página não existe nesta edição.</p><p><a href="index.html">Voltar à capa</a></p>'),
        encoding="utf-8",
    )
    print(f"Site gerado em {output} | notícias {total_news} | capítulos {len(LIBRARY)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gera O Jornal do Saber para publicação estática.")
    parser.add_argument("--output-dir", default="_site", help="Pasta de saída do site.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--offline", action="store_true", help="Gera sem consultar notícias.")
    modes.add_argument("--demo", action="store_true", help="Gera chamadas fictícias para testar links.")
    arguments = parser.parse_args()
    write_site(arguments.output_dir, offline=arguments.offline, demo=arguments.demo)
