from fastapi import FastAPI, Request, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import shutil
import os
from database import SessionLocal, engine
import models
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
import io

models.Base.metadata.create_all(bind=engine)

app = FastAPI()


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

templates = Jinja2Templates(directory="templates")


# -------------------- HOME PAGE --------------------
@app.get("/", response_class=HTMLResponse)
def profile_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={}
    )


# -------------------- CREATE PROFILE --------------------
@app.post("/update-profile")
def update_profile(
    name: str = Form(...),
    email: str = Form(...),
    image: UploadFile = File(...)
):
    db = SessionLocal()

    image_folder = os.path.join(BASE_DIR, "static", "images")
    os.makedirs(image_folder, exist_ok=True)

    file_path = os.path.join(image_folder, image.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    db_path = f"static/images/{image.filename}"

    profile = models.Profile(name=name, email=email, image=db_path)
    db.add(profile)
    db.commit()
    db.close()

    return RedirectResponse(url="/profiles", status_code=303)


# -------------------- LIST PROFILES --------------------
@app.get("/profiles", response_class=HTMLResponse)
def list_profiles(request: Request):
    db = SessionLocal()
    profiles = db.query(models.Profile).all()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="list.html",
        context={"profiles": profiles}
    )


# -------------------- EDIT FORM --------------------
@app.get("/edit/{id}", response_class=HTMLResponse)
def edit_profile_form(request: Request, id: int):
    db = SessionLocal()
    profile = db.query(models.Profile).filter(models.Profile.id == id).first()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="edit.html",
        context={"profile": profile}
    )


# -------------------- UPDATE PROFILE --------------------
@app.post("/edit-profile/{id}")
def edit_profile(
    id: int,
    name: str = Form(...),
    email: str = Form(...),
    image: UploadFile = File(None)
):
    db = SessionLocal()
    profile = db.query(models.Profile).filter(models.Profile.id == id).first()

    profile.name = name
    profile.email = email

    if image and image.filename:
        image_folder = os.path.join(BASE_DIR, "static", "images")
        os.makedirs(image_folder, exist_ok=True)

        file_path = os.path.join(image_folder, image.filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)

        profile.image = f"static/images/{image.filename}"

    db.commit()
    db.close()

    return RedirectResponse(url="/profiles", status_code=303)


# -------------------- DELETE PROFILE --------------------
@app.get("/delete/{id}")
def delete_profile(id: int):
    db = SessionLocal()
    profile = db.query(models.Profile).filter(models.Profile.id == id).first()

    if profile:
        db.delete(profile)
        db.commit()

    db.close()

    return RedirectResponse(url="/profiles", status_code=303)

# -------------------- EXPORT TO EXCEL --------------------
@app.get("/export")
def export_profiles():
    db = SessionLocal()
    profiles = db.query(models.Profile).all()
    db.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Profiles"

    ws.append(["ID", "Name", "Email", "Image"])

  
    for p in profiles:
        ws.append([p.id, p.name, p.email, p.image])


    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)

    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=profiles.xlsx"
        }
    )