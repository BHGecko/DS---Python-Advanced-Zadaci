import sqlite3
from fastapi import APIRouter, HTTPException, status
from database import create_connection
from models.category import CategoryCreate, CategoryResponse

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("/", response_model=list[CategoryResponse])
def get_categories():
    conn = create_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM categories ORDER BY name ASC")
    rows = cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@router.post("/", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(category: CategoryCreate):
    clean_name = category.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Naziv kategorije ne može biti prazan.")

    conn = create_connection()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO categories (name) VALUES (?)", (clean_name,))
        conn.commit()
        new_id = cur.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Kategorija s ovim nazivom već postoji.")

    conn.close()
    return {"id": new_id, "name": clean_name}


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, category: CategoryCreate):
    clean_name = category.name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Naziv kategorije ne može biti prazan.")

    conn = create_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM categories WHERE id = ?", (category_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Kategorija nije pronađena.")

    try:
        cur.execute("UPDATE categories SET name = ? WHERE id = ?", (clean_name, category_id))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Druga kategorija već koristi ovaj naziv.")

    conn.close()
    return {"id": category_id, "name": clean_name}


@router.delete("/{category_id}")
def delete_category(category_id: int):
    conn = create_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM categories WHERE id = ?", (category_id,))
    if not cur.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Kategorija nije pronađena.")

    cur.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    conn.close()
    return {"message": f"Kategorija (ID: {category_id}) je uspješno obrisana."}