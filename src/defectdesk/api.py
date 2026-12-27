"""The REST API: every tool of DefectDesk has its own address."""

from fastapi import Depends, FastAPI, HTTPException, Query

from defectdesk.cars import list_brands, list_families, list_years
from defectdesk.db import connect
from defectdesk.search import hybrid_search
from defectdesk.tools import read_recall, similar_complaints

app = FastAPI(title="DefectDesk", description="Checks if a customer's car problem is a known defect.")


def database():
    """Open a connection for one request and close it afterwards."""
    with connect() as conn:
        yield conn


@app.get("/brands")
def brands(conn=Depends(database)) -> list[str]:
    """First dropdown."""
    return list_brands(conn)


@app.get("/families")
def families(make: str, conn=Depends(database)) -> list[str]:
    """Second dropdown: the model families of one brand."""
    return list_families(conn, make)


@app.get("/years")
def years(make: str, family: str, conn=Depends(database)) -> list[int]:
    """Third dropdown: the years of one model family."""
    return list_years(conn, make, family)


@app.get("/search")
def search(
    make: str,
    family: str,
    year: int,
    problem: str = Query(min_length=10, max_length=3000),
    limit: int = Query(default=3, ge=1, le=10),
    conn=Depends(database),
):
    """The best recalls for this car and this problem."""
    rows = hybrid_search(conn, make, family, year, problem, limit=limit)
    return [{"id": row[0], "parts": row[1], "defect": row[2], "score": round(row[3], 4)} for row in rows]


@app.get("/recalls/{recall_id}")
def recall(recall_id: str, conn=Depends(database)):
    """Everything about one recall."""
    found = read_recall(conn, recall_id)
    if found is None:
        raise HTTPException(status_code=404, detail="This recall does not exist.")
    return found


@app.get("/complaints/similar")
def similar(make: str, family: str, words: str = Query(min_length=3, max_length=60), conn=Depends(database)):
    """How many owners wrote about the same problem."""
    return similar_complaints(conn, make, family, words)
