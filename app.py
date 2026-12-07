import streamlit as st
import pandas as pd
import oracledb


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Food",
    page_icon="🍽️",
    layout="wide"
)

st.title("🍽️ Food")
st.caption("Manage meals, ingredients, recipes, and nutrition.")


# ============================================================
# DATABASE CONNECTION
# ============================================================

@st.cache_resource
def get_pool():
    return oracledb.create_pool(
        user=st.secrets["oracle"]["user"],
        password=st.secrets["oracle"]["abcdef1002"],
        dsn=st.secrets["oracle"]["dsn"],
        min=1,
        max=5,
        increment=1
    )


# ============================================================
# STORED PROCEDURE EXECUTION
# ============================================================

# FIX: These must match the actual procedure names in your Oracle database, 
# not the .sql file names in your VS Code folder.
ALLOWED_PROCEDURES = {
    "INSERTMEAL",
    "UPDATEMEAL",
    "DELETEMEAL",
    "INSERTINGREDIENTS",
    "UPDATEINGREDIENT",
    "DELETEINGREDIENT",
    "ADDMEALINGREDIENT",
    "UPDATEMEALINGREDIENT",
    "REMOVEMEALINGREDIENT"
}


def call_procedure(procedure, parameters):
    """
    Execute an Oracle stored procedure using callproc().

    All INSERT, UPDATE, and DELETE operations should
    go through this function.
    """

    procedure = procedure.upper()

    if procedure not in ALLOWED_PROCEDURES:
        raise ValueError(f"Invalid database procedure: {procedure}")

    conn = get_pool().acquire()
    cursor = conn.cursor()

    try:
        cursor.callproc(procedure, parameters)
        conn.commit()

    except oracledb.DatabaseError as e:
        conn.rollback()

        error = e.args[0]
        code = error.code

        messages = {
            1: "A record with this ID already exists.",
            1400: "A required field cannot be empty.",
            2291: "The selected meal or ingredient does not exist.",
            2292: "This record is still being used by another record.",
            12899: "One of the entered values is too long.",
            6550: "There is an issue with the stored procedure. "
                 "Check its parameters and compilation status."
        }

        raise ValueError(
            messages.get(
                code,
                f"Oracle error {code}: {error.message}"
            )
        ) from e

    finally:
        cursor.close()
        conn.close()


# ============================================================
# SELECT QUERY EXECUTION
# ============================================================

def query(sql, parameters=None):
    """
    Execute SELECT queries.

    SELECT statements are used for displaying, searching,
    filtering, and sorting database records.
    """

    conn = get_pool().acquire()
    cursor = conn.cursor()

    try:
        cursor.execute(sql, parameters or {})

        columns = [
            column[0].lower()
            for column in cursor.description
        ]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    except oracledb.DatabaseError as e:
        error = e.args[0]

        raise ValueError(
            f"Database query failed: {error.message}"
        ) from e

    finally:
        cursor.close()
        conn.close()


# ============================================================
# FRIENDLY ERROR HANDLING
# ============================================================

def safe_execute(operation):
    """
    Run a database operation and display a friendly
    success or error message.
    """

    try:
        operation()
        return True

    except ValueError as e:
        st.error(str(e))

    except Exception:
        st.error(
            "An unexpected error occurred. "
            "Please check your database connection and try again."
        )

    return False

def notify(operation):
    """
    Execute a database read operation and display
    friendly errors if something goes wrong.
    """
    try:
        return operation()

    except ValueError as e:
        st.error(str(e))

    except Exception as e:
        st.error(f"Unexpected error: {e}")

    return None


# ============================================================
# INPUT VALIDATION
# ============================================================

def validate_name(name):
    if not name or not name.strip():
        st.error("Please enter a name.")
        return False

    if len(name.strip()) > 50:
        st.error("Names cannot exceed 50 characters.")
        return False

    return True


def validate_unit(unit):
    if not unit or not unit.strip():
        st.error("Please enter a measurement unit.")
        return False

    if len(unit.strip()) > 30:
        st.error("Measurement units cannot exceed 30 characters.")
        return False

    return True


def validate_nutrition(carbs, lipids, proteins):
    if min(carbs, lipids, proteins) < 0:
        st.error("Nutritional values cannot be negative.")
        return False

    return True


# ============================================================
# DATABASE READ HELPERS
# ============================================================

def get_meals():
    return query(
        """
        SELECT
            id,
            name,
            glutenFree,
            vegan,
            carbohydratesGram,
            lipidsGram,
            proteinsGram
        FROM Meal
        ORDER BY name
        """
    )


def get_ingredients():
    return query(
        """
        SELECT
            id,
            name,
            glutenFree,
            vegan,
            carbohydratesGram,
            lipidsGram,
            proteinsGram,
            measurementUnit
        FROM Ingredient
        ORDER BY name
        """
    )


def get_recipe(meal_id):
    return query(
        """
        SELECT
            i.id,
            i.name,
            r.amount,
            r.measurementUnit,
            i.glutenFree,
            i.vegan,
            i.carbohydratesGram,
            i.lipidsGram,
            i.proteinsGram
        FROM Recipe r
        JOIN Ingredient i
            ON i.id = r.ingredientID
        WHERE r.mealId = :meal_id
        ORDER BY i.name
        """,
        {"meal_id": meal_id}
    )


# ============================================================
# ID GENERATION
# ============================================================

def get_next_id(sequence):
    allowed = {
        "MEAL_SEQ",
        "INGREDIENT_SEQ"
    }

    if sequence not in allowed:
        raise ValueError("Invalid sequence.")

    result = query(
        f"SELECT {sequence}.NEXTVAL AS next_id FROM DUAL"
    )

    return result[0]["next_id"]


# ============================================================
# DISPLAY HELPERS
# ============================================================

def show_nutrition(record):

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Carbohydrates",
        f"{record['carbohydratesgram'] or 0} g"
    )

    c2.metric(
        "Lipids",
        f"{record['lipidsgram'] or 0} g"
    )

    c3.metric(
        "Proteins",
        f"{record['proteinsgram'] or 0} g"
    )


def nutrition_inputs(record=None, prefix=""):

    record = record or {}

    c1, c2, c3 = st.columns(3)

    with c1:
        carbs = st.number_input(
            "Carbohydrates (g)",
            min_value=0.0,
            value=float(record.get("carbohydratesgram") or 0),
            step=0.1,
            key=f"{prefix}_carbs" if prefix else None
        )

    with c2:
        lipids = st.number_input(
            "Lipids (g)",
            min_value=0.0,
            value=float(record.get("lipidsgram") or 0),
            step=0.1,
            key=f"{prefix}_lipids" if prefix else None
        )

    with c3:
        proteins = st.number_input(
            "Proteins (g)",
            min_value=0.0,
            value=float(record.get("proteinsgram") or 0),
            step=0.1,
            key=f"{prefix}_proteins" if prefix else None
        )

    return carbs, lipids, proteins


def boolean_value(value):
    return value is True or value == 1


# ============================================================
# LOAD DATABASE DATA
# ============================================================

try:
    meals = get_meals()
    ingredients = get_ingredients()

except ValueError as e:
    st.error(str(e))
    st.stop()

# ============================================================
# NAVIGATION
# ============================================================

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Meals",
        "Ingredients",
        "Meal Details & Recipes"
    ]
)

st.sidebar.divider()

st.sidebar.metric("Total Meals", len(meals))
st.sidebar.metric("Total Ingredients", len(ingredients))


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.header("Dashboard")

    st.write(
        "Welcome to Food."
    )

    c1, c2 = st.columns(2)

    c1.metric("Total Meals", len(meals))
    c2.metric("Total Ingredients", len(ingredients))

    st.divider()

    st.subheader("Recently Available Meals")

    if meals:

        st.dataframe(
            pd.DataFrame(meals),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No meals have been created yet.")

    st.subheader("Available Ingredients")

    if ingredients:

        st.dataframe(
            pd.DataFrame(ingredients),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No ingredients have been created yet.")


# ============================================================
# MEAL MANAGEMENT
# ============================================================

elif page == "Meals":

    st.header("🍲 Meal Management")

    # --------------------------------------------------------
    # INSERT MEAL
    # --------------------------------------------------------

    with st.expander("➕ Insert New Meal"):

        with st.form("insert_meal_form"):

            name = st.text_input("Meal Name")

            gluten_free = st.checkbox("Gluten Friendly")
            vegan = st.checkbox("Vegan")

            st.markdown("#### Nutritional Information")

            carbs, lipids, proteins = nutrition_inputs()

            submitted = st.form_submit_button(
                "Insert Meal",
                type="primary"
            )

            if submitted:

                if (
                    validate_name(name)
                    and validate_nutrition(
                        carbs,
                        lipids,
                        proteins
                    )
                ):

                    def insert_meal():

                        call_procedure(
                            "INSERTMEAL",
                            [
                                name.strip(),
                                int(gluten_free),
                                int(vegan),
                                carbs,
                                lipids,
                                proteins
                            ]
                        )

                        st.success(
                            f"Meal '{name}' successfully inserted!"
                        )

                    if safe_execute(insert_meal):
                        st.rerun()

    st.divider()

    # --------------------------------------------------------
    # SEARCH AND FILTER MEALS
    # --------------------------------------------------------

    st.subheader("Search and Filter Meals")

    search = st.text_input(
        "Search by meal name",
        placeholder="Enter meal name..."
    )

    c1, c2 = st.columns(2)

    with c1:

        vegan_filter = st.selectbox(
            "Vegan",
            ["Any", "Yes", "No"],
            key="meal_vegan_filter"
        )

    with c2:

        gluten_filter = st.selectbox(
            "Gluten Friendly",
            ["Any", "Yes", "No"],
            key="meal_gluten_filter"
        )

    st.markdown("#### Nutritional Filters (grams)")

    filters = {}

    nutritional_fields = {
        "Carbohydrates": "carbohydratesGram",
        "Lipids": "lipidsGram",
        "Proteins": "proteinsGram"
    }

    for label, column in nutritional_fields.items():

        st.markdown(f"**{label}**")

        minimum, maximum = st.columns(2)

        with minimum:

            min_value = st.number_input(
                f"Minimum {label}",
                min_value=0.0,
                value=0.0,
                key=f"meal_min_{column}"
            )

        with maximum:

            max_value = st.number_input(
                f"Maximum {label}",
                min_value=0.0,
                value=10000.0,
                key=f"meal_max_{column}"
            )

        filters[column] = {
            "min": min_value,
            "max": max_value
        }

    st.markdown("#### Sorting")

    c1, c2 = st.columns(2)

    with c1:

        sort_by = st.selectbox(
            "Sort meals by",
            [
                "name",
                "carbohydratesGram",
                "lipidsGram",
                "proteinsGram"
            ],
            key="meal_sort_by"
        )

    with c2:

        sort_direction = st.selectbox(
            "Sort direction",
            ["Ascending", "Descending"],
            key="meal_sort_direction"
        )

    # --------------------------------------------------------
    # BUILD SEARCH QUERY
    # --------------------------------------------------------

    valid_filters = all(
        values["min"] <= values["max"]
        for values in filters.values()
    )

    filtered_meals = []

    if not valid_filters:

        st.error(
            "Minimum nutritional values cannot exceed "
            "maximum values."
        )

    else:

        sql = """
            SELECT
                id,
                name,
                glutenFree,
                vegan,
                carbohydratesGram,
                lipidsGram,
                proteinsGram
            FROM Meal
            WHERE UPPER(name) LIKE :search
        """

        params = {
            "search": f"%{search.upper()}%"
        }

        # Vegan filter

        if vegan_filter != "Any":

            sql += " AND vegan = :vegan"

            params["vegan"] = vegan_filter == "Yes"

        # Gluten-friendly filter

        if gluten_filter != "Any":

            sql += " AND glutenFree = :gluten"

            params["gluten"] = gluten_filter == "Yes"

        # Nutritional range filters

        for column, values in filters.items():

            sql += (
                f" AND {column} BETWEEN "
                f":min_{column} AND :max_{column}"
            )

            params[f"min_{column}"] = values["min"]
            params[f"max_{column}"] = values["max"]

        # Only allow known column names for sorting.

        allowed_sort_columns = {
            "name": "name",
            "carbohydratesGram": "carbohydratesGram",
            "lipidsGram": "lipidsGram",
            "proteinsGram": "proteinsGram"
        }

        sort_column = allowed_sort_columns[sort_by]

        direction = (
            "DESC"
            if sort_direction == "Descending"
            else "ASC"
        )

        sql += f" ORDER BY {sort_column} {direction}"

        filtered_meals = notify(
            lambda: query(sql, params)
        ) or []

    # --------------------------------------------------------
    # DISPLAY MEALS
    # --------------------------------------------------------

    st.divider()

    st.subheader(
        f"Matching Meals ({len(filtered_meals)})"
    )

    if filtered_meals:

        st.dataframe(
            pd.DataFrame(filtered_meals),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No meals match your search criteria.")

    # --------------------------------------------------------
    # UPDATE MEAL
    # --------------------------------------------------------

    st.divider()

    st.subheader("✏️ Update Existing Meal")

    if meals:

        meal_options = {
            f"{meal['name']} (ID: {meal['id']})": meal
            for meal in meals
        }

        selected_label = st.selectbox(
            "Select meal to update",
            list(meal_options.keys()),
            key="update_meal_selection"
        )

        selected_meal = meal_options[selected_label]

        with st.form("update_meal_form"):

            edit_name = st.text_input(
                "Meal Name",
                value=selected_meal["name"]
            )

            edit_gluten = st.checkbox(
                "Gluten Friendly",
                value=boolean_value(
                    selected_meal["glutenfree"]
                )
            )

            edit_vegan = st.checkbox(
                "Vegan",
                value=boolean_value(
                    selected_meal["vegan"]
                )
            )

            st.markdown("#### Nutritional Information")

            carbs, lipids, proteins = nutrition_inputs(
                selected_meal,
                prefix="edit_meal"
            )

            submitted = st.form_submit_button(
                "Save Changes",
                type="primary"
            )

            if submitted:

                if (
                    validate_name(edit_name)
                    and validate_nutrition(
                        carbs,
                        lipids,
                        proteins
                    )
                ):

                    def update_meal():

                        call_procedure(
                            "UPDATEMEAL",
                            [
                                selected_meal["id"],
                                edit_name.strip(),
                                int(edit_gluten),
                                int(edit_vegan),
                                carbs,
                                lipids,
                                proteins
                            ]
                        )

                        st.success("Meal successfully updated!")

                    if safe_execute(update_meal):
                        st.rerun()

    else:

        st.info("There are no meals available to update.")

    # --------------------------------------------------------
    # DELETE MEAL
    # --------------------------------------------------------

    st.divider()

    st.subheader("🗑️ Delete Meal")

    if meals:

        delete_options = {
            f"{meal['name']} (ID: {meal['id']})": meal
            for meal in meals
        }

        delete_label = st.selectbox(
            "Select meal to delete",
            list(delete_options.keys()),
            key="delete_meal_selection"
        )

        delete_meal = delete_options[delete_label]

        st.warning(
            f"You are about to delete: {delete_meal['name']}"
        )

        confirm_delete = st.checkbox(
            "I understand this will permanently delete the meal.",
            key="confirm_delete_meal"
        )

        if st.button(
            "Delete Meal",
            type="secondary",
            disabled=not confirm_delete
        ):

            def delete_meal_procedure():

                call_procedure(
                    "DELETEMEAL",
                    [delete_meal["id"]]
                )

                st.success("Meal successfully deleted!")

            if safe_execute(delete_meal_procedure):
                st.rerun()

    else:

        st.info("There are no meals available to delete.")


# ============================================================
# INGREDIENT MANAGEMENT
# ============================================================

elif page == "Ingredients":

    st.header("🥕 Ingredient Management")

    # --------------------------------------------------------
    # INSERT INGREDIENT
    # --------------------------------------------------------

    with st.expander("➕ Insert New Ingredient"):

        with st.form("insert_ingredient_form"):

            name = st.text_input("Ingredient Name")

            gluten_free = st.checkbox("Gluten Free")
            vegan = st.checkbox("Vegan")

            st.markdown("#### Nutritional Information")

            carbs, lipids, proteins = nutrition_inputs()

            unit = st.text_input(
                "Default Measurement Unit",
                placeholder="Tablespoon, cup, gram..."
            )

            submitted = st.form_submit_button(
                "Insert Ingredient",
                type="primary"
            )

            if submitted:

                if (
                    validate_name(name)
                    and validate_unit(unit)
                    and validate_nutrition(
                        carbs,
                        lipids,
                        proteins
                    )
                ):

                    def insert_ingredient():

                        call_procedure(
                            "INSERTINGREDIENTS",
                            [
                                name.strip(),
                                int(gluten_free),
                                int(vegan),
                                carbs,
                                lipids,
                                proteins,
                                unit.strip()
                            ]
                        )

                        st.success(
                            f"Ingredient '{name}' successfully inserted!"
                        )

                    if safe_execute(insert_ingredient):
                        st.rerun()

    st.divider()

    # --------------------------------------------------------
    # SEARCH INGREDIENTS
    # --------------------------------------------------------

    st.subheader("Search and Filter Ingredients")

    search = st.text_input(
        "Search by ingredient name",
        placeholder="Enter ingredient name..."
    )

    c1, c2 = st.columns(2)

    with c1:

        vegan_filter = st.selectbox(
            "Vegan",
            ["Any", "Yes", "No"],
            key="ingredient_vegan_filter"
        )

    with c2:

        gluten_filter = st.selectbox(
            "Gluten Free",
            ["Any", "Yes", "No"],
            key="ingredient_gluten_filter"
        )

    # --------------------------------------------------------
    # NUTRITIONAL FILTERS
    # --------------------------------------------------------

    st.markdown("#### Nutritional Filters (grams)")

    filters = {}

    nutritional_fields = {
        "Carbohydrates": "carbohydratesGram",
        "Lipids": "lipidsGram",
        "Proteins": "proteinsGram"
    }

    for label, column in nutritional_fields.items():

        st.markdown(f"**{label}**")

        c1, c2 = st.columns(2)

        with c1:

            minimum = st.number_input(
                f"Minimum {label}",
                min_value=0.0,
                value=0.0,
                key=f"ingredient_min_{column}"
            )

        with c2:

            maximum = st.number_input(
                f"Maximum {label}",
                min_value=0.0,
                value=10000.0,
                key=f"ingredient_max_{column}"
            )

        filters[column] = {
            "min": minimum,
            "max": maximum
        }

    # --------------------------------------------------------
    # SORTING
    # --------------------------------------------------------

    st.markdown("#### Sorting")

    c1, c2 = st.columns(2)

    with c1:

        sort_by = st.selectbox(
            "Sort ingredients by",
            [
                "name",
                "carbohydratesGram",
                "lipidsGram",
                "proteinsGram"
            ],
            key="ingredient_sort_by"
        )

    with c2:

        sort_direction = st.selectbox(
            "Sort direction",
            ["Ascending", "Descending"],
            key="ingredient_sort_direction"
        )

    # --------------------------------------------------------
    # BUILD SEARCH QUERY
    # --------------------------------------------------------

    valid_filters = all(
        values["min"] <= values["max"]
        for values in filters.values()
    )

    filtered_ingredients = []

    if not valid_filters:

        st.error(
            "Minimum nutritional values cannot exceed "
            "maximum values."
        )

    else:

        sql = """
            SELECT
                id,
                name,
                glutenFree,
                vegan,
                carbohydratesGram,
                lipidsGram,
                proteinsGram,
                measurementUnit
            FROM Ingredient
            WHERE UPPER(name) LIKE :search
        """

        params = {
            "search": f"%{search.upper()}%"
        }

        # Vegan filter

        if vegan_filter != "Any":

            sql += " AND vegan = :vegan"

            params["vegan"] = vegan_filter == "Yes"

        # Gluten filter

        if gluten_filter != "Any":

            sql += " AND glutenFree = :gluten"

            params["gluten"] = gluten_filter == "Yes"

        # Nutritional range filters

        for column, values in filters.items():

            sql += (
                f" AND {column} BETWEEN "
                f":min_{column} AND :max_{column}"
            )

            params[f"min_{column}"] = values["min"]
            params[f"max_{column}"] = values["max"]

        # Safe sorting

        allowed_sort_columns = {
            "name": "name",
            "carbohydratesGram": "carbohydratesGram",
            "lipidsGram": "lipidsGram",
            "proteinsGram": "proteinsGram"
        }

        sort_column = allowed_sort_columns[sort_by]

        direction = (
            "DESC"
            if sort_direction == "Descending"
            else "ASC"
        )

        sql += f" ORDER BY {sort_column} {direction}"

        filtered_ingredients = notify(
            lambda: query(sql, params)
        ) or []

    # --------------------------------------------------------
    # DISPLAY INGREDIENTS
    # --------------------------------------------------------

    st.divider()

    st.subheader(
        f"Matching Ingredients ({len(filtered_ingredients)})"
    )

    if filtered_ingredients:

        st.dataframe(
            pd.DataFrame(filtered_ingredients),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No ingredients match your search criteria.")

    # --------------------------------------------------------
    # UPDATE INGREDIENT
    # --------------------------------------------------------

    st.divider()

    st.subheader("✏️ Update Existing Ingredient")

    if ingredients:

        ingredient_options = {
            f"{ingredient['name']} (ID: {ingredient['id']})":
                ingredient
            for ingredient in ingredients
        }

        selected_label = st.selectbox(
            "Select ingredient to update",
            list(ingredient_options.keys()),
            key="update_ingredient_selection"
        )

        selected_ingredient = ingredient_options[selected_label]

        with st.form("update_ingredient_form"):

            edit_name = st.text_input(
                "Ingredient Name",
                value=selected_ingredient["name"]
            )

            edit_gluten = st.checkbox(
                "Gluten Free",
                value=boolean_value(
                    selected_ingredient["glutenfree"]
                )
            )

            edit_vegan = st.checkbox(
                "Vegan",
                value=boolean_value(
                    selected_ingredient["vegan"]
                )
            )

            st.markdown("#### Nutritional Information")

            carbs, lipids, proteins = nutrition_inputs(
                selected_ingredient,
                prefix="edit_ingredient"
            )

            unit = st.text_input(
                "Default Measurement Unit",
                value=selected_ingredient["measurementunit"] or ""
            )

            submitted = st.form_submit_button(
                "Save Ingredient Changes",
                type="primary"
            )

            if submitted:

                if (
                    validate_name(edit_name)
                    and validate_unit(unit)
                    and validate_nutrition(
                        carbs,
                        lipids,
                        proteins
                    )
                ):

                    def update_ingredient():

                        call_procedure(
                            "UPDATEINGREDIENT",
                            [
                                selected_ingredient["id"],
                                edit_name.strip(),
                                int(edit_gluten),
                                int(edit_vegan),
                                carbs,
                                lipids,
                                proteins,
                                unit.strip()
                            ]
                        )

                        st.success("Ingredient successfully updated!")

                    if safe_execute(update_ingredient):
                        st.rerun()

    else:

        st.info("There are no ingredients available to update.")

    # --------------------------------------------------------
    # DELETE INGREDIENT
    # --------------------------------------------------------

    st.divider()

    st.subheader("🗑️ Delete Ingredient")

    if ingredients:

        delete_options = {
            f"{ingredient['name']} (ID: {ingredient['id']})":
                ingredient
            for ingredient in ingredients
        }

        delete_label = st.selectbox(
            "Select ingredient to delete",
            list(delete_options.keys()),
            key="delete_ingredient_selection"
        )

        delete_ingredient = delete_options[delete_label]

        st.warning(
            f"You are about to delete: "
            f"{delete_ingredient['name']}"
        )

        confirm_delete = st.checkbox(
            "I understand this will permanently delete the ingredient.",
            key="confirm_delete_ingredient"
        )

        if st.button(
            "Delete Ingredient",
            type="secondary",
            disabled=not confirm_delete
        ):

            def delete_ingredient_procedure():

                call_procedure(
                    "DELETEINGREDIENT",
                    [delete_ingredient["id"]]
                )

                st.success("Ingredient successfully deleted!")

            if safe_execute(delete_ingredient_procedure):
                st.rerun()

    else:

        st.info("There are no ingredients available to delete.")



# ============================================================
# MEAL DETAILS AND RECIPE MANAGEMENT
# ============================================================

elif page == "Meal Details & Recipes":

    st.header("📖 Meal Details & Recipe Management")

    if not meals:

        st.info(
            "No meals are currently available. "
            "Create a meal first."
        )

    else:

        # ----------------------------------------------------
        # SELECT MEAL
        # ----------------------------------------------------

        meal_options = {
            f"{meal['name']} (ID: {meal['id']})": meal
            for meal in meals
        }

        selected_label = st.selectbox(
            "Select a meal",
            list(meal_options.keys()),
            key="recipe_meal_selection"
        )

        selected_meal = meal_options[selected_label]

        # ----------------------------------------------------
        # MEAL INFORMATION
        # ----------------------------------------------------

        st.divider()

        st.subheader(selected_meal["name"])

        c1, c2 = st.columns(2)

        with c1:

            st.metric(
                "Vegan",
                "Yes" if boolean_value(
                    selected_meal["vegan"]
                ) else "No"
            )

        with c2:

            st.metric(
                "Gluten Friendly",
                "Yes" if boolean_value(
                    selected_meal["glutenfree"]
                ) else "No"
            )

        st.markdown("### Nutritional Information")

        show_nutrition(selected_meal)

        # ----------------------------------------------------
        # LOAD RECIPE
        # ----------------------------------------------------

        recipe = notify(
            lambda: get_recipe(selected_meal["id"])
        ) or []

        st.divider()

        st.subheader("🥕 Meal Ingredients")

        if recipe:

            recipe_df = pd.DataFrame(recipe)

            st.dataframe(
                recipe_df[
                    [
                        "id",
                        "name",
                        "amount",
                        "measurementunit",
                        "glutenfree",
                        "vegan",
                        "carbohydratesgram",
                        "lipidsgram",
                        "proteinsgram"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                f"This meal currently contains "
                f"{len(recipe)} ingredient(s)."
            )

        else:

            st.info(
                "This meal does not currently have any ingredients."
            )

        st.divider()

        # ----------------------------------------------------
        # ADD EXISTING INGREDIENT
        # ----------------------------------------------------

        st.subheader("➕ Add Existing Ingredient to Meal")

        if not ingredients:

            st.info(
                "No ingredients exist yet. "
                "Create an ingredient before adding it to a meal."
            )

        else:

            # Identify ingredients already associated with
            # the selected meal.

            used_ids = {
                ingredient["id"]
                for ingredient in recipe
            }

            available_ingredients = [
                ingredient
                for ingredient in ingredients
                if ingredient["id"] not in used_ids
            ]

            if available_ingredients:

                ingredient_options = {
                    (
                        f"{ingredient['name']} "
                        f"(ID: {ingredient['id']})"
                    ): ingredient
                    for ingredient in available_ingredients
                }

                with st.form("add_ingredient_to_meal_form"):

                    ingredient_label = st.selectbox(
                        "Choose an existing ingredient",
                        list(ingredient_options.keys())
                    )

                    selected_ingredient = ingredient_options[
                        ingredient_label
                    ]

                    amount = st.number_input(
                        "Quantity",
                        min_value=0.01,
                        value=1.0,
                        step=0.5
                    )

                    unit = st.text_input(
                        "Measurement Unit",
                        value=(
                            selected_ingredient["measurementunit"]
                            or ""
                        ),
                        placeholder="Cup, tablespoon, gram..."
                    )

                    submitted = st.form_submit_button(
                        "Add Ingredient to Meal",
                        type="primary"
                    )

                    if submitted:

                        if (
                            amount > 0
                            and validate_unit(unit)
                        ):

                            def add_ingredient():

                                call_procedure(
                                    "ADDMEALINGREDIENT",
                                    [
                                        selected_meal["id"],
                                        selected_ingredient["id"],
                                        amount,
                                        unit.strip()
                                    ]
                                )

                                st.success(
                                    f"{selected_ingredient['name']} "
                                    f"added to {selected_meal['name']}!"
                                )

                            if safe_execute(add_ingredient):
                                st.rerun()

            else:

                st.info(
                    "All existing ingredients are already "
                    "associated with this meal."
                )

        st.divider()

        # ----------------------------------------------------
        # UPDATE RECIPE INGREDIENT
        # ----------------------------------------------------

        st.subheader("✏️ Update Ingredient Quantity and Unit")

        if recipe:

            recipe_options = {
                (
                    f"{ingredient['name']} "
                    f"(ID: {ingredient['id']})"
                ): ingredient
                for ingredient in recipe
            }

            recipe_label = st.selectbox(
                "Choose an ingredient to update",
                list(recipe_options.keys()),
                key="update_recipe_ingredient"
            )

            selected_recipe = recipe_options[recipe_label]

            with st.form("update_recipe_form"):

                new_amount = st.number_input(
                    "New Quantity",
                    min_value=0.01,
                    value=float(selected_recipe["amount"]),
                    step=0.5
                )

                new_unit = st.text_input(
                    "New Measurement Unit",
                    value=(
                        selected_recipe["measurementunit"] or ""
                    )
                )

                submitted = st.form_submit_button(
                    "Update Recipe Ingredient",
                    type="primary"
                )

                if submitted:

                    if (
                        new_amount > 0
                        and validate_unit(new_unit)
                    ):

                        def update_recipe():

                            call_procedure(
                                "UPDATEMEALINGREDIENT",
                                [
                                    selected_meal["id"],
                                    selected_recipe["id"],
                                    new_amount,
                                    new_unit.strip()
                                ]
                            )

                            st.success(
                                "Recipe ingredient successfully updated!"
                            )

                        if safe_execute(update_recipe):
                            st.rerun()

        else:

            st.info(
                "There are no ingredients to update."
            )

        st.divider()

        # ----------------------------------------------------
        # REMOVE INGREDIENT FROM MEAL
        # ----------------------------------------------------

        st.subheader("➖ Remove Ingredient from Meal")

        if recipe:

            remove_options = {
                (
                    f"{ingredient['name']} "
                    f"(ID: {ingredient['id']})"
                ): ingredient
                for ingredient in recipe
            }

            remove_label = st.selectbox(
                "Choose an ingredient to remove",
                list(remove_options.keys()),
                key="remove_recipe_ingredient"
            )

            remove_ingredient = remove_options[remove_label]

            st.warning(
                f"Remove {remove_ingredient['name']} "
                f"from {selected_meal['name']}?"
            )

            confirm_remove = st.checkbox(
                "I confirm that I want to remove this ingredient.",
                key="confirm_recipe_removal"
            )

            if st.button(
                "Remove Ingredient from Meal",
                disabled=not confirm_remove
            ):

                def remove_ingredient_procedure():

                    call_procedure(
                        "REMOVEMEALINGREDIENT",
                        [
                            selected_meal["id"],
                            remove_ingredient["id"]
                        ]
                    )

                    st.success(
                        f"{remove_ingredient['name']} removed "
                        f"from {selected_meal['name']}!"
                    )

                if safe_execute(remove_ingredient_procedure):
                    st.rerun()

        else:

            st.info(
                "There are no ingredients to remove."
            )


# ============================================================
# END OF APPLICATION
# ============================================================

st.sidebar.divider()

st.sidebar.caption(
    "Meal & Ingredient Manager"
)

st.sidebar.caption(
    "Powered by Streamlit and Oracle Database"
)