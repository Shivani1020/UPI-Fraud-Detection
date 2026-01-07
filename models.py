from datetime import datetime
from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# =====================================================
# USER MODEL (NEW)
# =====================================================
class User(db.Model, UserMixin):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One user → many transactions
    transactions = db.relationship("Transaction", backref="user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# =====================================================
# TRANSACTION MODEL (MODIFIED)
# =====================================================
class Transaction(db.Model):
    __tablename__ = "transaction"

    id = db.Column(db.Integer, primary_key=True)

    # 🔑 LINK TO USER (NEW)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    amount = db.Column(db.Float, nullable=False)
    sender_id = db.Column(db.String(50), nullable=False)
    receiver_id = db.Column(db.String(50), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_fraud = db.Column(db.Boolean, default=False)
    risk_score = db.Column(db.Float, default=0.0)
    location = db.Column(db.String(100))
    device_id = db.Column(db.String(100))
    merchant_category = db.Column(db.String(50))

    # ✅ EXISTING METHOD (UNCHANGED)
    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "amount": self.amount,
            "sender_id": self.sender_id,
            "receiver_id": self.receiver_id,
            "transaction_type": self.transaction_type,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "is_fraud": self.is_fraud,
            "risk_score": self.risk_score,
            "location": self.location,
            "device_id": self.device_id,
            "merchant_category": self.merchant_category,
        }


# =====================================================
# FRAUD ALERT MODEL (SLIGHTLY MODIFIED)
# =====================================================
class FraudAlert(db.Model):
    __tablename__ = "fraud_alert"

    id = db.Column(db.Integer, primary_key=True)

    transaction_id = db.Column(
        db.Integer, db.ForeignKey("transaction.id"), nullable=False
    )

    # 🔑 OPTIONAL BUT RECOMMENDED
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    alert_type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_resolved = db.Column(db.Boolean, default=False)

    transaction = db.relationship(
        "Transaction", backref=db.backref("alerts", lazy=True)
    )

    user = db.relationship(
        "User", backref=db.backref("fraud_alerts", lazy=True)
    )
