from sqlalchemy import Column, Integer, String, Date, Numeric, DateTime
from database import Base
from sqlalchemy import func


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column("transaction_id", Integer, primary_key=True, index=True, autoincrement=True)
    type = Column(String(20), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    date = Column("transaction_date", Date, nullable=False)
    created_at = Column(
    DateTime,
    nullable=True,
    server_default=func.current_timestamp()
    )


class CustomerCredit(Base):
    __tablename__ = "customer_credits"

    id = Column("credit_id", Integer, primary_key=True, index=True, autoincrement=True)
    customer_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    amount = Column(Numeric(12, 2), nullable=False)
    paid_amount = Column(Numeric(12, 2), nullable=False, default=0)
    description = Column(String(255), nullable=True)
    credit_date = Column(Date, nullable=False)

