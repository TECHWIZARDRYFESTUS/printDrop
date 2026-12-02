import os, uuid, secrets
from pathlib import Path
from pypdf import PdfReader
from docx import Document
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"pdf", "docx", "doc", "png", "jpg", "jpeg"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def estimate_pages(path, filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    try:
        if ext == "pdf":
            return max(1, len(PdfReader(path).pages))
        if ext == "docx":
            doc = Document(path)
            # Approximation: Word pagination depends on fonts, margins and printer settings.
            words = sum(len(p.text.split()) for p in doc.paragraphs)
            return max(1, (words + 449) // 450)
        if ext in {"png", "jpg", "jpeg"}:
            return 1
    except Exception:
        pass
    return 1

def store_upload(file, upload_folder):
    os.makedirs(upload_folder, exist_ok=True)
    safe = secure_filename(file.filename or "upload")
    suffix = Path(safe).suffix.lower()
    stored = f"{uuid.uuid4().hex}{suffix}"
    file.save(os.path.join(upload_folder, stored))
    return stored

def make_order_code():
    return "PD-" + uuid.uuid4().hex[:8].upper()

def make_pickup_pin():
    return f"{secrets.randbelow(10000):04d}"

def calculate_total(pages, copies, color_mode, sides, bw_rate, color_rate, binding):
    rate = color_rate if color_mode == "color" else bw_rate
    sheets_factor = 0.5 if sides == "double" else 1
    printing = pages * copies * rate * sheets_factor
    binding_fee = {"none": 0, "staple": 2, "spiral": 25, "hard_cover": 80}.get(binding, 0)
    return round(printing + binding_fee, 2), rate
