"""Firebase Admin SDK initialization for Firestore, Auth, and Storage."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Tuple

from fastapi import HTTPException, status
import firebase_admin
from firebase_admin import auth, credentials, firestore, storage
from google.auth.exceptions import DefaultCredentialsError

from backend.config import ROOT_DIR, get_settings

_firebase_app: Optional[firebase_admin.App] = None


def _resolve_credential_path(configured_path: str) -> Optional[Path]:
    candidates = []
    if configured_path:
        p = Path(configured_path)
        candidates.append(p if p.is_absolute() else ROOT_DIR / p)
    env_cred = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if env_cred:
        p = Path(env_cred)
        candidates.append(p if p.is_absolute() else ROOT_DIR / p)
    candidates.append(ROOT_DIR / "serviceAccountKey.json")

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def get_firebase_app() -> firebase_admin.App:
    """Initialize and return the singleton Firebase Admin app."""
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return _firebase_app

    settings = get_settings()
    cred_path = _resolve_credential_path(settings.google_application_credentials)
    options = {
        "projectId": settings.firebase_project_id,
        "storageBucket": settings.firebase_storage_bucket,
    }

    if cred_path is not None:
        cred = credentials.Certificate(str(cred_path))
        _firebase_app = firebase_admin.initialize_app(cred, options=options)
    else:
        try:
            cred = credentials.ApplicationDefault()
            _firebase_app = firebase_admin.initialize_app(cred, options=options)
        except DefaultCredentialsError:
            # Allows public-key ID token verification even before local serviceAccountKey.json is added
            _firebase_app = firebase_admin.initialize_app(options=options)

    return _firebase_app


def get_firestore_client() -> firestore.Client:
    """Return a Firestore client backed by the initialized Firebase Admin app."""
    app = get_firebase_app()
    try:
        return firestore.client(app=app)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Firestore Admin SDK credentials are not configured locally. "
                "Download your Firebase service account JSON from Firebase Console -> "
                "Project Settings -> Service Accounts, save it as serviceAccountKey.json "
                "in the project root, and copy .env.example to .env."
            ),
        ) from exc


def get_storage_bucket():
    """Return the configured Firebase Storage bucket."""
    app = get_firebase_app()
    return storage.bucket(app=app)


def verify_firebase_id_token(id_token: str) -> dict:
    """Verify a Firebase Auth ID token using Firebase Admin SDK."""
    get_firebase_app()
    return auth.verify_id_token(id_token)


def check_firebase_status() -> Tuple[bool, str]:
    """Return (configured, detail) without crashing if credentials are missing locally."""
    settings = get_settings()
    cred_path = _resolve_credential_path(settings.google_application_credentials)
    if cred_path is not None:
        return True, f"Service account loaded from {cred_path.name}"
    if os.environ.get("K_SERVICE"):
        return True, "Running on Cloud Run with Application Default Credentials"
    return False, (
        "No local serviceAccountKey.json found. Set GOOGLE_APPLICATION_CREDENTIALS "
        "in .env for local Firestore/Auth admin operations."
    )
