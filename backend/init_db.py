"""Create the database tables and seed a small demo catalogue.

Run from the repository root:

    cd backend
    python init_db.py

The script is idempotent: running it again will not duplicate categories,
the demo seller, or demo products.
"""

import sys

from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.models.payment import Payment  # noqa: F401 - registers the table for create_all
from app.models.user import Category, Product, Seller

DEMO_SELLER_ID = "demo-seller"
DEMO_CATEGORIES = [
    ("demo-fruits", "Fruits", "fruits", "🍎"),
    ("demo-vegetables", "Vegetables", "vegetables", "🥬"),
    ("demo-staples", "Staples", "staples", "🌾"),
]
DEMO_PRODUCTS = [
    (
        "demo-bananas",
        "Bananas",
        "demo-fruits",
        120.0,
        150.0,
        50,
        "kg",
        "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?w=600",
    ),
    (
        "demo-avocados",
        "Avocados",
        "demo-fruits",
        80.0,
        100.0,
        40,
        "each",
        "https://images.unsplash.com/photo-1523049673857-eb18f1d7b578?w=600",
    ),
    (
        "demo-tomatoes",
        "Tomatoes",
        "demo-vegetables",
        90.0,
        110.0,
        60,
        "kg",
        "https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=600",
    ),
    (
        "demo-maize-flour",
        "Maize Flour",
        "demo-staples",
        130.0,
        None,
        30,
        "2kg bag",
        "https://images.unsplash.com/photo-1568051243851-f9b136146e97?w=600",
    ),
]


def seed(db: Session) -> None:
    if not db.query(Seller).filter(Seller.id == DEMO_SELLER_ID).first():
        db.add(
            Seller(
                id=DEMO_SELLER_ID,
                name="Embu Fresh Market",
                description="Demo seller for local development",
                phone="0700000000",
                is_active=True,
            )
        )
        db.commit()

    for category_id, name, slug, icon in DEMO_CATEGORIES:
        if not db.query(Category).filter(Category.id == category_id).first():
            db.add(Category(id=category_id, name=name, slug=slug, icon=icon, is_active=True))
    db.commit()

    for product_id, name, category_id, price, original_price, stock, unit, image_url in DEMO_PRODUCTS:
        if db.query(Product).filter(Product.id == product_id).first():
            continue
        db.add(
            Product(
                id=product_id,
                seller_id=DEMO_SELLER_ID,
                category_id=category_id,
                name=name,
                description=f"Demo {name.lower()} from Embu Fresh Market",
                price=price,
                original_price=original_price,
                image_url=image_url,
                stock=stock,
                unit=unit,
                is_active=True,
            )
        )
    db.commit()


def init() -> int:
    try:
        print(f"Connecting to database: {engine.url}")
        Base.metadata.create_all(bind=engine)
        print("SUCCESS: Database tables created.")
        with SessionLocal() as db:
            seed(db)
        print("SUCCESS: Demo seller, categories and products are ready.")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(init())
