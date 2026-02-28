from sqlalchemy.orm import Session
from sqlalchemy import update
from . import models, schemas

def create_request(db: Session, req: schemas.RequestCreate):
    db_req = models.Request(**req.dict())
    db.add(db_req)
    db.commit()
    db.refresh(db_req)
    return db_req

def get_requests(db: Session, status: str = None):
    query = db.query(models.Request)
    if status:
        query = query.filter(models.Request.status == status)
    return query.all()

def assign_request(db: Session, req_id: int, master_id: int):
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if req:
        req.status = "assigned"
        req.assignedTo = int(master_id)  # Принудительно приводим к int
        db.commit()
        db.refresh(req)
    return req

def take_request_atomic(db: Session, req_id: int, master_id: int):
    # ATOMIC UPDATE для предотвращения гонки
    stmt = (
        update(models.Request)
        .where(models.Request.id == req_id)
        .where(models.Request.status == "assigned")
        .where(models.Request.assignedTo == master_id)
        .values(status="in_progress")
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount > 0

def complete_request(db: Session, req_id: int):
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if req and req.status == "in_progress":
        req.status = "done"
        db.commit()
        return True
    return False

def cancel_request(db: Session, req_id: int):
    req = db.query(models.Request).filter(models.Request.id == req_id).first()
    if req:
        req.status = "canceled"
        db.commit()
    return req