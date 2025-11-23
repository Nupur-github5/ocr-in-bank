# Bank OCR System - Backend

A Flask-based REST API backend for the cheque OCR verification system with JWT authentication, encrypted OCR data storage, and role-based access control.

## Features

- **JWT Authentication** - Secure token-based authentication
- **Role-Based Access Control** - Separate endpoints for customers and employees
- **SQLite Database** - File-based database for easy setup
- **AES-GCM Encryption** - Encrypted storage of OCR extracted text
- **OCR Integration** - Baseline OCR using pytesseract (can be upgraded to CRNN)
- **File Upload** - Secure cheque image upload and storage
- **CORS Enabled** - Ready for frontend integration

## Tech Stack

- **Flask** - Web framework
- **SQLite** - Database
- **PyJWT** - JWT token generation and validation
- **cryptography** - AES-GCM encryption for OCR data
- **pytesseract** - OCR text extraction (baseline)
- **Pillow** - Image processing
- **flask-cors** - CORS support for frontend

## Installation

1. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

2. **Install Tesseract OCR (for OCR functionality):**
   - **Windows:** Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
   - **macOS:** `brew install tesseract`
   - **Linux:** `sudo apt-get install tesseract-ocr`

3. **Set up environment variables (optional):**
```bash
# Create .env file or set environment variables
export BANK_OCR_JWT_SECRET="your-secret-key-here"
export BANK_OCR_AES_KEY="your-32-byte-hex-key-here"
```

## Running the Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

The database and upload directories will be automatically created on first run.

## API Endpoints

### Authentication

#### `POST /auth/login`
Login endpoint for both customers and employees.

**Request:**
```json
{
  "email": "customer@example.com",
  "password": "password"
}
```

**Response:**
```json
{
  "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "role": "customer"
}
```

### Customer Endpoints

#### `GET /customer/cheques`
Get all cheques submitted by the authenticated customer.

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "cheques": [
    {
      "id": 1,
      "status": "Processing",
      "amount": null,
      "created_at": "2024-01-01 12:00:00"
    }
  ]
}
```

#### `POST /customer/upload`
Upload a cheque image for processing.

**Headers:** `Authorization: Bearer <token>`

**Request:** `multipart/form-data` with field `cheque` (image file)

**Response:**
```json
{
  "message": "Cheque uploaded successfully and queued for verification"
}
```

### Employee Endpoints

#### `GET /employee/cheques`
Get all cheques submitted by all customers.

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "cheques": [
    {
      "id": 1,
      "status": "Processing",
      "amount": null,
      "created_at": "2024-01-01 12:00:00",
      "customer_name": "Demo Customer",
      "customer_email": "customer@example.com"
    }
  ]
}
```

#### `GET /employee/cheque/<id>`
Get detailed information about a specific cheque.

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "id": 1,
  "customer_name": "Demo Customer",
  "customer_email": "customer@example.com",
  "status": "Processing",
  "amount": null,
  "text": "OCR extracted text here...",
  "signature_score": 0.85,
  "created_at": "2024-01-01 12:00:00",
  "filename": "20240101120000_cheque.jpg",
  "image_url": "/data/uploads/20240101120000_cheque.jpg"
}
```

#### `POST /employee/approve/<id>`
Approve a cheque.

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "message": "Cheque approved"
}
```

#### `POST /employee/reject/<id>`
Reject a cheque.

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "message": "Cheque rejected"
}
```

## Demo Credentials

The database is automatically seeded with demo users on first run:

**Customer:**
- Email: `customer@example.com`
- Password: `password`

**Employee:**
- Email: `employee@example.com`
- Password: `password`

## Database Schema

### Users Table
- `id` - Primary key
- `name` - User's full name
- `email` - Unique email address
- `password_hash` - Hashed password
- `role` - Either 'customer' or 'employee'

### Cheques Table
- `id` - Primary key
- `customer_id` - Foreign key to users table
- `filename` - Stored filename
- `status` - Processing status (Processing, Approved, Rejected)
- `amount` - Extracted amount (nullable)
- `ocr_nonce` - AES-GCM nonce for encryption
- `ocr_ciphertext` - Encrypted OCR text
- `signature_score` - Signature verification score (nullable)
- `created_at` - Timestamp

## Security Features

1. **Password Hashing** - Uses Werkzeug's password hashing
2. **JWT Tokens** - 8-hour expiration
3. **AES-GCM Encryption** - OCR text is encrypted at rest
4. **Role-Based Access** - Endpoints protected by role requirements
5. **Token Validation** - All protected routes validate JWT tokens

## File Structure

```
backend/
├── app.py                 # Main Flask application
├── requirements.txt      # Python dependencies
├── data/
│   ├── db.sqlite3        # SQLite database (auto-created)
│   └── uploads/          # Uploaded cheque images (auto-created)
└── backend-README.md     # This file
```

## Development Notes

- The OCR functionality uses pytesseract as a baseline. You can replace this with a more advanced CRNN model.
- Signature verification score is currently a placeholder (0.85). Implement your signature verification logic in the `cheque_details` endpoint.
- Amount extraction from OCR text is not implemented. Add regex/NLP logic in the `upload_cheque` function.
- For production, set strong `BANK_OCR_JWT_SECRET` and `BANK_OCR_AES_KEY` environment variables.

## Troubleshooting

**OCR not working:**
- Ensure Tesseract OCR is installed on your system
- Check that pytesseract can find the Tesseract executable
- On Windows, you may need to set the path: `pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'`

**Database errors:**
- Ensure the `data` directory is writable
- Delete `data/db.sqlite3` to reset the database

**CORS errors:**
- The backend is configured to allow CORS from any origin in development
- For production, restrict CORS to your frontend domain

