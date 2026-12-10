
from datetime import date
from decimal import Decimal
from models import Transaction, CustomerCredit
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import engine, SessionLocal, Base
from models import Transaction

# Create the database table if it does not exist
Base.metadata.create_all(bind=engine)

app = FastAPI(title="SmartKhata AI")

# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "https://smart-khata-ai-the-innovators.vercel.app"
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database session dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Validate incoming transaction data
class TransactionCreate(BaseModel):
    type: str
    amount: Decimal = Field(gt=0)
    category: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=255)
    date: date


class CreditCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=100)
    phone: str = Field(default="",pattern=r"^[0-9]{10}$")
    amount: Decimal = Field(gt=0)
    description: str = Field(default="", max_length=255)
    credit_date: date
class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)

@app.get("/")
def home():
    return {"message": "Welcome to SmartKhata AI"}


# Save a transaction
@app.post("/transactions")
def add_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db)
):
    if data.type not in ["sale", "expense"]:
        raise HTTPException(
            status_code=400,
            detail="Transaction type must be sale or expense"
        )

    new_transaction = Transaction(
        type=data.type,
        amount=data.amount,
        category=data.category,
        description=data.description,
        date=data.date
    )

    try:
        db.add(new_transaction)
        db.commit()
        db.refresh(new_transaction)

        return {
            "message": "Transaction saved successfully!",
            "id": new_transaction.id
        }

    except Exception as e:
        db.rollback()
        print("DATABASE ERROR:", repr(e))
        raise HTTPException(status_code=500, detail="Could not save transaction")

@app.get("/transactions")
def get_transactions(db: Session = Depends(get_db)):
    transactions = (
        db.query(Transaction)
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .all()
    )

    return [
        {
            "id": transaction.id,
            "type": transaction.type,
            "amount": float(transaction.amount),
            "category": transaction.category,
            "description": transaction.description,
            "date": transaction.date.isoformat(),
            "created_at": (
                transaction.created_at.isoformat()
                if transaction.created_at else None
            )
        }
        for transaction in transactions
    ]

@app.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    transactions = db.query(Transaction).all()

    total_sales = sum(
        float(t.amount) for t in transactions if t.type == "sale"
    )

    total_expenses = sum(
        float(t.amount) for t in transactions if t.type == "expense"
    )

    return {
        "total_sales": total_sales,
        "total_expenses": total_expenses,
        "profit": total_sales - total_expenses
    }

@app.post("/credits")
def add_credit(data: CreditCreate, db: Session = Depends(get_db)):
    new_credit = CustomerCredit(
        customer_name=data.customer_name,
        phone=data.phone,
        amount=data.amount,
        paid_amount=0,
        description=data.description,
        credit_date=data.credit_date
    )

    db.add(new_credit)
    db.commit()
    db.refresh(new_credit)

    return {
        "message": "Customer credit saved successfully!",
        "id": new_credit.id
    }



@app.get("/credits")
def get_credits(db: Session = Depends(get_db)):
    credits = db.query(CustomerCredit).order_by(
        CustomerCredit.credit_date.desc()
    ).all()

    return [
        {
            "id": c.id,
            "customer_name": c.customer_name,
            "phone": c.phone,
            "amount": float(c.amount),
            "paid_amount": float(c.paid_amount or 0),
            "remaining_amount": float(c.amount - (c.paid_amount or 0)),
            "description": c.description,
            "credit_date": c.credit_date.isoformat()
        }
        for c in credits
    ]



def suggest_category(description: str):
    text = description.lower()

    categories = {
        "Groceries": [
            # English
            "rice", "wheat", "sugar", "oil", "grocery",
            "flour", "dal",

            # Kannada
            "ಅಕ್ಕಿ", "ಗೋಧಿ", "ಸಕ್ಕರೆ", "ಎಣ್ಣೆ",
            "ಬೇಳೆ", "ಹಿಟ್ಟು", "ದಿನಸಿ",

            # Hindi
            "चावल", "गेहूं", "चीनी", "तेल",
            "दाल", "आटा", "किराना"
        ],

        "Dairy": [
            # English
            "milk", "curd", "butter", "cheese",

            # Kannada
            "ಹಾಲು", "ಮೊಸರು", "ಬೆಣ್ಣೆ", "ಚೀಸ್",

            # Hindi
            "दूध", "दही", "मक्खन", "पनीर"
        ],

        "Utilities": [
            # English
            "electricity", "water bill", "internet", "power",

            # Kannada
            "ವಿದ್ಯುತ್", "ನೀರಿನ ಬಿಲ್", "ಇಂಟರ್ನೆಟ್",

            # Hindi
            "बिजली", "पानी का बिल", "इंटरनेट"
        ],

        "Inventory": [
            # English
            "stock", "purchase", "wholesale", "goods",

            # Kannada
            "ಸರಕು", "ಸಗಟು", "ಸ್ಟಾಕ್", "ಖರೀದಿ",

            # Hindi
            "सामान", "थोक", "स्टॉक", "खरीदारी"
        ],

        "Rent": [
            # English
            "rent", "shop rent",

            # Kannada
            "ಬಾಡಿಗೆ",

            # Hindi
            "किराया", "दुकान का किराया"
        ],

        "Transport": [
            # English
            "fuel", "petrol", "diesel", "transport",

            # Kannada
            "ಪೆಟ್ರೋಲ್", "ಡೀಸೆಲ್", "ಇಂಧನ", "ಸಾರಿಗೆ",

            # Hindi
            "पेट्रोल", "डीजल", "ईंधन", "परिवहन"
        ],

        "Maintenance": [
            # English
            "repair", "maintenance", "service",

            # Kannada
            "ದುರಸ್ತಿ", "ರಿಪೇರಿ", "ನಿರ್ವಹಣೆ",

            # Hindi
            "मरम्मत", "रिपेयर", "रखरखाव"
        ]
    }

    for category, keywords in categories.items():
        for keyword in keywords:
            if keyword in text:
                return {"suggested_category": category}

    return {"suggested_category": "Other"}



@app.post("/suggest-category")
def get_suggested_category(description: str):
    return suggest_category(description)


@app.post("/credits/{credit_id}/payments")
def record_payment(
    credit_id: int,
    data: PaymentCreate,
    db: Session = Depends(get_db)
):
    credit = db.query(CustomerCredit).filter(
        CustomerCredit.id == credit_id
    ).first()

    if not credit:
        raise HTTPException(
            status_code=404,
            detail="Customer credit record not found."
        )

    remaining = credit.amount - (credit.paid_amount or 0)

    if data.amount > remaining:
        raise HTTPException(
            status_code=400,
            detail="Payment cannot exceed the remaining credit."
        )

    credit.paid_amount = (credit.paid_amount or 0) + data.amount

    try:
        db.commit()
        db.refresh(credit)

        return {
            "message": "Customer payment recorded successfully!",
            "customer_name": credit.customer_name,
            "original_amount": float(credit.amount),
            "paid_amount": float(credit.paid_amount),
            "remaining_amount": float(
                credit.amount - credit.paid_amount
            )
        }

    except Exception as e:
        db.rollback()
        print("PAYMENT ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Could not record customer payment."
        )
