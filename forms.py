from flask_wtf import FlaskForm
from wtforms import (
    FloatField,
    StringField,
    SelectField,
    SubmitField,
    PasswordField
)
from wtforms.validators import (
    DataRequired,
    NumberRange,
    Length,
    Regexp,
    ValidationError,
    Email
)

# =====================================================
# TRANSACTION FORM
# =====================================================
class TransactionForm(FlaskForm):
    # ✅ Regex for UPI ID validation
    upi_regex = r'^[a-zA-Z0-9._]{2,50}@[a-zA-Z]{2,20}$'

    amount = FloatField(
        'Transaction Amount',
        validators=[
            DataRequired(message="Amount is required"),
            NumberRange(
                min=0.01,
                max=1_000_000,
                message="Amount must be between ₹0.01 and ₹10,00,000"
            )
        ],
        render_kw={"placeholder": "Enter amount (₹)"}
    )

    sender_id = StringField(
        "Sender UPI ID",
        validators=[
            DataRequired(message="Sender UPI ID is required"),
            Regexp(
                upi_regex,
                message="Invalid UPI ID format (example: name@bank)"
            )
        ],
        render_kw={"placeholder": "e.g. shiva@okicici"}
    )

    receiver_id = StringField(
        "Receiver UPI ID",
        validators=[
            DataRequired(message="Receiver UPI ID is required"),
            Regexp(
                upi_regex,
                message="Invalid UPI ID format (example: name@bank)"
            )
        ],
        render_kw={"placeholder": "e.g. shop@ybl"}
    )

    transaction_type = SelectField(
        'Transaction Type',
        choices=[
            ('P2P', 'Person to Person'),
            ('P2M', 'Person to Merchant'),
            ('P2B', 'Person to Business')
        ],
        validators=[DataRequired(message="Transaction type is required")]
    )

    location = StringField(
        'Location',
        validators=[Length(max=100)],
        render_kw={"placeholder": "City, State (optional)"}
    )

    device_id = StringField(
        'Device ID',
        validators=[Length(max=100)],
        render_kw={"placeholder": "Device identifier (optional)"}
    )

    merchant_category = SelectField(
        'Merchant Category',
        choices=[
            ('', 'Select Category'),
            ('FOOD', 'Food & Dining'),
            ('RETAIL', 'Retail Shopping'),
            ('FUEL', 'Fuel & Gas'),
            ('HEALTHCARE', 'Healthcare'),
            ('EDUCATION', 'Education'),
            ('ENTERTAINMENT', 'Entertainment'),
            ('TRAVEL', 'Travel & Transport'),
            ('UTILITIES', 'Utilities'),
            ('OTHER', 'Other')
        ]
    )

    submit = SubmitField('Analyze Transaction')

    # ✅ Custom validation
    def validate_receiver_id(self, field):
        if field.data == self.sender_id.data:
            raise ValidationError(
                "Sender and Receiver UPI ID cannot be the same"
            )

# =====================================================
# REGISTRATION FORM
# =====================================================
class RegistrationForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[DataRequired(), Length(min=3, max=50)]
    )
    email = StringField(
        "Email",
        validators=[DataRequired(), Email()]
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=6)]
    )
    submit = SubmitField("Register")

# =====================================================
# LOGIN FORM
# =====================================================
class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[DataRequired(), Email()]
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )
    submit = SubmitField("Login")
