import pygame as pg
import random, math

TITLE = "Flappy Bird GD"
VERSION = "2.0.0"

def clamp(x, a, b):
    return a if x < a else b if x > b else x

class Bird:
    def __init__(self, x, y):
        self.x, self.y = float(x), float(y)
        self.vy = 0.0
        self.gravity = 1150.0
        self.flap_v = -320.0
        self.r = 12
        self.angle = 0
        self.anim_t = 0.0

    def flap(self):
        self.vy = self.flap_v

    def aabb(self):
        s = self.r
        return pg.Rect(int(self.x-s), int(self.y-s), int(2*s), int(2*s))
    
    def update(self, dt):
        self.vy += self.gravity * dt
        self.vy = clamp(self.vy, -800, 640)
        self.y += self.vy * dt
        self.angle = clamp(self.vy * 0.10, -30, 70)
        self.anim_t += dt

    def draw(self, surf):
        s = self.r
        body = pg.Surface((s*3, s*3), pg.SRCALPHA)
        cx = cy = int(1.5*s)
        pg.draw.circle(body, (255, 220, 60), (cx, cy), s+2)
        pg.draw.circle(body, (255, 180, 50), (cx+2, cy+2), s-1)
        wy = cy + int(math.sin(self.anim_t*16)*s*0.25)
        pg.draw.ellipse(body, (245, 200, 40), (cx-int(s*0.9), wy-int(s*0.35), int(s*1.4), int(s*0.7)))
        pg.draw.circle(body, (255,255,255), (cx+int(s*0.3), cy-int(s*0.35)), int(s*0.45))
        pg.draw.circle(body, (0,0,0), (cx+int(s*0.45), cy-int(s*0.35)), int(s*0.18))
        pg.draw.polygon(body, (255,140,40), [
            (cx+int(s*0.8), cy-int(s*0.1)),
            (cx+int(s*1.6), cy-int(s*0.35)),
            (cx+int(s*1.6), cy+int(s*0.15))
        ])
        img = pg.transform.rotate(body, -self.angle)
        surf.blit(img, (self.x - img.get_width()/2, self.y - img.get_height()/2))

class PipePair:
    def __init__(self, x, gap_y, gap_h, w=70, kind="static"):
        self.x = float(x)
        self.w = int(w)
        self.gap_y = float(gap_y)
        self.gap_h = float(gap_h)
        self.kind = kind  # "static", "spike", "double", "block"
        self.t = random.random()*10
        self.scored = False

    def update(self, speed, dt):
        self.x -= speed*dt

    def aabbs(self, screen_h):
        top = pg.Rect(int(self.x), 0, self.w, int(max(0, self.gap_y - self.gap_h/2)))
        bot = pg.Rect(int(self.x), int(self.gap_y + self.gap_h/2), self.w, screen_h)
        return top, bot
    
    def offscreen(self):
        return self.x + self.w < -4
    
    def draw(self, surf, h):
        green, rim = (80,200,80), (60,170,60)
        top, bot = self.aabbs(h)
        pg.draw.rect(surf, green, top)
        pg.draw.rect(surf, green, bot)
        pg.draw.rect(surf, rim, (top.x-5, top.bottom-14, top.w+10, 14))
        pg.draw.rect(surf, rim, (bot.x-5, bot.y, bot.w+10, 14))
        
        # Geometry dash obstacles inside gap
        if self.kind == "block":
            bx = int(self.x + self.w/2 - 16)
            by = int(self.gap_y - 12)
            pg.draw.rect(surf, (70,190,70), (bx, by, 32, 24), border_radius=4)
        elif self.kind == "spike":
            for i in range(3):
                points = [(int(self.x + i*20), int(self.gap_y + self.gap_h/2)),
                          (int(self.x + i*20+10), int(self.gap_y + self.gap_h/2 - 20)),
                          (int(self.x + i*20+20), int(self.gap_y + self.gap_h/2))]
                pg.draw.polygon(surf, (200,30,30), points)
        elif self.kind == "double":
            # two smaller gaps
            top2 = pg.Rect(int(self.x), 0, self.w, int(self.gap_y - self.gap_h*0.75))
            bot2 = pg.Rect(int(self.x), int(self.gap_y + self.gap_h*0.25), self.w, h)
            pg.draw.rect(surf, green, top2)
            pg.draw.rect(surf, green, bot2)
            pg.draw.rect(surf, rim, (top2.x-5, top2.bottom-14, top2.w+10, 14))
            pg.draw.rect(surf, rim, (bot2.x-5, bot2.y, bot2.w+10, 14))

class CloudLayer:
    def __init__(self):
        self.clouds = []

    def update(self, dt, w, h, speed):
        if random.random() < 0.02:
            y = random.randint(20, h//2)
            s = random.randint(30, 80)
            vx = speed*random.uniform(0.15, 0.38)
            self.clouds.append([w+60, y, s, vx])
        for c in self.clouds:
            c[0] -= c[3]*dt
        self.clouds = [c for c in self.clouds if c[0] > -120]

    def draw(self, surf):
        for x,y,s,_ in self.clouds:
            for i in range(3):
                pg.draw.circle(surf, (255,255,255), (int(x+i*s*0.45), int(y + (i-1)*s*0.18)), int(s*0.5))

class Game:
    MODES = ("Classic", "Bottom-Arrow Only")
    def __init__(self):
        pg.init()
        pg.display.set_caption(TITLE)
        self.w, self.h = 480, 720
        self.screen = pg.display.set_mode((self.w, self.h), pg.RESIZABLE)
        self.clock = pg.time.Clock()
        self.font = pg.font.SysFont("verdana", 26)
        self.big = pg.font.SysFont("verdana", 48, bold=True)
        self.state = "menu"
        self.mode = 0
        self.reset()
        self.clouds = CloudLayer()

    def reset(self):
        self.bird = Bird(self.w*0.32, self.h*0.42)
        self.pipes = []
        self.spawn_t = 0.0
        self.base_speed = 180.0
        self.speed = self.base_speed
        self.gap = 200
        self.score = 0
        self.best = 0
        self.ground_h = 80
        self.last_gap_y = self.h*0.5
        self.bg_shift = 0.0
        self.running = True

    def make_pipe(self):
        h = self.h
        target = random.randint(int(h*0.25), int(h*0.7))
        gy = self.last_gap_y*0.55 + target*0.45
        self.last_gap_y = gy
        gh = clamp(self.gap - self.score*0.6, 120, 240)
        kind = random.choices(["static","spike","double","block"], weights=[50,20,15,15], k=1)[0]
        self.pipes.append(PipePair(self.w+40, gy, gh, w=70, kind=kind))

    def handle_input(self):
        for e in pg.event.get():
            if e.type == pg.QUIT:
                self.running = False
            elif e.type == pg.VIDEORESIZE:
                self.w, self.h = e.w, e.h
                self.screen = pg.display.set_mode((self.w, self.h), pg.RESIZABLE)
            elif e.type == pg.KEYDOWN:
                if e.key == pg.K_ESCAPE:
                    if self.state == "playing": self.state = "menu"
                    else: self.running = False
                if self.state == "menu":
                    if e.key in (pg.K_SPACE, pg.K_UP, pg.K_DOWN):
                        self.reset(); self.state = "playing"
                    elif e.key == pg.K_LEFT:
                        self.mode = (self.mode - 1) % len(Game.MODES)
                    elif e.key == pg.K_RIGHT:
                        self.mode = (self.mode + 1) % len(Game.MODES)
                elif self.state == "playing":
                    if self.mode == 0:
                        if e.key in (pg.K_SPACE, pg.K_UP):
                            self.bird.flap()
                    else:
                        if e.key == pg.K_DOWN:
                            self.bird.flap()
            elif e.type == pg.MOUSEBUTTONDOWN:
                if self.state == "menu":
                    self.reset(); self.state = "playing"
                elif self.state == "playing" and self.mode == 0:
                    self.bird.flap()

    def collide(self):
        r = self.bird.aabb()
        ground_y = self.h - self.ground_h
        if r.bottom >= ground_y: return True
        for p in self.pipes:
            top, bot = p.aabbs(self.h)
            if r.colliderect(top) or r.colliderect(bot):
                return True
            if p.kind == "block":
                bx = int(p.x + p.w/2 - 16)
                by = int(p.gap_y - 12)
                if r.colliderect(pg.Rect(bx, by, 32, 24)):
                    return True
            elif p.kind == "spike":
                for i in range(3):
                    spike_rect = pg.Rect(int(p.x+i*20), int(p.gap_y + p.gap_h/2 - 20), 20, 20)
                    if r.colliderect(spike_rect):
                        return True
        return False

    def update(self, dt):
        if self.state != "playing": return
        self.spawn_t += dt
        self.speed = clamp(self.base_speed + self.score*6.0, self.base_speed, 420)
        if self.spawn_t >= 1.5:
            self.spawn_t = 0
            self.make_pipe()
        for p in self.pipes: p.update(self.speed, dt)
        self.pipes = [p for p in self.pipes if not p.offscreen()]
        for p in self.pipes:
            if not p.scored and p.x + p.w/2 < self.bird.x:
                p.scored = True
                self.score += 1
                self.best = max(self.best, self.score)
                if self.score >= 25:
                    self.state = "win"
        self.bird.update(dt)
        if self.collide():
            self.state = "menu"
        self.clouds.update(dt, self.w, self.h, self.speed)
        self.bg_shift = (self.bg_shift - self.speed*dt) % 48

    def draw_bg(self, surf):
        w,h = self.w, self.h
        surf.fill((135, 206, 235))
        pg.draw.circle(surf, (255, 245, 200), (int(w*0.85), int(h*0.15)), 30)
        self.clouds.draw(surf)

    def draw_ground(self, surf):
        g = self.ground_h
        w,h = self.w, self.h
        pg.draw.rect(surf, (90,200,90), (0, h-g, w, g))
        for i in range(-2, w//48+4):
            x = int(i*48 + self.bg_shift)
            pg.draw.rect(surf, (70,170,70), (x, h-g+20, 24, 20))

    def draw(self):
        surf = self.screen
        self.draw_bg(surf)
        for p in self.pipes: p.draw(surf, self.h)
        self.bird.draw(surf)
        self.draw_ground(surf)
        if self.state == "menu":
            t = self.big.render("FLAPPY GD", True, (255,255,255))
            surf.blit(t, (self.w/2 - t.get_width()/2, self.h/4))
            m = self.font.render("Press SPACE/UP to Start", True, (255,255,255))
            surf.blit(m, (self.w/2 - m.get_width()/2, self.h/2))
        elif self.state == "win":
            t = self.big.render("YOU WON!", True, (0,0,0))
            surf.blit(t, (self.w/2 - t.get_width()/2, self.h/3))
            s = self.font.render("Score: 25", True, (0,0,0))
            surf.blit(s, (self.w/2 - s.get_width()/2, self.h/2))

        score_text = self.font.render(f"Score: {self.score}", True, (255,255,255))
        surf.blit(score_text, (10,10))
        pg.display.flip()

    def run(self):
        while self.running:
            dt = self.clock.tick(60)/1000
            self.handle_input()
            self.update(dt)
            self.draw()
        pg.quit()

if __name__ == "__main__":
    Game().run()
