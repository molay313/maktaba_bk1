#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
برنامج إدارة المخبزة - bong.py
نظام شامل لإدارة المخزون والمبيعات مع التقارير الأسبوعية والشهرية
"""

import pandas as pd
import os
import json
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns

class BakeryManager:
    def __init__(self):
        self.data_folder = "bakery_data"
        self.products_file = os.path.join(self.data_folder, "products.xlsx")
        self.sales_file = os.path.join(self.data_folder, "sales.xlsx")
        self.inventory_file = os.path.join(self.data_folder, "inventory.xlsx")
        self.config_file = os.path.join(self.data_folder, "config.json")
        
        # إنشاء مجلد البيانات إذا لم يكن موجوداً
        if not os.path.exists(self.data_folder):
            os.makedirs(self.data_folder)
        
        # تحميل أو إنشاء ملفات البيانات
        self.load_or_create_data()
        
    def load_or_create_data(self):
        """تحميل أو إنشاء ملفات البيانات"""
        
        # ملف المنتجات
        if os.path.exists(self.products_file):
            self.products_df = pd.read_excel(self.products_file)
        else:
            self.products_df = pd.DataFrame(columns=[
                'product_id', 'name', 'category', 'cost_price', 'selling_price', 
                'unit', 'description', 'created_date'
            ])
            # إضافة منتجات افتراضية
            default_products = [
                {'product_id': 1, 'name': 'خبز أبيض', 'category': 'خبز', 'cost_price': 15, 'selling_price': 25, 'unit': 'رغيف', 'description': 'خبز أبيض عادي', 'created_date': datetime.now()},
                {'product_id': 2, 'name': 'خبز أسمر', 'category': 'خبز', 'cost_price': 18, 'selling_price': 30, 'unit': 'رغيف', 'description': 'خبز أسمر صحي', 'created_date': datetime.now()},
                {'product_id': 3, 'name': 'خبز الشعير', 'category': 'خبز', 'cost_price': 20, 'selling_price': 35, 'unit': 'رغيف', 'description': 'خبز الشعير الصحي', 'created_date': datetime.now()},
                {'product_id': 4, 'name': 'باغيت', 'category': 'خبز', 'cost_price': 25, 'selling_price': 40, 'unit': 'قطعة', 'description': 'خبز باغيت فرنسي', 'created_date': datetime.now()},
            ]
            self.products_df = pd.DataFrame(default_products)
            self.save_products()
        
        # ملف المبيعات
        if os.path.exists(self.sales_file):
            self.sales_df = pd.read_excel(self.sales_file)
        else:
            self.sales_df = pd.DataFrame(columns=[
                'sale_id', 'product_id', 'product_name', 'quantity', 'unit_price', 
                'total_price', 'cost_price', 'profit', 'sale_date', 'customer_name'
            ])
            self.save_sales()
        
        # ملف المخزون
        if os.path.exists(self.inventory_file):
            self.inventory_df = pd.read_excel(self.inventory_file)
        else:
            self.inventory_df = pd.DataFrame(columns=[
                'product_id', 'product_name', 'current_stock', 'min_stock', 
                'max_stock', 'last_updated'
            ])
            # إضافة مخزون افتراضي
            default_inventory = [
                {'product_id': 1, 'product_name': 'خبز أبيض', 'current_stock': 100, 'min_stock': 20, 'max_stock': 200, 'last_updated': datetime.now()},
                {'product_id': 2, 'product_name': 'خبز أسمر', 'current_stock': 80, 'min_stock': 15, 'max_stock': 150, 'last_updated': datetime.now()},
                {'product_id': 3, 'product_name': 'خبز الشعير', 'current_stock': 60, 'min_stock': 10, 'max_stock': 100, 'last_updated': datetime.now()},
                {'product_id': 4, 'product_name': 'باغيت', 'current_stock': 40, 'min_stock': 10, 'max_stock': 80, 'last_updated': datetime.now()},
            ]
            self.inventory_df = pd.DataFrame(default_inventory)
            self.save_inventory()
    
    def save_products(self):
        """حفظ بيانات المنتجات"""
        self.products_df.to_excel(self.products_file, index=False)
    
    def save_sales(self):
        """حفظ بيانات المبيعات"""
        self.sales_df.to_excel(self.sales_file, index=False)
    
    def save_inventory(self):
        """حفظ بيانات المخزون"""
        self.inventory_df.to_excel(self.inventory_file, index=False)
    
    def add_product(self, name, category, cost_price, selling_price, unit, description=""):
        """إضافة منتج جديد"""
        new_id = self.products_df['product_id'].max() + 1 if not self.products_df.empty else 1
        new_product = {
            'product_id': new_id,
            'name': name,
            'category': category,
            'cost_price': cost_price,
            'selling_price': selling_price,
            'unit': unit,
            'description': description,
            'created_date': datetime.now()
        }
        
        self.products_df = pd.concat([self.products_df, pd.DataFrame([new_product])], ignore_index=True)
        
        # إضافة المنتج للمخزون
        new_inventory = {
            'product_id': new_id,
            'product_name': name,
            'current_stock': 0,
            'min_stock': 10,
            'max_stock': 100,
            'last_updated': datetime.now()
        }
        self.inventory_df = pd.concat([self.inventory_df, pd.DataFrame([new_inventory])], ignore_index=True)
        
        self.save_products()
        self.save_inventory()
        return new_id
    
    def add_sale(self, product_id, quantity, customer_name=""):
        """إضافة عملية بيع"""
        product = self.products_df[self.products_df['product_id'] == product_id]
        if product.empty:
            return False, "المنتج غير موجود"
        
        product = product.iloc[0]
        
        # التحقق من المخزون
        inventory = self.inventory_df[self.inventory_df['product_id'] == product_id]
        if inventory.empty or inventory.iloc[0]['current_stock'] < quantity:
            return False, "المخزون غير كافي"
        
        # حساب السعر والربح
        unit_price = product['selling_price']
        total_price = unit_price * quantity
        cost_price = product['cost_price']
        profit = (unit_price - cost_price) * quantity
        
        # إضافة البيع
        new_sale_id = self.sales_df['sale_id'].max() + 1 if not self.sales_df.empty else 1
        new_sale = {
            'sale_id': new_sale_id,
            'product_id': product_id,
            'product_name': product['name'],
            'quantity': quantity,
            'unit_price': unit_price,
            'total_price': total_price,
            'cost_price': cost_price,
            'profit': profit,
            'sale_date': datetime.now(),
            'customer_name': customer_name
        }
        
        self.sales_df = pd.concat([self.sales_df, pd.DataFrame([new_sale])], ignore_index=True)
        
        # تحديث المخزون
        self.inventory_df.loc[self.inventory_df['product_id'] == product_id, 'current_stock'] -= quantity
        self.inventory_df.loc[self.inventory_df['product_id'] == product_id, 'last_updated'] = datetime.now()
        
        self.save_sales()
        self.save_inventory()
        return True, f"تم البيع بنجاح - المبلغ: {total_price} دج"
    
    def update_stock(self, product_id, new_stock):
        """تحديث المخزون"""
        if product_id in self.inventory_df['product_id'].values:
            self.inventory_df.loc[self.inventory_df['product_id'] == product_id, 'current_stock'] = new_stock
            self.inventory_df.loc[self.inventory_df['product_id'] == product_id, 'last_updated'] = datetime.now()
            self.save_inventory()
            return True
        return False
    
    def get_low_stock_products(self):
        """الحصول على المنتجات ذات المخزون المنخفض"""
        return self.inventory_df[self.inventory_df['current_stock'] <= self.inventory_df['min_stock']]
    
    def generate_daily_report(self, date=None):
        """إنشاء تقرير يومي"""
        if date is None:
            date = datetime.now().date()
        
        daily_sales = self.sales_df[pd.to_datetime(self.sales_df['sale_date']).dt.date == date]
        
        report = {
            'date': date,
            'total_sales': len(daily_sales),
            'total_revenue': daily_sales['total_price'].sum(),
            'total_profit': daily_sales['profit'].sum(),
            'best_selling_product': daily_sales.groupby('product_name')['quantity'].sum().idxmax() if not daily_sales.empty else "لا توجد مبيعات",
            'products_sold': daily_sales.groupby('product_name')['quantity'].sum().to_dict()
        }
        
        return report
    
    def generate_weekly_report(self, start_date=None):
        """إنشاء تقرير أسبوعي"""
        if start_date is None:
            start_date = datetime.now().date() - timedelta(days=7)
        
        end_date = start_date + timedelta(days=7)
        
        weekly_sales = self.sales_df[
            (pd.to_datetime(self.sales_df['sale_date']).dt.date >= start_date) &
            (pd.to_datetime(self.sales_df['sale_date']).dt.date < end_date)
        ]
        
        report = {
            'period': f"{start_date} إلى {end_date}",
            'total_sales': len(weekly_sales),
            'total_revenue': weekly_sales['total_price'].sum(),
            'total_profit': weekly_sales['profit'].sum(),
            'average_daily_sales': len(weekly_sales) / 7,
            'best_selling_product': weekly_sales.groupby('product_name')['quantity'].sum().idxmax() if not weekly_sales.empty else "لا توجد مبيعات",
            'daily_breakdown': weekly_sales.groupby(pd.to_datetime(weekly_sales['sale_date']).dt.date).agg({
                'total_price': 'sum',
                'profit': 'sum',
                'sale_id': 'count'
            }).to_dict()
        }
        
        return report
    
    def generate_monthly_report(self, year=None, month=None):
        """إنشاء تقرير شهري"""
        if year is None:
            year = datetime.now().year
        if month is None:
            month = datetime.now().month
        
        monthly_sales = self.sales_df[
            (pd.to_datetime(self.sales_df['sale_date']).dt.year == year) &
            (pd.to_datetime(self.sales_df['sale_date']).dt.month == month)
        ]
        
        report = {
            'period': f"{month}/{year}",
            'total_sales': len(monthly_sales),
            'total_revenue': monthly_sales['total_price'].sum(),
            'total_profit': monthly_sales['profit'].sum(),
            'average_daily_sales': len(monthly_sales) / 30,
            'best_selling_product': monthly_sales.groupby('product_name')['quantity'].sum().idxmax() if not monthly_sales.empty else "لا توجد مبيعات",
            'top_products': monthly_sales.groupby('product_name')['quantity'].sum().sort_values(ascending=False).head(5).to_dict(),
            'weekly_breakdown': monthly_sales.groupby(pd.to_datetime(monthly_sales['sale_date']).dt.isocalendar().week).agg({
                'total_price': 'sum',
                'profit': 'sum',
                'sale_id': 'count'
            }).to_dict()
        }
        
        return report

class BakeryGUI:
    def __init__(self):
        self.bakery = BakeryManager()
        self.root = tk.Tk()
        self.root.title("نظام إدارة المخبزة - bong")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')
        
        # إعداد الخط العربي
        self.arabic_font = ('Arial', 12)
        self.title_font = ('Arial', 16, 'bold')
        
        self.create_widgets()
    
    def create_widgets(self):
        """إنشاء واجهة المستخدم"""
        
        # شريط القوائم
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # قائمة المنتجات
        products_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="المنتجات", menu=products_menu)
        products_menu.add_command(label="عرض المنتجات", command=self.show_products)
        products_menu.add_command(label="إضافة منتج", command=self.add_product_dialog)
        
        # قائمة المبيعات
        sales_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="المبيعات", menu=sales_menu)
        sales_menu.add_command(label="بيع منتج", command=self.sell_product_dialog)
        sales_menu.add_command(label="عرض المبيعات", command=self.show_sales)
        
        # قائمة المخزون
        inventory_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="المخزون", menu=inventory_menu)
        inventory_menu.add_command(label="عرض المخزون", command=self.show_inventory)
        inventory_menu.add_command(label="تحديث المخزون", command=self.update_inventory_dialog)
        
        # قائمة التقارير
        reports_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="التقارير", menu=reports_menu)
        reports_menu.add_command(label="تقرير يومي", command=self.daily_report)
        reports_menu.add_command(label="تقرير أسبوعي", command=self.weekly_report)
        reports_menu.add_command(label="تقرير شهري", command=self.monthly_report)
        
        # الإطار الرئيسي
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # عنوان البرنامج
        title_label = tk.Label(main_frame, text="نظام إدارة المخبزة", 
                              font=self.title_font, bg='#f0f0f0')
        title_label.pack(pady=10)
        
        # إطار الأزرار الرئيسية
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(pady=20)
        
        # أزرار سريعة
        ttk.Button(buttons_frame, text="بيع سريع", 
                  command=self.quick_sale_dialog).grid(row=0, column=0, padx=10, pady=5)
        ttk.Button(buttons_frame, text="عرض المخزون", 
                  command=self.show_inventory).grid(row=0, column=1, padx=10, pady=5)
        ttk.Button(buttons_frame, text="تقرير اليوم", 
                  command=self.daily_report).grid(row=0, column=2, padx=10, pady=5)
        ttk.Button(buttons_frame, text="المنتجات المنخفضة", 
                  command=self.show_low_stock).grid(row=0, column=3, padx=10, pady=5)
        
        # إطار المعلومات السريعة
        info_frame = ttk.LabelFrame(main_frame, text="معلومات سريعة")
        info_frame.pack(fill=tk.X, pady=20)
        
        self.info_text = tk.Text(info_frame, height=10, font=self.arabic_font)
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # تحديث المعلومات السريعة
        self.update_quick_info()
    
    def update_quick_info(self):
        """تحديث المعلومات السريعة"""
        today_report = self.bakery.generate_daily_report()
        low_stock = self.bakery.get_low_stock_products()
        
        info_text = f"""
📊 تقرير اليوم ({today_report['date']}):
   • عدد المبيعات: {today_report['total_sales']}
   • إجمالي الإيرادات: {today_report['total_revenue']:.2f} دج
   • إجمالي الأرباح: {today_report['total_profit']:.2f} دج
   • المنتج الأكثر مبيعاً: {today_report['best_selling_product']}

⚠️  تنبيهات المخزون:
"""
        
        if not low_stock.empty:
            for _, product in low_stock.iterrows():
                info_text += f"   • {product['product_name']}: {product['current_stock']} (الحد الأدنى: {product['min_stock']})\n"
        else:
            info_text += "   • جميع المنتجات في المخزون كافية ✅\n"
        
        info_text += f"\n📦 إجمالي المنتجات: {len(self.bakery.products_df)}"
        info_text += f"\n💰 إجمالي المبيعات هذا الشهر: {len(self.bakery.sales_df[pd.to_datetime(self.bakery.sales_df['sale_date']).dt.month == datetime.now().month])}"
        
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(1.0, info_text)
    
    def show_products(self):
        """عرض المنتجات"""
        products_window = tk.Toplevel(self.root)
        products_window.title("المنتجات")
        products_window.geometry("800x600")
        
        # جدول المنتجات
        columns = ('ID', 'الاسم', 'الفئة', 'سعر التكلفة', 'سعر البيع', 'الوحدة')
        tree = ttk.Treeview(products_window, columns=columns, show='headings')
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120)
        
        for _, product in self.bakery.products_df.iterrows():
            tree.insert('', tk.END, values=(
                product['product_id'], product['name'], product['category'],
                product['cost_price'], product['selling_price'], product['unit']
            ))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def add_product_dialog(self):
        """حوار إضافة منتج"""
        dialog = tk.Toplevel(self.root)
        dialog.title("إضافة منتج جديد")
        dialog.geometry("400x300")
        
        # حقول الإدخال
        tk.Label(dialog, text="اسم المنتج:", font=self.arabic_font).grid(row=0, column=0, padx=10, pady=5, sticky='e')
        name_entry = tk.Entry(dialog, font=self.arabic_font)
        name_entry.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="الفئة:", font=self.arabic_font).grid(row=1, column=0, padx=10, pady=5, sticky='e')
        category_entry = tk.Entry(dialog, font=self.arabic_font)
        category_entry.grid(row=1, column=1, padx=10, pady=5)
        category_entry.insert(0, "خبز")
        
        tk.Label(dialog, text="سعر التكلفة:", font=self.arabic_font).grid(row=2, column=0, padx=10, pady=5, sticky='e')
        cost_entry = tk.Entry(dialog, font=self.arabic_font)
        cost_entry.grid(row=2, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="سعر البيع:", font=self.arabic_font).grid(row=3, column=0, padx=10, pady=5, sticky='e')
        price_entry = tk.Entry(dialog, font=self.arabic_font)
        price_entry.grid(row=3, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="الوحدة:", font=self.arabic_font).grid(row=4, column=0, padx=10, pady=5, sticky='e')
        unit_entry = tk.Entry(dialog, font=self.arabic_font)
        unit_entry.grid(row=4, column=1, padx=10, pady=5)
        unit_entry.insert(0, "رغيف")
        
        def save_product():
            try:
                name = name_entry.get()
                category = category_entry.get()
                cost_price = float(cost_entry.get())
                selling_price = float(price_entry.get())
                unit = unit_entry.get()
                
                if name and category and cost_price and selling_price and unit:
                    product_id = self.bakery.add_product(name, category, cost_price, selling_price, unit)
                    messagebox.showinfo("نجح", f"تم إضافة المنتج بنجاح - رقم المنتج: {product_id}")
                    dialog.destroy()
                    self.update_quick_info()
                else:
                    messagebox.showerror("خطأ", "يرجى ملء جميع الحقول")
            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال أرقام صحيحة للأسعار")
        
        ttk.Button(dialog, text="حفظ", command=save_product).grid(row=5, column=0, columnspan=2, pady=20)
    
    def quick_sale_dialog(self):
        """حوار البيع السريع"""
        dialog = tk.Toplevel(self.root)
        dialog.title("بيع سريع")
        dialog.geometry("400x200")
        
        tk.Label(dialog, text="المنتج:", font=self.arabic_font).grid(row=0, column=0, padx=10, pady=5, sticky='e')
        product_var = tk.StringVar()
        product_combo = ttk.Combobox(dialog, textvariable=product_var, font=self.arabic_font)
        product_combo['values'] = [f"{row['product_id']} - {row['name']}" for _, row in self.bakery.products_df.iterrows()]
        product_combo.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="الكمية:", font=self.arabic_font).grid(row=1, column=0, padx=10, pady=5, sticky='e')
        quantity_entry = tk.Entry(dialog, font=self.arabic_font)
        quantity_entry.grid(row=1, column=1, padx=10, pady=5)
        
        tk.Label(dialog, text="اسم العميل (اختياري):", font=self.arabic_font).grid(row=2, column=0, padx=10, pady=5, sticky='e')
        customer_entry = tk.Entry(dialog, font=self.arabic_font)
        customer_entry.grid(row=2, column=1, padx=10, pady=5)
        
        def process_sale():
            try:
                product_selection = product_var.get()
                if not product_selection:
                    messagebox.showerror("خطأ", "يرجى اختيار منتج")
                    return
                
                product_id = int(product_selection.split(' - ')[0])
                quantity = int(quantity_entry.get())
                customer_name = customer_entry.get()
                
                success, message = self.bakery.add_sale(product_id, quantity, customer_name)
                
                if success:
                    messagebox.showinfo("نجح", message)
                    dialog.destroy()
                    self.update_quick_info()
                else:
                    messagebox.showerror("خطأ", message)
                    
            except ValueError:
                messagebox.showerror("خطأ", "يرجى إدخال كمية صحيحة")
        
        ttk.Button(dialog, text="بيع", command=process_sale).grid(row=3, column=0, columnspan=2, pady=20)
    
    def show_inventory(self):
        """عرض المخزون"""
        inventory_window = tk.Toplevel(self.root)
        inventory_window.title("المخزون")
        inventory_window.geometry("800x600")
        
        columns = ('ID', 'المنتج', 'المخزون الحالي', 'الحد الأدنى', 'الحد الأقصى', 'آخر تحديث')
        tree = ttk.Treeview(inventory_window, columns=columns, show='headings')
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120)
        
        for _, item in self.bakery.inventory_df.iterrows():
            # تلوين المنتجات ذات المخزون المنخفض
            tags = ('low_stock',) if item['current_stock'] <= item['min_stock'] else ()
            
            tree.insert('', tk.END, values=(
                item['product_id'], item['product_name'], item['current_stock'],
                item['min_stock'], item['max_stock'], 
                pd.to_datetime(item['last_updated']).strftime('%Y-%m-%d %H:%M')
            ), tags=tags)
        
        tree.tag_configure('low_stock', background='#ffcccc')
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def show_low_stock(self):
        """عرض المنتجات ذات المخزون المنخفض"""
        low_stock = self.bakery.get_low_stock_products()
        
        if low_stock.empty:
            messagebox.showinfo("المخزون", "جميع المنتجات في المخزون كافية!")
            return
        
        low_stock_window = tk.Toplevel(self.root)
        low_stock_window.title("تنبيه: مخزون منخفض")
        low_stock_window.geometry("600x400")
        
        tk.Label(low_stock_window, text="⚠️ المنتجات التي تحتاج إعادة تموين:", 
                font=self.title_font, fg='red').pack(pady=10)
        
        columns = ('المنتج', 'المخزون الحالي', 'الحد الأدنى')
        tree = ttk.Treeview(low_stock_window, columns=columns, show='headings')
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=150)
        
        for _, item in low_stock.iterrows():
            tree.insert('', tk.END, values=(
                item['product_name'], item['current_stock'], item['min_stock']
            ))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def daily_report(self):
        """عرض التقرير اليومي"""
        report = self.bakery.generate_daily_report()
        
        report_window = tk.Toplevel(self.root)
        report_window.title("التقرير اليومي")
        report_window.geometry("600x500")
        
        report_text = f"""
📊 التقرير اليومي - {report['date']}

💰 الإيرادات والأرباح:
   • إجمالي الإيرادات: {report['total_revenue']:.2f} دج
   • إجمالي الأرباح: {report['total_profit']:.2f} دج
   • عدد المبيعات: {report['total_sales']}

🏆 أفضل المنتجات:
   • المنتج الأكثر مبيعاً: {report['best_selling_product']}

📦 تفصيل المبيعات:
"""
        
        for product, quantity in report['products_sold'].items():
            report_text += f"   • {product}: {quantity}\n"
        
        text_widget = tk.Text(report_window, font=self.arabic_font)
        text_widget.insert(1.0, report_text)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def weekly_report(self):
        """عرض التقرير الأسبوعي"""
        report = self.bakery.generate_weekly_report()
        
        report_window = tk.Toplevel(self.root)
        report_window.title("التقرير الأسبوعي")
        report_window.geometry("700x600")
        
        report_text = f"""
📊 التقرير الأسبوعي - {report['period']}

💰 الإيرادات والأرباح:
   • إجمالي الإيرادات: {report['total_revenue']:.2f} دج
   • إجمالي الأرباح: {report['total_profit']:.2f} دج
   • عدد المبيعات: {report['total_sales']}
   • متوسط المبيعات اليومية: {report['average_daily_sales']:.1f}

🏆 أفضل المنتجات:
   • المنتج الأكثر مبيعاً: {report['best_selling_product']}
"""
        
        text_widget = tk.Text(report_window, font=self.arabic_font)
        text_widget.insert(1.0, report_text)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def monthly_report(self):
        """عرض التقرير الشهري"""
        report = self.bakery.generate_monthly_report()
        
        report_window = tk.Toplevel(self.root)
        report_window.title("التقرير الشهري")
        report_window.geometry("800x700")
        
        report_text = f"""
📊 التقرير الشهري - {report['period']}

💰 الإيرادات والأرباح:
   • إجمالي الإيرادات: {report['total_revenue']:.2f} دج
   • إجمالي الأرباح: {report['total_profit']:.2f} دج
   • عدد المبيعات: {report['total_sales']}
   • متوسط المبيعات اليومية: {report['average_daily_sales']:.1f}

🏆 أفضل 5 منتجات:
"""
        
        for i, (product, quantity) in enumerate(report['top_products'].items(), 1):
            report_text += f"   {i}. {product}: {quantity}\n"
        
        text_widget = tk.Text(report_window, font=self.arabic_font)
        text_widget.insert(1.0, report_text)
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def run(self):
        """تشغيل البرنامج"""
        self.root.mainloop()

# واجهة سطر الأوامر
class BakeryCLI:
    def __init__(self):
        self.bakery = BakeryManager()
    
    def show_menu(self):
        """عرض القائمة الرئيسية"""
        print("\n" + "="*50)
        print("🥖 نظام إدارة المخبزة - bong")
        print("="*50)
        print("1. عرض المنتجات")
        print("2. إضافة منتج جديد")
        print("3. بيع منتج")
        print("4. عرض المخزون")
        print("5. تحديث المخزون")
        print("6. التقرير اليومي")
        print("7. التقرير الأسبوعي")
        print("8. التقرير الشهري")
        print("9. المنتجات ذات المخزون المنخفض")
        print("0. خروج")
        print("="*50)
    
    def run(self):
        """تشغيل واجهة سطر الأوامر"""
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
            elif choice == '0':
                print("شكراً لاستخدام نظام إدارة المخبزة!")
                break
            else:
                print("❌ اختيار غير صحيح!")
            
            input("\nاضغط Enter للمتابعة...")
    
    def show_products(self):
        """عرض المنتجات"""
        print("\n📦 قائمة المنتجات:")
        print("-" * 80)
        print(f"{'ID':<5} {'الاسم':<20} {'الفئة':<15} {'سعر التكلفة':<12} {'سعر البيع':<12} {'الوحدة':<10}")
        print("-" * 80)
        
        for _, product in self.bakery.products_df.iterrows():
            print(f"{product['product_id']:<5} {product['name']:<20} {product['category']:<15} "
                  f"{product['cost_price']:<12} {product['selling_price']:<12} {product['unit']:<10}")
    
    def add_product(self):
        """إضافة منتج جديد"""
        print("\n➕ إضافة منتج جديد:")
        name = input("اسم المنتج: ")
        category = input("الفئة (افتراضي: خبز): ") or "خبز"
        
        try:
            cost_price = float(input("سعر التكلفة: "))
            selling_price = float(input("سعر البيع: "))
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة للأسعار!")
            return
        
        unit = input("الوحدة (افتراضي: رغيف): ") or "رغيف"
        description = input("الوصف (اختياري): ")
        
        product_id = self.bakery.add_product(name, category, cost_price, selling_price, unit, description)
        print(f"✅ تم إضافة المنتج بنجاح - رقم المنتج: {product_id}")
    
    def sell_product(self):
        """بيع منتج"""
        print("\n💰 بيع منتج:")
        self.show_products()
        
        try:
            product_id = int(input("\nرقم المنتج: "))
            quantity = int(input("الكمية: "))
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة!")
            return
        
        customer_name = input("اسم العميل (اختياري): ")
        
        success, message = self.bakery.add_sale(product_id, quantity, customer_name)
        
        if success:
            print(f"✅ {message}")
        else:
            print(f"❌ {message}")
    
    def show_inventory(self):
        """عرض المخزون"""
        print("\n📦 المخزون الحالي:")
        print("-" * 90)
        print(f"{'ID':<5} {'المنتج':<20} {'المخزون':<10} {'الحد الأدنى':<12} {'الحد الأقصى':<12} {'آخر تحديث':<20}")
        print("-" * 90)
        
        for _, item in self.bakery.inventory_df.iterrows():
            status = "⚠️ " if item['current_stock'] <= item['min_stock'] else "✅ "
            print(f"{status}{item['product_id']:<4} {item['product_name']:<20} {item['current_stock']:<10} "
                  f"{item['min_stock']:<12} {item['max_stock']:<12} "
                  f"{pd.to_datetime(item['last_updated']).strftime('%Y-%m-%d %H:%M'):<20}")
    
    def update_inventory(self):
        """تحديث المخزون"""
        print("\n🔄 تحديث المخزون:")
        self.show_inventory()
        
        try:
            product_id = int(input("\nرقم المنتج: "))
            new_stock = int(input("المخزون الجديد: "))
        except ValueError:
            print("❌ يرجى إدخال أرقام صحيحة!")
            return
        
        if self.bakery.update_stock(product_id, new_stock):
            print("✅ تم تحديث المخزون بنجاح!")
        else:
            print("❌ المنتج غير موجود!")
    
    def daily_report(self):
        """التقرير اليومي"""
        report = self.bakery.generate_daily_report()
        
        print(f"\n📊 التقرير اليومي - {report['date']}")
        print("=" * 50)
        print(f"💰 إجمالي الإيرادات: {report['total_revenue']:.2f} دج")
        print(f"💰 إجمالي الأرباح: {report['total_profit']:.2f} دج")
        print(f"📦 عدد المبيعات: {report['total_sales']}")
        print(f"🏆 المنتج الأكثر مبيعاً: {report['best_selling_product']}")
        
        if report['products_sold']:
            print("\n📦 تفصيل المبيعات:")
            for product, quantity in report['products_sold'].items():
                print(f"   • {product}: {quantity}")
    
    def weekly_report(self):
        """التقرير الأسبوعي"""
        report = self.bakery.generate_weekly_report()
        
        print(f"\n📊 التقرير الأسبوعي - {report['period']}")
        print("=" * 50)
        print(f"💰 إجمالي الإيرادات: {report['total_revenue']:.2f} دج")
        print(f"💰 إجمالي الأرباح: {report['total_profit']:.2f} دج")
        print(f"📦 عدد المبيعات: {report['total_sales']}")
        print(f"📈 متوسط المبيعات اليومية: {report['average_daily_sales']:.1f}")
        print(f"🏆 المنتج الأكثر مبيعاً: {report['best_selling_product']}")
    
    def monthly_report(self):
        """التقرير الشهري"""
        report = self.bakery.generate_monthly_report()
        
        print(f"\n📊 التقرير الشهري - {report['period']}")
        print("=" * 50)
        print(f"💰 إجمالي الإيرادات: {report['total_revenue']:.2f} دج")
        print(f"💰 إجمالي الأرباح: {report['total_profit']:.2f} دج")
        print(f"📦 عدد المبيعات: {report['total_sales']}")
        print(f"📈 متوسط المبيعات اليومية: {report['average_daily_sales']:.1f}")
        
        if report['top_products']:
            print("\n🏆 أفضل 5 منتجات:")
            for i, (product, quantity) in enumerate(report['top_products'].items(), 1):
                print(f"   {i}. {product}: {quantity}")
    
    def show_low_stock(self):
        """عرض المنتجات ذات المخزون المنخفض"""
        low_stock = self.bakery.get_low_stock_products()
        
        if low_stock.empty:
            print("\n✅ جميع المنتجات في المخزون كافية!")
            return
        
        print("\n⚠️  تنبيه: المنتجات التي تحتاج إعادة تموين:")
        print("-" * 60)
        print(f"{'المنتج':<25} {'المخزون الحالي':<15} {'الحد الأدنى':<15}")
        print("-" * 60)
        
        for _, item in low_stock.iterrows():
            print(f"{item['product_name']:<25} {item['current_stock']:<15} {item['min_stock']:<15}")

def main():
    """الدالة الرئيسية"""
    print("🥖 مرحباً بك في نظام إدارة المخبزة - bong")
    print("اختر طريقة التشغيل:")
    print("1. واجهة رسومية (GUI)")
    print("2. سطر الأوامر (CLI)")
    
    choice = input("اختيارك (1 أو 2): ").strip()
    
    if choice == '1':
        try:
            app = BakeryGUI()
            app.run()
        except ImportError as e:
            print(f"❌ خطأ في تحميل الواجهة الرسومية: {e}")
            print("سيتم تشغيل واجهة سطر الأوامر بدلاً من ذلك...")
            cli = BakeryCLI()
            cli.run()
    elif choice == '2':
        cli = BakeryCLI()
        cli.run()
    else:
        print("❌ اختيار غير صحيح!")
        main()

if __name__ == "__main__":
    main()