# GridSense AI: Smart Energy Digital Twin with Predictive Optimization

GridSense AI is a full-stack building energy analytics and Digital Twin platform implementing the 7-stage methodology:

**COLLECT → CLEAN → REPRESENT → PREDICT → DETECT → OPTIMIZE → VISUALIZE**

---

## Architecture & Project Structure

- **`frontend/`**: Vanilla HTML5, CSS3, Tailwind CSS, ES Modules, Plotly.js, and Firebase Web SDK (`index.html`, `login.html`, `register.html`, `dashboard.html`).
- **`backend/`**: Python FastAPI backend with Firebase Admin SDK verification, Firestore batch persistence, Firebase Storage archival, CSV cleaning (`csv_processor.py`), Software Digital Twin (`digital_twin/`), Scikit-learn Forecasting (`forecasting/`), Isolation Forest + statistical Anomaly Detection (`anomaly_detection/`), and rule-based Optimization (`optimization/`).
- **`scripts/seed_demo_data.py`**: Idempotent Firestore seeder for `"GridSense Demo Building"` (`DEMO DATA`).
- **`firestore.rules`**, **`firestore.indexes.json`**, **`storage.rules`**, **`firebase.json`**, **`.firebaserc`**: Firebase project configuration for `gridsense-ai-16dcc`.
- **`tests/`**: Automated unit and API integration tests (`pytest`).

---

## 1. Firebase Console Prerequisites

Before running the live database and authentication flows in Firebase project **`gridsense-ai-16dcc`**:

1. **Authentication**: Enable **Email/Password** under *Build → Authentication → Sign-in method*.
2. **Firestore Database**: Create the Firestore database in production mode, then deploy rules & indexes (see below).
3. **Firebase Storage**: Enable Storage if you want uploaded raw CSV files archived in `uploads/{uid}/{buildingId}/`.
4. **Service Account Key (Local Development Only)**:
   - In Firebase Console → *Project Settings → Service Accounts*, click **Generate new private key**.
   - Save the JSON file outside `frontend/` (for example `./serviceAccountKey.json` at the repo root — already gitignored).
   - Copy `.env.example` to `.env` and ensure `GOOGLE_APPLICATION_CREDENTIALS=./serviceAccountKey.json`.

---

## 2. Deploy Firestore Rules, Indexes & Storage Rules

```bash
firebase login
firebase use gridsense-ai-16dcc
firebase deploy --only firestore:rules,firestore:indexes,storage
```

---

## 3. Local Development Setup

### Backend (FastAPI)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
# Place your Firebase Admin serviceAccountKey.json at ./serviceAccountKey.json
```

Seed the demonstration building (`GridSense Demo Building`) idempotently:

```bash
python scripts/seed_demo_data.py
```

Start the FastAPI backend:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Verify health at `http://localhost:8000/api/health` and interactive docs at `http://localhost:8000/docs`.

### Frontend

Serve `frontend/` over HTTP (required for ES modules & Firebase Auth):

```bash
firebase serve --only hosting --port 5000
# or: python3 -m http.server 5000 --directory frontend
```

Open `http://localhost:5000` in your browser.

---

## 4. Running Automated Tests

```bash
.venv/bin/python -m pytest -v tests
```

---

## 5. Production Deployment

### A. Deploy Backend to Google Cloud Run

Ensure the Google Cloud CLI (`gcloud`) is installed and authenticated:

```bash
gcloud auth login
gcloud config set project gridsense-ai-16dcc

gcloud run deploy gridsense-ai-api \
  --source . \
  --dockerfile backend/Dockerfile \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars FIREBASE_PROJECT_ID=gridsense-ai-16dcc,FIREBASE_STORAGE_BUCKET=gridsense-ai-16dcc.firebasestorage.app,CORS_ORIGINS=https://gridsense-ai-16dcc.web.app,https://gridsense-ai-16dcc.firebaseapp.com
```

> On Google Cloud Run, Firebase Admin SDK automatically uses Application Default Credentials (no `serviceAccountKey.json` file needed in the container). Ensure the Cloud Run runtime service account has the **Cloud Datastore User** and **Storage Object Admin** (or **Storage Object Creator**) IAM roles.

Copy the deployed Cloud Run URL (e.g. `https://gridsense-ai-api-xxxxx-uc.a.run.app`) and set it in **Building & Account → Backend API Endpoint** in the dashboard (or inject `window.GRIDSENSE_API_URL` in `frontend/dashboard.html`).

### B. Deploy Frontend to Firebase Hosting

```bash
firebase deploy --only hosting
```

Your live application will be available at `https://gridsense-ai-16dcc.web.app`.
