# Fridge Chef — UX Design Doc

**Designer:** UX Antigravity
**Status:** Draft v0.1
**Last updated:** 2026-05-21

---

## 1. The design bet

We are betting that the recipe presentation—specifically the pairing of the character-infused recipe text with a beautiful, high-quality food image—is the primary emotional hook. Therefore, we are spending 80% of our design effort on the recipe card's visual appeal, using elegant typography and structured layouts that look like a modern cookbook, while keeping the initial input state minimal, clean, and distraction-free.

## 2. The defining interaction

The transition from input to output:
> User enters their ingredients, selects Nonna, and taps "Create Recipe". The input form smoothly slides upward and dims, and a warm, hand-drawn styled cooking pot animation appears in the center, bubbling gently. Below it, a status message reads: *“Nonna is looking through her cupboards...”* After ~6s, the pot fades out, and a stunning recipe card slides up from the bottom of the screen. The custom photo of the dish fades in on the left (on desktop) while Nonna's signature recipe card unfurls on the right with a soft bounce. The input field is now minimized at the top, allowing the user to focus entirely on their recipe.

## 3. Screen inventory

To maintain scope discipline, Fridge Chef consists of a single-page interface with dynamic states, ensuring zero page-load transitions.

- **Main App Screen** — The single view containing the ingredient entry, the culinary voice selector, the loading state, and the final recipe output.

## 4. Screen-by-screen specs

### Main App Screen

**Purpose:** Allow the user to input their ingredients, choose a chef persona, and read the customized recipe with a matching photo.

**Layout (top to bottom):**
1. **Header:** Minimal branding ("Fridge Chef") in a cozy, elegant serif font, paired with a sub-caption ("Cook with what you have").
2. **Ingredient Input Section:**
   - **Textarea:** A clean, bordered entry box with a placeholder: *"e.g., leftover chicken, broccoli, a lime, garlic..."*
   - **Chef Selector Label:** A small, friendly label: *"Choose your chef"*
   - **Chef Cards:** A horizontal row of three interactive selection cards:
     - *Nonna:* Warm red border/icon, subtitle "Comfort & Love".
     - *Chef Jacques:* Sophisticated copper border/icon, subtitle "Technique & Style".
     - *Budget Ben:* Practical sage green border/icon, subtitle "Zero Waste".
3. **Primary CTA:** A wide, tactile button labeled "Create Recipe".
4. **Output Section (Recipe Card):**
   - Hidden by default.
   - When active, displays a two-column layout on desktop (stacked on mobile):
     - *Left Column / Top:* The generated food photo inside a rounded, soft-shadowed container.
     - *Right Column / Bottom:* The recipe details:
       - Recipe Title (large serif font).
       - Chef's Intro (1-2 sentences in character).
       - Ingredients checklist (divided into "What you have" and "Pantry staples assumed").
       - Cooking Instructions (step-by-step numbered list).
       - "Start Over" button to return to the input screen.

**Key interactions:**
- **Chef Selection:** Tapping a chef card highlights it with a soft colored background fill and scale transition (+2%), updating the selected voice state.
- **Form Submission:** Tapping "Create Recipe" validation-checks the text input. If valid, it triggers the loading state.

**States:**
- **Default:** Clean input box, Nonna selected, recipe output hidden.
- **Empty / First-time:** A subtle outline container where the recipe card will appear, reading: *"Enter your ingredients above to cook something magical."*
- **Loading:** Input form opacity drops to 30% and is disabled. A custom bubbling pot SVG animation plays. The status text cycles every 2 seconds matching the chosen chef's voice (e.g., Nonna: *"Rolling out the pasta dough..."* vs. Jacques: *"Emulsifying the sauce..."*).
- **Error:** A warm toast notification appears at the top: *"Oh dear! The stove won't light. Let's try again in a moment."*
- **Edge / "too much":** If the user types a wall of text, the textarea caps at 1000 characters. If the generated recipe is long, the recipe container becomes internally scrollable.

## 5. The user journey

> **First Open:** The user opens the app on their phone. They see a warm, cream-colored screen with a friendly jar-like illustration and a text box. They feel a sense of relief—there's no sign-up wall, no ads, just a simple box.
>
> **First Recipe Creation:** They type "wilted spinach, eggs, tortilla" and select "Nonna". They press "Create Recipe". The screen dims, and a friendly message says *"Nonna is preheating the oven..."* They feel anticipation. Seven seconds later, a beautiful recipe card appears. The header reads: *"Nonna's Secret Spinach Scramble"*. A photo of a steaming, perfectly folded spinach tortilla wrap appears. They laugh at Nonna's instruction: *"Now fold it gently, dear, like you're tucking in a baby."*
>
> **Subsequent Use:** They cooked the scramble, it was great. The next day, they return, enter "canned chickpeas, curry powder, coconut milk" and choose "Chef Jacques" to see how a high-end chef handles it. The interface responds with a copper-accented layout and refined, culinary instructions.

## 6. Component & visual notes

- **Typography:** Lora (Google Fonts) for headers and recipe titles (gives a warm, classic cookbook feel). Inter (Google Fonts) for inputs, labels, and step-by-step instructions (clean and readable).
- **Color:** A cozy, warm-pastel palette. Cream background (`#FAF6F0`), dark charcoal text (`#2A2725`). Accent colors are chef-specific:
  - Nonna: Warm Tomato Red (`#D3524B`)
  - Chef Jacques: Polished Copper (`#C47A46`)
  - Budget Ben: Sage Green (`#6E856C`)
- **Motion:** All animations are soft and springy (using CSS transitions with `cubic-bezier(0.34, 1.56, 0.64, 1)`). Nothing snaps abruptly.
- **The signature visual:** The **Chef Voice Avatar**. A beautifully styled, colored badge containing a minimalist portrait icon corresponding to the chef. This badge sits at the head of the recipe card and visually anchors the AI's personality.
- **Microcopy voice:** Dynamically adjusted based on the active chef card. The button microcopy changes as well: Nonna says "Let's Cook, Dear!", Jacques says "Commence Prep", and Ben says "Save & Cook".

## 7. Accessibility & inclusion

- **Contrast:** High text contrast (`#2A2725` on `#FAF6F0` passes WCAG AAA contrast ratio).
- **Keyboard Navigation:** All elements (including the custom chef selector cards) are focusable using standard tab indices and selectable via Space/Enter keys.
- **Screen Readers:** All custom cards and input fields contain explicit `aria-label` tags. The recipe image container features dynamically populated `alt` text describing the dish.
- **Connectivity:** In low-bandwidth settings where image generation fails, the text recipe displays normally with a decorative, lightweight icon fallback instead of a broken image symbol.

## 8. What we are NOT designing

- **No Settings screen** — settings are cut to maintain simplicity.
- **No Onboarding screens** — the layout is self-explanatory; the empty state serves as onboarding.
- **No Save/Favorites vault** — recipes are transient. We add a simple native print button that allows saving as PDF instead.

## 9. Open design questions

- [ ] Should the ingredient input remain visible at the top after generation to allow quick tweaks, or should we hide it completely to maximize recipe reading space?
- [ ] How should we present the "assumed pantry staples" (e.g., salt, olive oil) so the user doesn't get annoyed if they don't have them?

## 10. Handoff to engineering

- The recipe card entrance transition must use a CSS transform (from `translateY(20px)` to `translateY(0)`) and opacity fade-in over 500ms at 60fps.
- The loading state must handle dynamic text swapping from an array of strings in Javascript based on the selected chef index, changing the status text every 2.5 seconds.
