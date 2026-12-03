# StudioAI — AI Product Image Generator

Create professional product visuals from text descriptions with **StudioAI**, a web-based image generation application built with FastAPI, Python, and Cloudflare Workers AI.

StudioAI lets users describe a product or visual concept, customize its appearance, and generate an image through a simple web interface. Generated assets are stored in the cloud and organized in a personal generation history.

<p align="center">
  <a href="https://studioai-2q8x.onrender.com/"><strong>Live Demo</strong></a>
  &nbsp; • &nbsp;
  <a href="https://github.com/surajgupta130906/studioAi"><strong>GitHub Repository</strong></a>
</p>

---

## Overview

StudioAI combines a lightweight frontend with a Python backend and external AI and cloud services to provide an end-to-end image generation workflow.

Users can enter a subject, provide additional details, choose visual settings, and submit a generation request. The backend enhances the prompt, processes the image-generation job, stores the resulting image, and makes it available in the user's workspace.

## Application Screenshots

### Dashboard

The main workspace for configuring image-generation settings and creating visual assets.

\<p align="center">
&#x20; \<img src="screenshots/Dashboard.png" alt="StudioAI Dashboard" width="100%">
\</p>

### Generation History

View, filter, and manage previously generated images.

\<p align="center">
&#x20; \<img src="screenshots/History.png" alt="StudioAI Generation History" width="100%">
\</p>

### Community Showcase

Explore generated visuals and discover prompts for creative inspiration.

\<p align="center">   \<img src="screenshots/Showcase.png" alt="StudioAI Community Showcase" width="100%"> \</p>

### User Profile

Manage account information and view personal workspace details.

\<p align="center">
&#x20; \<img src="screenshots/Profile.png" alt="StudioAI User Profile" width="100%">
\</p>



## Features

- **AI Image Generation:** Generate visual assets using Cloudflare Workers AI with the FLUX.1 Schnell model.
- **Prompt Enhancement:** Automatically build detailed image prompts from the subject, description, category, visual theme, and lighting preferences.
- **Custom Generation Settings:** Choose categories, visual themes, lighting styles, and aspect ratios.
- **User Authentication:** Register, sign in, and access protected application features using JWT authentication.
- **Personal Workspace:** View generated assets and access previous generation results.
- **Generation History:** Review, filter, and delete previously generated images.
- **Image Storage:** Store generated images in Cloudinary and retrieve them through secure URLs.
- **Background Processing:** Process image-generation requests asynchronously and track job status.
- **Fallback Handling:** Generate a local placeholder image using Pillow if the Cloudflare image-generation service fails.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Backend | Python, FastAPI |
| Database | MySQL-compatible database / TiDB Cloud |
| Image Generation | Cloudflare Workers AI — FLUX.1 Schnell |
| Image Processing | Pillow |
| Image Storage | Cloudinary |
| Authentication | JWT, bcrypt |
| Deployment | Render |

## Application Workflow

1. A user signs in and submits an image-generation request.
2. The frontend sends the request to the FastAPI backend.
3. The backend creates a generation job and stores its initial status.
4. The prompt is enhanced using the submitted product and visual settings.
5. Cloudflare Workers AI generates the image.
6. If image generation fails, the backend creates a placeholder image using Pillow.
7. The resulting image is uploaded to Cloudinary.
8. The image URL, enhanced prompt, and completed job status are saved in the database.
9. The frontend displays the result and makes it available in generation history.

## Project Structure

```text
studioai/
│
├── main.py
├── ai_service.py
├── auth.py
├── database.py
│
├── index.html
├── login.html
│
├── static/
│   ├── style.css
│   └── script.js
│
├── screenshots/
│   ├── Dashboard.png
│   ├── History.png
│   ├── Showcase.png
│   └── Profile.png
│
├── requirements.txt
├── README.md
└── .gitignore
```

## API Endpoints

The backend exposes REST API endpoints for authentication, image generation, and generation-history management.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/register` | Register a new user |
| POST | `/login` | Authenticate a user |
| POST | `/token` | OAuth2-compatible token endpoint |
| POST | `/logout` | Log out and blacklist the current token |
| GET | `/users/me` | Retrieve current user information |
| PUT | `/users/me` | User profile update endpoint |
| POST | `/generate` | Submit an image-generation request |
| GET | `/history` | Retrieve the user's generation history |
| GET | `/jobs/{job_id}` | Check generation-job status |
| DELETE | `/history/{job_id}` | Delete a generation-history item |
| GET | `/health` | Check application health |

Interactive API documentation is available at `/docs` when the application is running.

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/surajgupta130906/studioAi.git
cd studioAi
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Linux / macOS**
```bash
source venv/bin/activate
```

**Windows**
```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root directory.

Add the following configuration using your own credentials:

```env
# Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=***************
DB_PASSWORD=***************
DB_NAME=content_engine
DB_SSL_CA=/etc/ssl/certs/ca-certificates.crt

# Authentication
SECRET_KEY=********************
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# Cloudflare Workers AI
CLOUDFLARE_ACCOUNT_ID=*************************
CLOUDFLARE_API_TOKEN=***************************

# Cloudinary
CLOUDINARY_CLOUD_NAME=***************************
CLOUDINARY_API_KEY=*****************
CLOUDINARY_API_SECRET=******************
```

Generate a secure JWT secret key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Important:** Configure a MySQL-compatible database with the tables and columns expected by the application before starting the backend. For remote database connections, configure the appropriate TLS certificate path.

Never commit your `.env` file or expose API credentials in public repositories.

### 5. Run the application

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Open the application at:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

## Deployment

StudioAI is deployed on Render.

**Live application:**  https://studioai-2q8x.onrender.com/

The deployed service uses environment variables for database credentials, authentication configuration, and external service credentials. Configure these in the hosting platform rather than committing secrets to the repository.

## Future Improvements

- Improve image-generation performance and reliability.
- Add more image-generation models and visual styles.
- Introduce additional customization options.
- Improve the user workspace and generation-management experience.
- Add more advanced image-editing capabilities.

## Author

**Suraj Kumar**  Computer Science and Engineering Student

- GitHub: [@surajgupta130906](https://github.com/surajgupta130906)
- Project Repository: [StudioAI](https://github.com/surajgupta130906/studioAi)
- Live Demo: [StudioAI Engine](https://studioai-2q8x.onrender.com/)

---

*Built as a practical project exploring AI-powered image generation, backend development, authentication, database integration, and cloud deployment.*
