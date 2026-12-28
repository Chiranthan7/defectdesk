"""The REST API: every tool of DefectDesk has its own address."""

from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from ollama import ResponseError
from pydantic import BaseModel, Field

from defectdesk.agent import run_agent
from defectdesk.areas import AREAS
from defectdesk.cars import list_brands, list_families, list_years
from defectdesk.cases import save_case
from defectdesk.check import check_problem
from defectdesk.db import connect
from defectdesk.search import hybrid_search
from defectdesk.tools import read_recall, similar_complaints

app = FastAPI(title="DefectDesk", description="Checks if a customer's car problem is a known defect.")


class Choice(BaseModel):
    """One line in a dropdown: the value for the database and the name for people."""

    value: str
    label: str


class Problem(BaseModel):
    """What the employee enters on the page."""

    make: str
    family: str
    year: int
    areas: list[str] = []
    problem: str = Field(min_length=10, max_length=3000)


class Case(Problem):
    """The decision of the employee."""

    level: str
    decision: Literal["approved", "nothing fits"]
    recall_id: str | None = None
    note: str = Field(default="", max_length=1000)


def database():
    """Open a connection for one request and close it afterwards."""
    with connect() as conn:
        yield conn


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(Path(__file__).with_name("page.html"))


@app.get("/brands")
def brands(conn=Depends(database)) -> list[Choice]:
    """First dropdown."""
    return list_brands(conn)


@app.get("/families")
def families(make: str, conn=Depends(database)) -> list[Choice]:
    """Second dropdown: the model families of one brand."""
    return list_families(conn, make)


@app.get("/years")
def years(make: str, family: str, conn=Depends(database)) -> list[int]:
    """Third dropdown: the years of one model family."""
    return list_years(conn, make, family)


@app.get("/areas")
def areas() -> list[str]:
    """Fourth dropdown: the area of the car."""
    return list(AREAS)


@app.post("/check")
def check(problem: Problem, conn=Depends(database)):
    """Compare the problem with the official recalls and say how sure we are."""
    result = check_problem(conn, problem.make, problem.family, problem.year, problem.problem, problem.areas)
    recalls = [{**read_recall(conn, r["id"]), "same_area": r["same_area"]} for r in result["recalls"]]
    return {"level": result["level"], "recalls": recalls}


@app.post("/explain")
def explain(problem: Problem, conn=Depends(database)):
    """Let the agent choose its tools and explain the result. This can take a while."""
    try:
        return run_agent(conn, problem.make, problem.family, problem.year, problem.problem, problem.areas)
    except (ConnectionError, ResponseError) as error:
        raise HTTPException(status_code=503, detail="The language model is not running.") from error


@app.post("/cases", status_code=201)
def cases(case: Case, conn=Depends(database)):
    """Save the decision of the employee."""
    if case.decision == "approved" and (not case.recall_id or read_recall(conn, case.recall_id) is None):
        raise HTTPException(status_code=422, detail="An approved case needs an existing recall.")
    return {"id": save_case(conn, case.model_dump())}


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
