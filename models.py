from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=now_utc)
    updated_at = db.Column(db.DateTime, default=now_utc, onupdate=now_utc)


class LoginLog(db.Model):
    __tablename__ = "login_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    login_time = db.Column(db.DateTime, default=now_utc)
    ip_address = db.Column(db.String(45))
    status = db.Column(db.String(20), nullable=False)


class SuperstoreOrder(db.Model):
    __tablename__ = "superstore_orders"
    row_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(32), nullable=False, index=True)
    order_date = db.Column(db.Date, nullable=False, index=True)
    ship_date = db.Column(db.Date)
    ship_mode = db.Column(db.String(40))
    customer_id = db.Column(db.String(32), index=True)
    customer_name = db.Column(db.String(150))
    segment = db.Column(db.String(40))
    country = db.Column(db.String(80))
    city = db.Column(db.String(100))
    state = db.Column(db.String(100), index=True)
    postal_code = db.Column(db.String(20))
    region = db.Column(db.String(30), index=True)
    product_id = db.Column(db.String(40))
    category = db.Column(db.String(50), index=True)
    sub_category = db.Column(db.String(50), index=True)
    product_name = db.Column(db.Text)
    sales = db.Column(db.Numeric(14, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    discount = db.Column(db.Numeric(8, 4), nullable=False)
    profit = db.Column(db.Numeric(14, 2), nullable=False)
