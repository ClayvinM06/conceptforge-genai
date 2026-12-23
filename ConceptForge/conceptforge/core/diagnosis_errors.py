from pathlib import Path
import re


def describe_failure(exc):
    kind = type(exc).__name__
    response = getattr(exc, "response", None)
    status = getattr(exc, "code", None) or getattr(response, "status_code", None)
    code = str(status) if re.fullmatch(r"[45]\d\d", str(status)) else ""
    detail = str(exc).casefold()
    if "missing gemini_api_key" in detail:
        root = Path(__file__).resolve().parents[1]
        if (root / ".env.txt").is_file() and not (root / ".env").is_file():
            return "ENV-TXT", "Rename .env.txt to .env beside app.py and restart Streamlit."
        return "KEY-MISSING", "Check GEMINI_API_KEY in .env beside app.py and fully restart Streamlit."
    if code in ("400", "401", "403") and any(token in detail for token in (
        "api_key_invalid", "api_key_expired", "api key not valid", "api key expired",
        "api key was reported as leaked", "api key has been blocked"
    )):
        return code + "-KEY", "Gemini rejected the key. Verify it privately in AI Studio and restart Streamlit after correcting it."
    if code == "400" and any(word in detail for word in ("response_schema", "responseschema", "response_json_schema", "responsejsonschema", "response schema")):
        return "400-SCHEMA", "Gemini rejected the structured response schema. Check model support for structured output."
    if code == "400" and "failed_precondition" in detail:
        return "400-PRECONDITION", "Check the selected project's eligibility and model access in AI Studio."
    if code == "429":
        delay = re.search(r'(?:retry in\s+|retrydelay[\W_]+)(\d{1,5})(?:\.\d+)?s', detail)
        if "limit: 0" in detail or "limit = 0" in detail:
            return "429-ZERO", "The service reported a zero limit. Check the project's quota for this model in AI Studio."
        if delay:
            return "429-LIMIT", f"Rate or quota limit reached. Wait at least {int(delay[1]) + 1} seconds. Check project limits in AI Studio if this persists."
        return "429-LIMIT", "Rate or quota limit reached. Check the project's limits and reset time in AI Studio before retrying."
    messages = {
        "400": "Gemini rejected the request. Check the model and request settings.",
        "401": "Authentication failed. Verify the app's key in AI Studio and restart Streamlit.",
        "402": "Check the project's billing status in AI Studio.",
        "403": "Access denied. Check project permissions, restrictions and model access.",
        "404": "Requested resource unavailable. Check GEMINI_MODEL against the models available to your project.",
        "500": "Gemini encountered a server error. Try again later.",
        "503": "Gemini is temporarily unavailable. Wait before retrying.",
        "504": "Gemini timed out. Try again later."
    }
    if code:
        return code, messages.get(code, "The service returned an HTTP error. Share only the diagnostic code.")
    if "timeout" in kind.casefold() or isinstance(exc, TimeoutError):
        return "TIMEOUT", "The connection timed out. Check connectivity and retry later."
    if isinstance(exc, ConnectionError) or kind in ("ConnectError", "ProxyError", "ReadError", "NetworkError", "SSLError"):
        return "CONNECTION", "Check the connection to Gemini, including any proxy or certificate issue."
    if "gemini returned no structured content" in detail:
        return "EMPTY-RESPONSE", "Gemini supplied no structured answer. Try a short, clear explanation."
    if isinstance(exc, ImportError):
        return "IMPORT", "Use the project virtual environment and check dependencies in requirements.txt."
    if isinstance(exc, UnicodeError):
        return "ENCODING", "Check the text encoding of .env and the configured credentials."
    if kind in {"ValueError", "TypeError", "KeyError", "AttributeError", "RuntimeError", "IndexError", "ValidationError"}:
        return "APP-" + kind, "The check stopped in the app or SDK. Share only the diagnostic code."
    return "UNKNOWN", "No recognised service error was available. Share only the diagnostic code."


def safe_location(exc):
    trace = exc.__traceback__
    last = ""
    while trace:
        filename = Path(trace.tb_frame.f_code.co_filename).name
        if filename in ("diagnosis_engine.py", "diagnosis_ui.py", "llm_client.py"):
            last = f" · {filename} line {trace.tb_lineno}"
        trace = trace.tb_next
    return last
