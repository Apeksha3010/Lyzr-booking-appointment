# FastAPI entrypoint for the Medical Appointment Scheduling Agent
from fastapi import FastAPI

from api.calendly_integration import router as calendly_router
from api.chat import router as chat_router

app = FastAPI(title="Medical Appointment Scheduling Agent")

# Include Calendly mock API
app.include_router(calendly_router, prefix="/api/calendly")
app.include_router(chat_router, prefix="/api/chat")

# Add additional routers (agent, chat, etc.) as implemented
