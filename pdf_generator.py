from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_RIGHT, TA_LEFT, TA_CENTER
from io import BytesIO
import os
from datetime import datetime
from models import Invoice, InvoiceItem
from config import Config

class InvoicePDFGenerator:
    def __init__(self):
        self.setup_arabic_font()
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
    
    def setup_arabic_font(self):
        """إعداد الخط العربي"""
        try:
            # يمكن استخدام خط النظام أو تحميل خط عربي
            # pdfmetrics.registerFont(TTFont('Arabic', 'path_to_arabic_font.ttf'))
            pass
        except:
            # في حالة عدم وجود خط عربي، استخدام الخط الافتراضي
            pass
    
    def setup_custom_styles(self):
        """إعداد أنماط النص المخصصة"""
        self.arabic_style = ParagraphStyle(
            'Arabic',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            alignment=TA_RIGHT,
            rightIndent=0,
            leftIndent=0
        )
        
        self.title_style = ParagraphStyle(
            'ArabicTitle',
            parent=self.styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=16,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        )
        
        self.header_style = ParagraphStyle(
            'ArabicHeader',
            parent=self.styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=12,
            alignment=TA_RIGHT
        )
    
    def generate_invoice_pdf(self, invoice_id):
        """إنشاء PDF للفاتورة"""
        from models import Invoice
        invoice = Invoice.query.get_or_404(invoice_id)
        
        # إنشاء buffer للـ PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=2*cm,
            leftMargin=2*cm,
            topMargin=2*cm,
            bottomMargin=2*cm
        )
        
        # إنشاء محتوى PDF
        story = []
        
        # العنوان الرئيسي
        story.append(self._create_header(invoice))
        story.append(Spacer(1, 20))
        
        # معلومات الشركة والعميل
        story.append(self._create_company_customer_info(invoice))
        story.append(Spacer(1, 20))
        
        # جدول العناصر
        story.append(self._create_items_table(invoice))
        story.append(Spacer(1, 20))
        
        # الإجماليات
        story.append(self._create_totals_table(invoice))
        story.append(Spacer(1, 20))
        
        # الملاحظات والتوقيع
        footer_elements = self._create_footer(invoice)
        for element in footer_elements:
            story.append(element)
        
        # بناء PDF
        doc.build(story)
        buffer.seek(0)
        
        return buffer
    
    def _create_header(self, invoice):
        """إنشاء رأس الفاتورة"""
        # تحديد نوع الفاتورة بالعربية
        invoice_types = {
            'commercial': 'فاتورة تجارية/ضريبية',
            'simplified': 'فاتورة مبسطة',
            'proforma': 'فاتورة تمهيدية',
            'credit_note': 'إشعاع دائن (Avoir)',
            'debit_note': 'إشعاع مدين'
        }
        
        invoice_type_arabic = invoice_types.get(invoice.invoice_type, 'فاتورة')
        
        header_data = [
            ['مكتبة الجزائر', f'رقم الفاتورة: {invoice.invoice_number}'],
            ['Library Algeria', f'التاريخ: {invoice.created_at.strftime("%Y-%m-%d")}'],
            ['', f'النوع: {invoice_type_arabic}']
        ]
        
        header_table = Table(header_data, colWidths=[8*cm, 8*cm])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey)
        ]))
        
        return header_table
    
    def _create_company_customer_info(self, invoice):
        """معلومات الشركة والعميل"""
        # معلومات الشركة (جانب يسار)
        company_info = [
            'مكتبة الجزائر للكتب والقرطاسية',
            'العنوان: شارع الاستقلال، الجزائر العاصمة',
            'الهاتف: 021-123-456',
            'البريد: info@library-algeria.dz',
            'رقم NIF: 123456789012345',
            'السجل التجاري: 16/00-1234567'
        ]
        
        # معلومات العميل (جانب يمين)
        customer_info = [
            f'العميل: {invoice.customer.name}',
            f'النوع: {self._get_customer_type_arabic(invoice.customer.customer_type)}'
        ]
        
        if invoice.customer.address:
            customer_info.append(f'العنوان: {invoice.customer.address}')
        if invoice.customer.phone:
            customer_info.append(f'الهاتف: {invoice.customer.phone}')
        if invoice.customer.email:
            customer_info.append(f'البريد: {invoice.customer.email}')
        if invoice.customer.nif_number:
            customer_info.append(f'رقم NIF: {invoice.customer.nif_number}')
        if invoice.customer.rc_number:
            customer_info.append(f'السجل التجاري: {invoice.customer.rc_number}')
        
        # توحيد طول القوائم
        max_len = max(len(company_info), len(customer_info))
        while len(company_info) < max_len:
            company_info.append('')
        while len(customer_info) < max_len:
            customer_info.append('')
        
        info_data = []
        for i in range(max_len):
            info_data.append([company_info[i], customer_info[i]])
        
        info_table = Table(info_data, colWidths=[8*cm, 8*cm])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 0), (0, -1), colors.lightblue),
            ('BACKGROUND', (1, 0), (1, -1), colors.lightyellow)
        ]))
        
        return info_table
    
    def _create_items_table(self, invoice):
        """جدول عناصر الفاتورة"""
        headers = ['المجموع', 'الخصم %', 'السعر الوحدوي', 'الكمية', 'الكتاب']
        
        data = [headers]
        
        for item in invoice.items:
            discount_percent = item.discount_rate if hasattr(item, 'discount_rate') else 0
            row = [
                f'{item.line_total:.2f} د.ج',
                f'{discount_percent:.1f}%',
                f'{item.unit_price:.2f} د.ج',
                str(item.quantity),
                item.book.title
            ]
            data.append(row)
        
        items_table = Table(data, colWidths=[3*cm, 2*cm, 3*cm, 2*cm, 6*cm])
        items_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('ALIGN', (4, 0), (4, -1), 'RIGHT'),  # النص العربي محاذاة لليمين
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 0), (-1, 0), colors.darkblue),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige)
        ]))
        
        return items_table
    
    def _create_totals_table(self, invoice):
        """جدول الإجماليات"""
        totals_data = [
            ['المجموع الجزئي:', f'{invoice.subtotal:.2f} د.ج']
        ]
        
        if invoice.tax_amount > 0:
            totals_data.append(['الضريبة TVA (19%):', f'{invoice.tax_amount:.2f} د.ج'])
        
        if invoice.discount_amount > 0:
            totals_data.append(['الخصم:', f'-{invoice.discount_amount:.2f} د.ج'])
        
        totals_data.append(['الإجمالي النهائي:', f'{invoice.total_amount:.2f} د.ج'])
        
        totals_table = Table(totals_data, colWidths=[6*cm, 4*cm])
        totals_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -2), 'Helvetica'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, -1), (-1, -1), colors.green),
            ('TEXTCOLOR', (0, -1), (-1, -1), colors.white)
        ]))
        
        # محاذاة الجدول لليمين
        totals_table.hAlign = 'RIGHT'
        
        return totals_table
    
    def _create_footer(self, invoice):
        """تذييل الفاتورة"""
        footer_elements = []
        
        # الملاحظات
        if invoice.notes:
            notes_title = Paragraph('ملاحظات:', self.header_style)
            notes_content = Paragraph(invoice.notes, self.arabic_style)
            footer_elements.extend([notes_title, notes_content, Spacer(1, 10)])
        
        # معلومات الدفع
        payment_info = f'طريقة الدفع: {self._get_payment_method_arabic(invoice.payment_method)}'
        payment_status = f'حالة الدفع: {self._get_payment_status_arabic(invoice.payment_status)}'
        
        payment_para = Paragraph(f'{payment_info}<br/>{payment_status}', self.arabic_style)
        footer_elements.append(payment_para)
        
        footer_elements.append(Spacer(1, 20))
        
        # التوقيع والختم
        signature_data = [
            ['', 'التوقيع والختم'],
            ['', ''],
            ['', '________________']
        ]
        
        signature_table = Table(signature_data, colWidths=[12*cm, 4*cm])
        signature_table.setStyle(TableStyle([
            ('FONTNAME', (1, 0), (1, 0), 'Helvetica-Bold'),
            ('ALIGN', (1, 0), (1, -1), 'CENTER'),
            ('VALIGN', (1, 0), (1, -1), 'MIDDLE')
        ]))
        
        footer_elements.append(signature_table)
        
        return footer_elements
    
    def _get_customer_type_arabic(self, customer_type):
        """تحويل نوع العميل للعربية"""
        types = {
            'individual': 'فرد',
            'company': 'شركة',
            'school': 'مدرسة',
            'institution': 'مؤسسة'
        }
        return types.get(customer_type, customer_type)
    
    def _get_payment_method_arabic(self, payment_method):
        """تحويل طريقة الدفع للعربية"""
        methods = {
            'cash': 'نقدي',
            'card': 'بطاقة ائتمان',
            'transfer': 'تحويل بنكي',
            'check': 'شيك',
            'credit': 'آجل'
        }
        return methods.get(payment_method, payment_method)
    
    def _get_payment_status_arabic(self, payment_status):
        """تحويل حالة الدفع للعربية"""
        statuses = {
            'paid': 'مدفوعة',
            'unpaid': 'غير مدفوعة',
            'partial': 'مدفوعة جزئياً'
        }
        return statuses.get(payment_status, payment_status)

def generate_invoice_pdf(invoice_id):
    """وظيفة مساعدة لإنشاء PDF"""
    generator = InvoicePDFGenerator()
    return generator.generate_invoice_pdf(invoice_id)