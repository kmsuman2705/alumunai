"""Staff, facilities, news and donors share the same school-scoped CRUD pattern."""
from typing import Callable, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import (can_manage_school, current_user, ensure_manage_school, ensure_school_visible, require_roles,
                    resolve_school_id)
from ..models import Donor, Facility, News, Role, School, Staff, User
from ..schemas import (DonorIn, DonorOut, FacilityIn, FacilityOut, NewsIn, NewsOut, StaffIn,
                       StaffOut)

MANAGERS = (Role.ADMIN, Role.HEADMASTER)


def build_router(prefix: str, Model, In, Out, order: list, *, list_filter: Optional[Callable] = None,
                 on_create: Optional[Callable] = None, soft_delete: bool = False) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[prefix.strip("/")])

    @router.get("", response_model=list[Out])
    def list_items(school_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
        ensure_school_visible(db, user, school_id)
        stmt = select(Model).where(Model.school_id == school_id)
        if soft_delete:
            stmt = stmt.where(Model.is_active.is_(True))
        if list_filter:
            stmt = list_filter(stmt, can_manage_school(user, school_id))
        return db.scalars(stmt.order_by(*order)).all()

    @router.post("", response_model=Out, status_code=201)
    def create_item(data: In, db: Session = Depends(get_db), user: User = Depends(require_roles(*MANAGERS))):
        school_id = resolve_school_id(user, data.school_id)
        if not db.get(School, school_id):
            raise HTTPException(400, "School not found")
        values = data.model_dump(exclude={"school_id"})
        item = Model(school_id=school_id, **values)
        if on_create:
            on_create(item, user)
        db.add(item)
        db.commit()
        return item

    def _get(db: Session, item_id: int, user: User):
        item = db.get(Model, item_id)
        if not item or (soft_delete and not item.is_active):
            raise HTTPException(404, "Not found")
        ensure_manage_school(user, item.school_id)
        return item

    @router.put("/{item_id}", response_model=Out)
    def update_item(item_id: int, data: In, db: Session = Depends(get_db),
                    user: User = Depends(require_roles(*MANAGERS))):
        item = _get(db, item_id, user)
        for k, v in data.model_dump(exclude={"school_id"}).items():
            setattr(item, k, v)
        db.commit()
        return item

    @router.delete("/{item_id}", status_code=204)
    def delete_item(item_id: int, db: Session = Depends(get_db), user: User = Depends(require_roles(*MANAGERS))):
        item = _get(db, item_id, user)
        if soft_delete:
            item.is_active = False  # record stays in history
        else:
            db.delete(item)
        db.commit()

    return router


staff_router = build_router("/staff", Staff, StaffIn, StaffOut, [Staff.name], soft_delete=True)
facility_router = build_router("/facilities", Facility, FacilityIn, FacilityOut, [Facility.name])
donor_router = build_router("/donors", Donor, DonorIn, DonorOut, [Donor.year.desc(), Donor.name])
news_router = build_router(
    "/news", News, NewsIn, NewsOut, [News.is_featured.desc(), News.created_at.desc()],
    # Only managers of the school can see unpublished drafts
    list_filter=lambda stmt, manager: stmt if manager else stmt.where(News.is_published.is_(True)),
    on_create=lambda item, user: setattr(item, "author_id", user.id),
)
