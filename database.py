import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey, event
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

# ---------------------------------------------------------------------------
# Database setup
# ---------------------------------------------------------------------------
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_URL = f"sqlite:///{os.path.join(DATA_DIR, 'saloon.db')}"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, index=True)
    name = Column(String)
    variant = Column(String, nullable=True)
    price = Column(Float)


class DailyEntry(Base):
    __tablename__ = "daily_entries"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, unique=True, index=True)
    product_cost = Column(Float, default=0)
    staff_cost = Column(Float, default=0)
    total_revenue = Column(Float, default=0)
    net_profit = Column(Float, default=0)
    services = relationship("EntryService", back_populates="entry", cascade="all, delete-orphan")


class EntryService(Base):
    __tablename__ = "entry_services"
    id = Column(Integer, primary_key=True, index=True)
    entry_id = Column(Integer, ForeignKey("daily_entries.id", ondelete="CASCADE"))
    service_name = Column(String)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float)
    subtotal = Column(Float)
    entry = relationship("DailyEntry", back_populates="services")


# ---------------------------------------------------------------------------
# Create tables
# ---------------------------------------------------------------------------
def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Seed price list
# ---------------------------------------------------------------------------
SEED_SERVICES = [
    # Threading
    ("Threading", "Threading", None, 20),
    ("Threading", "Upper Lips", None, 10),
    ("Threading", "Chin", None, 10),
    ("Threading", "Forehead", None, 10),
    ("Threading", "Lower Lips", None, 10),
    ("Threading", "Side Blocks", None, 50),

    # Facials — Clean Up
    ("Facials", "Fruit", "Clean Up", 199),
    ("Facials", "Gold", "Clean Up", 299),
    ("Facials", "Silver", "Clean Up", 299),
    ("Facials", "Diamond", "Clean Up", 299),
    ("Facials", "Detan", "Clean Up", 299),
    ("Facials", "O3", "Clean Up", 299),
    ("Facials", "Oxy", "Clean Up", 299),
    ("Facials", "Coffee", "Clean Up", 250),
    ("Facials", "Vadi", "Clean Up", 299),
    ("Facials", "VLCC", "Clean Up", 299),
    ("Facials", "Raga", "Clean Up", 299),
    ("Facials", "Vedic Line", "Clean Up", 299),
    ("Facials", "Aroma", "Clean Up", 299),
    ("Facials", "Shenaz", "Clean Up", 199),

    # Facials — Facial
    ("Facials", "Fruit", "Facial", 249),
    ("Facials", "Gold", "Facial", 399),
    ("Facials", "Silver", "Facial", 399),
    ("Facials", "Diamond", "Facial", 399),
    ("Facials", "Detan", "Facial", 399),
    ("Facials", "O3", "Facial", 499),
    ("Facials", "Oxy", "Facial", 399),
    ("Facials", "Coffee", "Facial", 299),
    ("Facials", "Vadi", "Facial", 399),
    ("Facials", "VLCC", "Facial", 399),
    ("Facials", "Raga", "Facial", 499),
    ("Facials", "Vedic Line", "Facial", 499),
    ("Facials", "Aroma", "Facial", 499),
    ("Facials", "Shenaz", "Facial", 399),
    ("Facials", "Bridal O3", None, 999),

    # Waxing — Full Hand
    ("Waxing", "Full Hand", "Honey", 99),
    ("Waxing", "Full Hand", "Milky", 120),
    ("Waxing", "Full Hand", "Rica", 249),
    # Waxing — Under Arms
    ("Waxing", "Under Arms", "Honey", 49),
    ("Waxing", "Under Arms", "Rica", 79),
    # Waxing — Full Legs
    ("Waxing", "Full Legs", "Honey", 250),
    ("Waxing", "Full Legs", "Milky", 299),
    ("Waxing", "Full Legs", "Rica", 499),
    # Waxing — Half Leg
    ("Waxing", "Half Leg", "Honey", 99),
    ("Waxing", "Half Leg", "Milky", 120),
    ("Waxing", "Half Leg", "Rica", 250),
    # Waxing — Back
    ("Waxing", "Back", "Honey", 150),
    ("Waxing", "Back", "Rica", 299),
    # Waxing — Body Wax
    ("Waxing", "Body Wax", "Honey", 999),
    ("Waxing", "Body Wax", "Milky", 1299),
    ("Waxing", "Body Wax", "Rica", 1999),
    # Waxing — Others
    ("Waxing", "Bikini", "Rica", 499),
    ("Waxing", "Face Wax", None, 100),
    ("Waxing", "Upper Lips", None, 20),
    ("Waxing", "Chin", None, 20),
    ("Waxing", "Side Blocks", None, 49),

    # Bleach
    ("Bleach", "Face", "Fruit", 99),
    ("Bleach", "Face", "Diamond", 120),
    ("Bleach", "Face", "Oxy", 150),
    ("Bleach", "Face", "Gold", 120),
    ("Bleach", "Hand", "Fruit", 250),
    ("Bleach", "Hand", "Other", 299),
    ("Bleach", "Half Leg", "Fruit", 250),
    ("Bleach", "Back", None, 150),
    ("Bleach", "Full Body", "Fruit", 999),

    # Body Polishing
    ("Body Polishing", "With Oil 15min", None, 499),
    ("Body Polishing", "Cream + Scrub", None, 999),
    ("Body Polishing", "Scrub+Cream+Pack+Steam", None, 1500),
    ("Body Polishing", "Extra Face Steam", None, 99),

    # Pedicure / Manicure
    ("Pedicure/Manicure", "Simple", None, 250),
    ("Pedicure/Manicure", "Bleach+Scrub+Pack+Massage", None, 499),

    # Hair Cuts — without wash
    ("Hair Cuts", "Straight", "Without Wash", 49),
    ("Hair Cuts", "U-Shape", "Without Wash", 79),
    ("Hair Cuts", "Layers/Laser/Feather/Steps/Butterfly/Bob", "Without Wash", 99),
    # Hair Cuts — with wash
    ("Hair Cuts", "Straight", "With Wash", 110),
    ("Hair Cuts", "U-Shape", "With Wash", 130),
    ("Hair Cuts", "Layers/Laser/Feather/Steps/Butterfly/Bob", "With Wash", 150),

    # Hair Color (Loreal)
    ("Hair Color", "Touch Up", None, 500),
    ("Hair Color", "Highlights", "Per Layer", 100),
    ("Hair Color", "All Over", None, 1000),
    ("Hair Color", "Global Highlights", None, 1000),

    # Hair Treatments
    ("Hair Treatments", "Hair Wash + Blow Dry", None, 99),
    ("Hair Treatments", "Keratin", None, 2999),
    ("Hair Treatments", "Hair Smoothing", None, 2999),
    ("Hair Treatments", "Hair Spa Loreal", None, 499),
    ("Hair Treatments", "Hair Spa Other", None, 399),

    # Makeovers (price 0 = manual entry)
    ("Makeovers", "Nude Makeup", None, 0),
    ("Makeovers", "Party Makeup", None, 0),
    ("Makeovers", "Engagement", None, 0),
    ("Makeovers", "Bridal", None, 0),
]


def seed_services(db):
    """Seed the services table if it's empty."""
    if db.query(Service).count() == 0:
        for cat, name, variant, price in SEED_SERVICES:
            db.add(Service(category=cat, name=name, variant=variant, price=price))
        db.commit()
