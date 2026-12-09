from fastapi import APIRouter, HTTPException, status
from database import create_connection
from models.recipe import Recipe, RecipeCreate

router = APIRouter(prefix="/recipes", tags=["Recipes"])


def category_exists(category_id: int) -> bool:
    conn = create_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM categories WHERE id = ?", (category_id,))
    exists = cur.fetchone() is not None
    conn.close()
    return exists


@router.get("/", response_model=list[Recipe])
def get_recipes(cuisine: str | None = None, difficulty: str | None = None):
    conn = create_connection()
    cur = conn.cursor()

    query = "SELECT * FROM recipes WHERE 1=1"
    params = []

    if cuisine and cuisine.strip():
        query += " AND LOWER(cuisine) = LOWER(?)"
        params.append(cuisine.strip())

    if difficulty and difficulty.strip():
        query += " AND LOWER(difficulty) = LOWER(?)"
        params.append(difficulty.strip())

    query += " ORDER BY id DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@router.post("/", response_model=Recipe, status_code=status.HTTP_201_CREATED)
def create_recipe(recipe: RecipeCreate):
    clean_name = recipe.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Naziv recepta ne može biti prazan.")

    if recipe.category_id is not None and not category_exists(recipe.category_id):
        raise HTTPException(status_code=404, detail="Odabrana kategorija ne postoji.")

    conn = create_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO recipes (name, description, ingredients, instructions, cuisine, difficulty, prep_time, category_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            clean_name,
            recipe.description,
            recipe.ingredients,
            recipe.instructions,
            recipe.cuisine,
            recipe.difficulty,
            recipe.prep_time,
            recipe.category_id,
        ),
    )
    conn.commit()
    new_id = cur.lastrowid

    cur.execute("SELECT * FROM recipes WHERE id = ?", (new_id,))
    created_recipe = dict(cur.fetchone())
    conn.close()
    return created_recipe


@router.put("/{recipe_id}", response_model=Recipe)
def update_recipe(recipe_id: int, recipe: RecipeCreate):
    clean_name = recipe.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Naziv recepta ne može biti prazan.")

    conn = create_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM recipes WHERE id = ?", (recipe_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Recept nije pronađen.")

    if recipe.category_id is not None and not category_exists(recipe.category_id):
        conn.close()
        raise HTTPException(status_code=404, detail="Odabrana kategorija ne postoji.")

    cur.execute(
        """
        UPDATE recipes
        SET name = ?, description = ?, ingredients = ?, instructions = ?,
            cuisine = ?, difficulty = ?, prep_time = ?, category_id = ?
        WHERE id = ?
        """,
        (
            clean_name,
            recipe.description,
            recipe.ingredients,
            recipe.instructions,
            recipe.cuisine,
            recipe.difficulty,
            recipe.prep_time,
            recipe.category_id,
            recipe_id,
        ),
    )
    conn.commit()

    cur.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,))
    updated_recipe = dict(cur.fetchone())
    conn.close()
    return updated_recipe


@router.delete("/{recipe_id}")
def delete_recipe(recipe_id: int):
    conn = create_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM recipes WHERE id = ?", (recipe_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Recept nije pronađen.")

    cur.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    conn.commit()
    conn.close()
    return {"message": f"Recept (ID: {recipe_id}) je uspješno obrisan."}