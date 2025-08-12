from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate
from datetime import datetime
import os
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# تهيئة قاعدة البيانات
from models import db
db.init_app(app)
migrate = Migrate(app, db)

# إعداد نظام تسجيل الدخول
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'يرجى تسجيل الدخول أولاً'

from models import User, Book, Customer, Invoice, InvoiceItem
from api_routes import register_api_routes
from pdf_generator import generate_invoice_pdf

# تسجيل routes الـ API
register_api_routes(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# الصفحة الرئيسية
@app.route('/')
@login_required
def index():
    # إحصائيات سريعة
    total_books = Book.query.count()
    total_customers = Customer.query.count()
    total_invoices = Invoice.query.count()
    today_sales = Invoice.query.filter(
        Invoice.created_at.like(f'{datetime.now().date()}%')
    ).count()
    
    return render_template('dashboard.html',
                         total_books=total_books,
                         total_customers=total_customers,
                         total_invoices=total_invoices,
                         today_sales=today_sales)

# تسجيل الدخول
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('اسم المستخدم أو كلمة المرور غير صحيحة')
    
    return render_template('login.html')

# تسجيل الخروج
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# إدارة الكتب
@app.route('/books')
@login_required
def books():
    books = Book.query.all()
    return render_template('books/list.html', books=books)

@app.route('/books/add', methods=['GET', 'POST'])
@login_required
def add_book():
    if request.method == 'POST':
        book = Book(
            title=request.form['title'],
            author=request.form['author'],
            isbn=request.form['isbn'],
            price=float(request.form['price']),
            cost_price=float(request.form.get('cost_price', 0)),
            stock_quantity=int(request.form['stock_quantity']),
            category=request.form['category'],
            publisher=request.form.get('publisher', ''),
            publication_year=request.form.get('publication_year', None)
        )
        
        db.session.add(book)
        db.session.commit()
        flash('تم إضافة الكتاب بنجاح')
        return redirect(url_for('books'))
    
    return render_template('books/add.html')

# إدارة العملاء
@app.route('/customers')
@login_required
def customers():
    customers = Customer.query.all()
    return render_template('customers/list.html', customers=customers)

@app.route('/customers/add', methods=['GET', 'POST'])
@login_required
def add_customer():
    if request.method == 'POST':
        customer = Customer(
            name=request.form['name'],
            customer_type=request.form['customer_type'],
            phone=request.form.get('phone', ''),
            email=request.form.get('email', ''),
            address=request.form.get('address', ''),
            tax_id=request.form.get('tax_id', ''),
            rc_number=request.form.get('rc_number', ''),
            nif_number=request.form.get('nif_number', '')
        )
        
        db.session.add(customer)
        db.session.commit()
        flash('تم إضافة العميل بنجاح')
        return redirect(url_for('customers'))
    
    return render_template('customers/add.html')

# نظام الفوترة
@app.route('/invoices')
@login_required
def invoices():
    invoices = Invoice.query.order_by(Invoice.created_at.desc()).all()
    return render_template('invoices/list.html', invoices=invoices)

@app.route('/invoices/create/<invoice_type>')
@login_required
def create_invoice(invoice_type):
    customers = Customer.query.all()
    books = Book.query.filter(Book.stock_quantity > 0).all()
    today = datetime.now().strftime('%Y-%m-%d')
    return render_template('invoices/create.html', 
                         invoice_type=invoice_type,
                         customers=customers,
                         books=books,
                         today=today)

@app.route('/pos')
@login_required
def pos():
    books = Book.query.filter(Book.stock_quantity > 0).all()
    return render_template('pos/index.html', books=books)

# Route لطباعة الفاتورة PDF
@app.route('/invoices/<int:invoice_id>/print', methods=['GET'])
@login_required
def print_invoice(invoice_id):
    try:
        pdf_buffer = generate_invoice_pdf(invoice_id)
        invoice = Invoice.query.get_or_404(invoice_id)
        
        filename = f'Invoice_{invoice.invoice_number}.pdf'
        
        return send_file(
            pdf_buffer,
            as_attachment=False,  # False = عرض في المتصفح، True = تحميل
            download_name=filename,
            mimetype='application/pdf'
        )
    except Exception as e:
        print(f"خطأ في إنشاء PDF: {str(e)}")
        flash(f'خطأ في إنشاء PDF: {str(e)}', 'danger')
        return redirect(url_for('invoices'))

# Route لتحميل الفاتورة PDF
@app.route('/invoices/<int:invoice_id>/download', methods=['GET'])
@login_required
def download_invoice(invoice_id):
    try:
        pdf_buffer = generate_invoice_pdf(invoice_id)
        invoice = Invoice.query.get_or_404(invoice_id)
        
        filename = f'Invoice_{invoice.invoice_number}.pdf'
        
        return send_file(
            pdf_buffer,
            as_attachment=True,  # True = تحميل مباشر
            download_name=filename,
            mimetype='application/pdf'
        )
    except Exception as e:
        print(f"خطأ في إنشاء PDF: {str(e)}")
        flash(f'خطأ في إنشاء PDF: {str(e)}', 'danger')
        return redirect(url_for('invoices'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # إنشاء مستخدم افتراضي إذا لم يوجد
        if not User.query.first():
            admin_user = User(username='admin', email='admin@library.dz')
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            db.session.commit()
    
    app.run(debug=True, host='0.0.0.0', port=5000)