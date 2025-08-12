import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-change-this'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///library.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # إعدادات الجلسة
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    
    # إعدادات الضرائب (الجزائر)
    TVA_RATE = 0.19  # معدل الضريبة على القيمة المضافة 19%
    COMPANY_NAME = "مكتبة النور"
    COMPANY_ADDRESS = "الجزائر العاصمة، الجزائر"
    COMPANY_PHONE = "+213 21 XX XX XX"
    COMPANY_EMAIL = "info@library.dz"
    COMPANY_NIF = "000000000000000"  # يجب تعديل هذا برقم NIF الفعلي
    COMPANY_RC = "00/00-0000000"     # رقم السجل التجاري
    
    # حد الفاتورة المبسطة (بالدينار الجزائري)
    SIMPLE_INVOICE_LIMIT = 10000
    
    # إعدادات رفع الملفات
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # إعدادات الباركود
    BARCODE_FORMAT = 'ean13'
    
    # إعدادات التقارير
    REPORTS_PER_PAGE = 50