from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
import os

app = Flask(__name__)
app.secret_key = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///admissions.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Email config (update with real credentials)
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'sathyabinya2307@gmail.com'
app.config['MAIL_PASSWORD'] = 'gjxk kdij jpwk vzrk'

mail = Mail(app)
db = SQLAlchemy(app)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    status = db.Column(db.String(20), default='Pending')

# Ensure tables are created before handling any request (Flask 3.x compatible)
@app.before_request
def ensure_tables():
    if not hasattr(app, '_tables_created'):
        db.create_all()
        app._tables_created = True

@app.route('/')
def index():
    return render_template('register.html')

@app.route('/register', methods=['POST'])
def register():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    student = Student(name=name, email=email, phone=phone)
    db.session.add(student)
    db.session.commit()
    flash('Registration submitted! You will be notified after review.', 'success')
    return redirect(url_for('index'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == '123':
            session['admin'] = True
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('admin_login.html')

@app.route('/dashboard')
def dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin'))
    students = Student.query.all()
    return render_template('dashboard.html', students=students)

@app.route('/approve/<int:student_id>')
def approve(student_id):
    if not session.get('admin'):
        return redirect(url_for('admin'))
    student = Student.query.get_or_404(student_id)
    student.status = 'Approved'
    db.session.commit()
    send_notification(student, 'approved')
    flash('Student approved and notified.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/reject/<int:student_id>')
def reject(student_id):
    if not session.get('admin'):
        return redirect(url_for('admin'))
    student = Student.query.get_or_404(student_id)
    student.status = 'Rejected'
    db.session.commit()
    send_notification(student, 'rejected')
    flash('Student rejected and notified.', 'warning')
    return redirect(url_for('dashboard'))

def send_notification(student, status):
    subject = 'Admission Status Update'
    if status == 'approved':
        body = f"Dear {student.name},\n\nCongratulations! Your admission has been approved."
        html = f"""
        <h3>Congratulations, {student.name}!</h3>
        <p>Your admission has been <b>approved</b>. Welcome aboard!</p>
        <p>Regards,<br>Admission Team</p>
        """
    else:
        body = f"Dear {student.name},\n\nWe regret to inform you that your admission has been rejected."
        html = f"""
        <h3>Dear {student.name},</h3>
        <p>We regret to inform you that your admission has been <b>rejected</b>.</p>
        <p>Regards,<br>Admission Team</p>
        """
    try:
        msg = Message(subject, sender=app.config['MAIL_USERNAME'], recipients=[student.email])
        msg.body = body
        msg.html = html
        mail.send(msg)
        print(f"Email sent to {student.email}")
    except Exception as e:
        print(f'Email failed to {student.email}:', e)
    # For SMS, integrate with Twilio or similar here (placeholder)
    print(f"SMS to {student.phone}: {body}")

@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect(url_for('admin'))

if __name__ == '__main__':
    app.run(debug=True)
