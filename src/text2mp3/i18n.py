"""Spoken phrases per language. Keys use the language family ("pt" or "en")."""

PHRASES = {
    "pt": {
        "code_block": "bloco de código omitido",
        "code": "código",
        "image": "imagem: {alt}",
        "link": "ligação",
        "version": "versão",
        "dot": "ponto",
        "to": "para",
        "done": "feito",
        "table_one": "tabela com uma linha",
        "table_many": "tabela com {n} linhas",
        "row": "Linha {i}",
        "rows_omitted": "restantes linhas omitidas",
    },
    "en": {
        "code_block": "code block omitted",
        "code": "code",
        "image": "image: {alt}",
        "link": "link",
        "version": "version",
        "dot": "dot",
        "to": "to",
        "done": "done",
        "table_one": "table with one row",
        "table_many": "table with {n} rows",
        "row": "Row {i}",
        "rows_omitted": "remaining rows omitted",
    },
}

ABBREVIATIONS = {
    "pt": {
        "p. ex.": "por exemplo",
        "p.ex.": "por exemplo",
        "e.g.": "por exemplo",
        "i.e.": "isto é",
        "etc.": "etcétera",
        "vs.": "versus",
        "ex.": "exemplo",
    },
    "en": {
        "e.g.": "for example",
        "i.e.": "that is",
        "etc.": "et cetera",
        "vs.": "versus",
    },
}


def family(lang: str) -> str:
    return "pt" if lang.lower().startswith("pt") else "en"


def phrase(lang: str, key: str, **kwargs: object) -> str:
    return PHRASES[family(lang)][key].format(**kwargs)
