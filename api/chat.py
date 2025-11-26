from fastapi import APIRouter
from pydantic import BaseModel
from agent.scheduling_agent import agentchat

router = APIRouter()


class ChatRequest(BaseModel):
	session_id: str
	message: str


class ChatResponse(BaseModel):
	response: str


@router.post("/chat")
async def chat_endpoint(req: ChatRequest):
	result = await agentchat(req.session_id, req.message)
	return ChatResponse(response=result.get("response", ""))

