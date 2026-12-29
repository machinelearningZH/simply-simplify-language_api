from typing import Any

import pytest
from pydantic import ValidationError

from config import load_settings
from model.structured_data import SimplificationResponse
from simplifier.core import ModelResponseError, Simplifier


class InvalidResponseCompletions:
    def parse(self, **kwargs: Any) -> None:
        try:
            SimplificationResponse.model_validate({"simplifications": []})
        except ValidationError as exc:
            raise exc
        raise AssertionError("Expected response validation to fail")


class FakeChat:
    completions = InvalidResponseCompletions()


class FakeBeta:
    chat = FakeChat()


class InvalidResponseClient:
    beta = FakeBeta()


def test_invalid_structured_response_becomes_model_response_error() -> None:
    simplifier = Simplifier(
        settings=load_settings(load_env_file=False),
        client=InvalidResponseClient(),  # type: ignore[arg-type]
    )

    with pytest.raises(ModelResponseError, match="expected schema"):
        simplifier.simplify_text('[{"text": "Ein Text."}]')


def test_conditional_rule_is_scoped_to_leichte_sprache() -> None:
    simplifier = Simplifier(
        settings=load_settings(load_env_file=False),
        client=InvalidResponseClient(),  # type: ignore[arg-type]
    )
    text = "Falls Sie den Antrag bis Freitag einreichen, erhalten Sie eine Bestätigung."
    ls, _ = simplifier.create_prompt(text, leichte_sprache=True)
    es, _ = simplifier.create_prompt(text, leichte_sprache=False)

    assert "Erhalte immer die Bedingung und ihre Folge." in ls
    assert "«wenn … dann»" in ls
    assert "«vielleicht» niemals als Ersatz für die Bedingung" in ls
    assert "mit «vielleicht» auf" not in ls
    assert "Konditionalsätze (wenn, falls)" not in es
