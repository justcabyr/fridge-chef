"""Fridge Chef — FastAPI Backend Application"""

import os
import json
import base64
from datetime import datetime, timezone
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from prompts import get_system_prompt, VALID_PERSONAS

load_dotenv()

app = FastAPI(title="Fridge Chef")

# Enable CORS for frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Text model to use for recipe generation
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
IMAGE_MODEL = os.getenv("IMAGEN_MODEL", "imagen-3.0-generate-002")

# Tiny 1x1 gray pixel PNG base64 fallback image
DEFAULT_IMAGE_B64 = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="


def _create_client():
    """Create a fresh Google GenAI client for each request."""
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return genai.Client(api_key=api_key)
    # Fallback to Vertex AI detection
    return genai.Client(
        vertexai=True,
        project=os.getenv("GOOGLE_CLOUD_PROJECT"),
        location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
    )


# --- Schemas ---

class RecipeRequest(BaseModel):
    ingredients: str
    persona: str


class RecipeResponse(BaseModel):
    title: str
    intro: str
    ingredientsWhatYouHave: list[str] = Field(default_factory=list)
    ingredientsPantryStaples: list[str] = Field(default_factory=list)
    instructions: list[str] = Field(default_factory=list)
    imageB64: str


# --- Helper Functions ---

def validate_ingredients(ingredients: str) -> str:
    """Validate user ingredients input."""
    cleaned = ingredients.strip()
    if len(cleaned) < 5:
        raise HTTPException(
            status_code=400,
            detail="Write a little more — even a few words is enough.",
        )
    # Truncate to 1000 characters for safety
    return cleaned[:1000]


def parse_gemini_response(response_text: str) -> dict:
    """Clean and parse JSON response from Gemini, handling markdown code fences."""
    text = response_text.strip()
    
    # Extract JSON substring between the first '{' and the last '}'
    start_idx = text.find("{")
    end_idx = text.rfind("}")
    
    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
        text = text[start_idx : end_idx + 1]
        
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # If parsing fails, throw an error to trigger fallback mechanism
        raise ValueError("Response text is not valid JSON")

    # Enforce schema structure and provide default values for fallbacks
    if not data.get("title"):
        data["title"] = "Chef's Surprise Dish"
    if not data.get("intro"):
        data["intro"] = "Here is a custom recipe created with what you have in your kitchen."
    if "ingredientsWhatYouHave" not in data or not isinstance(data["ingredientsWhatYouHave"], list):
        data["ingredientsWhatYouHave"] = []
    if "ingredientsPantryStaples" not in data or not isinstance(data["ingredientsPantryStaples"], list):
        data["ingredientsPantryStaples"] = ["salt", "black pepper", "cooking oil"]
    if "instructions" not in data or not isinstance(data["instructions"], list) or not data["instructions"]:
        data["instructions"] = ["Prep your ingredients.", "Heat a pan, combine and cook until done.", "Season and serve warm."]
    if not data.get("imagePrompt"):
        data["imagePrompt"] = "A clean overhead photo of a freshly cooked meal in a bowl."

    return data


# --- Routes ---

@app.post("/api/generate-recipe", response_model=RecipeResponse)
async def generate_recipe(request: RecipeRequest):
    """Generate a custom recipe and cooking illustration based on ingredients and persona."""
    persona = request.persona.lower().strip()
    if persona not in VALID_PERSONAS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid chef persona. Choose one of: {', '.join(sorted(VALID_PERSONAS))}",
        )

    validated_input = validate_ingredients(request.ingredients)
    system_prompt = get_system_prompt(persona)

    # 1. Generate Recipe Text
    try:
        client = _create_client()
        response = client.models.generate_content(
            model=MODEL,
            contents=[
                {
                    "role": "user",
                    "parts": [{"text": system_prompt + "\n\nIngredients provided by user:\n" + validated_input}],
                }
            ],
            config=types.GenerateContentConfig(
                temperature=0.8,
                response_mime_type="application/json",
            ),
        )

        recipe_data = parse_gemini_response(response.text)
    except Exception as e:
        print(f"Recipe text generation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="The stove is acting up. Could you try asking the chef again in a moment?",
        )

    # 2. Generate Image (with robust fallback)
    image_b64 = DEFAULT_IMAGE_B64
    image_prompt = recipe_data.get("imagePrompt")

    if image_prompt:
        try:
            # Request image generation via Imagen
            result = client.models.generate_images(
                model=IMAGE_MODEL,
                prompt=image_prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    output_mime_type="image/jpeg",
                    aspect_ratio="1:1"
                )
            )
            
            # Check if any image was generated
            if result.generated_images:
                image_bytes = result.generated_images[0].image.image_bytes
                b64_str = base64.b64encode(image_bytes).decode("utf-8")
                image_b64 = f"data:image/jpeg;base64,{b64_str}"
        except Exception as e:
            # Log the error but proceed with default fallback image so the app is resilient
            print(f"Imagen image generation failed, using fallback placeholder: {e}")

    return RecipeResponse(
        title=recipe_data["title"],
        intro=recipe_data["intro"],
        ingredientsWhatYouHave=recipe_data["ingredientsWhatYouHave"],
        ingredientsPantryStaples=recipe_data["ingredientsPantryStaples"],
        instructions=recipe_data["instructions"],
        imageB64=image_b64
    )


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "cooking"}


# Mount frontend static files
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
