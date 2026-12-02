import base64
import cloudinary
import cloudinary.uploader
import os
import urllib.parse
import httpx
from google import genai
from google.genai.errors import APIError
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# 1. TEXT / PROMPT GENERATION FALLBACKS
# ==========================================

def call_openai_prompt_fallback(meta_prompt: str) -> str:
    """Fallback Tier 2: Uses OpenAI GPT-4o-mini if Gemini text models hit quota or fail."""
    try:
        openai_key = os.getenv("OPENAI_API_KEY")
        if not openai_key:
            raise ValueError("OPENAI_API_KEY is missing from environment variables")

        client = OpenAI(api_key=openai_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an elite visual director and AI image prompt generator."},
                {"role": "user", "content": meta_prompt}
            ],
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"[Warning] OpenAI prompt enhancement failed: {e}")
        raise e


def call_pollinations_prompt_fallback(meta_prompt: str) -> str:
    """Fallback Tier 3: Unlimited free text API fallback."""
    try:
        url = "https://text.pollinations.ai/"
        payload = {
            "messages": [{"role": "user", "content": meta_prompt}],
            "model": "openai"
        }
        response = httpx.post(url, json=payload, timeout=10.0)
        if response.status_code == 200:
            return response.text.strip()
    except Exception as e:
        print(f"[Warning] Pollinations text fallback failed: {e}")
    
    raise RuntimeError("All LLM prompt enhancers (Gemini, OpenAI, Pollinations) failed.")


def call_gemini_with_fallback(client, meta_prompt: str) -> str:
    """Fallback Tier 1: Tries valid, active Gemini models in order of performance."""
    models_to_try = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash"
    ]

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=meta_prompt,
            )
            if response and response.text:
                return response.text.strip()
        except APIError as e:
            print(f"[Warning] Gemini model '{model_name}' failed ({e}). Trying next...")
            continue
        except Exception as e:
            print(f"[Warning] Unexpected error on '{model_name}': {e}. Trying next...")
            continue

    print("[Warning] All Gemini models failed. Switching to OpenAI GPT...")
    try:
        return call_openai_prompt_fallback(meta_prompt)
    except Exception:
        pass

    print("[Warning] OpenAI failed. Switching to Pollinations text backup...")
    return call_pollinations_prompt_fallback(meta_prompt)

##########################################################
def generate_enhanced_prompt(
    product_name: str,
    product_description: str,
    category: str,
    style_theme: str,
    lighting_style: str
) -> str:
    """
    Build a detailed image prompt locally.
    No external text API or API credits required.
    """

    subject = str(product_name or "Featured subject").strip()
    description = str(product_description or "").strip()
    category = str(category or "General").strip()
    style = str(style_theme or "Modern").strip()
    lighting = str(lighting_style or "Soft lighting").strip()

    category_lower = category.lower()

    if any(word in category_lower for word in [
        "nature", "landscape", "architecture", "scenery"
    ]):
        visual_direction = (
            "Create an immersive environmental composition with "
            "natural depth, atmospheric perspective, realistic "
            "textures, balanced framing and detailed surroundings. "
            "Use an appropriate camera perspective and avoid adding "
            "unrequested products or human artifacts."
        )
    else:
        visual_direction = (
            "Create professional commercial product photography. "
            "Keep the main subject clearly visible and well-framed. "
            "Emphasize realistic material textures, subtle reflections, "
            "natural shadows, refined surfaces and depth of field."
        )

    prompt = f"""
Create a high-quality, visually detailed image.

SUBJECT:
{subject}

CATEGORY:
{category}

ADDITIONAL DETAILS:
{description if description else "No additional details provided."}

VISUAL STYLE:
{style}

LIGHTING:
{lighting}

VISUAL DIRECTION:
{visual_direction}

COMPOSITION:
Use balanced composition, appropriate camera perspective,
a coherent color palette, realistic details and professional
visual presentation.

QUALITY:
High detail, clean rendering, realistic textures, sharp subject,
visually appealing background.

Avoid unwanted text, watermarks, distorted objects and
unnecessary visual elements.
"""

    return " ".join(prompt.split())
############################################################
# ==========================================
# 2. CLOUDFLARE IMAGE GENERATION + FALLBACK
# ==========================================

from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps
import textwrap


def generate_image_with_cloudflare(
    prompt: str,
    width: int = 1024,
    height: int = 1024
) -> bytes:
    """
    Generate an image using Cloudflare Workers AI.
    Resize/crop the result to the requested aspect ratio.
    """

    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise ValueError("Cloudflare credentials are missing")

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    )

    response = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        json={
            "prompt": prompt,
            "steps": 4
        },
        timeout=120.0
    )

    response.raise_for_status()

    data = response.json()

    if data.get("success") is False:
        raise RuntimeError(
            f"Cloudflare generation failed: {data.get('errors')}"
        )

    image_data = (data.get("result") or {}).get("image")

    if not image_data:
        raise RuntimeError("Cloudflare returned no image data")

    image_bytes = base64.b64decode(image_data)

    # Preserve the existing aspect-ratio options.
    with Image.open(BytesIO(image_bytes)) as generated:
        generated = generated.convert("RGB")
        generated = ImageOps.fit(
            generated,
            (width, height),
            method=Image.Resampling.LANCZOS
        )

        output = BytesIO()
        generated.save(output, format="PNG")

    return output.getvalue()


def generate_placeholder_image(
    prompt: str,
    width: int = 1024,
    height: int = 1024,
    reason: str = "Image generation temporarily unavailable"
) -> bytes:
    """
    Create a local demonstration placeholder using Pillow.
    No external API or image credits are required.
    """

    image = Image.new("RGB", (width, height), "#101827")
    draw = ImageDraw.Draw(image)

    title_font = ImageFont.load_default(size=42)
    heading_font = ImageFont.load_default(size=27)
    body_font = ImageFont.load_default(size=19)
    small_font = ImageFont.load_default(size=15)

    # Decorative background elements.
    draw.rounded_rectangle(
        (width * 0.08, height * 0.08, width * 0.92, height * 0.92),
        radius=30,
        outline="#475569",
        width=3
    )

    draw.ellipse(
        (width * 0.72, height * 0.12,
         width * 0.88, height * 0.28),
        fill="#263b59"
    )

    center_x = width // 2

    draw.text(
        (center_x, int(height * 0.27)),
        "StudioAI",
        fill="#fbbf24",
        font=title_font,
        anchor="mm"
    )

    draw.text(
        (center_x, int(height * 0.39)),
        "DEMO IMAGE",
        fill="#e2e8f0",
        font=heading_font,
        anchor="mm"
    )

    draw.text(
        (center_x, int(height * 0.47)),
        "Your generation request was received.",
        fill="#cbd5e1",
        font=body_font,
        anchor="mm"
    )

    # Show a shortened version of the user's prompt.
    prompt_text = textwrap.fill(
        prompt[:180],
        width=45
    )

    draw.multiline_text(
        (center_x, int(height * 0.59)),
        prompt_text,
        fill="#94a3b8",
        font=small_font,
        anchor="mm",
        align="center",
        spacing=8
    )

    draw.rounded_rectangle(
        (
            width * 0.20,
            height * 0.75,
            width * 0.80,
            height * 0.83
        ),
        radius=15,
        fill="#263b59"
    )

    draw.text(
        (center_x, int(height * 0.79)),
        "Placeholder • API unavailable",
        fill="#fbbf24",
        font=small_font,
        anchor="mm"
    )

    output = BytesIO()
    image.save(output, format="PNG")

    return output.getvalue()


def upload_to_cloudinary(image_bytes: bytes) -> str:
    """Upload image bytes and return the permanent HTTPS URL."""

    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
    api_key = os.getenv("CLOUDINARY_API_KEY")
    api_secret = os.getenv("CLOUDINARY_API_SECRET")

    if not all([cloud_name, api_key, api_secret]):
        raise ValueError("Cloudinary environment variables are missing")

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True
    )

    result = cloudinary.uploader.upload(
        image_bytes,
        folder="studioai/generated",
        resource_type="image"
    )

    secure_url = result.get("secure_url")

    if not secure_url:
        raise RuntimeError("Cloudinary did not return a secure URL")

    return secure_url


def generate_final_image(
    prompt: str,
    width: int = 1024,
    height: int = 1024
) -> dict:
    """
    Primary: Cloudflare Workers AI.
    Fallback: Locally generated Pillow placeholder.
    Storage: Cloudinary.

    Returns the same structure expected by main.py.
    """

    image_bytes = None
    successful_provider = None
    is_placeholder = False

    try:
        print("[Info] Generating image with Cloudflare Workers AI...")

        image_bytes = generate_image_with_cloudflare(
            prompt,
            width,
            height
        )

        successful_provider = "Cloudflare Workers AI - FLUX.1 Schnell"

        print("[Success] Cloudflare image generated")

    except Exception as e:
        print(f"[Warning] Cloudflare image generation failed: {e}")
        print("[Info] Creating local placeholder image...")

        image_bytes = generate_placeholder_image(
            prompt,
            width,
            height
        )

        successful_provider = "Pillow Placeholder"
        is_placeholder = True

        print("[Success] Local placeholder created")

    # Upload either the real image or placeholder.
    cloudinary_url = upload_to_cloudinary(image_bytes)

    print("[Success] Image uploaded to Cloudinary")

    return {
        "status": "success",
        "provider": successful_provider,
        "result": cloudinary_url,
        "is_placeholder": is_placeholder
    }
