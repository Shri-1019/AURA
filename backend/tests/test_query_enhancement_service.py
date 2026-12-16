
from unittest.mock import Mock

import pytest

from services.rag.query_enhancement_service import (
    QueryEnhancementService,
)


@pytest.fixture
def gemini_service():
    return Mock()


@pytest.fixture
def service(gemini_service):
    return QueryEnhancementService(gemini_service)


def test_enhances_query(service, gemini_service):
    gemini_service.generate_response.return_value = (
        "How is the PostgreSQL database configured?"
    )

    result = service.enhance_query("how is the database configured?")

    assert result == "How is the PostgreSQL database configured?"
    gemini_service.generate_response.assert_called_once()


def test_includes_conversation_context(service, gemini_service):
    gemini_service.generate_response.return_value = (
        "How is the PostgreSQL database configured in AURA?"
    )

    service.enhance_query(
        "how is it configured?",
        conversation_context="We are discussing the AURA PostgreSQL database.",
    )

    prompt = gemini_service.generate_response.call_args.args[0]

    assert "AURA PostgreSQL database" in prompt
    assert "how is it configured?" in prompt


def test_strips_enhanced_query(service, gemini_service):
    gemini_service.generate_response.return_value = (
        "  Find information about PostgreSQL.  "
    )

    result = service.enhance_query("database")

    assert result == "Find information about PostgreSQL."


def test_falls_back_when_gemini_fails(service, gemini_service):
    gemini_service.generate_response.side_effect = RuntimeError("API error")

    result = service.enhance_query("What is PostgreSQL?")

    assert result == "What is PostgreSQL?"


def test_falls_back_when_response_is_empty(service, gemini_service):
    gemini_service.generate_response.return_value = "   "

    result = service.enhance_query("What is PostgreSQL?")

    assert result == "What is PostgreSQL?"


def test_falls_back_when_response_is_not_string(service, gemini_service):
    gemini_service.generate_response.return_value = None

    result = service.enhance_query("What is PostgreSQL?")

    assert result == "What is PostgreSQL?"


@pytest.mark.parametrize("query", ["", " ", None, 123])
def test_rejects_invalid_query(service, query):
    with pytest.raises(ValueError):
        service.enhance_query(query)


def test_rejects_invalid_context(service):
    with pytest.raises(ValueError):
        service.enhance_query(
            "What is PostgreSQL?",
            conversation_context=123,
        )


def test_requires_gemini_service():
    with pytest.raises(ValueError):
        QueryEnhancementService(None)


def test_uses_default_context_when_missing(service, gemini_service):
    gemini_service.generate_response.return_value = "Enhanced query"

    service.enhance_query("What is PostgreSQL?")

    prompt = gemini_service.generate_response.call_args.args[0]

    assert "No previous conversation context provided." in prompt
