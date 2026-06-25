import os
from pathlib import Path
from utils.logger import logger
from config.settings import settings

def is_safe_path(filepath: str) -> bool:
    """Checks if the path is inside the workspace directory."""
    try:
        workspace_dir = Path(settings.BASE_DIR).resolve() # nova directory
        parent_dir = workspace_dir.parent # myassistant directory (workspace root)
        
        target_path = Path(filepath).resolve()
        
        # Check if target is inside the workspace root
        return parent_dir in target_path.parents or target_path == parent_dir
    except Exception as e:
        logger.error(f"Error checking path safety: {e}")
        return False

def write_code_file(filepath: str, code: str, confirm_callback=None) -> str:
    """
    Saves generated code content into a file.
    If the path is outside the workspace root, it requests confirmation if callback is provided.
    """
    try:
        target_path = Path(filepath)
        if not target_path.is_absolute():
            # Treat as relative to workspace root
            target_path = Path(settings.BASE_DIR).parent / target_path
            
        target_path = target_path.resolve()
        
        # Check safety
        if not is_safe_path(str(target_path)):
            if confirm_callback:
                confirmed = confirm_callback(f"Write file outside workspace to: {target_path}?")
                if not confirmed:
                    return f"Action cancelled. Denied writing file to unsafe path: '{target_path}'."
            else:
                return f"Permission Denied. Path '{target_path}' is outside the workspace. Run via GUI for manual override confirmation."
        
        # Create directories if they do not exist
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(code)
            
        logger.info(f"Saved code file to {target_path}")
        return f"Successfully saved code to: {target_path}"
        
    except Exception as e:
        logger.error(f"Error writing file {filepath}: {e}")
        return f"Failed to save code. Error: {str(e)}"
