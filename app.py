import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# Optional: OCR (baseline). Comment out if you don't have these installed.
try:
    from PIL import Image
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# Deep OCR pipeline (Level 2 & 3)
try:
    from ai_models.ocr.pipeline import run_deep_ocr, run_enhanced_ocr
    DEEP_OCR_AVAILABLE = True
except ImportError as e:
    print(f"Deep OCR not available: {e}")
    DEEP_OCR_AVAILABLE = False

# -------------------------------------------------------------------
# CONFIG
# -------------------------------------------------------------------
DB_PATH = "data/db.sqlite3"
UPLOAD_DIR = "data/uploads"

os.makedirs("data", exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

SECRET_KEY = os.environ.get("BANK_OCR_JWT_SECRET", "super-secret-dev-key")

AES_KEY = os.environ.get("BANK_OCR_AES_KEY")  # 32-byte base64/hex recommended
if AES_KEY is None:
    # For dev only – in real deployment, set your own 32-byte key via env
    AES_KEY = AESGCM.generate_key(bit_length=256)
else:
    # If you store AES_KEY as hex string in env, decode it here.
    # Example:
    #   AES_KEY = bytes.fromhex(os.environ["BANK_OCR_AES_KEY"])
    pass

aesgcm = AESGCM(AES_KEY)

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
CORS(app)  # allow frontend at localhost:5173, etc.

# -------------------------------------------------------------------
# DB HELPERS
# -------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    # Users table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('customer', 'employee'))
        )
        """
    )

    # Cheques table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cheques (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Processing',
            amount REAL,
            ocr_nonce BLOB,
            ocr_ciphertext BLOB,
            signature_score REAL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES users(id)
        )
        """
    )

    conn.commit()

    # Seed demo users if none exist
    cur.execute("SELECT COUNT(*) AS c FROM users")
    count = cur.fetchone()["c"]
    if count == 0:
        print("Seeding demo users...")
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (
                "Demo Customer",
                "customer@example.com",
                generate_password_hash("password"),
                "customer",
            ),
        )
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (
                "Bank Employee",
                "employee@example.com",
                generate_password_hash("password"),
                "employee",
            ),
        )
        conn.commit()

    conn.close()

# -------------------------------------------------------------------
# JWT / AUTH HELPERS
# -------------------------------------------------------------------
def create_token(user_id, role):
    payload = {
        "sub": user_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=8),
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return token

def token_required(required_role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Missing or invalid token"}), 401

            token = auth_header.split(" ", 1)[1]

            try:
                data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expired"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid token"}), 401

            user_id = data.get("sub")
            role = data.get("role")

            if required_role and role != required_role:
                return jsonify({"error": "Forbidden"}), 403

            # Attach user info to request context
            request.user_id = user_id
            request.user_role = role

            return f(*args, **kwargs)

        return wrapper
    return decorator

# -------------------------------------------------------------------
# ENCRYPTION HELPERS
# -------------------------------------------------------------------
def encrypt_text(text: str):
    if text is None:
        text = ""
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, text.encode("utf-8"), None)
    return nonce, ciphertext

def decrypt_text(nonce: bytes, ciphertext: bytes) -> str:
    if nonce is None or ciphertext is None:
        return ""
    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode("utf-8")
    except Exception:
        return "[decryption failed]"

# -------------------------------------------------------------------
# OCR HELPERS
# -------------------------------------------------------------------
def run_ocr(image_path: str, ocr_mode="baseline") -> str:
    """
    Run OCR on image with different modes.
    
    Args:
        image_path: Path to image file
        ocr_mode: "baseline", "enhanced", or "deep"
        
    Returns:
        Extracted text string
    """
    # Level 3: Deep OCR (CRNN + WBS)
    if ocr_mode == "deep" and DEEP_OCR_AVAILABLE:
        try:
            return run_deep_ocr(image_path, use_wbs=True)
        except Exception as e:
            print(f"Deep OCR failed: {e}, falling back to enhanced")
            ocr_mode = "enhanced"
    
    # Level 2: Enhanced OCR (Transformer + CLAHE + Tesseract)
    if ocr_mode == "enhanced" and DEEP_OCR_AVAILABLE:
        try:
            return run_enhanced_ocr(image_path)
        except Exception as e:
            print(f"Enhanced OCR failed: {e}, falling back to baseline")
            ocr_mode = "baseline"
    
    # Level 1: Baseline OCR (Tesseract)
    if not OCR_AVAILABLE:
        return f"[OCR placeholder] Processed cheque image: {os.path.basename(image_path)}"

    try:
        img = Image.open(image_path)
        # You can tweak config for better results
        text = pytesseract.image_to_string(img)
        return text.strip()
    except Exception as e:
        return f"[OCR error] {e}"

# -------------------------------------------------------------------
# AUTH ROUTES
# -------------------------------------------------------------------
@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    conn.close()

    if not row or not check_password_hash(row["password_hash"], password):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_token(row["id"], row["role"])
    return jsonify({"token": token, "role": row["role"]})

# -------------------------------------------------------------------
# CUSTOMER ROUTES
# -------------------------------------------------------------------
@app.route("/customer/cheques", methods=["GET"])
@token_required(required_role="customer")
def customer_cheques():
    user_id = request.user_id

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, status, amount, created_at
        FROM cheques
        WHERE customer_id = ?
        ORDER BY created_at DESC
        """,
        (user_id,),
    )
    rows = cur.fetchall()
    conn.close()

    cheques = []
    for r in rows:
        cheques.append(
            {
                "id": r["id"],
                "status": r["status"],
                "amount": r["amount"],
                "created_at": r["created_at"],
            }
        )

    return jsonify({"cheques": cheques})

@app.route("/customer/upload", methods=["POST"])
@token_required(required_role="customer")
def upload_cheque():
    if "cheque" not in request.files:
        return jsonify({"error": "No cheque file uploaded"}), 400

    file = request.files["cheque"]
    if file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    file.save(filepath)

    # Run OCR - try deep OCR first, fallback to baseline
    ocr_mode = request.form.get("ocr_mode", "deep")  # "baseline", "enhanced", or "deep"
    ocr_text = run_ocr(filepath, ocr_mode=ocr_mode)

    # (Optional) TODO: extract amount from OCR text with regex/NLP
    amount = None

    # Encrypt OCR text
    nonce, ciphertext = encrypt_text(ocr_text)

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO cheques (customer_id, filename, status, amount,
                             ocr_nonce, ocr_ciphertext, signature_score, created_at)
        VALUES (?, ?, 'Processing', ?, ?, ?, NULL, datetime('now'))
        """,
        (request.user_id, filename, amount, sqlite3.Binary(nonce), sqlite3.Binary(ciphertext)),
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Cheque uploaded successfully and queued for verification"})

# -------------------------------------------------------------------
# EMPLOYEE ROUTES
# -------------------------------------------------------------------
@app.route("/employee/cheques", methods=["GET"])
@token_required(required_role="employee")
def employee_cheques():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.id, c.status, c.amount, c.created_at,
               u.name AS customer_name, u.email AS customer_email
        FROM cheques c
        JOIN users u ON c.customer_id = u.id
        ORDER BY c.created_at DESC
        """
    )
    rows = cur.fetchall()
    conn.close()

    cheques = []
    for r in rows:
        cheques.append(
            {
                "id": r["id"],
                "status": r["status"],
                "amount": r["amount"],
                "created_at": r["created_at"],
                "customer_name": r["customer_name"],
                "customer_email": r["customer_email"],
            }
        )

    return jsonify({"cheques": cheques})

@app.route("/employee/cheque/<int:cheque_id>", methods=["GET"])
@token_required(required_role="employee")
def cheque_details(cheque_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.*, u.name AS customer_name, u.email AS customer_email
        FROM cheques c
        JOIN users u ON c.customer_id = u.id
        WHERE c.id = ?
        """,
        (cheque_id,),
    )
    row = cur.fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "Cheque not found"}), 404

    text = decrypt_text(row["ocr_nonce"], row["ocr_ciphertext"])
    signature_score = row["signature_score"]

    if signature_score is None:
        # Placeholder until you plug real signature verification logic
        signature_score = 0.85

    data = {
        "id": row["id"],
        "customer_name": row["customer_name"],
        "customer_email": row["customer_email"],
        "status": row["status"],
        "amount": row["amount"],
        "text": text,
        "signature_score": signature_score,
        "created_at": row["created_at"],
        "filename": row["filename"],
        "image_url": f"/data/uploads/{row['filename']}",
    }

    return jsonify(data)

@app.route("/employee/approve/<int:cheque_id>", methods=["POST"])
@token_required(required_role="employee")
def approve_cheque(cheque_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE cheques SET status = 'Approved' WHERE id = ?", (cheque_id,))
    if cur.rowcount == 0:
        conn.close()
        return jsonify({"error": "Cheque not found"}), 404

    conn.commit()
    conn.close()
    return jsonify({"message": "Cheque approved"})

@app.route("/employee/reject/<int:cheque_id>", methods=["POST"])
@token_required(required_role="employee")
def reject_cheque(cheque_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE cheques SET status = 'Rejected' WHERE id = ?", (cheque_id,))
    if cur.rowcount == 0:
        conn.close()
        return jsonify({"error": "Cheque not found"}), 404

    conn.commit()
    conn.close()
    return jsonify({"message": "Cheque rejected"})

# -------------------------------------------------------------------
# STATIC FILE SERVING
# -------------------------------------------------------------------
@app.route("/data/uploads/<filename>")
@token_required()
def serve_upload(filename):
    """Serve uploaded cheque images (protected route)"""
    filepath = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404
    
    return send_from_directory(UPLOAD_DIR, filename)

# -------------------------------------------------------------------
# DEEP OCR ENDPOINT
# -------------------------------------------------------------------
@app.route("/ocr/deep", methods=["POST"])
@token_required()
def deep_ocr_api():
    """
    Standalone deep OCR endpoint for testing and direct OCR processing.
    """
    if "cheque" not in request.files:
        return jsonify({"error": "missing cheque file"}), 400

    file = request.files["cheque"]
    if file.filename == "":
        return jsonify({"error": "empty filename"}), 400

    # Save temporarily
    temp_filename = f"temp_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    temp_filepath = os.path.join(UPLOAD_DIR, temp_filename)
    file.save(temp_filepath)

    try:
        # Get OCR mode from request
        ocr_mode = request.form.get("ocr_mode", "deep")
        
        # Run OCR
        ocr_text = run_ocr(temp_filepath, ocr_mode=ocr_mode)
        
        # Clean up temp file
        if os.path.exists(temp_filepath):
            os.remove(temp_filepath)
        
        return jsonify({
            "ocr_text": ocr_text,
            "mode": ocr_mode,
            "success": True
        })
    except Exception as e:
        # Clean up on error
        if os.path.exists(temp_filepath):
            os.remove(temp_filepath)
        return jsonify({"error": str(e), "success": False}), 500

# -------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)

