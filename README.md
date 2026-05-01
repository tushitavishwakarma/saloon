# 💇‍♀️ Saloon Profit Tracker

A full-stack beauty saloon profit tracking app with automatic Excel export.

## 🚀 Run Locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the server
uvicorn main:app --reload

# 3. Open browser
# http://localhost:8000
```

**Default login:** `admin` / `saloon123`

## 🔧 Change Admin Password

Edit `.env` file:
```
ADMIN_USER=admin
ADMIN_PASS=your_new_password
SECRET_KEY=your-secret-key
```

## 🌐 Deploy on Render.com

1. Push code to GitHub
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo
4. Render auto-detects `render.yaml` config
5. Set environment variables: `ADMIN_USER`, `ADMIN_PASS`, `SECRET_KEY`
6. Deploy!

## 📁 Excel Export

Every entry auto-updates `data/saloon_data.xlsx` with:
- **Sheet 1:** Daily log of all entries
- **Sheet 2:** Monthly summary (auto-aggregated)

Download anytime from dashboard via the 📥 button.
