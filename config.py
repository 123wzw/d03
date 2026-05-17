import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    LLM_MODEL = os.getenv("LLM_MODEL", "llama3")
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
    LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "180"))
    
    SUPPORTED_EXTENSIONS = {".py", ".js"}
    
    MAX_CODE_LENGTH = int(os.getenv("MAX_CODE_LENGTH", "2000"))
    
    REPORT_DIR = os.getenv("REPORT_DIR", "./reports")
    
    CONTEXT_WINDOW_SIZE = int(os.getenv("CONTEXT_WINDOW_SIZE", "4096"))
    
    @classmethod
    def ensure_report_dir(cls):
        os.makedirs(cls.REPORT_DIR, exist_ok=True)
