# India Budget Meal Planner

Plans a week of meals for a household within a weekly grocery budget, and builds the shopping list to go with it. Kerala is the first supported region.

## Features

- 7-day plan for breakfast, lunch and dinner, or only the meals you choose
- Grocery cost kept within your weekly budget (₹)
- Veg, Egg and Non-Veg diets, with veg-only days and foods to skip
- Balanced, High-Protein and Lighter-Rice plate options
- Meal swaps and optional protein add-ons
- Grocery list that accounts for what is already in your pantry, with a WhatsApp-ready text version

## Tech stack

- **Backend:** Python, FastAPI, Pydantic
- **Frontend:** React, Vite, Tailwind CSS
- **Data:** JSON files for each region

## Project structure

```
backend/
  app/        API routes, planning engine, schemas and data providers
  data/       Meals, ingredients and settings by region
  tests/      Backend tests
frontend/
  src/        React app
```

## Getting started

You need Python 3 and Node.js.

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at http://localhost:8000, with interactive docs at http://localhost:8000/docs.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### Tests

```bash
cd backend
python -m pytest
```

## API

All routes except `/health` start with `/api/v1`.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health` | Health check |
| GET | `/regions` | List regions |
| GET | `/meals/{region}` | List a region's meals |
| GET | `/pantry/{region}` | List common pantry items |
| POST | `/budget-range` | Get budget limits for a household |
| POST | `/plan` | Create a weekly plan |
| POST | `/swap` | Swap one meal |
| POST | `/boost` | Set protein add-ons |

## Status

Early MVP, under active development.
