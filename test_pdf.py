#!/usr/bin/env python
"""
اختبار نظام PDF مباشرة
"""

from app import app
from pdf_generator import generate_invoice_pdf
import traceback

def test_pdf_generation():
    """اختبار إنشاء PDF"""
    with app.app_context():
        try:
            print("🔧 اختبار إنشاء PDF...")
            
            # محاولة إنشاء PDF للفاتورة رقم 2
            invoice_id = 2
            pdf_buffer = generate_invoice_pdf(invoice_id)
            
            if pdf_buffer:
                print("✅ تم إنشاء PDF بنجاح!")
                print(f"   حجم الملف: {len(pdf_buffer.getvalue())} بايت")
                
                # حفظ الملف للاختبار
                with open('test_invoice.pdf', 'wb') as f:
                    f.write(pdf_buffer.getvalue())
                print("   تم حفظ الملف: test_invoice.pdf")
                
                return True
            else:
                print("❌ فشل في إنشاء PDF")
                return False
                
        except Exception as e:
            print(f"❌ خطأ: {e}")
            traceback.print_exc()
            return False

if __name__ == '__main__':
    test_pdf_generation()