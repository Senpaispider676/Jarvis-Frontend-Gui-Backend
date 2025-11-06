from dotenv import load_dotenv
import os
import asyncio
import base64
import google.generativeai as genai
from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import google, noise_cancellation
from Jarvis_prompts import instructions_prompt, Reply_prompts
from memory_store import ConversationMemory
from memory_loop import MemoryExtractor
from jarvis_reasoning import thinking_capability
import subprocess
import sys

# ✅ Load environment variables
load_dotenv()

print("✅ Running agent.py (Jarvis Agent started)")

# ✅ Configure Google Gemini API
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# ✅ Enable speaker output for LiveKit
os.environ["LIVEKIT_AUDIO_OUTPUT_DEVICE"] = "default"

# ✅ Fallback TTS (in case LiveKit voice fails)
try:
    import pyttsx3
    tts_engine = pyttsx3.init()
    tts_engine.setProperty('rate', 185)
except Exception as e:
    tts_engine = None
    print(f"⚠️ pyttsx3 not available: {e}")


# ✅ Image Generation Tool
async def generate_image_with_gemini(prompt: str, save_path: str = "generated_image.png"):
    """
    Generates an image using gemini-2.0-flash from a text prompt.
    """
    print(f"🎨 Generating image for prompt: {prompt}")
    try:
        model = genai.GenerativeModel("gemini-2.0-flash")

        # Request image generation
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "image/png"}
        )

        # Extract image data and save
        image_data = response.candidates[0].content.parts[0].data
        image_bytes = base64.b64decode(image_data)

        with open(save_path, "wb") as f:
            f.write(image_bytes)

        print(f"✅ Image generated and saved as {save_path}")
        return save_path

    except Exception as e:
        print(f"❌ Error generating image: {e}")
        return None

def launch_gui():
    """
    Launch the JARVIS GUI (Jarvis_main_gui.py) in a separate process.
    """
    gui_script = os.path.join(os.path.dirname(__file__), "Jarvis_main_gui.py")

    if not os.path.exists(gui_script):
        print("❌ GUI script not found! Expected at:", gui_script)
        return

    try:
        print("🚀 Launching GUI...")
        subprocess.Popen([sys.executable, gui_script])
        print("✅ GUI launched successfully.")
    except Exception as e:
        print("❌ Failed to launch GUI:", e)


class Assistant(Agent):
    def __init__(self, chat_ctx) -> None:
        super().__init__(
            chat_ctx=chat_ctx,
            instructions=instructions_prompt,
            llm=google.beta.realtime.RealtimeModel(voice="Charon"),
            tools=[thinking_capability],
        )

    async def say(self, text: str):
        """🗣️ Override say() to ensure voice output"""
        print(f"🗣️ Jarvis speaking: {text}")
        try:
            await super().say(text)
        except Exception as e:
            print(f"⚠️ LiveKit voice failed: {e}")
            if tts_engine:
                tts_engine.say(text)
                tts_engine.runAndWait()


async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(preemptive_generation=True)
    current_ctx = session.history.items
    assistant = Assistant(chat_ctx=current_ctx)

    await session.start(
        room=ctx.room,
        agent=assistant,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVC()
        ),
    )

    # ✅ Generate reply
    reply_text = await session.generate_reply(instructions=Reply_prompts)

    if reply_text:
        reply_text = reply_text.replace("Gaurav", "Harshit")
        print(f"🧠 Reply Generated: {reply_text}")
        await assistant.say(reply_text)

        # ✅ Check if user requested an image
        if "generate image" in reply_text.lower() or "image of" in reply_text.lower():
            # Extract the prompt from the reply
            prompt = reply_text.replace("generate image", "").replace("image of", "").strip()
            await assistant.say(f"🖼️ Generating image for: {prompt}")
            image_path = await generate_image_with_gemini(prompt)
            if image_path:
                await assistant.say("✅ Image successfully created.")
            else:
                await assistant.say("❌ Sorry, I couldn’t generate the image.")

    # ✅ Process memory
    conv_ctx = MemoryExtractor()
    await conv_ctx.run(current_ctx)

if __name__ == "__main__":
    launch_gui()  # ✅ Launch the visual HUD
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
