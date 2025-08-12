from flask import Blueprint, request, jsonify, render_template_string
from models import db, Book, Customer, Invoice, InvoiceItem, User, StockMovement, LoyaltyTransaction
from datetime import datetime, timedelta
import json

api = Blueprint('api', __name__, url_prefix='/api')

# API البحث في الكتب
@api.route('/books/search')
def search_books():
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify([])
    
    books = Book.query.filter(
        Book.title.contains(query) | 
        Book.author.contains(query) |
        Book.isbn.contains(query)
    ).limit(10).all()
    
    return jsonify([{
        'id': book.id,
        'title': book.title,
        'author': book.author,
        'price': book.price,
        'stock_quantity': book.stock_quantity,
        'isbn': book.isbn
    } for book in books])

# API البحث بالباركود
@api.route('/books/barcode')
def search_by_barcode():
    barcode = request.args.get('barcode', '')
    
    book = Book.query.filter_by(barcode=barcode).first()
    if not book:
        book = Book.query.filter_by(isbn=barcode).first()
    
    if book:
        return jsonify({
            'id': book.id,
            'title': book.title,
            'author': book.author,
            'price': book.price,
            'stock_quantity': book.stock_quantity
        })
    else:
        return jsonify(None)

# API البحث في العملاء
@api.route('/customers/search')
def search_customers():
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify([])
    
    customers = Customer.query.filter(
        Customer.name.contains(query) |
        Customer.phone.contains(query) |
        Customer.email.contains(query)
    ).limit(10).all()
    
    return jsonify([{
        'id': customer.id,
        'name': customer.name,
        'customer_type': customer.customer_type,
        'phone': customer.phone,
        'email': customer.email,
        'nif_number': customer.nif_number
    } for customer in customers])

# API نقاط البيع - إتمام البيع
@api.route('/pos/checkout', methods=['POST'])
def pos_checkout():
    try:
        data = request.get_json()
        
        # إنشاء العميل العام إذا لم يكن محدد
        customer_id = data.get('customer_id')
        if not customer_id:
            general_customer = Customer.query.filter_by(name='عميل عام').first()
            if not general_customer:
                general_customer = Customer(
                    name='عميل عام',
                    customer_type='individual'
                )
                db.session.add(general_customer)
                db.session.flush()
            customer_id = general_customer.id
        
        # إنشاء الفاتورة
        invoice_type = data.get('invoice_type', 'simplified')
        invoice = Invoice(
            invoice_number=Invoice.generate_invoice_number(invoice_type),
            invoice_type=invoice_type,
            customer_id=customer_id,
            payment_method=data.get('payment_method', 'cash'),
            notes=data.get('notes', ''),
            user_id=1  # المستخدم الحالي - يجب تطوير هذا لاحقاً
        )
        
        db.session.add(invoice)
        db.session.flush()
        
        # إضافة عناصر الفاتورة
        total_subtotal = 0
        for item_data in data.get('items', []):
            book = Book.query.get(item_data['bookId'])
            if not book:
                continue
                
            # التحقق من المخزون
            if book.stock_quantity < item_data['quantity']:
                return jsonify({'error': f'المخزون غير كافي للكتاب: {book.title}'}), 400
            
            # إنشاء عنصر الفاتورة
            invoice_item = InvoiceItem(
                invoice_id=invoice.id,
                book_id=book.id,
                quantity=item_data['quantity'],
                unit_price=item_data['price'],
                discount_rate=0
            )
            invoice_item.calculate_line_total()
            total_subtotal += invoice_item.line_total
            
            db.session.add(invoice_item)
            
            # تحديث المخزون
            book.stock_quantity -= item_data['quantity']
            
            # إضافة حركة المخزون
            stock_movement = StockMovement(
                book_id=book.id,
                movement_type='out',
                quantity=item_data['quantity'],
                reference_type='invoice',
                reference_id=invoice.id,
                notes=f'بيع - فاتورة رقم {invoice.invoice_number}',
                user_id=1
            )
            db.session.add(stock_movement)
        
        # حساب الإجماليات
        invoice.subtotal = total_subtotal
        invoice.discount_amount = data.get('discount_amount', 0)
        
        # حساب الضريبة للفواتير التجارية
        if invoice_type == 'commercial':
            from config import Config
            invoice.tax_amount = invoice.subtotal * Config.TVA_RATE
        else:
            invoice.tax_amount = 0
            
        invoice.total_amount = invoice.subtotal + invoice.tax_amount - invoice.discount_amount
        
        # تحديث إجمالي مشتريات العميل ونقاط الولاء
        customer = Customer.query.get(customer_id)
        if customer and customer.name != 'عميل عام':
            customer.total_purchases += invoice.total_amount
            
            # إضافة نقاط الولاء (نقطة لكل 100 دج)
            points_earned = int(invoice.total_amount / 100)
            if points_earned > 0:
                customer.loyalty_points += points_earned
                
                loyalty_transaction = LoyaltyTransaction(
                    customer_id=customer.id,
                    transaction_type='earn',
                    points=points_earned,
                    invoice_id=invoice.id,
                    description=f'نقاط من فاتورة رقم {invoice.invoice_number}'
                )
                db.session.add(loyalty_transaction)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'invoice_id': invoice.id,
            'invoice_number': invoice.invoice_number,
            'total': invoice.total_amount
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# API عرض الفاتورة
@api.route('/invoices/<int:invoice_id>/view')
def view_invoice(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    
    # قالب HTML لعرض الفاتورة
    invoice_template = """
    <div class="invoice-view">
        <div class="row mb-4">
            <div class="col-6">
                <h4>{{ invoice.customer.name }}</h4>
                <p class="mb-0">{{ invoice.customer.address or 'لا يوجد عنوان' }}</p>
                {% if invoice.customer.phone %}
                <p class="mb-0">الهاتف: {{ invoice.customer.phone }}</p>
                {% endif %}
                {% if invoice.customer.nif_number %}
                <p class="mb-0">رقم NIF: {{ invoice.customer.nif_number }}</p>
                {% endif %}
            </div>
            <div class="col-6 text-end">
                <h4>فاتورة رقم: {{ invoice.invoice_number }}</h4>
                <p class="mb-0">التاريخ: {{ invoice.created_at.strftime('%Y-%m-%d') }}</p>
                <p class="mb-0">النوع: 
                    {% if invoice.invoice_type == 'commercial' %}تجارية
                    {% elif invoice.invoice_type == 'simplified' %}مبسطة
                    {% elif invoice.invoice_type == 'proforma' %}تمهيدية
                    {% else %}{{ invoice.invoice_type }}
                    {% endif %}
                </p>
            </div>
        </div>
        
        <table class="table table-striped">
            <thead>
                <tr>
                    <th>الكتاب</th>
                    <th>الكمية</th>
                    <th>السعر</th>
                    <th>المجموع</th>
                </tr>
            </thead>
            <tbody>
                {% for item in invoice.items %}
                <tr>
                    <td>{{ item.book.title }}</td>
                    <td>{{ item.quantity }}</td>
                    <td>{{ "%.2f"|format(item.unit_price) }} د.ج</td>
                    <td>{{ "%.2f"|format(item.line_total) }} د.ج</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
        
        <div class="row">
            <div class="col-6"></div>
            <div class="col-6">
                <table class="table table-borderless">
                    <tr>
                        <td>المجموع الجزئي:</td>
                        <td class="text-end">{{ "%.2f"|format(invoice.subtotal) }} د.ج</td>
                    </tr>
                    {% if invoice.tax_amount > 0 %}
                    <tr>
                        <td>الضريبة TVA:</td>
                        <td class="text-end">{{ "%.2f"|format(invoice.tax_amount) }} د.ج</td>
                    </tr>
                    {% endif %}
                    {% if invoice.discount_amount > 0 %}
                    <tr>
                        <td>الخصم:</td>
                        <td class="text-end">-{{ "%.2f"|format(invoice.discount_amount) }} د.ج</td>
                    </tr>
                    {% endif %}
                    <tr class="table-primary">
                        <td><strong>الإجمالي:</strong></td>
                        <td class="text-end"><strong>{{ "%.2f"|format(invoice.total_amount) }} د.ج</strong></td>
                    </tr>
                </table>
            </div>
        </div>
        
        {% if invoice.notes %}
        <div class="mt-3">
            <strong>ملاحظات:</strong>
            <p>{{ invoice.notes }}</p>
        </div>
        {% endif %}
    </div>
    """
    
    return render_template_string(invoice_template, invoice=invoice)

# API إلغاء الفاتورة
@api.route('/invoices/<int:invoice_id>/cancel', methods=['POST'])
def cancel_invoice(invoice_id):
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        
        if invoice.is_cancelled:
            return jsonify({'error': 'الفاتورة ملغاة مسبقاً'}), 400
        
        # إعادة الكميات للمخزون
        for item in invoice.items:
            item.book.stock_quantity += item.quantity
            
            # إضافة حركة مخزون
            stock_movement = StockMovement(
                book_id=item.book.id,
                movement_type='in',
                quantity=item.quantity,
                reference_type='invoice_cancel',
                reference_id=invoice.id,
                notes=f'إلغاء فاتورة رقم {invoice.invoice_number}',
                user_id=1
            )
            db.session.add(stock_movement)
        
        # تحديث إجمالي العميل
        if invoice.customer.name != 'عميل عام':
            invoice.customer.total_purchases -= invoice.total_amount
            
            # إلغاء نقاط الولاء
            points_to_remove = int(invoice.total_amount / 100)
            if points_to_remove > 0:
                invoice.customer.loyalty_points = max(0, invoice.customer.loyalty_points - points_to_remove)
                
                loyalty_transaction = LoyaltyTransaction(
                    customer_id=invoice.customer.id,
                    transaction_type='redeem',
                    points=points_to_remove,
                    invoice_id=invoice.id,
                    description=f'إلغاء نقاط من فاتورة رقم {invoice.invoice_number}'
                )
                db.session.add(loyalty_transaction)
        
        invoice.is_cancelled = True
        db.session.commit()
        
        return jsonify({'success': True})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# API نسخ الفاتورة
@api.route('/invoices/<int:invoice_id>/duplicate', methods=['POST'])
def duplicate_invoice(invoice_id):
    try:
        original_invoice = Invoice.query.get_or_404(invoice_id)
        
        # إنشاء فاتورة جديدة
        new_invoice = Invoice(
            invoice_number=Invoice.generate_invoice_number(original_invoice.invoice_type),
            invoice_type=original_invoice.invoice_type,
            customer_id=original_invoice.customer_id,
            payment_method=original_invoice.payment_method,
            notes=original_invoice.notes + ' (نسخة)',
            user_id=1
        )
        
        db.session.add(new_invoice)
        db.session.flush()
        
        # نسخ العناصر
        for original_item in original_invoice.items:
            new_item = InvoiceItem(
                invoice_id=new_invoice.id,
                book_id=original_item.book_id,
                quantity=original_item.quantity,
                unit_price=original_item.unit_price,
                discount_rate=original_item.discount_rate,
                line_total=original_item.line_total
            )
            db.session.add(new_item)
        
        # نسخ الإجماليات
        new_invoice.subtotal = original_invoice.subtotal
        new_invoice.tax_amount = original_invoice.tax_amount
        new_invoice.discount_amount = original_invoice.discount_amount
        new_invoice.total_amount = original_invoice.total_amount
        new_invoice.payment_status = 'unpaid'  # الفاتورة الجديدة غير مدفوعة
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'new_invoice_id': new_invoice.id
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500



# API التقارير - إحصائيات سريعة
@api.route('/reports/dashboard')
def dashboard_stats():
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # مبيعات اليوم
    today_sales = db.session.query(db.func.sum(Invoice.total_amount)).filter(
        db.func.date(Invoice.created_at) == today,
        Invoice.is_cancelled == False
    ).scalar() or 0
    
    # مبيعات الأسبوع
    week_sales = db.session.query(db.func.sum(Invoice.total_amount)).filter(
        db.func.date(Invoice.created_at) >= week_ago,
        Invoice.is_cancelled == False
    ).scalar() or 0
    
    # مبيعات الشهر
    month_sales = db.session.query(db.func.sum(Invoice.total_amount)).filter(
        db.func.date(Invoice.created_at) >= month_ago,
        Invoice.is_cancelled == False
    ).scalar() or 0
    
    # الكتب الأكثر مبيعاً
    top_books = db.session.query(
        Book.title,
        db.func.sum(InvoiceItem.quantity).label('total_sold')
    ).join(InvoiceItem).join(Invoice).filter(
        Invoice.is_cancelled == False
    ).group_by(Book.id).order_by(db.desc('total_sold')).limit(5).all()
    
    # المخزون المنخفض
    low_stock = Book.query.filter(
        Book.stock_quantity <= Book.min_stock_level,
        Book.stock_quantity > 0
    ).count()
    
    # نفد المخزون
    out_of_stock = Book.query.filter(Book.stock_quantity == 0).count()
    
    return jsonify({
        'sales': {
            'today': float(today_sales),
            'week': float(week_sales),
            'month': float(month_sales)
        },
        'top_books': [{'title': book.title, 'sold': int(sold)} for book, sold in top_books],
        'inventory': {
            'low_stock': low_stock,
            'out_of_stock': out_of_stock
        }
    })

# تسجيل Blueprint
def register_api_routes(app):
    app.register_blueprint(api)