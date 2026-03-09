# 🚀 SocialSchedule Pro - Quick Setup Guide

## ⚡ Express Setup (5 Minutes)

### 1. Prerequisites Check
```bash
python --version    # Should be 3.8+
psql --version     # PostgreSQL should be installed
```

### 2. Database Setup
```sql
-- Connect to PostgreSQL as admin
psql -U postgres

-- Create database and user
CREATE DATABASE perfinsight;
CREATE USER perfuser WITH ENCRYPTED PASSWORD 'perfpass';
GRANT ALL PRIVILEGES ON DATABASE perfinsight TO perfuser;
\q
```

### 3. Application Setup
```bash
# Navigate to project folder
cd SocialSchedulePro

# Create virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate
# OR (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python database.py
```

### 4. Create Sample Data
```bash
# Create Team 2 with comprehensive sample data
python final_team2_data.py
```

### 5. Run Application
```bash
python start_app.py
```

### 6. Access Dashboard
1. Open browser: `http://127.0.0.1:5000`
2. Select "Development Team 2" from dropdown
3. Navigate to metrics to see PR Quality and Code Quality

## 🎯 Expected Result
You should see a dashboard with:
- Colorful metric cards with gradients
- PR Quality metrics (left column)
- Code Quality & Complexity (right column)
- Interactive charts and visualizations

## ❌ Common Issues

**Database Error**: Ensure PostgreSQL is running
```bash
# Windows
net start postgresql-x64-14
# macOS
brew services start postgresql
```

**Module Not Found**: Activate virtual environment
```bash
venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux
```

**Port In Use**: Kill existing Python process or change port

**Empty Dashboard**: Run sample data script: `python final_team2_data.py`

## 📧 Quick Test
1. Start app: `python start_app.py`
2. Visit: `http://127.0.0.1:5000`
3. Select: "Development Team 2"
4. Should see: Colorful metrics dashboard

## 📝 Environment File (.env)
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=perfinsight
DB_USER=perfuser
DB_PASSWORD=perfpass
FLASK_ENV=development
FLASK_DEBUG=True
SESSION_SECRET=your-secret-key-here
``` 