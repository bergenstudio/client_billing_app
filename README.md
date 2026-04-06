# Client Billing App

Local-first Streamlit app for tracking:

- clients and projects
- estimate line items
- actual purchases
- manual matching between estimate and actual rows
- reconciliation and CSV exports

## Requirements

- macOS, Windows, or Linux
- Python 3.9+

## Quick start

From Terminal:

```bash
cd /path/to/client_billing_app
python3 -m pip install -r requirements.txt
python3 -m streamlit run app/app.py
```

Then open the local URL Streamlit prints, usually:

```text
http://localhost:8501
```

## Mac one-click launcher

On Mac you can also double-click:

[`run_app.command`](/Users/samanthajuda/Projects/client_billing_app/run_app.command)

If macOS blocks it the first time:

1. Right-click the file.
2. Choose `Open`.
3. Confirm the prompt.

## Sharing with someone else

The easiest way is to zip the folder and send it.

If you want the recipient to start with a blank app:

- do not include `app/data/app.db`

If you want the recipient to receive your current data too:

- include `app/data/app.db`

## Project structure

```text
app/
  app.py
  db.py
  models.py
  calculations.py
  imports.py
  exports.py
  ui.py
  pages/
  data/
requirements.txt
run_app.command
```

## Push to GitHub

From Terminal inside this folder:

```bash
git status
git add .
git commit -m "Initial Streamlit MVP"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/client_billing_app.git
git push -u origin main
```

If the remote already exists, use:

```bash
git remote -v
```

To change it:

```bash
git remote set-url origin https://github.com/YOUR_USERNAME/client_billing_app.git
```

## Notes

- Data is stored locally in SQLite.
- This app is currently designed for one local user at a time.
- The current MVP supports create, delete, import/export, manual matching, and reconciliation views.
