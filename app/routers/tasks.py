from fastapi import APIRouter, Depends, Query, HTTPException
from datetime import date
from sqlalchemy.orm import Session

from app import crud, schemas, models
from app.routers.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/tasks", tags=["tasks"])

@router.get("/", response_model=list[schemas.Task])
def read_tasks(
    current_user: models.UserModel = Depends(get_current_user),
    status: schemas.TaskStatus | None = None,
    deadline_before: date | None = None,
    deadline_after: date | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=100),
    db: Session = Depends(get_db),):
        
        if deadline_before is not None and  deadline_after is not None and deadline_before < deadline_after:
            raise HTTPException(status_code=422, detail="The date to show deadlines from is after the date to show deadlines before")
        tasks = crud.tasks.get_tasks(db=db, owner_id = current_user.id, status=status, deadline_before=deadline_before, deadline_after=deadline_after, limit=limit, offset=offset)
        return tasks

@router.get("/{id}", response_model=schemas.Task)
def get_task_by_id(id: int, current_user: models.UserModel = Depends(get_current_user), db: Session = Depends(get_db)):
    task = crud.tasks.get_task(id, current_user.id, db)
    if task is None:
        raise HTTPException(status_code=404, detail=f"There is no task with id = {id}")
    return task


@router.post("/", status_code=201, response_model=schemas.Task)
def create_task(task: schemas.TaskCreator, current_user: models.UserModel= Depends(get_current_user), db: Session = Depends(get_db)):
    new_task = crud.tasks.create_task(task, current_user.id, db)
    if new_task is None:
        raise HTTPException(status_code=400, detail=f"Task creation was unsuccessful")
    return new_task

@router.put("/{id}", status_code=200, response_model=schemas.Task)
def put_task(id: int,  task_data: schemas.TaskCreator, current_user: models.UserModel = Depends(get_current_user), db: Session = Depends(get_db)):
    task = crud.tasks.update_task(id, task_data.model_dump(), current_user.id,  db)
    if task is None:
        raise HTTPException(status_code=404, detail=f"There is not task with id = {id}")
    return task


@router.patch("/{id}", status_code=200, response_model=schemas.Task)
def patch_task(id: int, task_data: schemas.TaskUpdater, current_user: models.UserModel = Depends(get_current_user), db: Session = Depends(get_db)):
    task = crud.tasks.update_task(id, task_data.model_dump(exclude_unset=True), current_user.id, db)
    if task is None:
        raise HTTPException(status_code=404, detail=f"There is not task with id = {id}")
    return task
    
@router.delete("/{id}", status_code=204)
def delete_task(id: int, current_user: models.UserModel = Depends(get_current_user), db: Session = Depends(get_db)):
    deletionIsSuccessful = crud.tasks.delete_task(id, current_user.id, db)
    if deletionIsSuccessful is None:
        raise HTTPException(status_code=404, detail=f"There is not task with id = {id}")
    
