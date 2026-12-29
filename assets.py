import os
import sys
import random
import pygame
from config import Config

class Assets:
    """Handles loading, storing, and randomizing game assets and media."""
    def __init__(self):
        self.images = {}
        self.sounds = {}
        self.hitmasks = {}

    @staticmethod
    def resource_path(relative_path):
        """Get absolute path to resource on Android / PyInstaller / dev."""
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
        try:
            self.sounds['click'] = pygame.mixer.Sound(self.resource_path('assets/audio/click' + sound_ext))
        except Exception:
            pass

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
