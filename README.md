<<<<<<< HEAD
# AI Face Attendance System

Real-time attendance marking using face recognition. No raw images stored — only encrypted face vectors.

## Features
- **Hybrid recognition**: LBPH (fast) + ArcFace CNN (accurate)
- **Privacy-first**: Face images never stored; only AES-256-GCM encrypted vectors
- **Real-time**: WebSocket camera feed with live face detection overlay
- **Auto-mark**: Attendance marked automatically on face recognition
- **Duplicate protection**: One attendance per student per day
- **Reports**: Daily log and date-range reports

## Architecture
```
Browser Camera → WebSocket → FastAPI → LBPH shortlist → CNN verify → Mark attendance
                                    ↓
                              Neon PostgreSQL (pgvector)
```

## Quick Start

### 1. Prerequisites
- Python 3.11+
- Neon PostgreSQL account (free tier works)

### 2. Setup database
Run `scripts/schema.sql` in your Neon SQL editor.

### 3. Configure environment
```bash
cp .env.example .env
# Edit .env and set DATABASE_URL to your Neon connection string
```

Generate a secure encryption key:
```python
import base64, os
print(base64.b64encode(os.urandom(32)).decode())
```

### 4. Install dependencies
```bash
python -m venv venv
.\venv\Scripts\activate          # Windows
# source venv/bin/activate       # Linux/Mac

pip install -r requirements.txt
```

### 5. Create admin user
```bash
python scripts/setup.py
```

### 6. Start server
```bash
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

## Usage

### Enroll a student
1. Go to **Students** tab
2. Click **+ Add Student**
3. Click **Give Consent**
4. Click **📸 Enroll** and upload 3–10 face photos
5. Student is now enrolled

### Mark attendance
1. Go to **Live Attendance** tab
2. Click **▶ Start Camera**
3. Students walk in front of camera
4. Attendance is marked automatically

### View records
- **Today's Log**: Real-time attendance for current day
- **Reports**: Attendance summary by date range

## API Endpoints
- `POST /api/v1/auth/token` — Login
- `POST /api/v1/students/` — Create student
- `POST /api/v1/students/{id}/enroll` — Enroll face photos
- `WS /api/v1/attendance/ws/{institution_id}` — Live recognition
- `GET /api/v1/attendance/today` — Today's attendance
- `GET /api/v1/attendance/report` — Date range report
- Full docs: http://127.0.0.1:8000/docs

## Privacy & Security
- Raw face images are **never stored**
- LBPH histograms encrypted with **AES-256-GCM**
- CNN vectors stored as **pgvector** in Neon
- All API endpoints require **JWT authentication**
- Student consent must be recorded before enrollment
=======
# attendance_system
>>>>>>> e23f1fe243603b595ba3e7a3caf9bf6fadb58cbb
