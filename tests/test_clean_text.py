import pytest

from text2mp3.clean_text import clean_plain, normalize_text


@pytest.mark.parametrize("text,expected", [
    ("v1.2.3", "versão 1 ponto 2 ponto 3"),
    ("1.2.3", "1 ponto 2 ponto 3"),
    ("pi é 3.14", "pi é 3.14"),
    ("ver https://a.com/x agora", "ver ligação agora"),
    ("abre /etc/nginx/nginx.conf já", "abre etc nginx nginx.conf já"),
    ("usa e/ou TCP/IP", "usa e/ou TCP/IP"),
    ("edita config.json", "edita config ponto json"),
    ("Node.js", "Node ponto js"),
    ("a → b ✓", "a para b feito"),
    ("olá 🚀 mundo", "olá mundo"),
    ("foo_bar", "foo bar"),
    ("p.ex. isto", "por exemplo isto"),
    ("a  b​ c", "a b c"),
])
def test_normalize_pt(text, expected):
    assert normalize_text(text, "pt-PT") == expected


def test_normalize_en():
    assert normalize_text("v2.0 see README.md", "en") == "version 2 dot 0 see README dot md"


def test_pronunciations():
    assert normalize_text("usa Kubernetes hoje", "pt-PT", {"Kubernetes": "cubernétis"}) == "usa cubernétis hoje"


def test_clean_plain_joins_hard_wrapped_lines():
    assert clean_plain("linha um\ncontinua aqui\n\n\nsegundo parágrafo\n") == [
        "linha um continua aqui", "segundo parágrafo"]
