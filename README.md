# AI Job Hunter

**AI-powered job search assistant built with Python**

AI Job Hunter is a personal automation project designed to simplify the job search process. It collects vacancies, extracts relevant information, analyzes job requirements with AI, and evaluates potential matches against configurable candidate preferences.

> **Project status:** Work in Progress  
> This project is actively developed. Features, integrations, and filtering logic may evolve.

## Highlights

- Automated vacancy collection from HeadHunter (HH.ru)
- Browser automation with Playwright
- Extraction of job descriptions, skills, and employment conditions
- AI-assisted vacancy analysis using GigaChat
- Configurable candidate preference evaluation
- Rule-based filtering for more consistent results
- Automated tests for core analysis and filtering logic

## Tech Stack

- **Python 3.12**
- Playwright
- GigaChat API
- HTTPX
- JSON
- unittest

## Project Structure

```text
ai_job_hunter/
├── core/               # Vacancy analysis and filtering logic
├── sources/            # Vacancy source integrations
├── .env.example        # Example environment configuration
├── .gitignore
├── config.py           # Application configuration
├── main.py             # Main application entry point
├── check_vacancies.py  # Vacancy checking utilities
├── hh_auth.py          # HeadHunter authentication
├── requirements.txt
└── README.md
```

## How It Works

1. Collects job vacancies from HeadHunter.
2. Extracts relevant vacancy information.
3. Sends selected vacancy data for AI-assisted analysis.
4. Applies configurable rules and candidate preferences.
5. Helps identify potentially relevant job opportunities.

The results are intended to support decision-making, not replace human review.

## Getting Started

### Requirements

- Python 3.12
- pip
- A GigaChat API credential
- A supported browser installation for Playwright

### Installation

Clone the repository:

```bash
git clone https://github.com/cleancode-nadya/ai_job_hunter.git
cd ai_job_hunter
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it.

**macOS / Linux:**

```bash
source .venv/bin/activate
```

**Windows:**

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install the Playwright browser required by the project:

```bash
python -m playwright install chromium
```

### Configuration

Create a local `.env` file using the example configuration:

```bash
cp .env.example .env
```

Add your own credentials:

```env
GIGACHAT_AUTH_KEY=your_gigachat_auth_key
```

Never commit real API credentials, browser session files, cookies, or personal data.

### Running

Start the application using the project's entry point:

```bash
python main.py
```

Depending on the current configuration, additional authentication or setup may be required.

## Testing

Run the automated test suite:

```bash
python -m unittest discover -s core -p 'test_*.py' -v
```

The project includes tests for vacancy analysis, filtering, and decision logic.

## Roadmap

- [x] Initial HeadHunter vacancy collection
- [x] AI-assisted vacancy analysis
- [x] Rule-based filtering
- [x] Initial automated tests
- [ ] Improve vacancy data extraction
- [ ] Expand supported vacancy sources
- [ ] Improve error handling and analysis reliability
- [ ] Add persistent storage
- [ ] Develop a user-friendly interface

## Limitations

- Vacancy collection may depend on external website structure and availability.
- AI-generated analysis can be inaccurate and should be reviewed.
- Filtering results depend on configured preferences and available vacancy data.
- The project does not automatically submit job applications.

## Disclaimer

This is an independent personal development project and is not affiliated with HeadHunter or GigaChat.

All vacancy information and AI-generated assessments should be independently verified.

## Author

**Nadezhda Sikorskaia**  
Junior Python Developer

GitHub: [@cleancode-nadya](https://github.com/cleancode-nadya)

---

*Built as a hands-on project exploring Python automation, browser interaction, API integration, and AI-assisted data analysis.*
