# StudioAI -- AI Product Image Generator

StudioAI is a web-based AI product-image concept generator built with
**FastAPI, Python, MySQL, HTML, CSS, and JavaScript**. Users can create
an account, submit product details, choose visual settings, and track
image-generation jobs.

> **Project status:** Source code is available on GitHub. This README
> describes the current repository implementation; a public production
> deployment is not yet configured.

## Features

-   User registration and login
-   Password hashing and JWT-based authentication
-   Product image job submission
-   Product name and description input
-   Category, visual theme, lighting style, and aspect-ratio options
-   Background job processing with status tracking
-   Generation history retrieval and deletion
-   FastAPI health-check endpoint
-   AI-assisted prompt enhancement using Google Gemini, with OpenAI and
    Pollinations text fallbacks in the current service code

## Tech Stack

  Layer                                            Technology
  ------------------------------------------------ -----------------------------------
  Backend                                          Python, FastAPI, Uvicorn
  Database                                         MySQL
  AI prompt enhancement                            Google Gemini API
  Prompt fallback providers                        OpenAI API, Pollinations text API
  Image URL provider in current `/generate` flow   Pollinations
  Frontend                                         HTML, CSS, JavaScript
  Authentication                                   JWT, Passlib/Bcrypt

## How the current generation flow works

1.  The user submits product details and visual preferences.
2.  FastAPI creates a job record in MySQL.
3.  A background task enhances the prompt using the configured
    text-generation provider.
4.  The current job-processing function constructs a Pollinations image
    URL and saves it with the completed job.
5.  The frontend can poll the job endpoint and display the result.

**Implementation note:** Although `ai_service.py` contains Gemini Imagen
and DALL·E image-provider functions, the current `/generate` background
task in `main.py` builds a Pollinations image URL directly. It does not
currently call the `generate_final_image()` provider chain. The README
intentionally documents the code path that is currently wired into the
API.

## Repository structure

``` text
studioAi/
├── main.py             # FastAPI app, authentication and generation endpoints
├── ai_service.py       # Prompt enhancement and image-provider helper functions
├── auth.py             # Password hashing and JWT utilities
├── database.py         # MySQL connection helper
├── index.html          # Main frontend page
├── login.html          # Login/register interface
├── script.js           # Frontend interactions and API calls
├── style.css           # Frontend styles
├── requirements.txt    # Python dependencies
└── README.md
```

## Run locally

### 1. Clone the repository

``` bash
git clone https://github.com/surajgupta130906/studioAi.git
cd studioAi
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

``` powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

``` bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root. Do not commit this file.

``` env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=1098
DB_NAME=content_engine

GEMINI_API_KEY=AQ.Ab8RN6KizY8eX1UbGqhmx8GIBbXo_g-lsGitOj9W8O6mFBrAlQyjis
OPENAI_API_KEY=skproj-1DFn2NgVGSI3Jb6YaSK9Ok2MaxslMfR4zyMpdqwsVjeGw2C7_muajTp41pXSOQmOVnFm5FkhpYT3BlbkFJLeJxlGP_NFy4wkMStbTPSH0rgxybIOOANHokzBEFs5VeINVP6ODLzUWZ6u_XNAu63TkjKSyqgA

SECRET_KEY="9973477190"
```

The code reads the MySQL settings shown above. Gemini is used for prompt
enhancement when configured; the current prompt-enhancement code can
fall back to OpenAI and then Pollinations. Keep provider keys private.
Only configure providers you intend to use.

**Important:** Check `auth.py` for the exact JWT secret configuration
before deployment. If it currently contains a hard-coded secret, move it
to an environment variable before making the application public.

### 5. Set up MySQL

Create a MySQL database named `content_engine` (or change `DB_NAME` to
match your database).

The application expects tables for users, generation jobs, and revoked
tokens. The SQL schema is not included in the current repository, so
create/export the schema from your working local database before
deployment. At minimum, verify that the tables and columns used by
`main.py` exist:

-   `users`: `id`, `username`, `email`, `hashed_password`, `created_at`
-   `jobs`: `id`, `product_name`, `product_description`, `category`,
    `style_theme`, `aspect_ratio`, `lighting_style`, `status`,
    `enhanced_prompt`, `result_url`, `error_message`, `created_at`
-   `token_blacklist`: `id`, `token`

Use the exact column types, indexes, defaults, and constraints from your
working database where available. Do not assume this abbreviated
checklist is a production migration script.

### 6. Start the application

``` bash
uvicorn main:app --reload
```

Open:

-   Website: `http://127.0.0.1:8000/`
-   API health check: `http://127.0.0.1:8000/health`
-   Interactive API documentation: `http://127.0.0.1:8000/docs`

## API endpoints

  Method   Endpoint              Purpose
  -------- --------------------- ----------------------------------
  GET      `/`                   Serves the main page
  GET      `/health`             Health check
  POST     `/register`           Creates a user account
  POST     `/login`              Authenticates a user
  POST     `/token`              OAuth2-compatible token endpoint
  POST     `/logout`             Revokes the current token
  GET      `/users/me`           Returns the authenticated user
  POST     `/generate`           Creates an image-generation job
  GET      `/jobs/{job_id}`      Retrieves job status and result
  GET      `/history`            Lists completed generation jobs
  DELETE   `/history/{job_id}`   Deletes a history item

Interactive request/response schemas are available at `/docs` while the
API is running.

## Deployment

The application needs a Python web service and a **remotely accessible
MySQL database**. A simple deployment plan is:

1.  Provision a managed MySQL database with network access from your
    hosting provider.

2.  Import your verified local database schema into it.

3.  Deploy this repository as a Python web service.

4.  Set the database credentials, AI provider keys, and JWT secret as
    hosting-provider environment variables.

5.  Use this start command, if the host provides a `PORT` environment
    variable:

    ``` bash
    uvicorn main:app --host 0.0.0.0 --port $PORT
    ```

6.  Test `/health`, registration, login, image generation, job polling,
    and history on the deployed URL.

Before public deployment, verify that the frontend assets are served
correctly. The current root route returns `index.html`; ensure
`/style.css` and `/script.js` are also reachable by the browser (for
example, by mounting a FastAPI `StaticFiles` directory or adding
explicit static-file routes). Also review CORS settings, JWT secret
handling, database permissions, error responses, and rate limits before
opening the service to public users.

## Security checklist

-   Never commit `.env`, API keys, database passwords, or JWT secrets.
-   Use a strong, unique JWT signing secret stored in hosting
    environment variables.
-   Restrict CORS to the deployed frontend origin rather than allowing
    every origin.
-   Use a dedicated database user with only the permissions the
    application needs.
-   Use HTTPS in production.
-   Add request validation, rate limiting, and safe error handling
    before public release.
-   Avoid returning stack traces or internal configuration details to
    clients.

## Current deployment prerequisites / known gaps

-   A database schema export or migration script needs to be added to
    the repository.
-   Static asset serving must be verified for the deployed FastAPI app.
-   The image-generation provider path should be made consistent with
    the intended product behaviour: the current `/generate` route uses a
    Pollinations image URL rather than calling the Gemini Imagen/DALL·E
    helper chain.
-   Production secrets, CORS, database access, and error handling need a
    deployment review.

## Author

**Suraj Kumar**

-   GitHub: [@surajgupta130906](https://github.com/surajgupta130906)
-   Project repository:
    [studioAi](https://github.com/surajgupta130906/studioAi)

------------------------------------------------------------------------

If you find this project useful, feel free to explore the source code
and share feedback.
