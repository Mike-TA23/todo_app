from sqlalchemy import select
from sqlalchemy.orm import Session
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from datetime import date

from app import models, schemas

class UsernameAlreadyTaken(Exception):
    pass

def get_task(task_id: int, owner_id: int, db: Session):
    statement = select(models.TaskModel).where(models.TaskModel.id == task_id, models.TaskModel.owner_id == owner_id)
    return db.scalar(statement)


def get_tasks(owner_id: int, status: schemas.TaskStatus | None, deadline_before: date | None, deadline_after: date | None, limit: int, offset: int, db: Session):
    raw_statement = select(models.TaskModel).where(models.TaskModel.owner_id == owner_id)
    if (status is not None):
        raw_statement = raw_statement.where(models.TaskModel.status == status)
    if (deadline_after is not None):
        raw_statement = raw_statement.where(models.TaskModel.deadline >= deadline_after)
    if (deadline_before is not None):
            raw_statement = raw_statement.where(models.TaskModel.deadline <= deadline_before)
    paginated_statement = raw_statement.order_by(models.TaskModel.id).limit(limit).offset(offset)
    return db.scalars(paginated_statement)

    
def create_task(task: schemas.TaskCreator, owner_id: int,  db: Session):
    new_task = models.TaskModel(**task.model_dump(), owner_id=owner_id)
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

def delete_task(task_id: int, owner_id: int, db: Session):
    task = get_task(task_id, owner_id, db)
    if task is None:
        return None
    db.delete(task)
    db.commit()
    return True

def update_task(task_id: int, changes: dict, owner_id: int,  db: Session):
    task = get_task(task_id, owner_id, db)
    if task is None:
        return None
    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    return task

def get_user(username: str, db: Session):
    username_statement = select(models.UserModel).where(models.UserModel.username == username)
    return db.scalar(username_statement)

def create_user(user: schemas.UserCreate, db: Session):
    new_user = models.UserModel(**user.model_dump())
    db.add(new_user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if (isinstance(exc.orig, UniqueViolation) and exc.orig.diag.constraint_name == "users_username_key"):
            raise UsernameAlreadyTaken() from exc
        raise
    db.refresh(new_user)
    return new_user

