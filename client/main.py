import pygame
import sys
import math
import socket
import threading
import random

pygame.init()

# ---------------- PLAYER ID ----------------
player_id = random.randint(1000, 9999)

# ---------------- SOCKET ----------------
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(('127.0.0.1', 5555))

# ---------------- GAME DATA ----------------
other_players = {}
other_bullets = []
health = 100
game_over = False

# ---------------- RECEIVE ----------------
def receive_data():
    global other_players, other_bullets
    buffer = ""

    while True:
        try:
            data = client.recv(1024).decode()
            buffer += data

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.strip():
                    continue

                parts = line.split(",")

                if parts[0] == "P":
                    _, pid, x, y, ang, hp = parts
                    pid = int(pid)

                    if pid != player_id:
                        other_players[pid] = (int(x), int(y), int(ang), int(hp))

                elif parts[0] == "B":
                    _, pid, x, y, dx, dy = parts
                    other_bullets.append([float(x), float(y), float(dx), float(dy)])

        except:
            break

threading.Thread(target=receive_data, daemon=True).start()

# ---------------- WINDOW ----------------
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Battle Arena Final")

clock = pygame.time.Clock()

# ---------------- PLAYER ----------------
player_size = 40
player_x = WIDTH // 2
player_y = HEIGHT // 2
speed = 4
angle = 0

bullets = []

# ---------------- FUNCTIONS ----------------
def draw_player(x, y, angle, color):
    pygame.draw.rect(screen, color, (x, y, player_size, player_size))

    rad = math.radians(angle)
    cx = x + player_size // 2
    cy = y + player_size // 2

    end_x = cx + math.cos(rad) * 30
    end_y = cy + math.sin(rad) * 30

    pygame.draw.line(screen, (255, 255, 0), (cx, cy), (end_x, end_y), 4)

def is_colliding(new_x, new_y):
    for pid in other_players:
        ox, oy, _, _ = other_players[pid]

        if (new_x < ox + player_size and
            new_x + player_size > ox and
            new_y < oy + player_size and
            new_y + player_size > oy):
            return True
    return False

# ---------------- GAME LOOP ----------------
while True:
    screen.fill((30, 30, 30))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and not game_over:
                rad = math.radians(angle)

                cx = player_x + player_size // 2
                cy = player_y + player_size // 2

                dx = math.cos(rad)
                dy = math.sin(rad)

                bx = cx + dx * 20
                by = cy + dy * 20

                bullets.append([bx, by, dx, dy])

                msg = f"B,{player_id},{bx},{by},{dx},{dy}\n"
                client.send(msg.encode())

            if event.key == pygame.K_r and game_over:
                health = 100
                player_x = WIDTH // 2
                player_y = HEIGHT // 2
                bullets.clear()
                other_bullets.clear()
                game_over = False

    keys = pygame.key.get_pressed()

    if not game_over:
        # ROTATE
        if keys[pygame.K_a]:
            angle -= 4
        if keys[pygame.K_d]:
            angle += 4

        # MOVE
        rad = math.radians(angle)
        dx = math.cos(rad)
        dy = math.sin(rad)

        if keys[pygame.K_w]:
            new_x = player_x + dx * speed
            new_y = player_y + dy * speed

            if not is_colliding(new_x, new_y):
                if 0 <= new_x <= WIDTH - player_size:
                    player_x = new_x
                if 0 <= new_y <= HEIGHT - player_size:
                    player_y = new_y

        if keys[pygame.K_s]:
            new_x = player_x - dx * speed
            new_y = player_y - dy * speed

            if not is_colliding(new_x, new_y):
                if 0 <= new_x <= WIDTH - player_size:
                    player_x = new_x
                if 0 <= new_y <= HEIGHT - player_size:
                    player_y = new_y

        # SEND PLAYER STATE
        msg = f"P,{player_id},{int(player_x)},{int(player_y)},{int(angle)},{health}\n"
        client.send(msg.encode())

    # MOVE BULLETS
    for b in bullets[:]:
        b[0] += b[2] * 7
        b[1] += b[3] * 7

        if b[0] < 0 or b[0] > WIDTH or b[1] < 0 or b[1] > HEIGHT:
            bullets.remove(b)

    for b in other_bullets[:]:
        b[0] += b[2] * 7
        b[1] += b[3] * 7

        if (player_x < b[0] < player_x + player_size and
            player_y < b[1] < player_y + player_size):
            health -= 5
            other_bullets.remove(b)

            if health <= 0:
                game_over = True

            continue

        if b[0] < 0 or b[0] > WIDTH or b[1] < 0 or b[1] > HEIGHT:
            other_bullets.remove(b)

    # DRAW SELF
    draw_player(player_x, player_y, angle, (0, 255, 0))

    # DRAW OTHERS + HEALTH
    for pid in other_players:
        x, y, ang, hp = other_players[pid]
        draw_player(x, y, ang, (0, 0, 255))

        pygame.draw.rect(screen, (255, 0, 0), (x, y - 10, 40, 5))
        pygame.draw.rect(screen, (0, 255, 0), (x, y - 10, hp * 0.4, 5))

    # DRAW BULLETS
    for b in bullets:
        pygame.draw.circle(screen, (255, 0, 0), (int(b[0]), int(b[1])), 5)

    for b in other_bullets:
        pygame.draw.circle(screen, (255, 255, 0), (int(b[0]), int(b[1])), 5)

    # HEALTH BAR (SELF)
    pygame.draw.rect(screen, (255, 0, 0), (20, 20, 200, 20))
    pygame.draw.rect(screen, (0, 255, 0), (20, 20, health * 2, 20))

    # GAME OVER SCREEN
    if game_over:
        font = pygame.font.SysFont(None, 60)
        text = font.render("GAME OVER", True, (255, 0, 0))
        screen.blit(text, (WIDTH//2 - 150, HEIGHT//2 - 50))

        font2 = pygame.font.SysFont(None, 40)
        text2 = font2.render("Press R to Restart", True, (255, 255, 255))
        screen.blit(text2, (WIDTH//2 - 140, HEIGHT//2 + 20))

    pygame.display.update()
    clock.tick(60)