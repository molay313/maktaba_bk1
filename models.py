from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

# استيراد db من الخارج لتجنب الاستيراد الدائري
db = SQLAlchemy()

class User(UserMixin, db.Model):
    """نموذج المستخدمين"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255))
    role = db.Column(db.String(20), default='employee')  # admin, manager, employee
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Book(db.Model):
    """نموذج الكتب"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    isbn = db.Column(db.String(20), unique=True)
    barcode = db.Column(db.String(50), unique=True)
    price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, default=0)  # سعر التكلفة
    stock_quantity = db.Column(db.Integer, default=0)
    min_stock_level = db.Column(db.Integer, default=5)  # الحد الأدنى للمخزون
    category = db.Column(db.String(100))
    publisher = db.Column(db.String(200))
    publication_year = db.Column(db.Integer)
    language = db.Column(db.String(50), default='Arabic')
    pages = db.Column(db.Integer)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # العلاقات
    invoice_items = db.relationship('InvoiceItem', backref='book', lazy=True)
    
    @property
    def is_low_stock(self):
        return self.stock_quantity <= self.min_stock_level
    
    @property
    def total_sold(self):
        return sum([item.quantity for item in self.invoice_items])

class Customer(db.Model):
    """نموذج العملاء"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    customer_type = db.Column(db.String(20), nullable=False)  # individual, company, school, institution
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    
    # معلومات ضريبية (للمؤسسات)
    tax_id = db.Column(db.String(50))  # NIF
    rc_number = db.Column(db.String(50))  # رقم السجل التجاري
    nif_number = db.Column(db.String(20))
    
    # نقاط الولاء
    loyalty_points = db.Column(db.Integer, default=0)
    total_purchases = db.Column(db.Float, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    invoices = db.relationship('Invoice', backref='customer', lazy=True)
    
    @property
    def needs_tax_invoice(self):
        """تحديد ما إذا كان العميل يحتاج فاتورة ضريبية"""
        return self.customer_type in ['company', 'school', 'institution']

class Invoice(db.Model):
    """نموذج الفواتير"""
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    invoice_type = db.Column(db.String(20), nullable=False)  # commercial, simplified, proforma, credit_note, debit_note
    
    # معلومات العميل
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    
    # معلومات المالية
    subtotal = db.Column(db.Float, default=0)  # المبلغ قبل الضريبة
    tax_amount = db.Column(db.Float, default=0)  # مبلغ الضريبة
    discount_amount = db.Column(db.Float, default=0)  # مبلغ الخصم
    total_amount = db.Column(db.Float, default=0)  # المبلغ الإجمالي
    
    # معلومات الدفع
    payment_method = db.Column(db.String(20), default='cash')  # cash, card, check, transfer
    payment_status = db.Column(db.String(20), default='paid')  # paid, partial, unpaid
    
    # التواريخ
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime)
    
    # ملاحظات
    notes = db.Column(db.Text)
    
    # إعدادات
    is_cancelled = db.Column(db.Boolean, default=False)
    
    # العلاقات
    items = db.relationship('InvoiceItem', backref='invoice', lazy=True, cascade='all, delete-orphan')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    def calculate_totals(self):
        """حساب إجماليات الفاتورة"""
        self.subtotal = sum([item.line_total for item in self.items])
        
        if self.customer.needs_tax_invoice and self.invoice_type == 'commercial':
            from config import Config
            self.tax_amount = self.subtotal * Config.TVA_RATE
        else:
            self.tax_amount = 0
        
        self.total_amount = self.subtotal + self.tax_amount - self.discount_amount
    
    @staticmethod
    def generate_invoice_number(invoice_type):
        """توليد رقم فاتورة فريد"""
        year = datetime.now().year
        month = datetime.now().month
        
        # أكواد أنواع الفواتير
        type_codes = {
            'commercial': 'FC',
            'simplified': 'FS', 
            'proforma': 'FP',
            'credit_note': 'AV',
            'debit_note': 'AD'
        }
        
        code = type_codes.get(invoice_type, 'FG')
        
        # البحث عن آخر رقم
        last_invoice = Invoice.query.filter(
            Invoice.invoice_number.like(f'{code}{year}{month:02d}%')
        ).order_by(Invoice.invoice_number.desc()).first()
        
        if last_invoice:
            last_number = int(last_invoice.invoice_number[-4:])
            new_number = last_number + 1
        else:
            new_number = 1
        
        return f'{code}{year}{month:02d}{new_number:04d}'

class InvoiceItem(db.Model):
    """نموذج عناصر الفاتورة"""
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoice.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    discount_rate = db.Column(db.Float, default=0)  # نسبة الخصم %
    line_total = db.Column(db.Float, nullable=False)
    
    def calculate_line_total(self):
        """حساب إجمالي السطر"""
        subtotal = self.quantity * self.unit_price
        discount = subtotal * (self.discount_rate / 100)
        self.line_total = subtotal - discount

class StockMovement(db.Model):
    """نموذج حركات المخزون"""
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    movement_type = db.Column(db.String(20), nullable=False)  # in, out, adjustment
    quantity = db.Column(db.Integer, nullable=False)
    reference_type = db.Column(db.String(20))  # invoice, purchase, adjustment
    reference_id = db.Column(db.Integer)
    notes = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    # العلاقات
    book = db.relationship('Book', backref='stock_movements')
    user = db.relationship('User', backref='stock_movements')

class LoyaltyTransaction(db.Model):
    """نموذج معاملات نقاط الولاء"""
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # earn, redeem
    points = db.Column(db.Integer, nullable=False)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoice.id'))
    description = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    customer = db.relationship('Customer', backref='loyalty_transactions')
    invoice = db.relationship('Invoice', backref='loyalty_transactions')