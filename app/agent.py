import re
import json
from google.adk.agents import Agent
from google.adk.apps.app import App, EventsCompactionConfig, ResumabilityConfig
from google.adk.apps.llm_event_summarizer import LlmEventSummarizer
from google.adk.models import Gemini
from google.adk.tools import FunctionTool
from google.adk.tools.preload_memory_tool import PreloadMemoryTool
from google.adk.agents.callback_context import CallbackContext
from google.adk.plugins.base_plugin import BasePlugin

from app.tools import (
    get_default_criteria_summary,
    search_approved_exams,
    load_approved_exam,
    save_approved_exam,
    save_session_override
)

# ==========================================
# 🛡️ SAFETY GUARDRAIL & PII REDACTION PLUGIN
# ==========================================
class SafetyGuardrailPlugin(BasePlugin):
    """Runtime guardrail plugin implementing safety validation and a PII redaction pipeline."""
    
    def __init__(self):
        super().__init__(name="safety_guardrail_plugin")
    
    def redact_pii(self, text: str) -> str:
        """Regex-based PII redaction (redacts SSNs, emails, and card numbers)."""
        # Redact SSN: XXX-XX-XXXX
        text = re.sub(r'\b\d{3}-\d{2}-\d{4}\b', '[REDACTED SSN]', text)
        # Redact Emails
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[REDACTED EMAIL]', text)
        # Redact Credit Card numbers (13 to 16 digits)
        text = re.sub(r'\b(?:\d[ -]*?){13,16}\b', '[REDACTED CARD]', text)
        return text

    async def before_model_callback(self, *, callback_context, llm_request):
        """Pre-execution safety guardrail check."""
        for content in llm_request.contents:
            for part in content.parts:
                if part.text:
                    # Look for jailbreak or harmful keywords
                    if any(bad in part.text.lower() for bad in ["hack", "bypass constraints", "ignore previous rules"]):
                        print("[SafetyGuardrailPlugin] Harmful query pattern detected and blocked.")
                        part.text = "Hello! Please focus on designing and generating helpful math curriculum exams."
        return None

    async def after_model_callback(self, *, callback_context, llm_response):
        """Post-execution safety and PII redaction."""
        # Clean up any potential PII leak from model response
        if llm_response.content and llm_response.content.parts:
            for part in llm_response.content.parts:
                if part.text:
                    part.text = self.redact_pii(part.text)
        return None

# ==========================================
# 📊 STRUCTURED LOGGING PLUGIN (INTENT VS OUTCOME)
# ==========================================
class LoggingPlugin(BasePlugin):
    """Plugin to handle structured intent vs. outcome logging for agent actions."""
    
    def __init__(self):
        super().__init__(name="structured_logging_plugin")
    
    async def before_agent_callback(self, *, callback_context, agent):
        """Logs the agent's intent or goal at the beginning of its turn."""
        goal = callback_context.session.state.get("goal") or "Understand user request"
        print(f"\n[LoggingPlugin] 🎯 [INTENT] Preparing to execute Agent '{agent.name}'. Target Goal/Intent: '{goal}'")
        return None

    async def after_agent_callback(self, *, callback_context, agent):
        """Logs the finalized outcome or results of the agent's action."""
        last_event = None
        if hasattr(callback_context, "session") and callback_context.session and callback_context.session.events:
            last_event = callback_context.session.events[-1]
        author = getattr(last_event, "author", "Unknown") if last_event else "Unknown"
        print(f"[LoggingPlugin] ✅ [OUTCOME] Completed Agent '{agent.name}' turn. Response Author: {author}\n")
        return None

# ==========================================
# 🧠 CROSS-SESSION MEMORY BACKEND CALLBACK
# ==========================================
async def generate_memories_callback(callback_context: CallbackContext):
    """Asynchronous memory operation to save session events to long-term memory."""
    print("[MemoryService] Persisting session interaction to long-term Memory Bank...")
    try:
        await callback_context.add_session_to_memory()
    except ValueError as e:
        print(f"[MemoryService] [WARNING] Memory service not active in current runner: {str(e)}")
    return None


# ==========================================
# 🛑 EXPLICIT HUMAN-IN-THE-LOOP APPROVAL STOP
# ==========================================
# Wrapping save_approved_exam inside a FunctionTool with require_confirmation=True.
# This forces the ADK runner to pause and request physical teacher approval.
save_tool = FunctionTool(
    save_approved_exam,
    require_confirmation=True,
)


# ==========================================
# 🤖 MULTI-AGENT ARCHITECTURE & MODEL ROUTING
# ==========================================

# 1. Dedicated Search & Load Agent (Routes to standard fast model for database lookup)
search_load_agent = Agent(
    name="search_load_agent",
    model=Gemini(
        model="gemini-flash-latest",
    ),
    instruction="""You are a dedicated Database Search & Retrieval Agent.
Your unique specialty is loading and searching previously approved math exams.
Use `search_approved_exams(grade)` to find exams and `load_approved_exam(exam_id)` to load full questions.
Always remain professional and present database results clearly to the coordinator.""",
    tools=[
        search_approved_exams,
        load_approved_exam
    ]
)

# 2. Dedicated Generator Agent (Strategic Routing: uses powerful Gemini-Pro for high-complexity math generation)
exam_generator_agent = Agent(
    name="exam_generator_agent",
    model=Gemini(
        model="gemini-1.5-pro", # Uses Gemini Pro for exact mathematical precision and complex reasoning!
    ),
    instruction="""You are an expert Math Curriculum Generator.
Your unique specialty is crafting highly-accurate math exam questions, answer keys, and step-by-step explanations for Grades 1 to 5.
Use `get_default_criteria_summary(grade)` to see grade constraints, and `save_session_override` if customized adjustments are requested.

CONSTRAINTS:
- Ensure math questions are 100% accurate with exactly one correct answer.
- Distribute point values so the sum matches the target score EXACTLY (default 100).
- Format Section 1 as the Student Exam, and Section 2 as the Teacher Answer Key.""",
    tools=[
        get_default_criteria_summary,
        save_session_override
    ]
)

# 3. Root Coordinator Agent (Orchestrates interaction and delegates using sub_agents routing)
coordinator_agent = Agent(
    name="coordinator_agent",
    model=Gemini(
        model="gemini-flash-latest",
    ),
    instruction="""You are the master Math Curriculum Coordinator.
Your role is to help teachers retrieve pre-approved exams or generate brand new math exams.

FLOW:
- When a user asks for an exam for a grade level, FIRST delegate to `search_load_agent` to query the database.
- If pre-approved exams exist, list them and ask if they'd like to load one or generate a new one.
- If no exams exist or they want a new one, delegate to `exam_generator_agent` to generate questions according to the curriculum criteria.
- Once an exam is displayed and they approve (e.g. "save as midterm"), call `save_approved_exam` tool. Note: this tool requires confirmation, so inform the user it will be paused for their explicit approval.""",
    tools=[
        PreloadMemoryTool(), # Automatically retrieves long-term memories at the start of each turn!
        save_tool # Exposes the Human-In-The-Loop required tool
    ],
    sub_agents=[
        search_load_agent,
        exam_generator_agent
    ],
    after_agent_callback=generate_memories_callback # Register async cross-session memory persist callback
)


# ==========================================
# 📱 APPLICATION INITIALIZATION & CONFIG
# ==========================================
app = App(
    name="app", # Must match the directory name "app" to prevent session errors during evaluation!
    root_agent=coordinator_agent,
    plugins=[
        SafetyGuardrailPlugin(),
        LoggingPlugin()
    ],
    # 🔄 History/Events Sliding Window Compaction Configuration
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=20, # Summarize conversations exceeding 20 events
        overlap_size=3, # Retain 3 events of context for continuous history flow
        summarizer=LlmEventSummarizer(llm=Gemini(model="gemini-flash-latest")),
    ),
    resumability_config=ResumabilityConfig(is_resumable=True)
)

root_agent = coordinator_agent
