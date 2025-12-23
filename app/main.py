# app/main.py
from fastapi import FastAPI, WebSocket
from .websocket import websocket_handler

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "FastAPI server is running"}

@app.websocket("/ws/session/{session_id}")
async def ws_session(websocket: WebSocket, session_id: str):
    await websocket_handler(websocket, session_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
