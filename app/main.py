from fastapi import FastAPI, Depends, HTTPException, Request, Form, Cookie, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from . import database, models, crud, schemas 
from typing import Optional

app = FastAPI(title="Repair Service")

# Подключаем статику
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# Зависимость для БД
def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
def startup():
    models.Base.metadata.create_all(bind=database.engine)
    db = database.SessionLocal()
    try:
        if not db.query(models.User).first():
            # Пользователи
            db.add(models.User(id=1, username="Диспетчер (Иван)", role="dispatcher"))
            db.add(models.User(id=2, username="Мастер (Петр)", role="master"))
            db.add(models.User(id=3, username="Мастер (Сидор)", role="master"))
            
            # Несколько заявок для проверки
            db.add(models.Request(clientName="Алексей", phone="111", address="ул. Ленина 1", problemText="Сломался замок", status="new"))
            db.add(models.Request(clientName="Мария", phone="222", address="ул. Мира 5", problemText="Течет батарея", status="new"))
            
            db.commit()
    finally:
        db.close()

# --- СТРАНИЦЫ (UI) ---

@app.get("/", response_class=HTMLResponse)
def index(request: Request, user_id: Optional[str] = Cookie(None), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first() if user_id else None
    all_users = db.query(models.User).all()
    return templates.TemplateResponse("index.html", {"request": request, "user": user, "all_users": all_users})

@app.get("/request/new", response_class=HTMLResponse)
def new_request_form(request: Request):
    return templates.TemplateResponse("create_request.html", {"request": request})

@app.get("/dispatcher", response_class=HTMLResponse)
def dispatcher_panel(request: Request, status: Optional[str] = None, user_id: str = Cookie(None), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user or user.role != "dispatcher":
        return RedirectResponse(url="/?error=access_denied", status_code=303)
    
    reqs = crud.get_requests(db, status)
    masters = db.query(models.User).filter(models.User.role == "master").all()
    return templates.TemplateResponse("dispatcher.html", {"request": request, "requests": reqs, "masters": masters, "user": user})

@app.get("/master", response_class=HTMLResponse)
def master_panel(request: Request, user_id: str = Cookie(None), db: Session = Depends(get_db)):
    if not user_id:
        return RedirectResponse(url="/?error=not_logged_in", status_code=303)
    
    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    if not user or user.role != "master":
        return RedirectResponse(url="/?error=access_denied", status_code=303)
    
    # Ищем заявки, где assignedTo совпадает с ID текущего мастера (int)
    reqs = db.query(models.Request).filter(models.Request.assignedTo == int(user.id)).all()
    
    return templates.TemplateResponse("master.html", {
        "request": request, 
        "requests": reqs, 
        "user": user
    })

# --- ЛОГИКА (POST запросы) ---

@app.post("/request/new")
def submit_request(
    clientName: str = Form(...), phone: str = Form(...), 
    address: str = Form(...), problemText: str = Form(...),
    db: Session = Depends(get_db)
):
    crud.create_request(db, schemas.RequestCreate(
        clientName=clientName, phone=phone, address=address, problemText=problemText
    ))
    return RedirectResponse(url="/request/new?success=1", status_code=303)

@app.post("/api/requests/{req_id}/assign")
def assign_master(req_id: int, master_id: int = Form(...), db: Session = Depends(get_db)):
    crud.assign_request(db, req_id, master_id)
    return RedirectResponse(url="/dispatcher", status_code=303)

@app.post("/api/requests/{req_id}/cancel")
def cancel_req(req_id: int, db: Session = Depends(get_db)):
    crud.cancel_request(db, req_id)
    return RedirectResponse(url="/dispatcher", status_code=303)

@app.post("/api/requests/{req_id}/take_ui")
def take_req_ui(req_id: int, user_id: str = Cookie(None), db: Session = Depends(get_db)):
    if not user_id: raise HTTPException(status_code=401)
    crud.take_request_atomic(db, req_id, int(user_id))
    return RedirectResponse(url="/master", status_code=303)

@app.post("/api/requests/{req_id}/complete")
def complete_req(req_id: int, db: Session = Depends(get_db)):
    crud.complete_request(db, req_id)
    return RedirectResponse(url="/master", status_code=303)

# Эндпоинт специально для проверки гонки (возвращает JSON)
@app.post("/api/requests/{req_id}/take")
def take_req_json(req_id: int, user_id: int, db: Session = Depends(get_db)):
    success = crud.take_request_atomic(db, req_id, user_id)
    if not success:
        raise HTTPException(status_code=409, detail="Conflict: Already taken")
    return {"status": "ok"}

# --- АВТОРИЗАЦИЯ ---

@app.get("/auth/login/{u_id}")
def login(u_id: int, response: Response):
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="user_id", value=str(u_id), path="/")
    return response

@app.get("/auth/logout")
def logout(response: Response):
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("user_id", path="/")
    return response