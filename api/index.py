
# ==========================================
# JalRakshak - Flask Backend
# ==========================================

import os
import requests

from flask import Flask, request, jsonify
from flask_cors import CORS
from functools import wraps


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = Flask(__name__)

CORS(app)


# ==========================================
# SUPABASE CONFIGURATION
# ==========================================

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

BUCKET = os.getenv("SUPABASE_BUCKET", "leak-photos")


# Check whether Supabase is configured
def configured():
    return bool(
        SUPABASE_URL
        and SUPABASE_ANON_KEY
        and SUPABASE_SERVICE_ROLE_KEY
    )


# Generate admin request headers
def admin_headers():
    return {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json"
    }


# ==========================================
# AUTHENTICATION FUNCTIONS
# ==========================================

# Get access token from request headers
def user_token():
    h = request.headers.get("Authorization", "")

    return h[7:] if h.startswith("Bearer ") else None


# Get currently authenticated user
def current_user():
    token = user_token()

    if not token or not configured():
        return None

    r = requests.get(
        f"{SUPABASE_URL}/auth/v1/user",
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {token}"
        },
        timeout=15
    )

    return r.json() if r.ok else None


# Require authentication for protected routes
def require_user(fn):

    @wraps(fn)
    def wrapper(*args, **kwargs):

        user = current_user()

        if not user:
            return jsonify({
                "error": "Please sign in again."
            }), 401

        return fn(user, *args, **kwargs)

    return wrapper


# ==========================================
# ADMIN VERIFICATION
# ==========================================

def is_admin(user_id):

    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/user_roles",
        headers=admin_headers(),
        params={
            "user_id": f"eq.{user_id}",
            "role": "eq.admin",
            "select": "user_id"
        },
        timeout=15
    )

    return r.ok and len(r.json()) > 0


# ==========================================
# HEALTH CHECK API
# ==========================================

@app.get("/api/health")
def health():

    return jsonify({
        "ok": True,
        "configured": configured()
    })


# ==========================================
# USER REGISTRATION API
# ==========================================

@app.post("/api/register")
def register():

    if not configured():
        return jsonify({
            "error": "Server is not configured. Add Supabase environment variables."
        }), 500

    data = request.get_json(silent=True) or {}

    payload = {
        "email": data.get("email"),
        "password": data.get("password"),
        "data": {
            "full_name": data.get("full_name", "")
        }
    }

    r = requests.post(
        f"{SUPABASE_URL}/auth/v1/signup",
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# USER LOGIN API
# ==========================================

@app.post("/api/login")
def login():

    if not configured():
        return jsonify({
            "error": "Server is not configured. Add Supabase environment variables."
        }), 500

    data = request.get_json(silent=True) or {}

    r = requests.post(
        f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Content-Type": "application/json"
        },
        json={
            "email": data.get("email"),
            "password": data.get("password")
        },
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# CURRENT USER API
# ==========================================

@app.get("/api/me")
@require_user
def me(user):

    return jsonify({
        "user": user,
        "is_admin": is_admin(user["id"])
    })


# ==========================================
# CREATE WATER LEAKAGE REPORT
# ==========================================

@app.post("/api/reports")
@require_user
def create_report(user):

    data = request.get_json(silent=True) or {}

    required = [
        "title",
        "description",
        "category"
    ]

    if any(not data.get(k) for k in required):
        return jsonify({
            "error": "Title, description and category are required."
        }), 400

    row = {
        "user_id": user["id"],
        "title": data["title"],
        "description": data["description"],
        "category": data["category"],
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "photo_url": data.get("photo_url"),
        "status": "pending"
    }

    r = requests.post(
        f"{SUPABASE_URL}/rest/v1/reports",
        headers={
            **admin_headers(),
            "Prefer": "return=representation"
        },
        json=row,
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# USER DASHBOARD API
# ==========================================

@app.get("/api/reports/mine")
@require_user
def my_reports(user):

    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/reports",
        headers=admin_headers(),
        params={
            "user_id": f"eq.{user['id']}",
            "select": "*",
            "order": "created_at.desc"
        },
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# PUBLIC REPORTS API
# ==========================================

@app.get("/api/reports/public")
def public_reports():

    if not configured():
        return jsonify({
            "error": "Server is not configured."
        }), 500

    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/reports",
        headers=admin_headers(),
        params={
            "status": "in.(verified,in_progress,resolved)",
            "select": (
                "id,title,description,category,latitude,"
                "longitude,status,created_at,photo_url"
            )
        },
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# ADMIN REPORTS API
# ==========================================

@app.get("/api/admin/reports")
@require_user
def admin_reports(user):

    if not is_admin(user["id"]):
        return jsonify({
            "error": "Admin access required."
        }), 403

    r = requests.get(
        f"{SUPABASE_URL}/rest/v1/reports",
        headers=admin_headers(),
        params={
            "select": "*",
            "order": "created_at.desc"
        },
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# UPDATE REPORT STATUS API
# ==========================================

@app.patch("/api/admin/reports/<report_id>")
@require_user
def update_report(user, report_id):

    if not is_admin(user["id"]):
        return jsonify({
            "error": "Admin access required."
        }), 403

    data = request.get_json(silent=True) or {}

    allowed = {
        "pending",
        "verified",
        "in_progress",
        "resolved",
        "rejected"
    }

    if data.get("status") not in allowed:
        return jsonify({
            "error": "Invalid status."
        }), 400

    r = requests.patch(
        f"{SUPABASE_URL}/rest/v1/reports",
        headers={
            **admin_headers(),
            "Prefer": "return=representation"
        },
        params={
            "id": f"eq.{report_id}"
        },
        json={
            "status": data["status"]
        },
        timeout=20
    )

    return (
        r.text,
        r.status_code,
        {"Content-Type": "application/json"}
    )


# ==========================================
# VERCEL SERVERLESS ENTRY POINT
# ==========================================
