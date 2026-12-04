# Airflights

[![CI](https://github.com/ramilabd/airflights/actions/workflows/python-ci.yml/badge.svg?branch=refactor%2Fmodernize-airflights)](https://github.com/ramilabd/airflights/actions/workflows/python-ci.yml?query=branch%3Arefactor%2Fmodernize-airflights)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A Flask REST API for exploring flight offers from Aviasales partner-search XML responses.

The project was originally created as a solution to the [Aviasales backend Python test assignment](https://github.com/Hexlet/ru-test-assignments/tree/main/backend/python/aviasales). It covers three tasks from the assignment:

- list flight options between airports;
- identify and rank the cheapest, most expensive, fastest, longest and balanced options;
- compare two search responses and explain which offers, schedules and fare conditions changed.

## Tech stack

- Python 3.12+
- Flask and Flask-RESTful
- lxml for secure XML parsing
- pytest and pytest-cov
- Ruff
- Docker and Docker Compose

## Quick start

### Run locally with Poetry

```bash
git clone https://github.com/ramilabd/airflights.git
cd airflights

poetry lock
poetry install --with dev
poetry run python -m airflights.app
```

The API is available at [http://localhost:5000](http://localhost:5000).

### Run with Docker

```bash
docker compose up --build
```

The API is available at [http://localhost:8000](http://localhost:8000).

## API

All API endpoints use HTTP GET and return JSON. The home page returns HTML, while `/docs` redirects to this repository.

| Endpoint | Description |
| --- | --- |
| `/` | Project landing page |
| `/docs` | Redirect to this repository |
| `/all_flights` | All offers from the round-trip search file |
| `/all_routes` | Unique airport routes represented by the offers |
| `/all_flights/sorted_by_direction/{source}/{destination}` | Offers for an airport pair |
| `/all_flights/sorted_by_price/{source}/{destination}?order=asc` | Offers ordered by total price |
| `/all_flights/sorted_by_time/{source}/{destination}?order=asc` | Offers ordered by total travel time |
| `/all_flights/optimal_routes/{source}/{destination}` | Balanced offers ranked by combined price and time positions |
| `/compare_searches` | Compare the two bundled partner-search responses |

Airport codes use the three-letter IATA format, for example `DXB` and `BKK`. The optional `order` query parameter accepts `asc` (default) or `desc`.

### Compare two searches

`GET /compare_searches` compares the bundled files:

- `airflights/data/RS_Via-3.xml` — search with onward and return itineraries;
- `airflights/data/RS_ViaOW.xml` — one-way search.

The comparison response contains:

- `summary` — counts before and after, plus added, removed, changed and unchanged offers;
- `added` — offers found only in the second search;
- `removed` — offers found only in the first search;
- `changed` — matched outbound offers with a list of changed fields;
- `unchanged` — matched offers with no detected changes.

Offers are matched by the ordered sequence of outbound airport pairs. This intentionally allows a round-trip offer to match a one-way offer: the presence or absence of the return itinerary is then reported as a change, rather than incorrectly classifying both offers as unrelated. Schedule, booking class, fare basis, ticket type, warnings and passenger fare breakdowns are compared separately.

The summary counts are calculated from the XML files at runtime; they are not hard-coded.

## Project structure

```text
airflights/
├── data/                   # Partner XML search responses
├── templates/              # Flask landing page
├── app.py                  # HTTP resources and routes
├── auxiliary_func.py       # Shared helpers for the legacy API
├── comparison.py           # Search-result comparison
├── data_analysis.py        # Filtering, sorting and route ranking
├── itinerary_parser.py     # Parsing complete onward/return itineraries
└── parser_xml.py           # XML loader used by the legacy API

tests/
├── func_tests/
└── unit_tests/
```

## Development

Run tests and static checks:

```bash
poetry run pytest --cov=airflights --cov-report=term-missing
poetry run ruff check airflights tests
```

GitHub Actions runs the checks on Python 3.12 for pushes to the main development branches and pull requests to `main`.

## Notes on source data

The supplied XML timestamps do not contain UTC offsets or airport time-zone identifiers. The application preserves the source timestamps and does not invent time-zone conversions. Any elapsed-time calculation based on these values should therefore be interpreted in the context of the partner data's timestamp convention.

## License

Distributed under the MIT License. See [LICENSE](LICENSE).
