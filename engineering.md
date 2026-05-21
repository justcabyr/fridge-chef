# Fridge Chef — Engineering Design Doc

**Author:** Staff Engineer Antigravity
**Status:** Draft v0.1
**Last updated:** 2026-05-21
**Reviewers:** TBD

---

## 1. Summary

Fridge Chef is a stateless, single-page web application that generates a custom recipe and matching food illustration based on user-provided ingredients and a selected chef persona. The system is built using a Python (FastAPI) backend and a vanilla HTML/CSS/JS frontend. The key architectural choice is single-step backend orchestration: the server queries Google Gemini to generate the recipe and an image prompt, passes the generated prompt directly to the Google Imagen model, and returns the recipe details and the image (base64-encoded) in a single, stateless HTTP request.

## 2. Assumptions

- **Target scale:** <1,000 DAU for the MVP launch.
- **Latency budget:** p95 < 8s end-to-end (recipe text generation ~2.5s, image generation ~4.5s).
- **Platform:** Desktop and mobile web (responsive).
- **Cost ceiling:** < $0.05 per recipe generation (combining Gemini 2.5 Flash and Imagen 3 API costs).
- **Out of scope:** User authentication, cloud database storage, recipe history preservation, shopping cart integration, and multi-region high availability.

## 3. Goals & non-goals

**Goals (v1):**
- Generate a structured recipe JSON containing title, intro, ingredients (categorized), and instructions.
- Streamline recipe tone and style to match one of three selected personas (Nonna, Jacques, Ben).
- Generate a high-quality visual representation of the food using Imagen 3.
- Serve the client-side single-page app directly from the FastAPI server.
- Ensure p95 latency is under 8s.

**Non-goals (v1):**
- Retaining history: No user databases or local databases (beyond transient local storage if needed).
- Real-time streaming: We generate the text and image in parallel/orchestration and return them atomically to keep the UI clean and simple.
- Scalability to millions: Designed for single-server host deployable via simple containers.

## 4. Architecture

The system uses a simple client-server architecture. All state is transient and exists only during the request lifecycle.

```mermaid
flowchart TD
  Client[Vanilla HTML/JS Client] -->|1. POST /api/generate-recipe| API[FastAPI Server]
  API -->|2. Generate Recipe JSON| Gemini[(Gemini 2.5 Flash)]
  Gemini -->|3. Recipe + Image Prompt| API
  API -->|4. Generate Image| Imagen[(Imagen 3)]
  Imagen -->|5. Image Bytes| API
  API -->|6. JSON + Base64 Image| Client
  
  API -.->|Serve Static Files| Client
```

**What's here:**
- **FastAPI Backend:** Handles requests, runs inputs validation, orchestrates model calls, and serves static files.
- **Google GenAI Client Wrapper:** Handles authentication and calls to both Gemini and Imagen.
- **Vanilla Frontend:** Single-page interface displaying the form, loading states, and output recipe card.

**What's deliberately NOT here:**
- **No Cloud Database (e.g., Firestore/PostgreSQL):** All recipe generation is stateless and ephemeral.
- **No Object Storage (e.g., S3/GCS):** Generated image bytes are base64-encoded and returned inline rather than uploaded to a bucket, avoiding storage costs and cleanup jobs.

## 5. Key components

### FastAPI Server (`main.py`)
- **Responsibility:** Listens for API requests, validates payload sizes, routes to the GenAI wrapper, and mounts the `/frontend` static directory.
- **Tech choice:** FastAPI (Python 3.11+).
- **Why this choice:** Extremely low boilerplate, native Pydantic validation, and matches the pattern established in the `reference/moodjar-example` codebase.
- **Interface:** Exposes `POST /api/generate-recipe` and `GET /api/health`.

### Prompts Module (`prompts.py`)
- **Responsibility:** Configures system prompts and instructions for each chef persona (Nonna, Jacques, Ben).
- **Tech choice:** Pure Python module.
- **Why this choice:** Keeps system prompts organized, modularized, and decoupled from route handling.

### GenAI Client Wrapper (`services/ai.py`)
- **Responsibility:** Creates and manages the `genai.Client` connection. Handles structured text generation (Gemini) and image generation (Imagen).
- **Tech choice:** `google-genai` SDK.
- **Why this choice:** Google's official, modern SDK supporting both text and image generation.

## 6. Data model

The data models represent transient HTTP request/response payloads.

```typescript
// Recipe Generation Request
interface RecipeRequest {
  ingredients: string; // User-provided text, min 5 chars, max 1000 chars
  persona: "nonna" | "jacques" | "ben"; // Target chef persona
}

// Recipe Generation Response
interface RecipeResponse {
  title: string;
  intro: string;
  ingredientsWhatYouHave: string[];
  ingredientsPantryStaples: string[];
  instructions: string[];
  imageB64: string; // Base64 JPEG data URL: "data:image/jpeg;base64,..."
}
```

## 7. API surface

### `POST /api/generate-recipe`

- **Request Body:**
  ```json
  {
    "ingredients": "leftover pork loin, stale bread, apples",
    "persona": "nonna"
  }
  ```
- **Response Body (200 OK):**
  ```json
  {
    "title": "Nonna's Sweet Apple Pork Bake",
    "intro": "Oh darling, don't you throw away that stale bread! Let's make a beautiful bake...",
    "ingredientsWhatYouHave": ["leftover pork loin", "stale bread", "apples"],
    "ingredientsPantryStaples": ["butter", "cinnamon", "brown sugar"],
    "instructions": [
      "Slice the pork loin thin and layer it in a baking dish.",
      "Tear the stale bread into chunks and toss with melted butter and apples.",
      "Bake until warm and golden, sweetie!"
    ],
    "imageB64": "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
  }
  ```
- **Errors:**
  - `400 Bad Request`: Ingredients text length < 5 characters or > 1000 characters.
  - `422 Unprocessable Entity`: Invalid chef persona name.
  - `500 Internal Server Error`: Downstream API failure (Gemini/Imagen timeout or key error).
- **Latency budget:**
  - Text generation (Gemini): 2.5s
  - Image generation (Imagen): 4.5s
  - Overhead/Serialization: 0.5s
  - Target: p95 < 7.5 seconds.

---

### `GET /api/health`
- **Response Body:** `{"status": "cooking"}`

## 8. Key trade-offs (with rejected alternatives)

### Decision: Returning Base64 image bytes inline vs. Storing in Cloud Storage (S3/GCS)
- **Chose:** Base64-encoding the generated JPEG and returning it directly in the JSON response payload.
- **Considered:** Uploading the generated image to Google Cloud Storage (GCS) and returning a signed URL.
- **Why we picked this:** Direct base64 encoding keeps the server entirely stateless and zero-infrastructure. It avoids the cost of GCS storage, the need to configure bucket permissions, and the write complexity of cleaning up stale files. The trade-off is a larger JSON response size (~1.2 MB), which is trivial for a low-concurrency prototype app.

### Decision: Sequential text-then-image generation vs. Parallel generation
- **Chose:** Sequential generation (generate recipe text first, parse Gemini's visual `imagePrompt`, then call Imagen).
- **Considered:** Generating text and image concurrently by parsing the user's raw input ingredients for both.
- **Why we picked this:** Sequential generation yields much better image results. By letting Gemini first conceptualize the cooked dish (e.g. creating "Nonna's Sweet Apple Pork Bake"), it can write a rich, stylized prompt for Imagen (e.g. *"A rustic, golden-brown baked casserole with apples and pork slices, in a ceramic baking dish on a wooden kitchen table"*). Concurrently querying Imagen with just "pork loin, stale bread, apples" would generate raw ingredients or unappetizing compositions.

## 9. Risks & unknowns

- **Imagen API Access** — *Likelihood: Low* — *Mitigation:* Ensure the `google-genai` SDK is properly authenticated and the API key has the necessary IAM permissions to call `imagen-3.0-generate-002`. Provide a fallback decorative placeholder image in the frontend if Imagen calls fail.
- **Rate Limits & Budget** — *Likelihood: Med* — *Mitigation:* Limit input text to 1000 characters, use `gemini-2.5-flash` (low cost), and implement basic server-side rate-limiting using `slowapi` if public-facing.
- **Model Hallucination / Dangerous Recipes** — *Likelihood: Low* — *Mitigation:* Inject explicit instructions into the system prompts to reject cooking non-food items, hazardous combinations, or raw/unsafe preparation steps.

## 10. Testing strategy

We will use `pytest` for executing tests. Tests will live under the `tests/` directory. We will mock the external GenAI SDK client to keep the tests fast, cost-free, and deterministic.

**Unit tests (must have):**
- `prompts.get_system_prompt(persona: str)`:
  - Verify that it returns a valid string containing instruction guidelines for "nonna", "jacques", and "ben".
  - Verify that it raises a `ValueError` for invalid persona values (e.g., "unknown").
- `main.validate_ingredients(ingredients: str)`:
  - Verify that inputs under 5 characters raise an `HTTPException` with status code 400.
  - Verify that inputs over 1000 characters are safely sliced to 1000 characters.
- `main.parse_gemini_response(response_text: str)`:
  - Verify parser extracts and validates the recipe schema when given a JSON block wrapped in markdown fences: `` ```json ... ``` ``.
  - Verify fallback behavior when optional fields are missing.

**Integration tests (one per happy path):**
- **Happy Path Recipe Generation Flow:**
  - Start state: Server running, mock Gemini client configured to return a mock recipe JSON, mock Imagen client configured to return mock image bytes.
  - Action: Client sends `POST /api/generate-recipe` with `{ "ingredients": "spinach, eggs", "persona": "nonna" }`.
  - Expected end state: Return 200 OK with a valid JSON matching `RecipeResponse` schema, containing the parsed title, instructions, and base64-encoded image placeholder.

**Deliberately not tested (and why):**
- **CSS Transitions and Layout Integrity:** Purely visual details. Verified manually by developers in the browser to avoid writing complex Selenium/Playwright UI tests.
- **Google GenAI Network Integration:** We mock all API network boundaries to prevent tests from failing due to credential mismatches, rate-limiting, or internet downtime.

## 11. Rollout & monitoring

- **Rollout:** Run locally via `uv run uvicorn main:app` for development. Deploy as a Docker container to a serverless platform (e.g., Google Cloud Run).
- **Monitoring:** Track `POST /api/generate-recipe` success rates, latency histograms, and count GenAI API 5xx errors using basic structured logger messages.

## 12. Cost & capacity

- **Gemini 2.5 Flash cost:** ~$0.00015 per call (approx 1,000 input tokens + 300 output tokens).
- **Imagen 3 cost:** ~$0.03 per image generation.
- **Total per recipe:** ~$0.03015.
- **Monthly budget at v1 scale (1,000 requests/month):** ~$30.15.
- **Bottlenecks at 10x scale:** API key rate limit limits. Mitigated by setting up project billing quotas on Google Cloud Console.

## 13. Open questions

- [ ] Does the target deployment environment already have `GOOGLE_APPLICATION_CREDENTIALS` configured, or will we rely entirely on a local `.env` file containing a `GEMINI_API_KEY`?
- [ ] Should we restrict image generation resolution to `256x256` or `512x512` to minimize generation latency and base64 transfer sizes?

## 14. Out of scope (will not do)

- **No user authorization or user database** — We will not build authentication systems.
- **No recipes database storage** — We will not persist recipes on the server side.
- **No dietary UI checklists** — We will not build complex checkbox grids for vegan/gluten-free filters, relying on natural language input processing.
