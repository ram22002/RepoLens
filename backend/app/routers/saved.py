from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SavedRepository, User
from app.routers.auth import get_current_user
from app.schemas import SavedRepositoryCreate, SavedRepositoryOut, SavedRepositoryUpdate

router = APIRouter(prefix="/api/saved", tags=["saved"])


@router.get("", response_model=list[SavedRepositoryOut])
def list_saved_repositories(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SavedRepositoryOut]:
    rows = db.scalars(
        select(SavedRepository)
        .where(SavedRepository.user_id == user.id)
        .order_by(SavedRepository.created_at.desc())
    ).all()
    return [
        SavedRepositoryOut(
            id=r.id,
            owner=r.owner,
            repo_name=r.repo_name,
            full_name=r.full_name,
            description=r.description,
            language=r.language,
            stars=r.stars,
            health_score=r.health_score,
            notes=r.notes,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("", response_model=SavedRepositoryOut, status_code=status.HTTP_201_CREATED)
def save_repository(
    payload: SavedRepositoryCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedRepositoryOut:
    full_name = f"{payload.owner}/{payload.repo_name}"
    existing = db.scalar(
        select(SavedRepository).where(
            SavedRepository.user_id == user.id,
            SavedRepository.full_name == full_name,
        )
    )
    if existing:
        existing.description = payload.description
        existing.language = payload.language
        existing.stars = payload.stars
        existing.health_score = payload.health_score
        if payload.notes is not None:
            existing.notes = payload.notes
        db.commit()
        db.refresh(existing)
        row = existing
    else:
        row = SavedRepository(
            user_id=user.id,
            owner=payload.owner,
            repo_name=payload.repo_name,
            full_name=full_name,
            description=payload.description,
            language=payload.language,
            stars=payload.stars,
            health_score=payload.health_score,
            notes=payload.notes,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

    return SavedRepositoryOut(
        id=row.id,
        owner=row.owner,
        repo_name=row.repo_name,
        full_name=row.full_name,
        description=row.description,
        language=row.language,
        stars=row.stars,
        health_score=row.health_score,
        notes=row.notes,
        created_at=row.created_at,
    )


@router.patch("/{saved_id}", response_model=SavedRepositoryOut)
def update_saved_repository(
    saved_id: int,
    payload: SavedRepositoryUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SavedRepositoryOut:
    row = db.scalar(
        select(SavedRepository).where(
            SavedRepository.id == saved_id,
            SavedRepository.user_id == user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved repository not found")
    row.notes = payload.notes
    db.commit()
    db.refresh(row)
    return SavedRepositoryOut(
        id=row.id,
        owner=row.owner,
        repo_name=row.repo_name,
        full_name=row.full_name,
        description=row.description,
        language=row.language,
        stars=row.stars,
        health_score=row.health_score,
        notes=row.notes,
        created_at=row.created_at,
    )


@router.delete("/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_repository(
    saved_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    row = db.scalar(
        select(SavedRepository).where(
            SavedRepository.id == saved_id,
            SavedRepository.user_id == user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved repository not found")
    db.delete(row)
    db.commit()
