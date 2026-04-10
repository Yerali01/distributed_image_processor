from fastapi import FastAPI, UploadFile, File, WebSocket, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uuid
import os
import redis
import json
import asyncio
import logging


app = FastAPI()

r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

connections = {}

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
PROCESSED_DIR = os.path.join(BASE_DIR, "processed")


os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount("/processed", StaticFiles(directory=PROCESSED_DIR), name="processed")

@app.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await websocket.accept()

    logger.info(f"🔌 WS connected: {task_id}")


    if task_id not in connections:
        connections[task_id] = []
        
    connections[task_id].append(websocket)

    try:
        while True:
            await asyncio.sleep(1)
            # await websocket.receive_text() # keep connection alive
    except:
        logger.info(f"❌ WS disconnected: {task_id}")
        connections[task_id].remove(websocket)

async def notify_clients(task_id: str, message: str):
    logger.info(f"📡 Notify {task_id}: {message}")
    if task_id in connections:
        for ws in connections[task_id]:
            await ws.send_text(message)


@app.post("/upload")
async def upload_image(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    logger.info(f"📥 Upload received: {file.filename}")


    # generate unique file name
    file_id = str(uuid.uuid4())
    extension = file.filename.split(".")[-1]
    file_path= os.path.join(UPLOAD_DIR, f"{file_id}.{extension}")

    #save file
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    logger.info(f"💾 Saved file: {file_path}")
    
    task_id = str(uuid.uuid4())
    task_data = {
        'id': task_id,
        'file': file_path,
        'operation': 'resize'
    }
    
    r.rpush("tasks", json.dumps(task_data))
    r.hset("task_status", task_id, "queued")
    
    logger.info(f"📤 Task queued: {task_id}")

    
    background_tasks.add_task(watch_task, task_id)
    
    return {"task_id": task_id}


async def watch_task(task_id: str):
    prev_status = None
    
    logger.info(f"👀 Watching task: {task_id}")
 
    while True:
        status = r.hget("task_status", task_id)
        
        if status != prev_status:
            logger.info(f"🔄 Status change [{task_id}]: {status}")
            await notify_clients(task_id=task_id, message=status)
            prev_status = status
            
        if status and status.startswith("done"):
            logger.info(f"✅ Task completed: {task_id}")
            break;
        
        await asyncio.sleep(1)
        
        
@app.middleware("http")
async def log_requests(request, call_next):
    logger.info(f"Request: {request.method} {request.url}")

    response=await call_next(request)

    logger.info(f"Response: {response.status_code} {request.url}")
    return response;    
    
        
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
    
)

logger = logging.getLogger(__name__)