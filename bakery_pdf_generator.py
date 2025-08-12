from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from datetime import datetime
import sqlite3
import os

class BakeryInvoiceGenerator:
    def __init__(self, database_path='instance/bakery.db'):
        self.database_path = database_path
        self.setup_fonts()
        
    def setup_fonts(self):
        """إعداد الخطوط العربية"""
        try:
            # يمكن إضافة خط عربي هنا إذا كان متوفراً
            # pdfmetrics.registerFont(TTFont('Arabic', 'fonts/NotoSansArabic-Regular.ttf'))
            pass
        except:
            pass
    
    def get_sale_data(self, invoice_number):
        """الحصول على بيانات البيع من قاعدة البيانات"""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        
        # بيانات البيع الأساسية
        sale = conn.execute('''
            SELECT * FROM sales WHERE invoice_number = ?
        ''', (invoice_number,)).fetchone()
        
        if not sale:
            conn.close()
            return None
        
        # تفاصيل المنتجات
        items = conn.execute('''
            SELECT si.*, p.name, p.unit, p.category
            FROM sale_items si
            JOIN products p ON si.product_id = p.id
            WHERE si.sale_id = ?
            ORDER BY si.id
        ''', (sale['id'],)).fetchall()
        
        conn.close()
        
        return {
            'sale': dict(sale),
            'items': [dict(item) for item in items]
        }
    
    def generate_invoice(self, invoice_number, output_path=None):
        """إنشاء فاتورة ضريبية"""
        data = self.get_sale_data(invoice_number)
        if not data:
            raise ValueError(f"لم يتم العثور على الفاتورة: {invoice_number}")
        
        if output_path is None:
            output_path = f"invoices/{invoice_number}.pdf"
        
        # إنشاء مجلد الفواتير إذا لم يكن موجوداً
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else 'invoices', exist_ok=True)
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        # بناء محتوى الفاتورة
        story = []
        story.extend(self._build_header(data))
        story.extend(self._build_customer_info(data))
        story.extend(self._build_items_table(data))
        story.extend(self._build_totals(data))
        story.extend(self._build_footer(data))
        
        # إنشاء PDF
        doc.build(story)
        return output_path
    
    def _build_header(self, data):
        """بناء رأس الفاتورة"""
        elements = []
        
        # معلومات المخبزة
        bakery_info = [
            ["مخبزة الأصالة", "", "BAKERY AL-ASALA"],
            ["العنوان: شارع الاستقلال، الجزائر العاصمة", "", "Address: Independence Street, Algiers"],
            ["الهاتف: 023 45 67 89", "", "Phone: 023 45 67 89"],
            ["الرقم الضريبي: 099912345678901", "", "Tax ID: 099912345678901"],
            ["", "", ""],
            ["فاتورة ضريبية", "", "TAX INVOICE"],
            [f"رقم الفاتورة: {data['sale']['invoice_number']}", "", f"Invoice No: {data['sale']['invoice_number']}"],
            [f"التاريخ: {self._format_date(data['sale']['created_at'])}", "", f"Date: {self._format_date_en(data['sale']['created_at'])}"]
        ]
        
        header_table = Table(bakery_info, colWidths=[7*cm, 3*cm, 7*cm])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (2,2), (2,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,5), (-1,5), 14),
            ('FONTSIZE', (2,5), (-1,5), 12),
            ('TEXTCOLOR', (0,5), (-1,7), colors.darkblue),
            ('LINEBELOW', (0,4), (-1,4), 1, colors.black),
            ('LINEBELOW', (0,7), (-1,7), 1, colors.black),
        ]))
        
        elements.append(header_table)
        elements.append(Spacer(1, 1*cm))
        
        return elements
    
    def _build_customer_info(self, data):
        """بناء معلومات العميل"""
        elements = []
        sale = data['sale']
        
        customer_info = [
            ["بيانات العميل", "Customer Information"],
            [f"الاسم: {sale['customer_name'] or 'عميل'}", f"Name: {sale['customer_name'] or 'Customer'}"],
            [f"الهاتف: {sale['customer_phone'] or 'غير محدد'}", f"Phone: {sale['customer_phone'] or 'Not specified'}"],
            [f"طريقة الدفع: {self._get_payment_method(sale['payment_method'])}", f"Payment: {sale['payment_method'].upper()}"]
        ]
        
        customer_table = Table(customer_info, colWidths=[8.5*cm, 8.5*cm])
        customer_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkblue),
            ('LINEBELOW', (0,0), (-1,0), 1, colors.black),
            ('BOX', (0,0), (-1,-1), 1, colors.black),
            ('GRID', (0,1), (-1,-1), 0.5, colors.grey)
        ]))
        
        elements.append(customer_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_items_table(self, data):
        """بناء جدول المنتجات"""
        elements = []
        
        # رأس الجدول
        headers = [
            "م", "اسم المنتج", "الفئة", "الوحدة", "الكمية", "السعر الوحدة", "المجموع"
        ]
        
        table_data = [headers]
        
        # إضافة المنتجات
        for i, item in enumerate(data['items'], 1):
            row = [
                str(i),
                item['name'],
                item['category'],
                item['unit'],
                f"{item['quantity']:.1f}",
                f"{item['unit_price']:.2f} دج",
                f"{item['total_price']:.2f} دج"
            ]
            table_data.append(row)
        
        # إنشاء الجدول
        items_table = Table(table_data, colWidths=[1*cm, 4*cm, 2*cm, 1.5*cm, 1.5*cm, 2.5*cm, 2.5*cm])
        items_table.setStyle(TableStyle([
            # رأس الجدول
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            
            # حدود الجدول
            ('BOX', (0,0), (-1,-1), 1, colors.black),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            
            # محاذاة الأرقام
            ('ALIGN', (4,1), (-1,-1), 'RIGHT'),
            ('ALIGN', (0,1), (0,-1), 'CENTER'),
        ]))
        
        elements.append(items_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_totals(self, data):
        """بناء قسم المجاميع والضرائب"""
        elements = []
        sale = data['sale']
        
        totals_data = [
            ["", "المجموع الفرعي:", f"{sale['total_amount']:.2f} دج"],
            ["", "الخصم:", f"{sale['discount_amount']:.2f} دج"],
            ["", "المجموع بعد الخصم:", f"{sale['total_amount'] - sale['discount_amount']:.2f} دج"],
            ["", "الضريبة على القيمة المضافة (19%):", f"{sale['tax_amount']:.2f} دج"],
            ["", "الإجمالي النهائي:", f"{sale['final_amount']:.2f} دج"]
        ]
        
        totals_table = Table(totals_data, colWidths=[7*cm, 5*cm, 5*cm])
        totals_table.setStyle(TableStyle([
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('ALIGN', (2,0), (2,-1), 'RIGHT'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (1,-1), (-1,-1), 12),
            ('TEXTCOLOR', (1,-1), (-1,-1), colors.darkblue),
            
            # خط تحت الإجمالي النهائي
            ('LINEABOVE', (1,-1), (-1,-1), 2, colors.darkblue),
            ('LINEBELOW', (1,-1), (-1,-1), 2, colors.darkblue),
            
            # حدود للأقسام المهمة
            ('BOX', (1,-2), (-1,-1), 1, colors.darkblue),
            ('BACKGROUND', (1,-1), (-1,-1), colors.lightblue),
        ]))
        
        elements.append(totals_table)
        elements.append(Spacer(1, 1*cm))
        
        return elements
    
    def _build_footer(self, data):
        """بناء تذييل الفاتورة"""
        elements = []
        
        # ملاحظات قانونية
        legal_notes = [
            ["ملاحظات مهمة:", "Important Notes:"],
            ["• يجب حفظ هذه الفاتورة لمدة 10 سنوات حسب القانون الجزائري", "• Keep this invoice for 10 years as per Algerian law"],
            ["• الضريبة على القيمة المضافة 19% مضمنة في السعر", "• VAT 19% is included in the price"],
            ["• لا يمكن إرجاع المنتجات المباعة إلا في حالات خاصة", "• Products sold cannot be returned except in special cases"],
            ["", ""],
            [f"طُبعت في: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", f"Printed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"],
            ["شكراً لاختياركم مخبزة الأصالة", "Thank you for choosing Bakery Al-Asala"]
        ]
        
        footer_table = Table(legal_notes, colWidths=[8.5*cm, 8.5*cm])
        footer_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'LEFT'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('FONTSIZE', (0,-1), (-1,-1), 10),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkblue),
            ('TEXTCOLOR', (0,-1), (-1,-1), colors.darkgreen),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        
        elements.append(footer_table)
        
        return elements
    
    def _format_date(self, date_str):
        """تنسيق التاريخ بالعربية"""
        if not date_str:
            return ""
        
        try:
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime('%Y/%m/%d %H:%M')
        except:
            return date_str
    
    def _format_date_en(self, date_str):
        """تنسيق التاريخ بالإنجليزية"""
        if not date_str:
            return ""
        
        try:
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime('%d/%m/%Y %H:%M')
        except:
            return date_str
    
    def _get_payment_method(self, method):
        """تحويل طريقة الدفع للعربية"""
        methods = {
            'cash': 'نقدي',
            'card': 'بطاقة',
            'check': 'شيك',
            'transfer': 'تحويل'
        }
        return methods.get(method, method)

# وظائف مساعدة
def generate_invoice_pdf(invoice_number, output_path=None):
    """إنشاء PDF للفاتورة"""
    generator = BakeryInvoiceGenerator()
    return generator.generate_invoice(invoice_number, output_path)

class BakeryReportGenerator:
    """مولد التقارير للمخبزة"""
    
    def __init__(self, database_path='instance/bakery.db'):
        self.database_path = database_path
    
    def generate_sales_report(self, start_date, end_date, output_path=None):
        """إنشاء تقرير المبيعات"""
        if output_path is None:
            output_path = f"reports/sales_report_{start_date}_to_{end_date}.pdf"
        
        # إنشاء مجلد التقارير
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else 'reports', exist_ok=True)
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        
        # جلب البيانات من قاعدة البيانات
        data = self._get_sales_report_data(start_date, end_date)
        
        # بناء التقرير
        story.extend(self._build_report_header("تقرير المبيعات", start_date, end_date))
        story.extend(self._build_sales_summary(data))
        story.extend(self._build_top_products_table(data))
        story.append(Spacer(1, 1*cm))
        story.extend(self._build_report_footer())
        
        doc.build(story)
        return output_path
    
    def generate_expenses_report(self, start_date, end_date, output_path=None):
        """إنشاء تقرير المصاريف"""
        if output_path is None:
            output_path = f"reports/expenses_report_{start_date}_to_{end_date}.pdf"
        
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else 'reports', exist_ok=True)
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        
        # جلب البيانات
        data = self._get_expenses_report_data(start_date, end_date)
        
        # بناء التقرير
        story.extend(self._build_report_header("تقرير المصاريف", start_date, end_date))
        story.extend(self._build_expenses_summary(data))
        story.extend(self._build_expenses_by_category(data))
        story.extend(self._build_top_expenses_table(data))
        story.append(Spacer(1, 1*cm))
        story.extend(self._build_report_footer())
        
        doc.build(story)
        return output_path
    
    def generate_profit_loss_report(self, start_date, end_date, output_path=None):
        """إنشاء تقرير الربح والخسارة"""
        if output_path is None:
            output_path = f"reports/profit_loss_report_{start_date}_to_{end_date}.pdf"
        
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else 'reports', exist_ok=True)
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        story = []
        
        # جلب البيانات
        sales_data = self._get_sales_report_data(start_date, end_date)
        expenses_data = self._get_expenses_report_data(start_date, end_date)
        profit_data = self._calculate_profit_loss(sales_data, expenses_data)
        
        # بناء التقرير
        story.extend(self._build_report_header("تقرير الربح والخسارة", start_date, end_date))
        story.extend(self._build_profit_loss_summary(profit_data))
        story.extend(self._build_revenue_breakdown(sales_data))
        story.extend(self._build_expenses_breakdown(expenses_data))
        story.append(Spacer(1, 1*cm))
        story.extend(self._build_report_footer())
        
        doc.build(story)
        return output_path
    
    def _get_sales_report_data(self, start_date, end_date):
        """جلب بيانات المبيعات"""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        
        # ملخص المبيعات
        summary = conn.execute('''
            SELECT 
                COUNT(*) as total_transactions,
                COALESCE(SUM(total_amount), 0) as total_sales,
                COALESCE(SUM(discount_amount), 0) as total_discount,
                COALESCE(SUM(tax_amount), 0) as total_tax,
                COALESCE(SUM(final_amount), 0) as net_amount
            FROM sales 
            WHERE DATE(created_at) BETWEEN ? AND ?
        ''', (start_date, end_date)).fetchone()
        
        # أفضل المنتجات
        top_products = conn.execute('''
            SELECT 
                p.name, p.category,
                SUM(si.quantity) as total_quantity,
                SUM(si.total_price) as total_amount
            FROM sale_items si
            JOIN products p ON si.product_id = p.id
            JOIN sales s ON si.sale_id = s.id
            WHERE DATE(s.created_at) BETWEEN ? AND ?
            GROUP BY p.id, p.name, p.category
            ORDER BY total_amount DESC
            LIMIT 10
        ''', (start_date, end_date)).fetchall()
        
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
        
        conn.close()
        
        return {
            'summary': dict(summary),
            'top_products': [dict(p) for p in top_products],
            'daily_sales': [dict(d) for d in daily_sales]
        }
    
    def _get_expenses_report_data(self, start_date, end_date):
        """جلب بيانات المصاريف"""
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        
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
        by_category = conn.execute('''
            SELECT 
                category,
                COUNT(*) as count,
                COALESCE(SUM(amount), 0) as total
            FROM expenses 
            WHERE DATE(expense_date) BETWEEN ? AND ?
            GROUP BY category
            ORDER BY total DESC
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
        
        return {
            'summary': dict(summary),
            'by_category': [dict(c) for c in by_category],
            'top_expenses': [dict(e) for e in top_expenses]
        }
    
    def _calculate_profit_loss(self, sales_data, expenses_data):
        """حساب الربح والخسارة"""
        total_revenue = sales_data['summary']['net_amount']
        total_expenses = expenses_data['summary']['total_expenses']
        gross_profit = total_revenue - total_expenses
        profit_margin = (gross_profit / total_revenue * 100) if total_revenue > 0 else 0
        
        return {
            'total_revenue': total_revenue,
            'total_expenses': total_expenses,
            'gross_profit': gross_profit,
            'profit_margin': profit_margin,
            'status': 'ربح' if gross_profit >= 0 else 'خسارة'
        }
    
    def _build_report_header(self, title, start_date, end_date):
        """بناء رأس التقرير"""
        elements = []
        
        # معلومات المخبزة والتقرير
        header_info = [
            ["مخبزة الأصالة", "", "BAKERY AL-ASALA"],
            ["تقرير شامل ومفصل", "", "Comprehensive Report"],
            ["", "", ""],
            [title, "", title.upper()],
            [f"من {start_date} إلى {end_date}", "", f"From {start_date} to {end_date}"],
            [f"تاريخ الإنشاء: {datetime.now().strftime('%Y-%m-%d %H:%M')}", "", f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"]
        ]
        
        header_table = Table(header_info, colWidths=[7*cm, 3*cm, 7*cm])
        header_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (2,2), (2,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,3), (-1,3), 16),
            ('TEXTCOLOR', (0,3), (-1,5), colors.darkblue),
            ('LINEBELOW', (0,2), (-1,2), 1, colors.black),
            ('LINEBELOW', (0,5), (-1,5), 2, colors.darkblue),
        ]))
        
        elements.append(header_table)
        elements.append(Spacer(1, 1*cm))
        
        return elements
    
    def _build_sales_summary(self, data):
        """بناء ملخص المبيعات"""
        elements = []
        summary = data['summary']
        
        summary_data = [
            ["ملخص المبيعات", "Sales Summary"],
            [f"عدد المعاملات: {summary['total_transactions']}", f"Transactions: {summary['total_transactions']}"],
            [f"إجمالي المبيعات: {summary['total_sales']:.2f} دج", f"Gross Sales: {summary['total_sales']:.2f} DA"],
            [f"إجمالي الخصومات: {summary['total_discount']:.2f} دج", f"Total Discounts: {summary['total_discount']:.2f} DA"],
            [f"إجمالي الضرائب: {summary['total_tax']:.2f} دج", f"Total Tax: {summary['total_tax']:.2f} DA"],
            [f"صافي المبيعات: {summary['net_amount']:.2f} دج", f"Net Sales: {summary['net_amount']:.2f} DA"]
        ]
        
        summary_table = Table(summary_data, colWidths=[8.5*cm, 8.5*cm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightblue),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkblue),
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'LEFT'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('GRID', (0,0), (-1,-1), 1, colors.black),
            ('BACKGROUND', (0,-1), (-1,-1), colors.lightgreen),
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_top_products_table(self, data):
        """بناء جدول أفضل المنتجات"""
        elements = []
        
        # عنوان الجدول
        title = Paragraph("أفضل المنتجات مبيعاً", getSampleStyleSheet()['Title'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*cm))
        
        # بناء الجدول
        headers = ["الترتيب", "اسم المنتج", "الفئة", "الكمية المباعة", "المبلغ الإجمالي"]
        table_data = [headers]
        
        for i, product in enumerate(data['top_products'], 1):
            row = [
                str(i),
                product['name'],
                product['category'],
                f"{product['total_quantity']:.1f}",
                f"{product['total_amount']:.2f} دج"
            ]
            table_data.append(row)
        
        products_table = Table(table_data, colWidths=[1.5*cm, 5*cm, 2.5*cm, 3*cm, 5*cm])
        products_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('ALIGN', (4,1), (4,-1), 'RIGHT'),
        ]))
        
        elements.append(products_table)
        elements.append(Spacer(1, 1*cm))
        
        return elements
    
    def _build_expenses_summary(self, data):
        """بناء ملخص المصاريف"""
        elements = []
        summary = data['summary']
        
        summary_data = [
            ["ملخص المصاريف", "Expenses Summary"],
            [f"عدد المصاريف: {summary['total_entries']}", f"Total Entries: {summary['total_entries']}"],
            [f"إجمالي المصاريف: {summary['total_expenses']:.2f} دج", f"Total Expenses: {summary['total_expenses']:.2f} DA"],
            [f"متوسط المصروف: {summary['average_expense']:.2f} دج", f"Average Expense: {summary['average_expense']:.2f} DA"]
        ]
        
        summary_table = Table(summary_data, colWidths=[8.5*cm, 8.5*cm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightcoral),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkred),
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'LEFT'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('GRID', (0,0), (-1,-1), 1, colors.black),
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_expenses_by_category(self, data):
        """بناء المصاريف حسب الفئة"""
        elements = []
        
        title = Paragraph("المصاريف حسب الفئة", getSampleStyleSheet()['Title'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*cm))
        
        headers = ["الفئة", "عدد المصاريف", "إجمالي المبلغ", "النسبة المئوية"]
        table_data = [headers]
        
        total_expenses = sum(cat['total'] for cat in data['by_category'])
        
        for category in data['by_category']:
            percentage = (category['total'] / total_expenses * 100) if total_expenses > 0 else 0
            row = [
                category['category'],
                str(category['count']),
                f"{category['total']:.2f} دج",
                f"{percentage:.1f}%"
            ]
            table_data.append(row)
        
        category_table = Table(table_data, colWidths=[4*cm, 3*cm, 4*cm, 3*cm])
        category_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('ALIGN', (0,1), (0,-1), 'RIGHT'),
            ('ALIGN', (2,1), (2,-1), 'RIGHT'),
        ]))
        
        elements.append(category_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_top_expenses_table(self, data):
        """بناء جدول أكبر المصاريف"""
        elements = []
        
        title = Paragraph("أكبر المصاريف", getSampleStyleSheet()['Title'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*cm))
        
        headers = ["الوصف", "الفئة", "المبلغ", "التاريخ", "المورد"]
        table_data = [headers]
        
        for expense in data['top_expenses']:
            row = [
                expense['description'][:30] + "..." if len(expense['description']) > 30 else expense['description'],
                expense['category'],
                f"{expense['amount']:.2f} دج",
                expense['expense_date'],
                expense['supplier'] or "غير محدد"
            ]
            table_data.append(row)
        
        expenses_table = Table(table_data, colWidths=[4*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm])
        expenses_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('ALIGN', (2,1), (2,-1), 'RIGHT'),
        ]))
        
        elements.append(expenses_table)
        elements.append(Spacer(1, 1*cm))
        
        return elements
    
    def _build_profit_loss_summary(self, data):
        """بناء ملخص الربح والخسارة"""
        elements = []
        
        status_color = colors.darkgreen if data['gross_profit'] >= 0 else colors.darkred
        
        summary_data = [
            ["تقرير الربح والخسارة", "Profit & Loss Report"],
            [f"إجمالي الإيرادات: {data['total_revenue']:.2f} دج", f"Total Revenue: {data['total_revenue']:.2f} DA"],
            [f"إجمالي المصاريف: {data['total_expenses']:.2f} دج", f"Total Expenses: {data['total_expenses']:.2f} DA"],
            [f"صافي الربح/الخسارة: {data['gross_profit']:.2f} دج", f"Net Profit/Loss: {data['gross_profit']:.2f} DA"],
            [f"هامش الربح: {data['profit_margin']:.1f}%", f"Profit Margin: {data['profit_margin']:.1f}%"],
            [f"الحالة: {data['status']}", f"Status: {'Profit' if data['gross_profit'] >= 0 else 'Loss'}"]
        ]
        
        summary_table = Table(summary_data, colWidths=[8.5*cm, 8.5*cm])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkblue),
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'LEFT'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('GRID', (0,0), (-1,-1), 1, colors.black),
            ('BACKGROUND', (0,-2), (-1,-1), colors.lightyellow),
            ('TEXTCOLOR', (0,-1), (-1,-1), status_color),
            ('FONTSIZE', (0,-1), (-1,-1), 12),
        ]))
        
        elements.append(summary_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_revenue_breakdown(self, sales_data):
        """بناء تفصيل الإيرادات"""
        elements = []
        summary = sales_data['summary']
        
        title = Paragraph("تفصيل الإيرادات", getSampleStyleSheet()['Title'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*cm))
        
        revenue_data = [
            ["البيان", "المبلغ (دج)"],
            ["إجمالي المبيعات (قبل الخصم)", f"{summary['total_sales']:.2f}"],
            ["الخصومات الممنوحة", f"({summary['total_discount']:.2f})"],
            ["المبيعات بعد الخصم", f"{summary['total_sales'] - summary['total_discount']:.2f}"],
            ["الضرائب المحصلة", f"{summary['total_tax']:.2f}"],
            ["صافي الإيرادات", f"{summary['net_amount']:.2f}"]
        ]
        
        revenue_table = Table(revenue_data, colWidths=[10*cm, 4*cm])
        revenue_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightblue),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkblue),
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('GRID', (0,0), (-1,-1), 1, colors.black),
            ('BACKGROUND', (0,-1), (-1,-1), colors.lightgreen),
        ]))
        
        elements.append(revenue_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_expenses_breakdown(self, expenses_data):
        """بناء تفصيل المصاريف"""
        elements = []
        
        title = Paragraph("تفصيل المصاريف حسب الفئة", getSampleStyleSheet()['Title'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*cm))
        
        headers = ["فئة المصروف", "المبلغ (دج)", "النسبة المئوية"]
        table_data = [headers]
        
        total_expenses = sum(cat['total'] for cat in expenses_data['by_category'])
        
        for category in expenses_data['by_category']:
            percentage = (category['total'] / total_expenses * 100) if total_expenses > 0 else 0
            row = [
                category['category'],
                f"{category['total']:.2f}",
                f"{percentage:.1f}%"
            ]
            table_data.append(row)
        
        # إضافة الإجمالي
        table_data.append(["الإجمالي", f"{total_expenses:.2f}", "100.0%"])
        
        breakdown_table = Table(table_data, colWidths=[6*cm, 4*cm, 4*cm])
        breakdown_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.lightcoral),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkred),
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('ALIGN', (2,0), (2,-1), 'CENTER'),
            ('FONTSIZE', (0,0), (-1,-1), 10),
            ('FONTSIZE', (0,0), (-1,0), 12),
            ('GRID', (0,0), (-1,-1), 1, colors.black),
            ('BACKGROUND', (0,-1), (-1,-1), colors.lightyellow),
            ('FONTSIZE', (0,-1), (-1,-1), 12),
        ]))
        
        elements.append(breakdown_table)
        elements.append(Spacer(1, 0.5*cm))
        
        return elements
    
    def _build_report_footer(self):
        """بناء تذييل التقرير"""
        elements = []
        
        footer_notes = [
            ["ملاحظات التقرير:", "Report Notes:"],
            ["• هذا التقرير تم إنشاؤه تلقائياً من نظام إدارة المخبزة", "• This report is automatically generated"],
            ["• جميع المبالغ بالدينار الجزائري", "• All amounts are in Algerian Dinars"],
            ["• للاستفسارات يرجى الاتصال بالإدارة", "• For inquiries contact management"],
            ["", ""],
            ["مخبزة الأصالة - نظام الإدارة الذكي", "Bakery Al-Asala - Smart Management System"]
        ]
        
        footer_table = Table(footer_notes, colWidths=[8.5*cm, 8.5*cm])
        footer_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (0,-1), 'RIGHT'),
            ('ALIGN', (1,0), (1,-1), 'LEFT'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('TEXTCOLOR', (0,0), (-1,0), colors.darkblue),
            ('TEXTCOLOR', (0,-1), (-1,-1), colors.darkgreen),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        
        elements.append(footer_table)
        
        return elements

def generate_daily_report_pdf(date, output_path=None):
    """إنشاء PDF للتقرير اليومي"""
    generator = BakeryReportGenerator()
    return generator.generate_sales_report(date, date, output_path)

def generate_weekly_report_pdf(start_date, end_date, output_path=None):
    """إنشاء PDF للتقرير الأسبوعي"""
    generator = BakeryReportGenerator()
    return generator.generate_profit_loss_report(start_date, end_date, output_path)

def generate_monthly_report_pdf(start_date, end_date, output_path=None):
    """إنشاء PDF للتقرير الشهري"""
    generator = BakeryReportGenerator()
    return generator.generate_profit_loss_report(start_date, end_date, output_path)

if __name__ == "__main__":
    # اختبار النظام
    try:
        # اختبار الفاتورة
        invoice_path = generate_invoice_pdf("INV-20241201-143022")
        print(f"تم إنشاء الفاتورة: {invoice_path}")
        
        # اختبار التقارير
        today = datetime.now().strftime('%Y-%m-%d')
        daily_report = generate_daily_report_pdf(today)
        print(f"تم إنشاء التقرير اليومي: {daily_report}")
        
    except Exception as e:
        print(f"خطأ في اختبار النظام: {e}")