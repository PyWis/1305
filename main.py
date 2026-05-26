"""Le Janare di Roma: 1305 - Prototipo dell'inizio del gioco.

Flusso: SCHERMATA TITOLO -> PROLOGO NARRATIVO -> SCENA GIOCABILE (platform 2D laterale).

Comandi nella scena giocabile:
    Frecce / A-D    muovi il monaco
    Spazio / W      salta
    J               lancia la Teurgia Sacra (consuma Mana Sacro)
    Esc             torna al menu

Gli sprite vengono caricati da assets/sprites/. Se un file manca, viene
generato un segnaposto colorato cosi' il gioco resta sempre eseguibile.
La lista degli sprite da generare e' in fondo al file e nel README.
"""

import math
import os
import sys

import pygame

# ---------------------------------------------------------------------------
# Costanti
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 960, 540
FPS = 60
TITLE = "Le Janare di Roma: 1305"

SPRITE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "sprites")

# Palette ispirata alla direzione artistica del GDD
COL_MARMO = (54, 52, 58)
COL_MARMO_SCURO = (34, 32, 38)
COL_FANGO = (74, 58, 44)
COL_ORO = (224, 184, 92)         # Teurgia Sacra
COL_VERDE_ACIDO = (120, 190, 70) # Stregoneria delle Janare
COL_NEBBIA = (20, 24, 26)
COL_TESTO = (216, 210, 198)
COL_TESTO_DEBOLE = (140, 134, 122)

# Fisica platform
GRAVITY = 0.8
JUMP_VELOCITY = -15
MOVE_SPEED = 5

# Stati di gioco
STATE_MENU = "menu"
STATE_PROLOGUE = "prologue"
STATE_PLAY = "play"


# ---------------------------------------------------------------------------
# Caricamento sprite con segnaposto di fallback
# ---------------------------------------------------------------------------
def make_placeholder(size, color, label=""):
    """Crea una Surface segnaposto quando lo sprite non esiste su disco."""
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((*color, 255))
    pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), 2)
    if label:
        font = pygame.font.SysFont("consolas", 12)
        txt = font.render(label, True, (255, 255, 255))
        surf.blit(txt, txt.get_rect(center=(size[0] // 2, size[1] // 2)))
    return surf


def load_sprite(name, size, color, label=""):
    """Carica assets/sprites/<name>; se manca usa un segnaposto."""
    path = os.path.join(SPRITE_DIR, name)
    if os.path.isfile(path):
        try:
            img = pygame.image.load(path).convert_alpha()
            return pygame.transform.smoothscale(img, size)
        except pygame.error:
            pass
    return make_placeholder(size, color, label)


# ---------------------------------------------------------------------------
# Entita' di gioco
# ---------------------------------------------------------------------------
class Player:
    def __init__(self, sprites, x, y):
        self.sprites = sprites
        self.rect = pygame.Rect(x, y, 40, 64)
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1  # 1 destra, -1 sinistra
        self.mana = 100.0
        self.mana_max = 100.0
        self.walk_timer = 0.0

    def handle_input(self, keys):
        self.vx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vx = -MOVE_SPEED
            self.facing = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = MOVE_SPEED
            self.facing = 1

    def jump(self):
        if self.on_ground:
            self.vy = JUMP_VELOCITY
            self.on_ground = False

    def update(self, platforms):
        # Movimento orizzontale + collisione
        self.rect.x += int(self.vx)
        for p in platforms:
            if self.rect.colliderect(p):
                if self.vx > 0:
                    self.rect.right = p.left
                elif self.vx < 0:
                    self.rect.left = p.right

        # Gravita' + movimento verticale + collisione
        self.vy = min(self.vy + GRAVITY, 18)
        self.rect.y += int(self.vy)
        self.on_ground = False
        for p in platforms:
            if self.rect.colliderect(p):
                if self.vy > 0:
                    self.rect.bottom = p.top
                    self.on_ground = True
                elif self.vy < 0:
                    self.rect.top = p.bottom
                self.vy = 0

        if self.vx != 0 and self.on_ground:
            self.walk_timer += 0.2
        else:
            self.walk_timer = 0

        # Lenta rigenerazione del Mana Sacro (con la "preghiera")
        self.mana = min(self.mana_max, self.mana + 0.15)

    def current_sprite(self):
        if not self.on_ground:
            img = self.sprites["jump"]
        elif self.vx != 0:
            img = self.sprites["walk"][int(self.walk_timer) % 2]
        else:
            img = self.sprites["idle"]
        if self.facing == -1:
            img = pygame.transform.flip(img, True, False)
        return img

    def draw(self, surf, cam):
        surf.blit(self.current_sprite(), (self.rect.x - cam, self.rect.y))


class Orb:
    """Proiettile di Teurgia Sacra (luce dorata)."""
    SPEED = 11

    def __init__(self, sprite, x, y, direction):
        self.sprite = sprite
        self.rect = pygame.Rect(x, y, 24, 24)
        self.dir = direction
        self.alive = True
        self.life = 90

    def update(self):
        self.rect.x += self.SPEED * self.dir
        self.life -= 1
        if self.life <= 0:
            self.alive = False

    def draw(self, surf, cam):
        glow = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*COL_ORO, 70), (20, 20), 20)
        surf.blit(glow, (self.rect.centerx - 20 - cam, self.rect.centery - 20))
        surf.blit(self.sprite, (self.rect.x - cam, self.rect.y))


class Janara:
    """Nemico: creatura evocata dalle streghe. Pattuglia avanti e indietro."""
    def __init__(self, sprite, x, y, patrol):
        self.sprite = sprite
        self.rect = pygame.Rect(x, y, 44, 56)
        self.left_bound = patrol[0]
        self.right_bound = patrol[1]
        self.speed = 1.6
        self.dir = -1
        self.hp = 3
        self.alive = True
        self.hit_flash = 0

    def update(self):
        self.rect.x += int(self.speed * self.dir)
        if self.rect.left <= self.left_bound:
            self.dir = 1
        elif self.rect.right >= self.right_bound:
            self.dir = -1
        if self.hit_flash > 0:
            self.hit_flash -= 1

    def hit(self):
        self.hp -= 1
        self.hit_flash = 6
        if self.hp <= 0:
            self.alive = False

    def draw(self, surf, cam):
        img = self.sprite
        if self.dir == 1:
            img = pygame.transform.flip(img, True, False)
        surf.blit(img, (self.rect.x - cam, self.rect.y))
        if self.hit_flash > 0:
            overlay = pygame.Surface(self.rect.size, pygame.SRCALPHA)
            overlay.fill((255, 255, 255, 120))
            surf.blit(overlay, (self.rect.x - cam, self.rect.y))


# ---------------------------------------------------------------------------
# Gioco
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_big = pygame.font.SysFont("georgia", 56, bold=True)
        self.font_mid = pygame.font.SysFont("georgia", 26)
        self.font_small = pygame.font.SysFont("consolas", 18)

        self.sprites = self.load_all_sprites()
        self.state = STATE_MENU
        self.prologue_page = 0
        self.prologue_pages = [
            ("Roma, Anno Domini 1305.", [
                "La Citta' Eterna giace spopolata, divisa tra fango e",
                "superstizione. Sopra le rovine maledette dell'Impero,",
                "si elegge un nuovo Pontefice: Clemente V.",
            ]),
            ("Tu sei un monaco investigatore.", [
                "Padroneggi le basi della Teurgia Sacra: la luce dorata",
                "che cura, protegge ed epura i demoni.",
                "Hai giurato fedelta' alla Chiesa.",
            ]),
            ("Ma qualcosa si muove nell'ombra.", [
                "Le Janare di Benevento si sono infiltrate nei vertici",
                "di Roma. Tessono un rituale per imprigionare il Papa",
                "ad Avignone e prosciugare la Magia Sacra d'Italia.",
            ]),
            ("Trastevere, calar della notte.", [
                "Le prime creature evocate strisciano tra i vicoli.",
                "Impugna la tua fede. La caccia ha inizio.",
                "",
                "[ Premi INVIO per scendere nei vicoli ]",
            ]),
        ]

        self.build_level()

    # --- sprite -----------------------------------------------------------
    def load_all_sprites(self):
        s = {}
        s["monk_idle"] = load_sprite("monk_idle.png", (40, 64), (70, 70, 96), "monk")
        s["monk_walk1"] = load_sprite("monk_walk1.png", (40, 64), (80, 80, 108), "walk1")
        s["monk_walk2"] = load_sprite("monk_walk2.png", (40, 64), (60, 60, 86), "walk2")
        s["monk_jump"] = load_sprite("monk_jump.png", (40, 64), (96, 96, 120), "jump")
        s["janara"] = load_sprite("janara.png", (44, 56), (70, 110, 50), "janara")
        s["orb"] = load_sprite("teurgia_orb.png", (24, 24), COL_ORO, "")
        s["bg"] = load_sprite("background_trastevere.png", (WIDTH, HEIGHT), COL_MARMO_SCURO, "")
        s["tile"] = load_sprite("tile_stone.png", (64, 64), COL_FANGO, "")
        return s

    def player_sprite_set(self):
        return {
            "idle": self.sprites["monk_idle"],
            "walk": [self.sprites["monk_walk1"], self.sprites["monk_walk2"]],
            "jump": self.sprites["monk_jump"],
        }

    # --- livello ----------------------------------------------------------
    def build_level(self):
        self.level_width = 2400
        ground_y = HEIGHT - 64
        self.platforms = [
            pygame.Rect(0, ground_y, self.level_width, 64),     # terreno
            pygame.Rect(360, ground_y - 130, 200, 24),          # baracca
            pygame.Rect(680, ground_y - 220, 180, 24),          # tetto
            pygame.Rect(1000, ground_y - 150, 220, 24),         # muro romano
            pygame.Rect(1450, ground_y - 250, 160, 24),         # torre
            pygame.Rect(1750, ground_y - 140, 240, 24),
        ]
        self.player = Player(self.player_sprite_set(), 80, ground_y - 64)
        self.orbs = []
        self.enemies = [
            Janara(self.sprites["janara"], 720, ground_y - 56, (640, 980)),
            Janara(self.sprites["janara"], 1500, ground_y - 250 - 56, (1450, 1610)),
            Janara(self.sprites["janara"], 1850, ground_y - 56, (1750, 2200)),
        ]
        self.camera = 0
        self.message = ""
        self.message_timer = 0

    # --- input/eventi -----------------------------------------------------
    def cast_teurgia(self):
        if self.player.mana >= 25:
            self.player.mana -= 25
            ox = self.player.rect.centerx + self.player.facing * 30
            self.orbs.append(Orb(self.sprites["orb"], ox, self.player.rect.centery - 12, self.player.facing))
        else:
            self.flash_message("Mana Sacro insufficiente. Prega e attendi.")

    def flash_message(self, text):
        self.message = text
        self.message_timer = 120

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == STATE_PLAY:
                        self.state = STATE_MENU
                    else:
                        return False
                if self.state == STATE_MENU and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.state = STATE_PROLOGUE
                    self.prologue_page = 0
                elif self.state == STATE_PROLOGUE and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.prologue_page += 1
                    if self.prologue_page >= len(self.prologue_pages):
                        self.build_level()
                        self.state = STATE_PLAY
                elif self.state == STATE_PLAY:
                    if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                        self.player.jump()
                    if event.key == pygame.K_j:
                        self.cast_teurgia()
        return True

    # --- update -----------------------------------------------------------
    def update_play(self):
        keys = pygame.key.get_pressed()
        self.player.handle_input(keys)
        self.player.update(self.platforms)

        # Limiti del livello
        self.player.rect.left = max(0, self.player.rect.left)
        self.player.rect.right = min(self.level_width, self.player.rect.right)

        for orb in self.orbs:
            orb.update()
            for enemy in self.enemies:
                if enemy.alive and orb.alive and orb.rect.colliderect(enemy.rect):
                    enemy.hit()
                    orb.alive = False
        self.orbs = [o for o in self.orbs if o.alive]

        for enemy in self.enemies:
            if enemy.alive:
                enemy.update()
                if enemy.rect.colliderect(self.player.rect):
                    self.flash_message("La creatura ti ha colpito!")

        self.enemies = [e for e in self.enemies if e.alive]

        # Telecamera centrata sul giocatore
        target = self.player.rect.centerx - WIDTH // 2
        self.camera = max(0, min(target, self.level_width - WIDTH))

        if self.message_timer > 0:
            self.message_timer -= 1

    # --- rendering --------------------------------------------------------
    def draw_centered(self, text, font, color, y):
        surf = font.render(text, True, color)
        self.screen.blit(surf, surf.get_rect(center=(WIDTH // 2, y)))

    def draw_menu(self):
        self.screen.fill(COL_NEBBIA)
        # Bagliore verde acido sullo sfondo
        glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*COL_VERDE_ACIDO, 22), (WIDTH // 2, HEIGHT // 2 + 40), 260)
        self.screen.blit(glow, (0, 0))

        self.draw_centered("LE JANARE DI ROMA", self.font_big, COL_TESTO, HEIGHT // 2 - 70)
        self.draw_centered("1305", self.font_big, COL_ORO, HEIGHT // 2)
        self.draw_centered("Un RPG dark fantasy nell'Italia trecentesca",
                           self.font_mid, COL_TESTO_DEBOLE, HEIGHT // 2 + 60)
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            self.draw_centered("Premi INVIO per iniziare", self.font_mid, COL_TESTO, HEIGHT - 90)

    def draw_prologue(self):
        self.screen.fill(COL_NEBBIA)
        title, lines = self.prologue_pages[self.prologue_page]
        self.draw_centered(title, self.font_mid, COL_ORO, 140)
        for i, line in enumerate(lines):
            self.draw_centered(line, self.font_mid, COL_TESTO, 220 + i * 42)
        self.draw_centered(f"{self.prologue_page + 1} / {len(self.prologue_pages)}",
                           self.font_small, COL_TESTO_DEBOLE, HEIGHT - 50)
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            self.draw_centered("[ INVIO ]", self.font_small, COL_TESTO_DEBOLE, HEIGHT - 80)

    def draw_play(self):
        self.screen.blit(self.sprites["bg"], (0, 0))
        # Nebbia oscura per atmosfera
        fog = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        fog.fill((10, 14, 16, 90))
        self.screen.blit(fog, (0, 0))

        tile = self.sprites["tile"]
        for p in self.platforms:
            for tx in range(p.left, p.right, 64):
                for ty in range(p.top, p.bottom, 64):
                    self.screen.blit(tile, (tx - self.camera, ty))

        for enemy in self.enemies:
            enemy.draw(self.screen, self.camera)
        for orb in self.orbs:
            orb.draw(self.screen, self.camera)
        self.player.draw(self.screen, self.camera)

        self.draw_hud()

    def draw_hud(self):
        # Barra del Mana Sacro
        pygame.draw.rect(self.screen, COL_MARMO_SCURO, (20, 20, 220, 24))
        w = int(216 * self.player.mana / self.player.mana_max)
        pygame.draw.rect(self.screen, COL_ORO, (22, 22, w, 20))
        self.screen.blit(self.font_small.render("Mana Sacro", True, COL_TESTO), (24, 22))

        rem = len(self.enemies)
        self.screen.blit(self.font_small.render(f"Creature: {rem}", True, COL_TESTO), (WIDTH - 150, 22))

        hint = "Frecce/A-D muovi   Spazio salta   J Teurgia   Esc menu"
        self.screen.blit(self.font_small.render(hint, True, COL_TESTO_DEBOLE), (20, HEIGHT - 28))

        if rem == 0:
            self.draw_centered("Il vicolo e' purificato.", self.font_mid, COL_ORO, 90)

        if self.message_timer > 0:
            self.draw_centered(self.message, self.font_mid, COL_VERDE_ACIDO, 130)

    # --- loop -------------------------------------------------------------
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            if self.state == STATE_PLAY:
                self.update_play()

            if self.state == STATE_MENU:
                self.draw_menu()
            elif self.state == STATE_PROLOGUE:
                self.draw_prologue()
            elif self.state == STATE_PLAY:
                self.draw_play()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
