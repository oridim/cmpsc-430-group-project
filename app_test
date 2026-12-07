# ============================================================
# MEAL NUTRITION CALCULATION
# ============================================================

def calculate_meal_nutrition(selected_ingredients):

    carbs = 0.0
    lipids = 0.0
    proteins = 0.0

    for ingredient in selected_ingredients:

        amount = float(ingredient["amount"])

        carbs += float(ingredient["carbohydratesgram"] or 0) * amount
        lipids += float(ingredient["lipidsgram"] or 0) * amount
        proteins += float(ingredient["proteinsgram"] or 0) * amount

    return (
        round(carbs, 2),
        round(lipids, 2),
        round(proteins, 2)
    )


# ============================================================
# MEAL INGREDIENT SELECTION
# ============================================================

def meal_ingredient_selector(prefix, existing_recipe=None):

    existing_recipe = existing_recipe or []

    ingredient_options = {
        f"{i['name']} (ID: {i['id']})": i
        for i in ingredients
    }

    selected_labels = st.multiselect(
        "Select Ingredients",
        options=list(ingredient_options.keys()),
        default=[
            f"{i['name']} (ID: {i['id']})"
            for i in existing_recipe
        ],
        key=f"{prefix}_selection"
    )

    selected_ingredients = []

    if not selected_labels:
        st.info("Select at least one ingredient to calculate nutrition.")

    for label in selected_labels:

        ingredient = ingredient_options[label]

        existing = next(
            (
                item for item in existing_recipe
                if item["id"] == ingredient["id"]
            ),
            None
        )

        st.markdown(f"**{ingredient['name']}**")

        amount = st.number_input(
            f"Quantity ({ingredient['measurementunit']})",
            min_value=0.01,
            value=float(existing["amount"]) if existing else 1.0,
            step=0.5,
            key=f"{prefix}_amount_{ingredient['id']}"
        )

        selected_ingredients.append({
            **ingredient,
            "amount": amount
        })

    return selected_ingredients


# ============================================================
# DISPLAY AUTOMATICALLY CALCULATED NUTRITION
# ============================================================

def display_meal_nutrition(selected_ingredients):

    carbs, lipids, proteins = calculate_meal_nutrition(
        selected_ingredients
    )

    st.markdown("### Automatically Calculated Nutrition")

    c1, c2, c3 = st.columns(3)

    c1.metric("Carbohydrates", f"{carbs} g")
    c2.metric("Lipids", f"{lipids} g")
    c3.metric("Proteins", f"{proteins} g")

    return carbs, lipids, proteins
