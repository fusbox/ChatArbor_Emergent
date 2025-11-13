from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Cookie, Response, Header
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
from emergentintegrations.llm.chat import LlmChat, UserMessage
import PyPDF2
import io
import requests
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

EMERGENT_LLM_KEY = os.environ['EMERGENT_LLM_KEY']
AUTH_ENDPOINT = "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data"

# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    picture: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserSession(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    message: str
    response: str
    context_used: Optional[List[str]] = []
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class JobListing(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    company: str
    location: str
    description: str
    requirements: List[str]
    salary_range: Optional[str] = None
    job_type: str  # Full-time, Part-time, Contract
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Document(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    content: str
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Prompt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    content: str
    is_active: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Feedback(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    message_id: str
    rating: int  # 1-5
    comment: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Request/Response models
class SessionRequest(BaseModel):
    session_id: str

class ChatRequest(BaseModel):
    message: str

class FeedbackRequest(BaseModel):
    message_id: str
    rating: int
    comment: Optional[str] = None

class JobListingCreate(BaseModel):
    title: str
    company: str
    location: str
    description: str
    requirements: List[str]
    salary_range: Optional[str] = None
    job_type: str

class PromptCreate(BaseModel):
    name: str
    content: str
    is_active: bool = False

class PromptUpdate(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None
    is_active: Optional[bool] = None

# Helper functions
async def get_current_user(session_token: Optional[str] = None, authorization: Optional[str] = None) -> Optional[User]:
    token = session_token or (authorization.replace("Bearer ", "") if authorization else None)
    if not token:
        return None
    
    session_doc = await db.user_sessions.find_one({"session_token": token})
    if not session_doc:
        return None
    
    # Handle both datetime objects and ISO strings for expires_at
    expires_at = session_doc['expires_at']
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    elif expires_at.tzinfo is None:
        # If datetime is naive, assume it's UTC
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    
    if expires_at < datetime.now(timezone.utc):
        return None
    
    user_doc = await db.users.find_one({"id": session_doc["user_id"]}, {"_id": 0})
    if user_doc:
        if isinstance(user_doc.get('created_at'), str):
            user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
        return User(**user_doc)
    return None

async def search_rag_context(query: str, limit: int = 5) -> List[str]:
    """Simple keyword search across jobs and documents"""
    context = []
    
    # Search job listings
    jobs = await db.job_listings.find(
        {"$text": {"$search": query}},
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    for job in jobs:
        context.append(f"Job: {job['title']} at {job['company']}\n{job['description']}")
    
    # Search documents
    docs = await db.documents.find(
        {"$text": {"$search": query}},
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    for doc in docs:
        context.append(f"Document: {doc['filename']}\n{doc['content'][:500]}")
    
    return context

# Auth endpoints
@api_router.post("/auth/session")
async def create_session(request: SessionRequest, response: Response):
    try:
        headers = {"X-Session-ID": request.session_id}
        auth_response = requests.get(AUTH_ENDPOINT, headers=headers)
        
        if auth_response.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid session")
        
        data = auth_response.json()
        
        # Check if user exists
        existing_user = await db.users.find_one({"email": data["email"]}, {"_id": 0})
        
        if not existing_user:
            user = User(
                id=data["id"],
                email=data["email"],
                name=data["name"],
                picture=data.get("picture")
            )
            user_dict = user.model_dump()
            user_dict['created_at'] = user_dict['created_at'].isoformat()
            await db.users.insert_one(user_dict)
        else:
            user = User(**existing_user)
        
        # Create session
        session = UserSession(
            user_id=user.id,
            session_token=data["session_token"],
            expires_at=datetime.now(timezone.utc) + timedelta(days=7)
        )
        session_dict = session.model_dump()
        session_dict['expires_at'] = session_dict['expires_at'].isoformat()
        session_dict['created_at'] = session_dict['created_at'].isoformat()
        await db.user_sessions.insert_one(session_dict)
        
        # Set httpOnly cookie
        response.set_cookie(
            key="session_token",
            value=data["session_token"],
            httponly=True,
            secure=True,
            samesite="none",
            max_age=7*24*60*60,
            path="/"
        )
        
        return {"user": user.model_dump(), "session_token": data["session_token"]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/auth/me")
async def get_me(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

@api_router.post("/auth/logout")
async def logout(response: Response, session_token: Optional[str] = Cookie(None)):
    if session_token:
        await db.user_sessions.delete_one({"session_token": session_token})
        response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out"}

# Chat endpoints
@api_router.post("/chat")
async def chat(
    request: ChatRequest,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        # Get RAG context
        context = await search_rag_context(request.message)
        
        # Get active prompt
        active_prompt = await db.prompts.find_one({"is_active": True}, {"_id": 0})
        system_message = active_prompt["content"] if active_prompt else "You are a helpful job portal assistant. Use the provided context to answer questions about jobs and career advice."
        
        # Prepare context for LLM
        context_text = "\n\n".join(context) if context else "No relevant information found."
        full_message = f"Context:\n{context_text}\n\nUser Question: {request.message}"
        
        # Call Gemini
        chat_client = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=user.id,
            system_message=system_message
        ).with_model("gemini", "gemini-2.0-flash")
        
        user_message = UserMessage(text=full_message)
        response_text = await chat_client.send_message(user_message)
        
        # Save chat message
        chat_msg = ChatMessage(
            user_id=user.id,
            message=request.message,
            response=response_text,
            context_used=context
        )
        chat_dict = chat_msg.model_dump()
        chat_dict['timestamp'] = chat_dict['timestamp'].isoformat()
        await db.chat_messages.insert_one(chat_dict)
        
        return {"message": response_text, "message_id": chat_msg.id}
    except Exception as e:
        logging.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/chat/history", response_model=List[ChatMessage])
async def get_chat_history(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None),
    limit: int = 50
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    messages = await db.chat_messages.find(
        {"user_id": user.id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    for msg in messages:
        if isinstance(msg.get('timestamp'), str):
            msg['timestamp'] = datetime.fromisoformat(msg['timestamp'])
    
    return messages

# Job listings endpoints
@api_router.post("/jobs", response_model=JobListing)
async def create_job(
    job: JobListingCreate,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    job_obj = JobListing(**job.model_dump())
    job_dict = job_obj.model_dump()
    job_dict['created_at'] = job_dict['created_at'].isoformat()
    await db.job_listings.insert_one(job_dict)
    return job_obj

@api_router.get("/jobs", response_model=List[JobListing])
async def get_jobs(limit: int = 50):
    jobs = await db.job_listings.find({}, {"_id": 0}).limit(limit).to_list(limit)
    for job in jobs:
        if isinstance(job.get('created_at'), str):
            job['created_at'] = datetime.fromisoformat(job['created_at'])
    return jobs

@api_router.delete("/jobs/{job_id}")
async def delete_job(
    job_id: str,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await db.job_listings.delete_one({"id": job_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"message": "Job deleted"}

# Document upload endpoints
@api_router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        content = await file.read()
        
        if file.filename.endswith('.pdf'):
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
        else:
            text = content.decode('utf-8')
        
        doc = Document(
            filename=file.filename,
            content=text
        )
        doc_dict = doc.model_dump()
        doc_dict['uploaded_at'] = doc_dict['uploaded_at'].isoformat()
        await db.documents.insert_one(doc_dict)
        
        return {"message": "Document uploaded", "id": doc.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/documents", response_model=List[Document])
async def get_documents(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    docs = await db.documents.find({}, {"_id": 0, "content": 0}).to_list(100)
    for doc in docs:
        if isinstance(doc.get('uploaded_at'), str):
            doc['uploaded_at'] = datetime.fromisoformat(doc['uploaded_at'])
    return docs

@api_router.delete("/documents/{doc_id}")
async def delete_document(
    doc_id: str,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await db.documents.delete_one({"id": doc_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"message": "Document deleted"}

# Prompt management endpoints
@api_router.post("/prompts", response_model=Prompt)
async def create_prompt(
    prompt: PromptCreate,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    prompt_obj = Prompt(**prompt.model_dump())
    prompt_dict = prompt_obj.model_dump()
    prompt_dict['created_at'] = prompt_dict['created_at'].isoformat()
    prompt_dict['updated_at'] = prompt_dict['updated_at'].isoformat()
    await db.prompts.insert_one(prompt_dict)
    return prompt_obj

@api_router.get("/prompts", response_model=List[Prompt])
async def get_prompts(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    prompts = await db.prompts.find({}, {"_id": 0}).to_list(100)
    for p in prompts:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
        if isinstance(p.get('updated_at'), str):
            p['updated_at'] = datetime.fromisoformat(p['updated_at'])
    return prompts

@api_router.put("/prompts/{prompt_id}")
async def update_prompt(
    prompt_id: str,
    prompt: PromptUpdate,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    update_data = {k: v for k, v in prompt.model_dump().items() if v is not None}
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    # If setting as active, deactivate others
    if prompt.is_active:
        await db.prompts.update_many({}, {"$set": {"is_active": False}})
    
    result = await db.prompts.update_one({"id": prompt_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return {"message": "Prompt updated"}

@api_router.delete("/prompts/{prompt_id}")
async def delete_prompt(
    prompt_id: str,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    result = await db.prompts.delete_one({"id": prompt_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return {"message": "Prompt deleted"}

# Feedback endpoints
@api_router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    feedback = Feedback(
        user_id=user.id,
        message_id=request.message_id,
        rating=request.rating,
        comment=request.comment
    )
    feedback_dict = feedback.model_dump()
    feedback_dict['timestamp'] = feedback_dict['timestamp'].isoformat()
    await db.feedback.insert_one(feedback_dict)
    return {"message": "Feedback submitted"}

@api_router.get("/feedback", response_model=List[Feedback])
async def get_feedback(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    feedbacks = await db.feedback.find({}, {"_id": 0}).to_list(100)
    for f in feedbacks:
        if isinstance(f.get('timestamp'), str):
            f['timestamp'] = datetime.fromisoformat(f['timestamp'])
    return feedbacks

# Admin analytics
@api_router.get("/admin/analytics")
async def get_analytics(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None)
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    total_users = await db.users.count_documents({})
    total_chats = await db.chat_messages.count_documents({})
    total_jobs = await db.job_listings.count_documents({})
    total_docs = await db.documents.count_documents({})
    total_feedback = await db.feedback.count_documents({})
    
    avg_rating = await db.feedback.aggregate([
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}}}
    ]).to_list(1)
    
    return {
        "total_users": total_users,
        "total_chats": total_chats,
        "total_jobs": total_jobs,
        "total_documents": total_docs,
        "total_feedback": total_feedback,
        "average_rating": avg_rating[0]["avg"] if avg_rating else 0
    }

@api_router.get("/admin/chat-logs", response_model=List[ChatMessage])
async def get_all_chat_logs(
    session_token: Optional[str] = Cookie(None),
    authorization: Optional[str] = Header(None),
    limit: int = 100
):
    user = await get_current_user(session_token, authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    messages = await db.chat_messages.find(
        {},
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    for msg in messages:
        if isinstance(msg.get('timestamp'), str):
            msg['timestamp'] = datetime.fromisoformat(msg['timestamp'])
    
    return messages

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_db():
    # Create text indexes for RAG search
    try:
        await db.job_listings.create_index([("title", "text"), ("description", "text")])
        await db.documents.create_index([("content", "text")])
        logger.info("Database indexes created")
    except Exception as e:
        logger.warning(f"Index creation warning: {e}")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()