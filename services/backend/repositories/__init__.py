from typing import Generic, Optional, Type, TypeVar, Any, List
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from services.backend.core.database import Base as ModelBase

ModelT = TypeVar("ModelT", bound=ModelBase)
CreateSchemaT = TypeVar("CreateSchemaT", bound=BaseModel)


def get_or_404(db: Session, model: Type[ModelT], id: Any, detail: str = "Resource not found") -> ModelT:
    obj: Optional[ModelT] = db.query(model).filter(model.id == id).first()
    if not obj:
        raise HTTPException(status_code=404, detail=detail)
    return obj


class BaseRepository(Generic[ModelT]):
    def __init__(self, model: Type[ModelT], db: Session):
        self.model = model
        self.db = db

    def get(self, id: Any) -> Optional[ModelT]:
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_or_fail(self, id: Any, detail: str = "Resource not found") -> ModelT:
        return get_or_404(self.db, self.model, id, detail)

    def list(self, skip: int = 0, limit: int = 100, **filters) -> List[ModelT]:
        query = self.db.query(self.model)
        for field, value in filters.items():
            if value is not None:
                column = getattr(self.model, field, None)
                if column is not None:
                    query = query.filter(column == value)
        return query.offset(skip).limit(limit).all()

    def create(self, **kwargs) -> ModelT:
        obj = self.model(**kwargs)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, id: Any, **kwargs) -> ModelT:
        obj = self.get_or_fail(id)
        for field, value in kwargs.items():
            if value is not None:
                setattr(obj, field, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, id: Any) -> None:
        obj = self.get_or_fail(id)
        self.db.delete(obj)
        self.db.commit()

    def count(self, **filters) -> int:
        query = self.db.query(func.count(self.model.id))
        for field, value in filters.items():
            if value is not None:
                column = getattr(self.model, field, None)
                if column is not None:
                    query = query.filter(column == value)
        return query.scalar() or 0
