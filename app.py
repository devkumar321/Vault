from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response, send_file
from flask_login import LoginManager, logout_user, login_required, login_user, UserMixin, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import Integer, String, Text, or_, Date, Float, func, ForeignKey
from datetime import datetime
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase
from num2words import num2words
import os
from playwright.sync_api import sync_playwright
import pandas as pd

# Flask Code (Part 1)
app = Flask(__name__)
app.config['SECRET_KEY'] = 'The secret key goes here'

# Database Creation
class Base(DeclarativeBase):
    pass
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vault.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)

migrate = Migrate(app, db)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)


# Individual tables
# User Details stores in database
class User(UserMixin, db.Model):
    __tablename__ = "user"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    username : Mapped[str] = mapped_column(String(100))
    email : Mapped[str] = mapped_column(String(100), unique=True)
    password : Mapped[str] = mapped_column(String(255))

# Customer Details stores in database
class Customer(db.Model):
    __tablename__ = "customer"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_name : Mapped[str] = mapped_column(String(100))
    vehicle_number : Mapped[str] = mapped_column(String(30), unique=True)
    mobile_number : Mapped[str] = mapped_column(String(30), unique=True)
    vehicle_model : Mapped[str] = mapped_column(String(50))
    chassis_number : Mapped[str] = mapped_column(String(50), unique=True)
    address : Mapped[str] = mapped_column(String(255))
    gst_number : Mapped[str] = mapped_column(String(50), nullable=True)

# Service Entry Log Details stores in database
class ServiceLog(db.Model):
    __tablename__ = "service_log"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    arrival_date : Mapped[datetime] = mapped_column(Date)
    service_type : Mapped[str] = mapped_column(String(50))
    customer_name : Mapped[str] = mapped_column(String(100))
    vehicle_number : Mapped[str] = mapped_column(String(30))
    mobile_number : Mapped[str] = mapped_column(String(30))
    vehicle_model : Mapped[str] = mapped_column(String(50))
    chassis_number : Mapped[str] = mapped_column(String(50))
    address : Mapped[str] = mapped_column(String(255), nullable=True)
    gst_number : Mapped[str] = mapped_column(String(50), nullable=True)
    vehicle_reading : Mapped[str] = mapped_column(String(50))
    technician : Mapped[str] = mapped_column(String(50))
    jobcard_no: Mapped[str] = mapped_column(String(50), unique=True, nullable=True)

    invoice = relationship("InvoiceRecord", back_populates="service", uselist=False)

    # ============================== SPARES ==================================
    # Spares Total
    @property
    def spares_total(self):
        return sum(
            item.spare_total_value
            for item in self.spares_used
        )
    # Spares Discount
    @property
    def spares_discount_total(self):
        return sum(
            item.spare_discount_value
            for item in self.spares_used
        )
    # Spares Tax Value
    @property
    def spares_tax_total(self):
        return sum(
            item.spare_tax_value
            for item in self.spares_used
        )

    # ============================== LABOUR ==================================
    # Labour Total
    @property
    def labour_total(self):
        return sum(
            item.labour_total_value
            for item in self.labour_used
        )
    # Labour Discount
    @property
    def labour_discount_total(self):
        return sum(
            item.labour_discount_value
            for item in self.labour_used
        )
    # Labour Tax Value
    @property
    def labour_tax_total(self):
        return sum(
            item.labour_tax_value
            for item in self.labour_used
        )

    # ============================== WORK ==================================
    # Work Total
    @property
    def work_total(self):
        return sum(
            item.work_total_value
            for item in self.os_works
        )
    # Work Discount
    @property
    def work_discount_total(self):
        return sum(
            item.work_discount_value
            for item in self.os_works
        )
    # Work Tax Value
    @property
    def work_tax_total(self):
        return sum(
            item.work_tax_value
            for item in self.os_works
        )

    # ============================== GRAND TOTALS ==================================
    # Total Amount
    @property
    def total_amount(self):
        return (
            self.spares_total
            + self.labour_total
            + self.work_total
        )

    # ================= Total Tax =====================
    @property
    def total_tax_amount(self):
        return round(
            self.spares_tax_total
            + self.labour_tax_total
            + self.work_tax_total,
            2
        )

    @property
    def cgst(self):
        return round(
            self.total_tax_amount / 2, 2
        )

    @property
    def sgst(self):
        return round(
            self.total_tax_amount / 2, 2
        )

    # ======================= Total Discount Amount ======================
    @property
    def total_discount_amount(self):
        return (
            self.spares_discount_total
            + self.labour_discount_total
            + self.work_discount_total
        )

    # Grand Amount
    @property
    def total_grand_amount(self):
        return (
            self.total_amount - self.total_discount_amount
        )

    # Rounded Grand Total
    @property
    def rounded_total(self):
        return round(
            self.total_grand_amount
        )

    # Round Off Value
    @property
    def round_off(self):
        value = self.rounded_total - self.total_grand_amount
        return round(value, 2)


    # Net Amount
    @property
    def total_net_amount(self):
        return self.rounded_total


    # Net Amount in words
    @property
    def amt_in_words(self):
        words = num2words(
            self.total_net_amount,
            lang='en_IN'
        )
        return words.replace(",", "").title() + " Rupees Only"

# Complaints stores in database
class Complaint(db.Model):
    __tablename__ = "complaint"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_name : Mapped[str] = mapped_column(String(100))

# Adding spare details to database
class Spare(db.Model):
    __tablename__ = "spare"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    part_code: Mapped[str] = mapped_column(String(100), unique=True)
    part_description: Mapped[str] = mapped_column(String(100))
    hsn_code: Mapped[str] = mapped_column(String(20), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer)
    purchase_price: Mapped[float] = mapped_column(Float, nullable=True, default=0.0)
    price: Mapped[float] = mapped_column(Float)

# Labour table
class Labour(db.Model):
    __tablename__ = "labour"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    labour_code: Mapped[str] = mapped_column(String(100), unique=True)
    labour_description: Mapped[str] = mapped_column(String(100))
    labour_cost: Mapped[float] = mapped_column(Float)

# Additional work table
class AdditionalWorks(db.Model):
    __tablename__ = "additional_works"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ow_code: Mapped[str] = mapped_column(String(100), unique=True)
    ow_description: Mapped[str] = mapped_column(String(100))

# Merging tables
# Merging service and spare tables
class ServiceSpare(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("service_log.id"))
    spare_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("spare.id"))
    quantity_used : Mapped[int] = mapped_column(Integer, default=1)
    spare_discount : Mapped[float] = mapped_column(Float, default=0)

    # Relationships
    service = relationship("ServiceLog", backref="spares_used")
    spare = relationship("Spare")

    # Total Spares Value before discount
    @property
    def spare_total_value(self):
        return(
            self.quantity_used * self.spare.price
        )

    @property
    def spare_discount_value(self):
        return(
            ((self.spare_discount / 100) * self.spare_total_value)
        )

    # Taxable Value after discount
    @property
    def spare_taxable_value(self):
        return(
            self.spare_total_value - self.spare_discount_value
        )

    # Tax Value
    @property
    def spare_tax_value(self):
        return(
            round((self.spare_taxable_value * 0.18), 2)
        )

    # Net amount
    @property
    def spare_net_amt(self):
        return(
            self.spare_taxable_value
        )


# Merging service and labour tables
class ServiceLabour(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("service_log.id"))
    labour_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("labour.id"))
    quantity : Mapped[int] = mapped_column(Integer, default=1)
    labour_discount : Mapped[float] = mapped_column(Float, default=0)

    # Relationships
    service = relationship("ServiceLog", backref="labour_used")
    labour = relationship("Labour")

    @property
    def labour_total_value(self):
        return(
            self.quantity * self.labour.labour_cost
        )

    @property
    def labour_discount_value(self):
        return(
            ((self.labour_discount / 100) * self.labour_total_value)
        )

    # Taxable Value after discount
    @property
    def labour_taxable_value(self):
        return (
                self.labour_total_value - self.labour_discount_value
        )

    @property
    def labour_tax_value(self):
        return(
            round((self.labour_taxable_value * 0.18), 2)
        )

    @property
    def labour_net_amt(self):
        return(
            self.labour_taxable_value
        )


# Merging service and additional work table
class ServiceAdditionalWork(db.Model):
    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("service_log.id"))
    additional_work_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("additional_works.id"))

    cost : Mapped[float] = mapped_column(Float)
    work_discount : Mapped[float] = mapped_column(Float, default=0)

    # Relationships
    service = relationship("ServiceLog", backref="os_works")
    additional_work = relationship("AdditionalWorks")

    @property
    def work_total_value(self):
        return(
            self.cost
        )

    @property
    def work_discount_value(self):
        return(
            ((self.work_discount / 100) * self.work_total_value)
        )

    @property
    def work_taxable_value(self):
        return(
            self.work_total_value - self.work_discount_value
        )

    @property
    def work_tax_value(self):
        return(
            round((self.work_taxable_value * 0.18), 2)
        )

    @property
    def work_net_amt(self):
        return(
            self.work_taxable_value
        )

# Invoice Record
class InvoiceRecord(db.Model):
    __tablename__ = "invoice_record"

    id : Mapped[int]= mapped_column(Integer, primary_key=True)
    service_id : Mapped[int] = mapped_column(Integer, db.ForeignKey("service_log.id"))
    invoice_no : Mapped[str]= mapped_column(String(50), unique=True)
    vehicle_no : Mapped[str] = mapped_column(String(50))
    mobile_no : Mapped[str] = mapped_column(String(50))
    total_amount : Mapped[float] = mapped_column(Float)
    discount : Mapped[float] = mapped_column(Float)
    tax : Mapped[float] = mapped_column(Float)
    net_amount : Mapped[float] = mapped_column(Float)
    invoice_date : Mapped[datetime] = mapped_column(Date)
    pdf_path : Mapped[str] = mapped_column(String(255))
    status : Mapped[str] = mapped_column(String(20), default="OPEN")
    jobcard_no : Mapped[str] = mapped_column(String(50))


    service = relationship("ServiceLog", back_populates="invoice")

# Stock Inward
class StockInward(db.Model):
    __tablename__ = "stock_inward"

    id : Mapped[int] = mapped_column(Integer, primary_key=True)
    spare_id : Mapped[int] = mapped_column(db.Integer, db.ForeignKey("spare.id"))
    quantity_received : Mapped[int] = mapped_column(Integer)
    purchase_price : Mapped[float] = mapped_column(Float)
    supplier : Mapped[str] = mapped_column(String(150))
    inward_date : Mapped[datetime] = mapped_column(Date)

    spare = db.relationship("Spare", backref="stock_entries")


# =============================
#       HELPER FUNCTIONS
# ==============================
# Invoice Lock Checker
def invoice_locked(service_id):
    invoice = InvoiceRecord.query.filter_by(service_id=service_id).first()

    return invoice and invoice.status in ["CLOSED", "CANCELLED"]

# Title Case function
def title_case(text):
    return text.strip().title() if text else text


# Main Route
@app.route('/')
def home():
    print(current_user)
    return render_template('index.html')

# ============================ Adding Routes ==================================
# Add Employees route
@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    return render_template('company_file/add_employee.html')

# Add Customer route
@app.route('/add_customer', methods=['GET', 'POST'])
@login_required
def add_customer():
    vehicle_number = request.args.get('vehicle_number', '')

    if request.method == 'POST':
        customer_name = request.form['customer_name'].title()
        vehicle_number = request.form['vehicle_number'].upper()
        mobile_number = request.form['mobile_number']
        vehicle_model = request.form['vehicle_model'].upper()
        chassis_number = request.form['chassis_number'].upper()
        address = request.form['address'].title()
        gst_number = request.form['gst_number'].upper()

        customer = db.session.execute(db.select(Customer).where(Customer.vehicle_number == vehicle_number)).scalar()

        if customer:
            flash("Customer already added.", category="warning")
            return redirect(url_for('view_customers'))

        new_customer = Customer(
            customer_name=customer_name,
            vehicle_number=vehicle_number,
            mobile_number=mobile_number,
            vehicle_model=vehicle_model,
            chassis_number=chassis_number,
            address=address,
            gst_number=gst_number,
        )
        db.session.add(new_customer)
        db.session.commit()

        flash("Customer added successfully.", category="success")
        return redirect(url_for('view_customers'))

    return render_template('customers/add_customer.html', vehicle_number=vehicle_number)

# Add Complaint route
@app.route('/add_complaint', methods=['GET', 'POST'])
def add_complaint():
    if request.method == 'POST':
        complaint_name = request.form['complaint_name'].title()

        # Check if complaint exists in the database
        result = db.session.execute(db.select(Complaint).where(Complaint.complaint_name == complaint_name)).scalar()
        if result:
            flash("Complaint already added.", category="warning")
            return redirect(url_for('add_complaint'))

        new_complaint = Complaint(
            complaint_name=complaint_name,
        )
        db.session.add(new_complaint)
        db.session.commit()
        flash("Complaint added successfully.", category="success")
        return redirect(url_for('add_complaint'))

    return render_template('services/add_complaint.html')

# Add Service route
@app.route('/add_service', methods=['GET', 'POST'])
@login_required
def add_service():
    service_types = ["Free Service", "Paid Service", "AMC Service", "Accident Repairs"]

    if request.method == 'POST':

        arrival_date = datetime.strptime(request.form.get('arrival_date'), '%Y-%m-%d').date()
        service_type = request.form.get('service_type').title()
        customer_name = request.form['customer_name'].title()
        vehicle_number = request.form['vehicle_number'].upper()
        mobile_number = request.form['mobile_number']
        vehicle_model = request.form['vehicle_model'].upper()
        chassis_number = request.form['chassis_number'].upper()
        vehicle_reading = request.form['vehicle_reading']
        technician = request.form['technician'].title()
        address = request.form['address'].title()
        gst_number = request.form['gst_number'].upper()

        new_service = ServiceLog(
            arrival_date=arrival_date,
            service_type=service_type,
            customer_name=customer_name,
            vehicle_number=vehicle_number,
            mobile_number=mobile_number,
            vehicle_model=vehicle_model,
            chassis_number=chassis_number,
            address=address,
            gst_number=gst_number,
            vehicle_reading=vehicle_reading,
            technician=technician,
        )
        db.session.add(new_service)
        db.session.flush()

        new_service.jobcard_no = (
            f"JC-{datetime.now().strftime('%y%m')}-{new_service.id:03d}"
        )
        db.session.commit()

        flash("Vehicle added to service list successfully.", category="success")
        return redirect(url_for('add_service'))

    return render_template('services/add_service.html',
                           service_types=service_types,
                           )

# Add Spare route
@app.route('/add_spare', methods=['GET', 'POST'])
@login_required
def add_spare():

    if request.method == 'POST':
        part_code = request.form['part_code'].upper()
        part_description = request.form['part_description'].title()
        hsn_code = request.form['hsn_code']
        quantity = request.form['quantity']
        purchase_price = request.form['purchase_price']
        price = request.form['price']

        # Checks if the spare details are in the database
        result = db.session.execute(db.select(Spare).where(Spare.part_code == part_code)).scalar()

        if result:
            flash("Part already added.", category="warning")
            return redirect(url_for('add_spare'))

        new_spare = Spare(
            part_code=part_code,
            part_description=part_description,
            hsn_code=hsn_code,
            quantity=quantity,
            purchase_price=purchase_price,
            price=price,
        )
        db.session.add(new_spare)
        db.session.commit()
        flash("Part added successfully.", category="success")
        return redirect(url_for('add_spare'))

    return render_template('inventory/add_spare.html')

@app.route('/add_labour', methods=['GET', 'POST'])
@login_required
def add_labour():

    if request.method == 'POST':
        labour_code = request.form['labour_code'].upper()
        labour_description = request.form['labour_description'].title()
        labour_cost = request.form['labour_cost']

        result = db.session.execute(db.select(Labour).where(Labour.labour_code == labour_code)).scalar()
        if result:
            flash("Labour already added.", category="warning")
            return redirect(url_for('add_labour'))

        new_labour = Labour(
            labour_code=labour_code,
            labour_description=labour_description,
            labour_cost=labour_cost,
        )
        db.session.add(new_labour)
        db.session.commit()
        flash("Labour added successfully.", category="success")
        return redirect(url_for('add_labour'))

    return render_template('labour/add_labour.html')

@app.route('/add_ow', methods=['GET', 'POST'])
@login_required
def add_ow():

    if request.method == 'POST':
        ow_code = request.form['ow_code'].upper()
        ow_description = request.form['ow_description'].title()

        # Existing check for outside work in data
        result = db.session.execute(
            db.select(AdditionalWorks).where(AdditionalWorks.ow_code == ow_code)
        ).scalar()

        if result:
            flash('Outside Work already added.', category="warning")
            return redirect(url_for('add_ow'))

        new_work = AdditionalWorks(
            ow_code=ow_code,
            ow_description=ow_description
        )
        db.session.add(new_work)
        db.session.commit()
        flash("Work added Successfully.", category="success")
        return redirect(url_for('add_ow'))

    return render_template('labour/add_outside_work.html')

# Add Spares to service vehicle route
@app.route('/add_vehicle_spares/<int:service_id>', methods=['GET', 'POST'])
@login_required
def add_vehicle_spares(service_id):

    service = ServiceLog.query.get(service_id)

    # Checking for service id is opened or closed for this corresponding action
    if invoice_locked(service_id):
        flash("Invoice is closed. Editing not allowed.", category="danger")
        return redirect(url_for('add_service'))

    # Getting User inputs from input form
    if request.method == 'POST':
        part_code = request.form['part_code']
        quantity = int(request.form['quantity'])
        discount = float(request.form['part_discount'])

        spare = db.session.execute(
            db.select(Spare).where(Spare.part_code == part_code)
        ).scalar()

        # check stock
        if spare.quantity < quantity:
            flash("Not enough stock", category="warning")
            return redirect(url_for('add_vehicle_spares', service_id=service_id))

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
                quantity_used=quantity,
                spare_discount=discount,
            )
            db.session.add(new_item)

        # reduce stock
        spare.quantity -= quantity

        db.session.commit()
        flash("Part added successfully.", category="success")
        return redirect(url_for('add_vehicle_spares', service_id=service.id))

    return render_template('services/show_vehicle_details.html', service=service)

# Add labour to service vehicle route
@app.route('/add_vehicle_labour/<int:service_id>', methods=['GET', 'POST'])
@login_required
def add_vehicle_labour(service_id):

    service = ServiceLog.query.get_or_404(service_id)

    # Checking for service id is opened or closed for this corresponding action
    if invoice_locked(service_id):
        flash("Invoice is closed. Editing not allowed.", category="danger")
        return redirect(url_for('add_service'))

    # Getting User inputs from input form
    if request.method == 'POST':
        labour_code = request.form['labour_code']
        labour_discount = request.form['labour_discount']

        labour = db.session.execute(db.select(Labour).where(Labour.labour_code == labour_code)).scalar()
        if not labour:
            flash("Labour not found.", category="danger")
            return redirect(url_for('add_vehicle_labour', service_id=service_id))

        existing = db.session.execute(
            db.select(ServiceLabour).where(
                ServiceLabour.service_id == service.id,
                ServiceLabour.labour_id == labour.id)
        ).scalar()

        if existing:
            existing.quantity += 1
        else:
            new_labour = ServiceLabour(
                service_id=service.id,
                labour_id=labour.id,
                quantity=1,
                labour_discount=labour_discount,
            )
            db.session.add(new_labour)

        db.session.commit()
        flash("Labour added successfully.", category="success")
        return redirect(url_for('add_vehicle_spares', service_id=service_id))

    return render_template('services/show_vehicle_details.html', service=service)

# Add additional works to service vehicle route
@app.route('/add_os_work/<int:service_id>', methods=['GET', 'POST'])
@login_required
def add_vehicle_os_work(service_id):

    service = ServiceLog.query.get_or_404(service_id)

    # Checking for service id is opened or closed for this corresponding action
    if invoice_locked(service_id):
        flash("Invoice is closed. Editing not allowed.", category="danger")
        return redirect(url_for('add_service'))

    # Getting User inputs from input form
    if request.method == 'POST':
        ow_code = request.form['ow_code']
        cost = int(request.form['cost'])
        work_discount = float(request.form['work_discount'])


        if not ow_code or not cost:
            flash("OW code not found.", category="danger")
            return redirect(url_for('add_vehicle_os_work', service_id=service_id))

        additional_work = db.session.execute(
            db.select(AdditionalWorks).where(AdditionalWorks.ow_code == ow_code)).scalar()

        if not additional_work:
            flash("Work not found.", category="danger")
            return redirect(url_for('add_vehicle_os_work', service_id=service_id))

        existing = db.session.execute(db.select(ServiceAdditionalWork).where(
            ServiceAdditionalWork.service_id == service.id,
            ServiceAdditionalWork.additional_work_id == additional_work.id,
        )).scalar()

        if existing:
            flash("Work already added.", category="warning")
        else:
            new_work = ServiceAdditionalWork(
                service_id=service.id,
                additional_work_id=additional_work.id,
                cost=cost,
                work_discount=work_discount,

            )
            db.session.add(new_work)

        db.session.commit()
        flash("Work added successfully.", category="success")
        return redirect(url_for('add_vehicle_os_work', service_id=service_id))

    return render_template('services/show_vehicle_details.html', service=service)


# =========================== Stock Inwards and outwards Routes ================================
# Stock Inward
@app.route('/stock_inward', methods=['GET', 'POST'])
@login_required
def stock_inward():
    spares = Spare.query.order_by(Spare.part_description).all()

    if request.method == 'POST':

        spare_id = request.form['spare_id']
        quantity = int(request.form['quantity'])
        purchase_price = float(request.form['purchase_price'])
        supplier = request.form['supplier']
        inward_date = datetime.strptime(request.form['inward_date'], '%Y-%m-%d').date()

        stock = StockInward(
            spare_id=spare_id,
            quantity=quantity,
            purchase_price=purchase_price,
            supplier=supplier,
            inward_date=inward_date
        )

        db.session.add(stock)

        # Update Inventory quantity
        spare = Spare.query.get(spare_id)
        spare.quantity += quantity

        db.session.commit()

        flash("Stock inward added successfully.", category="success")
        return redirect(url_for('view_inventory'))

    return render_template('inventory/stock_inward.html', spares=spares)


# =========================== Bulk Adding Data Routes ================================
# Spares adding route
@app.route('/import_spares', methods=['POST'])
@login_required
def import_spares():

    if request.method == 'POST':

        file = request.files['file']

        if not file:
            flash("Please select a file.", category="warning")
            return redirect(url_for('import_spares'))

        try:
            df = pd.read_excel(file)

            imported = 0
            updated = 0

            for _, row in df.iterrows():

                part_code = str(row['Part Code']).strip().upper()

                existing = Spare.query.filter_by(
                    part_code=str(row['Part Code']).upper()
                ).first()

                if existing:
                    existing.part_description = (
                        "" if pd.isna(row['Part Description']) else str(row['Part Description']).strip().title()
                    )
                    existing.hsn_code = str(row['HSN Code']).strip()
                    existing.quantity += int(row['Quantity'])

                    existing.price = (
                        0 if pd.isna(row['Price']) else int(row['Price'])
                    )
                    updated += 1

                else:
                    spare = Spare(
                        part_code=part_code,
                        part_description="" if pd.isna(row['Part Description']) else str(row['Part Description']).strip().title(),
                        hsn_code=str(row['HSN Code']).strip(),
                        quantity="" if pd.isna(row['Quantity']) else int(row['Quantity']),
                        price="" if pd.isna(row['Price']) else float(row['Price'])
                    )
                    db.session.add(spare)
                    imported += 1

            db.session.commit()
            flash(
                f"{imported} spares imported successfully."
                f"{updated} duplicates skipped ",
                category="success"
            )
        except Exception as e:
            db.session.rollback()
            flash(f"Import failed: {str(e)}", category="danger")

            return redirect(url_for('view_inventory'))

        return render_template('inventory/add_spare.html')

# Customer adding route
@app.route('/import_customers', methods=['POST'])
@login_required
def import_customers():
    if request.method == 'POST':
        file = request.files['file']

        if not file:
            flash("Please select a file.", category="warning")
            return redirect(url_for('import_customers'))

        try:
            df = pd.read_excel(file)

            imported = 0
            skipped = 0

            for _, row in df.iterrows():

                vehicle_number = str(
                    row['Vehicle Number']
                ).strip().upper()

                existing = Customer.query.filter_by(
                    vehicle_number=str(row['Vehicle Number']).upper()
                ).first()

                if existing:
                    skipped += 1
                    continue

                customer = Customer(
                    customer_name="" if pd.isna(row['Customer Name']) else str(row['Customer Name']).strip().title(),
                    vehicle_number=vehicle_number,
                    mobile_number=str(row['Mobile Number']).strip(),
                    vehicle_model="" if pd.isna(row['Vehicle Model']) else str(row['Vehicle Model']).strip().upper(),
                    chassis_number=str(row['Chassis Number']).strip().upper(),
                    address=str(row['Address']).strip().title(),
                    gst_number=str(row['GST Number']).strip().upper(),
                )
                db.session.add(customer)
                imported += 1

            db.session.commit()
            flash(
                f"{imported} customers imported successfully."
                f"{skipped} duplicates skipped.",
                category="success"
            )
        except Exception as e:
            db.session.rollback()
            flash(f"Import failed: {str(e)}", category="danger")

        return redirect(url_for('view_customers'))

# Spares inward Adding Route
@app.route('/import_stock_inward', methods=['POST'])
@login_required
def import_stock_inward():

    file = request.files.get('file')

    if not file:
        flash("Please select a file.", "warning")
        return redirect(url_for('stock_inward'))

    try:

        df = pd.read_excel(file)

        imported = 0
        skipped = 0

        for _, row in df.iterrows():

            inward_date = pd.to_datetime(row['Inward Date']).date()

            part_code = str(
                row['Part Code']
            ).strip().upper()

            spare = Spare.query.filter_by(
                part_code=part_code
            ).first()

            if not spare:
                skipped += 1
                continue

            qty = int(row['Quantity Received'])
            purchase_price = float(row['Purchase Price'])

            inward = StockInward(
                spare_id=spare.id,
                quantity_received=qty,
                purchase_price=purchase_price,
                supplier=str(row['Supplier']).strip(),
                inward_date=inward_date,
            )

            db.session.add(inward)

            # Update inventory quantity
            spare.quantity += qty
            spare.purchase_price = purchase_price

            imported += 1

        db.session.commit()

        flash(
            f"{imported} stock entries imported successfully. "
            f"{skipped} items skipped.",
            "success"
        )

    except Exception as e:
        db.session.rollback()
        flash(f"Import failed: {e}", "danger")

    return redirect(url_for('view_inventory'))

# =========================== Deletion Routes ================================
# vehicle-spare deletion route
@app.route('/delete_vehicle_spare/<int:item_id>/<int:service_id>', methods=['POST'])
@login_required
def delete_vehicle_spare(item_id, service_id):
    item = db.session.get(ServiceSpare, item_id)

    if not item:
        flash("Item not found.", category="warning")
        return redirect(url_for('add_vehicle_spares', service_id=service_id))

    # Restore stock
    spare = item.spare
    spare.quantity += item.quantity_used

    # Delete entry
    db.session.delete(item)
    db.session.commit()
    flash("Item deleted successfully.", category="success")
    return redirect(url_for('add_vehicle_spares', service_id=service_id))

# vehicle-labour deletion route
@app.route('/delete_vehicle_labour/<int:item_id>/<int:service_id>', methods=['POST'])
@login_required
def delete_vehicle_labour(item_id, service_id):
    item = db.session.get(ServiceLabour, item_id)
    if not item:
        flash("Item not found.", category="warning")
        return redirect(url_for('add_vehicle_labour', service_id=service_id))

    db.session.delete(item)
    db.session.commit()

    flash("Item deleted Successfully.", category="success")
    return redirect(url_for('add_vehicle_labour', service_id=service_id))

# vehicle-os-work deletion route
@app.route('/delete_vehicle_os_work/<int:item_id>/<int:service_id>', methods=['POST'])
@login_required
def delete_vehicle_os_work(item_id, service_id):
    item = db.session.get(ServiceAdditionalWork, item_id)
    if not item:
        flash("Item not found.", category="warning")
        return redirect(url_for('add_vehicle_os_work', service_id=service_id))

    db.session.delete(item)
    db.session.commit()

    flash("Item deleted Successfully.", category="success")
    return redirect(url_for('add_vehicle_os_work', service_id=service_id))


# =========================== Searching Routes =================================
# Select the random complaint route
@app.route('/search_complaints')
@login_required
def search_complaints():
    query = request.args.get('q', "")
    results = db.session.execute(
        db.select(Complaint)
        .where(Complaint.complaint_name.ilike(f"%{query}%"))
        .limit(5)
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

# Searching the labour and adding to service vehicles
@app.route('/search_labour', methods=['GET', 'POST'])
def search_labour():
    service_id = request.args.get('service_id')
    query = request.args.get("q", "")

    results = db.session.execute(
        db.select(Labour).where(
            or_(
                Labour.labour_code.ilike(f"%{query}%"),
                Labour.labour_description.ilike(f"%{query}%")
            )
        ).limit(3)
    ).scalars().all()

    return render_template(
        'partials/labour_rows.html',
        results=results,
        service_id=service_id
    )

# Searching the additional Works and adding to service vehicles
@app.route('/search_os_work', methods=['GET', 'POST'])
def search_os_work():
    service_id = request.args.get('service_id')
    query = request.args.get("q", "")

    results = db.session.execute(
        db.select(AdditionalWorks).where(
            or_(
                AdditionalWorks.ow_code.ilike(f"%{query}%"),
                AdditionalWorks.ow_description.ilike(f"%{query}%")
            )
        ).limit(5)
    ).scalars().all()

    return render_template(
        'partials/os_works_rows.html',
        results=results,
        service_id=service_id
    )

# Search customer details to autofill the service page
@app.route('/search_customer', methods=['GET', 'POST'])
@login_required
def search_customer():
    vehicle_number = request.args.get("vehicle_number", "").strip().upper()

    customer = db.session.execute(
        db.select(Customer).where(
            func.upper(Customer.vehicle_number) == vehicle_number
        )
    ).scalar()

    if customer:
        return jsonify({
            "found": True,
            "customer_name": customer.customer_name,
            "vehicle_number": customer.vehicle_number,
            "mobile_number": customer.mobile_number,
            "vehicle_model": customer.vehicle_model,
            "chassis_number": customer.chassis_number,
            "address": customer.address,
            "gst_number": customer.gst_number
        })

    return jsonify({"found": False, "redirect": url_for("add_customer")})

# Search spares in the inventory
@app.route('/search_inventory', methods=['GET', 'POST'])
@login_required
def search_inventory():
    search = request.args.get("search", "").strip().upper()
    stock_filter = request.args.get("stock_filter", "")

    query = Spare.query
    if search:
        query = query.filter(
            or_(
                Spare.part_code.ilike(f"%{search}%"),
                Spare.part_description.ilike(f"%{search}%")
            )
        )

    if stock_filter == 'low':
        query = query.filter(Spare.quantity.between(1, 5))

    elif stock_filter == 'out':
        query = query.filter(Spare.quantity <= 0)

    elif stock_filter == 'available':
        query = query.filter(Spare.quantity > 0)

    spares = query.order_by(Spare.part_description).all()

    return render_template("inventory/inventory.html",
                           spares=spares,
                           search=search,
                           stock_filter=stock_filter,
        )




# =========================== Displaying Routes =================================
# View Employees route
@app.route('/employees', methods=['GET', 'POST'])
def view_employees():
    return render_template('company_file/view_employees.html')

# View customers route
@app.route('/customers')
@login_required
def view_customers():

    search = request.args.get('search', '')

    query = db.select(Customer)

    if search:
        query = query.where(or_(Customer.vehicle_number.ilike(f"%{search}%"),
                                Customer.chassis_number.ilike(f"%{search}%")
                                )
                            )

    customers = (db.session.execute(query.order_by(Customer.vehicle_number))
                 .scalars()
                 .all()
                 )

    return render_template('customers/view_customers.html', customers=customers, search=search)

# View servicing vehicles route
@app.route('/services')
@login_required
def view_services():
    services = (db.session.query(ServiceLog)
                .outerjoin(InvoiceRecord)
                .filter((InvoiceRecord.status == None) | (InvoiceRecord.status == "OPEN")).all()
    )
    return render_template('services/view_services.html', services=services)

# VIEW INVENTORY ROUTE
@app.route('/inventory', methods=['GET', 'POST'])
@login_required
def view_inventory():
    spares_details = db.session.execute(db.select(Spare)).scalars().all()
    return render_template('inventory/inventory.html', inventory=spares_details)

# VIEW LABOURS ROUTE
@app.route('/labours', methods=['GET', 'POST'])
@login_required
def view_labours():
    labours = db.session.execute(db.select(Labour)).scalars().all()
    return render_template('labour/view_labours.html', labours=labours)

# VIEW INVOICE ROUTE
@app.route('/invoice/<int:service_id>', methods=['GET', 'POST'])
def view_invoice(service_id):
    service = ServiceLog.query.get_or_404(service_id)
    invoice_no = f"INV-{datetime.now().strftime('%y%m')}-{service.id:04d}"
    today = datetime.today().strftime("%d/%m/%Y")
    invoice = InvoiceRecord.query.filter_by(
        service_id=service_id,
    ).first()

    return render_template('billing_file/service_invoice/invoice.html',
                           service=service,
                           invoice=invoice,
                           invoice_no=invoice_no,
                           today=today
                           )

# VIEW INVOICE PDF
@app.route('/view_saved_invoice/<int:invoice_id>')
def view_saved_invoice(invoice_id):
    invoice = InvoiceRecord.query.get_or_404(invoice_id)

    # return send_file(
    #     invoice.pdf_path,
    #     mimetype='application/pdf',
    #     as_attachment=False
    # )
    return render_template('billing_file/service_invoice/invoice_pdf.html',
                           service=invoice.service,
                           invoice=invoice,
                           invoice_no=invoice.invoice_no,
                           today=invoice.invoice_date.strftime("%d/%m/%Y")
                           )

# SERVICE HISTORY ROUTE
@app.route('/service_history')
@login_required
def service_history():
    query = (db.session.query(ServiceLog)
                .join(InvoiceRecord)
                .filter(InvoiceRecord.status.in_(
                    ["CLOSED","CANCELLED"]
                    )
                )
    )
    vehicle_number = request.args.get("vehicle_number" )
    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")

    if vehicle_number:
        query = query.filter(
            ServiceLog.vehicle_number.ilike(f"%{vehicle_number}%")
        )

    if from_date:
        query = query.filter(
            ServiceLog.arrival_date >= datetime.strptime(from_date, "%d/%m/%Y").date()
        )

    if to_date:
        query = query.filter(
            ServiceLog.arrival_date <= datetime.strptime(to_date, "%d/%m/%Y").date()
        )

    # Helper to filtering in html
    query = query.order_by(ServiceLog.arrival_date.desc())
    if not vehicle_number and not from_date and not to_date:
        query = query.limit(15)

    # Helper to load all if not filtered
    services = query.all()

    return render_template('services/service_history.html', services=services)

# INVOICE HISTORY ROUTE
@app.route('/invoice_records')
@login_required
def invoice_records():
    query = InvoiceRecord.query

    invoice_no = request.args.get("invoice_number")
    from_date = request.args.get("from_date")
    to_date = request.args.get("to_date")

    if invoice_no:
        query = query.filter(
            InvoiceRecord.invoice_no.ilike(f"%{invoice_no}%")
        )

    if from_date:
        query = query.filter(
            InvoiceRecord.invoice_date >= datetime.strptime(from_date, "%d-%m-%Y").date()
        )

    if to_date:
        query = query.filter(
            InvoiceRecord.invoice_date <= datetime.strptime(to_date, "%d-%m-%Y").date()
        )

    query = query.order_by(InvoiceRecord.invoice_no.desc())
    if not invoice_no and not from_date and not to_date:
        query = query.limit(15)

    invoices = query.all()

    return render_template('billing_file/invoice_records.html', invoices=invoices)


# ================================ RECORDING ROUTES =================================
@app.route('/save_invoice/<int:service_id>')
@login_required
def save_invoice(service_id):

    service = ServiceLog.query.get_or_404(service_id)
    invoice_no = (
        f"INV-{datetime.now().strftime('%y%m')}-{service.id:04d}"
    )
    today = datetime.today().date().strftime("%d/%m/%Y")

    # Needs to check for existing invoice record
    existing = InvoiceRecord.query.filter_by(
        service_id=service_id
    ).first()

    if existing:
        flash("Invoice already recorded")
        return redirect(url_for('invoice_records'))


    # PDF file saving location
    os.makedirs("static/invoices", exist_ok=True)

    # PDF file path
    pdf_file = f"static/invoices/{invoice_no}.pdf"

    # PDF Generation Code
    html = render_template(
        "billing_file/service_invoice/invoice_pdf.html",
        service=service,
        invoice=None,
        invoice_no=invoice_no,
        today=today
    )

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(
            html,
            wait_until="networkidle"
        )

        page.pdf(
            path=pdf_file,
            format="A4",
            print_background=True,
            margin={
                "top": "5mm",
                "bottom": "5mm",
                "left": "5mm",
                "right": "5mm"
            }
        )
        browser.close()

    record = InvoiceRecord(
        service_id=service_id,
        invoice_no=invoice_no,
        jobcard_no=service.jobcard_no,
        vehicle_no=service.vehicle_number,
        mobile_no=service.mobile_number,
        total_amount=service.total_amount,
        discount=service.total_discount_amount,
        tax=service.total_tax_amount,
        net_amount=service.total_net_amount,
        invoice_date=datetime.today().date(),
        pdf_path=pdf_file
    )
    db.session.add(record)
    db.session.commit()
    flash("Invoice recorded successfully.", category="success")

    return send_file(
        pdf_file,
        mimetype='application/pdf',
    )


# ================================ EDITING ROUTES =================================
@app.route('/edit_customer/<int:customer_id>', methods=['GET', 'POST'])
@login_required
def edit_customer(customer_id):

    customer = Customer.query.get_or_404(customer_id)

    if request.method == "POST":
        vehicle_number = request.form["vehicle_number"].upper()
        chassis_number = request.form["chassis_number"].upper()
        mobile_number = request.form["mobile_number"]

        # Check Vehicle Number
        existing_vehicle = Customer.query.filter(
            Customer.vehicle_number == vehicle_number,
            Customer.id != customer.id
        ).first()

        if existing_vehicle:
            flash("Vehicle number already exists.", "warning")
            return redirect(url_for('edit_customer', customer_id=customer.id))

        # Check Chassis Number
        existing_chassis = Customer.query.filter(
            Customer.chassis_number == chassis_number,
            Customer.id != customer.id
        ).first()

        if existing_chassis:
            flash("Chassis number already exists.", "warning")
            return redirect(url_for('edit_customer', customer_id=customer.id))

        # Check Mobile Number
        existing_mobile = Customer.query.filter(
            Customer.mobile_number == mobile_number,
            Customer.id != customer.id
        ).first()

        if existing_mobile:
            flash("Mobile number already exists.", "warning")
            return redirect(url_for('edit_customer', customer_id=id))


        # Update customer
        customer.customer_name = request.form["customer_name"].title()
        customer.vehicle_number = request.form["vehicle_number"].upper()
        customer.chassis_number = request.form["chassis_number"].upper()
        customer.mobile_number = request.form["mobile_number"]
        customer.vehicle_model = request.form["vehicle_model"].upper()
        customer.address = request.form["address"].title()
        customer.gst_number = request.form["gst_number"].upper()

        db.session.commit()
        flash("Customer updated successfully.", category="success")
        return redirect(url_for('view_customers'))

    return render_template(
        'customers/edit_customer.html', customer=customer
    )


# =============================== INVOICE STATUS ROUTES ==============================
# INVOICE CLOSING ROUTE
@app.route('/close_invoice/<int:invoice_id>')
@login_required
def close_invoice(invoice_id):
    invoice = InvoiceRecord.query.get_or_404(invoice_id)

    invoice.status = "CLOSED"
    db.session.commit()

    flash("Invoice closed successfully.", category="success")
    return redirect(url_for("invoice_records"))

# INVOICE CANCELLED ROUTE
@app.route('/cancel_invoice/<int:invoice_id>')
@login_required
def cancel_invoice(invoice_id):
    invoice = InvoiceRecord.query.get_or_404(invoice_id)
    invoice.status = "CANCELLED"
    db.session.commit()

    flash("Invoice cancelled successfully.", category="success")
    return redirect(url_for("invoice_records"))


# =============================== Downloading Routes ==========================
@app.route('/download_customer_template')
def download_customer_template():

    columns = [
        "Customer Name",
        "Vehicle Number",
        "Mobile Number",
        "Vehicle Model",
        "Chassis Number",
        "Address",
        "GST Number"
    ]
    df = pd.DataFrame(columns=columns)

    file_path = "static/templates/customer_template.xlsx"

    os.makedirs(
        os.path.dirname(file_path),
        exist_ok=True
    )

    df.to_excel(
        file_path, index=False
    )

    return send_file(
        file_path,
        as_attachment=True,
        download_name="customer_template.xlsx"
    )

@app.route('/download_spare_template')
def download_spare_template():

    columns = [
        "Part Code",
        "Part Name",
        "HSN Code",
        "Quantity",
        "price"
    ]
    df = pd.DataFrame(columns=columns)

    file_path = "static/templates/spare_template.xlsx"

    os.makedirs(
        os.path.dirname(file_path),
        exist_ok=True
    )

    df.to_excel(
        file_path, index=False
    )

    return send_file(
        file_path,
        as_attachment=True,
        download_name="spare_template.xlsx"
    )

@app.route('/download_inward_template')
@login_required
def download_inward_template():

    df = pd.DataFrame({
        'Part Code': ['B001'],
        'Quantity Received': [10],
        'Purchase Price': [125.00],
        'Supplier' : ['Avanish Motors'],
        'Inward Date': ['2026-06-12']
    })

    file_path = "static/templates/stock_inward_template.xlsx"

    df.to_excel(file_path, index=False)

    return send_file(
        file_path,
        as_attachment=True
    )


# =============================== User Login/Logout Routes ==========================
# LOGIN ROUTE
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
                flash("Login successful.", category="success")
                return redirect(url_for('home'))
            else:
                flash("Incorrect password.", category="danger")
                return redirect(url_for('login'))
        else:
            flash("Incorrect email or password.", category="danger")
            return redirect(url_for('login'))

    return render_template('credentials/login.html')

# REGISTER ROUTE
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        # Checking for your existence
        result = db.session.execute(db.select(User).where(User.email == email)).scalar()
        if result:
            flash('Email already registered.', category="warning")
            return redirect(url_for('home'))

        # Hashing and Salting Password
        hashed_and_salted_password = generate_password_hash(password, method='pbkdf2:sha256', salt_length=8)

        new_user = User(
            username = name,
            email = email,
            password = hashed_and_salted_password,
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful.", category="success")
        return redirect(url_for('home'))
    return render_template('credentials/register.html')

# LOGOUT ROUTE
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", category="info")
    return redirect(url_for('login'))

# FLASK CODE PART 2
if __name__ == '__main__':
    app.run(debug=True)
