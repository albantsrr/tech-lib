from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..dependencies import get_current_user, get_db
from ..models import Book, Part, User
from ..schemas import (
    BookCreate,
    BookResponse,
    BookUpdate,
    PartCreate,
    PartResponse,
    PartUpdate,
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


def _get_part(db: Session, book_id: int, part_id: int) -> Part:
    part = db.query(Part).filter(Part.id == part_id, Part.book_id == book_id).first()
    if not part:
        raise HTTPException(status_code=404, detail=f"Part {part_id} not found")
    return part


# ---------------------------------------------------------------------------
# Books
# ---------------------------------------------------------------------------


@router.get("/books", response_model=list[BookResponse])
def list_books(db: Session = Depends(get_db)):
    return db.query(Book).order_by(Book.id).all()


@router.post("/books", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def create_book(book_in: BookCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = Book(**book_in.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.get("/books/{slug}", response_model=BookResponse)
def get_book(slug: str, db: Session = Depends(get_db)):
    return _get_book(db, slug)


@router.put("/books/{slug}", response_model=BookResponse)
def update_book(slug: str, book_in: BookUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    for key, value in book_in.model_dump(exclude_unset=True).items():
        setattr(book, key, value)
    db.commit()
    db.refresh(book)
    return book


@router.delete("/books/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(slug: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    db.delete(book)
    db.commit()


# ---------------------------------------------------------------------------
# Parts  (imbriqués sous /books/{slug}/parts)
# ---------------------------------------------------------------------------


@router.get("/books/{slug}/parts", response_model=list[PartResponse])
def list_parts(slug: str, db: Session = Depends(get_db)):
    book = _get_book(db, slug)
    return db.query(Part).filter(Part.book_id == book.id).order_by(Part.order).all()


@router.post("/books/{slug}/parts", response_model=PartResponse, status_code=status.HTTP_201_CREATED)
def create_part(slug: str, part_in: PartCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    part = Part(book_id=book.id, **part_in.model_dump())
    db.add(part)
    db.commit()
    db.refresh(part)
    return part


@router.get("/books/{slug}/parts/{part_id}", response_model=PartResponse)
def get_part(slug: str, part_id: int, db: Session = Depends(get_db)):
    book = _get_book(db, slug)
    return _get_part(db, book.id, part_id)


@router.put("/books/{slug}/parts/{part_id}", response_model=PartResponse)
def update_part(slug: str, part_id: int, part_in: PartUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    part = _get_part(db, book.id, part_id)
    for key, value in part_in.model_dump(exclude_unset=True).items():
        setattr(part, key, value)
    db.commit()
    db.refresh(part)
    return part


@router.delete("/books/{slug}/parts/{part_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_part(slug: str, part_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    book = _get_book(db, slug)
    part = _get_part(db, book.id, part_id)
    db.delete(part)
    db.commit()
