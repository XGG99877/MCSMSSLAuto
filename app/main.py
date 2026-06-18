from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from .database import init_db, list_nodes
from .manager import initialize, renew_all, renew_one
from .settings import WEB_DIR, ensure_directories

app = FastAPI(title="MCSManager Auto SSL Manager")
templates = Jinja2Templates(directory=str(WEB_DIR))


@app.on_event("startup")
def startup() -> None:
    ensure_directories()
    init_db()


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request, "nodes": list_nodes()})


@app.post("/init")
def init_action():
    initialize()
    return RedirectResponse("/", status_code=303)


@app.post("/renew")
def renew_action(sync: bool = Form(False), force: bool = Form(False)):
    renew_all(sync=sync, force=force)
    return RedirectResponse("/", status_code=303)


@app.post("/nodes/{name}/renew")
def renew_node_action(name: str, sync: bool = Form(False), force: bool = Form(False)):
    renew_one(name, sync=sync, force=force)
    return RedirectResponse("/", status_code=303)


@app.get("/api/nodes")
def api_nodes():
    return [dict(row) for row in list_nodes()]
