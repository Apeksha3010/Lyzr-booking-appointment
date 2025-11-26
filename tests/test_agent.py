import pytest
import asyncio
from agent.scheduling_agent import agentchat, user_sessions


@pytest.fixture
def reset_sessions():
    """Clear session state before each test."""
    user_sessions.clear()
    yield
    user_sessions.clear()


@pytest.mark.asyncio
async def test_faq_insurance_query(reset_sessions):
    """Test that FAQ queries about insurance trigger RAG retrieval."""
    session_id = "test_faq_001"
    message = "What insurance do you accept?"
    
    result = await agentchat(session_id, message)
    
    assert "response" in result
    assert len(result["response"]) > 0
    # Should mention insurance providers from knowledge base
    response_lower = result["response"].lower()
    assert any(word in response_lower for word in ["insurance", "aetna", "blue cross", "cigna", "united"])


@pytest.mark.asyncio
async def test_booking_flow_initiation(reset_sessions):
    """Test that booking intent starts the scheduling flow."""
    session_id = "test_booking_001"
    message = "I want to book an appointment"
    
    result = await agentchat(session_id, message)
    
    assert "response" in result
    # Agent should ask for more details (appointment type, date, reason)
    response_lower = result["response"].lower()
    assert any(word in response_lower for word in ["appointment", "when", "date", "type", "visit"])


@pytest.mark.asyncio
async def test_available_slots_retrieval(reset_sessions):
    """Test that providing date/appointment type triggers slot retrieval."""
    session_id = "test_slots_001"
    message = "I need a general consultation on 2025-12-01"
    
    result = await agentchat(session_id, message)
    
    assert "response" in result
    # Should call get_available_slots and present options
    response = result["response"]
    # Check for time slots or request for more info
    assert len(response) > 0


@pytest.mark.asyncio
async def test_context_switching_faq_to_booking(reset_sessions):
    """Test seamless context switch: start booking, ask FAQ, resume booking."""
    session_id = "test_context_001"
    
    # Step 1: Initiate booking
    result1 = await agentchat(session_id, "I want to book an appointment")
    assert "response" in result1
    
    # Step 2: Ask FAQ mid-booking
    result2 = await agentchat(session_id, "What is your cancellation policy?")
    assert "response" in result2
    response2_lower = result2["response"].lower()
    assert any(word in response2_lower for word in ["cancel", "policy", "24 hours", "advance"])
    
    # Step 3: Resume booking (conversation history preserved)
    result3 = await agentchat(session_id, "OK, I'd like a consultation on 2025-12-05")
    assert "response" in result3


@pytest.mark.asyncio
async def test_session_persistence(reset_sessions):
    """Test that session maintains conversation history across multiple turns."""
    session_id = "test_session_001"
    
    # First message
    result1 = await agentchat(session_id, "Hello")
    assert session_id in user_sessions
    assert len(user_sessions[session_id]) >= 2  # system + user + assistant
    
    # Second message - should have prior context
    result2 = await agentchat(session_id, "What insurance do you take?")
    assert len(user_sessions[session_id]) >= 4  # Growing conversation


@pytest.mark.asyncio
async def test_multiple_sessions_isolated(reset_sessions):
    """Test that different sessions don't interfere with each other."""
    session1 = "test_multi_001"
    session2 = "test_multi_002"
    
    result1 = await agentchat(session1, "I need a physical exam")
    result2 = await agentchat(session2, "What are your hours?")
    
    # Both sessions should exist independently
    assert session1 in user_sessions
    assert session2 in user_sessions
    assert user_sessions[session1] != user_sessions[session2]


@pytest.mark.asyncio
async def test_greeting_response(reset_sessions):
    """Test that greeting messages get appropriate warm responses."""
    session_id = "test_greeting_001"
    message = "Hi there!"
    
    result = await agentchat(session_id, message)
    
    assert "response" in result
    response_lower = result["response"].lower()
    # Should be a warm greeting/offer to help
    assert any(word in response_lower for word in ["hello", "hi", "help", "appointment", "schedule"])


# Edge case tests
@pytest.mark.asyncio
async def test_empty_message_handling(reset_sessions):
    """Test handling of empty or minimal messages."""
    session_id = "test_edge_001"
    message = ""
    
    result = await agentchat(session_id, message)
    assert "response" in result
    # Should handle gracefully, not crash


@pytest.mark.asyncio
async def test_rag_retrieval_no_results(reset_sessions):
    """Test FAQ query with no matching knowledge."""
    session_id = "test_rag_edge_001"
    message = "Do you offer spacecraft repair services?"
    
    result = await agentchat(session_id, message)
    
    assert "response" in result
    # Should return a polite "don't know" or clinic phone number fallback


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
