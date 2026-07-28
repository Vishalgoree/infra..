# AI Agent Ticketing System

An intelligent ticketing system powered by LangChain, FastAPI, and Jira that uses AI to automatically detect when users need help and creates tickets accordingly.

## 🎯 Features

- **AI-Powered Chat Interface**: Natural language interaction with intelligent intent detection
- **Automatic Ticket Creation**: AI determines when to create tickets based on user messages
- **Jira Integration**: Seamlessly creates and syncs tickets with Jira
- **Real-time Status Tracking**: Fetch latest ticket status from Jira
- **PostgreSQL Database**: Persistent storage for messages and tickets
- **RESTful API**: Clean FastAPI endpoints for all operations

## 📋 System Flow

```
User Message → AI Analysis → Ticket Needed?
                                  ├─ YES → Create Jira Ticket → Save to DB → Return Ticket ID
                                  └─ NO → Generate Conversational Response

Manager in Jira → Approve/Reject Ticket

User Checks Status → Fetch from Jira → Update DB → Return Current Status
```

## 🛠️ Tech Stack

- **Backend Framework**: FastAPI
- **Database**: PostgreSQL with async SQLAlchemy
- **AI/LLM**: LangChain + OpenAI GPT-3.5
- **Ticketing**: Jira API
- **Language**: Python 3.9+

## 📦 Installation

### Prerequisites

- Python 3.9 or higher
- PostgreSQL database
- Jira account with API access
- OpenAI API key

### Setup Steps

1. **Clone the repository**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   
   Copy `.env.example` to `.env` and fill in your credentials:
   ```bash
   copy .env.example .env
   ```
   
   Edit `.env` with your actual values:
   ```env
   # Database
   DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/ai_ticketing
   
   # Jira
   JIRA_SERVER=https://your-domain.atlassian.net
   JIRA_EMAIL=your-email@example.com
   JIRA_API_TOKEN=your-api-token
   JIRA_PROJECT_KEY=PROJ
   
   # OpenAI
   OPENAI_API_KEY=sk-...
   ```

5. **Set up PostgreSQL database**
   ```sql
   CREATE DATABASE ai_ticketing;
   ```

6. **Run the application**
   ```bash
   # Development mode with auto-reload
   python -m app.main
   
   # Or using uvicorn directly
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

7. **Access the API**
   - API: http://localhost:8000
   - Interactive Docs: http://localhost:8000/docs
   - Alternative Docs: http://localhost:8000/redoc

## 🔑 Getting Jira API Token

1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. Give it a label and copy the token
4. Use your Atlassian account email and the token for authentication

## 📡 API Endpoints

### Chat Endpoints

#### `POST /chat`
Send a message to the AI agent.

**Request:**
```json
{
  "message": "I need access to the production database"
}
```

**Response:**
```json
{
  "response": "I understand you need assistance with: Database Access Request\n...",
  "ticket_created": true,
  "ticket_id": "1",
  "jira_ticket_id": "PROJ-123"
}
```

#### `GET /chat/history?limit=10`
Retrieve recent chat history.

### Ticket Endpoints

#### `GET /ticket/{ticket_id}`
Get detailed ticket information with latest status from Jira.

**Response:**
```json
{
  "ticket_id": 1,
  "jira_ticket_id": "PROJ-123",
  "title": "Database Access Request",
  "description": "User needs production database access",
  "priority": "high",
  "category": "access",
  "status": "pending",
  "created_at": "2024-01-15T10:30:00",
  "updated_at": "2024-01-15T10:30:00",
  "ai_response": "Your ticket PROJ-123 is currently pending..."
}
```

#### `GET /ticket?status=pending&limit=20`
List all tickets with optional status filter.

#### `PUT /ticket/{ticket_id}/refresh`
Manually refresh ticket status from Jira.

### System Endpoints

#### `GET /`
API information and available endpoints.

#### `GET /health`
Health check endpoint.

## 🧪 Example Usage

### Creating a Ticket

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "The login page is broken and showing 500 error"}'
```

### Checking Ticket Status

```bash
curl "http://localhost:8000/ticket/1"
```

### Listing All Pending Tickets

```bash
curl "http://localhost:8000/ticket?status=pending"
```

## 🏗️ Project Structure

```
app/
├── main.py                 # FastAPI application entrypoint
├── database/
│   ├── database.py        # Database connection and session management
│   └── __init__.py
├── models/
│   ├── ticket.py          # SQLAlchemy models (Message, Ticket)
│   └── __init__.py
├── routes/
│   ├── chat.py            # Chat endpoints
│   ├── ticket.py          # Ticket endpoints
│   └── __init__.py
└── services/
    ├── llm_service.py     # LangChain AI service
    ├── jira_service.py    # Jira API integration
    └── __init__.py
```

## 🔄 Workflow Details

### Ticket Creation Flow

1. User sends message via `/chat` endpoint
2. LLM analyzes message to determine if ticket is needed
3. If needed, LLM extracts:
   - Title
   - Description
   - Priority (low/medium/high/critical)
   - Category (bug/feature/support/access)
4. System creates Jira ticket
5. Ticket saved to database with `pending` status
6. Returns ticket ID and Jira ticket ID to user

### Status Check Flow

1. User requests ticket status via `/ticket/{id}`
2. System fetches current status from Jira
3. Local database updated if status changed
4. AI generates appropriate status message
5. Returns full ticket details with AI response

### Manager Workflow

1. Manager receives notification in Jira
2. Reviews ticket details
3. Approves or rejects in Jira
4. Status automatically synced when user checks

## 🛡️ Status Mapping

| Jira Status | Internal Status |
|-------------|-----------------|
| To Do, Open, In Progress, In Review | pending |
| Done, Closed, Resolved | approved |
| Won't Do, Cancelled, Rejected | rejected |

## 🐛 Troubleshooting

### Database Connection Issues
- Ensure PostgreSQL is running
- Verify DATABASE_URL is correct
- Check that database exists

### Jira Authentication Errors
- Verify JIRA_API_TOKEN is valid
- Ensure JIRA_EMAIL matches your Atlassian account
- Check JIRA_SERVER URL is correct

### OpenAI API Errors
- Verify OPENAI_API_KEY is valid
- Check you have sufficient API credits
- Ensure network can reach OpenAI API

## 📝 Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | postgresql+asyncpg://user:pass@localhost/db |
| JIRA_SERVER | Jira server URL | https://company.atlassian.net |
| JIRA_EMAIL | Jira account email | user@company.com |
| JIRA_API_TOKEN | Jira API token | abcd1234... |
| JIRA_PROJECT_KEY | Jira project key | PROJ |
| OPENAI_API_KEY | OpenAI API key | sk-... |
| APP_NAME | Application name | AI Agent Ticketing System |
| APP_VERSION | Application version | 1.0.0 |
| DEBUG | Debug mode | True/False |

## 🚀 Production Deployment

1. Set `DEBUG=False` in `.env`
2. Configure proper CORS origins in `main.py`
3. Use production-grade ASGI server (gunicorn + uvicorn)
4. Set up reverse proxy (nginx)
5. Enable HTTPS
6. Use environment-specific database credentials
7. Set up database backups
8. Configure logging and monitoring

## 📄 License

MIT License - feel free to use this project for your needs.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
