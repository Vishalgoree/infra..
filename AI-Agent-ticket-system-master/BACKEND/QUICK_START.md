# Quick Start Guide - AI Agent Ticketing System

## 🚀 Get Running in 5 Minutes

### Step 1: Install Python Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Configure Environment
```bash
# Copy the template
copy .env.example .env

# Edit .env and add your credentials:
# - PostgreSQL connection string
# - Jira credentials (server, email, token, project key)
# - OpenAI API key
```

### Step 3: Setup PostgreSQL Database
```sql
-- Create database
CREATE DATABASE ai_ticketing;
```

### Step 4: Verify Setup
```bash
python test_setup.py
```

### Step 5: Run the Server
```bash
python run.py
```

### Step 6: Test the API
Open your browser to: http://localhost:8000/docs

---

## 📝 Minimal .env Configuration

```env
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/ai_ticketing
JIRA_SERVER=https://yourcompany.atlassian.net
JIRA_EMAIL=your.email@company.com
JIRA_API_TOKEN=your_token_here
JIRA_PROJECT_KEY=PROJ
OPENAI_API_KEY=sk-your_key_here
```

---

## 🧪 Quick Test

### Test 1: Chat with AI (No Ticket)
```bash
curl -X POST "http://localhost:8000/chat" ^
  -H "Content-Type: application/json" ^
  -d "{\"message\": \"Hello, how are you?\"}"
```

### Test 2: Create a Ticket
```bash
curl -X POST "http://localhost:8000/chat" ^
  -H "Content-Type: application/json" ^
  -d "{\"message\": \"The login page is broken! Showing 500 error.\"}"
```

### Test 3: Check Ticket Status
```bash
curl "http://localhost:8000/ticket/1"
```

---

## 🎯 What Happens Behind the Scenes

1. **Message sent** → AI analyzes it
2. **Ticket needed?** → Creates Jira ticket
3. **Saves to database** → Returns ticket ID
4. **Manager reviews** → Approves/Rejects in Jira
5. **User checks status** → Syncs from Jira

---

## 📚 Key URLs

| Purpose | URL |
|---------|-----|
| API Docs | http://localhost:8000/docs |
| Alternative Docs | http://localhost:8000/redoc |
| Health Check | http://localhost:8000/health |
| API Info | http://localhost:8000/ |

---

## 🆘 Common Issues

### Issue: "ModuleNotFoundError"
**Solution**: Run `pip install -r requirements.txt`

### Issue: "Database connection failed"
**Solution**: 
1. Check PostgreSQL is running
2. Verify DATABASE_URL in .env
3. Ensure database exists

### Issue: "Jira authentication failed"
**Solution**:
1. Verify JIRA_API_TOKEN is valid
2. Check JIRA_EMAIL matches your account
3. Ensure JIRA_SERVER URL is correct

### Issue: "OpenAI API error"
**Solution**:
1. Verify OPENAI_API_KEY is valid
2. Check you have API credits
3. Ensure no network blocks to OpenAI

---

## 🔑 Getting Your Jira API Token

1. Go to: https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Give it a name (e.g., "AI Ticketing System")
4. Copy the token immediately
5. Add to .env file

---

## ✅ Verification Checklist

- [ ] Python 3.9+ installed
- [ ] PostgreSQL running
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] `.env` file created with all credentials
- [ ] Database created
- [ ] `test_setup.py` passes all checks
- [ ] Server starts without errors
- [ ] Can access http://localhost:8000/docs
- [ ] Test chat endpoint works

---

## 📊 Project Structure at a Glance

```
backend/
├── .env                    # Your configuration (create this!)
├── requirements.txt        # Dependencies
├── run.py                 # Start server
├── test_setup.py          # Verify setup
└── app/
    ├── main.py            # FastAPI app
    ├── database/          # Database setup
    ├── models/            # Data models
    ├── routes/            # API endpoints
    └── services/          # Business logic
        ├── llm_service.py    # AI/LangChain
        └── jira_service.py   # Jira integration
```

---

## 🎓 Next Steps

1. ✅ Get the basic system running
2. 📖 Read `README.md` for detailed documentation
3. 🧪 Try examples from `API_EXAMPLES.md`
4. 🔧 Customize for your needs
5. 🚀 Deploy to production (add authentication first!)

---

## 💡 Pro Tips

- Use `DEBUG=True` in .env during development
- Check logs if something doesn't work
- Test with simple messages first
- Verify Jira integration separately
- Use the interactive docs at `/docs` for testing

---

**Need help?** Check:
1. `README.md` - Full documentation
2. `API_EXAMPLES.md` - Usage examples
3. `PROJECT_SUMMARY.md` - Technical overview
4. `/docs` endpoint - Interactive API testing

**Ready to go!** 🎉
