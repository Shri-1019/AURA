
import re
import unicodedata


class TextCleaner:
    """
    Cleans extracted document text before chunking and retrieval.
    """

    @staticmethod
    def clean_text(text: str) -> str:
        """
        Normalize and clean extracted document text.

        Preserves paragraph boundaries while removing unnecessary
        whitespace and control characters.
        """

        if not isinstance(text, str):
            raise TypeError("Input must be a string.")

        if not text.strip():
            return ""

        # Normalize Unicode characters.
        text = unicodedata.normalize("NFKC", text)

        # Normalize line endings.
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Remove unwanted control characters, preserving newlines
        # and tabs for subsequent whitespace normalization.
        text = "".join(
            char
            for char in text
            if char in "\n\t" or unicodedata.category(char) != "Cc"
        )

        # Replace tabs and repeated spaces with a single space.
        text = re.sub(r"[^\S\n]+", " ", text)

        # Remove whitespace at the beginning and end of each line.
        lines = [line.strip() for line in text.split("\n")]

        # Keep paragraph separation but remove excessive blank lines.
        text = "\n".join(lines)
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()
