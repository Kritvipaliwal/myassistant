import os

replacements = [
    ("Hey Aashi", "Hey Assistant"),
    ("hey aashi", "hey assistant"),
    ("AashiApp", "AIAssistantApp"),
    ("Aashi", "AIAssistant"),
    ("aashi", "aiassistant"),
    ("AASHI", "AIASSISTANT")
]

target_dir = r"c:\Users\hp\OneDrive\Desktop\myassistant\aiassistant"

for root, dirs, files in os.walk(target_dir):
    if "logs" in root or "database" in root or "__pycache__" in root:
        continue
    for file in files:
        if file.endswith((".py", ".md", ".txt", ".env", ".example")):
            filepath = os.path.join(root, file)
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            
            new_content = content
            for old, new in replacements:
                new_content = new_content.replace(old, new)
                
            if new_content != content:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(new_content)
                print(f"Updated {filepath}")
