from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from datetime import datetime, timedelta
import sqlite3
import os
from decimal import Decimal
import json

app = Flask(__name__)
app.secret_key = 'bakery_secret_key_2024'

# إعداد قاعدة البيانات
DATABASE = 'instance/bakery.db'

def init_db():
    """إنشاء قاعدة البيانات والجداول"""
    if not os.path.exists('instance'):
        os.makedirs('instance')
    
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # جدول المنتجات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price DECIMAL(10,2) NOT NULL,
            unit TEXT NOT NULL,
            description TEXT,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # جدول المبيعات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            customer_phone TEXT,
            total_amount DECIMAL(10,2) NOT NULL,
            tax_amount DECIMAL(10,2) DEFAULT 0,
            discount_amount DECIMAL(10,2) DEFAULT 0,
            final_amount DECIMAL(10,2) NOT NULL,
            payment_method TEXT DEFAULT 'cash',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            invoice_number TEXT UNIQUE
        )
    ''')
    
    # جدول تفاصيل المبيعات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity DECIMAL(10,2) NOT NULL,
            unit_price DECIMAL(10,2) NOT NULL,
            total_price DECIMAL(10,2) NOT NULL,
            FOREIGN KEY (sale_id) REFERENCES sales (id),
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    # جدول المخزون (اختياري للمتابعة)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity_produced DECIMAL(10,2) DEFAULT 0,
            quantity_sold DECIMAL(10,2) DEFAULT 0,
            date DATE DEFAULT CURRENT_DATE,
            notes TEXT,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    # جدول المصاريف
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            amount DECIMAL(10,2) NOT NULL,
            expense_date DATE DEFAULT CURRENT_DATE,
            payment_method TEXT DEFAULT 'cash',
            receipt_number TEXT,
            supplier TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # جدول العملاء
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            email TEXT,
            address TEXT,
            is_regular BOOLEAN DEFAULT 0,
            total_purchases DECIMAL(10,2) DEFAULT 0,
            loyalty_points INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # جدول المواد الخام
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS raw_materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            unit TEXT NOT NULL,
            current_stock DECIMAL(10,2) DEFAULT 0,
            min_stock_level DECIMAL(10,2) DEFAULT 0,
            cost_per_unit DECIMAL(10,2) DEFAULT 0,
            supplier TEXT,
            expiry_date DATE,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# إدراج بيانات تجريبية
def insert_sample_data():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # التحقق من وجود بيانات
    cursor.execute('SELECT COUNT(*) FROM products')
    if cursor.fetchone()[0] > 0:
        conn.close()
        return
    
    # منتجات المخبزة
    sample_products = [
        # خبز
        ('خبز أبيض', 'خبز', 25.00, 'رغيف', 'خبز أبيض طازج'),
        ('خبز أسمر', 'خبز', 30.00, 'رغيف', 'خبز أسمر صحي'),
        ('خبز فرنسي', 'خبز', 35.00, 'رغيف', 'خبز فرنسي مقرمش'),
        
        # حلويات تقليدية
        ('مقروط', 'حلويات', 150.00, 'كيلو', 'مقروط تقليدي بالتمر'),
        ('زلابية', 'حلويات', 200.00, 'كيلو', 'زلابية محشوة'),
        ('قريوش', 'حلويات', 180.00, 'كيلو', 'قريوش تقليدي'),
        ('كعك العيد', 'حلويات', 250.00, 'كيلو', 'كعك العيد المحشو'),
        ('حلوة الترك', 'حلويات', 300.00, 'كيلو', 'حلوة الترك الفاخرة'),
        
        # منتجات أخرى
        ('كعكة الولادة', 'كيك', 1200.00, 'قطعة', 'كعكة مخصصة للمناسبات'),
        ('بسكوت منزلي', 'بسكوت', 120.00, 'كيلو', 'بسكوت منزلي طازج')
    ]
    
    cursor.executemany(
        'INSERT INTO products (name, category, price, unit, description) VALUES (?, ?, ?, ?, ?)',
        sample_products
    )
    
    conn.commit()
    conn.close()

@app.route('/')
def dashboard():
    """الصفحة الرئيسية - لوحة التحكم"""
    conn = get_db_connection()
    
    # إحصائيات اليوم
    today = datetime.now().strftime('%Y-%m-%d')
    today_sales = conn.execute('''
        SELECT COUNT(*) as count, COALESCE(SUM(final_amount), 0) as total
        FROM sales 
        WHERE DATE(created_at) = ?
    ''', (today,)).fetchone()
    
    # إحصائيات الأسبوع
    week_start = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    week_sales = conn.execute('''
        SELECT COUNT(*) as count, COALESCE(SUM(final_amount), 0) as total
        FROM sales 
        WHERE DATE(created_at) >= ?
    ''', (week_start,)).fetchone()
    
    # أفضل المنتجات مبيعاً هذا الأسبوع
    top_products = conn.execute('''
        SELECT p.name, SUM(si.quantity) as total_qty, SUM(si.total_price) as total_sales
        FROM sale_items si
        JOIN products p ON si.product_id = p.id
        JOIN sales s ON si.sale_id = s.id
        WHERE DATE(s.created_at) >= ?
        GROUP BY p.id, p.name
        ORDER BY total_sales DESC
        LIMIT 5
    ''', (week_start,)).fetchall()
    
    conn.close()
    
    return render_template('bakery/dashboard.html', 
                         today_sales=today_sales,
                         week_sales=week_sales,
                         top_products=top_products)

@app.route('/products')
def products():
    """عرض قائمة المنتجات"""
    conn = get_db_connection()
    products = conn.execute('''
        SELECT * FROM products 
        WHERE active = 1 
        ORDER BY category, name
    ''').fetchall()
    conn.close()
    
    return render_template('bakery/products.html', products=products)

@app.route('/products/add', methods=['GET', 'POST'])
def add_product():
    """إضافة منتج جديد"""
    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        price = float(request.form['price'])
        unit = request.form['unit']
        description = request.form.get('description', '')
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO products (name, category, price, unit, description)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, category, price, unit, description))
        conn.commit()
        conn.close()
        
        flash('تم إضافة المنتج بنجاح', 'success')
        return redirect(url_for('products'))
    
    return render_template('bakery/add_product.html')

@app.route('/pos')
def pos():
    """نقطة البيع"""
    conn = get_db_connection()
    products = conn.execute('''
        SELECT * FROM products 
        WHERE active = 1 
        ORDER BY category, name
    ''').fetchall()
    conn.close()
    
    return render_template('bakery/pos.html', products=products)

@app.route('/api/create_sale', methods=['POST'])
def create_sale():
    """إنشاء عملية بيع جديدة"""
    try:
        data = request.get_json()
        
        customer_name = data.get('customer_name', '')
        customer_phone = data.get('customer_phone', '')
        items = data.get('items', [])
        discount_amount = float(data.get('discount', 0))
        
        if not items:
            return jsonify({'success': False, 'message': 'لا توجد منتجات في السلة'})
        
        conn = get_db_connection()
        
        # حساب المجموع
        total_amount = 0
        for item in items:
            total_amount += float(item['quantity']) * float(item['price'])
        
        # حساب الضريبة TVA 19%
        tax_rate = 0.19
        tax_amount = (total_amount - discount_amount) * tax_rate
        final_amount = total_amount - discount_amount + tax_amount
        
        # إنشاء رقم الفاتورة
        invoice_number = f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        # حفظ البيع
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO sales (customer_name, customer_phone, total_amount, 
                             tax_amount, discount_amount, final_amount, invoice_number)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (customer_name, customer_phone, total_amount, tax_amount, 
              discount_amount, final_amount, invoice_number))
        
        sale_id = cursor.lastrowid
        
        # حفظ تفاصيل البيع
        for item in items:
            quantity = float(item['quantity'])
            unit_price = float(item['price'])
            total_price = quantity * unit_price
            
            cursor.execute('''
                INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, total_price)
                VALUES (?, ?, ?, ?, ?)
            ''', (sale_id, int(item['product_id']), quantity, unit_price, total_price))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'message': 'تم حفظ البيع بنجاح',
            'sale_id': sale_id,
            'invoice_number': invoice_number
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

# إدارة المصاريف
@app.route('/expenses')
def expenses():
    """عرض قائمة المصاريف"""
    conn = get_db_connection()
    
    # الحصول على المصاريف مع إجمالي حسب الفترة
    today = datetime.now().strftime('%Y-%m-%d')
    month_start = datetime.now().replace(day=1).strftime('%Y-%m-%d')
    
    # مصاريف اليوم
    today_expenses = conn.execute('''
        SELECT COALESCE(SUM(amount), 0) as total
        FROM expenses 
        WHERE DATE(expense_date) = ?
    ''', (today,)).fetchone()
    
    # مصاريف الشهر
    month_expenses = conn.execute('''
        SELECT COALESCE(SUM(amount), 0) as total
        FROM expenses 
        WHERE DATE(expense_date) >= ?
    ''', (month_start,)).fetchone()
    
    # قائمة المصاريف الحديثة
    recent_expenses = conn.execute('''
        SELECT * FROM expenses 
        ORDER BY expense_date DESC, created_at DESC 
        LIMIT 20
    ''').fetchall()
    
    # إحصائيات حسب الفئة
    category_stats = conn.execute('''
        SELECT category, COALESCE(SUM(amount), 0) as total
        FROM expenses 
        WHERE DATE(expense_date) >= ?
        GROUP BY category
        ORDER BY total DESC
    ''', (month_start,)).fetchall()
    
    conn.close()
    
    return render_template('bakery/expenses.html', 
                         today_total=today_expenses['total'],
                         month_total=month_expenses['total'],
                         recent_expenses=recent_expenses,
                         category_stats=category_stats)

@app.route('/expenses/add', methods=['GET', 'POST'])
def add_expense():
    """إضافة مصروف جديد"""
    if request.method == 'POST':
        description = request.form['description']
        category = request.form['category']
        amount = float(request.form['amount'])
        expense_date = request.form['expense_date']
        payment_method = request.form.get('payment_method', 'cash')
        receipt_number = request.form.get('receipt_number', '')
        supplier = request.form.get('supplier', '')
        notes = request.form.get('notes', '')
        
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO expenses (description, category, amount, expense_date, 
                                payment_method, receipt_number, supplier, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (description, category, amount, expense_date, 
              payment_method, receipt_number, supplier, notes))
        conn.commit()
        conn.close()
        
        flash('تم إضافة المصروف بنجاح', 'success')
        return redirect(url_for('expenses'))
    
    return render_template('bakery/add_expense.html')

@app.route('/api/expenses/<int:expense_id>', methods=['DELETE'])
def delete_expense(expense_id):
    """حذف مصروف"""
    try:
        conn = get_db_connection()
        
        # التحقق من وجود المصروف
        expense = conn.execute('SELECT * FROM expenses WHERE id = ?', (expense_id,)).fetchone()
        if not expense:
            conn.close()
            return jsonify({'success': False, 'message': 'المصروف غير موجود'})
        
        # حذف المصروف
        conn.execute('DELETE FROM expenses WHERE id = ?', (expense_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'تم حذف المصروف بنجاح'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

@app.route('/reports')
def reports():
    """التقارير"""
    return render_template('bakery/reports.html')

@app.route('/api/daily_report')
def daily_report():
    """تقرير يومي"""
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    conn = get_db_connection()
    
    # مبيعات اليوم
    daily_sales = conn.execute('''
        SELECT COUNT(*) as transactions, 
               COALESCE(SUM(total_amount), 0) as gross_total,
               COALESCE(SUM(discount_amount), 0) as total_discount,
               COALESCE(SUM(tax_amount), 0) as total_tax,
               COALESCE(SUM(final_amount), 0) as net_total
        FROM sales 
        WHERE DATE(created_at) = ?
    ''', (date,)).fetchone()
    
    # تفاصيل المنتجات
    product_sales = conn.execute('''
        SELECT p.name, p.category, p.unit,
               SUM(si.quantity) as total_quantity,
               SUM(si.total_price) as total_sales
        FROM sale_items si
        JOIN products p ON si.product_id = p.id
        JOIN sales s ON si.sale_id = s.id
        WHERE DATE(s.created_at) = ?
        GROUP BY p.id, p.name, p.category, p.unit
        ORDER BY total_sales DESC
    ''', (date,)).fetchall()
    
    conn.close()
    
    return jsonify({
        'date': date,
        'summary': dict(daily_sales),
        'products': [dict(row) for row in product_sales]
    })

@app.route('/api/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    """حذف منتج"""
    try:
        conn = get_db_connection()
        
        # التحقق من وجود المنتج
        product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
        if not product:
            conn.close()
            return jsonify({'success': False, 'message': 'المنتج غير موجود'})
        
        # التحقق من عدم استخدام المنتج في مبيعات سابقة
        sales_count = conn.execute(
            'SELECT COUNT(*) as count FROM sale_items WHERE product_id = ?', 
            (product_id,)
        ).fetchone()
        
        if sales_count['count'] > 0:
            conn.close()
            return jsonify({
                'success': False, 
                'message': f'لا يمكن حذف المنتج لأنه مستخدم في {sales_count["count"]} عملية بيع'
            })
        
        # حذف المنتج
        conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'تم حذف المنتج بنجاح'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

@app.route('/api/sales_report')
def sales_report():
    """تقرير المبيعات لفترة محددة"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': 'يجب تحديد تاريخ البداية والنهاية'})
    
    try:
        conn = get_db_connection()
        
        # ملخص المبيعات
        summary = conn.execute('''
            SELECT 
                COUNT(*) as total_transactions,
                COALESCE(SUM(total_amount), 0) as total_sales,
                COALESCE(SUM(discount_amount), 0) as total_discount,
                COALESCE(SUM(tax_amount), 0) as total_tax,
                COALESCE(SUM(final_amount), 0) as net_amount,
                COALESCE(AVG(final_amount), 0) as average_transaction
            FROM sales 
            WHERE DATE(created_at) BETWEEN ? AND ?
        ''', (start_date, end_date)).fetchone()
        
        # المبيعات اليومية
        daily_sales = conn.execute('''
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as transactions,
                COALESCE(SUM(final_amount), 0) as amount
            FROM sales 
            WHERE DATE(created_at) BETWEEN ? AND ?
            GROUP BY DATE(created_at)
            ORDER BY date
        ''', (start_date, end_date)).fetchall()
        
        # أفضل المنتجات
        top_products = conn.execute('''
            SELECT 
                p.name, p.category,
                SUM(si.quantity) as total_quantity,
                SUM(si.total_price) as total_amount,
                COUNT(DISTINCT si.sale_id) as times_sold
            FROM sale_items si
            JOIN products p ON si.product_id = p.id
            JOIN sales s ON si.sale_id = s.id
            WHERE DATE(s.created_at) BETWEEN ? AND ?
            GROUP BY p.id, p.name, p.category
            ORDER BY total_amount DESC
            LIMIT 10
        ''', (start_date, end_date)).fetchall()
        
        # حساب النسب المئوية للمنتجات
        total_sales = float(summary['total_sales']) if summary['total_sales'] else 0
        products_with_percentage = []
        
        for product in top_products:
            percentage = (float(product['total_amount']) / total_sales * 100) if total_sales > 0 else 0
            products_with_percentage.append({
                'name': product['name'],
                'category': product['category'],
                'quantity': float(product['total_quantity']),
                'amount': float(product['total_amount']),
                'times_sold': product['times_sold'],
                'percentage': percentage
            })
        
        conn.close()
        
        return jsonify({
            'success': True,
            'summary': {
                'total_transactions': summary['total_transactions'],
                'total_sales': float(summary['total_sales']),
                'total_discount': float(summary['total_discount']),
                'total_tax': float(summary['total_tax']),
                'net_amount': float(summary['net_amount']),
                'average_transaction': float(summary['average_transaction'])
            },
            'daily_sales': [
                {
                    'date': day['date'],
                    'transactions': day['transactions'],
                    'amount': float(day['amount'])
                }
                for day in daily_sales
            ],
            'products': products_with_percentage
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

# تقارير المصاريف المتقدمة
@app.route('/api/expenses_report')
def expenses_report():
    """تقرير المصاريف لفترة محددة"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': 'يجب تحديد تاريخ البداية والنهاية'})
    
    try:
        conn = get_db_connection()
        
        # ملخص المصاريف
        summary = conn.execute('''
            SELECT 
                COUNT(*) as total_entries,
                COALESCE(SUM(amount), 0) as total_expenses,
                COALESCE(AVG(amount), 0) as average_expense
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
        ''', (start_date, end_date)).fetchone()
        
        # المصاريف حسب الفئة
        category_expenses = conn.execute('''
            SELECT 
                category,
                COUNT(*) as count,
                COALESCE(SUM(amount), 0) as total
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
            GROUP BY category
            ORDER BY total DESC
        ''', (start_date, end_date)).fetchall()
        
        # المصاريف اليومية
        daily_expenses = conn.execute('''
            SELECT 
                DATE(expense_date) as date,
                COUNT(*) as entries,
                COALESCE(SUM(amount), 0) as amount
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
            GROUP BY DATE(expense_date)
            ORDER BY date
        ''', (start_date, end_date)).fetchall()
        
        # أكبر المصاريف
        top_expenses = conn.execute('''
            SELECT description, category, amount, expense_date, supplier
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
            ORDER BY amount DESC
            LIMIT 10
        ''', (start_date, end_date)).fetchall()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'summary': {
                'total_entries': summary['total_entries'],
                'total_expenses': float(summary['total_expenses']),
                'average_expense': float(summary['average_expense'])
            },
            'categories': [
                {
                    'category': cat['category'],
                    'count': cat['count'],
                    'amount': float(cat['total'])
                }
                for cat in category_expenses
            ],
            'daily_expenses': [
                {
                    'date': day['date'],
                    'entries': day['entries'],
                    'amount': float(day['amount'])
                }
                for day in daily_expenses
            ],
            'top_expenses': [dict(exp) for exp in top_expenses]
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

@app.route('/api/profit_loss_report')
def profit_loss_report():
    """تقرير الربح والخسارة"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': 'يجب تحديد تاريخ البداية والنهاية'})
    
    try:
        conn = get_db_connection()
        
        # إجمالي المبيعات (الإيرادات)
        sales_summary = conn.execute('''
            SELECT 
                COALESCE(SUM(final_amount), 0) as total_revenue,
                COALESCE(SUM(discount_amount), 0) as total_discounts,
                COALESCE(SUM(tax_amount), 0) as total_tax_collected
            FROM sales 
            WHERE DATE(created_at) BETWEEN ? AND ?
        ''', (start_date, end_date)).fetchone()
        
        # إجمالي المصاريف
        expenses_summary = conn.execute('''
            SELECT 
                COALESCE(SUM(amount), 0) as total_expenses
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
        ''', (start_date, end_date)).fetchone()
        
        # المصاريف حسب الفئة
        expenses_by_category = conn.execute('''
            SELECT 
                category,
                COALESCE(SUM(amount), 0) as amount
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
            GROUP BY category
            ORDER BY amount DESC
        ''', (start_date, end_date)).fetchall()
        
        # حساب الربح/الخسارة
        total_revenue = float(sales_summary['total_revenue'])
        total_expenses = float(expenses_summary['total_expenses'])
        gross_profit = total_revenue - total_expenses
        profit_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
        
        # تحليل يومي للربح/الخسارة
        daily_analysis = conn.execute('''
            SELECT 
                date,
                COALESCE(revenue, 0) as revenue,
                COALESCE(expenses, 0) as expenses,
                (COALESCE(revenue, 0) - COALESCE(expenses, 0)) as profit
            FROM (
                SELECT DATE(created_at) as date, SUM(final_amount) as revenue
                FROM sales 
                WHERE DATE(created_at) BETWEEN ? AND ?
                GROUP BY DATE(created_at)
            ) s
            LEFT JOIN (
                SELECT DATE(expense_date) as date, SUM(amount) as expenses
                FROM expenses 
                WHERE DATE(expense_date) BETWEEN ? AND ?
                GROUP BY DATE(expense_date)
            ) e ON s.date = e.date
            
            UNION ALL
            
            SELECT 
                date,
                COALESCE(revenue, 0) as revenue,
                COALESCE(expenses, 0) as expenses,
                (COALESCE(revenue, 0) - COALESCE(expenses, 0)) as profit
            FROM (
                SELECT DATE(expense_date) as date, SUM(amount) as expenses
                FROM expenses 
                WHERE DATE(expense_date) BETWEEN ? AND ?
                GROUP BY DATE(expense_date)
            ) e
            LEFT JOIN (
                SELECT DATE(created_at) as date, SUM(final_amount) as revenue
                FROM sales 
                WHERE DATE(created_at) BETWEEN ? AND ?
                GROUP BY DATE(created_at)
            ) s ON e.date = s.date
            WHERE s.date IS NULL
            
            ORDER BY date
        ''', (start_date, end_date, start_date, end_date, start_date, end_date, start_date, end_date)).fetchall()
        
        conn.close()
        
        return jsonify({
            'success': True,
            'period': {'start_date': start_date, 'end_date': end_date},
            'revenue': {
                'total_revenue': total_revenue,
                'total_discounts': float(sales_summary['total_discounts']),
                'total_tax_collected': float(sales_summary['total_tax_collected'])
            },
            'expenses': {
                'total_expenses': total_expenses,
                'by_category': [
                    {'category': exp['category'], 'amount': float(exp['amount'])}
                    for exp in expenses_by_category
                ]
            },
            'profit': {
                'gross_profit': gross_profit,
                'profit_margin': profit_margin,
                'status': 'ربح' if gross_profit >= 0 else 'خسارة'
            },
            'daily_analysis': [
                {
                    'date': day['date'],
                    'revenue': float(day['revenue']) if day['revenue'] else 0,
                    'expenses': float(day['expenses']) if day['expenses'] else 0,
                    'profit': float(day['profit']) if day['profit'] else 0
                }
                for day in daily_analysis
            ]
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

# إنشاء تقارير PDF
@app.route('/api/generate_sales_report_pdf')
def generate_sales_report_pdf():
    """إنشاء تقرير المبيعات PDF"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': 'يجب تحديد تاريخ البداية والنهاية'})
    
    try:
        from bakery_pdf_generator import BakeryReportGenerator
        
        generator = BakeryReportGenerator(DATABASE)
        pdf_path = generator.generate_sales_report(start_date, end_date)
        
        # إرسال الملف للتحميل
        from flask import send_file
        return send_file(pdf_path, as_attachment=True, download_name=f'sales_report_{start_date}_to_{end_date}.pdf')
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ في إنشاء التقرير: {str(e)}'})

@app.route('/api/generate_expenses_report_pdf')
def generate_expenses_report_pdf():
    """إنشاء تقرير المصاريف PDF"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': 'يجب تحديد تاريخ البداية والنهاية'})
    
    try:
        from bakery_pdf_generator import BakeryReportGenerator
        
        generator = BakeryReportGenerator(DATABASE)
        pdf_path = generator.generate_expenses_report(start_date, end_date)
        
        from flask import send_file
        return send_file(pdf_path, as_attachment=True, download_name=f'expenses_report_{start_date}_to_{end_date}.pdf')
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ في إنشاء التقرير: {str(e)}'})

@app.route('/api/generate_profit_loss_report_pdf')
def generate_profit_loss_report_pdf():
    """إنشاء تقرير الربح والخسارة PDF"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        return jsonify({'success': False, 'message': 'يجب تحديد تاريخ البداية والنهاية'})
    
    try:
        from bakery_pdf_generator import BakeryReportGenerator
        
        generator = BakeryReportGenerator(DATABASE)
        pdf_path = generator.generate_profit_loss_report(start_date, end_date)
        
        from flask import send_file
        return send_file(pdf_path, as_attachment=True, download_name=f'profit_loss_report_{start_date}_to_{end_date}.pdf')
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ في إنشاء التقرير: {str(e)}'})

# تقارير سريعة (يومية، أسبوعية، شهرية)
@app.route('/api/generate_daily_report_pdf')
def generate_daily_report_pdf():
    """إنشاء تقرير يومي PDF"""
    date = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))
    
    try:
        from bakery_pdf_generator import generate_daily_report_pdf
        
        pdf_path = generate_daily_report_pdf(date)
        
        from flask import send_file
        return send_file(pdf_path, as_attachment=True, download_name=f'daily_report_{date}.pdf')
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ في إنشاء التقرير اليومي: {str(e)}'})

@app.route('/api/generate_weekly_report_pdf')
def generate_weekly_report_pdf():
    """إنشاء تقرير أسبوعي PDF"""
    try:
        # حساب الأسبوع الحالي
        today = datetime.now()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        
        start_date = start_of_week.strftime('%Y-%m-%d')
        end_date = end_of_week.strftime('%Y-%m-%d')
        
        from bakery_pdf_generator import generate_weekly_report_pdf
        
        pdf_path = generate_weekly_report_pdf(start_date, end_date)
        
        from flask import send_file
        return send_file(pdf_path, as_attachment=True, download_name=f'weekly_report_{start_date}_to_{end_date}.pdf')
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ في إنشاء التقرير الأسبوعي: {str(e)}'})

@app.route('/api/generate_monthly_report_pdf')
def generate_monthly_report_pdf():
    """إنشاء تقرير شهري PDF"""
    try:
        # حساب الشهر الحالي
        today = datetime.now()
        start_of_month = today.replace(day=1)
        if today.month == 12:
            end_of_month = today.replace(year=today.year+1, month=1, day=1) - timedelta(days=1)
        else:
            end_of_month = today.replace(month=today.month+1, day=1) - timedelta(days=1)
        
        start_date = start_of_month.strftime('%Y-%m-%d')
        end_date = end_of_month.strftime('%Y-%m-%d')
        
        from bakery_pdf_generator import generate_monthly_report_pdf
        
        pdf_path = generate_monthly_report_pdf(start_date, end_date)
        
        from flask import send_file
        return send_file(pdf_path, as_attachment=True, download_name=f'monthly_report_{start_date}_to_{end_date}.pdf')
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ في إنشاء التقرير الشهري: {str(e)}'})

@app.route('/invoice/<invoice_number>')
def view_invoice(invoice_number):
    """عرض الفاتورة"""
    try:
        from bakery_pdf_generator import generate_invoice_pdf
        
        # إنشاء PDF الفاتورة
        pdf_path = generate_invoice_pdf(invoice_number)
        
        # إرسال الملف للعرض
        from flask import send_file
        return send_file(pdf_path, as_attachment=False, mimetype='application/pdf')
        
    except Exception as e:
        flash(f'خطأ في إنشاء الفاتورة: {str(e)}', 'error')
        return redirect(url_for('pos'))

@app.route('/api/product/<int:product_id>')
def get_product(product_id):
    """الحصول على بيانات منتج محدد"""
    try:
        conn = get_db_connection()
        product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
        conn.close()
        
        if product:
            return jsonify({
                'success': True,
                'product': dict(product)
            })
        else:
            return jsonify({'success': False, 'message': 'المنتج غير موجود'})
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'خطأ: {str(e)}'})

@app.route('/products/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    """تعديل منتج"""
    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        price = float(request.form['price'])
        unit = request.form['unit']
        description = request.form.get('description', '')
        
        try:
            conn = get_db_connection()
            conn.execute('''
                UPDATE products 
                SET name = ?, category = ?, price = ?, unit = ?, description = ?
                WHERE id = ?
            ''', (name, category, price, unit, description, product_id))
            conn.commit()
            conn.close()
            
            flash('تم تحديث المنتج بنجاح', 'success')
            return redirect(url_for('products'))
            
        except Exception as e:
            flash(f'خطأ في تحديث المنتج: {str(e)}', 'error')
    
    # عرض نموذج التعديل
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if not product:
        flash('المنتج غير موجود', 'error')
        return redirect(url_for('products'))
    
    return render_template('bakery/edit_product.html', product=product)

if __name__ == '__main__':
    init_db()
    insert_sample_data()
    app.run(debug=True, port=5000)