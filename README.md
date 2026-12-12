
# AI Job Hunter

**AI-powered job search assistant for Python developers.**

AI Job Hunter is a personal Python project designed to automate parts of the job search process: collecting vacancies, analyzing job requirements, evaluating compatibility with candidate preferences, and helping identify relevant opportunities.

🚧 **Project status: Work in Progress**

The application is under active development. Some features, filters, and integrations may change.

## Features

- Collects job vacancies from HeadHunter (HH.ru) using Playwright.
- Searches for Python-related positions.
- Extracts vacancy details, skills, and employment conditions.
- Uses GigaChat to analyze vacancy descriptions.
- Evaluates vacancies against configurable candidate preferences.
- Applies rule-based filtering to improve decision consistency.
- Includes automated tests for analysis and filtering logic.

## Tech Stack

- Python
- Playwright
- GigaChat API
- JSON
- Pytest / unittest

## Project Structure

```text
ai_job_hunter/
├── core/
│   ├── analyzer.py
│   ├── filters.py
│   └── test_*.py
├── sources/
│   └── hh.py
├── .env.example
├── .gitignore
├── config.py
├── main.py
├── check_vacancies.py
├── hh_auth.py
└── test_*.py
```

## How It Works

1. Collects vacancies from HeadHunter.
2. Extracts relevant information from vacancy pages.
3. Sends vacancy data for AI-assisted analysis.
4. Evaluates results using deterministic filtering rules.
5. Identifies vacancies that may match candidate preferences.

## Configuration

Create a `.env` file in the project root based on `.env.example`.

Add your own GigaChat API credentials:

```env
GIGACHAT_AUTH_KEY=your_gigachat_auth_key
```

Never commit real API credentials, session files, or personal data.

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/ai_job_hunter.git
cd ai_job_hunter
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install project dependencies and Playwright browser binaries according to the project setup.

## Development

The project is currently intended for local development and experimentation.

Automated tests are used to validate vacancy analysis, filtering, and decision logic.

## Roadmap

- [x] Initial HeadHunter vacancy collection
- [x] AI-assisted vacancy analysis
- [x] Rule-based filtering
- [x] Initial automated tests
- [ ] Improve vacancy data extraction
- [ ] Expand vacancy source integrations
- [ ] Improve analysis reliability and error handling
- [ ] Add persistent storage
- [ ] Develop a user-friendly interface

## Disclaimer

This project is a personal development project and is not affiliated with HeadHunter or GigaChat.

It is not a fully autonomous job application system. Vacancy collection and analysis are under development, and results require human verification.

## Author

Python Developer — Junior

GitHub: https://github.com/cleancode-nadya
