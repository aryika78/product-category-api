import os
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.staticfiles import StaticFiles
from typing import Optional

from database import get_connection, init_db
from models import CategoryCreate, CategoryResponse, ProductResponse, ProductDetailResponse


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(title="Pavans Group - Product & Category Management API", lifespan=lifespan)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


# ──────────────── Categories ────────────────


@app.get("/categories", response_model=list[CategoryResponse])
def list_categories():
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM categories")
        rows = cursor.fetchall()
        return rows
    finally:
        conn.close()


@app.post("/categories", response_model=CategoryResponse, status_code=201)
def create_category(category: CategoryCreate):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO categories (name) VALUES (%s)", (category.name,))
        conn.commit()
        cat_id = cursor.lastrowid
        return {"id": cat_id, "name": category.name}
    finally:
        conn.close()


@app.put("/categories/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, category: CategoryCreate):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE categories SET name = %s WHERE id = %s", (category.name, category_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Category not found")
        conn.commit()
        return {"id": category_id, "name": category.name}
    finally:
        conn.close()


@app.delete("/categories/{category_id}")
def delete_category(category_id: int):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Category not found")
        conn.commit()
        return {"detail": "Category deleted"}
    finally:
        conn.close()


# ──────────────── Products ────────────────


@app.get("/products", response_model=list[ProductResponse])
def list_products(category_id: Optional[int] = Query(None)):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        if category_id:
            cursor.execute("SELECT id FROM categories WHERE id = %s", (category_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail="Category not found")
            cursor.execute("SELECT * FROM products WHERE FIND_IN_SET(%s, category_ids)", (category_id,))
        else:
            cursor.execute("SELECT * FROM products")
        rows = cursor.fetchall()
        for row in rows:
            row["price"] = float(row["price"])
        return rows
    finally:
        conn.close()


@app.post("/products", response_model=ProductResponse, status_code=201)
async def create_product(
    name: str = Form(...),
    price: float = Form(...),
    category_ids: Optional[str] = Form(None),
    product_image: Optional[UploadFile] = File(None),
):
    # Validate category IDs exist
    if category_ids:
        conn = get_connection()
        try:
            cursor = conn.cursor()
            ids = [int(x.strip()) for x in category_ids.split(",")]
            placeholders = ",".join(["%s"] * len(ids))
            cursor.execute(f"SELECT id FROM categories WHERE id IN ({placeholders})", ids)
            found = {row[0] for row in cursor.fetchall()}
            missing = set(ids) - found
            if missing:
                raise HTTPException(status_code=400, detail=f"Category IDs not found: {missing}")
        finally:
            conn.close()

    # Save image
    image_filename = None
    if product_image:
        ext = os.path.splitext(product_image.filename)[1]
        image_filename = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(UPLOAD_DIR, image_filename)
        contents = await product_image.read()
        with open(filepath, "wb") as f:
            f.write(contents)

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (name, product_image, price, category_ids) VALUES (%s, %s, %s, %s)",
            (name, image_filename, price, category_ids),
        )
        conn.commit()
        product_id = cursor.lastrowid
    finally:
        conn.close()

    return {
        "id": product_id,
        "name": name,
        "product_image": image_filename,
        "price": price,
        "category_ids": category_ids,
    }


@app.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    name: str = Form(...),
    price: float = Form(...),
    category_ids: Optional[str] = Form(None),
    product_image: Optional[UploadFile] = File(None),
):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Product not found")

        # Validate category IDs
        if category_ids:
            ids = [int(x.strip()) for x in category_ids.split(",")]
            placeholders = ",".join(["%s"] * len(ids))
            cursor.execute(f"SELECT id FROM categories WHERE id IN ({placeholders})", ids)
            found = {row["id"] for row in cursor.fetchall()}
            missing = set(ids) - found
            if missing:
                raise HTTPException(status_code=400, detail=f"Category IDs not found: {missing}")

        # Handle image
        image_filename = existing["product_image"]
        if product_image:
            # Delete old image
            if existing["product_image"]:
                old_path = os.path.join(UPLOAD_DIR, existing["product_image"])
                if os.path.exists(old_path):
                    os.remove(old_path)
            ext = os.path.splitext(product_image.filename)[1]
            image_filename = f"{uuid.uuid4().hex}{ext}"
            filepath = os.path.join(UPLOAD_DIR, image_filename)
            contents = await product_image.read()
            with open(filepath, "wb") as f:
                f.write(contents)

        cursor.execute(
            "UPDATE products SET name=%s, product_image=%s, price=%s, category_ids=%s WHERE id=%s",
            (name, image_filename, price, category_ids, product_id),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "id": product_id,
        "name": name,
        "product_image": image_filename,
        "price": price,
        "category_ids": category_ids,
    }


@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Delete image file from folder
        if product["product_image"]:
            img_path = os.path.join(UPLOAD_DIR, product["product_image"])
            if os.path.exists(img_path):
                os.remove(img_path)

        cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
        conn.commit()
        return {"detail": "Product deleted"}
    finally:
        conn.close()


@app.get("/product/{product_id}", response_model=ProductDetailResponse)
def get_product(product_id: int):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        # Convert category_ids into category names in CSV format
        categories = None
        if product["category_ids"]:
            ids = [int(x.strip()) for x in product["category_ids"].split(",")]
            placeholders = ",".join(["%s"] * len(ids))
            cursor.execute(f"SELECT name FROM categories WHERE id IN ({placeholders})", ids)
            names = [row["name"] for row in cursor.fetchall()]
            categories = ",".join(names)

        return {
            "id": product["id"],
            "name": product["name"],
            "product_image": product["product_image"],
            "price": float(product["price"]),
            "categories": categories,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
