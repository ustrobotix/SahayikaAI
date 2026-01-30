🤖 Sahayika AI – Visual Voice Assistant
Sahayika AI is a futuristic desktop voice assistant built with Python, Pygame, Speech Recognition, Edge TTS, and Groq LLM.
It features a modern animated UI, voice interaction, AI chat responses, and fluid wave & avatar animations.
✨ Features
🎙️ Real-time voice recognition
🧠 AI-powered responses using Groq (Llama 3.3)
🔊 Natural voice output using Microsoft Edge TTS
🎨 Modern futuristic Pygame UI
Glassmorphism chat card
Animated avatar breathing effect
Fluid sound wave visualization
Floating particle effects
🖱️ Click to interrupt speech
❌ Close button to exit assistant
🇮🇳 Hinglish conversational personality
🖥️ Demo UI Preview
Fullscreen futuristic AI assistant with avatar, particles, and glowing waves.
📦 Requirements
Python Version
Python 3.9 – 3.11 recommended
Required Libraries
Copy code
Bash
pip install pygame speechrecognition pyaudio edge-tts groq numpy
System Dependencies
You must install:
mpg123 (for audio playback)
Ubuntu / Linux:
Copy code
Bash
sudo apt install mpg123
Windows: Download from https://www.mpg123.de and add to PATH.
⚙️ Setup
1️⃣ Clone the Repository
Copy code
Bash
git clone https://github.com/yourusername/sahayika-ai.git
cd sahayika-ai
2️⃣ Add Assets (Optional but Recommended)
Place these files in the project folder:
Copy code

bg.jpg      # Background image
avatar.png  # AI avatar image
3️⃣ Set Your Groq API Key
⚠️ IMPORTANT: Never expose your API key in public repos
Replace this line:
Copy code
Python
API_KEY = "YOUR_GROQ_API_KEY"
4️⃣ Run Sahayika
Copy code
Bash
python sahayika.py
🎤 Voice Commands
Command
Action
Anything
AI responds
exit
Close Sahayika
🧠 AI Personality
Sahayika is configured to:
Speak in Romanized Hinglish
Be casual and short
Act like a friendly assistant
You can modify personality in:
Copy code
Python
chat_history = [
    {"role": "system", "content": "You are Sahayika..."}
]
🖱️ Controls
Action
Result
Click anywhere
Interrupt speech
Click ❌ button
Exit program
⚡ Performance Tips
Use RTX GPU or fast CPU for smooth UI
Reduce particles for low-end PCs
Run in Python 3.10 for best PyAudio stability
🚨 Security Warning
❌ Do NOT hardcode API keys in public repositories.
Use .env files or environment variables instead.
🛠️ Future Improvements
Wake word detection ("Hey Sahayika")
Chat history UI
Face animation lip-sync
GPU wave shader effects
Mobile / Web version
Local LLM (Ollama) support
👨‍💻 Author
Tousif Raza
Robotics & AI Engineer | Founder of UstrobotiX
📍 India
📜 License
MIT License – Free to use, modify, and distribute.
