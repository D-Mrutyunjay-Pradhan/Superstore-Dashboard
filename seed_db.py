"""Create the schema and idempotently load the bundled Superstore CSV."""
import logging

import pandas as pd

from config import Config
from models import SuperstoreOrder, db

log = logging.getLogger(__name__)

CSV_COLUMNS = {
    "Row ID": "row_id", "Order ID": "order_id", "Order Date": "order_date", "Ship Date": "ship_date",
    "Ship Mode": "ship_mode", "Customer ID": "customer_id", "Customer Name": "customer_name",
    "Segment": "segment", "Country": "country", "City": "city", "State": "state", "Postal Code": "postal_code",
    "Region": "region", "Product ID": "product_id", "Category": "category", "Sub-Category": "sub_category",
    "Product Name": "product_name", "Sales": "sales", "Quantity": "quantity", "Discount": "discount", "Profit": "profit",
}


def seed_superstore(app, create_schema=True):
    with app.app_context():
        if create_schema:
            db.create_all()
        if db.session.query(SuperstoreOrder.row_id).first():
            return False
        # The supplied Power BI export contains a few Windows-1252 punctuation bytes.
        frame = pd.read_csv(Config.DATA_FILE, encoding="cp1252")
        frame = frame.rename(columns=CSV_COLUMNS)
        frame["order_date"] = pd.to_datetime(frame["order_date"]).dt.date
        frame["ship_date"] = pd.to_datetime(frame["ship_date"]).dt.date
        frame["postal_code"] = frame["postal_code"].fillna(0).astype(int).astype(str)
        frame["sales"] = frame["sales"].round(2)
        frame["profit"] = frame["profit"].round(2)
        frame.to_sql("superstore_orders", db.engine, if_exists="append", index=False, method="multi", chunksize=1000)
        log.info("Seeded %s Superstore rows", len(frame))
        return True


if __name__ == "__main__":
    from app import create_app
    seed_superstore(create_app())
