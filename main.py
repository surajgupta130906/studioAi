import os
import uuid
import random
import traceback
import urllib.parse
from datetime import datetime, timedelta
from typing import Optional
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from database import get_db_connection
from ai_service import generate_enhanced_prompt, generate_final_image
import auth

app = FastAPI(title="Content Engine API", version="2.0")

BASE_DIR = Path(__file__).resolve().parent

app.mount(
    "/static",
    StaticFiles(directory=os.path.join(BASE_DIR, "static")),
    name="static"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------------
# DB Context Manager Helper
# -------------------------------------------------------------------
@contextmanager
def get_db():
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()

# -------------------------------------------------------------------
# Pydantic Schemas
# -------------------------------------------------------------------
class ProductRequest(BaseModel):
    product_name: str
    product_description: str
    category: str = "Home & Kitchen"
    style_theme: str = "Studio Minimalist"
    aspect_ratio: str = "1:1"
    lighting_style: str = "Warm Cinematic"

class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class DisplayNameUpdate(BaseModel):
    display_name: str

class Token(BaseModel):
    access_token: str
    token_type: str

# -------------------------------------------------------------------
# Auth Helper & Dependencies
# -------------------------------------------------------------------
def is_token_blacklisted(token: str) -> bool:
    with get_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM token_blacklist WHERE token = %s", (token,))
            result = cursor.fetchone()
            return result is not None

def get_current_user(token: str = Depends(auth.oauth2_scheme)):
    if is_token_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been logged out or revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = auth.decode_access_token(token)
    except Exception:
        payload = None

    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username = payload["sub"]

    with get_db() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, username, email, display_name FROM users WHERE username = %s OR email = %s",
                (username, username)
            )

            user = cursor.fetchone()

            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )

            user["display_name"] = user.get("display_name") or user["username"]

            return user
# -------------------------------------------------------------------
# Authentication Endpoints
# -------------------------------------------------------------------
@app.post("/register", status_code=status.HTTP_201_CREATED)
def register(user: UserRegister):
    with get_db() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id FROM users WHERE username = %s OR email = %s",
                (user.username, user.email)
            )

            existing = cursor.fetchone()

            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username or email already registered"
                )

            hashed_pwd = auth.get_password_hash(user.password)

            cursor.execute(
                "INSERT INTO users (username, email, hashed_password) VALUES (%s, %s, %s)",
                (user.username, user.email, hashed_pwd)
            )

            conn.commit()

            return {"message": "User registered successfully"}
@app.post("/login")
def login(credentials: UserLogin):
    with get_db() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, username, email, display_name, hashed_password, "
                "DATE_FORMAT(created_at, '%%b %%Y') as join_date "
                "FROM users WHERE email = %s",
                (credentials.email,)
            )
            user = cursor.fetchone()

            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Account not found. Please sign up first."
                )

            if not auth.verify_password(credentials.password, user["hashed_password"]):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect password."
                )

            display_name = user.get("display_name") or user["username"]
            access_token = auth.create_access_token(data={"sub": user["username"]})

            return {
                "status": "success",
                "access_token": access_token,
                "token_type": "bearer",
                "user": {
                    "id": user["id"],
                    "username": user["username"],
                    "display_name": display_name,
                    "email": user["email"],
                    "joinDate": user.get("join_date", "Recent")
                }
            }


@app.post("/token", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    with get_db() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT username, hashed_password FROM users WHERE username = %s OR email = %s",
                (form_data.username, form_data.username)
            )
            user = cursor.fetchone()
            if not user or not auth.verify_password(form_data.password, user["hashed_password"]):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect username/email or password",
                    headers={"WWW-Authenticate": "Bearer"},
                )

            access_token = auth.create_access_token(data={"sub": user["username"]})
            return {"access_token": access_token, "token_type": "bearer"}

@app.post("/logout")
def logout(token: str = Depends(auth.oauth2_scheme)):
    with get_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO token_blacklist (token) VALUES (%s)", (token,))
            conn.commit()
            return {"message": "Successfully logged out across all sessions"}

@app.get("/users/me")
def read_users_me(current_user: dict = Depends(get_current_user)):
    return current_user

@app.put("/users/me")
def update_user_profile(
    data: DisplayNameUpdate,
    current_user: dict = Depends(get_current_user)
):
    display_name = data.display_name.strip()

    if not display_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name cannot be empty."
        )

    if len(display_name) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name cannot exceed 100 characters."
        )

    with get_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE users SET display_name = %s WHERE id = %s",
                (display_name, current_user["id"])
            )
            conn.commit()

    return {
        "message": "Profile updated successfully.",
        "display_name": display_name
    }


# -------------------------------------------------------------------
# Product Generation & Jobs API
# -------------------------------------------------------------------
@app.get("/")
def home():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/login.html")
def login_page():
    return FileResponse(BASE_DIR / "login.html")

@app.get("/health")
def health_check():
    return {"status": "ok"}
#########################################################

def process_image_job(job_id: str, payload_dict: dict):
    try:
        with get_db() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE jobs SET status = 'processing' WHERE id = %s",
                    (job_id,)
                )
                conn.commit()

                # Step 1: Enhance the user's prompt
                enhanced_prompt = generate_enhanced_prompt(
                    payload_dict["product_name"],
                    payload_dict["product_description"],
                    payload_dict["category"],
                    payload_dict["style_theme"],
                    payload_dict["lighting_style"]
                )

                # Step 2: Determine image dimensions
                dim_map = {
                    "1:1": (800, 800),
                    "16:9": (1024, 576),
                    "4:5": (800, 1000)
                }

                width, height = dim_map.get(
                    payload_dict.get("aspect_ratio", "1:1"),
                    (800, 800)
                )

                # Step 3: Generate image using provider fallback
                image_result = generate_final_image(
                    enhanced_prompt,
                    width=width,
                    height=height
                )

                if image_result.get("status") != "success":
                    raise RuntimeError("Image generation failed")

                # Step 4: Get Cloudinary URL
                image_result_url = image_result["result"]

                # Step 5: Save result in existing jobs table
                update_query = """
                    UPDATE jobs
                    SET enhanced_prompt = %s,
                        result_url = %s,
                        status = 'completed'
                    WHERE id = %s
                """

                cursor.execute(
                    update_query,
                    (enhanced_prompt, image_result_url, job_id)
                )
                conn.commit()

                print(
                    f"[Success] Job {job_id} completed "
                    f"using {image_result['provider']}"
                )

    except Exception as e:
        print("Error in background task:", traceback.format_exc())

        try:
            with get_db() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE jobs
                        SET status = 'failed', error_message = %s
                        WHERE id = %s
                        """,
                        (str(e), job_id)
                    )
                    conn.commit()

        except Exception:
            print(
                "Failed to record job failure in DB:",
                traceback.format_exc()
            )


####################

@app.post("/generate")
def create_job(
    payload: ProductRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    job_id = str(uuid.uuid4())

    with get_db() as conn:
        with conn.cursor() as cursor:
            query = """
                INSERT INTO jobs (
                    id, user_id, product_name, product_description,
                    category, style_theme, aspect_ratio, lighting_style, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """

            cursor.execute(query, (
                job_id,
                current_user["id"],
                payload.product_name,
                payload.product_description,
                payload.category,
                payload.style_theme,
                payload.aspect_ratio,
                payload.lighting_style,
                'pending'
            ))

            conn.commit()

    payload_dict = payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
    background_tasks.add_task(process_image_job, job_id, payload_dict)

    return {"job_id": job_id, "status": "pending"}
#########

@app.get("/history")
def get_job_history(current_user: dict = Depends(get_current_user)):
    with get_db() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT * FROM jobs
                WHERE status = 'completed' AND user_id = %s
                ORDER BY created_at DESC
                """,
                (current_user["id"],)
            )
            return cursor.fetchall()


@app.get("/jobs/{job_id}")
def get_job_status(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    with get_db() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT * FROM jobs WHERE id = %s AND user_id = %s",
                (job_id, current_user["id"])
            )

            job = cursor.fetchone()

            if not job:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Job not found"
                )

            return job


@app.delete("/history/{job_id}")
def delete_history_item(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):
    with get_db() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM jobs WHERE id = %s AND user_id = %s",
                (job_id, current_user["id"])
            )

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Job not found"
                )

            conn.commit()

            return {"status": "deleted", "job_id": job_id}
