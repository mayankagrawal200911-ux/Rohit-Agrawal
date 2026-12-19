# Sandeep Traders — website for GitHub + Render

## Included
- Public bilingual-friendly shop website
- Private admin login and dashboard
- Edit shop name, owner, phone, address and About text
- Upload/delete shop gallery photos
- Add/delete general catalogue entries and upload their photos
- Change admin password

## Initial admin login
- Username: `admin`
- Password: `MAYANK` (uppercase)

**Security:** `MAYANK` is the requested initial password, but it is easy to guess. After first login, use the Admin dashboard's “Change admin password” section to set a strong private password. Do not publish passwords in GitHub.

## Run locally
```bash
python -m pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000` and `/admin/login`.

## Publish with GitHub + Render
1. Create a GitHub repository and upload all files in this folder (not the ZIP itself).
2. In Render, choose **New → Blueprint** (or create a Web Service) and connect the GitHub repository.
3. If using a Web Service manually:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
   - Add environment variable `ADMIN_PASSWORD` with a strong password (recommended; this overrides the initial MAYANK password on first database creation).
   - Add environment variable `SECRET_KEY` with a long random value.
   - Add environment variable `DATA_DIR` set to `/var/data`.
   - Attach a persistent disk mounted at `/var/data` so the SQLite database and uploaded photos survive deploys.
4. Deploy and open the Render URL. Visit `/admin/login`.

The included `render.yaml` provides a Blueprint configuration with a persistent disk. Review environment variables and disk settings in Render before deploying.

## Important notes
- Do not put real passwords or private secrets in GitHub.
- If the database has already been created, changing `ADMIN_PASSWORD` does not overwrite the existing admin password. Use the dashboard password-change form.
- Obtain permission before publishing identifiable farmer/customer photographs.
- Catalogue is for general, non-hazardous farm supplies and informational content. It does not support online ordering or purchasing pesticides or weedicides.
- Before using publicly, test the admin login, photo uploads, password change and mobile layout.
