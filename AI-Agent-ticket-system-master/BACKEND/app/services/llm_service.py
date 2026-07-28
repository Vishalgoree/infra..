"""LLM service for understanding user requests and extracting ticket information."""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from typing import Optional, AsyncGenerator
import os
from dotenv import load_dotenv
import json

load_dotenv()


class TicketRequest(BaseModel):
    """Model for extracted ticket information."""
    needs_ticket: bool = Field(description="Whether the user's request requires creating a ticket")
    title: Optional[str] = Field(None, description="Brief title for the ticket")
    description: Optional[str] = Field(None, description="Detailed description of the issue or request")
    priority: Optional[str] = Field(None, description="Priority level: low, medium, high, or critical")
    category: Optional[str] = Field(None, description="Category of the request (e.g., bug, feature, support)")


class LLMService:
    """Service for interacting with LLM to understand user requests."""
    
    def __init__(self):
        """Initialize the LLM service."""
        self.api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY or OPENAI_API_KEY environment variable not set")
        
        # Get OpenRouter configuration
        base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        model_name = os.getenv("OPENROUTER_MODEL", "openai/gpt-3.5-turbo")
        
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=0.3,
            api_key=self.api_key,
            base_url=base_url
        )
        
        self.parser = PydanticOutputParser(pydantic_object=TicketRequest)
    
    async def analyze_message(self, user_message: str) -> tuple[bool, Optional[TicketRequest], str]:
        """
        Analyze user message to determine if it requires a ticket.
        
        Args:
            user_message: The user's message
            
        Returns:
            Tuple of (needs_ticket, ticket_details, ai_response)
        """
        # First, determine if this is a ticket request
        intent_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an AI agent for a ticketing system. 
            Analyze the user's message and determine if they are requesting help that requires creating a ticket.
            
            Tickets should be created for:
            - Bug reports
            - Feature requests
            - Technical issues
            - Support requests that require manager approval
            - Access requests
            - System problems
            
            Tickets should NOT be created for:
            - General questions
            - Greetings
            - Status checks
            - Casual conversation
            - Thank you messages
            
            {format_instructions}
            
            Respond with a JSON object."""),
            ("user", "{user_message}")
        ])
        
        chain = intent_prompt | self.llm
        
        try:
            response = await chain.ainvoke({
                "user_message": user_message,
                "format_instructions": self.parser.get_format_instructions()
            })
            
            # Parse the response
            ticket_request = self.parser.parse(response.content)
            
            if ticket_request.needs_ticket:
                # Generate a response about ticket creation
                ai_response = f"""I understand you need assistance with: {ticket_request.title}

I'm creating a ticket for you with the following details:
- Title: {ticket_request.title}
- Priority: {ticket_request.priority or 'medium'}
- Category: {ticket_request.category or 'support'}

Your ticket will be reviewed by a manager shortly. You'll receive a ticket ID once it's created."""
                
                return True, ticket_request, ai_response
            else:
                # Generate a normal conversation response
                conversation_response = await self._generate_conversational_response(user_message)
                return False, None, conversation_response
                
        except Exception as e:
            print(f"Error analyzing message: {str(e)}")
            # Fallback to conversational response
            return False, None, f"I understand your message. How can I help you further?"
    
    async def _generate_conversational_response(self, user_message: str) -> str:
        """Generate a conversational response for non-ticket requests."""
        conversation_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant for a ticketing system.
            Respond to the user in a friendly and helpful manner.
            If they ask about ticket status, tell them to use the ticket ID to check.
            Keep responses concise and professional."""),
            ("user", "{user_message}")
        ])
        
        chain = conversation_prompt | self.llm
        
        try:
            response = await chain.ainvoke({"user_message": user_message})
            return response.content
        except Exception as e:
            print(f"Error generating response: {str(e)}")
            return "I'm here to help! How can I assist you today?"
    
    async def generate_status_response(self, status: str, ticket_id: str) -> str:
        """Generate a response based on ticket status."""
        status_messages = {
            "pending": f"Your ticket {ticket_id} is currently pending review by a manager. Please check back later for updates.",
            "approved": f"Great news! Your ticket {ticket_id} has been approved. The team will start working on it shortly.",
            "rejected": f"I'm sorry, but your ticket {ticket_id} has been rejected. Please contact your manager for more information or submit a new request with additional details."
        }
        return status_messages.get(status.lower(), f"The current status of ticket {ticket_id} is: {status}")

    async def analyze_message_for_ticket(self, user_message: str) -> tuple[bool, Optional[TicketRequest]]:
        """
        Fast non-streaming pass: determine intent and extract ticket fields only.
        Returns (needs_ticket, ticket_details).
        """
        intent_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an AI agent for a ticketing system.
            Analyze the user's message and determine if they are requesting help that requires creating a ticket.

            Tickets should be created for:
            - Bug reports
            - Feature requests
            - Technical issues
            - Support requests that require manager approval
            - Access requests
            - System problems

            Tickets should NOT be created for:
            - General questions
            - Greetings
            - Status checks
            - Casual conversation
            - Thank you messages

            {format_instructions}

            Respond with a JSON object."""),
            ("user", "{user_message}")
        ])
        chain = intent_prompt | self.llm
        try:
            response = await chain.ainvoke({
                "user_message": user_message,
                "format_instructions": self.parser.get_format_instructions()
            })
            ticket_request = self.parser.parse(response.content)
            return ticket_request.needs_ticket, ticket_request if ticket_request.needs_ticket else None
        except Exception as e:
            print(f"Error analyzing message: {str(e)}")
            return False, None

    async def stream_conversational_response(self, user_message: str) -> AsyncGenerator[str, None]:
        """Stream a conversational (non-ticket) response token by token."""
        conversation_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant for a ticketing system.
            Respond to the user in a friendly and helpful manner.
            If they ask about ticket status, tell them to use the ticket ID to check.
            Keep responses concise and professional."""),
            ("user", "{user_message}")
        ])
        chain = conversation_prompt | self.llm
        try:
            async for chunk in chain.astream({"user_message": user_message}):
                if hasattr(chunk, "content") and chunk.content:
                    yield chunk.content
        except Exception as e:
            print(f"Error streaming response: {str(e)}")
            yield "I'm here to help! How can I assist you today?"

    async def stream_ticket_confirmation(
        self, title: str, priority: str, category: str
    ) -> AsyncGenerator[str, None]:
        """Stream the ticket-creation confirmation message token by token."""
        confirmation_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant for a ticketing system.
            A ticket has just been created on the user's behalf.
            Write a warm, concise confirmation message (3-5 sentences) telling the user:
            - You understood their request
            - A ticket titled '{title}' has been created
            - Priority is {priority} and category is {category}
            - A manager will review it soon and they can check status using the ticket ID"""),
            ("user", "Confirm ticket creation for: {title}")
        ])
        chain = confirmation_prompt | self.llm
        try:
            async for chunk in chain.astream({
                "title": title, "priority": priority, "category": category
            }):
                if hasattr(chunk, "content") and chunk.content:
                    yield chunk.content
        except Exception as e:
            print(f"Error streaming ticket confirmation: {str(e)}")
            yield f"I've created a ticket for '{title}' with {priority} priority. A manager will review it shortly."


# Singleton instance
llm_service = LLMService()
