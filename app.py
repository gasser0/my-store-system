import csv
import io
import json
from flask import Flask, render_template_string, request, session, redirect, url_for, Response, make_response, flash, get_flashed_messages, send_file
import sqlite3
from datetime import datetime, timedelta
import os
import urllib.parse

app = Flask(__name__)
app.secret_key = 'Garo_Ecom_GodMode_2026'
app.permanent_session_lifetime = timedelta(days=30)

# --- القاموس المترجم ---
STRINGS = {
    'en': {
        'dash': 'Dashboard', 'inv': 'Inventory', 'sales': 'Orders', 'cust': 'Customers',
        'set': 'Settings', 'log': 'Logout', 'rev': 'Expected Revenue', 'prof': 'Gross Profit',
        'net': 'Net Profit', 'exp_tab': 'Expenses', 'audit': 'Activity Log', 'back': 'BACK', 
        'add': 'Add', 'p_name': 'Product Name', 'cost': 'Cost', 'price': 'Price', 
        'qty': 'Qty', 'save': 'Save', 'search': 'Search...', 'action': 'Action',
        'client': 'Customer', 'phone': 'Phone', 'cash': 'New Walk-in',
        'date': 'Date', 'total': 'Total', 'item': 'Item', 'confirm': 'Create Order',
        'email': 'Email', 'addr': 'Address', 'exp': 'Export', 'sure': 'Are you sure?', 
        'revert': 'Cannot be undone!', 'success': 'Success.', 'inv_btn': 'Waybill', 
        'trend': 'Financial Trend', 'backup': 'Database Backup', 'barcode': 'Barcode', 
        'c_u': 'Staff User', 'c_p': 'Staff Pass', 'desc': 'Description', 
        'amount': 'Amount', 'logo': 'Logo URL', 'cogs': 'Cost of Goods', 
        'tot_exp': 'Total Expenses', 'discount': 'Discount', 'spent': 'Total Spent',
        'supp': 'Suppliers', 'purch': 'Purchases', 'company': 'Company', 'paid': 'Paid', 'due': 'Due',
        'inv_val': 'Inventory Value', 'profile': 'Profile', 'status': 'Status',
        'active': 'Active', 'vip': 'VIP', 'banned': 'Banned', 'ban_reason': 'Ban Reason',
        'orders': 'Orders', 'history': 'Order History', 'update': 'Update',
        'shipping': 'Shipping', 'pay_method': 'Payment', 'cod': 'COD', 
        'instapay': 'InstaPay', 'wallet': 'E-Wallet', 'transfer': 'Bank Transfer',
        'pending': 'Pending', 'shipped': 'Shipped', 'delivered': 'Delivered', 'returned': 'Returned',
        'promo': 'Promo Code', 'add_promo': 'Add Promo Code', 'pct': 'Discount %', 'bulk': 'Bulk Update Selected'
    },
    'ar': {
        'dash': 'الماليات', 'inv': 'المخزن', 'sales': 'الأوردرات', 'cust': 'العملاء',
        'set': 'الإعدادات', 'log': 'خروج', 'rev': 'الإيرادات المتوقعة', 'prof': 'الربح المبدئي',
        'net': 'الصافي الفعلي', 'exp_tab': 'المصروفات', 'audit': 'سجل النظام', 'back': 'رجوع', 
        'add': 'إضافة', 'p_name': 'اسم المنتج', 'cost': 'التكلفة', 'price': 'السعر', 
        'qty': 'الكمية', 'save': 'حفظ', 'search': 'بحث...', 'action': 'إجراء',
        'client': 'العميل', 'phone': 'الهاتف', 'cash': 'عميل جديد',
        'date': 'التاريخ', 'total': 'الإجمالي', 'item': 'السلعة', 'confirm': 'تأكيد الأوردر',
        'email': 'الإيميل', 'addr': 'العنوان', 'exp': 'تصدير', 'sure': 'تأكيد الحذف؟', 
        'revert': 'لا يمكن استرجاع البيانات.', 'success': 'تم بنجاح.', 'inv_btn': 'بوليصة', 
        'trend': 'مؤشر الأداء', 'backup': 'نسخة احتياطية', 'barcode': 'الباركود', 
        'c_u': 'يوزر الموظف', 'c_p': 'باسوورد الموظف', 'desc': 'التفاصيل', 
        'amount': 'المبلغ', 'logo': 'رابط اللوجو', 'cogs': 'تكلفة البضاعة', 
        'tot_exp': 'إجمالي المصروفات', 'discount': 'خصم (ج.م)', 'spent': 'إجمالي مشترياته',
        'supp': 'الموردين', 'purch': 'المشتريات', 'company': 'الشركة', 'paid': 'المدفوع', 'due': 'المتبقي',
        'inv_val': 'قيمة المخزن', 'profile': 'الملف', 'status': 'الحالة',
        'active': 'نشط', 'vip': 'VIP', 'banned': 'محظور', 'ban_reason': 'سبب الحظر',
        'orders': 'الطلبات', 'history': 'السجل', 'update': 'تحديث',
        'shipping': 'الشحن', 'pay_method': 'الدفع', 'cod': 'عند الاستلام', 
        'instapay': 'انستاباي', 'wallet': 'محفظة', 'transfer': 'تحويل بنكي',
        'pending': 'قيد التجهيز ⏳', 'shipped': 'تم الشحن 🚚', 'delivered': 'تم التسليم ✅', 'returned': 'مرتجع ❌',
        'promo': 'برومو كود', 'add_promo': 'إضافة كود خصم', 'pct': 'نسبة الخصم %', 'bulk': 'تحديث المحدد'
    }
}

def init_db():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, cost REAL, price REAL, qty INTEGER DEFAULT 0, barcode TEXT DEFAULT "")')
    c.execute('CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, email TEXT, address TEXT, status TEXT DEFAULT "Active", ban_reason TEXT DEFAULT "")')
    c.execute('CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, p_id INTEGER, c_id INTEGER DEFAULT 0, q INTEGER, total REAL, profit REAL, date TEXT, discount REAL DEFAULT 0, shipping REAL DEFAULT 0, pay_method TEXT DEFAULT "COD", order_status TEXT DEFAULT "Delivered")')
    c.execute('CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, desc TEXT, amount REAL, date TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS suppliers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, company TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS purchases (id INTEGER PRIMARY KEY AUTOINCREMENT, s_id INTEGER, p_id INTEGER, q INTEGER, total REAL, paid REAL, date TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS promos (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT, pct REAL)')
    c.execute('CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY, store_name TEXT, lang TEXT, u TEXT, p TEXT, c_u TEXT DEFAULT "cashier", c_p TEXT DEFAULT "123", logo_url TEXT DEFAULT "")')
    
    try: c.execute('ALTER TABLE sales ADD COLUMN shipping REAL DEFAULT 0')
    except: pass
    try: c.execute('ALTER TABLE sales ADD COLUMN pay_method TEXT DEFAULT "COD"')
    except: pass
    try: c.execute('ALTER TABLE sales ADD COLUMN order_status TEXT DEFAULT "Delivered"')
    except: pass
    
    c.execute("UPDATE products SET cost = 0 WHERE cost = '' OR cost IS NULL")
    c.execute("UPDATE products SET price = 0 WHERE price = '' OR price IS NULL")
    c.execute("UPDATE products SET qty = 0 WHERE qty = '' OR qty IS NULL")

    if not c.execute('SELECT * FROM settings WHERE id=1').fetchone():
        c.execute('INSERT INTO settings (id, store_name, lang, u, p) VALUES (1, "GARO BRAND", "en", "admin", "123")')
    conn.commit(); conn.close()

init_db()

def get_conf():
    conn = sqlite3.connect('store.db')
    r = conn.execute("SELECT store_name, lang, u, p, c_u, c_p, IFNULL(logo_url, '') FROM settings WHERE id=1").fetchone()
    conn.close()
    return {'name': r[0], 'lang': r[1], 'u': r[2], 'p': r[3], 'c_u': r[4], 'c_p': r[5], 'logo': r[6], 'txt': STRINGS[r[1]]}

def get_head():
    c = get_conf(); t = c['txt']; role = session.get('role', 'cashier')
    rtl = 'direction: rtl; text-align: right;' if c['lang'] == 'ar' else ''
    
    nav_links = f'''
        <a href="/sales" class="{'active' if request.path=='/sales' else ''}"><i class="fa-solid fa-box-open"></i> {t['sales']}</a>
        <a href="/inventory" class="{'active' if request.path=='/inventory' else ''}"><i class="fa-solid fa-layer-group"></i> {t['inv']}</a>
        <a href="/customers" class="{'active' if request.path.startswith('/custom') else ''}"><i class="fa-solid fa-users"></i> {t['cust']}</a>
    '''
    if role == 'admin':
        nav_links = f'''<a href="/" class="{'active' if request.path=='/' else ''}"><i class="fa-solid fa-chart-pie"></i> {t['dash']}</a>''' + nav_links + f'''
        <a href="/purchases" class="{'active' if request.path=='/purchases' else ''}"><i class="fa-solid fa-cart-flatbed"></i> {t['purch']}</a>
        <a href="/suppliers" class="{'active' if request.path=='/suppliers' else ''}"><i class="fa-solid fa-truck-fast"></i> {t['supp']}</a>
        <a href="/expenses" class="{'active' if request.path=='/expenses' else ''}"><i class="fa-solid fa-money-bill-transfer"></i> {t['exp_tab']}</a>
        <a href="/settings" class="{'active' if request.path=='/settings' else ''}"><i class="fa-solid fa-sliders"></i></a>'''

    return f'''
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;800&family=Inter:wght@300;500;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    :root {{ --accent: #00ffcc; --bg: #090e17; --card: rgba(15, 23, 42, 0.7); --border: rgba(255, 255, 255, 0.05); --text: #f8fafc; }}
    body {{ font-family: 'Cairo', 'Inter', sans-serif; background: var(--bg); color: var(--text); margin: 0; padding-bottom: 50px; {rtl}; background-image: radial-gradient(circle at top right, rgba(0,255,204,0.03), transparent 40%); }}
    .nav {{ display: flex; gap: 10px; justify-content: center; padding: 25px 10px; flex-wrap: wrap; }}
    .nav a {{ color: #64748b; text-decoration: none; padding: 10px 18px; font-size:0.9rem; background: var(--card); border: 1px solid var(--border); border-radius: 12px; transition: all 0.3s ease; font-weight: 600; display: flex; align-items: center; gap: 8px; backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); }}
    .nav a:hover, .nav a.active {{ color: var(--accent); border-color: rgba(0, 255, 204, 0.3); background: rgba(0, 255, 204, 0.05); transform: translateY(-2px); }}
    .container {{ width: 95%; max-width: 1200px; margin: 0 auto; }}
    .glass-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 24px; padding: 30px; margin-bottom: 25px; box-shadow: 0 15px 35px rgba(0,0,0,0.2); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); }}
    .f-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 15px; align-items: end; }}
    input, select, textarea {{ background: rgba(0,0,0,0.2); border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; padding: 12px; color: white; outline: none; width: 100%; box-sizing: border-box; transition: 0.3s; font-family:inherit; }}
    input:focus, select:focus {{ border-color: var(--accent); background: rgba(0,0,0,0.4); box-shadow: 0 0 0 3px rgba(0,255,204,0.1); }}
    input[type=number]::-webkit-inner-spin-button, input[type=number]::-webkit-outer-spin-button {{ -webkit-appearance: none; margin: 0; }}
    input[type=number] {{ -moz-appearance: textfield; }}
    .btn-save {{ background: var(--accent); color: #090e17; border: none; padding: 12px; border-radius: 12px; font-weight: 800; cursor: pointer; text-transform: uppercase; letter-spacing: 1px; transition: 0.3s; }}
    .btn-save:hover {{ transform: translateY(-2px); box-shadow: 0 8px 20px rgba(0,255,204,0.2); }}
    .btn-exp {{ border: 1px solid var(--accent); color: var(--accent); padding: 10px 18px; border-radius: 12px; text-decoration: none; font-size: 0.85rem; font-weight: 600; display: inline-flex; align-items: center; gap: 8px; transition: 0.3s; cursor: pointer; }}
    .btn-exp:hover {{ background: var(--accent); color: var(--bg); }}
    .table-container {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: separate; border-spacing: 0; }}
    th {{ padding: 16px; color: #64748b; font-size: 0.75rem; border-bottom: 1px solid rgba(255,255,255,0.05); text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }}
    td {{ padding: 18px 16px; border-bottom: 1px solid rgba(255,255,255,0.02); text-align: center; font-size: 0.9rem; transition: 0.2s; }}
    tr:hover td {{ background: rgba(255,255,255,0.01); }}
    .search-box {{ position: relative; margin-bottom: 25px; }}
    .search-box i {{ position: absolute; {"right" if c['lang']=="ar" else "left"}: 18px; top: 16px; color: var(--accent); opacity: 0.7; }}
    .search-box input {{ padding-{"right" if c['lang']=="ar" else "left"}: 50px; }}
    .status-select {{ background: transparent; border: 1px solid rgba(255,255,255,0.1); color: #fff; padding: 6px 10px; border-radius: 8px; font-size: 0.8rem; cursor: pointer; }}
    .status-Pending {{ border-color: #fbbf24; color: #fbbf24; }}
    .status-Shipped {{ border-color: #3b82f6; color: #3b82f6; }}
    .status-Delivered {{ border-color: #10b981; color: #10b981; }}
    .status-Returned {{ border-color: #ef4444; color: #ef4444; text-decoration: line-through; }}
    .badge {{ padding: 6px 12px; border-radius: 50px; font-size: 0.75rem; font-weight: 800; letter-spacing: 1px; text-transform: uppercase; }}
    .badge-Active {{ background: rgba(16, 185, 129, 0.1); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.3); }}
    .badge-VIP {{ background: rgba(168, 85, 247, 0.1); color: #a855f7; border: 1px solid rgba(168, 85, 247, 0.3); }}
    .badge-Banned {{ background: rgba(239, 68, 68, 0.1); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.3); text-decoration: line-through; }}
    .action-btn {{ cursor: pointer; font-size: 1.1rem; opacity: 0.7; transition: 0.3s; margin: 0 8px; color: var(--text); text-decoration: none; display: inline-block; }}
    .action-btn:hover {{ opacity: 1; transform: scale(1.15); color: var(--accent); }}
    .del-btn {{ color: #ef4444; }} .del-btn:hover {{ color: #ef4444; transform: scale(1.15) rotate(5deg); }}
    .wa-btn {{ color: #25D366; }} .wa-btn:hover {{ color: #25D366; text-shadow: 0 0 10px rgba(37,211,102,0.5); }}
    .premium-alert {{ border: 1px solid rgba(255,255,255,0.05); border-radius: 24px !important; box-shadow: 0 20px 50px rgba(0,0,0,0.5) !important; background: rgba(15, 23, 42, 0.85) !important; backdrop-filter: blur(15px); -webkit-backdrop-filter: blur(15px); }}
    .swal2-backdrop-show {{ backdrop-filter: blur(10px); background: rgba(0,0,0,0.6) !important; }}
    .btn-danger-glow {{ background: rgba(239, 68, 68, 0.1) !important; color: #ef4444 !important; border: 1px solid rgba(239, 68, 68, 0.3) !important; border-radius: 12px !important; font-weight: 800 !important; letter-spacing: 1px; padding: 12px 28px !important; transition: 0.3s !important; }}
    .btn-danger-glow:hover {{ background: #ef4444 !important; color: #000 !important; box-shadow: 0 0 20px rgba(239, 68, 68, 0.4) !important; transform: translateY(-2px); }}
    .btn-cancel-outline {{ background: transparent !important; border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 12px !important; font-weight: 600 !important; padding: 12px 24px !important; color: #94a3b8 !important; transition: 0.3s !important; }}
</style>
<script>
    function confirmDel(url) {{
        Swal.fire({{
            title: '{t['sure']}', text: '{t['revert']}', icon: 'warning', showCancelButton: true, buttonsStyling: false,
            confirmButtonText: '<i class="fa-solid fa-trash-can" style="margin-right:5px;"></i> {"حذف" if c['lang']=="ar" else "Delete"}', 
            cancelButtonText: '{"إلغاء" if c['lang']=="ar" else "Cancel"}',
            customClass: {{ popup: 'premium-alert', confirmButton: 'btn-danger-glow', cancelButton: 'btn-cancel-outline' }}
        }}).then((result) => {{ if (result.isConfirmed) {{ location.href = url; }} }})
    }}
    function doSearch(val) {{ let q = val.toUpperCase(); document.querySelectorAll(".data-row").forEach(r => r.style.display = r.innerText.toUpperCase().includes(q) ? "" : "none"); }}
    function updateStatus(id, sel) {{ location.href = '/update_order_status/' + id + '/' + sel.value; }}
    function openWA(phone, id, name, total, status, store) {{
        let msg = `أهلاً يا ${{name}}،\nبنأكد معاك أوردر رقم #${{id}} من ${{store}}.\nالإجمالي: ${{total}} ج.م.\nحالة الأوردر دلوقتي: ${{status}}.\nشكراً لثقتك فينا!`;
        window.open('https://wa.me/' + phone + '?text=' + encodeURIComponent(msg), '_blank');
    }}
    function toggleSelectAll(source) {{
        let checkboxes = document.getElementsByName('order_ids');
        for(let i=0, n=checkboxes.length;i<n;i++) {{ checkboxes[i].checked = source.checked; }}
    }}
</script>
<div class="nav">{nav_links} <a href="/logout" style="color:#ef4444"><i class="fa-solid fa-power-off"></i></a></div>
'''

def flash_toast():
    return f'''{{% with messages = get_flashed_messages(with_categories=true) %}}{{% if messages %}}<script>
        let icon = '{{{{ messages[0][0] }}}}' === 'error' ? 'error' : 'success';
        let color = icon === 'error' ? '#ef4444' : '#00ffcc';
        Swal.fire({{toast: true, position: 'top-end', showConfirmButton: false, timer: 4000, icon: icon, title: '{{{{ messages[0][1] }}}}', background: '#0f172a', color: color, iconColor: color}});
    </script>{{% endif %}}{{% endwith %}}'''

@app.route('/')
def dashboard():
    if 'u' not in session: return redirect('/login')
    if session.get('role') != 'admin': return redirect('/sales')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    rev = conn.execute("SELECT SUM(total) FROM sales WHERE order_status != 'Returned'").fetchone()[0] or 0
    gross_prof = conn.execute("SELECT SUM(profit) FROM sales WHERE order_status != 'Returned'").fetchone()[0] or 0
    cogs = rev - gross_prof
    tot_exp = conn.execute("SELECT SUM(amount) FROM expenses").fetchone()[0] or 0
    net_prof = gross_prof - tot_exp 
    inv_val = conn.execute("SELECT SUM(qty * cost) FROM products").fetchone()[0] or 0
    dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
    chart_data = [conn.execute("SELECT SUM(total) FROM sales WHERE date LIKE ? AND order_status != 'Returned'", (f"{d}%",)).fetchone()[0] or 0 for d in dates]
    conn.close()
    return render_template_string(get_head() + flash_toast() + f'''
    <div class="container">
        <div class="glass-card" style="text-align:center; border-color: var(--accent); position:relative; overflow:hidden; padding: 40px;">
            <div style="position:absolute; top:-20px; left:-20px; opacity:0.05; font-size:10rem;"><i class="fa-solid fa-wallet"></i></div>
            <p style="color:var(--accent); font-size:1rem; font-weight:800; letter-spacing:2px; text-transform:uppercase; margin:0;">{t['net']}</p>
            <h1 style="color:#f8fafc; font-size:4rem; font-weight:900; margin:10px 0; text-shadow: 0 0 20px rgba(0,255,204,0.3);">{net_prof:,.0f} <span style="font-size:1.5rem; color:#64748b;">EGP</span></h1>
        </div>
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:15px; margin-bottom:25px;">
            <div class="glass-card" style="text-align:center; padding:20px;"><p style="color:#64748b; font-size:0.8rem; font-weight:600; text-transform:uppercase; margin:0;">{t['rev']}</p><h2 style="color:#3b82f6; margin:10px 0;">{rev:,.0f}</h2></div>
            <div class="glass-card" style="text-align:center; padding:20px;"><p style="color:#64748b; font-size:0.8rem; font-weight:600; text-transform:uppercase; margin:0;">{t['inv_val']} <i class="fa-solid fa-boxes-stacked" style="color:#a855f7;"></i></p><h2 style="color:#a855f7; margin:10px 0;">{inv_val:,.0f}</h2></div>
            <div class="glass-card" style="text-align:center; padding:20px;"><p style="color:#64748b; font-size:0.8rem; font-weight:600; text-transform:uppercase; margin:0;">{t['cogs']} <i class="fa-solid fa-arrow-trend-down" style="color:#fbbf24;"></i></p><h2 style="color:#fbbf24; margin:10px 0;">{cogs:,.0f}</h2></div>
            <div class="glass-card" style="text-align:center; padding:20px;"><p style="color:#64748b; font-size:0.8rem; font-weight:600; text-transform:uppercase; margin:0;">{t['tot_exp']} <i class="fa-solid fa-arrow-trend-down" style="color:#ef4444;"></i></p><h2 style="color:#ef4444; margin:10px 0;">{tot_exp:,.0f}</h2></div>
        </div>
        <div class="glass-card"><h5 style="margin-top:0; color:#94a3b8;"><i class="fa-solid fa-chart-area"></i> {t['trend']}</h5><canvas id="salesChart" style="max-height: 250px;"></canvas></div>
    </div>
    <script>
        const ctx = document.getElementById('salesChart').getContext('2d');
        const grad = ctx.createLinearGradient(0, 0, 0, 300); grad.addColorStop(0, 'rgba(0, 255, 204, 0.4)'); grad.addColorStop(1, 'rgba(0, 255, 204, 0.0)');
        new Chart(ctx, {{ type: 'line', data: {{ labels: {json.dumps([d[5:] for d in dates])}, datasets: [{{ data: {json.dumps(chart_data)}, borderColor: '#00ffcc', borderWidth: 3, tension: 0.4, fill: true, backgroundColor: grad, pointBackgroundColor: '#090e17', pointBorderColor: '#00ffcc', pointRadius: 4 }}] }}, options: {{ plugins: {{ legend: {{ display: false }} }}, scales: {{ x: {{ grid: {{ display: false }} }}, y: {{ grid: {{ color: 'rgba(255,255,255,0.05)' }}, beginAtZero: true }} }} }} }});
    </script>
    ''')

@app.route('/update_order_status/<int:id>/<status>')
def update_order_status(id, status):
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    order = conn.execute("SELECT p_id, q, order_status FROM sales WHERE id=?", (id,)).fetchone()
    if order:
        old_status = order[2]
        if status == 'Returned' and old_status != 'Returned': conn.execute("UPDATE products SET qty = qty + ? WHERE id = ?", (order[1], order[0]))
        elif old_status == 'Returned' and status != 'Returned': conn.execute("UPDATE products SET qty = qty - ? WHERE id = ?", (order[1], order[0]))
        conn.execute("UPDATE sales SET order_status=? WHERE id=?", (status, id))
        conn.commit(); flash(t['success'], 'success')
    conn.close(); return redirect(url_for('sales'))

@app.route('/bulk_update', methods=['POST'])
def bulk_update():
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    new_status = request.form.get('bulk_status')
    order_ids = request.form.getlist('order_ids')
    if new_status and order_ids:
        for oid in order_ids:
            order = conn.execute("SELECT p_id, q, order_status FROM sales WHERE id=?", (oid,)).fetchone()
            if order:
                old_status = order[2]
                if new_status == 'Returned' and old_status != 'Returned': conn.execute("UPDATE products SET qty = qty + ? WHERE id = ?", (order[1], order[0]))
                elif old_status == 'Returned' and new_status != 'Returned': conn.execute("UPDATE products SET qty = qty - ? WHERE id = ?", (order[1], order[0]))
                conn.execute("UPDATE sales SET order_status=? WHERE id=?", (new_status, oid))
        conn.commit(); flash(f"{len(order_ids)} orders updated!", 'success')
    conn.close(); return redirect(url_for('sales'))

@app.route('/sales', methods=['GET', 'POST'])
def sales():
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; role = session.get('role'); conn = sqlite3.connect('store.db')
    
    if request.method == 'POST':
        p_id, q, c_id = int(request.form['p_id']), int(request.form['q']), int(request.form['c_id'])
        disc = float(request.form.get('disc') or 0.0)
        shipping = float(request.form.get('shipping') or 0.0)
        pay_method = request.form.get('pay_method', 'COD')
        
        if c_id != 0:
            cust_check = conn.execute("SELECT status, ban_reason FROM customers WHERE id=?", (c_id,)).fetchone()
            if cust_check and cust_check[0] == 'Banned':
                flash(t['banned_msg'] + cust_check[1], 'error')
                return redirect(url_for('sales'))
        
        p = conn.execute("SELECT price, cost, qty FROM products WHERE id=?", (p_id,)).fetchone()
        if p and p[2] >= q:
            tot = (q * p[0]) - disc + shipping
            prof = (tot - shipping) - (q * p[1])
            conn.execute("INSERT INTO sales (p_id, c_id, q, total, profit, date, discount, shipping, pay_method, order_status) VALUES (?,?,?,?,?,?,?,?,?,?)", 
                         (p_id, c_id, q, tot, prof, datetime.now().strftime("%Y-%m-%d %H:%M"), disc, shipping, pay_method, 'Pending'))
            conn.execute("UPDATE products SET qty = qty - ? WHERE id = ?", (q, p_id)); conn.commit()
            flash(t['success'], 'success'); return redirect(url_for('sales'))
    
    items = conn.execute("SELECT sales.id, products.name, IFNULL(customers.name, ?), sales.total, sales.date, sales.order_status, sales.pay_method, IFNULL(customers.phone, '') FROM sales LEFT JOIN products ON sales.p_id = products.id LEFT JOIN customers ON sales.c_id = customers.id ORDER BY sales.id DESC LIMIT 100", (t['cash'],)).fetchall()
    prods = conn.execute("SELECT id, name, qty, barcode, price FROM products WHERE qty > 0").fetchall()
    custs = conn.execute("SELECT id, name, status FROM customers").fetchall()
    promos = conn.execute("SELECT code, pct FROM promos").fetchall()
    conn.close()
    
    promos_js = json.dumps({p[0].upper(): p[1] for p in promos})
    store_name_safe = c['name'].replace("'", "\\'")

    trs = []
    for s in items:
        status_tr = t[s[5].lower()].replace("'", "\\'")
        wa_btn = f"<a href='javascript:void(0)' onclick=\"openWA('{s[7]}', '{s[0]}', '{s[2]}', '{s[3]}', '{status_tr}', '{store_name_safe}')\" class='action-btn wa-btn' title='WhatsApp'><i class='fa-brands fa-whatsapp'></i></a>" if s[7] else ""
        del_btn = f" <i class='fa-solid fa-trash-can del-btn action-btn' onclick='confirmDel(\"/del/sale/{s[0]}\")'></i>" if role == 'admin' else ""
        
        row = f"""<tr class='data-row'>
            <td><input type="checkbox" name="order_ids" value="{s[0]}"></td>
            <td><span style='color:#94a3b8;font-size:0.8rem;'>{s[4]}</span></td>
            <td style='font-weight:600;'>{s[1]}</td>
            <td>{s[2]}</td>
            <td style='color:var(--accent); font-weight:700;'>{s[3]:,.2f}</td>
            <td>
                <select class='status-select status-{s[5]}' onchange='updateStatus({s[0]}, this)'>
                    <option value='Pending' {'selected' if s[5]=='Pending' else ''}>{t['pending']}</option>
                    <option value='Shipped' {'selected' if s[5]=='Shipped' else ''}>{t['shipped']}</option>
                    <option value='Delivered' {'selected' if s[5]=='Delivered' else ''}>{t['delivered']}</option>
                    <option value='Returned' {'selected' if s[5]=='Returned' else ''}>{t['returned']}</option>
                </select>
            </td>
            <td>
                {wa_btn}
                <a href='/waybill/{s[0]}' target='_blank' class='action-btn' title='{t['inv_btn']}'><i class='fa-solid fa-file-invoice'></i></a>
                {del_btn}
            </td>
        </tr>"""
        trs.append(row)
    rows_html = "".join(trs)

    return render_template_string(get_head() + flash_toast() + f'''
    <div class="container">
        <div class="glass-card" style="border: 1px solid var(--accent); background: rgba(0,255,204,0.02);">
            <div style="margin-bottom:15px; display:flex; justify-content:space-between; align-items:center;">
                <div><i class="fa-solid fa-box-open" style="color:var(--accent);"></i> <span style="color:#f8fafc; font-weight:800; letter-spacing:1px;">NEW ORDER</span></div>
                <input type="text" id="barcodeInput" placeholder="Scan Barcode..." style="width:200px; padding:8px 15px; font-size:0.9rem;" autofocus>
            </div>
            <form method="POST" class="f-grid" id="saleForm">
                <div><small style="color:#64748b;">{t['item']}</small><select name="p_id" id="pSelect" onchange="calcPromo()">{"".join([f'<option value="{p[0]}" data-price="{p[4]}" data-code="{p[3]}">{p[1]} ({p[4]} EGP)</option>' for p in prods])}</select></div>
                <div><small style="color:#64748b;">{t['client']}</small><select name="c_id"><option value="0">{t['cash']}</option>{"".join([f'<option value="{cu[0]}">{cu[1]} {"[BANNED]" if cu[2]=="Banned" else ""}</option>' for cu in custs])}</select></div>
                <div><small style="color:#64748b;">{t['qty']}</small><input name="q" type="number" value="1" min="1" id="qtyInput" onchange="calcPromo()"></div>
                <div><small style="color:#64748b;">{t['promo']}</small><input type="text" id="promoInput" onkeyup="calcPromo()" placeholder="Code..."></div>
                <div><small style="color:#64748b;">{t['discount']}</small><input name="disc" id="discInput" type="number" step="0.01" value="0"></div>
                <div><small style="color:#64748b;">{t['shipping']}</small><input name="shipping" type="number" step="0.01" value="0"></div>
                <div><small style="color:#64748b;">{t['pay_method']}</small>
                    <select name="pay_method"><option value="COD">{t['cod']}</option><option value="InstaPay">{t['instapay']}</option><option value="Wallet">{t['wallet']}</option><option value="Transfer">{t['transfer']}</option></select></div>
                <button class="btn-save" id="submitSale" style="grid-column: 1 / -1;"><i class="fa-solid fa-bolt"></i> {t['confirm']}</button>
            </form>
        </div>
        <script>
            const promos = {promos_js};
            function calcPromo() {{
                let sel = document.getElementById('pSelect');
                let price = parseFloat(sel.options[sel.selectedIndex].getAttribute('data-price') || 0);
                let qty = parseFloat(document.getElementById('qtyInput').value || 1);
                let code = document.getElementById('promoInput').value.toUpperCase();
                let discInput = document.getElementById('discInput');
                if (promos[code]) {{
                    let discountAmount = (price * qty) * (promos[code] / 100);
                    discInput.value = discountAmount.toFixed(2);
                }} else {{ if(document.getElementById('promoInput').value !== "") discInput.value = 0; }}
            }}
        </script>
        
        <div class="glass-card">
            <div style="display:flex; justify-content:space-between; margin-bottom:15px;">
                <div class="search-box" style="margin:0; width:300px;"><i class="fa-solid fa-magnifying-glass"></i><input onkeyup="doSearch(this.value)" placeholder="{t['search']}"></div>
                <form action="/bulk_update" method="POST" style="display:flex; gap:10px;">
                    <select name="bulk_status" class="status-select" style="background:#1e293b;"><option value="Pending">{t['pending']}</option><option value="Shipped">{t['shipped']}</option><option value="Delivered">{t['delivered']}</option><option value="Returned">{t['returned']}</option></select>
                    <button class="btn-save" style="padding:8px 15px; font-size:0.8rem;">{t['bulk']}</button>
            </div>
            <div class="table-container"><table><tr><th><input type="checkbox" onclick="toggleSelectAll(this)"></th><th>{t['date']}</th><th>{t['item']}</th><th>{t['client']}</th><th>{t['total']}</th><th>{t['status']}</th><th>{t['action']}</th></tr>
            {rows_html}
            </table></form></div>
        </div>
    </div>
    ''')

@app.route('/waybill/<int:id>')
def waybill(id):
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    inv = conn.execute("SELECT sales.id, products.name, IFNULL(customers.name, 'Walk-in'), IFNULL(customers.phone, '-'), IFNULL(customers.address, '-'), sales.q, products.price, sales.total, sales.date, sales.discount, sales.shipping, sales.pay_method FROM sales LEFT JOIN products ON sales.p_id = products.id LEFT JOIN customers ON sales.c_id = customers.id WHERE sales.id=?", (id,)).fetchone()
    conn.close()
    logo_html = f'<img src="{c["logo"]}" style="max-height: 40px; object-fit: contain;">' if c['logo'] else f'<h2 style="margin:0;">{c["name"]}</h2>'
    return f'''<html><head><meta charset="UTF-8"><style>body {{ font-family: 'Inter', 'Cairo', sans-serif; background: #555; margin: 0; padding: 20px; display: flex; justify-content: center; }} .label {{ width: 105mm; min-height: 148mm; background: #fff; padding: 5mm; color: #000; box-sizing: border-box; position: relative; border: 2px solid #000; }} .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid #000; padding-bottom: 10px; margin-bottom: 15px; }} .barcode-box {{ text-align: right; }} .barcode-text {{ font-family: 'Courier New', monospace; font-size: 14px; font-weight: bold; letter-spacing: 2px; }} .section-title {{ font-size: 10px; text-transform: uppercase; color: #555; margin-bottom: 2px; letter-spacing: 1px; }} .ship-to {{ border: 2px solid #000; padding: 10px; margin-bottom: 15px; border-radius: 8px; }} .ship-to h3 {{ margin: 0 0 5px 0; font-size: 18px; text-transform: uppercase; }} .ship-to p {{ margin: 0; font-size: 14px; line-height: 1.4; font-weight: 600; }} .order-details {{ width: 100%; border-collapse: collapse; margin-bottom: 15px; }} .order-details th, .order-details td {{ border: 1px solid #000; padding: 8px; font-size: 12px; }} .order-details th {{ background: #f0f0f0; text-transform: uppercase; }} .cod-box {{ background: #000; color: #fff; text-align: center; padding: 15px; border-radius: 8px; }} .cod-box .amount {{ font-size: 28px; font-weight: 900; margin: 5px 0 0 0; }} .cod-box .method {{ font-size: 12px; opacity: 0.8; text-transform: uppercase; }} .footer {{ position: absolute; bottom: 5mm; left: 5mm; right: 5mm; text-align: center; font-size: 10px; border-top: 1px dashed #000; padding-top: 5px; }} @media print {{ body {{ background: #fff; padding: 0; }} .label {{ border: none; }} .no-print {{ display: none; }} }}</style></head><body onload="window.print()"><div class="label"><div class="header"><div>{logo_html}</div><div class="barcode-box"><div class="section-title">ORDER NO.</div><div class="barcode-text">*{inv[0]:06d}*</div></div></div><div class="section-title">DELIVER TO:</div><div class="ship-to"><h3>{inv[2]}</h3><p>Phone: {inv[3]}<br>Address: {inv[4]}</p></div><div class="section-title">PACKAGE CONTENTS:</div><table class="order-details"><tr><th>Qty</th><th>Item Description</th></tr><tr><td style="text-align:center; font-weight:bold; font-size:16px;">{inv[5]}</td><td>{inv[1]}</td></tr></table><div style="font-size:11px; margin-bottom:15px;"><strong>Item Price:</strong> {inv[6]} EGP<br><strong>Shipping Fee:</strong> +{inv[10]} EGP<br><strong>Discount:</strong> -{inv[9]} EGP</div><div class="cod-box"><div class="section-title" style="color:#aaa;">AMOUNT TO COLLECT</div><div class="amount">{inv[7]:,.0f} EGP</div><div class="method">{inv[11]}</div></div><div class="footer">Thank you for shopping with us! | Printed on: {datetime.now().strftime("%Y-%m-%d")}</div></div><div class="no-print" style="position:fixed; top:20px; right:20px;"><button onclick="window.close()" style="padding:15px 30px; background:#ef4444; color:#fff; border:none; font-weight:bold; cursor:pointer; font-size:1rem; border-radius:12px; box-shadow:0 10px 20px rgba(239,68,68,0.3);">CLOSE LABEL</button></div></body></html>'''

@app.route('/inventory', methods=['GET', 'POST'])
def inventory():
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; role = session.get('role'); conn = sqlite3.connect('store.db')
    if request.method == 'POST':
        cost, price, qty = float(request.form.get('c') or 0), float(request.form.get('p') or 0), int(request.form.get('q') or 0)
        conn.execute("INSERT INTO products (name, cost, price, qty, barcode) VALUES (?,?,?,?,?)", (request.form['n'], cost, price, qty, request.form.get('b', '')))
        conn.commit(); flash(t['success'], 'success'); return redirect(url_for('inventory'))
    
    items = conn.execute("SELECT id, name, cost, price, qty, IFNULL(barcode, '') FROM products ORDER BY id DESC").fetchall(); conn.close()
    
    trs = []
    for i in items:
        del_btn = f"<td><i class='fa-solid fa-trash-can del-btn action-btn' onclick='confirmDel(\"/del/prod/{i[0]}\")'></i></td>" if role == 'admin' else ""
        trs.append(f"<tr class='data-row {'low-stock' if i[4]<=5 else ''}'><td><small style='opacity:0.5'>{i[5]}</small></td><td>{i[1]}</td><td style='font-weight:700;'>{i[4]}</td><td style='color:var(--accent);'>{i[3]}</td><td>{i[2]}</td>{del_btn}</tr>")
    rows_html = "".join(trs)
    
    form_html = f'''<div class="glass-card"><form method="POST" class="f-grid"><div><small style="color:#64748b;">{t['barcode']}</small><input name="b" placeholder="Scan..."></div><div><small style="color:#64748b;">{t['p_name']}</small><input name="n" required></div><div><small style="color:#64748b;">{t['cost']}</small><input name="c" type="number" step="0.01"></div><div><small style="color:#64748b;">{t['price']}</small><input name="p" type="number" step="0.01" required></div><div><small style="color:#64748b;">{t['qty']}</small><input name="q" type="number" required></div><button class="btn-save">{t['add']}</button></form></div>''' if role == 'admin' else ''
    return render_template_string(get_head() + flash_toast() + f'''<div class="container">{form_html}<div class="glass-card"><div class="search-box"><i class="fa-solid fa-magnifying-glass"></i><input onkeyup="doSearch(this.value)" placeholder="{t['search']}"></div><div class="table-container"><table><tr><th>{t['barcode']}</th><th>{t['item']}</th><th>{t['qty']}</th><th>{t['price']}</th>{"<th>"+t['cost']+"</th><th>"+t['action']+"</th>" if role=='admin' else ""}</tr>{rows_html}</table></div></div></div>''')

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if session.get('role') != 'admin': return redirect('/')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    if request.method == 'POST':
        if 'add_promo' in request.form: conn.execute("INSERT INTO promos (code, pct) VALUES (?,?)", (request.form['code'].upper(), float(request.form['pct'] or 0)))
        else: conn.execute("UPDATE settings SET store_name=?, lang=?, u=?, p=?, c_u=?, c_p=?, logo_url=? WHERE id=1", (request.form['sn'], request.form['lang'], request.form['u'], request.form['p'], request.form['c_u'], request.form['c_p'], request.form['logo']))
        conn.commit(); flash(t['success'], 'success'); return redirect(url_for('settings'))
    promos = conn.execute("SELECT id, code, pct FROM promos").fetchall(); conn.close(); conf = get_conf()
    return render_template_string(get_head() + flash_toast() + f'''
    <div class="container"><div class="glass-card" style="max-width: 800px; margin: 0 auto;">
        <h3 style="margin-top:0; color:var(--accent);"><i class="fa-solid fa-sliders"></i> {t['set']}</h3>
        <form method="POST" class="f-grid" style="grid-template-columns: 1fr 1fr;">
            <div style="grid-column: span 2;"><small style="color:#64748b;">Store Name</small><input name="sn" value="{conf['name']}"></div>
            <div style="grid-column: span 2;"><small style="color:#64748b;">{t['logo']} (Imgur Link)</small><input name="logo" value="{conf['logo']}"></div>
            <div style="grid-column: span 2;"><small style="color:#64748b;">Language</small><select name="lang"><option value="en" {"selected" if conf['lang']=="en" else ""}>English</option><option value="ar" {"selected" if conf['lang']=="ar" else ""}>العربية</option></select></div>
            <div style="margin-top:15px; padding-top:15px; border-top:1px solid rgba(255,255,255,0.05); grid-column: span 2;"><h4 style="margin:0; color:#ef4444;"><i class="fa-solid fa-user-shield"></i> Admin Access</h4></div>
            <div><small style="color:#64748b;">Username</small><input name="u" value="{conf['u']}"></div><div><small style="color:#64748b;">Password</small><input name="p" value="{conf['p']}"></div>
            <div style="margin-top:15px; padding-top:15px; border-top:1px solid rgba(255,255,255,0.05); grid-column: span 2;"><h4 style="margin:0; color:#3b82f6;"><i class="fa-solid fa-truck-fast"></i> Staff Access</h4></div>
            <div><small style="color:#64748b;">User</small><input name="c_u" value="{conf['c_u']}"></div><div><small style="color:#64748b;">Pass</small><input name="c_p" value="{conf['c_p']}"></div>
            <button class="btn-save" style="margin-top:20px; grid-column: span 2;">{t['save']}</button>
        </form>
        <div style="margin-top:30px; padding-top:20px; border-top:1px solid rgba(255,255,255,0.05);">
            <h4 style="margin-top:0; color:#fbbf24;"><i class="fa-solid fa-ticket"></i> {t['promo']}</h4>
            <form method="POST" class="f-grid" style="grid-template-columns: 2fr 1fr auto;"><input type="hidden" name="add_promo" value="1"><div><small style="color:#64748b;">Code</small><input name="code" placeholder="WINTER20" required></div><div><small style="color:#64748b;">{t['pct']}</small><input name="pct" type="number" placeholder="20" required></div><button class="btn-save" style="background:#fbbf24; color:#000;">{t['add']}</button></form>
            <div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:15px;">{"".join([f"<span class='badge' style='background:rgba(251, 191, 36, 0.1); border:1px solid #fbbf24; color:#fbbf24;'>{p[1]} (-{p[2]}%) <a href='/del/promo/{p[0]}' style='color:#ef4444; margin-left:5px;'><i class='fa-solid fa-xmark'></i></a></span>" for p in promos])}</div>
        </div>
        <hr style="border:none; border-top:1px solid rgba(255,255,255,0.05); margin: 30px 0;">
        <a href="/export/sales" class="btn-exp"><i class="fa-solid fa-file-csv"></i> Export Orders</a> <a href="/export/inventory" class="btn-exp"><i class="fa-solid fa-file-csv"></i> Export Inventory</a> <a href="/backup" class="btn-exp" style="margin-left:10px; border-color:#ef4444; color:#ef4444;"><i class="fa-solid fa-database"></i> {t['backup']}</a>
    </div></div>''')

@app.route('/customers', methods=['GET', 'POST'])
def customers():
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; role = session.get('role'); conn = sqlite3.connect('store.db')
    if request.method == 'POST':
        conn.execute("INSERT INTO customers (name, phone, email, address) VALUES (?,?,?,?)", (request.form['n'], request.form['p'], request.form['e'], request.form['a'])); conn.commit(); flash(t['success'], 'success'); return redirect(url_for('customers'))
    items = conn.execute("SELECT c.id, c.name, c.phone, c.status, IFNULL(SUM(s.total), 0) FROM customers c LEFT JOIN sales s ON c.id = s.c_id AND s.order_status != 'Returned' GROUP BY c.id ORDER BY c.id DESC").fetchall(); conn.close()
    
    store_name_safe = c['name'].replace("'", "\\'")
    trs = []
    for cl in items:
        del_btn = f" <i class='fa-solid fa-trash-can del-btn action-btn' onclick='confirmDel(\"/del/cust/{cl[0]}\")'></i>" if role == 'admin' else ""
        wa_btn = f"<a href='javascript:void(0)' onclick=\"openWA('{cl[2]}', '', '{cl[1]}', '', '', '{store_name_safe}')\" class='action-btn wa-btn'><i class='fa-brands fa-whatsapp'></i></a>"
        trs.append(f"<tr class='data-row'><td style='font-weight:600;'>{cl[1]}</td><td>{cl[2]}</td><td><span class='badge badge-{cl[3]}'>{t[cl[3].lower()]}</span></td><td style='color:var(--accent); font-weight:800;'>{cl[4]:,.0f}</td><td>{wa_btn}<a href='/customer/{cl[0]}' class='action-btn'><i class='fa-solid fa-eye'></i></a>{del_btn}</td></tr>")
    rows_html = "".join(trs)

    return render_template_string(get_head() + flash_toast() + f'''<div class="container"><div class="glass-card"><form method="POST" class="f-grid"><div><small style="color:#64748b;">{t['client']}</small><input name="n" required></div><div><small style="color:#64748b;">{t['phone']}</small><input name="p"></div><div><small style="color:#64748b;">{t['email']}</small><input name="e"></div><div><small style="color:#64748b;">{t['addr']}</small><input name="a"></div><button class="btn-save">{t['add']}</button></form></div><div class="glass-card"><div class="search-box"><i class="fa-solid fa-magnifying-glass"></i><input onkeyup="doSearch(this.value)" placeholder="{t['search']}"></div><div class="table-container"><table><tr><th>{t['client']}</th><th>{t['phone']}</th><th>{t['status']}</th><th>{t['spent']}</th><th>{t['action']}</th></tr>{rows_html}</table></div></div></div>''')

@app.route('/customer/<int:id>', methods=['GET', 'POST'])
def customer_profile(id):
    if 'u' not in session: return redirect('/login')
    c = get_conf(); t = c['txt']; role = session.get('role'); conn = sqlite3.connect('store.db')
    if request.method == 'POST' and role == 'admin': conn.execute("UPDATE customers SET status=?, ban_reason=? WHERE id=?", (request.form['status'], request.form.get('reason', ''), id)); conn.commit(); flash(t['success'], 'success'); return redirect(url_for('customer_profile', id=id))
    cust = conn.execute("SELECT name, phone, email, address, status, ban_reason FROM customers WHERE id=?", (id,)).fetchone()
    if not cust: return redirect('/customers')
    hist = conn.execute("SELECT sales.date, products.name, sales.q, sales.total, sales.order_status FROM sales JOIN products ON sales.p_id = products.id WHERE sales.c_id=? ORDER BY sales.id DESC", (id,)).fetchall()
    tot_spent = sum([h[3] for h in hist if h[4] != 'Returned'])
    orders_count = len([h for h in hist if h[4] != 'Returned'])
    conn.close()
    
    trs = []
    for h in hist: trs.append(f"<tr><td><span style='color:#64748b;font-size:0.8rem;'>{h[0]}</span></td><td style='font-weight:600;'>{h[1]}</td><td>{h[2]}</td><td style='color:var(--accent); font-weight:700;'>{h[3]:,.2f}</td><td><small style='color:#94a3b8;'>{h[4]}</small></td></tr>")
    rows_html = "".join(trs)

    status_html = f'''<form method="POST" class="f-grid" style="margin-top:20px; padding-top:20px; border-top:1px solid rgba(255,255,255,0.05);"><div><small style="color:#64748b;">{t['status']}</small><select name="status" onchange="document.getElementById('ban_r').style.display = this.value === 'Banned' ? 'block' : 'none'"><option value="Active" {"selected" if cust[4]=='Active' else ""}>{t['active']}</option><option value="VIP" {"selected" if cust[4]=='VIP' else ""}>{t['vip']}</option><option value="Banned" {"selected" if cust[4]=='Banned' else ""}>{t['banned']}</option></select></div><div id="ban_r" style="display:{'block' if cust[4]=='Banned' else 'none'};"><small style="color:#ef4444;">{t['ban_reason']}</small><input name="reason" value="{cust[5]}" placeholder="Reason..." style="border-color:rgba(239, 68, 68, 0.5);"></div><button class="btn-save" style="background:#a855f7; color:#fff;">{t['update']}</button></form>''' if role == 'admin' else f'<div style="margin-top:20px;"><span class="badge badge-{cust[4]}">{t[cust[4].lower()]}</span></div>'
    return render_template_string(get_head() + flash_toast() + f'''<div class="container"><a href="/customers" class="editorial-back"><i class="fa-solid fa-{"arrow-right-long" if c['lang']=="ar" else "arrow-left-long"}"></i> {t['back']}</a><div class="glass-card" style="position:relative;"><div style="position:absolute; top:20px; right:20px;"><span class="badge badge-{cust[4]}">{t[cust[4].lower()]}</span></div><h2 style="margin-top:0; color:var(--accent);"><i class="fa-solid fa-user-tie"></i> {cust[0]}</h2><div style="display:flex; gap:30px; color:#94a3b8; font-size:0.9rem; margin-bottom:20px;"><span><i class="fa-solid fa-phone"></i> {cust[1]}</span><span><i class="fa-solid fa-envelope"></i> {cust[2]}</span><span><i class="fa-solid fa-location-dot"></i> {cust[3]}</span></div><div style="display:grid; grid-template-columns: 1fr 1fr; gap:15px;"><div style="background:rgba(0,0,0,0.2); padding:15px; border-radius:12px; border:1px solid rgba(255,255,255,0.05); text-align:center;"><p style="margin:0; color:#64748b; font-size:0.8rem; text-transform:uppercase;">{t['spent']}</p><h2 style="margin:5px 0 0 0; color:var(--accent);">{tot_spent:,.2f}</h2></div><div style="background:rgba(0,0,0,0.2); padding:15px; border-radius:12px; border:1px solid rgba(255,255,255,0.05); text-align:center;"><p style="margin:0; color:#64748b; font-size:0.8rem; text-transform:uppercase;">{t['orders']}</p><h2 style="margin:5px 0 0 0; color:#f8fafc;">{orders_count}</h2></div></div>{status_html}</div><div class="glass-card"><h4 style="margin-top:0; color:#94a3b8;"><i class="fa-solid fa-clock-rotate-left"></i> {t['history']}</h4><div class="table-container"><table><tr><th>{t['date']}</th><th>{t['item']}</th><th>{t['qty']}</th><th>{t['total']}</th><th>Status</th></tr>{rows_html}</table></div></div></div>''')

@app.route('/expenses', methods=['GET', 'POST'])
def expenses():
    if session.get('role') != 'admin': return redirect('/')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    if request.method == 'POST': conn.execute("INSERT INTO expenses (desc, amount, date) VALUES (?,?,?)", (request.form['d'], float(request.form.get('a') or 0), datetime.now().strftime("%Y-%m-%d %H:%M"))); conn.commit(); flash(t['success'], 'success'); return redirect(url_for('expenses'))
    items = conn.execute("SELECT * FROM expenses ORDER BY id DESC").fetchall(); conn.close()
    trs = []
    for i in items: trs.append(f"<tr class='data-row'><td><span style='color:#94a3b8;font-size:0.85rem;'>{i[3]}</span></td><td style='font-weight:600;'>{i[1]}</td><td style='color:#ef4444; font-weight:700;'>- {i[2]:,.2f}</td><td><i class='fa-solid fa-trash-can del-btn action-btn' onclick='confirmDel(\"/del/exp/{i[0]}\")'></i></td></tr>")
    rows_html = "".join(trs)
    return render_template_string(get_head() + flash_toast() + f'''<div class="container"><div class="glass-card"><form method="POST" class="f-grid" style="grid-template-columns: 2fr 1fr auto;"><div><small style="color:#64748b;">{t['desc']}</small><input name="d" required></div><div><small style="color:#64748b;">{t['amount']}</small><input name="a" type="number" step="0.01" required></div><button class="btn-save">{t['add']}</button></form></div><div class="glass-card"><div class="table-container"><table><tr><th>{t['date']}</th><th>{t['desc']}</th><th>{t['amount']}</th><th>{t['action']}</th></tr>{rows_html}</table></div></div></div>''')

@app.route('/purchases', methods=['GET', 'POST'])
def purchases():
    if session.get('role') != 'admin': return redirect('/')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    if request.method == 'POST':
        p_id, q = int(request.form['p_id']), int(request.form['q'] or 0)
        conn.execute("INSERT INTO purchases (s_id, p_id, q, total, paid, date) VALUES (?,?,?,?,?,?)", (request.form['s_id'], p_id, q, float(request.form.get('tot') or 0), float(request.form.get('paid') or 0), datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.execute("UPDATE products SET qty = qty + ? WHERE id = ?", (q, p_id)); conn.commit(); flash(t['success'], 'success'); return redirect(url_for('purchases'))
    items = conn.execute("SELECT purchases.id, suppliers.name, products.name, purchases.q, purchases.total, purchases.paid, purchases.date FROM purchases LEFT JOIN suppliers ON purchases.s_id = suppliers.id LEFT JOIN products ON purchases.p_id = products.id ORDER BY purchases.id DESC").fetchall()
    prods = conn.execute("SELECT id, name FROM products").fetchall(); supps = conn.execute("SELECT id, name FROM suppliers").fetchall(); conn.close()
    
    trs = []
    for i in items: trs.append(f"<tr><td><span style='color:#94a3b8;font-size:0.8rem;'>{i[6]}</span></td><td style='font-weight:600;'>{i[1]}</td><td>{i[2]}</td><td>{i[3]}</td><td>{i[4]}</td><td style='color:#10b981;'>{i[5]}</td><td style='color:#ef4444;'>{float(i[4])-float(i[5])}</td><td><i class='fa-solid fa-trash-can del-btn action-btn' onclick='confirmDel(\"/del/purch/{i[0]}\")'></i></td></tr>")
    rows_html = "".join(trs)
    return render_template_string(get_head() + flash_toast() + f'''<div class="container"><div class="glass-card"><form method="POST" class="f-grid"><div><small style="color:#64748b;">Supplier</small><select name="s_id">{"".join([f'<option value="{s[0]}">{s[1]}</option>' for s in supps])}</select></div><div><small style="color:#64748b;">{t['item']}</small><select name="p_id">{"".join([f'<option value="{p[0]}">{p[1]}</option>' for p in prods])}</select></div><div><small style="color:#64748b;">{t['qty']}</small><input name="q" type="number" required></div><div><small style="color:#64748b;">Total Bill</small><input name="tot" type="number" step="0.01" required></div><div><small style="color:#64748b;">{t['paid']}</small><input name="paid" type="number" step="0.01" required></div><button class="btn-save" style="background:#3b82f6; color:#fff;">{t['add']}</button></form></div><div class="glass-card"><div class="table-container"><table><tr><th>{t['date']}</th><th>Supplier</th><th>{t['item']}</th><th>{t['qty']}</th><th>Bill</th><th>{t['paid']}</th><th>{t['due']}</th><th>{t['action']}</th></tr>{rows_html}</table></div></div></div>''')

@app.route('/suppliers', methods=['GET', 'POST'])
def suppliers():
    if session.get('role') != 'admin': return redirect('/')
    c = get_conf(); t = c['txt']; conn = sqlite3.connect('store.db')
    if request.method == 'POST': conn.execute("INSERT INTO suppliers (name, phone, company) VALUES (?,?,?)", (request.form['n'], request.form['p'], request.form['com'])); conn.commit(); flash(t['success'], 'success'); return redirect(url_for('suppliers'))
    items = conn.execute("SELECT * FROM suppliers ORDER BY id DESC").fetchall(); conn.close()
    trs = []
    for i in items: trs.append(f"<tr><td style='font-weight:600;'>{i[1]}</td><td>{i[2]}</td><td>{i[3]}</td><td><i class='fa-solid fa-trash-can del-btn action-btn' onclick='confirmDel(\"/del/supp/{i[0]}\")'></i></td></tr>")
    rows_html = "".join(trs)
    return render_template_string(get_head() + flash_toast() + f'''<div class="container"><div class="glass-card"><form method="POST" class="f-grid"><div><small style="color:#64748b;">Supplier Name</small><input name="n" required></div><div><small style="color:#64748b;">{t['phone']}</small><input name="p"></div><div><small style="color:#64748b;">{t['company']}</small><input name="com"></div><button class="btn-save">{t['add']}</button></form></div><div class="glass-card"><div class="table-container"><table><tr><th>Name</th><th>{t['phone']}</th><th>{t['company']}</th><th>{t['action']}</th></tr>{rows_html}</table></div></div></div>''')

@app.route('/del/<type>/<int:id>')
def delete(type, id):
    if session.get('role') != 'admin': return redirect('/')
    conn = sqlite3.connect('store.db')
    if type == "prod": conn.execute("DELETE FROM products WHERE id=?", (id,)); r="/inventory"
    elif type == "cust": conn.execute("DELETE FROM customers WHERE id=?", (id,)); r="/customers"
    elif type == "exp": conn.execute("DELETE FROM expenses WHERE id=?", (id,)); r="/expenses"
    elif type == "promo": conn.execute("DELETE FROM promos WHERE id=?", (id,)); r="/settings"
    elif type == "supp": conn.execute("DELETE FROM suppliers WHERE id=?", (id,)); r="/suppliers"
    elif type == "purch": 
        p = conn.execute("SELECT p_id, q FROM purchases WHERE id=?", (id,)).fetchone()
        if p: conn.execute("UPDATE products SET qty = qty - ? WHERE id = ?", (p[1], p[0]))
        conn.execute("DELETE FROM purchases WHERE id=?", (id,)); r="/purchases"
    elif type == "sale":
        s = conn.execute("SELECT p_id, q, order_status FROM sales WHERE id=?", (id,)).fetchone()
        if s and s[2] != 'Returned': conn.execute("UPDATE products SET qty = qty + ? WHERE id = ?", (s[1], s[0]))
        conn.execute("DELETE FROM sales WHERE id=?", (id,)); r="/sales"
    conn.commit(); conn.close(); return redirect(r)

@app.route('/export/<type>')
def export_data(type):
    if session.get('role') != 'admin': return redirect('/')
    si = io.StringIO(); cw = csv.writer(si); conn = sqlite3.connect('store.db')
    if type == "sales": cw.writerow(['Date', 'Product', 'Customer', 'Status', 'Pay_Method', 'Shipping', 'Total', 'Profit']); cw.writerows(conn.execute("SELECT sales.date, products.name, IFNULL(customers.name, 'Cash'), sales.order_status, sales.pay_method, sales.shipping, sales.total, sales.profit FROM sales JOIN products ON sales.p_id = products.id LEFT JOIN customers ON sales.c_id = customers.id").fetchall())
    elif type == "inventory": cw.writerow(['Product', 'Qty', 'Price', 'Cost', 'Barcode']); cw.writerows(conn.execute("SELECT name, qty, price, cost, barcode FROM products").fetchall())
    conn.close(); res = make_response(si.getvalue()); res.headers["Content-Disposition"] = f"attachment; filename={type}.csv"; res.headers["Content-type"] = "text/csv"; return res

@app.route('/backup')
def backup_db():
    if session.get('role') != 'admin': return redirect('/')
    return send_file('store.db', as_attachment=True, download_name=f"Backup_GARO_{datetime.now().strftime('%Y%m%d')}.db")

@app.route('/login', methods=['GET', 'POST'])
def login():
    conf = get_conf()
    if request.method == 'POST':
        u = request.form.get('u', '')
        p = request.form.get('p', '')
        if u == conf['u'] and p == conf['p']: session['u'] = u; session['role'] = 'admin'; return redirect('/')
        elif u == conf['c_u'] and p == conf['c_p']: session['u'] = u; session['role'] = 'cashier'; return redirect('/sales')
        flash("Invalid Details!", "error")
    return render_template_string(get_head() + flash_toast() + f'''<div style="height:100vh; display:flex; align-items:center; justify-content:center; background-image: radial-gradient(circle at center, rgba(0,255,204,0.05), transparent 50%); margin-top:-80px;"><div class="glass-card" style="width:340px; text-align:center; padding:40px;"><div style="font-size:3rem; color:var(--accent); margin-bottom:10px;"><i class="fa-solid fa-fingerprint"></i></div><h2 style="letter-spacing:2px; font-weight:900; margin-bottom:30px; margin-top:0;">{conf["name"]}</h2><form method="POST"><input name="u" placeholder="Username" style="width:100%; margin-bottom:15px; background:rgba(0,0,0,0.4);" required autofocus><input name="p" type="password" placeholder="Password (Optional)" style="width:100%; background:rgba(0,0,0,0.4);"><button class="btn-save" style="width:100%; margin-top:25px;">SECURE LOGIN</button></form></div></div>''')

@app.route('/logout')
def logout(): session.clear(); return redirect('/login')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)