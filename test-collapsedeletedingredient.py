import streamlit as st
import pandas as pd
import oracledb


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

    All INSERT, UPDATE, and DELETE operations should go through this function.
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

        raise ValueError(messages.get(code, f"Oracle error {code}: {error.message}")) from e

    finally:
        cursor.close()
        conn.close()


# ============================================================
# SELECT QUERY EXECUTION
# ============================================================

def query(sql, parameters=None):
    """
    Execute SELECT queries.

    SELECT statements are used for displaying, searching, filtering, and sorting database records.
    """

    conn = get_pool().acquire()
    cursor = conn.cursor()

    try:
        cursor.execute(sql, parameters or {})

        columns = [column[0].lower() for column in cursor.description]

        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    except oracledb.DatabaseError as e:
        error = e.args[0]

        raise ValueError(f"Database query failed: {error.message}") from e

    finally:
        cursor.close()
        conn.close()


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
            i.measurementUnit,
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




def collapseDeletedIngredient(ingredient_id):
  mealsContaining=query(
    """
    SELECT
      mealID
    FROM Recipe
    WHERE ingredientID = :ingredient_id
    """,
    {"ingredient_id": ingredient_id}
  )
  #print(mealsContaining)
  for meal in mealsContaining:
    meal_id=meal['mealid']
    print(meal)
    print(meal_id)
    mealRecipe=get_recipe(meal_id)
    for ingredient in mealRecipe:
      print(ingredient)
      print(ingredient['id'])
      #call_procedure(
      #  "REMOVEMEALINGREDIENT",
      #  [
      #    selected_meal["id"],
      #    remove_ingredient["id"]
      #  ]
      #)
    #call_procedure(
    #  "DELETEMEAL",
    #  [delete_meal["id"]]
    #)


ingredientsList=get_ingredients()
for ingredient in ingredientsList:
  print('Ingredient ID: ',ingredient['id'])
  collapseDeletedIngredient(ingredient['id'])
  print()