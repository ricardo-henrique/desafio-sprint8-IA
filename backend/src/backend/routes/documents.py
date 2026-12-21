import hashlib
import io
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..api.dependencies.tenant import require_membership
from ..core.config import get_settings
from ..core.security import current_active_user
from ..db.session import get_db_session
from ..models.contract import Contract, ContractStatus
from ..models.document import Document, DocumentStatus
from ..models.document_page import DocumentPage
from ..models.organization import Membership, MembershipRole
from ..models.user import User
from ..schemas.document import DocumentRead
from ..schemas.document_page import DocumentPageRead

router = APIRouter(
    prefix="/organizations/{organization_id}/contracts/{contract_id}/documents",
    tags=["documents"],
)


def require_edit_role(membership: Membership) -> None:
    if membership.role not in {
        MembershipRole.OWNER,
        MembershipRole.ADMIN,
        MembershipRole.MEMBER,
    }:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient organization permission",
        )


async def get_contract_for_tenant(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    session: AsyncSession,
) -> Contract:
    contract = await session.scalar(
        select(Contract).where(
            Contract.id == contract_id,
            Contract.organization_id == organization_id,
            Contract.status != ContractStatus.DELETED,
        )
    )
    if contract is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found"
        )
    return contract


@router.post("", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    file: UploadFile,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
    user: User = Depends(current_active_user),
) -> Document:
    require_edit_role(membership)
    await get_contract_for_tenant(organization_id, contract_id, session)

    settings = get_settings()
    max_bytes = settings.max_document_size_mb * 1024 * 1024

    original_name = Path(file.filename or "document.pdf").name
    if not original_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF files are supported",
        )

    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF exceeds configured size limit",
        )
    if len(content) < 5 or not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Invalid PDF file",
        )

    try:
        reader = PdfReader(io.BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Encrypted PDFs are not supported",
            )
        page_count = len(reader.pages)
    except HTTPException:
        raise
    except (PdfReadError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PDF could not be parsed",
        ) from exc

    if page_count == 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="PDF has no pages"
        )
    if page_count > settings.max_document_pages:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF exceeds configured page limit",
        )

    digest = hashlib.sha256(content).hexdigest()
    storage_root = Path(settings.document_storage_dir).resolve()
    tenant_root = storage_root / str(organization_id) / str(contract_id)
    tenant_root.mkdir(parents=True, exist_ok=True)

    storage_key = f"{organization_id}/{contract_id}/{uuid.uuid4()}.pdf"
    storage_path = storage_root / storage_key
    storage_path.write_bytes(content)

    document = Document(
        organization_id=organization_id,
        contract_id=contract_id,
        uploaded_by_id=user.id,
        original_filename=original_name,
        content_type="application/pdf",
        byte_size=len(content),
        sha256=digest,
        storage_key=storage_key,
        page_count=page_count,
        status=DocumentStatus.UPLOADED,
    )
    session.add(document)

    try:
        await session.commit()
    except Exception:
        await session.rollback()
        storage_path.unlink(missing_ok=True)
        raise

    await session.refresh(document)
    return document


@router.get("", response_model=list[DocumentRead])
async def list_documents(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> list[Document]:
    await get_contract_for_tenant(organization_id, contract_id, session)
    result = await session.execute(
        select(Document)
        .where(
            Document.organization_id == organization_id,
            Document.contract_id == contract_id,
            Document.status != DocumentStatus.DELETED,
        )
        .order_by(Document.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/{document_id}", response_model=DocumentRead)
async def get_document(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> Document:
    document = await session.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id,
            Document.contract_id == contract_id,
            Document.status != DocumentStatus.DELETED,
        )
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )
    return document


@router.get("/{document_id}/content")
async def download_document(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> FileResponse:
    document = await session.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id,
            Document.contract_id == contract_id,
            Document.status != DocumentStatus.DELETED,
        )
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    path = Path(get_settings().document_storage_dir).resolve() / document.storage_key
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document content not found"
        )
    return FileResponse(
        path, media_type="application/pdf", filename=document.original_filename
    )


@router.post("/{document_id}/extract", response_model=list[DocumentPageRead])
async def extract_document_pages(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> list[DocumentPage]:
    require_edit_role(membership)
    document = await session.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id,
            Document.contract_id == contract_id,
            Document.status != DocumentStatus.DELETED,
        )
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document not found"
        )

    path = Path(get_settings().document_storage_dir).resolve() / document.storage_key
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Document content not found"
        )

    try:
        reader = PdfReader(str(path), strict=True)
        extracted_pages: list[DocumentPage] = []

        await session.execute(
            delete(DocumentPage).where(DocumentPage.document_id == document.id)
        )
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            extracted_pages.append(
                DocumentPage(
                    organization_id=organization_id,
                    contract_id=contract_id,
                    document_id=document.id,
                    page_number=page_number,
                    text=text,
                    extraction_method="text" if text.strip() else "ocr_required",
                )
            )

        session.add_all(extracted_pages)
        document.status = DocumentStatus.EXTRACTED
        await session.commit()
        return extracted_pages
    except (PdfReadError, ValueError, TypeError) as exc:
        document.status = DocumentStatus.FAILED
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="PDF text extraction failed",
        ) from exc


@router.get("/{document_id}/pages", response_model=list[DocumentPageRead])
async def list_document_pages(
    organization_id: uuid.UUID,
    contract_id: uuid.UUID,
    document_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
    membership: Membership = Depends(require_membership),
) -> list[DocumentPage]:
    result = await session.execute(
        select(DocumentPage)
        .where(
            DocumentPage.organization_id == organization_id,
            DocumentPage.contract_id == contract_id,
            DocumentPage.document_id == document_id,
        )
        .order_by(DocumentPage.page_number.asc())
    )
    return list(result.scalars().all())
