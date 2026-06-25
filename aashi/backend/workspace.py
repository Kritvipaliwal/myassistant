import os
import shutil
from pathlib import Path
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/workspace")

# Define the root of the workspace
WORKSPACE_ROOT = Path("C:/Users/hp/OneDrive/Desktop/myassistant/aashi_workspace").resolve()
WORKSPACE_ROOT.mkdir(parents=True, exist_ok=True)

class FileCreateRequest(BaseModel):
    path: str
    content: str = ""

class FolderCreateRequest(BaseModel):
    path: str

class FileRenameRequest(BaseModel):
    old_path: str
    new_path: str

class FileDeleteRequest(BaseModel):
    path: str

def secure_resolve(relative_path: str) -> Path:
    """Ensure the path stays within the workspace root."""
    target = (WORKSPACE_ROOT / relative_path).resolve()
    if not str(target).startswith(str(WORKSPACE_ROOT)):
        raise HTTPException(status_code=403, detail="Path traversal detected.")
    return target

def build_tree(dir_path: Path) -> Dict[str, Any]:
    tree = {
        "name": dir_path.name,
        "type": "directory",
        "path": str(dir_path.relative_to(WORKSPACE_ROOT)).replace("\\", "/"),
        "children": []
    }
    if dir_path == WORKSPACE_ROOT:
        tree["path"] = ""

    try:
        for item in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name)):
            # Skip hidden files like .git or .env optionally, but we show them for now
            if item.is_dir():
                tree["children"].append(build_tree(item))
            else:
                tree["children"].append({
                    "name": item.name,
                    "type": "file",
                    "path": str(item.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
                })
    except PermissionError:
        pass
    return tree

@router.get("/tree")
def get_tree():
    return build_tree(WORKSPACE_ROOT)

@router.post("/file")
def create_file(req: FileCreateRequest):
    target = secure_resolve(req.path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(req.content)
    return {"status": "success", "path": req.path}

@router.get("/file")
def read_file(path: str):
    target = secure_resolve(path)
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    with open(target, "r", encoding="utf-8", errors="replace") as f:
        return {"content": f.read()}

@router.post("/folder")
def create_folder(req: FolderCreateRequest):
    target = secure_resolve(req.path)
    target.mkdir(parents=True, exist_ok=True)
    return {"status": "success", "path": req.path}

@router.put("/rename")
def rename_item(req: FileRenameRequest):
    old_target = secure_resolve(req.old_path)
    new_target = secure_resolve(req.new_path)
    if not old_target.exists():
        raise HTTPException(status_code=404, detail="Source not found")
    old_target.rename(new_target)
    return {"status": "success"}

@router.delete("/delete")
def delete_item(path: str):
    target = secure_resolve(path)
    if not target.exists():
        raise HTTPException(status_code=404, detail="Item not found")
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()
    return {"status": "success"}
