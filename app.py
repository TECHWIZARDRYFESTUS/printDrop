from flask import Flask
import os

app = Flask(__name__)

# Configure upload folder
app.config["UPLOAD_FOLDER"] = os.environ.get(
    "UPLOAD_FOLDER",
    "/var/data/uploads"
)

# Create upload directory
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
import os, secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, abort, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from config import Config
from extensions import db, login_manager
from models import User, PrintOrder, InventoryItem, Notification
from services import allowed_file, estimate_pages, store_upload, make_order_code, make_pickup_pin, calculate_total

load_dotenv()
app = Flask(__name__)
app.config.from_object(Config)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
db.init_app(app)
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def staff_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.role not in ("admin", "owner", "staff"):
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_globals():
    return {"shop_name": app.config["SHOP_NAME"], "currency": app.config["CURRENCY"]}

@app.get("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "warning")
        else:
            user = User(full_name=name, email=email, phone=phone, role="customer")
            user.set_password(password)
            db.session.add(user); db.session.commit()
            login_user(user)
            flash("Your account has been created.", "success")
            return redirect(url_for("upload_order"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(url_for("dashboard" if user.role in ("admin", "owner", "staff") else "my_orders"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")

@app.get("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload_order():
    if request.method == "POST":
        file = request.files.get("document")
        if not file or not file.filename or not allowed_file(file.filename):
            flash("Upload a PDF, DOCX, DOC, PNG or JPG file.", "danger")
            return redirect(url_for("upload_order"))
        color = request.form.get("color_mode", "bw")
        sides = request.form.get("sides", "single")
        binding = request.form.get("binding", "none")
        copies = max(1, min(100, int(request.form.get("copies", "1") or 1)))
        if color not in ("bw", "color") or sides not in ("single", "double"):
            flash("Invalid print settings.", "danger")
            return redirect(url_for("upload_order"))
        stored = store_upload(file, app.config["UPLOAD_FOLDER"])
        path = os.path.join(app.config["UPLOAD_FOLDER"], stored)
        pages = estimate_pages(path, file.filename)
        total, rate = calculate_total(pages, copies, color, sides,
            app.config["PRICE_BW_PER_PAGE"], app.config["PRICE_COLOR_PER_PAGE"], binding)
        order = PrintOrder(order_code=make_order_code(), customer_id=current_user.id,
            original_filename=secure_filename(file.filename), stored_filename=stored,
            page_count=pages, copies=copies, color_mode=color, sides=sides, binding=binding,
            unit_price=rate, total_price=total, pickup_pin=make_pickup_pin(),
            notes=request.form.get("notes", "").strip())
        db.session.add(order); db.session.commit()
        flash(f"Quote created: {app.config['CURRENCY']} {total:.2f}. Complete payment at the shop or through an enabled payment provider.", "success")
        return redirect(url_for("order_detail", order_id=order.id))
    return render_template("upload.html")

@app.get("/orders")
@login_required
def my_orders():
    orders = PrintOrder.query.filter_by(customer_id=current_user.id).order_by(PrintOrder.created_at.desc()).all()
    return render_template("orders.html", orders=orders)

@app.get("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = db.get_or_404(PrintOrder, order_id)
    if order.customer_id != current_user.id and current_user.role not in ("admin", "owner", "staff"):
        abort(403)
    return render_template("order_detail.html", order=order)

@app.post("/orders/<int:order_id>/request-payment")
@login_required
def request_payment(order_id):
    order = db.get_or_404(PrintOrder, order_id)
    if order.customer_id != current_user.id:
        abort(403)
    # Payment is intentionally not marked paid here. A verified provider webhook or staff action must confirm it.
    flash("Payment instructions: visit the shop and quote your order number. Online payment is not enabled until provider credentials and webhook verification are configured.", "info")
    return redirect(url_for("order_detail", order_id=order.id))

@app.get("/dashboard")
@staff_required
def dashboard():
    orders = PrintOrder.query.order_by(PrintOrder.created_at.desc()).limit(100).all()
    pending = PrintOrder.query.filter(PrintOrder.status.in_(["awaiting_payment", "queued", "printing"])).count()
    revenue = db.session.query(db.func.sum(PrintOrder.total_price)).filter_by(payment_status="paid").scalar() or 0
    low_stock = InventoryItem.query.filter(InventoryItem.quantity <= InventoryItem.reorder_level).all()
    return render_template("dashboard.html", orders=orders, pending=pending, revenue=revenue, low_stock=low_stock)

@app.post("/staff/orders/<int:order_id>/status")
@staff_required
def update_order_status(order_id):
    order = db.get_or_404(PrintOrder, order_id)
    status = request.form.get("status")
    allowed = {"queued", "printing", "ready", "collected", "cancelled"}
    if status not in allowed:
        abort(400)
    if status in {"queued", "printing"} and order.payment_status != "paid":
        flash("Confirm payment before moving an order into the print queue.", "warning")
        return redirect(url_for("dashboard"))
    order.status = status
    db.session.add(Notification(user_id=order.customer_id, message=f"Order {order.order_code} status: {status.replace('_',' ')}."))
    db.session.commit()
    flash("Order status updated.", "success")
    return redirect(url_for("dashboard"))

@app.post("/staff/orders/<int:order_id>/confirm-payment")
@staff_required
def confirm_payment(order_id):
    order = db.get_or_404(PrintOrder, order_id)
    order.payment_status = "paid"
    order.payment_reference = request.form.get("payment_reference", "PAID-AT-SHOP")[:100]
    order.status = "queued"
    db.session.add(Notification(user_id=order.customer_id, message=f"Payment confirmed for {order.order_code}; your job is queued."))
    db.session.commit()
    flash("Payment confirmed and order queued.", "success")
    return redirect(url_for("dashboard"))

@app.get("/staff/orders/<int:order_id>/file")
@staff_required
def staff_download_file(order_id):
    order = db.get_or_404(PrintOrder, order_id)
    return send_from_directory(app.config["UPLOAD_FOLDER"], order.stored_filename,
                               as_attachment=True, download_name=order.original_filename)

@app.route("/inventory", methods=["GET", "POST"])
@staff_required
def inventory():
    if request.method == "POST":
        item = InventoryItem(name=request.form["name"].strip(),
            category=request.form.get("category", "Stationery"),
            sku=request.form.get("sku", "").strip() or None,
            quantity=max(0, int(request.form.get("quantity", 0))),
            reorder_level=max(0, int(request.form.get("reorder_level", 5))),
            selling_price=max(0, float(request.form.get("selling_price", 0))))
        db.session.add(item)
        try:
            db.session.commit()
            flash("Inventory item added.", "success")
        except Exception:
            db.session.rollback()
            flash("Could not add item. Check that its SKU is unique.", "danger")
        return redirect(url_for("inventory"))
    return render_template("inventory.html", items=InventoryItem.query.order_by(InventoryItem.name).all())

@app.post("/inventory/<int:item_id>/adjust")
@staff_required
def adjust_inventory(item_id):
    item = db.get_or_404(InventoryItem, item_id)
    delta = int(request.form.get("delta", 0))
    if item.quantity + delta < 0:
        flash("Stock cannot be negative.", "danger")
    else:
        item.quantity += delta
        db.session.commit()
        flash("Stock updated.", "success")
    return redirect(url_for("inventory"))

@app.get("/notifications")
@login_required
def notifications():
    rows = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    for row in rows: row.is_read = True
    db.session.commit()
    return render_template("notifications.html", notifications=rows)

@app.get("/qr")
def qr_code():
    import qrcode
    from io import BytesIO
    from flask import send_file
    url = app.config["PUBLIC_BASE_URL"].rstrip("/") + url_for("upload_order")
    img = qrcode.make(url)
    buf = BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    return send_file(buf, mimetype="image/png", download_name="printdrop-qr.png")

@app.get("/health")
def health():
    return jsonify(status="ok", service="PrintDrop")

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("Database tables created.")

@app.cli.command("create-staff")
def create_staff():
    import getpass
    name = input("Full name: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass.getpass("Password (minimum 8 characters): ")
    if len(password) < 8: raise SystemExit("Password too short.")
    if User.query.filter_by(email=email).first(): raise SystemExit("Email already exists.")
    user = User(full_name=name, email=email, role="owner")
    user.set_password(password)
    db.session.add(user); db.session.commit()
    print("Owner account created.")

@app.errorhandler(413)
def too_large(_):
    flash("File is too large. Maximum upload size is 25 MB.", "danger")
    return redirect(url_for("upload_order"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
