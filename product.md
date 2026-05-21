# Fridge Chef — Product Design Doc

**Author:** PM Antigravity
**Status:** Draft v0.1
**Last updated:** 2026-05-21
**One-liner:** Tell the chef what's in your fridge and get one custom recipe written in your choice of culinary voice, complete with an AI-generated photo of the dish.

---

## 1. The user & the moment

Who is this for, and what are they doing/feeling **right before** they open the app?

- **Who:** A tired home cook who just got home from a long day of work, has zero energy to go grocery shopping or parse through recipe blogs, and wants to cook dinner using only what is already in their kitchen.
- **When:** It's 7:15 PM on a Tuesday. They are standing in front of an open refrigerator, staring at a random collection of ingredients—half a carton of eggs, some wilted spinach, and a jar of salsa—feeling hungry, uninspired, and overwhelmed.
- **Why now:** Existing recipe sites are filled with SEO blog posts and require complex ingredients the user doesn't have. Generative AI allows us to create a practical, instant, customized recipe for their exact ingredients, solving the "what's for dinner" problem in 10 seconds.

## 2. The contract (I/O)

The most important section. What does the user give, and what do they get back?

- **Input:** A single text area answering "What's in your fridge?" (e.g., "leftover chicken, broccoli, soy sauce") and a selector to choose the AI's culinary voice (Nonna, Chef Jacques, or Budget Ben).
- **Output:** A single beautifully formatted recipe card containing:
  - A personalized recipe title.
  - A structured ingredients list divided into "What you have" and "Pantry staples assumed".
  - Clear step-by-step instructions written in the chosen voice.
  - A high-quality AI-generated photo of the finished dish.
- **The loop:** One-shot generation. Open app → type ingredients → choose voice → generate recipe → cook.

## 3. The magical moment

The single sentence the user would say to a friend after using this for the first time. Write it in their voice.

> "I typed in my leftover chicken, half an onion, and lime, chose 'Nonna', and it gave me a warm, hilarious recipe that actually used everything, complete with a photo that made me hungry immediately."

## 4. Scope: what we ARE building (v1)

A bulleted list of the minimum surface area. Each bullet is a thing a user can do or see.

- A single-screen responsive web page featuring a sleek, modern glassmorphism UI.
- A freeform text input area for entering ingredients.
- A culinary voice selector supporting three distinct personas:
  - **Nonna (Italian Grandma):** Warm, encouraging, uses terms of endearment, slightly chaotic.
  - **Chef Jacques (High-End Chef):** Sophisticated, technique-focused, precise, emphasizes presentation.
  - **Budget Ben (Strict Budget Planner):** Practical, zero-waste, focuses on saving money and energy.
- Integration with the Google Gemini API to generate the structured recipe text.
- Integration with the Imagen API to generate a matching photo of the cooked dish.
- A layout that elegantly displays the generated recipe and image side-by-side (on desktop) or stacked (on mobile).

## 5. Scope: what we are NOT building

Equally important. The cuts ARE the product. List the obvious things people will ask for that we're explicitly NOT doing in v1.

- **No user accounts or authentication** — everything is local, anonymous, and instant.
- **No history or saved recipes** — once the session is closed, the recipe is gone (users can print or screenshot).
- **No shopping lists or grocery store integration** — we only cook with what we already have.
- **No dietary filters (vegan, gluten-free, etc.) in the UI** — users can write restrictions directly in the text input (e.g., "chicken, broccoli - make it gluten-free").
- **No social sharing buttons** — keeps the interface clean; users can share screenshots.
- **No recipe editing or customization** — if they want changes, they re-generate with new text inputs.

## 6. The signature detail

The one thing that makes this product feel like *this* product and not a generic version of itself.

The **Culinary Voice Selector**. Rather than presenting a dry, generic list of instructions, the entire recipe adapts its tone, formatting, and personality to the selected chef. Nonna will tell you to "add a pinch of love, sweetie!" while Chef Jacques will demand you "chiffonade the herbs and emulsify the vinaigrette." This signature detail makes the utility feel like an interactive, charming culinary companion.

## 7. Success: how we know it worked

Pick ONE primary signal. Not 5 metrics. ONE.

- **Primary:** >= 50% of users who generate a recipe keep the page open for at least 3 minutes (indicating they are reading or actively cooking the recipe).
- **Secondary:** >= 35% of users who generate a recipe perform a second generation in the same session (experimenting with different ingredients or voices).
- **What we're NOT measuring:** Daily Active Users (DAU), total signups, or sharing rates.

## 8. Open questions

Real unknowns that need answers before/during build.

- [ ] Will our Gemini API key have access to the Imagen model (`imagen-3.0-generate-002`) for generating the recipe image?
- [ ] How do we handle latency? Generating both the recipe text and the image can take 6–10 seconds. We need a fallback if image generation fails or takes too long.

## 9. Handoff

- **For UX:** The transition from clicking "Create Recipe" to displaying the output needs a culinary loading experience (e.g., a pot simmering or chef's knife chopping) to make the 8-second latency feel engaging.
- **For Eng:** We must run the text generation and image generation efficiently (e.g., generating the recipe first, then using its title to kick off the image generation asynchronously, or streaming the text while the image loads).
