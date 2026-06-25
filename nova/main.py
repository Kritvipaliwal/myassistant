import sys
from pathlib import Path

# Add project root directory to path to support standard package imports
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from utils.logger import logger
from database.connection import db
from gui.app import NovaApp

def main():
    """Application startup sequence."""
    logger.info("=========================================")
    logger.info("Initializing NOVA AI Personal AI Companion")
    logger.info("=========================================")
    
    # 1. Verify DB is loaded
    try:
        db_path = db.db_path
        logger.info(f"Database successfully verified at {db_path}")
    except Exception as e:
        logger.critical(f"Failed to verify database connection: {e}")
        sys.exit(1)

    # 2. Launch GUI
    logger.info("Starting CustomTkinter desktop UI...")
    try:
        app = NovaApp()
        logger.info("Entering app.mainloop()...")
        app.mainloop()
        logger.info("app.mainloop() exited gracefully.")
    except Exception as e:
        logger.critical(f"NOVA AI encountered a fatal GUI runtime error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
