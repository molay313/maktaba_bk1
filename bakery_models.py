from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import enum
from decimal import Decimal
import os

db = SQLAlchemy()

class ProductCategory(enum.Enum):
    BREAD = "خبز"
    TRADITIONAL_SWEETS = "حلويات"
    CAKES = "كيك"  
    BISCUITS = "بسكوت"

class PaymentMethod(enum.Enum):
    CASH = "CASH"
    CARD = "CARD"
    CHECK = "CHECK"

class InvoiceType(enum.Enum):
    NORMAL = "NORMAL"
    SIMPLIFIED = "SIMPLIFIED"
    PROFORMA = "PROFORMA"

# نموذج إعدادات المخبزة
class BakerySettings(db.Model):
    __tablename__ = 'bakery_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    bakery_name = db.Column(db.String(100), nullable=False, default="مخبزة الأصالة")
    address = db.Column(db.String(200), nullable=False, default="")
    phone = db.Column(db.String(20), nullable=False, default="")
    nif = db.Column(db.String(20), nullable=False, default="")  # الرقم الضريبي
    nis = db.Column(db.String(20), nullable=False, default="")  # رقم التأمين الاجتماعي
    rc = db.Column(db.String(20), nullable=False, default="")   # رقم السجل التجاري
    tva_number = db.Column(db.String(25), nullable=False, default="")  # رقم TVA
    default_tva_rate = db.Column(db.Float, default=19.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<BakerySettings {self.bakery_name}>'

# نموذج المنتجات
class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.Enum(ProductCategory), nullable=False)
    price = db.Column(db.Float, nullable=False)
    cost_price = db.Column(db.Float, default=0.0)  # سعر التكلفة
    stock_quantity = db.Column(db.Integer, default=0)
    min_stock_level = db.Column(db.Integer, default=5)
    unit = db.Column(db.String(20), nullable=False)  # رغيف، كيلو، قطعة
    description = db.Column(db.Text, default='')
    tva_rate = db.Column(db.Float, default=19.0)  # معدل الضريبة
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # العلاقات
    invoice_items = db.relationship('InvoiceItem', backref='product', lazy=True)
    stock_movements = db.relationship('StockMovement', backref='product', lazy=True)
    production_items = db.relationship('ProductionItem', backref='product', lazy=True)
    
    def __repr__(self):
        return f'<Product {self.name}>'
    
    def is_low_stock(self):
        """التحقق من انخفاض المخزون"""
        return self.stock_quantity <= self.min_stock_level
    
    def calculate_profit_margin(self):
        """حساب هامش الربح"""
        if self.cost_price > 0:
            return ((self.price - self.cost_price) / self.cost_price) * 100
        return 0

# نموذج العملاء
class Customer(db.Model):
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), default='')
    email = db.Column(db.String(100), default='')
    address = db.Column(db.Text, default='')
    is_regular = db.Column(db.Boolean, default=False)  # عميل منتظم
    total_purchases = db.Column(db.Float, default=0.0)  # إجمالي المشتريات
    loyalty_points = db.Column(db.Integer, default=0)  # نقاط الولاء
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # العلاقات
    invoices = db.relationship('Invoice', backref='customer', lazy=True)
    
    def __repr__(self):
        return f'<Customer {self.name}>'

# نموذج الفواتير
class Invoice(db.Model):
    __tablename__ = 'invoices'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    invoice_type = db.Column(db.Enum(InvoiceType), default=InvoiceType.NORMAL)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    invoice_date = db.Column(db.Date, default=date.today)
    subtotal = db.Column(db.Float, default=0.0)  # المجموع قبل الضريبة
    tva_amount = db.Column(db.Float, default=0.0)  # قيمة الضريبة
    discount_amount = db.Column(db.Float, default=0.0)  # قيمة الخصم
    total_amount = db.Column(db.Float, default=0.0)  # المجموع الإجمالي
    payment_method = db.Column(db.Enum(PaymentMethod), default=PaymentMethod.CASH)
    paid_amount = db.Column(db.Float, default=0.0)  # المبلغ المدفوع
    change_amount = db.Column(db.Float, default=0.0)  # المبلغ المرتجع
    notes = db.Column(db.Text, default='')
    is_paid = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # العلاقات
    items = db.relationship('InvoiceItem', backref='invoice', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Invoice {self.invoice_number}>'
    
    def generate_invoice_number(self):
        """إنشاء رقم فاتورة تلقائياً"""
        today = datetime.now()
        year = today.strftime('%Y')
        month = today.strftime('%m')
        day = today.strftime('%d')
        
        # البحث عن آخر فاتورة في نفس اليوم
        last_invoice = Invoice.query.filter(
            Invoice.invoice_number.like(f'INV-{year}{month}{day}-%')
        ).order_by(Invoice.id.desc()).first()
        
        if last_invoice:
            # استخراج الرقم التسلسلي من آخر فاتورة
            last_sequence = int(last_invoice.invoice_number.split('-')[-1])
            sequence = last_sequence + 1
        else:
            sequence = 1
        
        return f'INV-{year}{month}{day}-{sequence:04d}'

# نموذج عناصر الفاتورة
class InvoiceItem(db.Model):
    __tablename__ = 'invoice_items'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, default=0.0)  # الكمية × السعر
    tva_rate = db.Column(db.Float, default=19.0)  # معدل الضريبة
    tva_amount = db.Column(db.Float, default=0.0)  # قيمة الضريبة
    total = db.Column(db.Float, default=0.0)  # الإجمالي شامل الضريبة
    
    def __repr__(self):
        return f'<InvoiceItem {self.product.name} x{self.quantity}>'
    
    def calculate_totals(self):
        """حساب المجاميع"""
        self.subtotal = self.quantity * self.unit_price
        self.tva_amount = self.subtotal * (self.tva_rate / 100)
        self.total = self.subtotal + self.tva_amount

# نموذج المواد الخام
class RawMaterial(db.Model):
    __tablename__ = 'raw_materials'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    unit = db.Column(db.String(20), nullable=False)  # كيلو، لتر، قطعة
    current_stock = db.Column(db.Float, default=0.0)
    min_stock_level = db.Column(db.Float, default=0.0)
    cost_per_unit = db.Column(db.Float, default=0.0)
    supplier = db.Column(db.String(100), default='')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<RawMaterial {self.name}>'
    
    def is_low_stock(self):
        """التحقق من انخفاض المخزون"""
        return self.current_stock <= self.min_stock_level

# نموذج حركات المخزون
class StockMovement(db.Model):
    __tablename__ = 'stock_movements'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    movement_type = db.Column(db.String(10), nullable=False)  # 'in' أو 'out'
    quantity = db.Column(db.Float, nullable=False)
    reference = db.Column(db.String(100), default='')  # مرجع العملية
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.String(50), default='النظام')
    
    def __repr__(self):
        return f'<StockMovement {self.movement_type} {self.quantity}>'

# نموذج الإنتاج اليومي
class Production(db.Model):
    __tablename__ = 'production'
    
    id = db.Column(db.Integer, primary_key=True)
    production_date = db.Column(db.Date, default=date.today)
    shift = db.Column(db.String(20), default='صباحي')  # صباحي، مسائي
    total_products = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # العلاقات
    items = db.relationship('ProductionItem', backref='production', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Production {self.production_date}>'

# نموذج عناصر الإنتاج
class ProductionItem(db.Model):
    __tablename__ = 'production_items'
    
    id = db.Column(db.Integer, primary_key=True)
    production_id = db.Column(db.Integer, db.ForeignKey('production.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity_produced = db.Column(db.Float, nullable=False)
    cost_per_unit = db.Column(db.Float, default=0.0)
    total_cost = db.Column(db.Float, default=0.0)
    
    def __repr__(self):
        return f'<ProductionItem {self.product.name} x{self.quantity_produced}>'
    
    def calculate_total_cost(self):
        """حساب التكلفة الإجمالية"""
        self.total_cost = self.quantity_produced * self.cost_per_unit

# نموذج المصروفات
class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # مواد خام، كهرباء، أجور...
    amount = db.Column(db.Float, nullable=False)
    expense_date = db.Column(db.Date, default=date.today)
    payment_method = db.Column(db.Enum(PaymentMethod), default=PaymentMethod.CASH)
    receipt_number = db.Column(db.String(50), default='')
    supplier = db.Column(db.String(100), default='')
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Expense {self.description}: {self.amount}>'

# نموذج التقارير المحفوظة (للتقارير المخصصة)
class SavedReport(db.Model):
    __tablename__ = 'saved_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    report_name = db.Column(db.String(100), nullable=False)
    report_type = db.Column(db.String(50), nullable=False)  # daily, weekly, monthly, custom
    parameters = db.Column(db.Text, default='{}')  # JSON parameters
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_generated = db.Column(db.DateTime, nullable=True)
    
    def __repr__(self):
        return f'<SavedReport {self.report_name}>'

# دوال مساعدة
def init_database(app):
    """تهيئة قاعدة البيانات"""
    with app.app_context():
        db.create_all()
        print("تم إنشاء جداول قاعدة البيانات بنجاح!")

def create_sample_data(app):
    """إنشاء بيانات تجريبية"""
    with app.app_context():
        # التحقق من وجود بيانات
        if Product.query.first():
            print("البيانات التجريبية موجودة مسبقاً")
            return
        
        # إنشاء العميل الافتراضي
        default_customer = Customer(
            name="عميل نقدي",
            phone="",
            address="",
            is_regular=False
        )
        db.session.add(default_customer)
        db.session.flush()  # للحصول على ID
        
        # إنشاء المنتجات التجريبية
        products = [
            # خبز
            Product(name="خبز عادي", category=ProductCategory.BREAD, price=25.0, cost_price=18.0, 
                   stock_quantity=100, unit="رغيف", description="خبز طازج يومياً"),
            Product(name="خبز أسمر", category=ProductCategory.BREAD, price=30.0, cost_price=22.0,
                   stock_quantity=50, unit="رغيف", description="خبز أسمر صحي"),
            Product(name="باجيت فرنسي", category=ProductCategory.BREAD, price=35.0, cost_price=25.0,
                   stock_quantity=30, unit="رغيف", description="خبز فرنسي مقرمش"),
            
            # حلويات تقليدية
            Product(name="مقروط باللوز", category=ProductCategory.TRADITIONAL_SWEETS, price=150.0, cost_price=100.0,
                   stock_quantity=20, unit="قطعة", description="مقروط تقليدي محشو باللوز"),
            Product(name="زلابية", category=ProductCategory.TRADITIONAL_SWEETS, price=200.0, cost_price=140.0,
                   stock_quantity=15, unit="قطعة", description="زلابية محشوة بالكريمة"),
            Product(name="قريوش", category=ProductCategory.TRADITIONAL_SWEETS, price=100.0, cost_price=70.0,
                   stock_quantity=25, unit="قطعة", description="قريوش تقليدي"),
            Product(name="كعك العيد", category=ProductCategory.TRADITIONAL_SWEETS, price=250.0, cost_price=180.0,
                   stock_quantity=12, unit="قطعة", description="كعك العيد المحشو"),
            
            # كيك ومناسبات
            Product(name="كعكة عيد ميلاد", category=ProductCategory.CAKES, price=1200.0, cost_price=800.0,
                   stock_quantity=5, unit="قطعة", description="كعكة مخصصة للأعياد"),
            Product(name="كعكة الشوكولاتة", category=ProductCategory.CAKES, price=800.0, cost_price=500.0,
                   stock_quantity=8, unit="قطعة", description="كعكة بالشوكولاتة الداكنة"),
            
            # بسكوت
            Product(name="بسكوت منزلي", category=ProductCategory.BISCUITS, price=120.0, cost_price=80.0,
                   stock_quantity=40, unit="كيلو", description="بسكوت منزلي طازج")
        ]
        
        for product in products:
            db.session.add(product)
        
        # إعدادات المخبزة
        settings = BakerySettings(
            bakery_name="مخبزة الأصالة",
            address="حي السلام، الجزائر العاصمة",
            phone="0123456789",
            nif="123456789012345",
            nis="987654321",
            rc="98/00123456789", 
            tva_number="12345678901234567890"
        )
        db.session.add(settings)
        
        # مواد خام تجريبية
        raw_materials = [
            RawMaterial(name="دقيق أبيض", unit="كيلو", current_stock=500.0, min_stock_level=50.0, 
                       cost_per_unit=80.0, supplier="مطاحن الهضاب"),
            RawMaterial(name="دقيق أسمر", unit="كيلو", current_stock=200.0, min_stock_level=30.0,
                       cost_per_unit=90.0, supplier="مطاحن الهضاب"),
            RawMaterial(name="سكر", unit="كيلو", current_stock=100.0, min_stock_level=20.0,
                       cost_per_unit=120.0, supplier="سكر الجزائر"),
            RawMaterial(name="خميرة", unit="كيلو", current_stock=50.0, min_stock_level=10.0,
                       cost_per_unit=400.0, supplier="خميرة الصحراء"),
            RawMaterial(name="لوز", unit="كيلو", current_stock=25.0, min_stock_level=5.0,
                       cost_per_unit=1500.0, supplier="تجار الجملة")
        ]
        
        for material in raw_materials:
            db.session.add(material)
        
        db.session.commit()
        print("تم إنشاء البيانات التجريبية بنجاح!")