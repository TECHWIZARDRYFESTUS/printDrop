# PrintDrop — Zero-Queue Print & Stationery Hub

A Flask-based foundation for the PrintDrop concept in **The Big Idea.docx**. It includes customer accounts, document upload, print options, quote calculation, pickup PINs, staff order management, inventory, notifications, QR upload link, and a local print-agent starter.

## Technology
- Python 3.11+
- Flask, Flask-Login, Flask-SQLAlchemy
- SQLite for local development; PostgreSQL supported through `DATABASE_URL`
- pypdf and python-docx for page estimation
- qrcode for shop upload QR

## 1. Install locally (Windows PowerShell)
```powershell
cd PrintDrop_System
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
flask --app app init-db
flask --app app create-staff
flask --app app run
```
If PowerShell blocks activation, run:
```powershell
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe -m flask --app app init-db
venv\Scripts\python.exe -m flask --app app create-staff
venv\Scripts\python.exe -m flask --app app run
```
Open `http://127.0.0.1:5000`. Create a customer account, upload a document, then sign in using the owner account to manage orders.

## 2. Configure prices
Edit `.env`:
- `PRICE_BW_PER_PAGE=2.50`
- `PRICE_COLOR_PER_PAGE=5.00`
- `CURRENCY=ZMW`

These are sample values. Set prices to match the shop's actual tariffs.

## 3. QR code
Open `/qr` to download a QR code that points to the public upload page. Set `PUBLIC_BASE_URL` to the deployed domain before generating the shop QR.

## 4. Deploy on Render
1. Push this folder to a private GitHub repository.
2. Create a PostgreSQL database on Render.
3. Create a Web Service connected to the repository.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Set `SECRET_KEY`, `DATABASE_URL`, `PUBLIC_BASE_URL`, and pricing environment variables.
7. Mount persistent disk storage at `/var/data`; set `UPLOAD_FOLDER=/var/data/uploads`.
8. Run `flask --app app init-db` as a one-time shell command, then create the owner account with `flask --app app create-staff`.

The included `render.yaml` is a deployment example; verify the current Render plan, disk and database pricing before deployment.

## 5. Important production work still required
This is a functional MVP foundation, not a fully audited commercial release.
- **Payments:** `PAYMENT_MODE=manual` is the safe default. The app does not claim a payment is successful based on a customer click. Integrate Airtel Money, MTN MoMo, Zamtel Kwacha or a card provider using official merchant APIs, signed webhooks, idempotency and reconciliation.
- **Auto-printing:** The included `agent/print_agent.py` is a secure starter only. The authenticated job-polling API, signed job payload, retry handling, printer selection and operator controls must be implemented and tested for the shop's operating system/printer. Do not expose a printer directly to the public internet.
- **Word page counts:** DOCX estimates are approximate. Exact pagination requires conversion using a document-rendering engine such as LibreOffice in a controlled worker.
- **Privacy:** Add a documented retention schedule, scheduled deletion after collection, encrypted backups, access logs and a customer consent/privacy notice before real customer identity documents are accepted.
- **Security:** Set a strong secret key, enforce HTTPS, add rate limiting, malware scanning, CSRF review for every form, audit logs, password reset, backups, and role/permission tests. Keep uploaded files outside public static directories.
- **Templates/OCR/lockers:** CV and affidavit template generation, OCR, locker controller hardware and B2B wallet subscriptions are planned extensions, not implemented in this MVP.

## 6. Main user flows
Customer: register → upload → choose print settings → receive quote and pickup PIN → pay at shop/provider → track order.
Staff: sign in → dashboard → verify payment → queue order → download/print → mark ready → verify PIN and mark collected.
Owner: add staff accounts (currently use CLI workflow), configure prices, monitor jobs and inventory.

## 7. Database tables
- `user`: customer, staff and owner accounts
- `print_order`: uploaded document metadata, print configuration, quote, payment and pickup state
- `inventory_item`: stationery stock and reorder levels
- `notification`: customer status notifications

## 8. CLI commands
```bash
flask --app app init-db
flask --app app create-staff
```

## 9. Suggested next development phases
1. Payment API and verified webhook integrations.
2. Secure print-agent API and printer testing.
3. Admin user/staff management and audit log.
4. Templates, OCR and PDF preflight.
5. Cart, stationery checkout and student print-credit wallets.
6. SMS/WhatsApp notifications.
7. Pickup locker integration and automated file deletion.
