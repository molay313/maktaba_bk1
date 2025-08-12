#!/usr/bin/env python
"""
سكريبت الإعداد الأولي لنظام إدارة المكتبة
"""

import os
import sys
from app import app, db
from models import User, Book, Customer

def create_admin_user():
    """إنشاء مستخدم إدارة افتراضي"""
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@library.dz',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        print("✓ تم إنشاء مستخدم الإدارة الافتراضي")
        print("  اسم المستخدم: admin")
        print("  كلمة المرور: admin123")
    else:
        print("✓ مستخدم الإدارة موجود مسبقاً")

def create_sample_data():
    """إنشاء بيانات تجريبية"""
    
    # عملاء تجريبيون
    if Customer.query.count() == 0:
        customers = [
            Customer(
                name='أحمد محمد',
                customer_type='individual',
                phone='0555123456',
                email='ahmed@example.com',
                loyalty_points=150
            ),
            Customer(
                name='مدرسة الرشيد الابتدائية',
                customer_type='school',
                phone='021123456',
                email='rashid.school@edu.dz',
                address='حي السلام، الجزائر',
                nif_number='123456789012345',
                rc_number='16/00-1234567'
            ),
            Customer(
                name='شركة النور للكتب',
                customer_type='company',
                phone='021987654',
                email='info@alnoor-books.dz',
                nif_number='987654321098765',
                rc_number='16/00-9876543',
                loyalty_points=2500
            )
        ]
        
        for customer in customers:
            db.session.add(customer)
        print("✓ تم إنشاء عملاء تجريبيين")
    
    # كتب تجريبية
    if Book.query.count() == 0:
        books = [
            Book(
                title='الأسود يليق بك',
                author='أحلام مستغانمي',
                isbn='9789953541150',
                price=800.00,
                cost_price=500.00,
                stock_quantity=25,
                category='literature',
                publisher='دار الآداب',
                publication_year=2010,
                language='Arabic',
                pages=320
            ),
            Book(
                title='كتاب القراءة - السنة الأولى ابتدائي',
                author='وزارة التربية الوطنية',
                price=250.00,
                cost_price=180.00,
                stock_quantity=100,
                category='education',
                publisher='الديوان الوطني للمطبوعات المدرسية',
                publication_year=2023,
                language='Arabic',
                pages=96
            ),
            Book(
                title='مقدمة في علوم الحاسوب',
                author='د. محمد الصالح',
                isbn='9789123456789',
                price=1200.00,
                cost_price=800.00,
                stock_quantity=15,
                category='science',
                publisher='دار الجامعة الجديدة',
                publication_year=2022,
                language='Arabic',
                pages=450
            ),
            Book(
                title='قصص الأطفال المسلية',
                author='فاطمة الزهراء',
                price=350.00,
                cost_price=200.00,
                stock_quantity=50,
                category='children',
                publisher='دار الطفل العربي',
                publication_year=2023,
                language='Arabic',
                pages=64
            ),
            Book(
                title='التاريخ الإسلامي - الجزء الأول',
                author='د. عبد الرحمن الطيب',
                isbn='9786001234567',
                price=950.00,
                cost_price=650.00,
                stock_quantity=30,
                category='history',
                publisher='مكتبة وهبة',
                publication_year=2021,
                language='Arabic',
                pages=380
            )
        ]
        
        for book in books:
            db.session.add(book)
        print("✓ تم إنشاء كتب تجريبية")

def main():
    """الدالة الرئيسية للإعداد"""
    print("=" * 50)
    print("🔧 بدء الإعداد الأولي لنظام إدارة المكتبة")
    print("=" * 50)
    
    with app.app_context():
        try:
            # إنشاء الجداول
            print("📊 إنشاء جداول قاعدة البيانات...")
            db.create_all()
            print("✓ تم إنشاء جداول قاعدة البيانات")
            
            # إنشاء المستخدم الإداري
            create_admin_user()
            
            # إنشاء البيانات التجريبية
            create_sample_data()
            
            # حفظ التغييرات
            db.session.commit()
            print("✓ تم حفظ جميع البيانات")
            
            print("\n" + "=" * 50)
            print("🎉 تم الإعداد الأولي بنجاح!")
            print("=" * 50)
            print("📝 معلومات تسجيل الدخول:")
            print("   اسم المستخدم: admin")
            print("   كلمة المرور: admin123")
            print("\n🌐 لتشغيل النظام:")
            print("   python app.py")
            print("   ثم افتح: http://localhost:5000")
            print("=" * 50)
            
        except Exception as e:
            print(f"❌ خطأ في الإعداد: {e}")
            db.session.rollback()
            return False
    
    return True

if __name__ == '__main__':
    success = main()
    if not success:
        sys.exit(1)