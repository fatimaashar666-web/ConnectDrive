import csv
import io
import json
from typing import Literal
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import Response
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.contact import (
    ContactCreate,
    ContactResponse,
    ContactUpdate,
)
from app.services.contact_service import (
    archive_contact,
    count_contacts,
    create_contact,
    export_contacts,
    get_contact,
    import_contacts,
    list_contacts,
    update_contact,
)


router = APIRouter(
    prefix="/contacts",
    tags=["Contacts"],
)

MAX_CSV_SIZE = 5 * 1024 * 1024
MAX_CSV_ROWS = 10_000

CSV_FIELDS = {
    "external_id",
    "first_name",
    "last_name",
    "full_name",
    "custom_attributes",
}

EXPORT_FIELDS = [
    "id",
    "external_id",
    "first_name",
    "last_name",
    "full_name",
    "custom_attributes",
    "status",
    "created_at",
    "updated_at",
]


@router.post(
    "",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_contact_endpoint(
    organization_id: UUID,
    app_id: UUID,
    payload: ContactCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    try:
        return await create_contact(
            db,
            organization_id,
            app_id,
            payload,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A contact with this external ID already exists.",
        ) from exc


# --------------------------------------------------
# CSV IMPORT
# --------------------------------------------------

@router.post("/import")
async def import_contacts_endpoint(
    organization_id: UUID,
    app_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload a CSV file.",
        )

    content = await file.read(MAX_CSV_SIZE + 1)
    await file.close()

    if len(content) > MAX_CSV_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="CSV file exceeds the 5 MB size limit.",
        )

    try:
        csv_text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must use UTF-8 encoding.",
        ) from exc

    try:
        reader = csv.DictReader(io.StringIO(csv_text))

        if not reader.fieldnames:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="CSV file is empty or has no header row.",
            )

        headers = [
            header.strip() if header else ""
            for header in reader.fieldnames
        ]

        if len(headers) != len(set(headers)):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="CSV contains duplicate column names.",
            )

        unknown_headers = set(headers) - CSV_FIELDS

        if unknown_headers:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "message": "CSV contains unsupported columns.",
                    "columns": sorted(unknown_headers),
                    "allowed_columns": sorted(CSV_FIELDS),
                },
            )

        if not headers:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="CSV must contain contact columns.",
            )

        reader.fieldnames = headers

        valid_rows: list[tuple[int, ContactCreate]] = []
        errors: list[dict] = []
        total_rows = 0

        for row_number, row in enumerate(reader, start=2):
            if not row or all(
                value is None or not str(value).strip()
                for value in row.values()
            ):
                continue

            total_rows += 1

            if total_rows > MAX_CSV_ROWS:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="CSV exceeds the 10,000 data row limit.",
                )

            if None in row:
                errors.append({
                    "row": row_number,
                    "error": "Row contains more values than the header.",
                })
                continue

            custom_attributes = row.get("custom_attributes")

            if custom_attributes and custom_attributes.strip():
                try:
                    custom_attributes = json.loads(custom_attributes)
                except json.JSONDecodeError:
                    errors.append({
                        "row": row_number,
                        "error": "custom_attributes must contain valid JSON.",
                    })
                    continue

                if not isinstance(custom_attributes, dict):
                    errors.append({
                        "row": row_number,
                        "error": "custom_attributes must be a JSON object.",
                    })
                    continue
            else:
                custom_attributes = {}

            payload_data = {
                "external_id": row.get("external_id"),
                "first_name": row.get("first_name"),
                "last_name": row.get("last_name"),
                "full_name": row.get("full_name"),
                "custom_attributes": custom_attributes,
            }

            try:
                payload = ContactCreate.model_validate(payload_data)
            except ValidationError as exc:
                errors.append({
                    "row": row_number,
                    "error": exc.errors(
                        include_url=False,
                        include_context=False,
                    ),
                })
                continue

            valid_rows.append((row_number, payload))

    except csv.Error as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to parse CSV file.",
        ) from exc

    try:
        imported_count, duplicate_rows = await import_contacts(
            db,
            organization_id,
            app_id,
            valid_rows,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Import could not be completed because a contact "
                "with the same external ID was created concurrently. "
                "Please retry the import."
            ),
        ) from exc

    for row_number in duplicate_rows:
        errors.append({
            "row": row_number,
            "error": "Duplicate external_id. Contact was skipped.",
        })

    duplicate_count = len(duplicate_rows)
    failed_count = len(errors) - duplicate_count

    return {
        "total_rows": total_rows,
        "imported": imported_count,
        "skipped_duplicates": duplicate_count,
        "failed": failed_count,
        "errors": errors,
    }


# --------------------------------------------------
# CSV EXPORT
# --------------------------------------------------

@router.get("/export")
async def export_contacts_endpoint(
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    contacts = await export_contacts(
        db,
        organization_id,
        app_id,
    )

    output = io.StringIO(newline="")
    writer = csv.DictWriter(
        output,
        fieldnames=EXPORT_FIELDS,
    )

    writer.writeheader()

    for contact in contacts:
        writer.writerow({
            "id": str(contact.id),
            "external_id": contact.external_id or "",
            "first_name": contact.first_name or "",
            "last_name": contact.last_name or "",
            "full_name": contact.full_name or "",
            "custom_attributes": json.dumps(
                contact.custom_attributes or {},
                ensure_ascii=False,
            ),
            "status": contact.status,
            "created_at": contact.created_at.isoformat(),
            "updated_at": contact.updated_at.isoformat(),
        })

    csv_content = "\ufeff" + output.getvalue()

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                'attachment; filename="connectdrive_contacts.csv"'
            )
        },
    )


# --------------------------------------------------
# LIST CONTACTS
# --------------------------------------------------

@router.get(
    "",
    response_model=list[ContactResponse],
)
async def list_contacts_endpoint(
    organization_id: UUID,
    app_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    contact_status: Literal["active", "archived"] = Query(
        default="active",
        alias="status",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    return await list_contacts(
        db,
        organization_id,
        app_id,
        limit,
        offset,
        search,
        contact_status,
    )


@router.get("/count")
async def count_contacts_endpoint(
    organization_id: UUID,
    app_id: UUID,
    search: str | None = Query(default=None, min_length=1, max_length=255),
    contact_status: Literal["active", "archived"] = Query(
        default="active",
        alias="status",
    ),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )
    return {
        "count": await count_contacts(
            db,
            organization_id,
            app_id,
            search,
            contact_status,
        )
    }


# --------------------------------------------------
# GET CONTACT
# --------------------------------------------------

@router.get(
    "/{contact_id}",
    response_model=ContactResponse,
)
async def get_contact_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    contact = await get_contact(
        db,
        organization_id,
        app_id,
        contact_id,
    )

    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found.",
        )

    return contact


# --------------------------------------------------
# UPDATE CONTACT
# --------------------------------------------------

@router.patch(
    "/{contact_id}",
    response_model=ContactResponse,
)
async def update_contact_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    payload: ContactUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    contact = await get_contact(
        db,
        organization_id,
        app_id,
        contact_id,
    )

    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found.",
        )

    return await update_contact(db, contact, payload)


# --------------------------------------------------
# ARCHIVE CONTACT
# --------------------------------------------------

@router.post(
    "/{contact_id}/archive",
    response_model=ContactResponse,
)
async def archive_contact_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    contact = await get_contact(
        db,
        organization_id,
        app_id,
        contact_id,
    )

    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found.",
        )

    if contact.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Contact is already archived.",
        )

    return await archive_contact(db, contact)
