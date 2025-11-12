from pydantic import BaseModel, EmailStr
from typing import List

class BillingProduct(BaseModel):
    product_id: str
    quantity: int

class BillingRequest(BaseModel):
    email: EmailStr
    products: List[BillingProduct]
    denominations: dict  # { "2000": 0, "500": 1, ... } counts of each denom in shop
    paid_amount: float
