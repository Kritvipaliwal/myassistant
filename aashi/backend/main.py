from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import database
import ollama_client
import json

app = FastAPI(title="Aashi AI Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    database.init_db()

class MessageItem(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    chat_id: Optional[int] = None
    messages: List[MessageItem]

@app.get("/api/health")
async def health_check():
    is_ready = await ollama_client.check_health()
    return {"status": "ok", "ollama_ready": is_ready}

@app.get("/api/chats")
def get_chats():
    return database.get_chats()

@app.get("/api/chats/{chat_id}/messages")
def get_messages(chat_id: int):
    return database.get_messages(chat_id)

@app.post("/api/chats")
def create_chat(title: str = "New Chat"):
    chat_id = database.create_chat(title)
    return {"chat_id": chat_id, "title": title}

@app.post("/api/chat/stream")
async def stream_chat_endpoint(req: ChatRequest):
    chat_id = req.chat_id
    if not chat_id:
        chat_id = database.create_chat("New Chat")
        
    # Save user message
    user_msg = req.messages[-1]
    database.add_message(chat_id, user_msg.role, user_msg.content)
    
    # We need to construct the history for Ollama
    history = database.get_messages(chat_id)
    # We map it to Ollama format
    ollama_msgs = [{"role": m["role"], "content": m["content"]} for m in history]

    async def generate_and_save():
        full_content = ""
        # We need to buffer the streaming chunks and then save the assistant message at the end
        try:
            async for chunk in ollama_client.stream_chat(ollama_msgs):
                yield chunk
                # Extract content from chunk to build full_content
                try:
                    data_str = chunk[6:].strip() # remove "data: "
                    if data_str:
                        data = json.loads(data_str)
                        if "content" in data:
                            full_content += data["content"]
                except Exception:
                    pass
        finally:
            if full_content:
                database.add_message(chat_id, "assistant", full_content)
            # Send the final chat_id so frontend knows if a new chat was created
            yield f"data: {json.dumps({'done': True, 'chat_id': chat_id})}\n\n"

    return StreamingResponse(generate_and_save(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
