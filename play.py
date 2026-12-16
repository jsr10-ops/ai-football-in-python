"""Watch a match in a window: python3 play.py [--team hand-written]"""
import json
import random
import sys

import pygame
import football

W, H = 1000, 700
COLOURS = [(245, 201, 60), (96, 200, 240)]


def draw(screen, players, ball, score):
    screen.fill((18, 20, 22))
    ox, oy = 50, 50
    sc = (W - 100) / football.PITCH_W
    pygame.draw.rect(screen, (26, 92, 58), (ox, oy, football.PITCH_W * sc, football.PITCH_H * sc))
    white = (240, 240, 240)
    pygame.draw.rect(screen, white, (ox, oy, football.PITCH_W * sc, football.PITCH_H * sc), 3)
    pygame.draw.line(screen, white, (ox + football.PITCH_W * sc / 2, oy),
                     (ox + football.PITCH_W * sc / 2, oy + football.PITCH_H * sc), 3)
    pygame.draw.circle(screen, white, (int(ox + football.PITCH_W * sc / 2),
                                       int(oy + football.PITCH_H * sc / 2)), int(70 * sc), 3)

    def P(x, y):
        return (ox + (x + football.PITCH_W / 2) * sc, oy + (y + football.PITCH_H / 2) * sc)

    for (px, py, team) in players:
        pygame.draw.circle(screen, COLOURS[team], P(px, py), int(13 * sc))
    pygame.draw.circle(screen, (255, 255, 255), P(ball[0], ball[1]), int(7 * sc))
    f = pygame.font.Font(None, 48)
    screen.blit(f.render("%d - %d" % score, True, white), (W / 2 - 30, 8))


def main():
    which = "trained"
    if "--team" in sys.argv:
        which = sys.argv[sys.argv.index("--team") + 1]
    trained = None
    if which != "hand-written":
        trained = json.load(open("teams.json"))["A"]["team"]

    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Byte Bites - 3v3")
    clock = pygame.time.Clock()

    snap = []
    st = football.play_match(trained, None, 90, snapshot=snap, rng=random.Random(5010))
    print("full time", st["goals"], "possession", st["poss"], "kicks", st["kicks"])

    running = True
    i = 0
    while running and i < len(snap):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
        f = snap[i]
        draw(screen, f[1], (f[2], f[3]), (f[4], f[5]))
        pygame.display.flip()
        clock.tick(60)
        i += 1
    pygame.quit()


if __name__ == "__main__":
    main()
