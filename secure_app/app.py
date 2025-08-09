import os
import time
from datetime import datetime, timezone
from flask import Flask, jsonify, request, make_response
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from .security import create_token, verify_token

def create_app() -> Flask:
    app = Flask(__name__)

    # Cross-site rules: restrict to allowed origins from environment
    allowed_origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]
    CORS(app, origins=allowed_origins, supports_credentials=False)

    # Rate limiting: simple in-memory by address; later we can move to Redis
    limiter = Limiter(
        key_func=get_remote_address,
        app=app,
        default_limits=["100 per 15 minutes"]
    )

    # Security headers on every response
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Tight policy for an interface-only service
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        # Strict-Transport-Security is meaningful over https; harmless locally
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains; preload"
        return response

    @app.get("/health")
    @limiter.limit("20 per minute")
    def health():
        return jsonify(status="ok", name=os.environ.get("APP_NAME", "secure-docker-api"))

    @app.get("/time")
    @limiter.limit("20 per minute")
    def current_time():
        now = datetime.now(timezone.utc).isoformat()
        return jsonify(utc_time=now)

    @app.post("/auth/token")
    @limiter.limit("10 per minute")
    def issue_token():
        data = request.get_json(silent=True) or {}
        username = data.get("username")
        password = data.get("password")

        expected_user = os.environ.get("INITIAL_ADMIN_USERNAME", "admin")
        expected_pass = os.environ.get("INITIAL_ADMIN_PASSWORD", "")

        if username == expected_user and password == expected_pass:
            token = create_token(subject=username)
            return jsonify(token=token, token_type="Bearer", lifetime_minutes=int(os.environ.get("JWT_LIFETIME_MINUTES", "60")))
        return make_response(jsonify(message="Invalid credentials"), 401)

    @app.get("/api/secret")
    @limiter.limit("20 per minute")
    def protected_example():
        # Expect header: Authorization: Bearer <token>
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            ok, payload, err = verify_token(parts[1])
            if ok:
                return jsonify(message=f"Hello {payload.get('sub')}, your token is valid.")
            return make_response(jsonify(message=err), 401)
        return make_response(jsonify(message="Missing or invalid Authorization header"), 401)

    return app

# Local development entry point (used by gunicorn in the container)
app = create_app()
