from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import Transaction, FraudAlert, User
from forms import TransactionForm, LoginForm, RegistrationForm
from fraud_detector import fraud_detector
from datetime import datetime, timedelta
from sqlalchemy import desc, func
import logging
from utils import get_sender_behavior
import pytz

main_bp = Blueprint("main", __name__)

IST = pytz.timezone("Asia/Kolkata")
# =====================================================
# AUTH ROUTES
# =====================================================

@main_bp.route("/")
def welcome():
    return render_template("welcome.html")


@main_bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()

    if form.validate_on_submit():

        # ✅ CHECK IF EMAIL ALREADY EXISTS
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash("Email already registered. Please login.", "warning")
            return redirect(url_for("main.login"))

        user = User(
            username=form.username.data,
            email=form.email.data
        )
        user.set_password(form.password.data)

        db.session.add(user)
        db.session.commit()

        flash("Registration successful! Please login.", "success")
        return redirect(url_for("main.login"))

    return render_template("register.html", form=form)



@main_bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()

        if user and user.check_password(form.password.data):
            login_user(user)
            print("✅ LOGIN SUCCESS:", current_user.is_authenticated)
            return redirect(url_for("main.dashboard"))

        flash("Invalid email or password", "danger")

    return render_template("login.html", form=form)



@main_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.login"))

# =====================================================
# DASHBOARD (USER-SPECIFIC)
# =====================================================

@main_bp.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    # -------------------------
    # User-specific transactions
    # -------------------------
    recent_transactions = (
        Transaction.query
        .filter_by(user_id=current_user.id)
        .order_by(desc(Transaction.timestamp))
        .limit(10)
        .all()
    )

    for t in recent_transactions:
        t.ist_time = t.timestamp.replace(tzinfo=pytz.utc).astimezone(IST)

    total_transactions = Transaction.query.filter_by(
        user_id=current_user.id
    ).count()

    fraud_transactions = Transaction.query.filter_by(
        user_id=current_user.id,
        is_fraud=True
    ).count()

    fraud_rate = (fraud_transactions / max(total_transactions, 1)) * 100

    recent_alerts = (
        FraudAlert.query
        .filter_by(user_id=current_user.id, is_resolved=False)
        .order_by(desc(FraudAlert.timestamp))
        .limit(5)
        .all()
    )

    last_24h = datetime.utcnow() - timedelta(hours=24)

    transactions_24h = (
        Transaction.query
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.timestamp >= last_24h
        )
        .all()
    )

    hours = [f"{i:02d}:00" for i in range(24)]
    transaction_counts = [0] * 24

    for txn in transactions_24h:
        # Convert UTC → IST
        ist_time = txn.timestamp.replace(tzinfo=pytz.utc).astimezone(IST)
        hour_index = ist_time.hour
        transaction_counts[hour_index] += 1
    chart_data = {
        "hours": hours,
        "transaction_counts": transaction_counts
    }

    avg_amount = (
        db.session.query(func.avg(Transaction.amount))
        .filter(Transaction.user_id == current_user.id)
        .scalar()
    )

    avg_amount = avg_amount or 0

    stats = {
        "total_transactions": total_transactions,
        "fraud_transactions": fraud_transactions,
        "fraud_rate": round(fraud_rate, 2),
        "avg_transaction_amount": round(avg_amount, 2)
    }

    return render_template(
        "dashboard.html",
        stats=stats,
        recent_transactions=recent_transactions,
        recent_alerts=recent_alerts,
        chart_data=chart_data
    )


# =====================================================
# TEST TRANSACTION
# =====================================================

@main_bp.route("/test-transaction", methods=["GET", "POST"])
@login_required
def test_transaction():
    form = TransactionForm()

    if form.validate_on_submit():
        transaction_data = {
            "amount": form.amount.data,
            "sender_id": form.sender_id.data,
            "receiver_id": form.receiver_id.data,
            "transaction_type": form.transaction_type.data,
            "location": form.location.data or "",
            "device_id": form.device_id.data or "",
            "merchant_category": form.merchant_category.data or "OTHER",
            "timestamp": datetime.utcnow(),
        }

        try:
            fraud_probability, risk_level = fraud_detector.predict_fraud(transaction_data)
            is_fraud = fraud_probability > 0.5

            # ✅ SAVE WITH USER ID
            transaction = Transaction(
                user_id=current_user.id,
                amount=transaction_data["amount"],
                sender_id=transaction_data["sender_id"],
                receiver_id=transaction_data["receiver_id"],
                transaction_type=transaction_data["transaction_type"],
                location=transaction_data["location"],
                device_id=transaction_data["device_id"],
                merchant_category=transaction_data["merchant_category"],
                is_fraud=is_fraud,
                risk_score=fraud_probability,
                timestamp=transaction_data["timestamp"],
            )

            db.session.add(transaction)
            db.session.commit()

            # ✅ USER-SPECIFIC FRAUD ALERT
            if fraud_probability > 0.7:
                reasons = fraud_detector.get_fraud_reasons(transaction_data, fraud_probability)

                alert = FraudAlert(
                    transaction_id=transaction.id,
                    user_id=current_user.id,
                    alert_type="HIGH_RISK_TRANSACTION",
                    severity=risk_level,
                    message=", ".join(reasons),
                )

                db.session.add(alert)
                db.session.commit()

                flash("High-risk transaction detected!", "danger")
            else:
                flash("Transaction processed successfully.", "success")

            return redirect(url_for("main.transaction_result", transaction_id=transaction.id))

        except Exception as e:
            logging.error(f"Transaction error: {e}")
            flash("Error processing transaction.", "danger")

    return render_template("test_transaction.html", form=form)

# =====================================================
# TRANSACTION RESULT
# =====================================================

@main_bp.route("/transaction/<int:transaction_id>")
@login_required
def transaction_result(transaction_id):
    transaction = Transaction.query.filter_by(
        id=transaction_id,
        user_id=current_user.id
    ).first_or_404()

    ml_reasons = fraud_detector.get_fraud_reasons(
        transaction.to_dict(),
        transaction.risk_score
    )

    alerts = FraudAlert.query.filter_by(
        transaction_id=transaction_id,
        user_id=current_user.id
    ).all()

    return render_template(
        "transaction_result.html",
        transaction=transaction,
        reasons=ml_reasons,
        alerts=alerts,
        adjusted_risk=transaction.risk_score
    )

# =====================================================
# ALERT APIs (USER-SAFE)
# =====================================================

@main_bp.route("/api/alerts")
@login_required
def api_alerts():
    alerts = (
        FraudAlert.query
        .filter_by(user_id=current_user.id, is_resolved=False)
        .order_by(desc(FraudAlert.timestamp))
        .limit(10)
        .all()
    )
    return jsonify([{
        "id": a.id,
        "message": a.message,
        "severity": a.severity,
        "timestamp": a.timestamp.isoformat()
    } for a in alerts])


@main_bp.route("/resolve-alert/<int:alert_id>", methods=["POST"])
@login_required
def resolve_alert(alert_id):
    alert = FraudAlert.query.filter_by(
        id=alert_id,
        user_id=current_user.id
    ).first_or_404()

    alert.is_resolved = True
    db.session.commit()
    flash("Alert resolved.", "success")
    return redirect(url_for("main.dashboard"))

@main_bp.route("/health")
def health():
    return "OK"

