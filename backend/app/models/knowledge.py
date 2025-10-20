"""Knowledge base and file upload models"""
from sqlalchemy import Column, String, ForeignKey, Boolean, Text, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class KnowledgeDocument(BaseModel):
    """
    Knowledge document model for RAG (Retrieval-Augmented Generation).

    Documents are uploaded by tenant admins and indexed in ChromaDB.
    """

    __tablename__ = "knowledge_documents"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)  # Extracted text content
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(50), nullable=False)  # pdf, docx, txt, image
    document_metadata = Column(JSON, default=dict, nullable=False)
    chroma_collection_id = Column(String(255), nullable=True)
    is_indexed = Column(Boolean, default=False, nullable=False, index=True)

    # Relationships
    tenant = relationship("Tenant", back_populates="knowledge_documents")

    def __repr__(self):
        return f"<KnowledgeDocument(id={self.id}, title={self.title}, tenant_id={self.tenant_id})>"


class FileUpload(BaseModel):
    """
    File upload model for files attached to conversations.

    Tracks user-uploaded files during chat sessions.
    """

    __tablename__ = "file_uploads"

    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_size = Column(Integer, nullable=False)
    processed = Column(Boolean, default=False, nullable=False, index=True)
    extracted_text = Column(Text, nullable=True)
    file_metadata = Column(JSON, default=dict, nullable=False)

    # Relationships
    conversation = relationship("Conversation", back_populates="file_uploads")

    def __repr__(self):
        return f"<FileUpload(id={self.id}, file_name={self.file_name}, conversation_id={self.conversation_id})>"
