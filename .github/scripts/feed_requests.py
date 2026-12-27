import json, os, urllib.request
from google.cloud import firestore
from google.oauth2 import service_account

info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
db = firestore.Client(project=info["project_id"],
                      credentials=service_account.Credentials.from_service_account_info(info))
url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage"
fields = ["first", "last", "email", "subject", "feed", "website", "details"]

for doc in db.collection("feed_requests").limit(20).stream():
    d = doc.to_dict()
    text = "New feed request\n" + "\n".join(f"{k.title()}: {d.get(k, '')}" for k in fields)
    body = json.dumps({"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text,
                       "disable_web_page_preview": True}).encode()
    urllib.request.urlopen(urllib.request.Request(url, body, {"Content-Type": "application/json"}), timeout=15)
    doc.reference.delete()
