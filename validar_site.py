#!/usr/bin/env python3
"""Verifica páginas obrigatórias e links locais do site gerado."""

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.hrefs.extend(value for key, value in attrs if key.lower() == "href" and value)


def validate(root):
    errors = []
    pages = sorted(root.rglob("*.html"))
    required = [
        "index.html", "atlas.html", "biblioteca.html", "fontes.html", "404.html",
        *(f"{slug}-caderno-01.html" for slug in
          ("espaco", "fisica", "vida", "terra", "saude", "tecnologia",
           "anime", "manga", "nova-santa-barbara", "londrina")),
        *(f"leitura-{number:02d}.html" for number in range(1, 19)),
    ]
    for name in required:
        if not (root / name).is_file():
            errors.append(f"Arquivo obrigatório ausente: {name}")

    for page in pages:
        try:
            text = page.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"Não está em UTF-8: {page.relative_to(root)}")
            continue
        parser = Links()
        try:
            parser.feed(text)
        except Exception as error:
            errors.append(f"HTML inválido em {page.relative_to(root)}: {error}")
            continue
        for href in parser.hrefs:
            parsed = urlsplit(href)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target = (page.parent / unquote(parsed.path)).resolve()
            try:
                target.relative_to(root.resolve())
            except ValueError:
                errors.append(f"Link sai da pasta do site: {page.relative_to(root)} -> {href}")
                continue
            if not target.is_file():
                errors.append(f"Link local sem destino: {page.relative_to(root)} -> {href}")

    for slug in ("espaco", "fisica", "vida", "terra", "saude", "tecnologia",
                 "anime", "manga", "nova-santa-barbara", "londrina"):
        category = root / f"{slug}-caderno-01.html"
        article = root / f"materia-{slug}-001.html"
        if category.exists() and article.exists() and category.resolve() == article.resolve():
            errors.append(f"Colisão de nomes no caderno {slug}")

    if errors:
        print("FALHA NA VALIDAÇÃO:")
        for error in errors:
            print(" -", error)
        return 1
    print(f"Validação concluída: {len(pages)} páginas HTML e links locais válidos.")
    return 0


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
    if not folder.is_dir():
        print(f"Pasta não encontrada: {folder}")
        raise SystemExit(2)
    raise SystemExit(validate(folder))
