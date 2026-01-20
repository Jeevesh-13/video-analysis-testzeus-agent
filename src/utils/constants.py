"""Constants used throughout the application."""

# Environment variable names
ENV_OPENAI_API_KEY = "OPENAI_API_KEY"
ENV_ANTHROPIC_API_KEY = "ANTHROPIC_API_KEY"
ENV_AZURE_OPENAI_API_KEY = "AZURE_OPENAI_API_KEY"
ENV_AZURE_OPENAI_ENDPOINT = "AZURE_OPENAI_ENDPOINT"
ENV_GEMINI_API_KEY = "GEMINI_API_KEY"
ENV_LOG_LEVEL = "LOG_LEVEL"

# Default values
DEFAULT_TEMPERATURE = 0.1
DEFAULT_MAX_TOKENS = 4000
DEFAULT_VISION_TEMPERATURE = 0.0
DEFAULT_VISION_MAX_TOKENS = 2000

# Video processing defaults
DEFAULT_FPS = 1
DEFAULT_MAX_FRAMES = 300
DEFAULT_BATCH_SIZE = 5
DEFAULT_SIMILARITY_THRESHOLD = 0.85

# File patterns
VIDEO_PATTERN = "*.webm"
PLANNING_LOG_FILENAME = "agent_inner_logs.json"
TEST_OUTPUT_FILENAME = "test_result.xml"

# Output file patterns
REPORT_FILENAME_PATTERN = "deviation_report_{timestamp}.md"
ANALYSIS_DATA_FILENAME_PATTERN = "analysis_data_{timestamp}.json"

# Deviation severity order (for comparison)
SEVERITY_ORDER = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1
}

# Deviation types
DEVIATION_TYPE_NOT_VISIBLE = "step_not_visible"
DEVIATION_TYPE_SKIPPED = "step_skipped"
DEVIATION_TYPE_ALTERED = "step_altered"
DEVIATION_TYPE_LOW_CONFIDENCE = "low_confidence"
DEVIATION_TYPE_NOT_ANALYZED = "step_not_analyzed"
DEVIATION_TYPE_PARSING_ERROR = "parsing_error"

# Status values
STATUS_PASSED = "passed"
STATUS_WARNING = "warning"
STATUS_FAILED = "failed"

# Image MIME types
IMAGE_MIME_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif"
}

# LLM Provider names
PROVIDER_OPENAI = "openai"
PROVIDER_ANTHROPIC = "anthropic"
PROVIDER_OLLAMA = "ollama"
PROVIDER_GEMINI = "gemini"
PROVIDER_AZURE = "azure"

# Default Ollama base URL
OLLAMA_DEFAULT_BASE_URL = "http://localhost:11434/v1"

# AutoGen configuration
AUTOGEN_USER_PROXY_NAME = "UserProxy"
AUTOGEN_HUMAN_INPUT_MODE_NEVER = "NEVER"
AUTOGEN_MAX_CONSECUTIVE_AUTO_REPLY = 0

# Logging
DEFAULT_LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
