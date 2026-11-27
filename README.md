# JalRakshak — updated multi-page starter

A Flask + Supabase + Vercel starter with separate Home, Login, Register, Report, Dashboard and Admin pages.

## Files
- `public/`: static HTML, CSS and browser JavaScript
- `api/index.py`: Flask API
- `supabase_schema.sql`: database tables
- `vercel.json`: Vercel deployment configuration

## 1. Supabase setup
1. Create a Supabase project.
2. In SQL Editor, run all of `supabase_schema.sql`.
3. In Storage, create a bucket named `leak-photos`. This starter currently stores a `photo_url` field but does not yet implement photo upload.
4. Copy Project URL, anon/publishable key, and service-role/secret key for server environment variables.

## 2. Local environment
Create a local `.env` file from `.env.example` and fill in values. Do not commit `.env`.
Install dependencies:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```
For local full-stack testing, use Vercel CLI (`vercel dev`) after installing/configuring it. The Flask API alone does not serve the static HTML pages.

## 3. GitHub
Create a private repository named `JalRakshak`. Upload the project files, excluding `.env`, `.venv`, `venv`, and `__pycache__`.

## 4. Vercel
Import the GitHub repository into Vercel. Add these Environment Variables in Project Settings:
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_ROLE_KEY`
- `SUPABASE_BUCKET` = `leak-photos`

Deploy and test the pages.

## 5. Give an account admin access
After a user registers and confirms their email (if confirmation is enabled), find their UUID in Supabase Authentication > Users. In Table Editor > `user_roles`, insert that UUID and set role to `admin`. The user must sign in again.

## Important limitations
This is an educational starter, not a production municipal service. It does not yet implement photo upload, a live public map, email/SMS alerts, or municipal dispatch. Public reports endpoint returns reviewed statuses only. Add appropriate validation, rate limiting, audit logs, and security review before real-world deployment.

Never put the Supabase service-role/secret key in frontend JavaScript or GitHub.
