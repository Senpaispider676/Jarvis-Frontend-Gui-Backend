import os
import requests
import base64
import time
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    raise ValueError("❌ No Gemini/Google API key found in .env")

def generate_image_with_gemini(prompt: str):
    """
    Generate an image using Gemini's official image generation endpoint.
    """
    try:
        folder = "images_generated"
        os.makedirs(folder, exist_ok=True)
        safe_name = "_".join(prompt.split())[:40]
        timestamp = int(time.time())
        save_path = os.path.join(folder, f"{safe_name}_{timestamp}.png")

        print(f"🎨 Generating image for prompt: {prompt}")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/imagegeneration:generate?key=AIzaSyAYiKrOQ0iZOcMYaPxoKupaA9uFp1Sf8FQ"

        payload = {
            "model": "imagegeneration",
            "prompt": prompt,
            "aspectRatio": "1:1"  # or "16:9", "9:16"
        }

        response = requests.post(url, json=payload)

        if response.status_code != 200:
            print("❌ API Error:", response.text)
            return None

        data = response.json()

        # Gemini imagegeneration model returns base64 image
        image_data = data["data"][0]["b64_json"]
        image_bytes = base64.b64decode(image_data)

        with open(save_path, "wb") as f:
            f.write(image_bytes)

        print(f"✅ Image saved at: {save_path}")
        return save_path

    except Exception as e:
        print(f"❌ Error generating image: {e}")
        return None


# Test
if __name__ == "__main__":
    generate_image_with_gemini("Iron Man in his lab working on a new suit")
