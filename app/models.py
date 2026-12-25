
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint

db = SQLAlchemy()

# ==========================================
# 1. PATIENT MODEL
# ==========================================

class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    address = db.Column(db.Text, nullable=False)
    blood_group = db.Column(db.String(5))
    emergency_contact = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    appointments = db.relationship(
        "Appointment", back_populates="patient"
    )

    prescriptions = db.relationship(
        "Prescription", back_populates="patient"
    )

    invoices = db.relationship(
        "Invoice", back_populates="patient"
    )

    def __repr__(self):
        return f"<Patient {self.first_name} {self.last_name}>"

# ==========================================
# 2. DOCTOR MODEL
# ==========================================

class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    license_number = db.Column(db.String(50), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    appointments = db.relationship(
        "Appointment", back_populates="doctor"
    )

    prescriptions = db.relationship(
        "Prescription", back_populates="doctor"
    )

    def __repr__(self):
        return f"<Doctor Dr. {self.last_name}>"

# ==========================================
# 3. APPOINTMENT MODEL
# ==========================================

class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)

    patient_id = db.Column(
        db.Integer, db.ForeignKey("patients.id"), nullable=False
    )

    doctor_id = db.Column(
        db.Integer, db.ForeignKey("doctors.id"), nullable=False
    )

    appointment_date = db.Column(db.DateTime, nullable=False)
    reason = db.Column(db.Text, nullable=False)

    status = db.Column(
        db.String(20), nullable=False, default="Scheduled"
    )

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint(
            "doctor_id",
            "appointment_date",
            name="unique_doctor_appointment_time"
        ),
        CheckConstraint(
            "status IN ('Scheduled', 'Completed', 'Cancelled')",
            name="valid_appointment_status"
        ),
    )

    patient = db.relationship(
        "Patient", back_populates="appointments"
    )

    doctor = db.relationship(
        "Doctor", back_populates="appointments"
    )

    prescriptions = db.relationship(
        "Prescription", back_populates="appointment"
    )

    invoices = db.relationship(
        "Invoice", back_populates="appointment"
    )

    def __repr__(self):
        return f"<Appointment {self.id}>"

# ==========================================
# 4. PRESCRIPTION MODEL
# ==========================================

class Prescription(db.Model):
    __tablename__ = "prescriptions"

    id = db.Column(db.Integer, primary_key=True)

    patient_id = db.Column(
        db.Integer, db.ForeignKey("patients.id"), nullable=False
    )

    doctor_id = db.Column(
        db.Integer, db.ForeignKey("doctors.id"), nullable=False
    )

    appointment_id = db.Column(
        db.Integer, db.ForeignKey("appointments.id"), nullable=False
    )

    medication = db.Column(db.String(150), nullable=False)
    dosage = db.Column(db.String(100), nullable=False)
    frequency = db.Column(db.String(100), nullable=False)
    duration = db.Column(db.String(100), nullable=False)
    instructions = db.Column(db.Text)

    prescribed_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    patient = db.relationship(
        "Patient", back_populates="prescriptions"
    )

    doctor = db.relationship(
        "Doctor", back_populates="prescriptions"
    )

    appointment = db.relationship(
        "Appointment", back_populates="prescriptions"
    )

    def __repr__(self):
        return f"<Prescription {self.medication}>"

# ==========================================
# 5. INVOICE MODEL
# ==========================================

class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)

    invoice_number = db.Column(
        db.String(30), unique=True, nullable=False
    )

    patient_id = db.Column(
        db.Integer, db.ForeignKey("patients.id"), nullable=False
    )

    appointment_id = db.Column(
        db.Integer, db.ForeignKey("appointments.id"), nullable=True
    )

    description = db.Column(db.Text, nullable=False)

    total_amount = db.Column(
        db.Numeric(12, 2), nullable=False
    )

    status = db.Column(
        db.String(20), nullable=False, default="Unpaid"
    )

    issued_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    due_date = db.Column(db.Date, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "total_amount >= 0",
            name="nonnegative_invoice_amount"
        ),
        CheckConstraint(
            "status IN ('Unpaid', 'Partially Paid', 'Paid')",
            name="valid_invoice_status"
        ),
    )

    patient = db.relationship(
        "Patient", back_populates="invoices"
    )

    appointment = db.relationship(
        "Appointment", back_populates="invoices"
    )

    payments = db.relationship(
        "Payment", back_populates="invoice"
    )

    def __repr__(self):
        return f"<Invoice {self.invoice_number}>"

# ==========================================
# 6. PAYMENT MODEL
# ==========================================

class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)

    invoice_id = db.Column(
        db.Integer, db.ForeignKey("invoices.id"), nullable=False
    )

    amount = db.Column(
        db.Numeric(12, 2), nullable=False
    )

    payment_method = db.Column(
        db.String(30), nullable=False
    )

    transaction_reference = db.Column(
        db.String(100), unique=True, nullable=True
    )

    payment_date = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="positive_payment_amount"
        ),
        CheckConstraint(
            "payment_method IN ('Cash', 'Card', 'Bank Transfer')",
            name="valid_payment_method"
        ),
    )

    invoice = db.relationship(
        "Invoice", back_populates="payments"
    )

    def __repr__(self):
        return f"<Payment {self.id}>"