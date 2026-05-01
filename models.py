from pydantic import BaseModel
from typing import Optional


class CategoryCreate(BaseModel):
    name: str


class CategoryResponse(BaseModel):
    id: int
    name: str


class ProductResponse(BaseModel):
    id: int
    name: str
    product_image: Optional[str]
    price: float
    category_ids: Optional[str]


class ProductDetailResponse(BaseModel):
    id: int
    name: str
    product_image: Optional[str]
    price: float
    categories: Optional[str]
