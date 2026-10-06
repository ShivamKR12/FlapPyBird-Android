import os
import sys
import random
from itertools import cycle
import pygame
from pygame.locals import *


class Config:
    """Contains all constant game configuration variables."""
    FPS = 30
    SCREENWIDTH = 288
    SCREENHEIGHT = 512
    PIPEGAPSIZE = 100
    BASEY = int(SCREENHEIGHT * 0.79)
    PIPE_VEL_X = -4

    # Resource paths definition
    PLAYERS_LIST = (
        ('assets/sprites/redbox-upflap.png', 'assets/sprites/redbox-midflap.png', 'assets/sprites/redbox-downflap.png'),
        ('assets/sprites/bluebox-upflap.png', 'assets/sprites/bluebox-midflap.png', 'assets/sprites/bluebox-downflap.png'),
        ('assets/sprites/yellowbox-upflap.png', 'assets/sprites/yellowbox-midflap.png', 'assets/sprites/yellowbox-downflap.png'),
    )
    BACKGROUNDS_LIST = (
        'assets/sprites/background-day.png',
        'assets/sprites/background-night.png',
    )
    PIPES_LIST = (
        'assets/sprites/pipe-green.png',
        'assets/sprites/pipe-red.png',
    )


class Assets:
    """Handles loading, storing, and randomizing game assets and media."""
    def __init__(self):
        self.images = {}
        self.sounds = {}
        self.hitmasks = {}

    @staticmethod
    def resource_path(relative_path):
        """Get absolute path to resource on Android/PyInstaller."""
        try:
            base_path = sys._MEIPASS
        except AttributeError:
            base_path = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base_path, relative_path)

    @staticmethod
    def get_hitmask(image):
        """Returns a hitmask using an image's alpha."""
        mask = []
        for x in range(image.get_width()):
            mask.append([])
            for y in range(image.get_height()):
                mask[x].append(bool(image.get_at((x, y))[3]))
        return mask

    def load_statics(self):
        """Loads assets that never change between rounds."""
        self.images['numbers'] = tuple(
            pygame.image.load(self.resource_path(f'assets/sprites/{i}.png')).convert_alpha()
            for i in range(10)
        )
        self.images['gameover'] = pygame.image.load(self.resource_path('assets/sprites/gameover.png')).convert_alpha()
        self.images['message'] = pygame.image.load(self.resource_path('assets/sprites/message.png')).convert_alpha()
        self.images['base'] = pygame.image.load(self.resource_path('assets/sprites/base.png')).convert_alpha()

        sound_ext = '.ogg'
        self.sounds['die'] = pygame.mixer.Sound(self.resource_path('assets/audio/die' + sound_ext))
        self.sounds['hit'] = pygame.mixer.Sound(self.resource_path('assets/audio/hit' + sound_ext))
        self.sounds['point'] = pygame.mixer.Sound(self.resource_path('assets/audio/point' + sound_ext))
        self.sounds['wing'] = pygame.mixer.Sound(self.resource_path('assets/audio/wing' + sound_ext))

    def randomize_theme(self):
        """Randomizes background, bird, and pipes for a new game."""
        # Background
        bg_path = random.choice(Config.BACKGROUNDS_LIST)
        self.images['background'] = pygame.image.load(self.resource_path(bg_path)).convert()

        # Player
        player_paths = random.choice(Config.PLAYERS_LIST)
        self.images['player'] = (
            pygame.image.load(self.resource_path(player_paths[0])).convert_alpha(),
            pygame.image.load(self.resource_path(player_paths[1])).convert_alpha(),
            pygame.image.load(self.resource_path(player_paths[2])).convert_alpha(),
        )
        self.hitmasks['player'] = (
            self.get_hitmask(self.images['player'][0]),
            self.get_hitmask(self.images['player'][1]),
            self.get_hitmask(self.images['player'][2]),
        )

        # Pipe
        pipe_path = random.choice(Config.PIPES_LIST)
        pipe_img = pygame.image.load(self.resource_path(pipe_path)).convert_alpha()
        self.images['pipe'] = (
            pygame.transform.flip(pipe_img, False, True),
            pipe_img
        )
        self.hitmasks['pipe'] = (
            self.get_hitmask(self.images['pipe'][0]),
            self.get_hitmask(self.images['pipe'][1]),
        )


class Bird:
    """Represents the player/bird entity."""
    def __init__(self, assets):
        self.assets = assets
        self.width = self.assets.images['player'][0].get_width()
        self.height = self.assets.images['player'][0].get_height()
        
        self.x = int(Config.SCREENWIDTH * 0.2)
        self.y = int((Config.SCREENHEIGHT - self.height) / 2)
        
        self.index = 0
        self.index_gen = cycle([0, 1, 2, 1])
        self.loop_iter = 0

        # Welcome screen Simple Harmonic Motion (SHM)
        self.shm_val = 0
        self.shm_dir = 1
        
        # Flight Physics variables
        self.vel_y = -9
        self.max_vel_y = 10
        self.acc_y = 1
        self.rot = 45
        self.vel_rot = 3
        self.rot_thr = 20
        self.flap_acc = -9
        self.flapped = False

    def flap(self):
        """Applies upward acceleration when the player jumps."""
        if self.y > -2 * self.height:
            self.vel_y = self.flap_acc
            self.flapped = True
            self.assets.sounds['wing'].play()

    def update_menu(self):
        """Animates and hovers the bird on the start screen."""
        if (self.loop_iter + 1) % 5 == 0:
            self.index = next(self.index_gen)
        self.loop_iter = (self.loop_iter + 1) % 30

        # Oscillate
        if abs(self.shm_val) == 8:
            self.shm_dir *= -1
        self.shm_val += self.shm_dir

    def update_play(self):
        """Applies gravity and rotation during live gameplay."""
        if (self.loop_iter + 1) % 3 == 0:
            self.index = next(self.index_gen)
        self.loop_iter = (self.loop_iter + 1) % 30

        if self.rot > -90:
            self.rot -= self.vel_rot

        if self.vel_y < self.max_vel_y and not self.flapped:
            self.vel_y += self.acc_y
        
        if self.flapped:
            self.flapped = False
            self.rot = 45

        self.y += min(self.vel_y, Config.BASEY - self.y - self.height)

    def update_crash(self, ground_crash):
        """Physics logic when the bird dies and falls out of the sky."""
        if self.y + self.height < Config.BASEY - 1:
            self.y += min(self.vel_y, Config.BASEY - self.y - self.height)
        
        if self.vel_y < 15:
            self.vel_y += 2  # Harder crash gravity

        if not ground_crash and self.rot > -90:
            self.rot -= 7

    def draw(self, screen, mode="play"):
        """Draws the bird to the screen depending on its current state."""
        if mode == "menu":
            screen.blit(self.assets.images['player'][self.index], (self.x, self.y + self.shm_val))
        elif mode == "play":
            visible_rot = self.rot_thr if self.rot <= self.rot_thr else self.rot
            surface = pygame.transform.rotate(self.assets.images['player'][self.index], visible_rot)
            screen.blit(surface, (self.x, self.y))
        elif mode == "crash":
            surface = pygame.transform.rotate(self.assets.images['player'][1], self.rot)
            screen.blit(surface, (self.x, self.y))


class PipePair:
    """Represents a set of top and bottom pipes."""
    def __init__(self, x, assets):
        self.assets = assets
        self.x = x
        self.width = self.assets.images['pipe'][0].get_width()
        self.height = self.assets.images['pipe'][0].get_height()
        
        gap_y = random.randrange(0, int(Config.BASEY * 0.6 - Config.PIPEGAPSIZE))
        gap_y += int(Config.BASEY * 0.2)
        
        self.top_y = gap_y - self.height
        self.bottom_y = gap_y + Config.PIPEGAPSIZE

    def update(self):
        """Moves the pipes leftwards."""
        self.x += Config.PIPE_VEL_X

    def draw(self, screen):
        screen.blit(self.assets.images['pipe'][0], (self.x, self.top_y))
        screen.blit(self.assets.images['pipe'][1], (self.x, self.bottom_y))


class Ground:
    """Manages the scrolling ground floor."""
    def __init__(self, assets):
        self.assets = assets
        self.x = 0
        self.y = Config.BASEY
        self.shift = self.assets.images['base'].get_width() - self.assets.images['background'].get_width()

    def update(self, speed):
        """Scrolls the floor loop."""
        self.x = -((-self.x + speed) % self.shift)

    def draw(self, screen):
        screen.blit(self.assets.images['base'], (self.x, self.y))


class Game:
    """Main Game Loop and State Manager."""
    def __init__(self):
        pygame.init()
        self.clock = pygame.time.Clock()
        self.screen = pygame.display.set_mode(
            (Config.SCREENWIDTH, Config.SCREENHEIGHT), 
            pygame.SCALED | pygame.FULLSCREEN
        )
        pygame.display.set_caption('Flappy Box')
        
        self.assets = Assets()
        self.assets.load_statics()
        
        # Current active state entities
        self.bird = None
        self.ground = None
        self.pipes = []
        self.score = 0
        self.ground_crash = False

    def check_input(self):
        """Checks for quit or jump events."""
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                pygame.quit()
                sys.exit()
            if event.type == KEYDOWN and (event.key in (K_SPACE, K_UP)) or event.type == MOUSEBUTTONDOWN:
                return True
        return False

    @staticmethod
    def pixel_collision(rect1, rect2, mask1, mask2):
        """Checks if two overlapping rects have colliding alpha pixels."""
        rect = rect1.clip(rect2)
        if rect.width == 0 or rect.height == 0:
            return False

        x1, y1 = rect.x - rect1.x, rect.y - rect1.y
        x2, y2 = rect.x - rect2.x, rect.y - rect2.y

        for x in range(rect.width):
            for y in range(rect.height):
                if mask1[x1 + x][y1 + y] and mask2[x2 + x][y2 + y]:
                    return True
        return False

    def check_crash(self):
        """Detects if bird has collided with the floor or pipes."""
        if self.bird.y + self.bird.height >= Config.BASEY - 1:
            return True, True  # (Did crash, Is ground crash)

        bird_rect = pygame.Rect(self.bird.x, self.bird.y, self.bird.width, self.bird.height)
        bird_mask = self.assets.hitmasks['player'][self.bird.index]

        for pipe in self.pipes:
            u_rect = pygame.Rect(pipe.x, pipe.top_y, pipe.width, pipe.height)
            l_rect = pygame.Rect(pipe.x, pipe.bottom_y, pipe.width, pipe.height)

            u_mask = self.assets.hitmasks['pipe'][0]
            l_mask = self.assets.hitmasks['pipe'][1]

            u_collide = self.pixel_collision(bird_rect, u_rect, bird_mask, u_mask)
            l_collide = self.pixel_collision(bird_rect, l_rect, bird_mask, l_mask)

            if u_collide or l_collide:
                return True, False

        return False, False

    def draw_score(self):
        """Renders the player's current score in the center of the screen."""
        score_digits = [int(x) for x in list(str(self.score))]
        total_width = sum(self.assets.images['numbers'][digit].get_width() for digit in score_digits)

        x_offset = (Config.SCREENWIDTH - total_width) / 2
        for digit in score_digits:
            self.screen.blit(self.assets.images['numbers'][digit], (x_offset, Config.SCREENHEIGHT * 0.1))
            x_offset += self.assets.images['numbers'][digit].get_width()

    def state_welcome(self):
        """Loop for the main menu state."""
        self.bird = Bird(self.assets)
        self.ground = Ground(self.assets)
        self.score = 0
        
        msg_x = int((Config.SCREENWIDTH - self.assets.images['message'].get_width()) / 2)
        msg_y = int(Config.SCREENHEIGHT * 0.12)

        while True:
            if self.check_input():
                self.assets.sounds['wing'].play()
                # Lock the hover physics offset into the real y-coordinate before playing
                self.bird.y += self.bird.shm_val 
                return

            self.bird.update_menu()
            self.ground.update(speed=4)

            # Draw
            self.screen.blit(self.assets.images['background'], (0, 0))
            self.bird.draw(self.screen, mode="menu")
            self.screen.blit(self.assets.images['message'], (msg_x, msg_y))
            self.ground.draw(self.screen)

            pygame.display.update()
            self.clock.tick(Config.FPS)

    def state_play(self):
        """Loop for active gameplay state."""
        self.pipes = [
            PipePair(Config.SCREENWIDTH + 200, self.assets),
            PipePair(Config.SCREENWIDTH + 200 + (Config.SCREENWIDTH / 2), self.assets)
        ]

        while True:
            if self.check_input():
                self.bird.flap()

            # Physics / Movement Updates
            self.bird.update_play()
            self.ground.update(speed=100) # Replicating original math quirk
            for pipe in self.pipes:
                pipe.update()

            # Spawn & Despawn Pipes
            if len(self.pipes) > 0 and 0 < self.pipes[0].x < 5:
                self.pipes.append(PipePair(Config.SCREENWIDTH + 10, self.assets))
            
            if len(self.pipes) > 0 and self.pipes[0].x < -self.pipes[0].width:
                self.pipes.pop(0)

            # Score Logic
            bird_mid = self.bird.x + self.bird.width / 2
            for pipe in self.pipes:
                pipe_mid = pipe.x + pipe.width / 2
                if pipe_mid <= bird_mid < pipe_mid + 4:
                    self.score += 1
                    self.assets.sounds['point'].play()

            # Collision Check
            did_crash, self.ground_crash = self.check_crash()
            if did_crash:
                return

            # Draw Layer
            self.screen.blit(self.assets.images['background'], (0, 0))
            for pipe in self.pipes:
                pipe.draw(self.screen)
            self.ground.draw(self.screen)
            self.draw_score()
            self.bird.draw(self.screen, mode="play")

            pygame.display.update()
            self.clock.tick(Config.FPS)

    def state_game_over(self):
        """Loop for the game over crash logic."""
        self.assets.sounds['hit'].play()
        if not self.ground_crash:
            self.assets.sounds['die'].play()

        while True:
            if self.check_input():
                # Allow restart only if bird has hit the ground
                if self.bird.y + self.bird.height >= Config.BASEY - 1:
                    return 

            self.bird.update_crash(self.ground_crash)

            # Draw Layer
            self.screen.blit(self.assets.images['background'], (0, 0))
            for pipe in self.pipes:
                pipe.draw(self.screen)
            self.ground.draw(self.screen)
            self.draw_score()
            self.bird.draw(self.screen, mode="crash")
            self.screen.blit(self.assets.images['gameover'], (50, 180))

            pygame.display.update()
            self.clock.tick(Config.FPS)

    def run(self):
        """Main lifecycle pipeline."""
        while True:
            self.assets.randomize_theme()
            self.state_welcome()
            self.state_play()
            self.state_game_over()


if __name__ == '__main__':
    game = Game()
    game.run()
