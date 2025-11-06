from flask import Flask, jsonify
import subprocess
import sys
import os

app = Flask(__name__)

@app.route('/')
def home():
    return jsonify({"status": "Jarvis Backend Running ✅"})

@app.route('/start')
def start_jarvis():
    try:
        subprocess.Popen([sys.executable, os.path.join(os.getcwd(), "agent.py")])
        return jsonify({"status": "Jarvis started successfully!"})
    except Exception as e:
        return jsonify({"error": str(e)})

if __name__ == '__main__':
    app.run(debug=True)
