from sqlmodel import select
from sqlmodel import Session
from typing import Dict
from models import Product, Customer, Purchase, PurchaseItem
from database import engine
from utils import compute_line_price
from sqlmodel import SQLModel

def get_product_by_product_id(session, product_id: str):
    return session.exec(
        select(Product).where(Product.product_id.ilike(product_id))
    ).first()

def create_customer_if_not_exists(session: Session, email: str):
    stmt = select(Customer).where(Customer.email == email)
    customer = session.exec(stmt).first()
    if not customer:
        customer = Customer(email=email)
        session.add(customer)
        session.commit()
        session.refresh(customer)
    return customer

def create_purchase(session: Session, customer: Customer, products: list, paid_amount: float):
    total = 0.0
    for item in products:
        total += item["price_with_tax"]
    balance = round(paid_amount - total, 2)
    purchase = Purchase(customer_id=customer.id, total_amount=round(total,2), paid_amount=paid_amount, balance=balance)
    session.add(purchase)
    session.commit()
    session.refresh(purchase)

    for item in products:
        pi = PurchaseItem(
            purchase_id=purchase.id,
            product_id=item["product"].id,
            quantity=item["quantity"],
            unit_price=item["product"].price,
            price_with_tax=item["price_with_tax"]
        )
        session.add(pi)
        item["product"].available_stocks = max(0, item["product"].available_stocks - item["quantity"])
        session.add(item["product"])

    session.commit()
    session.refresh(purchase)
    return purchase

def list_purchases_for_customer(session: Session, email: str):
    stmt = select(Customer).where(Customer.email == email)
    customer = session.exec(stmt).first()
    if not customer:
        return []
    stmt2 = select(Purchase).where(Purchase.customer_id == customer.id).order_by(Purchase.date.desc())
    return session.exec(stmt2).all()

def get_purchase_by_id(session: Session, purchase_id: int):
    stmt = select(Purchase).where(Purchase.id == purchase_id)
    return session.exec(stmt).first()
