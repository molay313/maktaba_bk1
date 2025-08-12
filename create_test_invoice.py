#!/usr/bin/env python
"""
إنشاء فاتورة تجريبية لاختبار نظام الطباعة
"""

from app import app, db
from models import Invoice, InvoiceItem, Book, Customer
from datetime import datetime

def create_test_invoice():
    """إنشاء فاتورة تجريبية"""
    with app.app_context():
        try:
            # اختيار عميل وكتب موجودين
            customer = Customer.query.first()
            books = Book.query.limit(3).all()
            
            if not customer or not books:
                print("❌ لا توجد بيانات كافية لإنشاء فاتورة تجريبية")
                return None
            
            # إنشاء الفاتورة
            invoice = Invoice(
                invoice_number=Invoice.generate_invoice_number('commercial'),
                invoice_type='commercial',
                customer_id=customer.id,
                payment_method='cash',
                payment_status='paid',
                notes='فاتورة تجريبية لاختبار نظام الطباعة',
                user_id=1
            )
            
            db.session.add(invoice)
            db.session.flush()
            
            # إضافة عناصر الفاتورة
            subtotal = 0
            for i, book in enumerate(books):
                quantity = i + 1  # كميات مختلفة
                unit_price = book.price
                discount_rate = 5 if i == 1 else 0  # خصم على العنصر الثاني
                
                item = InvoiceItem(
                    invoice_id=invoice.id,
                    book_id=book.id,
                    quantity=quantity,
                    unit_price=unit_price,
                    discount_rate=discount_rate
                )
                item.calculate_line_total()
                subtotal += item.line_total
                
                db.session.add(item)
            
            # حساب الإجماليات
            invoice.subtotal = subtotal
            invoice.tax_amount = subtotal * 0.19  # TVA 19%
            invoice.discount_amount = 50.0  # خصم إضافي
            invoice.total_amount = invoice.subtotal + invoice.tax_amount - invoice.discount_amount
            
            db.session.commit()
            
            print("✅ تم إنشاء فاتورة تجريبية بنجاح!")
            print(f"   رقم الفاتورة: {invoice.invoice_number}")
            print(f"   العميل: {customer.name}")
            print(f"   المبلغ الإجمالي: {invoice.total_amount:.2f} د.ج")
            print(f"   رابط الطباعة: http://localhost:5000/invoices/{invoice.id}/print")
            print(f"   رابط التحميل: http://localhost:5000/invoices/{invoice.id}/download")
            
            return invoice.id
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ خطأ في إنشاء الفاتورة: {e}")
            return None

if __name__ == '__main__':
    invoice_id = create_test_invoice()
    if invoice_id:
        print(f"\n🎉 يمكنك الآن اختبار الطباعة من:")
        print(f"   • قائمة الفواتير: http://localhost:5000/invoices")
        print(f"   • طباعة مباشرة: http://localhost:5000/invoices/{invoice_id}/print")