import pygame, random, time, json, os
from datetime import datetime

# ─── SETUP BASE ──────────────────────────────
pygame.init()
WIDTH, HEIGHT = 1200,700
screen = pygame.display.set_mode((WIDTH,HEIGHT))
pygame.display.set_caption("Mind Space App")
clock = pygame.time.Clock()

# ─── CREAZIONE CARTELLA DRAWINGS ───────────
if not os.path.exists("drawings"):
    os.mkdir("drawings")

# ─── FONT ───────────────────────────────────
def load_font(size):
    try:
        return pygame.font.Font(None, size)
    except:
        return pygame.font.SysFont("arialrounded", size)
title_font = load_font(48)
font = load_font(28)

# ─── STATI ──────────────────────────────────
STATE_MENU = "menu"
STATE_WRITE = "write"
STATE_DRAW = "draw"
STATE_CALENDAR = "calendar"
STATE_MINIGAME = "minigame"
state = STATE_MENU

# ─── VARIABILI ─────────────────────────────
word, text = "", ""
active_box = None
cursor_timer = 0
current_thought = ""
theme_bg = "cielo"
last_save_time = time.time()
undo_history = []

# ─── SALVATAGGIO DIARIO ────────────────────
DATA_FILE = "data.json"
THOUGHTS = ["Non devi essere perfetto 🌟","Anche poco è abbastanza ✨",
            "Puoi andare piano 🌱","Non sei in ritardo ⏳","Scrivere libera la testa 💭"]

def save_day(word,text):
    today = datetime.now().strftime("%Y-%m-%d")
    if not word: word=""
    if not text: text=""
    try:
        with open(DATA_FILE,"r") as f: data=json.load(f)
    except:
        data={}
    data[today] = {"word":word,"text":text}
    with open(DATA_FILE,"w") as f: json.dump(data,f, indent=4)

def random_thought(): return random.choice(THOUGHTS)

# ─── PARTICELLE ────────────────────────────
class Particle:
    def __init__(self,width,height,fast=False):
        self.width=width; self.height=height
        self.x=random.randint(0,width); self.y=random.randint(0,height)
        self.size=random.randint(1,3)
        self.color=(255,255,255)
        self.fast=fast
        self.reset_speed()
    def reset_speed(self):
        self.vx=random.uniform(1,4) if self.fast else random.uniform(0.5,1.5)
        self.vy=random.uniform(1,4) if self.fast else random.uniform(0.5,1.5)
    def update(self):
        self.x+=self.vx; self.y+=self.vy
        if self.x>self.width or self.y>self.height: self.reset()
    def reset(self):
        self.x=random.randint(0,self.width)
        self.y=random.randint(0,self.height)
        self.reset_speed()
    def draw(self,surf):
        pygame.draw.circle(surf,self.color,(int(self.x),int(self.y)),self.size)

particles=[Particle(WIDTH,HEIGHT) for _ in range(60)]

# ─── PULSANTI ──────────────────────────────
class Button:
    def __init__(self,rect,text,font,color=(200,200,255)):
        self.rect=pygame.Rect(rect)
        self.text=text
        self.font=font
        self.color=color
    def draw(self,surf):
        pygame.draw.rect(surf,self.color,self.rect,border_radius=12)
        if self.text:
            txt=self.font.render(self.text.upper(),True,(0,0,0))
            text_rect=txt.get_rect(center=self.rect.center)
            surf.blit(txt,text_rect)
    def is_clicked(self,pos): return self.rect.collidepoint(pos)

# ─── MENU ──────────────────────────────────
menu_buttons = [
    Button((WIDTH//2-130, 250, 260, 60), "✏️ Diario", font, (80, 200, 255)),
    Button((WIDTH//2-130, 350, 260, 60), "🖍 Disegna", font, (255, 150, 150)),
    Button((WIDTH//2-130, 450, 260, 60), "📅 Calendario", font, (150, 255, 150)),
    Button((WIDTH//2-130, 550, 260, 60), "🎮 Mini-Game", font, (255, 200, 100))
]

# ─── PULSANTI UNIVERSALI ───────────────────
home_button = Button((20, 20, 120, 50), "🏠 Home", font, (200, 200, 255))
theme_button = Button((20, 90, 120, 50), "🌈 Tema", font, (200, 150, 255))

# ─── PULSANTI DIARIO ───────────────────────
save_button = Button((WIDTH-180, HEIGHT-80, 150, 50), "💾 Salva", font, (200, 255, 255))
thought_button = Button((WIDTH-360, HEIGHT-80, 150, 50), "💡 Pensiero", font, (255, 255, 150))
undo_button = Button((WIDTH-540, HEIGHT-80, 150, 50), "↩️ Undo", font, (200, 180, 255))

# ─── PULSANTI DISEGNO ──────────────────────
clear_button = Button((WIDTH-720, HEIGHT-80, 150, 50), "🧽 Gomma", font, (255, 100, 100))
save_drawing_button = Button((WIDTH-900, HEIGHT-80, 180, 50), "💾 Salva Disegno", font, (150, 255, 255))
load_drawing_button = Button((WIDTH-1100, HEIGHT-80, 180, 50), "📂 Carica Disegno", font, (255, 255, 150))

# ─── COLORI PENNELLO ORDINATI A DESTRA ─────
colors = [(0,0,0),(255,0,0),(0,255,0),(0,0,255),(255,255,0)]
color_buttons = []
start_x = WIDTH - 80  # a destra
start_y = 150          # un po’ sotto il top
for i,col in enumerate(colors):
    btn = Button((start_x, start_y + i*60, 50, 50), "", font, col)
    color_buttons.append((btn, col))


# ─── DISEGNO AVANZATO ──────────────────────
class DrawCanvas:
    def __init__(self,w,h):
        self.surface=pygame.Surface((w,h))
        self.surface.fill((255,255,255))
        self.drawing=False; self.last_pos=None
        self.color=(0,0,0)
        self.brush_size=3
        self.mode="draw"
    def handle_event(self,event):
        if event.type==pygame.MOUSEBUTTONDOWN:
            self.drawing=True; self.last_pos=event.pos
        elif event.type==pygame.MOUSEBUTTONUP: self.drawing=False; self.last_pos=None
        elif event.type==pygame.MOUSEMOTION and self.drawing:
            if self.last_pos:
                color=self.color if self.mode=="draw" else (255,255,255)
                pygame.draw.line(self.surface,color,self.last_pos,event.pos,self.brush_size)
                self.last_pos=event.pos
    def draw(self,surf): surf.blit(self.surface,(0,0))
    def clear(self): self.surface.fill((255,255,255))
    def save(self): 
        filename=f"drawings/disegno_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        pygame.image.save(self.surface, filename)
    def load_last(self):
        files=sorted(os.listdir("drawings"),reverse=True)
        if files:
            img=pygame.image.load(os.path.join("drawings",files[0]))
            self.surface.blit(img,(0,0))
    def set_draw_mode(self): self.mode="draw"
    def set_erase_mode(self): self.mode="erase"
    def set_color(self,new_color): self.color=new_color; self.set_draw_mode()

canvas=DrawCanvas(WIDTH,HEIGHT)

# ─── CALENDARIO ─────────────────────────────
def draw_calendar(surf,font,home_button,w,h):
    surf.fill((200,200,255))
    home_button.draw(surf)
    y=50
    try:
        with open(DATA_FILE,"r") as f: data=json.load(f)
    except: data={}
    for day in sorted(data.keys(),reverse=True):
        entry=f"{day}: {data[day]['word']}"
        surf.blit(font.render(entry,True,(0,0,0)),(50,y))
        y+=30

# ─── MINI-GAME ─────────────────────────────
class ParticleClickGame:
    def __init__(self,num=30):
        self.particles=[Particle(WIDTH,HEIGHT,fast=True) for _ in range(num)]
        self.false_particles=[Particle(WIDTH,HEIGHT,fast=True) for _ in range(5)]
        self.score=0; self.timer=30; self.start_time=time.time()
    def reset(self): self.__init__()
    def handle_event(self,event):
        if event.type==pygame.MOUSEBUTTONDOWN:
            for p in self.particles:
                if abs(p.x-event.pos[0])<10 and abs(p.y-event.pos[1])<10:
                    self.score+=1; p.reset()
            for fp in self.false_particles:
                if abs(fp.x-event.pos[0])<10 and abs(fp.y-event.pos[1])<10:
                    self.score=max(0,self.score-2); fp.reset()
    def draw(self,surf):
        surf.fill((30,30,60))
        for p in self.particles: p.update(); p.draw(surf)
        for fp in self.false_particles: fp.update(); pygame.draw.circle(surf,(255,50,50),(int(fp.x),int(fp.y)),5)
        elapsed=int(time.time()-self.start_time); remaining=max(0,self.timer-elapsed)
        font_small=pygame.font.SysFont("arial",32)
        surf.blit(font_small.render(f"Score: {self.score}",True,(255,255,255)),(WIDTH-150,20))
        surf.blit(font_small.render(f"Time: {remaining}",True,(255,255,255)),(WIDTH-150,60))
        if remaining<=0: surf.blit(font_small.render("Game Over!",True,(255,0,0)),(WIDTH//2-80, HEIGHT//2-50))

minigame=ParticleClickGame()

# ─── SFONDO ────────────────────────────────
def draw_cielo(surf):
    surf.fill((10,10,40))
    for _ in range(30):
        x=random.randint(0,WIDTH); y=random.randint(0,HEIGHT//2)
        r=random.randint(1,3)
        pygame.draw.circle(surf,(255,255,255),(x,y),r)

def draw_prato(surf):
    surf.fill((135,206,235))
    pygame.draw.rect(surf,(34,139,34),(0,HEIGHT//2,WIDTH,HEIGHT//2))
    pygame.draw.circle(surf,(255,255,0),(WIDTH-100,100),50)

# ─── CICLO PRINCIPALE ──────────────────────
running=True
while running:
    clock.tick(60); cursor_timer+=1
    mx,my=pygame.mouse.get_pos()

    if state==STATE_WRITE and time.time()-last_save_time>30: save_day(word,text); last_save_time=time.time()

    for event in pygame.event.get():
        if event.type==pygame.QUIT: running=False
        if event.type==pygame.MOUSEBUTTONDOWN:
            if state==STATE_MENU:
                for i,btn in enumerate(menu_buttons):
                    if btn.is_clicked(event.pos):
                        state=[STATE_WRITE,STATE_DRAW,STATE_CALENDAR,STATE_MINIGAME][i]
                        active_box="word" if i==0 else None
                        if state==STATE_MINIGAME: minigame.reset(); minigame.start_time=time.time()
            else:
                if home_button.is_clicked(event.pos): state=STATE_MENU; active_box=None
                if theme_button.is_clicked(event.pos): theme_bg="prato" if theme_bg=="cielo" else "cielo"
                if state==STATE_WRITE:
                    if undo_button.is_clicked(event.pos) and undo_history:
                        word,text=undo_history.pop()
                    if save_button.is_clicked(event.pos): save_day(word,text)
                    if thought_button.is_clicked(event.pos): current_thought=random_thought()
                    if 240<=mx<=500 and 80<=my<=120: active_box="word"
                    elif 20<=mx<=520 and 130<=my<=630: active_box="text"
                    else: active_box=None
                if state==STATE_DRAW:
                    canvas.handle_event(event)
                    if clear_button.is_clicked(event.pos): canvas.set_erase_mode()
                    if save_drawing_button.is_clicked(event.pos): canvas.save()
                    if load_drawing_button.is_clicked(event.pos): canvas.load_last()
                    for btn, col in color_buttons:
                        if btn.is_clicked(event.pos): canvas.set_color(col)
        if state==STATE_DRAW: canvas.handle_event(event)
        if event.type==pygame.KEYDOWN and state==STATE_WRITE:
            undo_history.append((word,text))
            if active_box=="word":
                if event.key==pygame.K_BACKSPACE: word=word[:-1]
                elif event.key==pygame.K_RETURN: pass
                else: word+=event.unicode
            elif active_box=="text":
                if event.key==pygame.K_BACKSPACE: text=text[:-1]
                elif event.key==pygame.K_RETURN: text+='\n'
                else: text+=event.unicode
            particles.append(Particle(WIDTH,HEIGHT,fast=True))
        if state==STATE_MINIGAME: minigame.handle_event(event)

    # Render sfondo
    draw_cielo(screen) if theme_bg=="cielo" else draw_prato(screen)

    # Particelle decorative
    for p in particles: p.update(); p.draw(screen)

    # Render schermate
    if state==STATE_MENU:
        screen.blit(title_font.render("💌 MIND SPACE",True,(40,40,50)),(WIDTH//2-160,150))
        for btn in menu_buttons: btn.draw(screen)
    elif state==STATE_WRITE:
        home_button.draw(screen); save_button.draw(screen)
        thought_button.draw(screen); theme_button.draw(screen)
        undo_button.draw(screen)
        pygame.draw.rect(screen,(255,255,255),(240,80,260,40),border_radius=15)
        pygame.draw.rect(screen,(255,255,255),(20,130,500,500),border_radius=20)
        if active_box=="word" and (cursor_timer//30)%2==0:
            pygame.draw.line(screen,(40,40,50),(240+5+font.size(word)[0],85),(240+5+font.size(word)[0],115),2)
        if active_box=="text" and (cursor_timer//30)%2==0:
            lines=text.split("\n"); last_line=lines[-1] if lines else ""
            cursor_x=20+10+font.size(last_line)[0]; cursor_y=130+10+26*(len(lines)-1)
            pygame.draw.line(screen,(40,40,50),(cursor_x,cursor_y),(cursor_x,cursor_y+24),2)
        screen.blit(font.render(word,True,(40,40,50)),(245,85))
        y=140
        for line in text.split("\n"):
            screen.blit(font.render(line,True,(40,40,50)),(30,y)); y+=26
        if current_thought:
            pygame.draw.rect(screen,(255,255,255),(550,20,620,60),border_radius=20)
            screen.blit(font.render(current_thought,True,(40,40,50)),(560,35))
    elif state==STATE_DRAW:
        canvas.draw(screen)
        home_button.draw(screen); theme_button.draw(screen)
        clear_button.draw(screen); save_drawing_button.draw(screen); load_drawing_button.draw(screen)
        for btn, col in color_buttons: btn.draw(screen)
    elif state==STATE_CALENDAR:
        draw_calendar(screen,font,home_button,WIDTH,HEIGHT)
    elif state==STATE_MINIGAME:
        minigame.draw(screen); home_button.draw(screen)

    pygame.display.flip()
pygame.quit()
