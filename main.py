from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, logout_user, login_required, login_user, UserMixin, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import Integer, String, Text, or_
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase

# Flask Code (Part 1)
app = Flask(__name__)
app.config['SECRET_KEY'] = 'The secret key goes here'

# Database Creation
class Base(DeclarativeBase):
    pass
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vault.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)

# User Details stores in database
class User(UserMixin, db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    username : Mapped[str] = mapped_column(String(100))
    email : Mapped[str] = mapped_column(String(100), unique=True)
    password : Mapped[str] = mapped_column(String(100))

# Customer Details stores in database
class Customer(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_name : Mapped[str] = mapped_column(String(100))
    vehicle_number : Mapped[str] = mapped_column(String(30))
    mobile_number : Mapped[str] = mapped_column(String(30))
    vehicle_model : Mapped[str] = mapped_column(String(50))
    chassis_number : Mapped[str] = mapped_column(String(50))

# Service Entry Log Details stores in database
class ServiceLog(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    arrival_date : Mapped[str] = mapped_column(String(100))
    service_type : Mapped[str] = mapped_column(String(50))
    customer_name : Mapped[str] = mapped_column(String(100))
    vehicle_number : Mapped[str] = mapped_column(String(30))
    mobile_number : Mapped[str] = mapped_column(String(30))
    vehicle_model : Mapped[str] = mapped_column(String(50))
    chassis_number : Mapped[str] = mapped_column(String(50))
    vehicle_reading : Mapped[str] = mapped_column(String(50))
    vehicle_complaints : Mapped[str] = mapped_column(Text)

class Complaint(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_name : Mapped[str] = mapped_column(String(100))

with app.app_context():
    db.create_all()

# Main Route
@app.route('/')
def home():
    print(current_user)
    return render_template('index.html')


# Add Customer Route
@app.route('/add_customer', methods=['GET', 'POST'])
@login_required
def add_customer():
    if request.method == 'POST':
        customer_name = request.form['customer_name']
        vehicle_number = request.form['vehicle_number']
        mobile_number = request.form['mobile_number']
        vehicle_model = request.form['vehicle_model']
        chassis_number = request.form['chassis_number']

        customer = db.session.execute(db.select(Customer).where(Customer.vehicle_number == vehicle_number)).scalar()
        if customer:
            return redirect(url_for('view_customers'))

        new_customer = Customer(
            customer_name=customer_name,
            vehicle_number=vehicle_number,
            mobile_number=mobile_number,
            vehicle_model=vehicle_model,
            chassis_number=chassis_number
        )
        db.session.add(new_customer)
        db.session.commit()
        return redirect(url_for('view_customers'))

    return render_template('add_customer.html')


# Add Complaint Route
@app.route('/add_complaint', methods=['GET', 'POST'])
def add_complaint():
    if request.method == 'POST':
        complaint_name = request.form['complaint_name']

        # Check if complaint exists in the database
        result = db.session.execute(db.select(Complaint).where(Complaint.complaint_name == complaint_name)).scalar()
        if result:
            return redirect(url_for('add_complaint'))

        new_complaint = Complaint(
            complaint_name=complaint_name,
        )
        db.session.add(new_complaint)
        db.session.commit()

        return redirect(url_for('add_complaint'))

    return render_template('add_complaint.html')


# Select the random complaint route
@app.route('/search_complaints')
def search_complaints():
    query = request.args.get('q', "")
    results = db.session.execute(
        db.select(Complaint)
        .where(Complaint.complaint_name.ilike(f"%{query}%"))
        .limit(10)
    ).scalars().all()

    return jsonify([
        {"id": c.id, "name": c.complaint_name}
        for c in results
    ])


# Add Service Route
@app.route('/add_service', methods=['GET', 'POST'])
@login_required
def add_service():
    service_types = ["Free Service", "Paid Service", "AMC Service", "Accident Repairs"]

    vehicle_models = ["Vespa LX", "Vespa VX", "Vespa ZX BS6", "Vespa VXL BS4", "Vespa S BS4", "Vespa SXL BS4",
                      "Vespa SXL BS6", "Vespa UrbanClub","Vespa VXL BS6", "Vespa VXL DualTone", "Vespa SXL DualTone",
                       "Vespa VXL 70th Edition", "Vespa SXL Racing 60's", "aprilia STORM BS4", "aprilia SR125 BS4",
                      "aprilia SR150 BS4", "aprilia SR160 BS6 v1", "aprilia SR125 BS6 v2", "aprilia SR160 BS6 v2",
                      "aprilia SXR125 BS6", "aprilia SXR160 BS6",]


    if request.method == 'POST':

        arrival_date = request.form.get('arrival_date')
        service_type = request.form.get('service_type')
        customer_name = request.form['customer_name']
        vehicle_number = request.form['vehicle_number']
        mobile_number = request.form['mobile_number']
        vehicle_model = request.form['vehicle_model']
        chassis_number = request.form['chassis_number']
        vehicle_reading = request.form['vehicle_reading']
        vehicle_complaints = request.form['vehicle_complaints']

        new_service = ServiceLog(
            arrival_date=arrival_date,
            service_type=service_type,
            customer_name=customer_name,
            vehicle_number=vehicle_number,
            mobile_number=mobile_number,
            vehicle_model=vehicle_model,
            chassis_number=chassis_number,
            vehicle_reading=vehicle_reading,
            vehicle_complaints=vehicle_complaints,
        )
        db.session.add(new_service)
        db.session.commit()
        return redirect(url_for('add_service'))

    return render_template('add_service.html',
                           vehicle_models=vehicle_models,
                           service_types=service_types,
                           )


# Displaying Routes
# Customers route
@app.route('/customers')
@login_required
def view_customers():
    customers = db.session.execute(db.select(Customer)).scalars().all()
    return render_template('view_customers.html', customers=customers)

# Services route
@app.route('/services')
@login_required
def view_services():
    services = db.session.execute(db.select(ServiceLog)).scalars().all()
    return render_template('view_services.html', services=services)


# User Login/Logout Routes
# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        # Checking the user in database
        user = db.session.execute(db.select(User).where(User.email == email)).scalar()
        if user:
            if check_password_hash(user.password, password):
                login_user(user)
                # return f"<h1>Welcome {user.username}!</h1>"
                return redirect(url_for('home'))
            else:
                return "<h1>Wrong password!</h1>"
        else:
            return "<h1>Wrong email!</h1>"

    return render_template('login.html')

# Register route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        # Checking for your existence
        result = db.session.execute(db.select(User).where(User.email == email)).scalar()
        if result:
            # flash('Email already registered.')
            return redirect(url_for('home'))

        # Hashing and Salting Password
        hashed_and_salted_password = generate_password_hash(password, method='pbkdf2:sha256', salt_length=8)

        new_user = User(
            username = name,
            email = email,
            password = hashed_and_salted_password
        )
        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for('home'))
    return render_template('register.html')

# Logout route
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# Flask Code (Part 2)
if __name__ == '__main__':
    app.run(debug=True)
