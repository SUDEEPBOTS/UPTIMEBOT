from flask import Flask, request, jsonify
from pymongo import MongoClient
from apscheduler.schedulers.background import BackgroundScheduler
import requests
import os
import logging
import time

app = Flask(__name__)

# --- CONFIG ---
# Environment Variable se URL uthayega
MONGO_URL = os.getenv("MONGO_URL")  
if not MONGO_URL:
    print("❌ MONGO_URL missing!")

try:
    client = MongoClient(MONGO_URL)
    db = client["DeployerBot"]  # Same DB use kar rahe hain
    col = db["uptime_monitors"] # Alag collection
    print("✅ Connected to MongoDB")
except Exception as e:
    print(f"❌ DB Error: {e}")

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger()

# --- PING ENGINE (Har 3 minute mein chalega) ---
def ping_job():
    logger.info("🔄 Starting Ping Job...")
    if not MONGO_URL: return

    monitors = list(col.find({}, {"_id": 0, "url": 1}))
    
    for doc in monitors:
        url = doc.get("url")
        if url:
            try:
                # User-Agent lagana zaroori hai taaki bot block na ho
                headers = {'User-Agent': 'UptimeBot/1.0'}
                response = requests.head(url, headers=headers, timeout=10)
                logger.info(f"✅ Pinged: {url} | Status: {response.status_code}")
            except Exception as e:
                logger.error(f"❌ Failed: {url} | Error: {e}")

# Scheduler Start
scheduler = BackgroundScheduler()
scheduler.add_job(ping_job, 'interval', minutes=3)
scheduler.start()

# --- ROUTES ---

@app.route('/')
def home():
    count = col.count_documents({})
    return f"""
    <div style="font-family: sans-serif; text-align: center; padding-top: 50px;">
        <h1>🟢 Uptime Service is RUNNING</h1>
        <p>Currently Monitoring: <b>{count}</b> bots.</p>
        <p>Keep this URL alive using UptimeRobot!</p>
    </div>
    """

@app.route('/add', methods=['POST'])
def add_url():
    try:
        data = request.json
        url = data.get("url")
        
        if not url:
            return jsonify({"status": "error", "message": "URL missing"}), 400

        # Duplicate Check
        if col.find_one({"url": url}):
            return jsonify({"status": "success", "message": "Already in list!"})

        col.insert_one({"url": url})
        
        # Ek test ping maar do
        try: requests.head(url, timeout=5)
        except: pass
        
        return jsonify({"status": "success", "message": "Added to Monitor ✅"})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
  
