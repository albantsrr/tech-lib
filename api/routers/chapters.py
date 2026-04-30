from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..dependencies import get_current_user, get_db
from ..models import Book, Chapter, User
from ..schemas import (
    ChapterCreate,
    ChapterListItem,
    ChapterResponse,
    ChapterUpdate,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get_book(db: Session, slug: str) -> Book:
    book = db.query(Book).filter(Book.slug == slug).first()
    if not book:
        raise HTTPException(status_code=404, detail=f"Book '{slug}' not found")
    return book


def _get_chapter_by_id(db: Session, book_id: int, chapter_id: int) -> Chapter:
    chapter = (
        db.query(Chapter)
        .filter(Chapter.id == chapter_id, Chapter.book_id == book_id)
        .first()
    )
    if not chapter:
        raise HTTPException(status_code=404, detail=f"Chapter {chapter_id} not found")
    return chapter


def _get_chapter_by_slug(db: Session, book_id: int, chapter_slug: str) -> Chapter:
    chapter = (
        db.query(Chapter)
        .filter(Chapter.slug == chapter_slug, Chapter.book_id == book_id)
        .first()
    )
    if not chapter:
        raise HTTPException(status_code=404, detail=f"Chapter '{chapter_slug}' not found")
    return chapter


# ---------------------------------------------------------------------------
# Chapters
# ---------------------------------------------------------------------------


@router.get("/books/{slug}/chapters", response_model=list[ChapterListItem])
def list_chapters(slug: str, db: Session = Depends(get_db)):
    book = _get_book(db, slug)
    return db.query(Chapter).filter(Chapter.book_id == book.id).order_by(Chapter.order).all()


@router.post("/books/{slug}/chapters", response_model=ChapterResponse, status_code=status.HTTP_201_CREATED)
def create_chapter(slug: str, chapter_in: ChapterCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    chapter = Chapter(book_id=book.id, **chapter_in.model_dump())
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    return chapter


@router.get("/books/{slug}/chapters/{chapter_slug}", response_model=ChapterResponse)
def get_chapter(slug: str, chapter_slug: str, db: Session = Depends(get_db)):
    book = _get_book(db, slug)
    return _get_chapter_by_slug(db, book.id, chapter_slug)


@router.put("/books/{slug}/chapters/{chapter_slug}", response_model=ChapterResponse)
def update_chapter(slug: str, chapter_slug: str, chapter_in: ChapterUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    chapter = _get_chapter_by_slug(db, book.id, chapter_slug)
    for key, value in chapter_in.model_dump(exclude_unset=True).items():
        setattr(chapter, key, value)
    db.commit()
    db.refresh(chapter)
    return chapter


@router.delete("/books/{slug}/chapters/{chapter_slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chapter(slug: str, chapter_slug: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    chapter = _get_chapter_by_slug(db, book.id, chapter_slug)
    db.delete(chapter)
    db.commit()
