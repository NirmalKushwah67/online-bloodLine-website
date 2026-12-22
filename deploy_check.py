"""Pre-deployment readiness check for BloodLine+ (Vercel + PostgreSQL).

Reads only process environment variables (does not load .env) and never prints
or saves secret values, passwords, or database URLs.
"""

import os
import sys
from urllib.parse import urlparse


REQUIRED_VARS = ("DEBUG", "SECRET_KEY", "ALLOWED_HOSTS", "DATABASE_URL")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", ""}


def _safe_db_error_reason(exc):
    """Return a short, secret-free hint describing a database error."""
    name = type(exc).__name__
    msg = str(exc).lower()
    if "password authentication failed" in msg or "authentication" in msg:
        return f"{name}: authentication failed (check username/password or URL-encoding)"
    if "timeout" in msg or "timed out" in msg:
        return f"{name}: connection timed out (check host, port, or firewall)"
    if "refused" in msg:
        return f"{name}: connection refused (database unreachable)"
    if "ssl" in msg:
        return f"{name}: SSL error (try ?sslmode=require)"
    if "could not translate host name" in msg or "name or service not known" in msg:
        return f"{name}: DNS lookup failed (check database host)"
    if "does not exist" in msg:
        return f"{name}: database or table does not exist (run migrate)"
    return f"{name}: connection failed"


def main():
    issues = []
    warnings = []

    print("=== BloodLine+ Vercel Deployment Check ===")

    # 1. Check required environment variables (SET / MISSING only — never print values)
    print("\n[1] Environment Variables:")
    env_present = {}
    for var in REQUIRED_VARS:
        raw = os.environ.get(var, "")
        is_set = bool(raw.strip())
        env_present[var] = is_set
        print(f"  {var}: {'SET' if is_set else 'MISSING'}")
        if not is_set:
            issues.append(f"Set environment variable {var}.")

    debug_val = os.environ.get("DEBUG", "").strip()
    if env_present["DEBUG"] and debug_val.lower() in ("true", "1", "t"):
        warnings.append("DEBUG appears to be enabled; set DEBUG=False for Vercel production.")

    # 2. Validate SECRET_KEY strength without printing it
    print("\n[2] SECRET_KEY Check:")
    secret_key = os.environ.get("SECRET_KEY", "").strip()
    if not secret_key:
        print("  SKIP: SECRET_KEY is MISSING")
    elif secret_key.startswith("django-insecure-"):
        print("  WARN: SECRET_KEY starts with 'django-insecure-'")
        issues.append("Replace SECRET_KEY with a strong random value (not 'django-insecure-').")
    elif len(secret_key) < 50:
        print(f"  WARN: SECRET_KEY is shorter than 50 characters (length={len(secret_key)})")
        warnings.append("Generate a SECRET_KEY of at least 50 characters.")
    else:
        print("  PASS: SECRET_KEY length >= 50 and not django-insecure-")

    # 3. Validate DATABASE_URL scheme & host without printing URL/password
    print("\n[3] DATABASE_URL Format Check:")
    db_url = os.environ.get("DATABASE_URL", "").strip()
    db_url_ok = False
    if not db_url:
        print("  SKIP: DATABASE_URL is MISSING")
    elif not (db_url.startswith("postgresql://") or db_url.startswith("postgres://")):
        print("  FAIL: DATABASE_URL does not start with postgresql:// or postgres://")
        issues.append("Use a PostgreSQL DATABASE_URL starting with postgresql:// or postgres://.")
    else:
        parsed = urlparse(db_url)
        host = (parsed.hostname or "").lower()
        if host in LOCAL_HOSTS:
            print("  FAIL: DATABASE_URL points at localhost (hosted DB required for Vercel)")
            issues.append("Replace localhost DATABASE_URL with a hosted PostgreSQL database (e.g., Neon/Supabase).")
        else:
            print("  PASS: PostgreSQL scheme detected and host is not localhost")
            db_url_ok = True

    # 4. Test database connection and report migrations & row counts
    print("\n[4] Database Connection, Migrations & Counts:")
    if not db_url_ok:
        print("  SKIP: Fix DATABASE_URL before testing connection")
    else:
        conn_ok = False
        try:
            import psycopg

            with psycopg.connect(db_url, connect_timeout=5) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1;")
            print("  DB Connection: PASS")
            conn_ok = True
        except Exception as exc:
            reason = _safe_db_error_reason(exc)
            print(f"  DB Connection: FAIL ({reason})")
            issues.append(f"Fix database connectivity ({reason}).")

        if conn_ok and env_present["SECRET_KEY"] and env_present["ALLOWED_HOSTS"]:
            try:
                os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
                import django

                django.setup()
                from django.db import connection
                from django.db.migrations.executor import MigrationExecutor

                executor = MigrationExecutor(connection)
                targets = executor.loader.graph.leaf_nodes()
                unapplied = executor.migration_plan(targets)
                if unapplied:
                    print(f"  Migrations: PENDING ({len(unapplied)} unapplied migration(s))")
                    issues.append("Run 'python manage.py migrate' against the hosted database.")
                else:
                    print("  Migrations: PASS (all migrations applied)")

                try:
                    from users.models import User
                    from hospitals.models import Hospital
                    from blood_requests.models import BloodRequest

                    users_count = User.objects.count()
                    blood_banks_count = Hospital.objects.filter(hospital_type="BLOOD_BANK").count()
                    requests_count = BloodRequest.objects.count()
                    print(
                        f"  Counts: users={users_count}, "
                        f"blood_banks={blood_banks_count}, "
                        f"requests={requests_count}"
                    )
                    if users_count == 0:
                        warnings.append("No users exist yet; run 'python manage.py createsuperuser'.")
                except Exception as exc:
                    print(f"  Counts: UNAVAILABLE ({_safe_db_error_reason(exc)})")
            except Exception as exc:
                print(f"  Django Check: FAIL ({_safe_db_error_reason(exc)})")
                issues.append("Fix Django settings/migration error before deploying.")
        elif conn_ok:
            print("  Migrations & Counts: SKIP (set SECRET_KEY and ALLOWED_HOSTS to run Django checks)")

    # 5. Summary
    print("\n=== SUMMARY ===")
    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  - {w}")

    if not issues:
        print("Status: READY")
        return 0

    print("Status: NOT READY")
    print("Fix these items:")
    for item in issues:
        print(f"  - {item}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
