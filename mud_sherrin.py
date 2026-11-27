"""Mud & Sherrin: a fictional, arcade Australian-rules-football game.

Install pygame (python -m pip install -r requirements.txt), then run:
    python mud_sherrin.py
"""
import math
import random
import sys
import pygame

pygame.init()
pygame.display.set_caption("Mud & Sherrin")
W, H = 1200, 760
SCREEN = pygame.display.set_mode((W, H))
CLOCK = pygame.time.Clock()
FONT = pygame.font.SysFont("arial", 22, bold=True)
SMALL = pygame.font.SysFont("arial", 16)
BIG = pygame.font.SysFont("arial", 52, bold=True)
WHITE = (245, 246, 235)
INK = (20, 35, 29)
FIELD = (49, 118, 72)

# Playable oval; goalposts sit just beyond the end lines.
LEFT, RIGHT, TOP, BOTTOM = 72, W - 72, 112, H - 92
CENTER = ((LEFT + RIGHT) // 2, (TOP + BOTTOM) // 2)


def clamp(value, low, high):
    return max(low, min(high, value))


def unit(x, y):
    length = math.hypot(x, y)
    return (x / length, y / length) if length > 0 else (1.0, 0.0)


def text(surface, value, font, color, pos, center=False):
    image = font.render(str(value), True, color)
    rect = image.get_rect()
    if center:
        rect.center = pos
    else:
        rect.topleft = pos
    surface.blit(image, rect)


class Player:
    def __init__(self, team, number, x, y):
        self.team, self.number = team, number
        self.x, self.y = float(x), float(y)
        self.stamina = 100.0
        self.cooldown = random.random() * 0.4


class Ball:
    def __init__(self):
        self.x, self.y = CENTER
        self.z = 0.0
        self.vx = self.vy = self.vz = 0.0
        self.carrier = None
        self.flight = False


class Game:
    def __init__(self):
        self.state = "title"
        self.reset_match()

    def reset_match(self):
        self.scores = [0, 0]
        self.quarter = 1
        self.clock_left = 75.0
        self.players = [[], []]
        self.ball = Ball()
        self.selected = None
        self.charge = 0.0
        self.kicking = False
        self.message = "First bounce!"
        self.message_time = 2.0
        self.paused_from = "playing"
        self.formations = ["Balanced", "Attack", "Defend"]
        self.formation_index = 0
        self.weather = random.choice(["Clear", "Breezy", "Showers"])
        angle = random.uniform(-0.7, 0.7)
        strength = {"Clear": 0, "Breezy": 55, "Showers": 85}[self.weather]
        self.wind = (math.cos(angle) * strength, math.sin(angle) * strength)
        for team in (0, 1):
            for i in range(6):
                x, y = self.formation_spot(team, i)
                self.players[team].append(Player(team, i, x, y))
        self.selected = self.players[0][2]
        self.ball.x, self.ball.y = CENTER
        self.state = "playing"

    def direction(self, team):
        right = (self.quarter in (1, 3))
        if team == 1:
            right = not right
        return 1 if right else -1

    def formation_spot(self, team, i):
        sign = self.direction(team)
        shape = self.formations[self.formation_index] if team == 0 else "Balanced"
        spread = 0 if shape == "Balanced" else (75 if shape == "Attack" else -70)
        # Six-a-side arcade setup: defenders, midfielders, forwards.
        roles = [(-190, -105), (-190, 105), (-60, 0), (25, -105), (25, 105), (190, 0)]
        dx, dy = roles[i]
        x = CENTER[0] + sign * (dx + spread * (1 if dx > 0 else -0.3))
        y = CENTER[1] + dy
        return clamp(x, LEFT + 35, RIGHT - 35), clamp(y, TOP + 30, BOTTOM - 30)

    def say(self, value):
        self.message, self.message_time = value, 1.5

    def nearest(self, team, x, y, exclude=None):
        options = [p for p in self.players[team] if p is not exclude]
        return min(options, key=lambda p: (p.x - x) ** 2 + (p.y - y) ** 2) if options else None

    def restart(self, scorer=None):
        self.ball = Ball()
        self.ball.x, self.ball.y = CENTER
        self.selected = self.nearest(0, *CENTER)
        if scorer is not None:
            self.say(("Your side" if scorer == 0 else "Opponents") + " score!")

    def release_ball(self, player, target_x, target_y, strength, handball=False):
        dx, dy = unit(target_x - player.x, target_y - player.y)
        self.ball.carrier = None
        self.ball.flight = True
        self.ball.x, self.ball.y, self.ball.z = player.x, player.y, 13
        power = strength * (0.62 if handball else 1.0)
        self.ball.vx = dx * power + self.wind[0] * (0.25 if not handball else 0.05)
        self.ball.vy = dy * power + self.wind[1] * (0.25 if not handball else 0.05)
        self.ball.vz = 150 if handball else 240 + power * 0.16

    def score_goal(self, team, points):
        self.scores[team] += points
        self.restart(team)
        self.say(("Your side" if team == 0 else "Opponents") + (" goal! +6" if points == 6 else " behind. +1"))

    def user_action(self, keys, dt, events):
        if not self.selected:
            return
        p = self.selected
        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
        moving = bool(dx or dy)
        speed = 230 * (0.60 if p.stamina < 15 else 1.0)
        if moving:
            dx, dy = unit(dx, dy)
            p.x += dx * speed * dt
            p.y += dy * speed * dt
            p.stamina = max(0, p.stamina - 12 * dt)
        else:
            p.stamina = min(100, p.stamina + 8 * dt)
        p.x = clamp(p.x, LEFT + 16, RIGHT - 16)
        p.y = clamp(p.y, TOP + 16, BOTTOM - 16)

        mouse = pygame.mouse.get_pos()
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    self.selected = self.nearest(0, self.ball.x, self.ball.y, self.selected)
                elif event.key == pygame.K_f:
                    self.formation_index = (self.formation_index + 1) % len(self.formations)
                    self.say("Formation: " + self.formations[self.formation_index])
                elif event.key == pygame.K_SPACE and self.ball.carrier is p:
                    self.kicking, self.charge = True, 0.0
                elif event.key == pygame.K_e and self.ball.carrier is p:
                    mate = self.nearest(0, mouse[0], mouse[1], p)
                    if mate:
                        self.release_ball(p, mate.x, mate.y, 470, True)
                        self.say("Handball away!")
                elif event.key == pygame.K_q:
                    carrier = self.ball.carrier
                    if carrier and carrier.team == 1 and math.hypot(carrier.x - p.x, carrier.y - p.y) < 52:
                        if random.random() < 0.72:
                            self.ball.carrier = p
                            self.ball.flight = False
                            self.say("Tackle! Possession won")
                        else:
                            self.say("Tackle attempt missed")
            elif event.type == pygame.KEYUP and event.key == pygame.K_SPACE and self.kicking:
                if self.ball.carrier is p:
                    self.release_ball(p, mouse[0], mouse[1], 470 + self.charge * 410)
                    self.say("Kick!")
                self.kicking = False

        if self.kicking and self.ball.carrier is p:
            self.charge = min(1.0, self.charge + dt * 0.8)

    def ai_update(self, dt):
        b = self.ball
        for team in (0, 1):
            carrier = b.carrier
            for p in self.players[team]:
                p.cooldown = max(0, p.cooldown - dt)
                if team == 0 and p is self.selected:
                    continue
                if carrier is p:
                    p.stamina = max(0, p.stamina - 4 * dt)
                    p.x += self.direction(team) * 55 * dt
                    p.x = clamp(p.x, LEFT + 20, RIGHT - 20)
                    p.cooldown += dt
                    if p.cooldown > 1.2:
                        # AI looks goalward, with a little lateral variation.
                        target_x = RIGHT + 80 if self.direction(team) > 0 else LEFT - 80
                        target_y = CENTER[1] + random.uniform(-70, 70)
                        self.release_ball(p, target_x, target_y, random.uniform(470, 680))
                        p.cooldown = 0
                    continue
                if carrier is None:
                    # Closest player chases; others return toward their team shape.
                    chaser = self.nearest(team, b.x, b.y)
                    if p is chaser:
                        tx, ty = b.x, b.y
                    else:
                        tx, ty = self.formation_spot(team, p.number)
                elif carrier.team != team:
                    chaser = self.nearest(team, carrier.x, carrier.y)
                    if p is chaser:
                        tx, ty = carrier.x, carrier.y
                    else:
                        tx, ty = self.formation_spot(team, p.number)
                else:
                    tx, ty = self.formation_spot(team, p.number)
                vx, vy = tx - p.x, ty - p.y
                distance = math.hypot(vx, vy)
                if distance > 7:
                    ux, uy = unit(vx, vy)
                    stride = min(distance, 155 * dt)
                    p.x += ux * stride
                    p.y += uy * stride
                    p.stamina = max(0, p.stamina - 6 * dt)
                else:
                    p.stamina = min(100, p.stamina + 5 * dt)
                p.x = clamp(p.x, LEFT + 17, RIGHT - 17)
                p.y = clamp(p.y, TOP + 17, BOTTOM - 17)
                if team == 1 and carrier and carrier.team == 0 and distance < 36 and p.cooldown <= 0:
                    if random.random() < 0.035:
                        b.carrier = p
                        p.cooldown = 1.0
                        self.say("The opposition tackles!")

    def ball_update(self, dt):
        b = self.ball
        if b.carrier:
            b.x, b.y = b.carrier.x, b.carrier.y
            b.z = 12
            return
        if b.flight:
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.z += b.vz * dt
            b.vz -= 560 * dt
            b.vx *= max(0, 1 - dt * 0.17)
            b.vy *= max(0, 1 - dt * 0.17)
            if b.z <= 0:
                b.z = 0
                b.vz = abs(b.vz) * 0.28
                b.vx *= 0.72
                b.vy *= 0.72
                if abs(b.vz) < 42:
                    b.vz = 0
                    b.flight = False
        else:
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.vx *= max(0, 1 - dt * 2.5)
            b.vy *= max(0, 1 - dt * 2.5)

        # A kick crossing the end line scores, with the central posts worth six.
        if b.x >= RIGHT + 8:
            if abs(b.y - CENTER[1]) <= 43:
                self.score_goal(0, 6)
            elif abs(b.y - CENTER[1]) <= 94:
                self.score_goal(0, 1)
            else:
                self.restart()
            return
        if b.x <= LEFT - 8:
            if abs(b.y - CENTER[1]) <= 43:
                self.score_goal(1, 6)
            elif abs(b.y - CENTER[1]) <= 94:
                self.score_goal(1, 1)
            else:
                self.restart()
            return
        if b.y < TOP + 4 or b.y > BOTTOM - 4:
            b.y = clamp(b.y, TOP + 4, BOTTOM - 4)
            b.vy *= -0.65

        # Catch a low enough ball; the closest player gets first chance.
        if b.z < 46:
            candidates = [(math.hypot(p.x - b.x, p.y - b.y), p) for side in self.players for p in side]
            distance, player = min(candidates, key=lambda item: item[0])
            if distance < (25 if b.z < 18 else 20):
                b.carrier, b.flight = player, False
                b.vx = b.vy = b.vz = 0
                if player.team == 0:
                    self.say("Mark taken!")

    def update(self, dt):
        if self.state != "playing":
            return
        self.clock_left -= dt
        if self.clock_left <= 0:
            if self.quarter >= 4:
                self.state = "finished"
                return
            self.quarter += 1
            self.clock_left = 75.0
            self.restart()
            self.say("Quarter " + str(self.quarter) + " — change ends!")
        self.message_time = max(0, self.message_time - dt)
        keys = pygame.key.get_pressed()
        events = pygame.event.get()
        # Events are consumed here and passed to input handling.
        self.user_action(keys, dt, events)
        self.ai_update(dt)
        self.ball_update(dt)
        return events

    def draw_field(self):
        SCREEN.fill((20, 32, 29))
        pygame.draw.ellipse(SCREEN, FIELD, (LEFT, TOP, RIGHT - LEFT, BOTTOM - TOP))
        pygame.draw.ellipse(SCREEN, (104, 161, 99), (LEFT + 16, TOP + 16, RIGHT - LEFT - 32, BOTTOM - TOP - 32), 2)
        pygame.draw.line(SCREEN, (215, 224, 184), CENTER, (LEFT + 16, CENTER[1]), 2)
        pygame.draw.line(SCREEN, (215, 224, 184), CENTER, (RIGHT - 16, CENTER[1]), 2)
        pygame.draw.ellipse(SCREEN, (215, 224, 184), (CENTER[0] - 75, CENTER[1] - 75, 150, 150), 2)
        # Goal squares and posts, entirely original minimal field markings.
        for x, sign in ((LEFT, -1), (RIGHT, 1)):
            goal_x = x + sign * 36
            pygame.draw.line(SCREEN, (227, 231, 207), (goal_x, CENTER[1] - 105), (goal_x, CENTER[1] + 105), 3)
            for dy in (-82, -30, 30, 82):
                px = x + sign * (44 if abs(dy) == 82 else 35)
                pygame.draw.circle(SCREEN, (245, 244, 224), (int(px), int(CENTER[1] + dy)), 6)

    def draw(self):
        self.draw_field()
        # Players: blue-green home side, warm orange opponents.
        colors = [(48, 177, 210), (226, 116, 62)]
        for side in self.players:
            for p in side:
                pos = (int(p.x), int(p.y))
                pygame.draw.circle(SCREEN, (25, 40, 35), (pos[0] + 2, pos[1] + 4), 15)
                pygame.draw.circle(SCREEN, colors[p.team], pos, 14)
                pygame.draw.circle(SCREEN, WHITE, pos, 14, 2)
                if p is self.selected:
                    pygame.draw.circle(SCREEN, (255, 231, 92), pos, 20, 3)
                if p.stamina < 35:
                    pygame.draw.rect(SCREEN, (25, 40, 35), (pos[0] - 14, pos[1] - 23, 28, 4))
                    pygame.draw.rect(SCREEN, (246, 203, 70), (pos[0] - 14, pos[1] - 23, int(28 * p.stamina / 100), 4))
        b = self.ball
        if not b.carrier:
            shadow = (int(b.x), int(b.y))
            pygame.draw.ellipse(SCREEN, (32, 65, 40), (shadow[0] - 8, shadow[1] - 3, 16, 7))
            ballpos = (int(b.x), int(b.y - b.z))
            pygame.draw.ellipse(SCREEN, (135, 62, 33), (ballpos[0] - 9, ballpos[1] - 5, 18, 10))
            pygame.draw.ellipse(SCREEN, (249, 218, 179), (ballpos[0] - 3, ballpos[1] - 1, 6, 2))
        if self.kicking and self.selected and self.ball.carrier is self.selected:
            pygame.draw.rect(SCREEN, (20, 35, 29), (W // 2 - 100, H - 35, 200, 12), border_radius=5)
            pygame.draw.rect(SCREEN, (255, 209, 77), (W // 2 - 98, H - 33, int(196 * self.charge), 8), border_radius=4)

        # Score strip.
        pygame.draw.rect(SCREEN, (19, 34, 30), (0, 0, W, 82))
        text(SCREEN, "MUD", FONT, colors[0], (W // 2 - 205, 15), True)
        text(SCREEN, f"{self.scores[0] // 6}.{self.scores[0] % 6}  {self.scores[0]}", BIG, WHITE, (W // 2 - 95, 10), True)
        text(SCREEN, "—", FONT, WHITE, (W // 2, 24), True)
        text(SCREEN, f"{self.scores[1] // 6}.{self.scores[1] % 6}  {self.scores[1]}", BIG, WHITE, (W // 2 + 95, 10), True)
        text(SCREEN, "SHERRIN", FONT, colors[1], (W // 2 + 205, 15), True)
        text(SCREEN, f"Q{self.quarter}  {int(self.clock_left // 60):02d}:{int(self.clock_left % 60):02d}", SMALL, WHITE, (W - 130, 55))
        text(SCREEN, f"{self.weather}  •  wind {int(math.hypot(*self.wind))}", SMALL, WHITE, (20, 55))
        text(SCREEN, f"Formation: {self.formations[self.formation_index]}  |  Stamina {int(self.selected.stamina) if self.selected else 0}%", SMALL, WHITE, (20, H - 31))
        if self.message_time > 0:
            text(SCREEN, self.message, FONT, (255, 238, 164), (W // 2, 98), True)

        if self.state in ("title", "paused", "finished"):
            shade = pygame.Surface((W, H), pygame.SRCALPHA)
            shade.fill((5, 14, 12, 190))
            SCREEN.blit(shade, (0, 0))
            if self.state == "title":
                text(SCREEN, "MUD & SHERRIN", BIG, WHITE, (W // 2, 205), True)
                text(SCREEN, "A fictional, fast-paced footy arcade game", FONT, (179, 218, 183), (W // 2, 270), True)
                text(SCREEN, "WASD move  •  Hold/release SPACE to kick  •  E handball", FONT, WHITE, (W // 2, 350), True)
                text(SCREEN, "Q tackle  •  TAB switch player  •  F formation  •  ESC pause", FONT, WHITE, (W // 2, 386), True)
                text(SCREEN, "Click or press ENTER to start", FONT, (255, 224, 111), (W // 2, 475), True)
            elif self.state == "paused":
                text(SCREEN, "PAUSED", BIG, WHITE, (W // 2, 300), True)
                text(SCREEN, "Press ESC to continue", FONT, (255, 224, 111), (W // 2, 370), True)
            else:
                winner = "Draw" if self.scores[0] == self.scores[1] else ("Mud wins!" if self.scores[0] > self.scores[1] else "Sherrin wins!")
                text(SCREEN, "FINAL SIREN", BIG, WHITE, (W // 2, 265), True)
                text(SCREEN, winner, FONT, (255, 224, 111), (W // 2, 335), True)
                text(SCREEN, f"Mud {self.scores[0]}  —  {self.scores[1]} Sherrin", FONT, WHITE, (W // 2, 380), True)
                text(SCREEN, "Press ENTER to play again  •  ESC to quit", FONT, WHITE, (W // 2, 450), True)
        pygame.display.flip()


def main():
    game = Game()
    running = True
    while running:
        dt = min(CLOCK.tick(60) / 1000.0, 0.04)
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if game.state == "playing":
                        game.state = "paused"
                    elif game.state == "paused":
                        game.state = "playing"
                    else:
                        running = False
                elif event.key == pygame.K_RETURN:
                    if game.state in ("title", "finished"):
                        game.reset_match()
            elif event.type == pygame.MOUSEBUTTONDOWN and game.state == "title":
                game.reset_match()

        if game.state == "playing":
            # Keep the main event list for input handlers; update() pulls its own only
            # when called, so process this frame's events explicitly.
            game.user_action(pygame.key.get_pressed(), dt, events)
            game.ai_update(dt)
            game.ball_update(dt)
            game.clock_left -= dt
            game.message_time = max(0, game.message_time - dt)
            if game.clock_left <= 0:
                if game.quarter >= 4:
                    game.state = "finished"
                else:
                    game.quarter += 1
                    game.clock_left = 75.0
                    game.restart()
                    game.say(f"Quarter {game.quarter} — change ends!")
        game.draw()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
