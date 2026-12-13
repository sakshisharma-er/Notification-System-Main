# Notification System (Django + React)

Full-stack notification system where admins manage all triggers and templates (WhatsApp, Email, Web Push) from a single admin table.

## Admin Login
- **Username:** `admin` (or `ADMIN_USERNAME` in `.env`)
- **Password:** `admin123` (or `ADMIN_PASSWORD` in `.env`)

## Triggers Included
1. `login` — User signs in on the website
2. `logout` — User signs out
3. `not_logged_in_1_day` — User has not visited for 24 hours
4. `not_logged_in_1_week` — User has not visited for 7 days
5. `password_reset` — User asks to reset password
6. `order_placed` — User completes a purchase

Additional triggers can be added directly from the Admin Panel.

## Environment Variables

### Backend (`backend/.env`)
- `DJANGO_SECRET_KEY`, `DEBUG`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`
- **WhatsApp (Meta Sandbox):** `WHATSAPP_ACCESS_TOKEN`, `PHONE_NUMBER_ID`
- **Email (Postmark / Brevo / Resend):** `POSTMARKAPP_TOKEN` + `POSTMARK_FROM_EMAIL` (or `BREVO_API_KEY` + `BREVO_FROM_EMAIL`, or `RESEND_API_KEY` + `RESEND_FROM_EMAIL`)
- **Web Push (OneSignal):** `ONESIGNAL_APP_ID`, `ONESIGNAL_REST_API_KEY`

### Frontend (`frontend/.env`)
- `VITE_API_URL` (e.g. `http://127.0.0.1:8000/api` locally, or your Render backend URL `/api` in production)

## Running Locally

### Backend
```bash
cd backend
.\venv\Scripts\python manage.py migrate
.\venv\Scripts\python manage.py runserver
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Deployment
- **Backend (Render):** Build command `pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`, Start command `gunicorn config.wsgi:application`.
- **Frontend (Vercel):** Set root directory to `frontend`, build command `npm run build`, output directory `dist`, and set `VITE_API_URL` to your Render backend URL.
