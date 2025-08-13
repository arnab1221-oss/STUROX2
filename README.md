# STUROX print mini‑site (Flask)

- Home page with animated background and your story + contact.
- Print details page with prices.
- Upload page (name, roll/section, file uploads, confirmation checkbox).
- Delivery page (name, WhatsApp, address, pincode).
- Order details page (B/W & Colour counts, live total, confirm checkbox).
- Payment page (UPI ID 8972548589@ibl, QR embedded, Pay Now deep link, COD option, receipt upload).
- All inputs are stored in SQLite (`sturox.db`) and files go to `uploads/`.
- On submit, an email with attachments is sent to `sturox528@gmail.com` using the Gmail app password.

## Run locally
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000

### Admin
Visit `/admin?key=ADMIN_SECRET` (default `changeme123`) to view orders and download files.

### Change secrets
Copy `ENV_SAMPLE.txt` to `.env` and edit values, or set environment variables before running.
