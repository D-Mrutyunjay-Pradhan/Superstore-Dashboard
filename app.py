"""Production Flask application: session auth plus a server-backed analytics API."""
import hmac
import secrets
from functools import wraps
from pathlib import Path

import pandas as pd
from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config, runtime_config
from models import LoginLog, SuperstoreOrder, User, db


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(runtime_config())
    db.init_app(app)
    with app.app_context():
        # Gunicorn starts multiple workers simultaneously. Serialize schema/data
        # initialization so concurrent workers cannot race on PostgreSQL sequences.
        lock_connection = None
        try:
            if db.engine.dialect.name == "postgresql":
                lock_connection = db.engine.connect()
                lock_connection.execute(text("SELECT pg_advisory_lock(:lock_key)"), {"lock_key": 861204})
            db.create_all()
            if not db.session.query(SuperstoreOrder.row_id).first() and Path(Config.DATA_FILE).exists():
                from seed_db import seed_superstore
                seed_superstore(app, create_schema=False)
        finally:
            if lock_connection is not None:
                lock_connection.execute(text("SELECT pg_advisory_unlock(:lock_key)"), {"lock_key": 861204})
                lock_connection.close()

    def current_user():
        user_id = session.get("user_id")
        return db.session.get(User, user_id) if user_id else None

    def protected(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if current_user() is None:
                return redirect(url_for("login")) if request.path == "/dashboard" else (jsonify(error="Authentication required"), 401)
            return view(*args, **kwargs)
        return wrapped

    def csrf_token():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_urlsafe(32)
        return session["_csrf_token"]

    @app.before_request
    def verify_csrf():
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            expected = session.get("_csrf_token", "")
            supplied = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
                abort(400, description="Invalid or missing CSRF token. Refresh the form.")

    @app.context_processor
    def inject_user():
        return {"current_user": current_user(), "csrf_token": csrf_token}

    @app.get("/")
    def home():
        return redirect(url_for("dashboard" if current_user() else "login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user():
            return redirect(url_for("dashboard"))
        error = None
        if request.method == "POST":
            identity = request.form.get("identity", "").strip().lower()
            user = User.query.filter(User.email == identity).first()
            if user and user.is_active and check_password_hash(user.password_hash, request.form.get("password", "")):
                session.clear(); session["user_id"] = user.id; session.permanent = True
                db.session.add(LoginLog(user_id=user.id, ip_address=request.remote_addr, status="success")); db.session.commit()
                return redirect(url_for("dashboard"))
            if user:
                db.session.add(LoginLog(user_id=user.id, ip_address=request.remote_addr, status="invalid")); db.session.commit()
            error = "Invalid email/username or password."
        return render_template("login.html", error=error)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        error = None
        if request.method == "POST":
            name = request.form.get("full_name", "").strip(); email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", ""); confirm = request.form.get("confirm_password", "")
            if not 2 <= len(name) <= 100 or "@" not in email or len(email) > 150:
                error = "Enter a valid name and email address."
            elif not 8 <= len(password) <= 128 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
                error = "Password must be 8–128 characters and contain a letter and a number."
            elif password != confirm:
                error = "Passwords do not match."
            elif User.query.filter_by(email=email).first():
                error = "An account with that email already exists."
            else:
                db.session.add(User(full_name=name, email=email, password_hash=generate_password_hash(password)))
                db.session.commit()
                return redirect(url_for("login", registered=1))
        return render_template("register.html", error=error)

    @app.get("/dashboard")
    @protected
    def dashboard():
        return render_template("dashboard.html")

    @app.get("/analytics")
    @protected
    def analytics_embed():
        return render_template("analytics_embed.html")

    @app.post("/logout")
    def logout():
        session.clear(); return redirect(url_for("login"))

    @app.get("/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok", database="reachable", environment=app.config["APP_ENV"])
        except SQLAlchemyError:
            db.session.rollback(); return jsonify(status="degraded", database="unreachable"), 503

    @app.get("/api/analytics")
    @protected
    def analytics():
        frame = pd.read_sql(db.select(SuperstoreOrder), db.engine)
        frame["order_date"] = pd.to_datetime(frame["order_date"])
        frame["year"] = frame.order_date.dt.year
        frame["month"] = frame.order_date.dt.month
        frame["month_name"] = frame.order_date.dt.strftime("%b")
        frame["quarter"] = frame.order_date.dt.quarter
        frame["fiscal_year"] = frame.year
        frame["fiscal_quarter"] = "FQ" + frame.quarter.astype(str)
        args = request.args
        for col, key in (("year", "year"), ("region", "region"), ("month", "month"), ("fiscal_year", "fiscal_year"), ("fiscal_quarter", "fiscal_quarter"), ("category", "category"), ("sub_category", "sub_category")):
            if args.get(key):
                values = args.get(key).split(",")
                frame = frame[frame[col].astype(str).isin(values)]
        def money(value): return round(float(value or 0), 2)
        def grouped(group, value="sales"):
            result = frame.groupby(group, dropna=False)[["sales", "profit"]].sum().reset_index()
            records = result.to_dict(orient="records")
            for record in records:
                for key, item in list(record.items()):
                    if hasattr(item, "item"):
                        record[key] = item.item()
                    if key in {"sales", "profit"}:
                        record[key] = money(record[key])
            return records
        total_sales = frame.sales.sum(); total_profit = frame.profit.sum()
        summary = {"sales": money(total_sales), "profit": money(total_profit), "margin": round(float(total_profit / total_sales * 100) if total_sales else 0, 2), "orders": int(frame.order_id.nunique()), "customers": int(frame.customer_id.nunique())}
        frame["period"] = frame.order_date.dt.to_period("M").astype(str)
        monthly = grouped("period")
        latest = frame.order_date.max() if len(frame) else pd.Timestamp.today()
        current_month = frame[frame.order_date.dt.to_period("M") == latest.to_period("M")]
        current_quarter = frame[(frame.order_date.dt.year == latest.year) & (frame.order_date.dt.quarter == latest.quarter)]
        current_year = frame[frame.order_date.dt.year == latest.year]
        period_kpis = {
            "mtd_sales": money(current_month.sales.sum()), "mtd_profit": money(current_month.profit.sum()),
            "qtd_sales": money(current_quarter.sales.sum()), "qtd_profit": money(current_quarter.profit.sum()),
            "ytd_sales": money(current_year.sales.sum()), "ytd_profit": money(current_year.profit.sum()),
        }
        loss = frame[frame.profit < 0]
        top_products = frame.groupby("product_name", as_index=False)[["sales", "profit"]].sum().sort_values("sales", ascending=False).head(10)
        top_products = [{"product_name": r.product_name, "sales": money(r.sales), "profit": money(r.profit)} for r in top_products.itertuples()]
        return jsonify(summary=summary, period_kpis=period_kpis, options={"years": sorted(frame.year.unique().tolist()), "regions": sorted(frame.region.dropna().unique().tolist()), "months": list(range(1, 13)), "quarters": ["FQ1", "FQ2", "FQ3", "FQ4"], "categories": sorted(frame.category.dropna().unique().tolist()), "sub_categories": sorted(frame.sub_category.dropna().unique().tolist())}, region=grouped("region"), year=grouped("year"), category=grouped("category"), segment=grouped("segment"), month=monthly, subcategory=grouped("sub_category"), product=top_products, state=grouped("state"), matrix=grouped(["category", "region"]), loss_orders=int(loss.order_id.nunique()), loss_amount=money(abs(loss.profit.sum())), avg_discount=round(float(frame.discount.mean() * 100 if len(frame) else 0), 2))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(__import__("os").environ.get("PORT", 5000)))
