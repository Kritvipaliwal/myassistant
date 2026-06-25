import os
import subprocess
import webbrowser
import shutil
from pathlib import Path
from PIL import ImageGrab
from utils.logger import logger

def locate_vscode() -> str:
    """Attempts to find the VS Code path on Windows if not in PATH."""
    # Check if 'code' is in path
    try:
        subprocess.run(["code", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "code"
    except FileNotFoundError:
        pass

    # Look in common user app data paths
    user_profile = os.environ.get("USERPROFILE", "C:\\Users\\Default")
    local_app_data = os.environ.get("LOCALAPPDATA", f"{user_profile}\\AppData\\Local")
    
    vscode_candidates = [
        Path(local_app_data) / "Programs" / "Microsoft VS Code" / "Code.exe",
        Path(os.environ.get("ProgramFiles", "C:\\Program Files")) / "Microsoft VS Code" / "Code.exe",
        Path(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")) / "Microsoft VS Code" / "Code.exe",
    ]
    
    for candidate in vscode_candidates:
        if candidate.exists():
            return str(candidate)
            
    return "code" # Fallback

def open_app(app_name: str) -> str:
    """Launches standard desktop applications on Windows."""
    name_clean = app_name.lower().strip()
    logger.info(f"Attempting to launch app: {app_name}")
    
    try:
        if "calc" in name_clean:
            subprocess.Popen("calc.exe")
            return "Opened Calculator."
            
        elif "chrome" in name_clean:
            # Use webbrowser or look up program path
            webbrowser.open("https://google.com")
            return "Opened Google Chrome."
            
        elif "terminal" in name_clean or "cmd" in name_clean or "powershell" in name_clean:
            # Try wt (Windows Terminal) first, fallback to cmd
            try:
                subprocess.Popen("wt.exe")
                return "Opened Windows Terminal."
            except FileNotFoundError:
                subprocess.Popen("cmd.exe")
                return "Opened Command Prompt."
                
        elif "explorer" in name_clean or "folder" in name_clean:
            subprocess.Popen("explorer.exe")
            return "Opened File Explorer."
            
        elif "code" in name_clean or "vs code" in name_clean or "vscode" in name_clean:
            code_path = locate_vscode()
            subprocess.Popen([code_path])
            return "Opened Visual Studio Code."
            
        else:
            # Try to run as standard windows shell execution
            os.startfile(app_name)
            return f"Attempted to open custom application: {app_name}"
            
    except Exception as e:
        logger.error(f"Error launching {app_name}: {e}")
        return f"Failed to open {app_name}. Error: {str(e)}"

def open_path(path_str: str) -> str:
    """Opens a file or directory path in Windows File Explorer or default program."""
    try:
        path = Path(path_str).resolve()
        if not path.exists():
            return f"Error: Path '{path_str}' does not exist."
            
        os.startfile(str(path))
        return f"Opened: {path_str}"
    except Exception as e:
        logger.error(f"Failed to open path {path_str}: {e}")
        return f"Failed to open path. Error: {str(e)}"

def open_in_vscode(path_str: str) -> str:
    """Opens a file or directory inside VS Code."""
    try:
        path = Path(path_str).resolve()
        code_path = locate_vscode()
        
        # If the path does not exist, we can still let VS Code open it (it'll create it as unsaved/new file)
        # but let's log it.
        subprocess.Popen([code_path, str(path)])
        return f"Opened '{path_str}' in Visual Studio Code."
    except Exception as e:
        logger.error(f"Failed to open {path_str} in VS Code: {e}")
        return f"Failed to open in VS Code. Error: {str(e)}"

def open_url(url: str) -> str:
    """Opens a website in the default browser."""
    try:
        # Prepend https if missing
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opened website: {url}"
    except Exception as e:
        logger.error(f"Failed to open URL {url}: {e}")
        return f"Failed to open URL. Error: {str(e)}"

def search_files(directory: str, query: str) -> str:
    """Searches for files matching a query in the directory."""
    try:
        path = Path(directory).resolve()
        if not path.exists():
            return f"Directory {directory} does not exist."
        matches = list(path.rglob(f"*{query}*"))
        if not matches:
            return f"No files found matching '{query}' in {directory}."
        results = "\n".join([str(p) for p in matches[:10]])
        return f"Found {len(matches)} files. Top results:\n{results}"
    except Exception as e:
        return f"Failed to search files: {e}"

def create_file(path_str: str, content: str = "") -> str:
    try:
        path = Path(path_str).resolve()
        
        if path.exists():
            import tkinter as tk
            import tkinter.messagebox as messagebox
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            result = messagebox.askyesno("Confirm Overwrite", f"NOVA AI wants to overwrite the existing file:\n{path}\n\nDo you allow this?", parent=root)
            root.destroy()
            
            if not result:
                return f"User denied permission to overwrite {path}."
                
        if not content:
            ext = path.suffix.lower()
            if ext in [".tsx", ".jsx"]:
                name = path.stem
                # React components usually start with a capital letter
                name = name[0].upper() + name[1:] if name else "Component"
                content = f"import React from 'react';\n\nexport default function {name}() {{\n    return (\n        <div>{name} Component</div>\n    );\n}}\n"
            elif ext == ".py":
                content = "# Created by NOVA AI\n\ndef main():\n    print('Hello from NOVA!')\n\nif __name__ == '__main__':\n    main()\n"
            elif ext == ".html":
                content = "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n    <meta charset=\"UTF-8\">\n    <title>New Page</title>\n</head>\n<body>\n    <h1>Hello World</h1>\n</body>\n</html>\n"

        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully created file: {path}"
    except Exception as e:
        return f"Failed to create file: {e}"

def rename_file(old_path_str: str, new_name: str) -> str:
    try:
        old_path = Path(old_path_str).resolve()
        if not old_path.exists():
            return f"File {old_path_str} does not exist."
        new_path = old_path.with_name(new_name)
        old_path.rename(new_path)
        return f"Renamed to {new_path}."
    except Exception as e:
        return f"Failed to rename file: {e}"

def move_file(old_path_str: str, new_dir_str: str) -> str:
    try:
        old_path = Path(old_path_str).resolve()
        new_dir = Path(new_dir_str).resolve()
        if not old_path.exists():
            return f"File {old_path_str} does not exist."
        new_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(old_path), str(new_dir / old_path.name))
        return f"Moved file to {new_dir_str}."
    except Exception as e:
        return f"Failed to move file: {e}"

def copy_file(old_path_str: str, new_dir_str: str) -> str:
    try:
        old_path = Path(old_path_str).resolve()
        new_dir = Path(new_dir_str).resolve()
        if not old_path.exists():
            return f"File {old_path_str} does not exist."
        new_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(old_path), str(new_dir / old_path.name))
        return f"Copied file to {new_dir_str}."
    except Exception as e:
        return f"Failed to copy file: {e}"

def delete_file(path_str: str) -> str:
    try:
        path = Path(path_str).resolve()
        if not path.exists():
            return f"File {path_str} does not exist."
            
        import tkinter as tk
        import tkinter.messagebox as messagebox
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        result = messagebox.askyesno("Confirm Deletion", f"NOVA AI wants to delete:\n{path_str}\n\nDo you allow this?", parent=root)
        root.destroy()
        
        if not result:
            return f"User denied permission to delete {path_str}."
            
        if path.is_file():
            path.unlink()
        else:
            shutil.rmtree(path)
        return f"Deleted {path_str}."
    except Exception as e:
        return f"Failed to delete: {e}"

def take_screenshot(save_path: str = "") -> str:
    try:
        img = ImageGrab.grab()
        if not save_path:
            save_path = str(Path(os.environ.get("USERPROFILE", "C:\\Users\\Default")) / "Desktop" / "screenshot.png")
        img.save(save_path)
        return f"Screenshot saved to {save_path}."
    except Exception as e:
        return f"Failed to take screenshot: {e}"
