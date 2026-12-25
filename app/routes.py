import csv
import io
import uuid
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from app.models import (
    db,
    Patient,
    Doctor,
    Appointment,
    Prescription,
    Invoice,
    Payment
)

main = Blueprint("main", __name__)

@main.route("/")
def dashboard():
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    total_appointments = Appointment.query.count()
    total_invoices = Invoice.query.count()

    pending_invoices = Invoice.query.filter_by(status="Unpaid").count()

    return render_template(
        "dashboard.html",
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_appointments=total_appointments,
        total_invoices=total_invoices,
        pending_invoices=pending_invoices
    )

# REPORTS DASHBOARD

@main.route("/reports")
def reports():

    # Patient and doctor statistics
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()

    # Appointment statistics
    total_appointments = Appointment.query.count()

    scheduled_appointments = Appointment.query.filter_by(
        status="Scheduled"
    ).count()

    completed_appointments = Appointment.query.filter_by(
        status="Completed"
    ).count()

    cancelled_appointments = Appointment.query.filter_by(
        status="Cancelled"
    ).count()

    # Invoice statistics
    total_invoices = Invoice.query.count()

    paid_invoices = Invoice.query.filter_by(
        status="Paid"
    ).count()

    unpaid_invoices = Invoice.query.filter_by(
        status="Unpaid"
    ).count()

    partially_paid_invoices = Invoice.query.filter_by(
        status="Partially Paid"
    ).count()

    # Total revenue collected from recorded payments
    total_revenue = db.session.query(
        db.func.coalesce(db.func.sum(Payment.amount), 0)
    ).scalar()

    # Calculate outstanding balances
    all_invoices = Invoice.query.all()

    total_outstanding = sum(
        (
            calculate_invoice_balance(invoice)[1]
            for invoice in all_invoices
        ),
        Decimal("0.00")
    )

    return render_template(
        "reports.html",
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_appointments=total_appointments,
        scheduled_appointments=scheduled_appointments,
        completed_appointments=completed_appointments,
        cancelled_appointments=cancelled_appointments,
        total_invoices=total_invoices,
        paid_invoices=paid_invoices,
        unpaid_invoices=unpaid_invoices,
        partially_paid_invoices=partially_paid_invoices,
        total_revenue=total_revenue,
        total_outstanding=total_outstanding
    )


@main.route("/reports/export")
def export_reports():
    # Collect the same statistics displayed on the Reports page.
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    total_appointments = Appointment.query.count()

    scheduled_appointments = Appointment.query.filter_by(
        status="Scheduled"
    ).count()
    completed_appointments = Appointment.query.filter_by(
        status="Completed"
    ).count()
    cancelled_appointments = Appointment.query.filter_by(
        status="Cancelled"
    ).count()

    total_invoices = Invoice.query.count()
    paid_invoices = Invoice.query.filter_by(status="Paid").count()
    unpaid_invoices = Invoice.query.filter_by(status="Unpaid").count()
    partially_paid_invoices = Invoice.query.filter_by(
        status="Partially Paid"
    ).count()

    total_revenue = db.session.query(
        db.func.coalesce(db.func.sum(Payment.amount), 0)
    ).scalar()

    total_outstanding = sum(
        (calculate_invoice_balance(invoice)[1] for invoice in Invoice.query.all()),
        Decimal("0.00")
    )

    # Build the CSV file in memory and return it as a download.
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["CarePoint Hospital Management System"])
    writer.writerow(["Report", "Value"])
    writer.writerow(["Total Patients", total_patients])
    writer.writerow(["Total Doctors", total_doctors])
    writer.writerow(["Total Appointments", total_appointments])
    writer.writerow(["Scheduled Appointments", scheduled_appointments])
    writer.writerow(["Completed Appointments", completed_appointments])
    writer.writerow(["Cancelled Appointments", cancelled_appointments])
    writer.writerow(["Total Invoices", total_invoices])
    writer.writerow(["Paid Invoices", paid_invoices])
    writer.writerow(["Unpaid Invoices", unpaid_invoices])
    writer.writerow(["Partially Paid Invoices", partially_paid_invoices])
    writer.writerow(["Total Revenue", str(total_revenue)])
    writer.writerow(["Outstanding Balance", str(total_outstanding)])

    response = Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                "attachment; filename=carepoint_hospital_report.csv"
        }
    )
    return response


# PATIENT MANAGEMENT

@main.route("/patients")
def patients():
    search = request.args.get("search", "").strip()

    query = Patient.query

    if search:
        query = query.filter(
            db.or_(
                Patient.first_name.ilike(f"%{search}%"),
                Patient.last_name.ilike(f"%{search}%"),
                Patient.phone.ilike(f"%{search}%")
            )
        )

    all_patients = query.order_by(Patient.id.desc()).all()

    return render_template(
        "patients.html",
        patients=all_patients,
        search=search
    )

@main.route("/patients/add", methods=["GET", "POST"])
def add_patient():

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        date_of_birth = request.form.get("date_of_birth", "")
        gender = request.form.get("gender", "")
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None
        address = request.form.get("address", "").strip()
        blood_group = request.form.get("blood_group", "").strip()
        emergency_contact = request.form.get("emergency_contact", "").strip()

        if not all([first_name, last_name, date_of_birth, gender, phone, address]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.add_patient"))

        try:
            birth_date = date.fromisoformat(date_of_birth)
        except ValueError:
            flash("Please enter a valid date of birth.", "error")
            return redirect(url_for("main.add_patient"))

        if birth_date > date.today():
            flash("Date of birth cannot be in the future.", "error")
            return redirect(url_for("main.add_patient"))

        if email and Patient.query.filter_by(email=email).first():
            flash("A patient with this email already exists.", "error")
            return redirect(url_for("main.add_patient"))

        new_patient = Patient(
            first_name=first_name,
            last_name=last_name,
            date_of_birth=birth_date,
            gender=gender,
            phone=phone,
            email=email,
            address=address,
            blood_group=blood_group or None,
            emergency_contact=emergency_contact or None
        )

        try:
            db.session.add(new_patient)
            db.session.commit()
            flash("Patient registered successfully.", "success")
            return redirect(url_for("main.patients"))

        except Exception:
            db.session.rollback()
            flash("An error occurred while registering the patient.", "error")

    return render_template("add_patient.html", today=date.today().isoformat())

# VIEW INDIVIDUAL PATIENT

@main.route("/patients/<int:patient_id>")
def view_patient(patient_id):
    patient = db.session.get(Patient, patient_id)

    if patient is None:
        flash("Patient record not found.", "error")
        return redirect(url_for("main.patients"))

    return render_template("view_patient.html", patient=patient)


# EDIT PATIENT

@main.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
def edit_patient(patient_id):
    patient = db.session.get(Patient, patient_id)

    if patient is None:
        flash("Patient record not found.", "error")
        return redirect(url_for("main.patients"))

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None
        address = request.form.get("address", "").strip()

        if not all([first_name, last_name, phone, address]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.edit_patient", patient_id=patient.id))

        if email and Patient.query.filter(
            Patient.email == email,
            Patient.id != patient.id
        ).first():
            flash("This email is already assigned to another patient.", "error")
            return redirect(url_for("main.edit_patient", patient_id=patient.id))

        try:
            patient.first_name = first_name
            patient.last_name = last_name
            patient.phone = phone
            patient.email = email
            patient.address = address

            db.session.commit()

            flash("Patient information updated successfully.", "success")
            return redirect(url_for("main.view_patient", patient_id=patient.id))

        except Exception:
            db.session.rollback()
            flash("An error occurred while updating the patient.", "error")

    return render_template("edit_patient.html", patient=patient)


# DELETE PATIENT

@main.route("/patients/<int:patient_id>/delete", methods=["POST"])
def delete_patient(patient_id):
    patient = db.session.get(Patient, patient_id)

    if patient is None:
        flash("Patient record not found.", "error")
        return redirect(url_for("main.patients"))

    try:
        db.session.delete(patient)
        db.session.commit()

        flash("Patient record deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        flash(
            "This patient cannot be deleted because related records exist.",
            "error"
        )

    return redirect(url_for("main.patients"))

# DOCTOR MANAGEMENT

@main.route("/doctors")
def doctors():
    search = request.args.get("search", "").strip()

    query = Doctor.query

    if search:
        query = query.filter(
            db.or_(
                Doctor.first_name.ilike(f"%{search}%"),
                Doctor.last_name.ilike(f"%{search}%"),
                Doctor.specialization.ilike(f"%{search}%")
            )
        )

    all_doctors = query.order_by(Doctor.id.desc()).all()

    return render_template(
        "doctors.html",
        doctors=all_doctors,
        search=search
    )


# REGISTER DOCTOR

@main.route("/doctors/add", methods=["GET", "POST"])
def add_doctor():

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        specialization = request.form.get("specialization", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        license_number = request.form.get("license_number", "").strip()

        if not all([
            first_name,
            last_name,
            specialization,
            phone,
            email,
            license_number
        ]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.add_doctor"))

        if Doctor.query.filter_by(email=email).first():
            flash("A doctor with this email already exists.", "error")
            return redirect(url_for("main.add_doctor"))

        if Doctor.query.filter_by(license_number=license_number).first():
            flash("This license number is already registered.", "error")
            return redirect(url_for("main.add_doctor"))

        new_doctor = Doctor(
            first_name=first_name,
            last_name=last_name,
            specialization=specialization,
            phone=phone,
            email=email,
            license_number=license_number
        )

        try:
            db.session.add(new_doctor)
            db.session.commit()

            flash("Doctor registered successfully.", "success")
            return redirect(url_for("main.doctors"))

        except Exception:
            db.session.rollback()
            flash("An error occurred while registering the doctor.", "error")

    return render_template("add_doctor.html")

# VIEW INDIVIDUAL DOCTOR

@main.route("/doctors/<int:doctor_id>")
def view_doctor(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)

    if doctor is None:
        flash("Doctor record not found.", "error")
        return redirect(url_for("main.doctors"))

    return render_template("view_doctor.html", doctor=doctor)


# EDIT DOCTOR

@main.route("/doctors/<int:doctor_id>/edit", methods=["GET", "POST"])
def edit_doctor(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)

    if doctor is None:
        flash("Doctor record not found.", "error")
        return redirect(url_for("main.doctors"))

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        specialization = request.form.get("specialization", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        license_number = request.form.get("license_number", "").strip()

        if not all([
            first_name,
            last_name,
            specialization,
            phone,
            email,
            license_number
        ]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.edit_doctor", doctor_id=doctor.id))

        if Doctor.query.filter(
            Doctor.email == email,
            Doctor.id != doctor.id
        ).first():
            flash("This email is already assigned to another doctor.", "error")
            return redirect(url_for("main.edit_doctor", doctor_id=doctor.id))

        if Doctor.query.filter(
            Doctor.license_number == license_number,
            Doctor.id != doctor.id
        ).first():
            flash("This license number is already registered.", "error")
            return redirect(url_for("main.edit_doctor", doctor_id=doctor.id))

        try:
            doctor.first_name = first_name
            doctor.last_name = last_name
            doctor.specialization = specialization
            doctor.phone = phone
            doctor.email = email
            doctor.license_number = license_number

            db.session.commit()

            flash("Doctor information updated successfully.", "success")
            return redirect(url_for("main.view_doctor", doctor_id=doctor.id))

        except Exception:
            db.session.rollback()
            flash("An error occurred while updating the doctor.", "error")

    return render_template("edit_doctor.html", doctor=doctor)

# DELETE DOCTOR

@main.route("/doctors/<int:doctor_id>/delete", methods=["POST"])
def delete_doctor(doctor_id):
    doctor = db.session.get(Doctor, doctor_id)

    if doctor is None:
        flash("Doctor record not found.", "error")
        return redirect(url_for("main.doctors"))

    if doctor.appointments or doctor.prescriptions:
        flash(
            "This doctor cannot be deleted because related medical records exist.",
            "error"
        )
        return redirect(url_for("main.doctors"))

    try:
        db.session.delete(doctor)
        db.session.commit()

        flash("Doctor record deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        flash("An error occurred while deleting the doctor.", "error")

    return redirect(url_for("main.doctors"))

    # APPOINTMENT MANAGEMENT

# APPOINTMENT MANAGEMENT

@main.route("/appointments")
def appointments():
    search = request.args.get("search", "").strip()

    query = Appointment.query.join(Patient).join(Doctor)

    if search:
        query = query.filter(
            db.or_(
                Patient.first_name.ilike(f"%{search}%"),
                Patient.last_name.ilike(f"%{search}%"),
                Doctor.first_name.ilike(f"%{search}%"),
                Doctor.last_name.ilike(f"%{search}%"),
                Appointment.reason.ilike(f"%{search}%")
            )
        )

    all_appointments = query.order_by(
        Appointment.appointment_date.desc()
    ).all()

    current_time = datetime.now()

    return render_template(
        "appointments.html",
        appointments=all_appointments,
        search=search,
        current_time=current_time
    )


# SCHEDULE NEW APPOINTMENT

@main.route("/appointments/add", methods=["GET", "POST"])
def add_appointment():

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        doctor_id = request.form.get("doctor_id", type=int)
        appointment_date = request.form.get("appointment_date", "").strip()
        reason = request.form.get("reason", "").strip()

        if not all([patient_id, doctor_id, appointment_date, reason]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.add_appointment"))

        patient = db.session.get(Patient, patient_id)
        doctor = db.session.get(Doctor, doctor_id)

        if patient is None or doctor is None:
            flash("Please select a valid patient and doctor.", "error")
            return redirect(url_for("main.add_appointment"))

        try:
            appointment_datetime = datetime.fromisoformat(appointment_date)
        except ValueError:
            flash("Please enter a valid appointment date and time.", "error")
            return redirect(url_for("main.add_appointment"))

        if appointment_datetime <= datetime.now():
            flash("Appointment must be scheduled for a future date and time.", "error")
            return redirect(url_for("main.add_appointment"))

        existing_appointment = Appointment.query.filter_by(
            doctor_id=doctor_id,
            appointment_date=appointment_datetime
        ).first()

        if existing_appointment:
            flash("This doctor already has an appointment at that time.", "error")
            return redirect(url_for("main.add_appointment"))

        new_appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appointment_datetime,
            reason=reason,
            status="Scheduled"
        )

        try:
            db.session.add(new_appointment)
            db.session.commit()

            flash("Appointment scheduled successfully.", "success")
            return redirect(url_for("main.appointments"))

        except Exception:
            db.session.rollback()
            flash("An error occurred while scheduling the appointment.", "error")

    patients = Patient.query.order_by(Patient.first_name).all()
    doctors = Doctor.query.order_by(Doctor.first_name).all()

    return render_template(
        "add_appointment.html",
        patients=patients,
        doctors=doctors
    )

# VIEW INDIVIDUAL APPOINTMENT

@main.route("/appointments/<int:appointment_id>")
def view_appointment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)

    if appointment is None:
        flash("Appointment record not found.", "error")
        return redirect(url_for("main.appointments"))

    return render_template(
        "view_appointment.html",
        appointment=appointment
    )


# EDIT APPOINTMENT

@main.route("/appointments/<int:appointment_id>/edit", methods=["GET", "POST"])
def edit_appointment(appointment_id):
    appointment = db.session.get(Appointment, appointment_id)

    if appointment is None:
        flash("Appointment record not found.", "error")
        return redirect(url_for("main.appointments"))

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        doctor_id = request.form.get("doctor_id", type=int)
        appointment_date = request.form.get("appointment_date", "").strip()
        reason = request.form.get("reason", "").strip()
        status = request.form.get("status", "").strip()

        if not all([patient_id, doctor_id, appointment_date, reason, status]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for(
                "main.edit_appointment",
                appointment_id=appointment.id
            ))

        patient = db.session.get(Patient, patient_id)
        doctor = db.session.get(Doctor, doctor_id)

        if patient is None or doctor is None:
            flash("Please select a valid patient and doctor.", "error")
            return redirect(url_for(
                "main.edit_appointment",
                appointment_id=appointment.id
            ))

        try:
            new_datetime = datetime.fromisoformat(appointment_date)
        except ValueError:
            flash("Please enter a valid appointment date and time.", "error")
            return redirect(url_for(
                "main.edit_appointment",
                appointment_id=appointment.id
            ))

        if new_datetime <= datetime.now() and status == "Scheduled":
            flash("A scheduled appointment must have a future date and time.", "error")
            return redirect(url_for(
                "main.edit_appointment",
                appointment_id=appointment.id
            ))

        if status not in ["Scheduled", "Completed", "Cancelled"]:
            flash("Please select a valid appointment status.", "error")
            return redirect(url_for(
                "main.edit_appointment",
                appointment_id=appointment.id
            ))

        conflicting_appointment = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == new_datetime,
            Appointment.id != appointment.id
        ).first()

        if conflicting_appointment:
            flash("This doctor already has an appointment at that time.", "error")
            return redirect(url_for(
                "main.edit_appointment",
                appointment_id=appointment.id
            ))

        try:
            appointment.patient_id = patient_id
            appointment.doctor_id = doctor_id
            appointment.appointment_date = new_datetime
            appointment.reason = reason
            appointment.status = status

            db.session.commit()

            flash("Appointment updated successfully.", "success")
            return redirect(url_for(
                "main.view_appointment",
                appointment_id=appointment.id
            ))

        except Exception:
            db.session.rollback()
            flash("An error occurred while updating the appointment.", "error")

    patients = Patient.query.order_by(Patient.first_name).all()
    doctors = Doctor.query.order_by(Doctor.first_name).all()

    return render_template(
        "edit_appointment.html",
        appointment=appointment,
        patients=patients,
        doctors=doctors
    )

# PRESCRIPTION MANAGEMENT

@main.route("/prescriptions")
def prescriptions():
    search = request.args.get("search", "").strip()

    query = Prescription.query.join(Patient).join(Doctor)

    if search:
        query = query.filter(
            db.or_(
                Patient.first_name.ilike(f"%{search}%"),
                Patient.last_name.ilike(f"%{search}%"),
                Doctor.first_name.ilike(f"%{search}%"),
                Doctor.last_name.ilike(f"%{search}%"),
                Prescription.medication.ilike(f"%{search}%")
            )
        )

    all_prescriptions = query.order_by(
        Prescription.prescribed_at.desc()
    ).all()

    return render_template(
        "prescriptions.html",
        prescriptions=all_prescriptions,
        search=search
    )

# ADD NEW PRESCRIPTION

@main.route("/prescriptions/add", methods=["GET", "POST"])
def add_prescription():

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        doctor_id = request.form.get("doctor_id", type=int)
        appointment_id = request.form.get("appointment_id", type=int)

        medication = request.form.get("medication", "").strip()
        dosage = request.form.get("dosage", "").strip()
        frequency = request.form.get("frequency", "").strip()
        duration = request.form.get("duration", "").strip()
        instructions = request.form.get("instructions", "").strip()

        if not all([
            patient_id, doctor_id, appointment_id,
            medication, dosage, frequency, duration
        ]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.add_prescription"))

        appointment = db.session.get(Appointment, appointment_id)

        if appointment is None:
            flash("Please select a valid appointment.", "error")
            return redirect(url_for("main.add_prescription"))

        if (
            appointment.patient_id != patient_id
            or appointment.doctor_id != doctor_id
        ):
            flash(
                "The selected patient and doctor must match the appointment.",
                "error"
            )
            return redirect(url_for("main.add_prescription"))

        if appointment.status != "Completed":
            flash(
                "A prescription can only be issued for a completed appointment.",
                "error"
            )
            return redirect(url_for("main.add_prescription"))

        new_prescription = Prescription(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_id=appointment_id,
            medication=medication,
            dosage=dosage,
            frequency=frequency,
            duration=duration,
            instructions=instructions
        )

        try:
            db.session.add(new_prescription)
            db.session.commit()

            flash("Prescription created successfully.", "success")
            return redirect(url_for("main.prescriptions"))

        except Exception:
            db.session.rollback()
            flash(
                "An error occurred while creating the prescription.",
                "error"
            )

    patients = Patient.query.order_by(Patient.first_name).all()
    doctors = Doctor.query.order_by(Doctor.first_name).all()

    appointments = Appointment.query.filter_by(
        status="Completed"
    ).order_by(Appointment.appointment_date.desc()).all()

    return render_template(
        "add_prescription.html",
        patients=patients,
        doctors=doctors,
        appointments=appointments
    )    

# VIEW INDIVIDUAL PRESCRIPTION

@main.route("/prescriptions/<int:prescription_id>")
def view_prescription(prescription_id):

    prescription = db.session.get(Prescription, prescription_id)

    if prescription is None:
        flash("Prescription record not found.", "error")
        return redirect(url_for("main.prescriptions"))

    return render_template(
        "view_prescription.html",
        prescription=prescription
    )

# EDIT PRESCRIPTION

@main.route("/prescriptions/<int:prescription_id>/edit", methods=["GET", "POST"])
def edit_prescription(prescription_id):

    prescription = db.session.get(Prescription, prescription_id)

    if prescription is None:
        flash("Prescription record not found.", "error")
        return redirect(url_for("main.prescriptions"))

    if request.method == "POST":
        patient_id = request.form.get("patient_id", type=int)
        doctor_id = request.form.get("doctor_id", type=int)
        appointment_id = request.form.get("appointment_id", type=int)

        medication = request.form.get("medication", "").strip()
        dosage = request.form.get("dosage", "").strip()
        frequency = request.form.get("frequency", "").strip()
        duration = request.form.get("duration", "").strip()
        instructions = request.form.get("instructions", "").strip()

        if not all([
            patient_id, doctor_id, appointment_id,
            medication, dosage, frequency, duration
        ]):
            flash("Please complete all required fields.", "error")
            return redirect(
                url_for("main.edit_prescription",
                        prescription_id=prescription_id)
            )

        appointment = db.session.get(Appointment, appointment_id)

        if appointment is None:
            flash("Please select a valid appointment.", "error")
            return redirect(
                url_for("main.edit_prescription",
                        prescription_id=prescription_id)
            )

        if (
            appointment.patient_id != patient_id
            or appointment.doctor_id != doctor_id
        ):
            flash(
                "The selected patient and doctor must match the appointment.",
                "error"
            )
            return redirect(
                url_for("main.edit_prescription",
                        prescription_id=prescription_id)
            )

        if appointment.status != "Completed":
            flash(
                "Prescriptions can only be linked to completed appointments.",
                "error"
            )
            return redirect(
                url_for("main.edit_prescription",
                        prescription_id=prescription_id)
            )

        prescription.patient_id = patient_id
        prescription.doctor_id = doctor_id
        prescription.appointment_id = appointment_id
        prescription.medication = medication
        prescription.dosage = dosage
        prescription.frequency = frequency
        prescription.duration = duration
        prescription.instructions = instructions

        try:
            db.session.commit()
            flash("Prescription updated successfully.", "success")
            return redirect(
                url_for("main.view_prescription",
                        prescription_id=prescription_id)
            )

        except Exception:
            db.session.rollback()
            flash("An error occurred while updating the prescription.", "error")

    patients = Patient.query.order_by(Patient.first_name).all()
    doctors = Doctor.query.order_by(Doctor.first_name).all()

    appointments = Appointment.query.filter_by(
        status="Completed"
    ).order_by(Appointment.appointment_date.desc()).all()

    return render_template(
        "edit_prescription.html",
        prescription=prescription,
        patients=patients,
        doctors=doctors,
        appointments=appointments
    )

# DELETE PRESCRIPTION

@main.route("/prescriptions/<int:prescription_id>/delete", methods=["POST"])
def delete_prescription(prescription_id):

    prescription = db.session.get(Prescription, prescription_id)

    if prescription is None:
        flash("Prescription record not found.", "error")
        return redirect(url_for("main.prescriptions"))

    try:
        db.session.delete(prescription)
        db.session.commit()

        flash("Prescription deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        flash("An error occurred while deleting the prescription.", "error")

    return redirect(url_for("main.prescriptions"))

# MARK APPOINTMENT AS COMPLETED

@main.route("/appointments/<int:appointment_id>/complete", methods=["POST"])
def complete_appointment(appointment_id):

    appointment = db.session.get(Appointment, appointment_id)

    if appointment is None:
        flash("Appointment not found.", "error")
        return redirect(url_for("main.appointments"))

    if appointment.status != "Scheduled":
        flash("Only scheduled appointments can be completed.", "error")
        return redirect(url_for("main.appointments"))

    if appointment.appointment_date > datetime.now():
        flash("You cannot complete an appointment before its scheduled time.", "error")
        return redirect(url_for("main.appointments"))

    appointment.status = "Completed"

    try:
        db.session.commit()
        flash("Appointment marked as completed.", "success")
    except Exception:
        db.session.rollback()
        flash("Could not update appointment status.", "error")

    return redirect(url_for("main.appointments"))


# CANCEL APPOINTMENT

@main.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
def cancel_appointment(appointment_id):

    appointment = db.session.get(Appointment, appointment_id)

    if appointment is None:
        flash("Appointment not found.", "error")
        return redirect(url_for("main.appointments"))

    if appointment.status != "Scheduled":
        flash("Only scheduled appointments can be cancelled.", "error")
        return redirect(url_for("main.appointments"))

    appointment.status = "Cancelled"

    try:
        db.session.commit()
        flash("Appointment cancelled successfully.", "success")
    except Exception:
        db.session.rollback()
        flash("Could not cancel appointment.", "error")

    return redirect(url_for("main.appointments"))

# CALCULATE INVOICE PAYMENT DETAILS

def calculate_invoice_balance(invoice):

    total_paid = sum(
        payment.amount for payment in invoice.payments
    )

    balance = invoice.total_amount - total_paid

    return total_paid, balance

# CREATE NEW INVOICE

@main.route("/invoices/add", methods=["GET", "POST"])
def add_invoice():

    if request.method == "POST":

        patient_id = request.form.get("patient_id", type=int)
        appointment_id = request.form.get("appointment_id", type=int)

        description = request.form.get("description", "").strip()
        amount_input = request.form.get("total_amount", "").strip()
        due_date_input = request.form.get("due_date", "").strip()

        if not all([patient_id, description, amount_input, due_date_input]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("main.add_invoice"))

        patient = db.session.get(Patient, patient_id)

        if patient is None:
            flash("Please select a valid patient.", "error")
            return redirect(url_for("main.add_invoice"))

        try:
            total_amount = Decimal(amount_input)

            if not total_amount.is_finite() or total_amount <= 0:
                raise ValueError

            due_date = date.fromisoformat(due_date_input)

        except (InvalidOperation, ValueError):
            flash("Enter a valid amount and due date.", "error")
            return redirect(url_for("main.add_invoice"))

        if appointment_id:
            appointment = db.session.get(Appointment, appointment_id)

            if appointment is None or appointment.patient_id != patient_id:
                flash(
                    "The selected appointment does not belong to this patient.",
                    "error"
                )
                return redirect(url_for("main.add_invoice"))

        invoice_number = (
            f"INV-{datetime.now().strftime('%Y%m%d')}-"
            f"{uuid.uuid4().hex[:6].upper()}"
        )

        new_invoice = Invoice(
            invoice_number=invoice_number,
            patient_id=patient_id,
            appointment_id=appointment_id or None,
            description=description,
            total_amount=total_amount,
            due_date=due_date,
            status="Unpaid"
        )

        try:
            db.session.add(new_invoice)
            db.session.commit()

            flash("Invoice created successfully.", "success")
            return redirect(url_for("main.invoices"))

        except Exception:
            db.session.rollback()
            flash("An error occurred while creating the invoice.", "error")

    patients = Patient.query.order_by(Patient.first_name).all()

    appointments = Appointment.query.order_by(
        Appointment.appointment_date.desc()
    ).all()

    return render_template(
        "add_invoice.html",
        patients=patients,
        appointments=appointments
    )

# INVOICE MANAGEMENT

@main.route("/invoices")
def invoices():

    search = request.args.get("search", "").strip()

    query = Invoice.query.join(Patient)

    if search:
        query = query.filter(
            db.or_(
                Invoice.invoice_number.ilike(f"%{search}%"),
                Patient.first_name.ilike(f"%{search}%"),
                Patient.last_name.ilike(f"%{search}%"),
                Invoice.description.ilike(f"%{search}%")
            )
        )

    all_invoices = query.order_by(
        Invoice.issued_at.desc()
    ).all()

    invoice_balances = {}

    for invoice in all_invoices:
        total_paid, balance = calculate_invoice_balance(invoice)

        invoice_balances[invoice.id] = {
            "total_paid": total_paid,
            "balance": balance
        }

    return render_template(
        "invoices.html",
        invoices=all_invoices,
        invoice_balances=invoice_balances,
        search=search
    )

# VIEW INDIVIDUAL INVOICE

@main.route("/invoices/<int:invoice_id>")
def view_invoice(invoice_id):

    invoice = db.session.get(Invoice, invoice_id)

    if invoice is None:
        flash("Invoice record not found.", "error")
        return redirect(url_for("main.invoices"))

    total_paid, balance = calculate_invoice_balance(invoice)

    return render_template(
        "view_invoice.html",
        invoice=invoice,
        total_paid=total_paid,
        balance=balance
    )

# RECORD PAYMENT

@main.route("/invoices/<int:invoice_id>/pay", methods=["GET", "POST"])
def record_payment(invoice_id):

    invoice = db.session.get(Invoice, invoice_id)

    if invoice is None:
        flash("Invoice record not found.", "error")
        return redirect(url_for("main.invoices"))

    total_paid, balance = calculate_invoice_balance(invoice)

    if invoice.status == "Paid":
        flash("This invoice has already been fully paid.", "error")
        return redirect(
            url_for("main.view_invoice", invoice_id=invoice_id)
        )

    if request.method == "POST":

        amount_input = request.form.get("amount", "").strip()
        payment_method = request.form.get("payment_method", "").strip()
        transaction_reference = request.form.get(
            "transaction_reference", ""
        ).strip()

        if not amount_input or not payment_method:
            flash("Please complete all required fields.", "error")
            return redirect(
                url_for("main.record_payment", invoice_id=invoice_id)
            )

        try:
            amount = Decimal(amount_input)

            if not amount.is_finite() or amount <= 0:
                raise ValueError

            if amount > balance:
                flash(
                    "Payment cannot exceed the outstanding balance.",
                    "error"
                )
                return redirect(
                    url_for("main.record_payment", invoice_id=invoice_id)
                )

        except (InvalidOperation, ValueError):
            flash("Please enter a valid payment amount.", "error")
            return redirect(
                url_for("main.record_payment", invoice_id=invoice_id)
            )

        if payment_method not in ["Cash", "Card", "Bank Transfer"]:
            flash("Please select a valid payment method.", "error")
            return redirect(
                url_for("main.record_payment", invoice_id=invoice_id)
            )

        if transaction_reference:
            existing_reference = Payment.query.filter_by(
                transaction_reference=transaction_reference
            ).first()

            if existing_reference:
                flash("This transaction reference already exists.", "error")
                return redirect(
                    url_for("main.record_payment", invoice_id=invoice_id)
                )

        new_payment = Payment(
            invoice_id=invoice.id,
            amount=amount,
            payment_method=payment_method,
            transaction_reference=transaction_reference or None
        )

        try:
            db.session.add(new_payment)

            updated_total_paid = total_paid + amount

            if updated_total_paid >= invoice.total_amount:
                invoice.status = "Paid"
            else:
                invoice.status = "Partially Paid"

            db.session.commit()

            flash("Payment recorded successfully.", "success")

            return redirect(
                url_for("main.view_invoice", invoice_id=invoice_id)
            )

        except Exception:
            db.session.rollback()
            flash("An error occurred while recording the payment.", "error")

    return render_template(
        "record_payment.html",
        invoice=invoice,
        balance=balance
    )
    