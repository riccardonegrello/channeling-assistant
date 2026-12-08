from pathlib import Path
import arxiv_parser
from schemas import PaperResponse #importa lo schema Pydantic per validare l'output JSON
import json
from fastapi import FastAPI, Request, HTTPException, status # to create a fastapi app and to handle requests
from fastapi.exceptions import RequestValidationError #handle validation errors
from fastapi.responses import JSONResponse # to handle JSON response
from fastapi.responses import HTMLResponse # to add html response to the endpoint
from fastapi.staticfiles import StaticFiles 
from fastapi.templating import Jinja2Templates # to use jinja2 to handle html responses
from starlette.exceptions import HTTPException as StarletteHTTPException #FastAPI is based on Starlette for error handling

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
PAPERS_FOLDER = BASE_DIR / "papers"
JSON_PATH = BASE_DIR / "arxiv_info_paper.json"

app.mount("/files", StaticFiles(directory=str(PAPERS_FOLDER)), name="files")

def get_papers() -> dict:
    if JSON_PATH.exists() and JSON_PATH.stat().st_size > 0:
        archivio = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    else:
        archivio = {}

    trovati_su_disco = {f.stem.partition("v")[0] for f in PAPERS_FOLDER.glob("*.pdf")}
    da_scaricare = trovati_su_disco - archivio.keys()

    if da_scaricare:
        arxiv_parser.parse_arxiv(",".join(sorted(da_scaricare)), str(JSON_PATH))
        archivio = json.loads(JSON_PATH.read_text(encoding="utf-8"))

    return archivio


@app.get("/", response_model=dict[str, PaperResponse])
@app.get("/papers", response_model=dict[str, PaperResponse])
def home():
    return get_papers()


@app.get("/papers/{paper_id}", response_model=PaperResponse) 
def paper_page(paper_id: str):
    base_id = paper_id.partition("v")[0] #Normalizza l'ID (es. "2405.11302v3" -> "2405.11302") per trovare la chiave nel dizionario
    archivio = get_papers()
    if base_id in archivio:
        return archivio[base_id]
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")

@app.exception_handler(StarletteHTTPException)
def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "path": request.url.path},
    )