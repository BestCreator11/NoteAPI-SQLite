import os
import asyncio
import logging
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import db

logger = logging.getLogger("uvicorn.error")

app = FastAPI()
BASE_DIR = os.path.dirname(__file__)

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Монтируем static (css, js, favicon и т.д.)
static_dir = os.path.join(BASE_DIR, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.on_event("startup")
async def startup_event():
    # Инициализация БД (в отдельном потоке)
    await asyncio.to_thread(db.init_db)
    logger.info("DB initialized (or already existed)")


@app.get("/", response_class=RedirectResponse)
async def root():
    return RedirectResponse(url="/home/page", status_code=302)


@app.get("/home/page", response_class=HTMLResponse)
async def home_page(request: Request):
    notes = await asyncio.to_thread(db.get_all_notes)
    return templates.TemplateResponse("index.html", {"request": request, "notes": notes})


@app.get("/home/page/add", response_class=HTMLResponse)
async def show_add_form(request: Request):
    return templates.TemplateResponse("add_note.html", {"request": request})


@app.post("/home/page/add")
async def add_note(request: Request, content: str = Form(...)):
    new_id = await asyncio.to_thread(db.add_note, content)
    redirect_url = request.url_for("show_note_by_id", note_id=new_id)
    logger.info("Created note id=%s; redirecting to %s", new_id, redirect_url)
    return RedirectResponse(url=redirect_url, status_code=303)


@app.post("/home/page/delete/{note_id}")
async def delete_note(request: Request, note_id: int):
    deleted = await asyncio.to_thread(db.delete_note, note_id)
    if deleted:
        redirect_url = request.url_for("home_page")
        logger.info("Deleted note id=%s; redirecting to %s", note_id, redirect_url)
        return RedirectResponse(url=redirect_url, status_code=303)
    raise HTTPException(status_code=404, detail="Заметка не найдена")


@app.get("/home/page/edit/{note_id}", response_class=HTMLResponse)
async def show_edit_form(request: Request, note_id: int):
    note = await asyncio.to_thread(db.get_note, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Заметка не найдена")
    return templates.TemplateResponse("edit_note.html", {"request": request, "note_id": note_id, "note": note})


@app.post("/home/page/edit/{note_id}")
async def edit_note(request: Request, note_id: int, content: str = Form(...)):
    updated = await asyncio.to_thread(db.update_note, note_id, content)
    if updated:
        redirect_url = request.url_for("show_note_by_id", note_id=note_id)
        logger.info("Updated note id=%s; redirecting to %s", note_id, redirect_url)
        return RedirectResponse(url=redirect_url, status_code=303)
    raise HTTPException(status_code=404, detail="Заметка не найдена")


@app.get("/home/page/show/{note_id}", response_class=HTMLResponse)
async def show_note_by_id(request: Request, note_id: int):
    note = await asyncio.to_thread(db.get_note, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Заметка не найдена")
    return templates.TemplateResponse("show_note.html", {"request": request, "note_id": note_id, "note": note})


@app.get("/favicon.ico")
async def favicon():
    path = os.path.join(static_dir, "favicon.ico")
    if os.path.exists(path):
        return FileResponse(path)
    # нет favicon — возвращаем 204 No Content
    return FileResponse(os.path.join(static_dir), status_code=204)