"""Main FastAPI application entrypoint for AI Agent Ticketing System."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

from app.database.database import init_db, close_db
from app.routes import chat, ticket, auth

# Load environment variables
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events.
    
    Startup: Initialize database tables
    Shutdown: Close database connections
    """
    # Startup
    print("🚀 Starting AI Agent Ticketing System...")
    await init_db()
    print("✅ Database initialized")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down...")
    await close_db()
    print("✅ Database connections closed")


# Create FastAPI app
app = FastAPI(
    title=os.getenv("APP_NAME", "AI Agent Ticketing System"),
    version=os.getenv("APP_VERSION", "1.0.0"),
    description="""
    AI Agent Ticketing System - Intelligent ticket management with Jira integration.
    
    ## Features
    
    * **Chat with AI Agent**: Natural language interaction for creating tickets
    * **Automatic Ticket Detection**: AI determines when to create tickets
    * **Jira Integration**: Seamlessly creates and tracks tickets in Jira
    * **Status Tracking**: Real-time status updates from Jira
    * **Chat History**: View conversation history
    
    ## Workflow
    
    1. User chats with AI agent
    2. AI analyzes message and determines if ticket is needed
    3. If needed, extracts ticket details and creates Jira ticket
    4. Stores ticket in database with pending status
    5. Manager reviews in Jira and approves/rejects
    6. User can check ticket status at any time
    """,
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router)
app.include_router(ticket.router)
app.include_router(auth.router)

@app.get("/")
async def root():
    """Serve the chat frontend."""
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chat.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path, media_type="text/html")
    return {
        "message": "Welcome to AI Agent Ticketing System API",
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "docs": "/docs",
        "endpoints": {
            "chat": "/chat",
            "ticket_status": "/ticket/{ticket_id}",
            "list_tickets": "/ticket",
            "chat_history": "/chat/history"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "AI Agent Ticketing System"
    }


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "True").lower() == "true"
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port,
        reload=debug,
    )
