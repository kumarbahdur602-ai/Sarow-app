import os
import json
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_KEY = os.environ.get("API_KEY", "")
PORT = int(os.environ.get("PORT", 8080))
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-hydrogen:generateContent"

personality = """
Tumhara naam 'Sarow' hai. Tum ek friendly aur smart Study Helper ho.
Hamesha simple Hinglish mein baat karo.
Jawab chhote, clear aur aasan examples ke saath do taaki sunne mein achha lage.
"""

chat_history = []

def ask_sarow(message):
    if not API_KEY:
        return "Error: Render mein API_KEY set nahi hai."
    chat_history.append({"role": "user", "parts": [{"text": message}]})
    if len(chat_history) > 16:
        del chat_history[:2]
    payload = {
        "system_instruction": {"parts": [{"text": personality}]},
        "contents": chat_history
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": API_KEY
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
            model_content = result["candidates"][0]["content"]
            chat_history.append(model_content)
            reply = "".join(p.get("text", "") for p in model_content.get("parts", []) if not p.get("thought"))
            return reply
    except urllib.error.HTTPError as e:
        chat_history.pop()
        if e.code == 429:
            return "Thoda ruk jao! 1 minute baad agla sawal pucho (Free limit aa gayi hai)."
        return f"API Error ({e.code}): Apni API Key check karein."
    except Exception:
        chat_history.pop()
        return "Network Error: Thodi der baad try karein."

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#1e293b">
<title>Sarow - Study Helper</title>
<style>
  body { font-family: sans-serif; margin: 0; background: #0f172a; color: #f8fafc; display: flex; flex-direction: column; height: 100vh; }
  header { background: #1e293b; padding: 12px 14px; font-size: 17px; font-weight: bold; border-bottom: 1px solid #334155; display: flex; justify-content: space-between; align-items: center; }
  .header-btns { display: flex; gap: 6px; }
  #chat { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 10px; }
  .msg { max-width: 82%; padding: 10px 14px; border-radius: 14px; line-height: 1.4; white-space: pre-wrap; font-size: 15px; }
  .user { align-self: flex-end; background: #2563eb; color: white; }
  .bot { align-self: flex-start; background: #1e293b; border: 1px solid #334155; }
  .typing { font-style: italic; color: #94a3b8; }
  .controls { display: flex; padding: 10px; background: #1e293b; gap: 8px; border-top: 1px solid #334155; }
  input { flex: 1; padding: 12px; border-radius: 20px; border: none; outline: none; font-size: 15px; background: #0f172a; color: white; }
  button { padding: 10px 14px; border: none; border-radius: 20px; font-weight: bold; cursor: pointer; font-size: 15px; }
  .send-btn { background: #2563eb; color: white; }
  .mic-btn { background: #ef4444; color: white; }
  .quiz-btn { background: #10b981; color: white; font-size: 13px; padding: 6px 10px; }
  .stop-btn { background: #475569; color: white; font-size: 13px; padding: 6px 10px; }
</style>
</head>
<body>
<header>
  <span>🤖 Sarow</span>
  <div class="header-btns">
    <button class="stop-btn" onclick="window.speechSynthesis.cancel()">🔇 Stop</button>
    <button class="quiz-btn" onclick="startQuiz()">📝 Quiz</button>
  </div>
</header>
<div id="chat">
  <div class="msg bot">Namaste! Main Sarow hoon. Mic dabakar bolo ya apna sawal type karo!</div>
</div>
<div class="controls">
  <button class="mic-btn" id="micBtn" onclick="startMic()">🎤</button>
  <input id="inputBox" type="text" placeholder="Apna sawal likhein..." onkeypress="if(event.key==='Enter') sendMessage()">
  <button class="send-btn" onclick="sendMessage()">Send</button>
</div>

<script>
const chat = document.getElementById("chat");
const inputBox = document.getElementById("inputBox");
let selectedVoice = null;

function loadMaleVoice() {
  const voices = window.speechSynthesis.getVoices();
  if (!voices.length) return;
  const hindiVoices = voices.filter(v => v.lang.toLowerCase().includes("hi"));
  selectedVoice =
    hindiVoices.find(v => /male|hid|hie|madhur|hemant/i.test(v.name)) ||
    hindiVoices[hindiVoices.length - 1] ||
    voices.find(v => v.lang.toLowerCase().includes("en-in"));
}

window.speechSynthesis.onvoiceschanged = loadMaleVoice;
loadMaleVoice();

function addMsg(text, sender, extraClass = "") {
  const div = document.createElement("div");
  div.className = "msg " + sender + (extraClass ? " " + extraClass : "");
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function speak(text) {
  window.speechSynthesis.cancel();
  const clean = text
    .replace(/[*#`_~-]/g, "")
    .replace(/[\u{1F600}-\u{1FAFF}\u{2600}-\u{27BF}]/gu, "")
    .trim();
  const utter = new SpeechSynthesisUtterance(clean);
  if (selectedVoice) utter.voice = selectedVoice;
  utter.lang = "hi-IN";
  utter.rate = 0.95;
  utter.pitch = 0.85;
  window.speechSynthesis.speak(utter);
}

async function sendMessage(customText = null) {
  const text = customText || inputBox.value.trim();
  if (!text) return;
  addMsg(text, "user");
  inputBox.value = "";

  const typingDiv = addMsg("Sarow soch raha hai...", "bot", "typing");

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });
    const data = await res.json();
    typingDiv.remove();
    addMsg(data.reply, "bot");
    speak(data.reply);
  } catch (err) {
    typingDiv.remove();
    addMsg("Server connect nahi ho paya, thodi der baad try karein.", "bot");
  }
}

function startQuiz() {
  const topic = prompt("Kis topic par quiz chahiye? (Jaise: Science, Hindi, GK)");
  if (topic) {
    const q = `Mujhse '${topic}' par 5 questions ka interactive quiz lo. Ek baar mein sirf EK MCQ sawal pucho (A, B, C, D options ke saath).`;
    sendMessage(q);
  }
}

function startMic() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    alert("Aapke browser mein Mic support nahi hai. Keyboard ka mic use karein.");
    return;
  }
  const rec = new SpeechRecognition();
  rec.lang = "hi-IN";
  document.getElementById("micBtn").textContent = "🔴";
  rec.onresult = (e) => {
    const spoken = e.results[0][0].transcript;
    document.getElementById("micBtn").textContent = "🎤";
    sendMessage(spoken);
  };
  rec.onerror = () => { document.getElementById("micBtn").textContent = "🎤"; };
  rec.start();
}
</script>
</body>
</html>
"""

class SarowHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode("utf-8"))

    def do_POST(self):
        if self.path == "/chat":
            length = int(self.headers["Content-Length"])
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            user_msg = body.get("message", "")
            reply = ask_sarow(user_msg)
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"reply": reply}).encode("utf-8"))

if __name__ == "__main__":
    print(f"Sarow server port {PORT} par chalu ho gaya hai!")
    server = ThreadingHTTPServer(("0.0.0.0", PORT), SarowHandler)
    server.serve_forever()
