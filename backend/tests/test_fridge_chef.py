import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from fastapi.testclient import TestClient

from main import app, validate_ingredients, parse_gemini_response
from prompts import get_system_prompt

client = TestClient(app)


# --- Unit Tests ---

def test_get_system_prompt():
    # 1. Valid personas should return instructions guidelines
    for persona in ["nonna", "jacques", "ben"]:
        prompt = get_system_prompt(persona)
        assert isinstance(prompt, str)
        assert len(prompt) > 100
        # Verify persona-specific details are present
        if persona == "nonna":
            assert "Nonna" in prompt or "Grandma" in prompt
        elif persona == "jacques":
            assert "Jacques" in prompt or "classical" in prompt
        elif persona == "ben":
            assert "Ben" in prompt or "zero-waste" in prompt or "budget" in prompt

    # 2. Invalid persona should raise ValueError
    with pytest.raises(ValueError) as excinfo:
        get_system_prompt("unknown")
    assert "Invalid chef persona" in str(excinfo.value)


def test_validate_ingredients():
    # 1. Valid ingredients should return clean text
    assert validate_ingredients("  cheese, onions, milk  ") == "cheese, onions, milk"

    # 2. Inputs under 5 characters should raise 400 error
    with pytest.raises(HTTPException) as excinfo:
        validate_ingredients("egg")
    assert excinfo.value.status_code == 400
    assert "Write a little more" in excinfo.value.detail

    # 3. Inputs over 1000 characters should be safely truncated
    long_input = "a" * 1200
    truncated = validate_ingredients(long_input)
    assert len(truncated) == 1000
    assert truncated == "a" * 1000


def test_parse_gemini_response():
    # 1. Extract JSON wrapped in markdown fences
    fenced_response = """```json
    {
      "title": "Fenced Recipe",
      "intro": "Intro text",
      "ingredientsWhatYouHave": ["spinach"],
      "ingredientsPantryStaples": ["salt"],
      "instructions": ["Step 1"],
      "imagePrompt": "Photo of spinach"
    }
    ```"""
    parsed = parse_gemini_response(fenced_response)
    assert parsed["title"] == "Fenced Recipe"
    assert parsed["ingredientsWhatYouHave"] == ["spinach"]

    # 2. Fallbacks for missing optional/required fields
    missing_fields_response = "{}"
    parsed_fallbacks = parse_gemini_response(missing_fields_response)
    assert parsed_fallbacks["title"] == "Chef's Surprise Dish"
    assert isinstance(parsed_fallbacks["ingredientsWhatYouHave"], list)
    assert len(parsed_fallbacks["ingredientsPantryStaples"]) > 0
    assert len(parsed_fallbacks["instructions"]) > 0
    assert parsed_fallbacks["imagePrompt"] == "A clean overhead photo of a freshly cooked meal in a bowl."

    # 3. Fail parsing for invalid JSON
    with pytest.raises(ValueError):
        parse_gemini_response("invalid json here")


# --- Integration Tests ---

@patch("main._create_client")
def test_generate_recipe_happy_path(mock_create_client):
    # Mock Gemini Client API returns
    mock_client = MagicMock()
    mock_response_text = """
    {
      "title": "Nonna's Egg Surprise",
      "intro": "Come in, dear! Let's cook this beautiful egg.",
      "ingredientsWhatYouHave": ["eggs", "spinach"],
      "ingredientsPantryStaples": ["olive oil", "salt"],
      "instructions": ["Whisk the eggs.", "Pour into the hot pan with spinach.", "Serve warm, sweetie!"],
      "imagePrompt": "A close-up photo of warm eggs with spinach served on Nonna's favorite plate."
    }
    """
    mock_client.models.generate_content.return_value = MagicMock(text=mock_response_text)

    # Mock Imagen Client API returns
    mock_image_bytes = b"fake-jpeg-data"
    mock_image_obj = MagicMock()
    mock_image_obj.image.image_bytes = mock_image_bytes
    mock_client.models.generate_images.return_value = MagicMock(generated_images=[mock_image_obj])

    # Assign mock client to create client function
    mock_create_client.return_value = mock_client

    # Execute endpoint call
    payload = {
        "ingredients": "eggs, spinach",
        "persona": "nonna"
    }
    response = client.post("/api/generate-recipe", json=payload)

    # Verify Response
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Nonna's Egg Surprise"
    assert data["intro"] == "Come in, dear! Let's cook this beautiful egg."
    assert data["ingredientsWhatYouHave"] == ["eggs", "spinach"]
    assert data["ingredientsPantryStaples"] == ["olive oil", "salt"]
    assert data["instructions"] == ["Whisk the eggs.", "Pour into the hot pan with spinach.", "Serve warm, sweetie!"]
    assert data["imageB64"].startswith("data:image/jpeg;base64,")


def test_api_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "cooking"}
