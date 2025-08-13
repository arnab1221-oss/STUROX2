import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory, flash
from werkzeug.utils import secure_filename
from email.message import EmailMessage
import smtplib
from datetime import datetime
import json

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = set(['pdf','jpg','jpeg','png','gif','bmp','tiff','doc','docx','xls','xlsx','ppt','pptx','txt','csv','zip','rar'])
DB_PATH = 'sturox.db'

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET','super-secret-change-this')

CONTACT_EMAIL = os.environ.get('GMAIL_ADDRESS','sturox528@gmail.com')
CONTACT_WHATSAPPS = ['8972548589','7044111285','6289278035']
GMAIL_APP_PASSWORD = os.environ.get('GMAIL_APP_PASSWORD','zxea rbhu uunf txwb')
UPI_ID = os.environ.get('UPI_ID','8972548589@ibl')
UPI_NAME = os.environ.get('UPI_NAME','STUROX')
ADMIN_SECRET = os.environ.get('ADMIN_SECRET', 'changeme123')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT,
        name TEXT,
        roll_section TEXT,
        files_json TEXT,
        address_name TEXT,
        whatsapp TEXT,
        full_address TEXT,
        pincode TEXT,
        bw_pages INTEGER,
        color_pages INTEGER,
        total_price INTEGER,
        payment_method TEXT,
        payment_status TEXT,
        payment_receipt TEXT,
        upi_txn_note TEXT
    )""")
    conn.commit()
    conn.close()

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

def send_order_email(subject, body, filepaths):
    """Send email with attachments to CONTACT_EMAIL using Gmail SMTP."""
    try:
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = CONTACT_EMAIL
        msg['To'] = CONTACT_EMAIL
        msg.set_content(body)

        for path in filepaths:
            try:
                with open(path, 'rb') as f:
                    data = f.read()
                filename = os.path.basename(path)
                msg.add_attachment(data, maintype='application', subtype='octet-stream', filename=filename)
            except Exception as e:
                print("Attachment error:", e)

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(CONTACT_EMAIL, GMAIL_APP_PASSWORD)
            smtp.send_message(msg)
        return True, None
    except Exception as e:
        print("Email error:", e)
        return False, str(e)

@app.route('/')
def index():
    return render_template('index.html', contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/print-details')
def print_details():
    return render_template('print_details.html', contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/upload', methods=['GET','POST'])
def upload():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        roll = request.form.get('roll','').strip()
        confirmed = request.form.get('confirm') == 'on'
        if not name or not roll:
            flash('Please provide your Name and Roll/ID & Section.')
            return redirect(url_for('upload'))

        if 'files' not in request.files:
            flash('No files part in the form.')
            return redirect(url_for('upload'))

        files = request.files.getlist('files')
        saved_paths = []
        for f in files:
            if f and allowed_file(f.filename):
                fname = datetime.now().strftime("%Y%m%d_%H%M%S_") + secure_filename(f.filename)
                path = os.path.join(app.config['UPLOAD_FOLDER'], fname)
                f.save(path)
                saved_paths.append(path)

        if not saved_paths:
            flash('Please upload at least one allowed file format.')
            return redirect(url_for('upload'))

        if not confirmed:
            flash('Please check the confirmation box before submitting.')
            return redirect(url_for('upload'))

        session['order'] = {
            'name': name,
            'roll': roll,
            'files': saved_paths
        }
        flash('Files uploaded successfully. Continue to Delivery Point.')
        return redirect(url_for('delivery'))
    return render_template('upload.html', contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/delivery', methods=['GET','POST'])
def delivery():
    if request.method == 'POST':
        name = request.form.get('address_name','').strip()
        whatsapp = request.form.get('whatsapp','').strip()
        address = request.form.get('full_address','').strip()
        pincode = request.form.get('pincode','').strip()
        if not (name and whatsapp and address and pincode):
            flash('Please fill in all fields.')
            return redirect(url_for('delivery'))
        order = session.get('order', {})
        order.update({
            'address_name': name,
            'whatsapp': whatsapp,
            'full_address': address,
            'pincode': pincode
        })
        session['order'] = order
        return redirect(url_for('order_details'))
    return render_template('delivery.html', contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/order-details', methods=['GET','POST'])
def order_details():
    if request.method == 'POST':
        try:
            bw = int(request.form.get('bw_pages','0') or 0)
            color = int(request.form.get('color_pages','0') or 0)
        except ValueError:
            flash('Please enter valid page counts.')
            return redirect(url_for('order_details'))
        total = bw*1 + color*3
        order = session.get('order', {})
        order.update({
            'bw_pages': bw,
            'color_pages': color,
            'total_price': total
        })
        session['order'] = order
        return redirect(url_for('payment'))
    return render_template('order_details.html', contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/payment', methods=['GET','POST'])
def payment():
    order = session.get('order', {})
    amount = order.get('total_price', 0)
    upi_link = f"upi://pay?pa={UPI_ID}&pn={UPI_NAME}&am={amount}&cu=INR&tn=STUROX%20Order"
    if request.method == 'POST':
        method = request.form.get('payment_method','UPI')
        note = request.form.get('upi_note','')
        receipt_path = None
        file = request.files.get('receipt')
        if file and allowed_file(file.filename):
            fname = datetime.now().strftime("%Y%m%d_%H%M%S_") + secure_filename(file.filename)
            receipt_path = os.path.join(app.config['UPLOAD_FOLDER'], fname)
            file.save(receipt_path)

        conn = get_db()
        c = conn.cursor()
        c.execute("""INSERT INTO orders
            (created_at,name,roll_section,files_json,address_name,whatsapp,full_address,pincode,
             bw_pages,color_pages,total_price,payment_method,payment_status,payment_receipt,upi_txn_note)
             VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (datetime.now().isoformat(timespec='seconds'),
             order.get('name'), order.get('roll'), json.dumps(order.get('files',[])),
             order.get('address_name'), order.get('whatsapp'), order.get('full_address'), order.get('pincode'),
             order.get('bw_pages',0), order.get('color_pages',0), order.get('total_price',0),
             method, 'PENDING' if method=='COD' else 'PAID', receipt_path, note))
        conn.commit()
        order_id = c.lastrowid
        conn.close()

        subject = f"STUROX New Order #{order_id}"
        details = f"""New order received.

Order ID: {order_id}
Customer: {order.get('name')}
Roll/ID & Section: {order.get('roll')}
WhatsApp: {order.get('whatsapp')}
Address Name: {order.get('address_name')}
Full Address: {order.get('full_address')}
Pincode: {order.get('pincode')}

Pages: B/W={order.get('bw_pages')}  Colour={order.get('color_pages')}
Total Price: Rs. {order.get('total_price')}

Payment Method: {method}
UPI Note/Txn Ref: {note}
Payment Receipt: {'Attached' if receipt_path else 'Not provided'}"""
        files = order.get('files', [])[:]
        if receipt_path: files.append(receipt_path)
        ok, err = send_order_email(subject, details, files)

        session.pop('order', None)

        return redirect(url_for('success', order_id=order_id, emailed='yes' if ok else 'no'))
    return render_template('payment.html',
                           upi_id=UPI_ID, upi_name=UPI_NAME,
                           amount=amount, upi_link=upi_link,
                           contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/success')
def success():
    order_id = request.args.get('order_id')
    emailed = request.args.get('emailed','no')
    return render_template('success.html', order_id=order_id, emailed=emailed, contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/admin')
def admin():
    key = request.args.get('key','')
    if key != ADMIN_SECRET:
        return "Forbidden. Provide ?key=ADMIN_SECRET", 403
    conn = get_db()
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    return render_template('admin.html', rows=rows, contact_email=CONTACT_EMAIL, whatsapps=CONTACT_WHATSAPPS)

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    key = request.args.get('key','')
    if key != ADMIN_SECRET:
        return "Forbidden.", 403
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
