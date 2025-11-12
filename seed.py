from sqlmodel import Session, select
from database import init_db, engine
from models import Product

init_db()
products = [
    {"name": "Milk", "product_id": "milk", "available_stocks": 50, "price": 50.0, "tax_percentage": 5.0},
    {"name": "Bread", "product_id": "bread", "available_stocks": 40, "price": 30.0, "tax_percentage": 5.0},
    {"name": "Rice", "product_id": "rice", "available_stocks": 100, "price": 80.0, "tax_percentage": 12.0},
    {"name": "Sugar", "product_id": "sugar", "available_stocks": 60, "price": 45.0, "tax_percentage": 5.0},
    {"name": "Tea Powder", "product_id": "tea", "available_stocks": 30, "price": 120.0, "tax_percentage": 18.0},
]

with Session(engine) as session:
    for p in products:
        stmt = select(Product).where(Product.product_id == p["product_id"])
        existing = session.exec(stmt).first()
        if not existing:
            new_product = Product(**p)
            session.add(new_product)
    session.commit()

print("Products added successfully to database!")
