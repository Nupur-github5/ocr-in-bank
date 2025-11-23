# Bank OCR System - Full Stack Application

A complete cheque OCR verification system with separate interfaces for customers and bank employees. Built with React (frontend) and Flask (backend), featuring JWT authentication, encrypted data storage, and role-based access control.

## 🎯 Features

### Customer Interface
- Secure login/authentication
- Upload cheque images
- View processing status
- View verification results with extracted details

### Bank Employee Interface
- Secure login/authentication
- Dashboard listing all submitted cheques
- View OCR extracted text
- Manual verification and override decisions
- View signature match scores
- Update cheque status (approve/reject)
- View cheque details and images

### Security Features
- JWT token-based authentication
- AES-GCM encryption for OCR data at rest
- Role-based access control
- Password hashing with Werkzeug
- Protected API routes

## 🛠️ Tech Stack

### Frontend
- **React 18** - UI framework
- **Vite** - Build tool and dev server
- **React Router** - Client-side routing
- **TailwindCSS** - Styling
- **Axios** - HTTP client

### Backend
- **Flask** - Web framework
- **SQLite** - Database
- **PyJWT** - JWT authentication
- **cryptography** - AES-GCM encryption
- **pytesseract** - OCR text extraction (baseline)
- **Pillow** - Image processing

## 📁 Project Structure

```
code/
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable components
│   │   ├── pages/           # Page components
│   │   │   ├── customer/    # Customer pages
│   │   │   └── employee/    # Employee pages
│   │   ├── api.js           # API wrapper
│   │   ├── App.jsx          # Main app with routing
│   │   └── main.jsx        # Entry point
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app.py              # Flask application
│   ├── requirements.txt    # Python dependencies
│   ├── data/
│   │   ├── db.sqlite3      # SQLite database (auto-created)
│   │   └── uploads/        # Uploaded images (auto-created)
│   └── backend-README.md   # Backend documentation
├── .gitignore
└── README.md               # This file
```

## 🚀 Quick Start

### Prerequisites
- **Node.js** (v16 or higher)
- **Python** (v3.8 or higher)
- **Tesseract OCR** (for OCR functionality)
  - Windows: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
  - macOS: `brew install tesseract`
  - Linux: `sudo apt-get install tesseract-ocr`

### Installation

1. **Clone or navigate to the project directory:**
```bash
cd code
```

2. **Install Frontend Dependencies:**
```bash
npm install
```

3. **Install Backend Dependencies:**
```bash
pip install -r requirements.txt
```

### Running the Application

1. **Start the Backend Server:**
```bash
python app.py
```
The backend will run on `http://localhost:5000`

2. **Start the Frontend Development Server:**
```bash
npm run dev
```
The frontend will run on `http://localhost:3000` (or the port Vite assigns)

3. **Open your browser:**
Navigate to `http://localhost:3000`

## 🔐 Demo Credentials

The database is automatically seeded with demo users on first backend run:

**Customer Account:**
- Email: `customer@example.com`
- Password: `password`

**Employee Account:**
- Email: `employee@example.com`
- Password: `password`

## 📡 API Endpoints

### Authentication
- `POST /auth/login` - Login endpoint

### Customer Endpoints
- `GET /customer/cheques` - Get customer's cheques
- `POST /customer/upload` - Upload cheque image

### Employee Endpoints
- `GET /employee/cheques` - Get all cheques
- `GET /employee/cheque/<id>` - Get cheque details
- `POST /employee/approve/<id>` - Approve cheque
- `POST /employee/reject/<id>` - Reject cheque

See `backend-README.md` for detailed API documentation.

## 🔧 Configuration

### Environment Variables (Optional)

Create a `.env` file in the root directory:

```env
# JWT Secret Key (use a strong random string in production)
BANK_OCR_JWT_SECRET=your-secret-key-here

# AES Encryption Key (32-byte key in hex format)
BANK_OCR_AES_KEY=your-32-byte-hex-key-here
```

If not set, the backend will use default development keys (not recommended for production).

## 🏗️ Development

### Frontend Development
- Hot reload enabled
- Runs on Vite dev server
- API calls proxy to `http://localhost:5000`

### Backend Development
- Debug mode enabled
- Database auto-initializes on first run
- CORS enabled for frontend integration

## 📦 Building for Production

### Frontend
```bash
npm run build
```
Output will be in the `dist/` directory.

### Backend
For production deployment:
1. Set proper environment variables
2. Use a production WSGI server (e.g., Gunicorn)
3. Configure proper CORS origins
4. Use a production database (PostgreSQL recommended)

## 🧪 Testing

### Manual Testing Flow

1. **Login as Customer:**
   - Use `customer@example.com` / `password`
   - Upload a cheque image
   - View your submitted cheques

2. **Login as Employee:**
   - Use `employee@example.com` / `password`
   - View all submitted cheques
   - Click "View Details" on any cheque
   - Review OCR text and signature score
   - Approve or reject the cheque

3. **Verify Status Updates:**
   - Log back in as customer
   - Check that cheque status has been updated

## 🔒 Security Considerations

- **Production Deployment:**
  - Set strong `BANK_OCR_JWT_SECRET` and `BANK_OCR_AES_KEY`
  - Use HTTPS
  - Restrict CORS to your frontend domain
  - Use a production database (PostgreSQL)
  - Implement rate limiting
  - Add input validation and sanitization
  - Set up proper logging and monitoring

## 📝 Future Enhancements

- [ ] Replace pytesseract with advanced CRNN model
- [ ] Implement real signature verification
- [ ] Add amount extraction from OCR text
- [ ] Add audit logging
- [ ] Implement email notifications
- [ ] Add cheque image preprocessing
- [ ] Support multiple image formats
- [ ] Add batch processing
- [ ] Implement file size limits
- [ ] Add progress tracking for OCR processing

## 📚 Documentation

- **Frontend:** See inline code comments and component structure
- **Backend:** See `backend-README.md` for detailed API documentation
- **Database Schema:** See `backend-README.md` for table structures

## 🐛 Troubleshooting

### OCR Not Working
- Ensure Tesseract OCR is installed
- Check that pytesseract can find the Tesseract executable
- On Windows, you may need to set the path in `app.py`

### Database Errors
- Ensure the `data` directory is writable
- Delete `data/db.sqlite3` to reset the database

### CORS Errors
- Backend is configured to allow CORS from any origin in development
- For production, restrict CORS to your frontend domain

### Port Conflicts
- Backend runs on port 5000 (change in `app.py`)
- Frontend runs on port 3000 (change in `vite.config.js`)

## 📄 License

This project is provided as-is for educational and development purposes.

## 👥 Contributing

This is a production-style codebase ready for deployment. Feel free to extend and customize for your needs.

---

**Built with ❤️ for secure cheque processing**
