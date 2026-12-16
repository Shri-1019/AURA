
from services.rag.document_loader import (
    DocumentLoader,
    DocumentLoadError,
)
from services.rag.text_cleaner import TextCleaner
from services.rag.chunking_service import ChunkingService
from services.rag.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
)
from services.rag.vector_storage_service import (
    VectorStorageService,
    VectorStorageError,
)


class DocumentServiceError(Exception):
    """Raised when document ingestion cannot be completed."""


class DocumentService:
    """
    Coordinates document ingestion from upload to vector storage.
    """

    def __init__(
        self,
        document_loader: DocumentLoader,
        chunking_service: ChunkingService,
        embedding_service: EmbeddingService,
        vector_storage_service: VectorStorageService,
    ):
        self.document_loader = document_loader
        self.chunking_service = chunking_service
        self.embedding_service = embedding_service
        self.vector_storage_service = vector_storage_service

    def ingest_document(
        self,
        file_name: str,
        file_content: bytes,
    ) -> dict:
        """
        Extract, clean, chunk, embed and store an uploaded document.

        Returns document processing information and its database ID.
        """

        # 1. Extract document text and metadata.
        document = self.document_loader.load_document(
            file_name=file_name,
            file_content=file_content,
        )

        # 2. Clean extracted text.
        cleaned_text = TextCleaner.clean_text(document["text"])

        if not cleaned_text:
            raise DocumentServiceError(
                "The document contains no usable text after cleaning."
            )

        # 3. Split the cleaned text into chunks.
        chunks = self.chunking_service.chunk_text(
            text=cleaned_text,
            metadata={
                "file_name": document["file_name"],
                "file_type": document["file_type"],
            },
        )

        if not chunks:
            raise DocumentServiceError(
                "No document chunks could be generated."
            )

        # 4. Generate embeddings for all chunks.
        chunk_texts = [
            chunk["text"]
            for chunk in chunks
        ]

        embeddings = self.embedding_service.embed_documents(
            chunk_texts
        )

        # 5. Prepare document metadata for PostgreSQL.
        document_record = {
            "file_name": document["file_name"],
            "file_type": document["file_type"],
            "character_count": len(cleaned_text),
            "page_count": document["page_count"],
            "metadata": {
                "source": "upload",
            },
        }

        # 6. Store the document, chunks and embeddings.
        document_id = self.vector_storage_service.store_document(
            document=document_record,
            chunks=chunks,
            embeddings=embeddings,
            embedding_model=self.embedding_service.model,
        )

        # 7. Return processing information.
        return {
            "document_id": document_id,
            "file_name": document["file_name"],
            "file_type": document["file_type"],
            "character_count": len(cleaned_text),
            "page_count": document["page_count"],
            "chunk_count": len(chunks),
            "embedding_model": self.embedding_service.model,
            "embedding_dimensions": self.embedding_service.dimensions,
        }
