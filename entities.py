import random
from itertools import cycle
import pygame
from config import Config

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
            self.vel_y += 2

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
