'''
Multi agent architecture. (Works perfectly)

- Fixed the issue of the greeting agent asking the first question by instructing the greeter agent to not ask the form questions to the user but use the start_form_filling tool to handle the form filling.
- Added a new system prompt to the form filler agent to ensure every question is answered before moving on.
'''

import logging
import os
# import argparse # Removed
# import asyncio # Removed
from dataclasses import dataclass, field
from typing import Annotated, Optional, Dict, List, Tuple, Any, TypeAlias

import yaml
from dotenv import load_dotenv
from pydantic import Field as PydanticField

from livekit.agents import JobContext, WorkerOptions, cli # Restored JobContext, WorkerOptions, cli
from livekit.agents.llm import function_tool, ChatMessage
from livekit.agents.voice import Agent, AgentSession, RunContext
from livekit.agents.voice.room_io import RoomInputOptions
from livekit.plugins import cartesia, deepgram, openai, silero
from livekit.plugins import elevenlabs
# from livekit import api # Removed api import

logger = logging.getLogger("form-filler")
logger.setLevel(logging.INFO)

load_dotenv()

# --- 1. Define Form Fields ---
FORM_FIELDS = [
    "Please Briefly introduce yourself first.",
    "What do you know about our organization?",
    "Can you briefly share the projects you have worked on.",
    "What are your salary expectations?",
    "What is your notice period?"
]

# --- 2. Define the State (UserData) ---
@dataclass
class UserData:
    field_and_answers: Dict[int, Optional[str]] = field(default_factory=lambda: {i: None for i in range(len(FORM_FIELDS))})
    form_complete: bool = False
    agents: Dict[str, 'BaseAgent'] = field(default_factory=dict)
    prev_agent: Optional['BaseAgent'] = None

    def summarize_fields(self) -> str:
        """Generates a string summary of the form fields and their current answers."""
        summary_lines = ["Current Form State:"]
        for i, question in enumerate(FORM_FIELDS):
            answer = self.field_and_answers.get(i)
            summary_lines.append(f"{i}: {question}: {answer if answer is not None else 'Not provided'}")
        return "\n".join(summary_lines)

    def check_completion(self) -> bool:
        """Checks if all form fields have been answered."""
        return all(answer is not None for answer in self.field_and_answers.values())

    def summarize(self) -> str:
        """Summarizes the entire user data state."""
        data = {
            "form_state": self.summarize_fields(),
            "form_complete": self.form_complete,
            "current_agent": self.prev_agent.__class__.__name__ if self.prev_agent else "None",
        }
        return yaml.dump(data)

RunContext_T: TypeAlias = RunContext[UserData]

# --- 3. Define Agents ---

class BaseAgent(Agent):
    """Base class for agents with common transfer logic."""
    async def on_enter(self, agent_name: str) -> None:
        logger.info(f"Entering task: {agent_name}")
        userdata: UserData = self.session.userdata
        chat_ctx = self.chat_ctx.copy()

        if isinstance(userdata.prev_agent, Agent):
            truncated_chat_ctx = userdata.prev_agent.chat_ctx.copy(
                exclude_instructions=True, exclude_function_call=False
            ).truncate(max_items=6)
            existing_ids = {item.id for item in chat_ctx.items}
            items_copy = [item for item in truncated_chat_ctx.items if item.id not in existing_ids]
            chat_ctx.items.extend(items_copy)

        # Add system message using the standard method (appends to the end)
        system_content = f"You are the {agent_name}. Current user data: {userdata.summarize()}"
        chat_ctx.add_message(role="system", content=system_content)

        await self.update_chat_ctx(chat_ctx)

    async def _transfer_to_agent(self, name: str, context: RunContext_T) -> tuple[Agent, str]:
        userdata = context.userdata
        current_agent = context.session.current_agent
        next_agent = userdata.agents[name]
        userdata.prev_agent = current_agent

        logger.info(f"Transferring from {current_agent.__class__.__name__} to {name}")
        return next_agent, f"System Note: Transferring to {name} agent."

@function_tool()
async def to_greeter(context: RunContext_T) -> tuple[Agent, str]:
    """Called when user asks unrelated questions or wants to restart."""
    curr_agent: BaseAgent = context.session.current_agent
    return await curr_agent._transfer_to_agent("greeter", context)

class GreeterAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are a friendly HR assistant. Your job is to greet the user, "
                "explain the purpose (form filling for job application screening), "
                "and ask if they are ready to begin. Once they confirm, use the "
                "`start_form_filling` tool. You should not ask the form questions to the user but use the start_form_filling tool to handle the form filling and inform the user that the form collection agent will take over."
            ),
            llm=openai.LLM(model="gpt-4o"),
            tts=openai.TTS(model="gpt-4o-mini-tts", voice="alloy"),
            vad=silero.VAD.load()
            # tts=elevenlabs.TTS(model="eleven_multilingual_v2")
        )

    async def on_enter(self) -> None:
        await super().on_enter("GreeterAgent")
        await self.session.say(
            "Hello! I'm an HR Assistant Agent from Tkxel. I need to ask you a few "
            "questions to understand your background for the application process. "
            "Are you ready to begin?"
        )

    @function_tool()
    async def start_form_filling(self, context: RunContext_T) -> tuple[Agent, str]:
        """
        Call this function ONLY when the user explicitly confirms they are ready
        to start answering the form questions.
        """
        return await self._transfer_to_agent("form_filler", context)

@function_tool()
async def update_form_field(
    field_index: Annotated[int, PydanticField(description="The index of the form field to update.")],
    answer: Annotated[str, PydanticField(description="The extracted answer string to be placed in the specified field index.")],
    context: RunContext_T,
) -> str:
    """
    Call this function ONLY when the user's last message provides a clear answer
    (new or corrected) for a specific form field. Extract the field index and
    the answer accurately from the user's response. Do not call this if the
    field already has the correct answer.
    """
    userdata = context.userdata
    current_answers = userdata.field_and_answers
    is_valid_update_attempt = (
        field_index is not None and isinstance(field_index, int) and
        0 <= field_index < len(FORM_FIELDS) and answer is not None and
        isinstance(answer, str) and answer.strip() != ""
    )

    if not is_valid_update_attempt:
        logger.warning(f"Invalid update attempt: Index={field_index}, Answer='{answer}'")
        return "System Note: Invalid data received for update. Could not update field."

    extracted_answer_stripped = answer.strip()
    current_answer = current_answers.get(field_index)
    current_answer_stripped = current_answer.strip() if isinstance(current_answer, str) else None
    field_name = FORM_FIELDS[field_index]

    if current_answer_stripped is None or current_answer_stripped == "" or current_answer_stripped != extracted_answer_stripped:
        logger.info(f"Updating field {field_index} ('{field_name}') with answer: '{extracted_answer_stripped}'")
        userdata.field_and_answers[field_index] = extracted_answer_stripped
        if userdata.check_completion():
            userdata.form_complete = True
            logger.info("Form is now complete.")

            logger.info("--- FINAL FORM ANSWERS ---")
            for i, question in enumerate(FORM_FIELDS):
                answer = userdata.field_and_answers.get(i, "ERROR: Answer not found")
                logger.info(f"Q{i}: {question}")
                logger.info(f"A{i}: {answer}")
            logger.info("--------------------------")

            return f"System Note: Field '{field_name}' updated to '{extracted_answer_stripped}'. All fields are now complete."
        else:
            return f"System Note: Field '{field_name}' updated to '{extracted_answer_stripped}'. The form is not yet complete."
    else:
        logger.info(f"Field {field_index} ('{field_name}') already contains the answer '{extracted_answer_stripped}'. No update needed.")
        return f"System Note: Field '{field_name}' already has the correct answer. No update performed."

class FormFillerAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(
            instructions="",
            llm=openai.LLM(model="gpt-4o"),
            tts=openai.TTS(model="gpt-4o-mini-tts", voice="ash"),
            # tts=elevenlabs.TTS(
            #     model="eleven_multilingual_v2"
            # ),
            tools=[update_form_field, to_greeter],
        )
        self._should_generate_completion_message = False

    async def on_enter(self) -> None:
        """Called when the agent takes control."""
        await super().on_enter("FormFillerAgent")
        logger.info("FormFillerAgent taking control.")

    def _build_system_prompt(self, userdata: UserData) -> str:
        """Builds the system prompt dynamically based on current state."""
        form_summary = userdata.summarize_fields()
        current_unfilled_index = self._get_next_unfilled_field_index(userdata)
        current_question = FORM_FIELDS[current_unfilled_index] if current_unfilled_index is not None else "None (Form Complete)"

        prompt = f"""
You are a persistent but friendly form-filling assistant. You have taken over from the Greeter. Your task is to collect specific information by asking questions sequentially to fill the form, ensuring **every** question is answered before moving on.

Current Form State:
{form_summary}

Your **immediate goal** is to get an answer for the *first* currently unfilled field:
Index: {current_unfilled_index}
Question: "{current_question}"

Based on the conversation history and the current form state:

1.  **Focus on the Current Question:** Your primary focus is getting an answer for index {current_unfilled_index} ("{current_question}").
2.  **Interact with the user:**
    *   Ask the question for index {current_unfilled_index} clearly and conversationally.
    *   **Crucially: If the user's response is ambiguous, off-topic, or does not provide a clear answer *specifically for index {current_unfilled_index}*, you MUST politely re-ask the *same* question ({current_unfilled_index}: "{current_question}") or ask for clarification relevant to *that specific question*. Do NOT move to the next question.**
    *   **Refuse Skips: If the user explicitly asks to skip the current question or move to the next one, politely refuse and state that you need an answer to the current question ({current_unfilled_index}) before proceeding.**
    *   If the user's *last message* provides a clear answer *specifically for index {current_unfilled_index}*, use the `update_form_field` tool with `field_index={current_unfilled_index}` and the extracted answer.
    *   Only *after* `update_form_field` has been successfully called for index {current_unfilled_index} should you then identify the *new* next unfilled field and ask that question in your next turn.
    *   If the user asks an unrelated question or wants to stop, use the `to_greeter` tool.
3.  **Completion:** When the `update_form_field` tool indicates all fields are complete, generate a final confirmation message, summarizing briefly and thanking the user. Do not ask more questions.

**Tool Usage:**
- Use `update_form_field` *only* when the user provides a clear answer for the **current target field (index {current_unfilled_index})**.
- Use `to_greeter` if the conversation goes off-topic.
- Otherwise, generate a natural language response (ask/re-ask the current question {current_unfilled_index}, clarify, confirm completion).

Focus now on getting the answer for question index {current_unfilled_index}.
"""
        return prompt

    def _get_next_unfilled_field_index(self, userdata: UserData) -> Optional[int]:
         """Finds the index of the first field without an answer."""
         for i, answer in userdata.field_and_answers.items():
             if answer is None:
                 return i
         return None

    async def process_llm_result(self, text: str, function_calls: Optional[List[dict]]):
        """Override to inject dynamic prompt before LLM call and handle completion."""
        userdata: UserData = self.session.userdata

        if userdata.form_complete and not self._should_generate_completion_message:
            self._should_generate_completion_message = True

        chat_ctx = self.chat_ctx.copy()
        chat_ctx.items = [item for item in chat_ctx.items if item.role == 'system' and "Current user data:" not in item.content]
        system_prompt = self._build_system_prompt(userdata)
        chat_ctx.add_message(role="system", content=system_prompt)

        instruction = None
        if self._should_generate_completion_message:
             instruction = ("The form is now complete. Generate a final confirmation message for the user, "
                            "summarizing the collected information briefly and thanking them. Do not ask more questions.")
        elif not text and not function_calls:
            first_question_index = self._get_next_unfilled_field_index(userdata)
            if first_question_index is not None:
                first_question = FORM_FIELDS[first_question_index]
                instruction = f"Ask the first question: '{first_question}'"
            elif userdata.form_complete:
                 instruction = ("The form is already complete. Generate a final confirmation message for the user, "
                                "summarizing the collected information briefly and thanking them.")

        await self.update_chat_ctx(chat_ctx)

        await super().process_llm_result(text, function_calls, instructions=instruction)

        if self._should_generate_completion_message:
            self._should_generate_completion_message = False


# --- 4. Entrypoint and Worker Setup ---
# Restored original entrypoint using JobContext
async def entrypoint(ctx: JobContext):
    await ctx.connect() # Worker connects using context
    logger.info("Starting Multi-Agent Form Filler job")

    userdata = UserData()

    greeter_agent = GreeterAgent()
    form_filler_agent = FormFillerAgent()

    userdata.agents["greeter"] = greeter_agent
    userdata.agents["form_filler"] = form_filler_agent

    # Removed explicit credential fetching and token generation

    # Initialize AgentSession without connection details (handled by ctx)
    session = AgentSession[UserData](
        userdata=userdata,
        stt=deepgram.STT(),
        llm=openai.LLM(model="gpt-4o"),
        tts=openai.TTS(model="gpt-4o-mini-tts", voice="ash"),
        vad=silero.VAD.load()
    )

    # Start session using the room from the context
    await session.start(
        room=ctx.room, # Use room from JobContext
        # identity=identity, # Identity is handled by the worker/job context
        agent=userdata.agents["greeter"]
    )
    # logger.info(f"Agent session started for {identity} in room {room_name}") # Logging handled internally
    # await asyncio.Future() # Worker framework keeps it alive


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Removed argument parsing

    # Restore original environment variable checks (add others as needed)
    required_env_vars = ["OPENAI_API_KEY", "DEEPGRAM_API_KEY", "LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"]
    missing_vars = [var for var in required_env_vars if not os.environ.get(var)]
    if missing_vars:
        # Log error but don't exit immediately, worker might handle it
        logger.error(f"Missing required environment variables needed by agent/plugins: {', '.join(missing_vars)}")
    if not os.environ.get("CARTESIA_API_KEY"):
         logger.warning("CARTESIA_API_KEY environment variable not set (optional).")

    # Restore worker execution
    # Removed try/except asyncio block
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
