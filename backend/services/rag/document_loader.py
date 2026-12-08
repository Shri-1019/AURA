
from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader


class DocumentLoadError(Exception):
    """Raised when a document cannot be loaded or processed."""


class DocumentLoader:
    """
    Extracts text and metadata from PDF, DOCX and TXT documents.
    """

    SUPPORTED_FORMATS = {".pdf", ".docx", ".txt"}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    def load_document(self, file_name: str, file_content: bytes) -> dict:
        """
        Load a document from its filename and binary content.

        Returns:
            A dictionary containing the extracted text and metadata.
        """

        if not file_name or not file_name.strip():
            raise DocumentLoadError("A valid filename is required.")

        if not file_content:
            raise DocumentLoadError("The uploaded file is empty.")

        if len(file_content) > self.MAX_FILE_SIZE:
            raise DocumentLoadError("File size exceeds the 10 MB limit.")

        extension = Path(file_name).suffix.lower()

        if extension not in self.SUPPORTED_FORMATS:
            raise DocumentLoadError(
                f"Unsupported file format: {extension or 'unknown'}. "
                "Supported formats are PDF, DOCX and TXT."
            )

        try:
            if extension == ".pdf":
                text, page_count = self._extract_pdf(file_content)

            elif extension == ".docx":
                text = self._extract_docx(file_content)
                page_count = None

            else:
                text = self._extract_txt(file_content)
                page_count = None

        except DocumentLoadError:
            raise

        except Exception as error:
            raise DocumentLoadError(
                f"Could not process '{file_name}': {error}"
            ) from error

        text = text.strip()

        if not text:
            raise DocumentLoadError(
                "No readable text was found in the document. "
                "The file may be empty or contain scanned images."
            )

        return {
            "file_name": Path(file_name).name,
            "file_type": extension.lstrip("."),
            "text": text,
            "character_count": len(text),
            "page_count": page_count,
        }

    def _extract_pdf(self, file_content: bytes) -> tuple[str, int]:
        """Extract text from every page of a PDF."""

        reader = PdfReader(BytesIO(file_content))

        if reader.is_encrypted:
            raise DocumentLoadError(
                "Password-protected PDF files are not supported."
            )

        pages = []

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""

            if page_text.strip():
                pages.append(
                    f"[Page {page_number}]\n{page_text.strip()}"
                )

        return "\n\n".join(pages), len(reader.pages)

    def _extract_docx(self, file_content: bytes) -> str:
        """Extract paragraphs and table contents from a DOCX file."""

        document = Document(BytesIO(file_content))
        content = []

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                content.append(paragraph.text.strip())

        for table in document.tables:
            for row in table.rows:
                row_text = [
                    cell.text.strip()
                    for cell in row.cells
                    if cell.text.strip()
                ]

                if row_text:
                    content.append(" | ".join(row_text))

        return "\n".join(content)

    def _extract_txt(self, file_content: bytes) -> str:
        """Decode a plain-text file."""

        try:
            return file_content.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise DocumentLoadError(
                "The TXT file must use UTF-8 text encoding."
            ) from error
