
import pytest

from services.rag.text_cleaner import TextCleaner


def test_remove_extra_spaces():
    result = TextCleaner.clean_text("AURA     is    an AI platform.")

    assert result == "AURA is an AI platform."


def test_normalize_line_endings():
    result = TextCleaner.clean_text("First line\r\nSecond line\rThird line")

    assert result == "First line\nSecond line\nThird line"


def test_preserve_paragraphs():
    result = TextCleaner.clean_text(
        "First paragraph.\n\nSecond paragraph."
    )

    assert result == "First paragraph.\n\nSecond paragraph."


def test_remove_excessive_blank_lines():
    result = TextCleaner.clean_text(
        "First paragraph.\n\n\n\nSecond paragraph."
    )

    assert result == "First paragraph.\n\nSecond paragraph."


def test_remove_control_characters():
    result = TextCleaner.clean_text("AURA\x00 AI\x07 platform.")

    assert result == "AURA AI platform."


def test_normalize_unicode():
    result = TextCleaner.clean_text("ＡＵＲＡ")

    assert result == "AURA"


def test_remove_leading_and_trailing_whitespace():
    result = TextCleaner.clean_text("   AURA AI platform.   ")

    assert result == "AURA AI platform."


def test_empty_string():
    assert TextCleaner.clean_text("") == ""


def test_whitespace_only_string():
    assert TextCleaner.clean_text("   \n\t  ") == ""


def test_reject_non_string_input():
    with pytest.raises(TypeError):
        TextCleaner.clean_text(123)
