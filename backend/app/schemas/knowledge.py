"""Pydantic schemas for knowledge base entities"""

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class KnowledgeDocumentBase(BaseModel):
    """Base schema for knowledge document"""
    title: str = Field(..., min_length=1, max_length=255, description="Document title")
    file_type: str = Field(..., description="File type (pdf, docx, txt, etc.)")
    document_metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class KnowledgeDocumentCreate(KnowledgeDocumentBase):
    """Schema for creating knowledge document"""
    content: Optional[str] = Field(default=None, description="Extracted text content")
    file_path: str = Field(..., description="File storage path")


class KnowledgeDocumentUpdate(BaseModel):
    """Schema for updating knowledge document"""
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    document_metadata: Optional[Dict[str, Any]] = None


class KnowledgeDocumentResponse(KnowledgeDocumentBase):
    """Schema for knowledge document response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    content: Optional[str]
    file_path: str
    chroma_collection_id: Optional[str]
    is_indexed: bool
    created_at: datetime
    updated_at: datetime


class FileUploadResponse(BaseModel):
    """Schema for file upload response"""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    file_name: str
    file_path: str
    file_type: str
    file_size: int
    processed: bool
    extracted_text: Optional[str]
    created_at: datetime
