"""Design tokens of the site themes (modules/website/design.py): closed values, rendered as CSS."""
from __future__ import annotations

from modules.website.design import TOKENS, check_tokens, token_css


def test_every_token_value_renders_without_error():
    for key, values in TOKENS.items():
        for v in values:
            assert check_tokens({key: v}) == ""
            assert isinstance(token_css({key: v}), str)


def test_unknown_tokens_or_values_are_refused():
    assert "Unknown design token" in check_tokens({"glitter": "on"})
    assert "not allowed" in check_tokens({"hero": "diagonal"})
    assert check_tokens("hero=band")


def test_tokens_change_the_css():
    css = token_css({"hero": "band", "buttons": "pill", "display": "didone", "bands": "contrast"})
    assert "border-radius:999px" in css and "Didot" in css and "50vw" in css and "nth-of-type(3n)" in css
    assert token_css({}) == ""
