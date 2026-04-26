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
    vehicle_number : Mapped[str] = mapped_column(String(30), unique=True)
    mobile_number : Mapped[str] = mapped_column(String(30))
    vehicle_model : Mapped[str] = mapped_column(String(50))
    chassis_number : Mapped[str] = mapped_column(String(50), unique=True)

# Service Entry Log Details stores in database
class ServiceLog(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    arrival_date : Mapped[str] = mapped_column(String(100))
    service_type : Mapped[str] = mapped_column(String(50))
    customer_name : Mapped[str] = mapped_column(String(100))
    vehicle_number : Mapped[str] = mapped_column(String(30), unique=True)
    mobile_number : Mapped[str] = mapped_column(String(30))
    vehicle_model : Mapped[str] = mapped_column(String(50))
    chassis_number : Mapped[str] = mapped_column(String(50))
    vehicle_reading : Mapped[str] = mapped_column(String(50))
    vehicle_complaints : Mapped[str] = mapped_column(Text)

# Complaints stores in database
class Complaint(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_name : Mapped[str] = mapped_column(String(100))

# Adding Spare details to database
class Spare(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    part_code: Mapped[str] = mapped_column(String(100), unique=True)
    part_description: Mapped[str] = mapped_column(String(100))
    quantity: Mapped[int] = mapped_column(Integer)
    price: Mapped[int] = mapped_column(Integer)

# Merging service and spare tables
class ServiceSpare(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("service_log.id"))
    spare_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("spare.id"))

    quantity_used : Mapped[int] = mapped_column(Integer)

    # Relationships
    service = relationship("ServiceLog", backref="spares_used")
    spare = relationship("Spare")

with app.app_context():
    db.create_all()

# Main Route
@app.route('/')
def home():
    print(current_user)
    return render_template('index.html')

# Adding Routes
# Add Customer route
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

# Add Complaint route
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

# Add Service route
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

# Add Spare route
@app.route('/add_spare', methods=['GET', 'POST'])
@login_required
def add_spare():

    if request.method == 'POST':
        part_code = request.form['part_code']
        part_description = request.form['part_description']
        quantity = request.form['quantity']
        price = request.form['price']

        # Checks if the spare details are in the database
        result = db.session.execute(db.select(Spare).where(Spare.part_code == part_code)).scalar()

        if result:
            return redirect(url_for('add_spare'))

        new_spare = Spare(
            part_code=part_code,
            part_description=part_description,
            quantity=quantity,
            price=price,
        )
        db.session.add(new_spare)
        db.session.commit()
        return redirect(url_for('add_spare'))

    return render_template('add_spare.html')

# Add Spares to service vehicle route
@app.route('/add_vehicle_spares/<int:service_id>', methods=['GET', 'POST'])
@login_required
def add_vehicle_spares(service_id):

    service = ServiceLog.query.get(service_id) # tracking customer details
    print(service) # customer debug
    if request.method == 'POST':
        part_code = request.form['part_code']
        quantity = int(request.form['quantity'])

        spare = db.session.execute(
            db.select(Spare).where(Spare.part_code == part_code)
        ).scalar()

        # check stock
        if spare.quantity < quantity:
            return "Not enough stock"

        # check existing entry
        existing = db.session.execute(
            db.select(ServiceSpare).where(
                ServiceSpare.service_id == service.id,
                ServiceSpare.spare_id == spare.id
            )
        ).scalar()

        if existing:
            existing.quantity_used += quantity
        else:
            new_item = ServiceSpare(
                service_id=service.id,
                spare_id=spare.id,
                quantity_used=quantity
            )
            db.session.add(new_item)

        # reduce stock
        spare.quantity -= quantity

        db.session.commit()

        return redirect(url_for('add_vehicle_spares', service_id=service.id))

    return render_template('add_vehicle_spares.html', service=service)


# Deletion Routes
# vehicle-spare deletion route
@app.route('/delete_vehicle_spare/<int:item_id>/<int:service_id>', methods=['GET', 'POST'])
@login_required
def delete_vehicle_spare(item_id, service_id):
    item = db.session.get(ServiceSpare, item_id)

    if not item:
        return "Item not found"

    # Restore stock
    spare = item.spare
    spare.quantity += item.quantity_used

    # Delete entry
    db.session.delete(item)
    db.session.commit()

    return redirect(url_for('add_vehicle_spares', service_id=service_id))

# Searching Routes
# Select the random complaint route
@app.route('/search_complaints')
@login_required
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

# Searching the required spare for servicing vehicle
@app.route('/search_spare', methods=['GET', 'POST'])
def search_spare():

    service_id = request.args.get('service_id')
    query = request.args.get('q', "")
    results = db.session.execute(
        db.select(Spare).where(
            or_(
            Spare.part_code.ilike(f"%{query}%"),
            Spare.part_description.ilike(f"%{query}%"))
        ).limit(10)
    ).scalars().all()


    return render_template(
        'partials/spare_rows.html',
        results=results,
        service_id=service_id
    )


# Displaying Routes
# Customers view route
@app.route('/customers')
@login_required
def view_customers():
    customers = db.session.execute(db.select(Customer)).scalars().all()
    return render_template('view_customers.html', customers=customers)

# Servicing vehicles view route
@app.route('/services')
@login_required
def view_services():
    services = db.session.execute(db.select(ServiceLog)).scalars().all()
    return render_template('view_services.html', services=services)

# Inventory view route
@app.route('/inventory', methods=['GET', 'POST'])
@login_required
def view_inventory():
    spares_details = db.session.execute(db.select(Spare)).scalars().all()
    return render_template('inventory.html', inventory=spares_details)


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
