/**
 * Fridge Chef — Frontend Application Logic
 */

document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const body = document.body;
  const ingredientsInput = document.getElementById("ingredients-input");
  const charCounter = document.getElementById("char-counter");
  const validationError = document.getElementById("validation-error");
  const generateBtn = document.getElementById("generate-btn");
  
  const chefCards = document.querySelectorAll(".chef-card");
  
  const inputSection = document.getElementById("input-section");
  const loadingSection = document.getElementById("loading-section");
  const recipeSection = document.getElementById("recipe-section");
  
  const loadingStatusText = document.getElementById("loading-status-text");
  const potBodyFill = document.getElementById("pot-body-fill");
  
  const recipeTitle = document.getElementById("recipe-title");
  const recipeChefAvatar = document.getElementById("recipe-chef-avatar");
  const recipeIntro = document.getElementById("recipe-intro");
  const recipeImage = document.getElementById("recipe-image");
  const ingredientsHaveList = document.getElementById("ingredients-have-list");
  const ingredientsStaplesList = document.getElementById("ingredients-staples-list");
  const instructionsList = document.getElementById("instructions-list");
  
  const printBtn = document.getElementById("print-btn");
  const startOverBtn = document.getElementById("start-over-btn");

  // State
  let activePersona = "nonna";
  let loadingIntervalId = null;

  // Personas Configuration
  const PERSONA_CONFIGS = {
    nonna: {
      btnText: "Let's Cook, Dear!",
      avatar: "👵",
      color: "#D3524B",
      themeClass: "theme-nonna",
      loadingMessages: [
        "Nonna is preheating the oven...",
        "Looking for the rolling pin...",
        "Stirring the pasta sauce, sweetie...",
        "Adding a pinch of love...",
        "Setting the dinner table..."
      ]
    },
    jacques: {
      btnText: "Commence Prep",
      avatar: "👨‍🍳",
      color: "#C47A46",
      themeClass: "theme-jacques",
      loadingMessages: [
        "Sharpening the chef's knife...",
        "Prepping the mise en place...",
        "Reducing the demi-glace...",
        "Adjusting the seasoning...",
        "Refining the plating presentation..."
      ]
    },
    ben: {
      btnText: "Save & Cook",
      avatar: "📊",
      color: "#6E856C",
      themeClass: "theme-ben",
      loadingMessages: [
        "Checking for leftovers...",
        "Measuring the exact portions...",
        "Optimizing stove burner efficiency...",
        "Scraping every last bit from the jar...",
        "Prepping a low-energy bake..."
      ]
    }
  };

  // Set default body class theme
  body.className = "theme-nonna";

  // --- Input Character Count & Validation ---
  ingredientsInput.addEventListener("input", () => {
    const length = ingredientsInput.value.length;
    charCounter.textContent = `${length}/1000`;
    
    if (length > 0) {
      charCounter.classList.add("visible");
    } else {
      charCounter.classList.remove("visible");
    }

    if (length >= 900) {
      charCounter.classList.add("danger");
      charCounter.classList.remove("warning");
    } else if (length >= 750) {
      charCounter.classList.add("warning");
      charCounter.classList.remove("danger");
    } else {
      charCounter.classList.remove("warning", "danger");
    }
    
    // Clear validation error when typing starts again
    if (length >= 5) {
      validationError.textContent = "";
    }
  });

  // --- Chef Selector Handling ---
  chefCards.forEach(card => {
    // Click Select
    card.addEventListener("click", () => selectChef(card));
    
    // Keyboard Select (Accessibility)
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        selectChef(card);
      }
    });
  });

  function selectChef(card) {
    // Deactivate others
    chefCards.forEach(c => {
      c.classList.remove("active");
      c.setAttribute("aria-checked", "false");
    });
    
    // Activate clicked card
    card.classList.add("active");
    card.setAttribute("aria-checked", "true");
    
    // Update active state
    activePersona = card.getAttribute("data-persona");
    const config = PERSONA_CONFIGS[activePersona];
    
    // Update theme and button text
    body.className = config.themeClass;
    generateBtn.textContent = config.btnText;
  }

  // --- Loading States ---
  function startLoadingCycle() {
    const config = PERSONA_CONFIGS[activePersona];
    let msgIndex = 0;
    
    // Set initial text and pot color
    loadingStatusText.textContent = config.loadingMessages[msgIndex];
    potBodyFill.setAttribute("fill", config.color);
    
    // Cycle loading status text
    loadingIntervalId = setInterval(() => {
      msgIndex = (msgIndex + 1) % config.loadingMessages.length;
      loadingStatusText.textContent = config.loadingMessages[msgIndex];
    }, 2500);
  }

  function stopLoadingCycle() {
    if (loadingIntervalId) {
      clearInterval(loadingIntervalId);
      loadingIntervalId = null;
    }
  }

  // --- API Request & Submission ---
  generateBtn.addEventListener("click", async () => {
    const ingredients = ingredientsInput.value.trim();
    
    if (ingredients.length < 5) {
      validationError.textContent = "Write a little more — even a few words is enough.";
      ingredientsInput.focus();
      return;
    }
    
    validationError.textContent = "";
    
    // Switch views
    inputSection.classList.add("hidden");
    loadingSection.classList.remove("hidden");
    
    startLoadingCycle();

    try {
      const response = await fetch("/api/generate-recipe", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          ingredients: ingredients,
          persona: activePersona
        })
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || "Server error");
      }

      const recipe = await response.json();
      populateRecipe(recipe);
      
      // Hide loading, show recipe
      loadingSection.classList.add("hidden");
      recipeSection.classList.remove("hidden");
    } catch (error) {
      console.error(error);
      stopLoadingCycle();
      
      // Return to input section and show error
      loadingSection.classList.add("hidden");
      inputSection.classList.remove("hidden");
      validationError.textContent = error.message || "Something went wrong. Let's try again?";
    } finally {
      stopLoadingCycle();
    }
  });

  // --- Populate Recipe UI ---
  function populateRecipe(recipe) {
    const config = PERSONA_CONFIGS[activePersona];
    
    recipeChefAvatar.textContent = config.avatar;
    recipeTitle.textContent = recipe.title;
    recipeIntro.textContent = `"${recipe.intro}"`;
    recipeImage.src = recipe.imageB64;
    
    // Add alt text to the food image
    recipeImage.alt = `AI-generated photo of ${recipe.title}`;
    
    // Clear lists
    ingredientsHaveList.innerHTML = "";
    ingredientsStaplesList.innerHTML = "";
    instructionsList.innerHTML = "";
    
    // Populate Ingredients User Has
    recipe.ingredientsWhatYouHave.forEach(ing => {
      const li = document.createElement("li");
      li.textContent = ing;
      ingredientsHaveList.appendChild(li);
    });
    
    // Populate Pantry Staples Assumed
    recipe.ingredientsPantryStaples.forEach(ing => {
      const li = document.createElement("li");
      li.textContent = ing;
      ingredientsStaplesList.appendChild(li);
    });
    
    // Populate Instructions
    recipe.instructions.forEach(step => {
      const li = document.createElement("li");
      li.textContent = step;
      instructionsList.appendChild(li);
    });
  }

  // --- Action Handlers ---
  startOverBtn.addEventListener("click", () => {
    // Reset and switch views
    recipeSection.classList.add("hidden");
    inputSection.classList.remove("hidden");
    ingredientsInput.value = "";
    charCounter.textContent = "0/1000";
    charCounter.classList.remove("visible");
  });

  printBtn.addEventListener("click", () => {
    window.print();
  });
});
