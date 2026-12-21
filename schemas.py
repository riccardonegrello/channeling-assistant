from pydantic import BaseModel


class PaperResponse(BaseModel):
    id: str
    title: str
    authors: list[str]
    abstract: str
    published: str
    category: str | None = None
    journal: str | None = None
    doi: str | None = None
    pdf_url: str