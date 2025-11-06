import os
import subprocess
import sys
import logging
import asyncio
from typing import List

# ✅ fuzzy search
try:
    from fuzzywuzzy import process
except ImportError:
    process = None

# ✅ optional window focus
try:
    import pygetwindow as gw
except ImportError:
    gw = None

from langchain.tools import tool


# ✅ Ensure UTF-8 logging works cross-platform
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

logging.basicConfig(level=logging.INFO, format="%(asctime)s — %(message)s", encoding='utf-8')
logger = logging.getLogger(__name__)


# 🪟 Focus specific window by title keyword
async def focus_window(title_keyword: str) -> bool:
    if not gw:
        logger.warning("⚠ pygetwindow module नहीं मिला — focus feature disabled.")
        return False

    await asyncio.sleep(1.5)
    title_keyword = title_keyword.lower().strip()

    for window in gw.getAllWindows():
        if title_keyword in window.title.lower():
            try:
                if window.isMinimized:
                    window.restore()
                window.activate()
                logger.info(f"🪟 Window focus में है: {window.title}")
                return True
            except Exception as e:
                logger.warning(f"⚠ Window focus fail: {e}")
                return False

    logger.warning("⚠ Focus करने के लिए window नहीं मिली।")
    return False


# 📂 Build a recursive file index
async def index_files(base_dirs: List[str]):
    file_index = []
    for base_dir in base_dirs:
        if not os.path.exists(base_dir):
            logger.warning(f"⚠ Directory नहीं मिला: {base_dir}")
            continue
        for root, _, files in os.walk(base_dir):
            for f in files:
                file_index.append({
                    "name": f,
                    "path": os.path.join(root, f),
                    "type": "file"
                })
    logger.info(f"✅ {len(file_index)} files को index किया गया।")
    return file_index


# 🔍 Find the best file match using fuzzy search
async def search_file(query, index):
    if not process:
        logger.error("❌ fuzzywuzzy module नहीं मिला — file search काम नहीं करेगा।")
        return None

    choices = [item["name"] for item in index]
    if not choices:
        logger.warning("⚠ Match करने के लिए कोई files नहीं हैं।")
        return None

    best_match, score = process.extractOne(query, choices)
    logger.info(f"🔍 Matched '{query}' to '{best_match}' (Score: {score})")
    if score > 70:
        for item in index:
            if item["name"] == best_match:
                return item
    return None


# 📂 Open the file asynchronously
async def open_file(item):
    try:
        logger.info(f"📂 File खोल रहे हैं: {item['path']}")
        if os.name == 'nt':
            await asyncio.to_thread(os.startfile, item["path"])
        else:
            await asyncio.to_thread(
                subprocess.call,
                ['open' if sys.platform == 'darwin' else 'xdg-open', item["path"]]
            )

        # ⏳ wait a bit before focusing
        await asyncio.sleep(1.5)
        await focus_window(item["name"])
        return f"✅ File open हो गई: {item['name']}"
    except Exception as e:
        logger.error(f"❌ File open करने में error: {e}")
        return f"❌ File open करने में विफल रहा — {e}"


# 🎯 Handle a user command (search + open)
async def handle_command(command, index):
    item = await search_file(command, index)
    if item:
        return await open_file(item)
    else:
        logger.warning("❌ File नहीं मिली।")
        return "❌ File नहीं मिली।"


# 🧠 LangChain tool for your agent
@tool
async def Play_file(name: str) -> str:
    """
    Searches for and opens a file by name from the D:/ drive.

    Use this when user says:
      - "D drive से my resume खोलो"
      - "Open D:/project report"
      - "MP4 file play करो"
    """

    folders_to_index = ["D:/"]
    if not os.path.exists("D:/"):
        # fallback for systems without D drive
        folders_to_index = [os.path.expanduser("~")]

    index = await index_files(folders_to_index)
    command = name.strip()
    return await handle_command(command, index)
