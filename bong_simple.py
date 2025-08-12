#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برنامج إدارة المخبزة المبسط - bong_simple.py
نسخة مبسطة تعمل بدون مكتبات خارجية
"""

import json
import os
import csv
from datetime import datetime, timedelta

class SimpleBakeryManager:
    def __init__(self):
        self.data_folder = "bakery_data"
        self.products_file = os.path.join(self.data_folder, "products.json")
        self.sales_file = os.path.join(self.data_folder, "sales.json")
        self.inventory_file = os.path.join(self.data_folder, "inventory.json")
        
        # إنشاء مجلد البيانات إذا لم يكن موجوداً
        if not os.path.exists(self.data_folder):
            os.makedirs(self.data_folder)
        
        # تحميل أو إنشاء ملفات البيانات
        self.load_or_create_data()
        
    def load_or_create_data(self):
        """تحميل أو إنشاء ملفات البيانات"""
        
        # ملف المنتجات
        if os.path.exists(self.products_file):
            with open(self.products_file, 'r', encoding='utf-8') as f:
                self.products = json.load(f)
        else:
            self.products = [
                {'product_id': 1, 'name': 'خبز أبيض', 'category': 'خبز', 'cost_price': 15, 'selling_price': 25, 'unit': 'رغيف', 'description': 'خبز أبيض عادي', 'created_date': datetime.now().isoformat()},
                {'product_id': 2, 'name': 'خبز أسمر', 'category': 'خبز', 'cost_price': 18, 'selling_price': 30, 'unit': 'رغيف', 'description': 'خبز أسمر صحي', 'created_date': datetime.now().isoformat()},
                {'product_id': 3, 'name': 'خبز الشعير', 'category': 'خبز', 'cost_price': 20, 'selling_price': 35, 'unit': 'رغيف', 'description': 'خبز الشعير الصحي', 'created_date': datetime.now().isoformat()},
                {'product_id': 4, 'name': 'باغيت', 'category': 'خبز', 'cost_price': 25, 'selling_price': 40, 'unit': 'قطعة', 'description': 'خبز باغيت فرنسي', 'created_date': datetime.now().isoformat()},
            ]
            self.save_products()
        
        # ملف المبيعات
        if os.path.exists(self.sales_file):
            with open(self.sales_file, 'r', encoding='utf-8') as f:
                self.sales = json.load(f)
        else:
            self.sales = []
            self.save_sales()
        
        # ملف المخزون
        if os.path.exists(self.inventory_file):
            with open(self.inventory_file, 'r', encoding='utf-8') as f:
                self.inventory = json.load(f)
        else:
            self.inventory = [
                {'product_id': 1, 'product_name': 'خبز أبيض', 'current_stock': 100, 'min_stock': 20, 'max_stock': 200, 'last_updated': datetime.now().isoformat()},
                {'product_id': 2, 'product_name': 'خبز أسمر', 'current_stock': 80, 'min_stock': 15, 'max_stock': 150, 'last_updated': datetime.now().isoformat()},
                {'product_id': 3, 'product_name': 'خبز الشعير', 'current_stock': 60, 'min_stock': 10, 'max_stock': 100, 'last_updated': datetime.now().isoformat()},
                {'product_id': 4, 'product_name': 'باغيت', 'current_stock': 40, 'min_stock': 10, 'max_stock': 80, 'last_updated': datetime.now().isoformat()},
            ]
            self.save_inventory()
    
    def save_products(self):
        """حفظ بيانات المنتجات"""
        with open(self.products_file, 'w', encoding='utf-8') as f:
            json.dump(self.products, f, ensure_ascii=False, indent=2)
    
    def save_sales(self):
        """حفظ بيانات المبيعات"""
        with open(self.sales_file, 'w', encoding='utf-8') as f:
            json.dump(self.sales, f, ensure_ascii=False, indent=2)
    
    def save_inventory(self):
        """حفظ بيانات المخزون"""
        with open(self.inventory_file, 'w', encoding='utf-8') as f:
            json.dump(self.inventory, f, ensure_ascii=False, indent=2)
    
    def get_product_by_id(self, product_id):
        """الحصول على منتج بالرقم"""
        for product in self.products:
            if product['product_id'] == product_id:
                return product
        return None
    
    def get_inventory_by_id(self, product_id):
        """الحصول على مخزون منتج بالرقم"""
        for item in self.inventory:
            if item['product_id'] == product_id:
                return item
        return None
    
    def add_product(self, name, category, cost_price, selling_price, unit, description=""):
        """إضافة منتج جديد"""
        new_id = max([p['product_id'] for p in self.products]) + 1 if self.products else 1
        new_product = {
            'product_id': new_id,
            'name': name,
            'category': category,
            'cost_price': cost_price,
            'selling_price': selling_price,
            'unit': unit,
            'description': description,
            'created_date': datetime.now().isoformat()
        }
        
        self.products.append(new_product)
        
        # إضافة المنتج للمخزون
        new_inventory = {
            'product_id': new_id,
            'product_name': name,
            'current_stock': 0,
            'min_stock': 10,
            'max_stock': 100,
            'last_updated': datetime.now().isoformat()
        }
        self.inventory.append(new_inventory)
        
        self.save_products()
        self.save_inventory()
        return new_id
    
    def add_sale(self, product_id, quantity, customer_name=""):
        """إضافة عملية بيع"""
        product = self.get_product_by_id(product_id)
        if not product:
            return False, "المنتج غير موجود"
        
        # التحقق من المخزون
        inventory_item = self.get_inventory_by_id(product_id)
        if not inventory_item or inventory_item['current_stock'] < quantity:
            return False, "المخزون غير كافي"
        
        # حساب السعر والربح
        unit_price = product['selling_price']
        total_price = unit_price * quantity
        cost_price = product['cost_price']
        profit = (unit_price - cost_price) * quantity
        
        # إضافة البيع
        new_sale_id = max([s['sale_id'] for s in self.sales]) + 1 if self.sales else 1
        new_sale = {
            'sale_id': new_sale_id,
            'product_id': product_id,
            'product_name': product['name'],
            'quantity': quantity,
            'unit_price': unit_price,
            'total_price': total_price,
            'cost_price': cost_price,
            'profit': profit,
            'sale_date': datetime.now().isoformat(),
            'customer_name': customer_name
        }
        
        self.sales.append(new_sale)
        
        # تحديث المخزون
        inventory_item['current_stock'] -= quantity
        inventory_item['last_updated'] = datetime.now().isoformat()
        
        self.save_sales()
        self.save_inventory()
        return True, f"تم البيع بنجاح - المبلغ: {total_price} دج"
    
    def update_stock(self, product_id, new_stock):
        """تحديث المخزون"""
        inventory_item = self.get_inventory_by_id(product_id)
        if inventory_item:
            inventory_item['current_stock'] = new_stock
            inventory_item['last_updated'] = datetime.now().isoformat()
            self.save_inventory()
            return True
        return False
    
    def get_low_stock_products(self):
        """الحصول على المنتجات ذات المخزون المنخفض"""
        low_stock = []
        for item in self.inventory:
            if item['current_stock'] <= item['min_stock']:
                low_stock.append(item)
        return low_stock
    
    def generate_daily_report(self, date=None):
        """إنشاء تقرير يومي"""
        if date is None:
            date = datetime.now().date()
        else:
            date = datetime.strptime(date, '%Y-%m-%d').date()
        
        daily_sales = []
        for sale in self.sales:
            sale_date = datetime.fromisoformat(sale['sale_date']).date()
            if sale_date == date:
                daily_sales.append(sale)
        
        total_revenue = sum(sale['total_price'] for sale in daily_sales)
        total_profit = sum(sale['profit'] for sale in daily_sales)
        
        # حساب المنتج الأكثر مبيعاً
        product_sales = {}
        for sale in daily_sales:
            product_name = sale['product_name']
            if product_name in product_sales:
                product_sales[product_name] += sale['quantity']
            else:
                product_sales[product_name] = sale['quantity']
        
        best_selling_product = max(product_sales, key=product_sales.get) if product_sales else "لا توجد مبيعات"
        
        report = {
            'date': str(date),
            'total_sales': len(daily_sales),
            'total_revenue': total_revenue,
            'total_profit': total_profit,
            'best_selling_product': best_selling_product,
            'products_sold': product_sales
        }
        
        return report
    
    def generate_weekly_report(self, start_date=None):
        """إنشاء تقرير أسبوعي"""
        if start_date is None:
            start_date = datetime.now().date() - timedelta(days=7)
        else:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        
        end_date = start_date + timedelta(days=7)
        
        weekly_sales = []
        for sale in self.sales:
            sale_date = datetime.fromisoformat(sale['sale_date']).date()
            if start_date <= sale_date < end_date:
                weekly_sales.append(sale)
        
        total_revenue = sum(sale['total_price'] for sale in weekly_sales)
        total_profit = sum(sale['profit'] for sale in weekly_sales)
        
        # حساب المنتج الأكثر مبيعاً
        product_sales = {}
        for sale in weekly_sales:
            product_name = sale['product_name']
            if product_name in product_sales:
                product_sales[product_name] += sale['quantity']
            else:
                product_sales[product_name] = sale['quantity']
        
        best_selling_product = max(product_sales, key=product_sales.get) if product_sales else "لا توجد مبيعات"
        
        report = {
            'period': f"{start_date} إلى {end_date}",
            'total_sales': len(weekly_sales),
            'total_revenue': total_revenue,
            'total_profit': total_profit,
            'average_daily_sales': len(weekly_sales) / 7,
            'best_selling_product': best_selling_product,
            'products_sold': product_sales
        }
        
        return report
    
    def generate_monthly_report(self, year=None, month=None):
        """إنشاء تقرير شهري"""
        if year is None:
            year = datetime.now().year
        if month is None:
            month = datetime.now().month
        
        monthly_sales = []
        for sale in self.sales:
            sale_date = datetime.fromisoformat(sale['sale_date'])
            if sale_date.year == year and sale_date.month == month:
                monthly_sales.append(sale)
        
        total_revenue = sum(sale['total_price'] for sale in monthly_sales)
        total_profit = sum(sale['profit'] for sale in monthly_sales)
        
        # حساب أفضل المنتجات
        product_sales = {}
        for sale in monthly_sales:
            product_name = sale['product_name']
            if product_name in product_sales:
                product_sales[product_name] += sale['quantity']
            else:
                product_sales[product_name] = sale['quantity']
        
        # ترتيب المنتجات حسب الكمية
        top_products = dict(sorted(product_sales.items(), key=lambda x: x[1], reverse=True)[:5])
        best_selling_product = max(product_sales, key=product_sales.get) if product_sales else "لا توجد مبيعات"
        
        report = {
            'period': f"{month}/{year}",
            'total_sales': len(monthly_sales),
            'total_revenue': total_revenue,
            'total_profit': total_profit,
            'average_daily_sales': len(monthly_sales) / 30,
            'best_selling_product': best_selling_product,
            'top_products': top_products
        }
        
        return report
    
    def export_to_csv(self, data_type):
        """تصدير البيانات إلى CSV"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if data_type == 'products':
            filename = f"products_export_{timestamp}.csv"
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['product_id', 'name', 'category', 'cost_price', 'selling_price', 'unit', 'description']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for product in self.products:
                    writer.writerow({k: v for k, v in product.items() if k in fieldnames})
        
        elif data_type == 'sales':
            filename = f"sales_export_{timestamp}.csv"
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['sale_id', 'product_name', 'quantity', 'unit_price', 'total_price', 'profit', 'sale_date', 'customer_name']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for sale in self.sales:
                    writer.writerow({k: v for k, v in sale.items() if k in fieldnames})
        
        elif data_type == 'inventory':
            filename = f"inventory_export_{timestamp}.csv"
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['product_id', 'product_name', 'current_stock', 'min_stock', 'max_stock', 'last_updated']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                for item in self.inventory:
                    writer.writerow(item)
        
        return filename

class SimpleBakeryCLI:
    def __init__(self):
        self.bakery = SimpleBakeryManager()
    
    def show_menu(self):
        """عرض القائمة الرئيسية"""
        print("\n" + "="*60)
        print("🥖 نظام إدارة المخبزة - bong (النسخة المبسطة)")
        print("="*60)
        print("1. عرض المنتجات")
        print("2. إضافة منتج جديد")
        print("3. بيع منتج")
        print("4. عرض المخزون")
        print("5. تحديث المخزون")
        print("6. التقرير اليومي")
        print("7. التقرير الأسبوعي")
        print("8. التقرير الشهري")
        print("9. المنتجات ذات المخزون المنخفض")
        print("10. تصدير البيانات إلى CSV")
        print("11. معلومات سريعة")
        print("0. خروج")
        print("="*60)
    
    def run(self):
        """تشغيل واجهة سطر الأوامر"""
        print("🥖 مرحباً بك في نظام إدارة المخبزة!")
        print("تم تحميل البيانات بنجاح ✅")
        
        while True:
            self.show_menu()
            choice = input("اختر رقم العملية: ").strip()
            
            if choice == '1':
                self.show_products()
            elif choice == '2':
                self.add_product()
            elif choice == '3':
                self.sell_product()
            elif choice == '4':
                self.show_inventory()
            elif choice == '5':
                self.update_inventory()
            elif choice == '6':
                self.daily_report()
            elif choice == '7':
                self.weekly_report()
            elif choice == '8':
                self.monthly_report()
            elif choice == '9':
                self.show_low_stock()
            elif choice == '10':
                self.export_data()
            elif choice == '11':
                self.quick_info()
            elif choice == '0':
                print("شكراً لاستخدام نظام إدارة المخبزة! 🥖")
                print("تم حفظ جميع البيانات ✅")
                break
            else:
                print("❌ اختيار غير صحيح!")
            
            input("\nاضغط Enter للمتابعة...")
    
    def show_products(self):
        """عرض المنتجات"""
        print("\n📦 قائمة المنتجات:")
        print("-" * 90)
        print(f"{'ID':<5} {'الاسم':<20} {'الفئة':<15} {'سعر التكلفة':<12} {'سعر البيع':<12} {'الوحدة':<10}")
        print("-" * 90)
        
        for product in self.bakery.products:
            print(f"{product['product_id']:<5} {product['name']:<20} {product['category']:<15} "
                  f"{product['cost_price']:<12} {product['selling_price']:<12} {product['unit']:<10}")
        
        print(f"\nإجمالي المنتجات: {len(self.bakery.products)}")
    
    def add_product(self):
        """إضافة منتج جديد"""
        print("\n➕ إضافة منتج جديد:")
        print("-" * 40)
        
        name = input("اسم المنتج: ").strip()
        if not name:
            print("❌ اسم المنتج مطلوب!")
            return
        
        category = input("الفئة (افتراضي: خبز): ").strip() or "خبز"
        
        try:
            cost_price = float(input("سعر التكلفة (دج): "))
            selling_price = float(input("سعر البيع (دج): "))
            
            if cost_price < 0 or selling_price < 0:
                print("❌ الأسعار يجب أن تكون أرقام موجبة!")
                return
                
            if selling_price <= cost_price:
                print("⚠️  تحذير: سعر البيع أقل من أو يساوي سعر التكلفة!")
                confirm = input("هل تريد المتابعة؟ (y/n): ")
                if confirm.lower() != 'y':
                    return
                    
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة للأسعار!")
            return
        
        unit = input("الوحدة (افتراضي: رغيف): ").strip() or "رغيف"
        description = input("الوصف (اختياري): ").strip()
        
        product_id = self.bakery.add_product(name, category, cost_price, selling_price, unit, description)
        profit_margin = ((selling_price - cost_price) / cost_price) * 100
        
        print(f"✅ تم إضافة المنتج بنجاح!")
        print(f"   رقم المنتج: {product_id}")
        print(f"   هامش الربح: {profit_margin:.1f}%")
    
    def sell_product(self):
        """بيع منتج"""
        print("\n💰 بيع منتج:")
        print("-" * 40)
        
        # عرض المنتجات المتاحة
        available_products = []
        for product in self.bakery.products:
            inventory_item = self.bakery.get_inventory_by_id(product['product_id'])
            if inventory_item and inventory_item['current_stock'] > 0:
                available_products.append(product)
        
        if not available_products:
            print("❌ لا توجد منتجات متاحة في المخزون!")
            return
        
        print("المنتجات المتاحة:")
        for product in available_products:
            inventory_item = self.bakery.get_inventory_by_id(product['product_id'])
            print(f"  {product['product_id']}. {product['name']} - {product['selling_price']} دج ({inventory_item['current_stock']} متاح)")
        
        try:
            product_id = int(input("\nرقم المنتج: "))
            
            # التحقق من وجود المنتج
            product = self.bakery.get_product_by_id(product_id)
            if not product:
                print("❌ رقم المنتج غير صحيح!")
                return
            
            inventory_item = self.bakery.get_inventory_by_id(product_id)
            if not inventory_item or inventory_item['current_stock'] <= 0:
                print("❌ المنتج غير متاح في المخزون!")
                return
            
            print(f"المنتج المختار: {product['name']}")
            print(f"المخزون المتاح: {inventory_item['current_stock']} {product['unit']}")
            print(f"السعر: {product['selling_price']} دج/{product['unit']}")
            
            quantity = int(input(f"الكمية ({product['unit']}): "))
            
            if quantity <= 0:
                print("❌ الكمية يجب أن تكون أكبر من صفر!")
                return
                
            if quantity > inventory_item['current_stock']:
                print(f"❌ الكمية المطلوبة ({quantity}) أكبر من المتاح ({inventory_item['current_stock']})!")
                return
                
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة!")
            return
        
        customer_name = input("اسم العميل (اختياري): ").strip()
        
        # عرض ملخص البيع
        total_price = product['selling_price'] * quantity
        profit = (product['selling_price'] - product['cost_price']) * quantity
        
        print(f"\n📋 ملخص البيع:")
        print(f"   المنتج: {product['name']}")
        print(f"   الكمية: {quantity} {product['unit']}")
        print(f"   السعر الإجمالي: {total_price} دج")
        print(f"   الربح: {profit} دج")
        if customer_name:
            print(f"   العميل: {customer_name}")
        
        confirm = input("\nتأكيد البيع؟ (y/n): ")
        if confirm.lower() != 'y':
            print("تم إلغاء البيع.")
            return
        
        success, message = self.bakery.add_sale(product_id, quantity, customer_name)
        
        if success:
            print(f"✅ {message}")
            remaining_stock = inventory_item['current_stock'] - quantity
            print(f"   المخزون المتبقي: {remaining_stock} {product['unit']}")
            
            # تحذير إذا كان المخزون منخفض
            if remaining_stock <= inventory_item['min_stock']:
                print(f"⚠️  تحذير: المخزون منخفض! (الحد الأدنى: {inventory_item['min_stock']})")
        else:
            print(f"❌ {message}")
    
    def show_inventory(self):
        """عرض المخزون"""
        print("\n📦 المخزون الحالي:")
        print("-" * 100)
        print(f"{'ID':<5} {'المنتج':<20} {'المخزون':<10} {'الحد الأدنى':<12} {'الحد الأقصى':<12} {'الحالة':<15} {'آخر تحديث':<20}")
        print("-" * 100)
        
        total_value = 0
        low_stock_count = 0
        
        for item in self.bakery.inventory:
            product = self.bakery.get_product_by_id(item['product_id'])
            if product:
                # حساب قيمة المخزون
                stock_value = item['current_stock'] * product['cost_price']
                total_value += stock_value
                
                # تحديد حالة المخزون
                if item['current_stock'] <= item['min_stock']:
                    status = "⚠️  منخفض"
                    low_stock_count += 1
                elif item['current_stock'] >= item['max_stock']:
                    status = "📈 مرتفع"
                else:
                    status = "✅ طبيعي"
                
                last_updated = datetime.fromisoformat(item['last_updated']).strftime('%Y-%m-%d %H:%M')
                
                print(f"{item['product_id']:<5} {item['product_name']:<20} {item['current_stock']:<10} "
                      f"{item['min_stock']:<12} {item['max_stock']:<12} {status:<15} {last_updated:<20}")
        
        print("-" * 100)
        print(f"إجمالي قيمة المخزون: {total_value:.2f} دج")
        print(f"المنتجات ذات المخزون المنخفض: {low_stock_count}")
    
    def update_inventory(self):
        """تحديث المخزون"""
        print("\n🔄 تحديث المخزون:")
        print("-" * 40)
        
        # عرض المخزون الحالي
        print("المخزون الحالي:")
        for item in self.bakery.inventory:
            print(f"  {item['product_id']}. {item['product_name']}: {item['current_stock']}")
        
        try:
            product_id = int(input("\nرقم المنتج: "))
            
            inventory_item = self.bakery.get_inventory_by_id(product_id)
            if not inventory_item:
                print("❌ رقم المنتج غير صحيح!")
                return
            
            print(f"المنتج: {inventory_item['product_name']}")
            print(f"المخزون الحالي: {inventory_item['current_stock']}")
            print(f"الحد الأدنى: {inventory_item['min_stock']}")
            print(f"الحد الأقصى: {inventory_item['max_stock']}")
            
            new_stock = int(input("المخزون الجديد: "))
            
            if new_stock < 0:
                print("❌ المخزون لا يمكن أن يكون سالب!")
                return
                
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة!")
            return
        
        # تحذيرات
        if new_stock <= inventory_item['min_stock']:
            print(f"⚠️  تحذير: المخزون الجديد أقل من أو يساوي الحد الأدنى ({inventory_item['min_stock']})!")
        elif new_stock >= inventory_item['max_stock']:
            print(f"⚠️  تحذير: المخزون الجديد أكبر من أو يساوي الحد الأقصى ({inventory_item['max_stock']})!")
        
        confirm = input("تأكيد التحديث؟ (y/n): ")
        if confirm.lower() != 'y':
            print("تم إلغاء التحديث.")
            return
        
        if self.bakery.update_stock(product_id, new_stock):
            print("✅ تم تحديث المخزون بنجاح!")
            print(f"   المخزون الجديد: {new_stock}")
        else:
            print("❌ فشل في تحديث المخزون!")
    
    def daily_report(self):
        """التقرير اليومي"""
        print("\n📊 التقرير اليومي")
        print("-" * 50)
        
        date_input = input("تاريخ التقرير (YYYY-MM-DD) أو اتركه فارغ لليوم الحالي: ").strip()
        
        try:
            if date_input:
                report = self.bakery.generate_daily_report(date_input)
            else:
                report = self.bakery.generate_daily_report()
        except ValueError:
            print("❌ تنسيق التاريخ غير صحيح!")
            return
        
        print(f"\n📅 التاريخ: {report['date']}")
        print("=" * 50)
        print(f"💰 إجمالي الإيرادات: {report['total_revenue']:.2f} دج")
        print(f"💰 إجمالي الأرباح: {report['total_profit']:.2f} دج")
        print(f"📦 عدد المبيعات: {report['total_sales']}")
        
        if report['total_revenue'] > 0:
            profit_margin = (report['total_profit'] / report['total_revenue']) * 100
            print(f"📈 هامش الربح: {profit_margin:.1f}%")
        
        print(f"🏆 المنتج الأكثر مبيعاً: {report['best_selling_product']}")
        
        if report['products_sold']:
            print("\n📦 تفصيل المبيعات:")
            for product, quantity in report['products_sold'].items():
                print(f"   • {product}: {quantity}")
        else:
            print("\n📦 لا توجد مبيعات في هذا اليوم")
    
    def weekly_report(self):
        """التقرير الأسبوعي"""
        print("\n📊 التقرير الأسبوعي")
        print("-" * 50)
        
        start_date_input = input("تاريخ بداية الأسبوع (YYYY-MM-DD) أو اتركه فارغ للأسبوع الماضي: ").strip()
        
        try:
            if start_date_input:
                report = self.bakery.generate_weekly_report(start_date_input)
            else:
                report = self.bakery.generate_weekly_report()
        except ValueError:
            print("❌ تنسيق التاريخ غير صحيح!")
            return
        
        print(f"\n📅 الفترة: {report['period']}")
        print("=" * 50)
        print(f"💰 إجمالي الإيرادات: {report['total_revenue']:.2f} دج")
        print(f"💰 إجمالي الأرباح: {report['total_profit']:.2f} دج")
        print(f"📦 عدد المبيعات: {report['total_sales']}")
        print(f"📈 متوسط المبيعات اليومية: {report['average_daily_sales']:.1f}")
        print(f"🏆 المنتج الأكثر مبيعاً: {report['best_selling_product']}")
        
        if report['products_sold']:
            print("\n📦 تفصيل المبيعات الأسبوعية:")
            sorted_products = sorted(report['products_sold'].items(), key=lambda x: x[1], reverse=True)
            for product, quantity in sorted_products:
                print(f"   • {product}: {quantity}")
    
    def monthly_report(self):
        """التقرير الشهري"""
        print("\n📊 التقرير الشهري")
        print("-" * 50)
        
        year_input = input("السنة (YYYY) أو اتركه فارغ للسنة الحالية: ").strip()
        month_input = input("الشهر (1-12) أو اتركه فارغ للشهر الحالي: ").strip()
        
        try:
            year = int(year_input) if year_input else None
            month = int(month_input) if month_input else None
            
            if month and (month < 1 or month > 12):
                print("❌ رقم الشهر يجب أن يكون بين 1 و 12!")
                return
                
            report = self.bakery.generate_monthly_report(year, month)
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة!")
            return
        
        print(f"\n📅 الفترة: {report['period']}")
        print("=" * 50)
        print(f"💰 إجمالي الإيرادات: {report['total_revenue']:.2f} دج")
        print(f"💰 إجمالي الأرباح: {report['total_profit']:.2f} دج")
        print(f"📦 عدد المبيعات: {report['total_sales']}")
        print(f"📈 متوسط المبيعات اليومية: {report['average_daily_sales']:.1f}")
        print(f"🏆 المنتج الأكثر مبيعاً: {report['best_selling_product']}")
        
        if report['top_products']:
            print(f"\n🏆 أفضل {len(report['top_products'])} منتجات:")
            for i, (product, quantity) in enumerate(report['top_products'].items(), 1):
                print(f"   {i}. {product}: {quantity}")
    
    def show_low_stock(self):
        """عرض المنتجات ذات المخزون المنخفض"""
        low_stock = self.bakery.get_low_stock_products()
        
        print("\n⚠️  تنبيه المخزون المنخفض")
        print("-" * 60)
        
        if not low_stock:
            print("✅ جميع المنتجات في المخزون كافية!")
            return
        
        print(f"{'المنتج':<25} {'المخزون الحالي':<15} {'الحد الأدنى':<15} {'يحتاج':<10}")
        print("-" * 60)
        
        for item in low_stock:
            needed = item['min_stock'] - item['current_stock'] + 10  # إضافة 10 كهامش أمان
            print(f"{item['product_name']:<25} {item['current_stock']:<15} {item['min_stock']:<15} {needed:<10}")
        
        print(f"\nإجمالي المنتجات التي تحتاج إعادة تموين: {len(low_stock)}")
    
    def export_data(self):
        """تصدير البيانات"""
        print("\n📤 تصدير البيانات إلى CSV")
        print("-" * 40)
        print("1. تصدير المنتجات")
        print("2. تصدير المبيعات")
        print("3. تصدير المخزون")
        print("4. تصدير الكل")
        
        choice = input("اختيارك: ").strip()
        
        try:
            if choice == '1':
                filename = self.bakery.export_to_csv('products')
                print(f"✅ تم تصدير المنتجات إلى: {filename}")
            elif choice == '2':
                filename = self.bakery.export_to_csv('sales')
                print(f"✅ تم تصدير المبيعات إلى: {filename}")
            elif choice == '3':
                filename = self.bakery.export_to_csv('inventory')
                print(f"✅ تم تصدير المخزون إلى: {filename}")
            elif choice == '4':
                files = []
                for data_type in ['products', 'sales', 'inventory']:
                    filename = self.bakery.export_to_csv(data_type)
                    files.append(filename)
                print("✅ تم تصدير جميع البيانات:")
                for file in files:
                    print(f"   • {file}")
            else:
                print("❌ اختيار غير صحيح!")
        except Exception as e:
            print(f"❌ خطأ في التصدير: {str(e)}")
    
    def quick_info(self):
        """معلومات سريعة"""
        print("\n📊 معلومات سريعة")
        print("=" * 50)
        
        # إحصائيات عامة
        total_products = len(self.bakery.products)
        total_sales = len(self.bakery.sales)
        low_stock_count = len(self.bakery.get_low_stock_products())
        
        print(f"📦 إجمالي المنتجات: {total_products}")
        print(f"💰 إجمالي المبيعات: {total_sales}")
        print(f"⚠️  منتجات بمخزون منخفض: {low_stock_count}")
        
        # تقرير اليوم
        today_report = self.bakery.generate_daily_report()
        print(f"\n📅 مبيعات اليوم ({today_report['date']}):")
        print(f"   • عدد المبيعات: {today_report['total_sales']}")
        print(f"   • الإيرادات: {today_report['total_revenue']:.2f} دج")
        print(f"   • الأرباح: {today_report['total_profit']:.2f} دج")
        
        # تقرير الشهر
        monthly_report = self.bakery.generate_monthly_report()
        print(f"\n📅 مبيعات الشهر ({monthly_report['period']}):")
        print(f"   • عدد المبيعات: {monthly_report['total_sales']}")
        print(f"   • الإيرادات: {monthly_report['total_revenue']:.2f} دج")
        print(f"   • الأرباح: {monthly_report['total_profit']:.2f} دج")
        
        # حساب قيمة المخزون
        total_inventory_value = 0
        for item in self.bakery.inventory:
            product = self.bakery.get_product_by_id(item['product_id'])
            if product:
                total_inventory_value += item['current_stock'] * product['cost_price']
        
        print(f"\n📦 قيمة المخزون الإجمالية: {total_inventory_value:.2f} دج")
        
        if low_stock_count > 0:
            print(f"\n⚠️  تحذير: {low_stock_count} منتج يحتاج إعادة تموين!")

def main():
    """الدالة الرئيسية"""
    print("🥖 مرحباً بك في نظام إدارة المخبزة - bong")
    print("النسخة المبسطة - تعمل بدون مكتبات خارجية")
    print("=" * 60)
    
    try:
        cli = SimpleBakeryCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n\n👋 تم إنهاء البرنامج بواسطة المستخدم")
        print("شكراً لاستخدام نظام إدارة المخبزة!")
    except Exception as e:
        print(f"\n❌ حدث خطأ غير متوقع: {str(e)}")
        print("يرجى إعادة تشغيل البرنامج")

if __name__ == "__main__":
    main()