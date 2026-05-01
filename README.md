# Product & Category Management API

A RESTful API built with **FastAPI** and **MySQL** for managing products and categories with image upload support.

## Tech Stack

- **FastAPI** - Python web framework
- **MySQL** - Database
- **mysql-connector-python** - MySQL driver (raw SQL queries)
- **Pydantic** - Request/response validation
- **Uvicorn** - ASGI server

## Setup & Run

### Prerequisites
- Python 3.10+
- MySQL running on localhost:3306 (user: `root`, no password)

### Installation

```bash
git clone <repo-url>
cd <repo-folder>
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Run the server

```bash
python main.py
```

Server starts at **http://localhost:8000**

### API Documentation

Open **http://localhost:8000/docs** for interactive Swagger UI. All endpoints can be tested directly from here.

A **Postman collection** is also included in the repo (`Product_Category_API.postman_collection.json`). Import it into Postman to test all endpoints.

### Viewing Uploaded Images

When a product is created with an image, the response returns the filename (e.g. `"product_image": "a1b2c3d4.jpg"`).

View the image in browser at: `http://localhost:8000/uploads/a1b2c3d4.jpg`

## Database

The database `pavans_product_db` and tables are created **automatically** on server startup. No manual SQL setup needed.

### Tables

**categories**
| Column | Type | Description |
|--------|------|-------------|
| id | INT (AUTO_INCREMENT) | Primary key |
| name | VARCHAR(100) | Category name |
| created_at | TIMESTAMP | Auto-set on creation |

**products**
| Column | Type | Description |
|--------|------|-------------|
| id | INT (AUTO_INCREMENT) | Primary key |
| name | VARCHAR(100) | Product name |
| product_image | VARCHAR(100) | Uploaded image filename |
| price | DECIMAL(10,2) | Product price |
| category_ids | VARCHAR(255) | Comma-separated category IDs (e.g. "1,2,3") |
| created_at | TIMESTAMP | Auto-set on creation |

## API Endpoints

### Categories

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/categories` | List all categories |
| POST | `/categories` | Create a category |
| PUT | `/categories/{id}` | Update a category |
| DELETE | `/categories/{id}` | Delete a category |

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/products` | List all products |
| GET | `/products?category_id=2` | Filter products by category |
| POST | `/products` | Create product (multipart form with image upload) |
| PUT | `/products/{id}` | Update product |
| DELETE | `/products/{id}` | Delete product (also removes image file from folder) |
| GET | `/product/{id}` | Get single product with category names in CSV format |

### Notes

- **Image upload**: Images are saved to the `uploads/` folder with unique filenames. Accessible at `/uploads/<filename>`.
- **Category filter**: Uses MySQL `FIND_IN_SET()` to search within comma-separated category_ids.
- **Single product view** (`GET /product/{id}`): Converts category_ids into category names in CSV format.
- **Validation**: Category IDs are verified to exist in categories table before creating/updating a product.
- **Cleanup**: Deleting a product also deletes its image file from the uploads folder.

## Project Structure

```
Pavans Group/
    main.py            # FastAPI app - all routes
    database.py        # MySQL connection and table setup
    models.py          # Pydantic models for validation
    requirements.txt   # Python dependencies
    uploads/           # Product images stored here
    README.md          # This file
```
