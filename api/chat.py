from fastapi import APIRouter
from agent.scheduling_agent import agentchat
from models.schemas import ChatRequest, ChatResponse

router = APIRouter()

@router.post("/chat")
async def chat_endpoint(req: ChatRequest):
	result = await agentchat(req.session_id, req.message)
	return ChatResponse(response=result.get("response", ""))

