import logging, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
logging.basicConfig(level=logging.INFO)
logging.getLogger("tenacity").setLevel(logging.DEBUG)
logging.getLogger("google_genai").setLevel(logging.DEBUG)
from langchain_google_genai import ChatGoogleGenerativeAI
from app.config import get_settings

s = get_settings()
for model in [s.gemini_model, "gemini-2.5-flash"]:
    llm = ChatGoogleGenerativeAI(model=model, google_api_key=s.google_api_key, max_retries=0, timeout=40)
    t0 = time.perf_counter()
    try:
        llm.invoke("Say pong")
        print(f"{model}: ok in {time.perf_counter() - t0:.1f}s")
    except Exception as e:
        print(f"{model}: FAILED after {time.perf_counter() - t0:.1f}s -> {type(e).__name__}: {str(e)[:300]}")