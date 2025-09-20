from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = 'clinic_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///clinic.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'sathyabinya2307@gmail.com'  # Replace with your email
app.config['MAIL_PASSWORD'] = 'gjxk kdij jpwk vzrk'         # Replace with your password

mail = Mail(app)
db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # 'patient' or 'doctor'
    email = db.Column(db.String(120), unique=True, nullable=False)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    slot_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='booked')

class DoctorSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    slot_time = db.Column(db.DateTime, nullable=False)
    is_booked = db.Column(db.Boolean, default=False)

# Home route
@app.route('/')
def home():
    return redirect(url_for('login'))

# Registration route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            flash('Username or email already exists!')
            return redirect(url_for('register'))
        user = User(username=username, email=email, password=password, role=role)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    return render_template('register.html')

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            session['user_id'] = user.id
            session['role'] = user.role
            flash('Login successful!')
            if user.role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            else:
                return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid credentials!')
            return redirect(url_for('login'))
    return render_template('login.html')

# Logout route
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!')
    return redirect(url_for('login'))

# Patient dashboard and booking
@app.route('/patient_dashboard', methods=['GET', 'POST'])
def patient_dashboard():
    if 'user_id' not in session or session.get('role') != 'patient':
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    doctors = User.query.filter_by(role='doctor').all()
    available_slots = DoctorSlot.query.filter_by(is_booked=False).all()
    if request.method == 'POST':
        slot_id = int(request.form['slot_id'])
        slot = DoctorSlot.query.get(slot_id)
        if slot and not slot.is_booked:
            appointment = Appointment(patient_id=user.id, doctor_id=slot.doctor_id, slot_time=slot.slot_time)
            db.session.add(appointment)
            slot.is_booked = True
            db.session.commit()
            send_reminder_email(user.email, slot.slot_time)
            flash('Appointment booked and reminder sent!')
            return redirect(url_for('patient_dashboard'))
        else:
            flash('Slot not available!')
    appointments = Appointment.query.filter_by(patient_id=user.id).all()
    for appt in appointments:
        appt.doctor = User.query.get(appt.doctor_id)
    return render_template('patient_dashboard.html', doctors=doctors, appointments=appointments, available_slots=available_slots)

# Doctor dashboard
@app.route('/doctor_dashboard')
def doctor_dashboard():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    appointments = Appointment.query.filter_by(doctor_id=user.id).all()
    for appt in appointments:
        appt.patient = User.query.get(appt.patient_id)
    return render_template('doctor_dashboard.html', appointments=appointments)

# Doctor: manage schedule
@app.route('/manage_slots', methods=['GET', 'POST'])
def manage_slots():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))
    doctor_id = session['user_id']
    if request.method == 'POST':
        slot_time = datetime.strptime(request.form['slot_time'], '%Y-%m-%dT%H:%M')
        slot = DoctorSlot(doctor_id=doctor_id, slot_time=slot_time)
        db.session.add(slot)
        db.session.commit()
        flash('Slot added!')
        return redirect(url_for('manage_slots'))
    slots = DoctorSlot.query.filter_by(doctor_id=doctor_id).all()
    return render_template('manage_slots.html', slots=slots)

@app.route('/delete_slot/<int:slot_id>')
def delete_slot(slot_id):
    slot = DoctorSlot.query.get(slot_id)
    if slot and slot.doctor_id == session.get('user_id'):
        db.session.delete(slot)
        db.session.commit()
        flash('Slot deleted!')
    return redirect(url_for('manage_slots'))

# Patient: cancel appointment
@app.route('/cancel_appointment/<int:appt_id>')
def cancel_appointment(appt_id):
    appt = Appointment.query.get(appt_id)
    if appt and appt.patient_id == session.get('user_id'):
        slot = DoctorSlot.query.filter_by(doctor_id=appt.doctor_id, slot_time=appt.slot_time).first()
        if slot:
            slot.is_booked = False
        db.session.delete(appt)
        db.session.commit()
        flash('Appointment cancelled!')
    return redirect(url_for('patient_dashboard'))

# Reminder email function
def send_reminder_email(email, slot_time):
    try:
        msg = Message('Appointment Reminder', sender=app.config['MAIL_USERNAME'], recipients=[email])
        msg.body = f"Reminder: Your appointment is scheduled for {slot_time.strftime('%Y-%m-%d %H:%M')}. Please be on time."
        mail.send(msg)
    except Exception as e:
        print('Failed to send email:', e)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
