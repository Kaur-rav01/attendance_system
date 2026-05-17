-- schema.sql — Run this once on your Neon PostgreSQL database

-- Enable pgvector extension (Neon supports this)
CREATE EXTENSION IF NOT EXISTS vector;

-- Institutions
CREATE TABLE IF NOT EXISTS institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    code TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Users (admin/teacher)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    email TEXT NOT NULL UNIQUE,
    hashed_password TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'teacher')),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Students
CREATE TABLE IF NOT EXISTS students (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    student_code TEXT NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    consent_given BOOLEAN NOT NULL DEFAULT false,
    consent_date TIMESTAMPTZ,
    is_enrolled BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(institution_id, student_code)
);

-- Face vectors (encrypted biometric data)
CREATE TABLE IF NOT EXISTS face_vectors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL UNIQUE REFERENCES students(id) ON DELETE CASCADE,
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    cnn_vector vector(512),         -- ArcFace embedding for fast similarity search
    lbph_histogram BYTEA,           -- AES-256-GCM encrypted LBPH histogram
    lbph_label INTEGER NOT NULL,
    model_version TEXT DEFAULT 'v1',
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Index for fast vector similarity search
CREATE INDEX IF NOT EXISTS face_vectors_cnn_idx
    ON face_vectors USING ivfflat (cnn_vector vector_cosine_ops)
    WITH (lists = 100);

-- Classes
CREATE TABLE IF NOT EXISTS classes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    code TEXT NOT NULL,
    teacher_id UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(institution_id, code)
);

-- Attendance logs
CREATE TABLE IF NOT EXISTS attendance_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    class_id UUID REFERENCES classes(id) ON DELETE SET NULL,
    institution_id UUID NOT NULL REFERENCES institutions(id) ON DELETE CASCADE,
    marked_at TIMESTAMPTZ DEFAULT now(),
    confidence TEXT,
    method TEXT,     -- hybrid | cnn_only | lbph_only | manual
    status TEXT DEFAULT 'present' CHECK (status IN ('present', 'late', 'absent'))
);

CREATE INDEX IF NOT EXISTS attendance_logs_date_idx ON attendance_logs (institution_id, marked_at);
CREATE INDEX IF NOT EXISTS attendance_logs_student_idx ON attendance_logs (student_id, marked_at);
