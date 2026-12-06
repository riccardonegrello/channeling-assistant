from pathlib import Path
import parser
import json
from fastapi import FastAPI, Request, HTTPException, status # to create a fastapi app and to handle requests
from fastapi.exceptions import RequestValidationError #handle validation errors
from fastapi.responses import JSONResponse # to handle JSON response
from fastapi.responses import HTMLResponse # to add html response to the endpoint
from fastapi.staticfiles import StaticFiles 
from fastapi.templating import Jinja2Templates # to use jinja2 to handle html responses
from starlette.exceptions import HTTPException as StarletteHTTPException #FastAPI is based on Starlette for error handling

app = FastAPI()
app.mount("/files", StaticFiles(directory="papers"), name="files")

PAPERS_FOLDER = Path("papers")
JSON_PATH = Path("arxiv_info_paper.json")


def get_papers() -> dict:
    if JSON_PATH.exists() and JSON_PATH.stat().st_size > 0:
        archivio = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    else:
        archivio = {}

    trovati_su_disco = {f.stem.partition("v")[0] for f in PAPERS_FOLDER.glob("*.pdf")}
    da_scaricare = trovati_su_disco - archivio.keys()

    if da_scaricare:
        parser.parse_arxiv(",".join(sorted(da_scaricare)), str(JSON_PATH))
        archivio = json.loads(JSON_PATH.read_text(encoding="utf-8"))

    return archivio


@app.get("/")
@app.get("/papers")
def home():
    return get_papers()





# templates = Jinja2Templates(directory="templates")


# using_html_response = True
# using_jinja2_templates = not using_html_response

# if using_html_response:
#     #decorator to define a route for the root endpoint
#     @app.get("/", response_class=HTMLResponse, include_in_schema=False) #to hide the directory from the docs we can use include_in_schema=False
#     @app.get("/papers", response_class=HTMLResponse, include_in_schema=False) #we want to return html response for this endpoint as well we can stack decorators to def
#     def home(request: Request):
#         return f"<h1>{papers[0]['title']}</h1>"

# elif using_jinja2_templates:
#     @app.get("/", include_in_schema=False, name="home")
#     @app.get("/papers", include_in_schema=False, name="papers")
#     def home(request: Request):
#         return templates.TemplateResponse(request, "home.html", {"papers": papers, "title": "Home"})


# @app.get("/api/papers") #this will consume the API
# def get_papers():
#     return papers

# @app.get("/papers/{paper_id}", include_in_schema = False) #fronted for people looking into the site
# def paper_page(request: Request, paper_id: int):
#     for paper in papers:
#         if paper.get("id")== paper_id:
#             title = paper['title'][:50]
#             return templates.TemplateResponse(request, "paper.html", {"paper": paper, "title": title})
#     # return {"error": {"post not found"}} #because otherwise we would get code 200 which means "OK" but it's not
#     raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")


# @app.exception_handler(StarletteHTTPException)
# def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
#     message = (
#         exception.detail
#         if exception.detail
#         else "An error occurred. Please check your request and try again."
#     )

#     if request.url.path.startswith("/api"):
#         return JSONResponse(
#             status_code=exception.status_code,
#             content={"detail": message},
#         )

#     return templates.TemplateResponse(
#         request,
#         "error.html",
#         {
#             "status_code": exception.status_code,
#             "title": exception.status_code,
#             "message": message,
#         },
#         status_code=exception.status_code,
#     )


# @app.exception_handler(RequestValidationError)
# def validation_exception_handler(request: Request, exception: RequestValidationError):
#     if request.url.path.startswith("/api"):
#         return JSONResponse(
#             status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
#             content={"detail": exception.errors()},
#         )

#     return templates.TemplateResponse(
#         request,
#         "error.html",
#         {
#             "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
#             "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
#             "message": "Invalid request. Please check your input and try again.",
#         },
#         status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
#     )