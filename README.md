# DefectDesk

**Is a customer's car problem already a known defect?**

DefectDesk helps service teams answer this question. An employee chooses the car, describes the problem, and gets the matching official recall with its repair. A local AI agent explains the result. A person always makes the final decision.

**[Open the interactive Tableau dashboard](https://public.tableau.com/app/profile/chiranthan.gowda/viz/DefectDeskVehiclecomplaints/DefectDeskdashboard)**

![DefectDesk finds the recall for a broken coil spring](docs/screenshot.png)

## Why this is useful

Customers write "thumping sound from the rear". The official recall says "the rear coil springs may prematurely fracture". Finding the connection by hand means reading many documents. DefectDesk compares the texts, says how sure it is, and always shows its source.

## Results

I tested the system with real complaints whose owners named their recall. The recall number and the part name were hidden, and the system had to find the recall again. These 696 questions from 2025 and 2026 were kept aside and used only once, at the end.

| Method | Right recall first | In the top 3 |
|---|---|---|
| Keyword search | 54.6% | 82.2% |
| Vector search | 53.2% | 82.0% |
| Hybrid search (both together) | 56.3% | 83.0% |

The complete check also uses the car area, such as brakes or steering, and tells the employee how sure it is:

| Complete check on the 696 questions | Questions | Right defect first | In the top 3 |
|---|---|---|---|
| All | 696 | 71.4% | 94.0% |
| Level "strong match" | 142 | 99.3% | 100.0% |
| Level "possible matches" | 525 | 63.8% | 92.0% |
| Level "no known recall" | 29 | 72.4% | 100.0% |

The second table also counts a second recall with almost the same text as right, so the two tables cannot be compared directly. A fair comparison on the 965 development questions: without the car area 56.3% first and 84.1% in the top 3, with it 68.4% and 94.6%.

## Dashboard: where are problems rising?

[![Tableau dashboard with complaints per month, by car area, and rising problems](docs/dashboard.png)](https://public.tableau.com/app/profile/chiranthan.gowda/viz/DefectDeskVehiclecomplaints/DefectDeskdashboard)

The dashboard shows 34,218 complaints (motorcycles and a few vehicles that are not normal cars are left out). The lower chart compares the last 12 months with the 12 months before. It lists cars where complaints rise by 20 or more and at least half of them have no recall for that car, year and area.

One example is the Volkswagen Tiguan:

| Car area | 12 months before | Last 12 months | Without a recall in this area |
|---|---|---|---|
| Electrical system and software | 50 | 150 | 70% |
| Driver assistance | 27 | 97 | 100% |

This is a hint where to look first, not proof of a defect. More complaints can also mean that more cars were sold.

## How it works

```mermaid
flowchart LR
    P[Web page] --> A[REST API<br/>FastAPI]
    A --> C[Check<br/>car, area, words, meaning]
    A --> G[AI agent<br/>chooses tools, explains]
    C --> D[(PostgreSQL<br/>+ pgvector)]
    G --> D
    G --> L[Local language model<br/>Ollama]
    P --> E[Employee decides]
    E --> A
```

1. **SQL** keeps only the recalls for this brand, model family and year, usually about seven.
2. **Hybrid search** sorts them by shared words (PostgreSQL full text) and by meaning (vectors).
3. **The car area** moves recalls for the same area up.
4. **The level** says how sure the system is: strong match, possible matches or no known recall.
5. **The agent** can read a recall or count similar complaints. Then it writes a short explanation.
6. **The employee** approves a recall or chooses "nothing fits". The decision is saved.

### Safety

- The search chooses the recalls. The language model only explains them.
- An answer that names a recall number the search did not find is removed.
- Emails, phone numbers and vehicle numbers are hidden before a case is saved.
- The language model runs on the local computer. The page also works without it.

## Data

Public data from the US road-safety authority [NHTSA](https://www.nhtsa.gov/nhtsa-datasets-and-apis), downloaded on 27 December 2026:

- 34,598 complaints from 2020 to 2026
- 1,380 recalls from 2010 to 2026
- Brands: Audi, BMW, Mercedes-Benz, MINI, Porsche, smart, Volkswagen

Cleaning steps: different spellings of brands and models are joined ("328I" and "3 SERIES" get the same family), repeated complaints are removed, and private details are masked. The raw data is not in this repository.

## Limits

- The data comes from the USA. A match does not mean that one exact car is recalled. That needs a check of the vehicle number.
- Owners in the test already knew their recall. Real descriptions, and the choice of the car area, may be less exact.
- If the right recall is missing from the data, the system still says "strong match" in 10% of the test cases.
- The language model can explain things wrongly. In one test it connected a sunroof leak with a recall for the air conditioning drain.
- Recalls before 2010 are missing.
- This is a portfolio project, not repair advice.

## Run it yourself

You need [uv](https://docs.astral.sh/uv/), a PostgreSQL database with pgvector (for example the free plan of [Neon](https://neon.com)) and, for the explanations, [Ollama](https://ollama.com).

```bash
# 1. Install the packages
uv sync

# 2. Download the data
mkdir -p data/raw
curl -o data/raw/COMPLAINTS_RECEIVED_2020-2024.zip https://static.nhtsa.gov/odi/ffdd/cmpl/COMPLAINTS_RECEIVED_2020-2024.zip
curl -o data/raw/COMPLAINTS_RECEIVED_2025-2026.zip https://static.nhtsa.gov/odi/ffdd/cmpl/COMPLAINTS_RECEIVED_2025-2026.zip
curl -o data/raw/FLAT_RCL_POST_2010.zip https://static.nhtsa.gov/odi/ffdd/rcl/FLAT_RCL_POST_2010.zip

# 3. Save the address of your database in a file called .env
echo 'DATABASE_URL="postgresql://..."' > .env

# 4. Prepare and load the data
uv run check_db.py
uv run prepare_data.py
uv run load_data.py
uv run embed_recalls.py
uv run src/defectdesk/cases.py

# 5. Get the language model and start the page
ollama pull qwen3.5:4b
uv run uvicorn defectdesk.api:app
```

Then open http://127.0.0.1:8000. The API documentation is at http://127.0.0.1:8000/docs.

```bash
# Automatic tests
uv run pytest

# Create the CSV files for the dashboard
uv run export_dashboard.py

# Repeat the measurements on the development questions
uv run evaluation/make_questions.py
uv run evaluation/score_search.py
uv run evaluation/score_check.py
```

## Project structure

```text
prepare_data.py       clean the raw files
load_data.py          create the tables and load the data
embed_recalls.py      add a vector to every recall
export_dashboard.py   write the CSV files for the Tableau dashboard
sql/tables.sql        the database tables
src/defectdesk/
  search.py           keyword, vector and hybrid search
  check.py            car area and level
  agent.py            chooses tools and explains the result
  tools.py            read a recall, count similar complaints
  api.py, page.html   REST API and web page
  cases.py            save decisions, hide private details
evaluation/           test questions and measurements
tests/                automatic tests
```
