import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from winpty import PtyProcess

router = APIRouter(prefix="/api/terminal")

# We keep track of active sessions
sessions = {}

@router.websocket("/ws")
async def terminal_ws(websocket: WebSocket):
    await websocket.accept()
    
    # Spawn a new PowerShell PTY session
    pty = PtyProcess.spawn("powershell.exe")
    session_id = id(pty)
    sessions[session_id] = pty
    
    async def read_from_pty():
        loop = asyncio.get_running_loop()
        try:
            while pty.isalive():
                # run_in_executor to avoid blocking the event loop
                data = await loop.run_in_executor(None, pty.read)
                if data:
                    await websocket.send_text(data)
                else:
                    await asyncio.sleep(0.01)
        except Exception as e:
            print(f"PTY read error: {e}")
        finally:
            await websocket.close()
            
    # Start the read task
    read_task = asyncio.create_task(read_from_pty())
    
    try:
        while True:
            data = await websocket.receive_text()
            # The client sends JSON with a 'type'
            msg = json.loads(data)
            if msg.get("type") == "input":
                # write input to PTY
                pty.write(msg.get("data", ""))
            elif msg.get("type") == "resize":
                cols = msg.get("cols", 80)
                rows = msg.get("rows", 24)
                pty.setwinsize(rows, cols)
    except WebSocketDisconnect:
        print("Terminal disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        read_task.cancel()
        if pty.isalive():
            pty.terminate()
        sessions.pop(session_id, None)
