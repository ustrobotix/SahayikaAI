import pygame
import speech_recognition as sr
import os
import asyncio
import edge_tts
from groq import Groq
import pyaudio
import struct
import math
import subprocess
import time
import threading
import numpy as np
import random

# --- CONFIGURATION ---
API_KEY = "TOUSIF'SAPISECRETVERYTOPSECRET" 
client = Groq(api_key=API_KEY)
MODEL_NAME = "llama-3.3-70b-versatile"
INTERRUPT_THRESHOLD = 3000

# --- TAILWIND-STYLE PALETTE ---
COLOR_BG_DARK = (15, 23, 42)      # Slate-900
COLOR_ACCENT = (236, 72, 153)     # Pink-500
COLOR_ACCENT_DIM = (190, 24, 93)  # Pink-700
COLOR_TEXT_MAIN = (248, 250, 252) # Slate-50
COLOR_TEXT_SUB = (148, 163, 184)  # Slate-400
COLOR_GLASS = (30, 41, 59, 200)   # Semi-transparent Slate-800
WHITE = (255, 255, 255)           # Added back for Close Button

# --- SHARED STATE ---
state = {
    "status": "IDLE",       
    "volume": 0,            
    "text": "Sahayika is ready...",
    "interrupt": False,     
    "running": True
}

chat_history = [
    {"role": "system", "content": "You are Sahayika. Reply in Romanized Hinglish. Be casual. Keep answers short."}
]

# --- AUDIO HELPERS ---
def get_valid_stream(p):
    for rate in [44100, 48000, 16000, 32000, 8000]:
        try:
            stream = p.open(format=pyaudio.paInt16, channels=1, rate=rate, input=True, frames_per_buffer=1024)
            return stream, rate
        except: continue
    return None, None

def calculate_rms(audio_chunk):
    count = len(audio_chunk) // 2
    format = "<" + "h" * count
    shorts = struct.unpack(format, audio_chunk)
    sum_squares = sum(s ** 2 for s in shorts)
    return math.sqrt(sum_squares / count)

# --- UI HELPERS ---
def wrap_text(text, font, max_width):
    words = text.split(' ')
    lines = []
    current_line = []
    for word in words:
        current_line.append(word)
        test_line = ' '.join(current_line)
        w, h = font.size(test_line)
        if w > max_width:
            current_line.pop()
            lines.append(' '.join(current_line))
            current_line = [word]
    lines.append(' '.join(current_line))
    return lines[-4:] # Keep last 4 lines

def draw_rounded_rect(surface, color, rect, radius=10):
    """Draws a rectangle with rounded corners (Tailwind style)"""
    x, y, w, h = rect
    pygame.draw.circle(surface, color, (x + radius, y + radius), radius)
    pygame.draw.circle(surface, color, (x + w - radius, y + radius), radius)
    pygame.draw.circle(surface, color, (x + radius, y + h - radius), radius)
    pygame.draw.circle(surface, color, (x + w - radius, y + h - radius), radius)
    pygame.draw.rect(surface, color, (x + radius, y, w - 2 * radius, h))
    pygame.draw.rect(surface, color, (x, y + radius, w, h - 2 * radius))

# --- UI CLASS ---
class SahayikaUI:
    def __init__(self):
        pygame.init()
        if "DISPLAY" not in os.environ:
            os.environ["DISPLAY"] = ":0"
            
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        self.w, self.h = self.screen.get_size()
        pygame.display.set_caption("Sahayika AI")
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.font_main = pygame.font.SysFont("Arial", 20, bold=True)
        self.font_sub = pygame.font.SysFont("Arial", 16)
        
        # Assets
        try:
            self.bg = pygame.image.load("bg.jpg")
            self.bg = pygame.transform.scale(self.bg, (self.w, self.h))
            # Darken the background image for better text contrast
            dark = pygame.Surface((self.w, self.h)).convert_alpha()
            dark.fill((0, 0, 0, 100))
            self.bg.blit(dark, (0,0))
            
            self.avatar = pygame.image.load("avatar.png")
            av_h = int(self.h * 0.50) # Use 50% height
            av_w = int(av_h * (self.avatar.get_width() / self.avatar.get_height()))
            self.avatar = pygame.transform.scale(self.avatar, (av_w, av_h))
        except:
            self.bg = None
            self.avatar = None

        # Particles (x, y, speed, size, alpha)
        self.particles = []
        for _ in range(30):
            self.particles.append([
                random.randint(0, self.w), 
                random.randint(0, self.h), 
                random.uniform(0.5, 1.5), 
                random.randint(2, 4),
                random.randint(100, 255)
            ])
        
        self.wave_phase = 0.0

    def draw_particles(self):
        for p in self.particles:
            p[1] -= p[2] # Move up like floating lights
            p[0] += math.sin(time.time() + p[1]*0.05) * 0.5
            
            # Reset if off screen
            if p[1] < 0:
                p[1] = self.h
                p[0] = random.randint(0, self.w)
            
            # Draw with alpha (requires surface)
            s = pygame.Surface((p[3]*2, p[3]*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*COLOR_ACCENT, p[4]), (p[3], p[3]), p[3])
            self.screen.blit(s, (int(p[0]), int(p[1])))

    def draw_fluid_wave(self, volume):
        """Draws a filled, smooth fluid wave at the bottom"""
        # Determine wave height based on volume
        base_h = 20
        amp = max(5, volume * 1.5)
        
        points = [(0, self.h)] # Start bottom-left
        
        # Create sine wave points
        for x in range(0, self.w + 10, 10):
            # Overlap two sine waves for "fluid" look
            y1 = math.sin(x * 0.02 + self.wave_phase) * amp
            y2 = math.sin(x * 0.05 + self.wave_phase * 1.5) * (amp * 0.5)
            y = self.h - base_h - (y1 + y2)
            points.append((x, y))
            
        points.append((self.w, self.h)) # End bottom-right
        
        # Draw filled shape (Glassy Pink)
        s = pygame.Surface((self.w, 100), pygame.SRCALPHA)
        # Shift points for the temporary surface
        local_points = [(p[0], p[1] - (self.h - 100)) for p in points]
        pygame.draw.polygon(s, (*COLOR_ACCENT, 150), local_points)
        self.screen.blit(s, (0, self.h - 100))
        
        # Draw bright line on top
        if len(points) > 2:
            pygame.draw.lines(self.screen, COLOR_TEXT_MAIN, False, points[1:-1], 2)

        self.wave_phase += 0.15

    def draw_glass_card(self, text_lines):
        """Draws the text container"""
        if not text_lines: return
        
        # Calculate size
        card_h = len(text_lines) * 25 + 20
        card_y = self.h - card_h - 40 # Position above wave
        
        # Draw Shadow
        shadow_rect = (22, card_y + 2, self.w - 44, card_h)
        draw_rounded_rect(self.screen, (0,0,0), shadow_rect, 15)
        
        # Draw Glass Card
        card_surf = pygame.Surface((self.w - 40, card_h), pygame.SRCALPHA)
        draw_rounded_rect(card_surf, COLOR_GLASS, (0, 0, self.w - 40, card_h), 15)
        
        # Draw Border
        pygame.draw.rect(card_surf, (255,255,255, 30), (0,0, self.w-40, card_h), 2, border_radius=15)
        
        self.screen.blit(card_surf, (20, card_y))
        
        # Draw Text
        for i, line in enumerate(text_lines):
            text_surf = self.font_main.render(line, True, COLOR_TEXT_MAIN)
            # Center text
            text_x = 20 + (self.w - 40 - text_surf.get_width()) // 2
            self.screen.blit(text_surf, (text_x, card_y + 10 + (i * 25)))

    def render(self):
        # 1. Background Layer
        if self.bg:
            self.screen.blit(self.bg, (0, 0))
        else:
            self.screen.fill(COLOR_BG_DARK)
            
        # 2. Particles Layer
        self.draw_particles()

        # 3. Avatar Layer (Breathing)
        if self.avatar:
            breath = math.sin(time.time() * 3) * 0.02
            scale = 1.0 + breath
            
            # Pop effect when speaking
            if state["status"] == "SPEAKING":
                scale += (state["volume"] / 1200.0)
                
            w = int(self.avatar.get_width() * scale)
            h = int(self.avatar.get_height() * scale)
            av_scaled = pygame.transform.scale(self.avatar, (w, h))
            
            x = (self.w - w) // 2
            y = (self.h - h) // 2 - 40 # Shift up slightly
            self.screen.blit(av_scaled, (x, y))

        # 4. Status Indicator (Top Left Pill)
        status_color = COLOR_ACCENT if state["status"] == "LISTENING" else COLOR_TEXT_SUB
        s_text = self.font_sub.render(f"• {state['status']}", True, status_color)
        
        pill_w = s_text.get_width() + 20
        pill_surf = pygame.Surface((pill_w, 30), pygame.SRCALPHA)
        draw_rounded_rect(pill_surf, (0,0,0,180), (0,0,pill_w,30), 10)
        self.screen.blit(pill_surf, (10, 10))
        self.screen.blit(s_text, (20, 15))

        # 5. Bottom UI (Text & Wave)
        display_text = state['text']
        if state["status"] == "THINKING": 
            display_text = "Thinking..."
            # Spinny loader
            cx, cy = self.w // 2, self.h - 20
            rotation = time.time() * 10
            for i in range(3):
                angle = math.radians(rotation + i*120)
                px = cx + math.cos(angle) * 10
                py = cy + math.sin(angle) * 10
                pygame.draw.circle(self.screen, COLOR_ACCENT, (px, py), 3)
                
        wrapped = wrap_text(display_text, self.font_main, self.w - 60)
        
        if state["status"] in ["LISTENING", "SPEAKING"]:
            self.draw_fluid_wave(state["volume"])
            
        self.draw_glass_card(wrapped)

        # 6. Close Button (Top Right)
        close_rect = pygame.Rect(self.w - 40, 10, 30, 30)
        # Draw red circle
        pygame.draw.circle(self.screen, (239, 68, 68), (self.w - 25, 25), 15)
        # Draw 'X'
        pygame.draw.line(self.screen, WHITE, (self.w-32, 18), (self.w-18, 32), 2)
        pygame.draw.line(self.screen, WHITE, (self.w-32, 32), (self.w-18, 18), 2)

        pygame.display.flip()
        
        # Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                state["running"] = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if close_rect.collidepoint(pygame.mouse.get_pos()):
                    state["running"] = False
                else:
                    state["interrupt"] = True

# --- AI THREAD (Unchanged Logic) ---
async def generate_voice(text):
    communicate = edge_tts.Communicate(text, "hi-IN-SwaraNeural", rate="+10%")
    await communicate.save("response.mp3")

def speak_visual(text):
    state["status"] = "SPEAKING"
    state["text"] = text
    state["interrupt"] = False
    asyncio.run(generate_voice(text))
    player = subprocess.Popen(['mpg123', '-q', 'response.mp3'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    p = pyaudio.PyAudio()
    stream, rate = get_valid_stream(p)
    if stream:
        while player.poll() is None:
            if state["interrupt"]:
                player.terminate()
                break
            try:
                data = stream.read(1024, exception_on_overflow=False)
                vol = calculate_rms(data)
                state["volume"] = min(100, int(vol / 10)) 
                if vol > INTERRUPT_THRESHOLD:
                    player.terminate()
                    state["interrupt"] = True
                    break
            except: pass
        stream.stop_stream()
        stream.close()
        p.terminate()
    else: player.wait()

def listen_visual():
    state["status"] = "LISTENING"
    state["volume"] = 0
    r = sr.Recognizer()
    r.pause_threshold = 1.0
    r.dynamic_energy_threshold = True
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = r.listen(source, timeout=None, phrase_time_limit=15)
            state["status"] = "THINKING"
            return r.recognize_google(audio, language='en-IN')
        except: return None

def ai_thread_job():
    time.sleep(2)
    speak_visual("Namaste! Haa... boliye?")
    while state["running"]:
        user_input = listen_visual()
        if user_input:
            state["text"] = f"You: {user_input}"
            if "exit" in user_input.lower():
                speak_visual("Bye bye!")
                state["running"] = False
                break
            chat_history.append({"role": "user", "content": user_input})
            try:
                completion = client.chat.completions.create(messages=chat_history, model=MODEL_NAME, temperature=0.7, max_tokens=150)
                ans = completion.choices[0].message.content
                chat_history.append({"role": "assistant", "content": ans})
                speak_visual(ans)
            except: speak_visual("Error.")

if __name__ == "__main__":
    t = threading.Thread(target=ai_thread_job)
    t.daemon = True
    t.start()
    ui = SahayikaUI()
    while state["running"]:
        ui.render()
        ui.clock.tick(30)
    pygame.quit()
