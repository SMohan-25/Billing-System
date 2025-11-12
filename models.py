from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime

class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    product_id: str = Field(sa_column_kwargs={"unique": True})
    available_stocks: int
    price: float
    tax_percentage: float
    items: List["PurchaseItem"] = Relationship(back_populates="product")

class Customer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(sa_column_kwargs={"unique": True})
    purchases: List["Purchase"] = Relationship(back_populates="customer")

class Purchase(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_id: int = Field(foreign_key="customer.id")
    date: datetime = Field(default_factory=datetime.utcnow)
    total_amount: float
    paid_amount: float
    balance: float
    customer: Optional[Customer] = Relationship(back_populates="purchases")
    items: List["PurchaseItem"] = Relationship(back_populates="purchase")

class PurchaseItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    purchase_id: int = Field(foreign_key="purchase.id")
    product_id: int = Field(foreign_key="product.id")
    quantity: int
    unit_price: float
    price_with_tax: float
    purchase: Optional[Purchase] = Relationship(back_populates="items")
    product: Optional[Product] = Relationship(back_populates="items")
