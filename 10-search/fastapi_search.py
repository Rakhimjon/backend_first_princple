"""
10 production: FastAPI + TinySearch.
- POST /docs -> indeksga qo'sh.
- GET /search?q= -> reyting bilan.
Realda TinySearch o'rniga Elasticsearch/Postgres-FTS, qoida bir xil.
"""

from typing import Optional
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from raw_search import TinySearch

app = FastAPI(title="10-search-production")
idx = TinySearch()
idx.add("Olma pishdi, olma shirin. Backend darsi.")
idx.add("Kubernetes va Docker konteyner darsi.")


class DocIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: StrictStr = Field(min_length=2, max_length=2000)


@app.post("/docs", status_code=201)
def add_doc(d: DocIn):
    did = idx.add(d.text)
    return {"id": did}


@app.get("/search")
def search(q: Optional[str] = None):
    if not q or not q.strip():
        from fastapi import HTTPException
        raise HTTPException(422, "q bo'sh bo'lmasligi shart (?q=olma)")
    return {"results": idx.search(q)}


@app.get("/health")
def health():
    return {"status": "ok", "docs": len(idx.docs), "terms": len(idx.index)}
