import sys
import pygame
from pygame.locals import *

from config import Config
from assets import Assets
from entities import Bird, PipePair, Ground

class Game:
    """Main Game Loop and State Manager."""
    def __init__(self):
        pygame.init()
        self.clock = pygame.time.Clock()
        self.screen = pygame.display.set_mode(
            (Config.SCREENWIDTH, Config.SCREENHEIGHT), 
            pygame.SCALED | pygame.FULLSCREEN | pygame.RESIZABLE
        )
        pygame.display.set_caption('Flappy Box')
        
        self.assets = Assets()
        self.assets.load_statics()
        
        self.bird = None
        self.ground = None
        self.pipes = []
        self.score = 0
        self.ground_crash = False

    def check_input(self):
        """Checks for quit or jump events."""
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and (event.key == K_ESCAPE or event.key == pygame.K_AC_BACK)):
                pygame.quit()
                sys.exit()
            if (event.type == KEYDOWN and (event.key in (K_SPACE, K_UP))) or event.type == MOUSEBUTTONDOWN or event.type == FINGERDOWN:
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
            return True, True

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
        accum = 0.0
        step = 1.0 / 30.0

        while True:
            if self.check_input():
                self.assets.sounds['wing'].play()
                self.bird.y += self.bird.shm_val 
                return

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_menu()
                self.ground.update(speed=4)
                accum -= step

            self.screen.blit(self.assets.images['background'], (0, 0))
            self.bird.draw(self.screen, mode="menu")
            self.screen.blit(self.assets.images['message'], (msg_x, msg_y))
            self.ground.draw(self.screen)

            pygame.display.update()

    def state_play(self):
        """Loop for active gameplay state."""
        self.pipes = [
            PipePair(Config.SCREENWIDTH + 200, self.assets),
            PipePair(Config.SCREENWIDTH + 200 + (Config.SCREENWIDTH / 2), self.assets)
        ]
        accum = 0.0
        step = 1.0 / 30.0

        while True:
            if self.check_input():
                self.bird.flap()

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_play()
                self.ground.update(speed=100)
                for pipe in self.pipes:
                    pipe.update()

                if len(self.pipes) > 0 and 0 < self.pipes[0].x < 5:
                    self.pipes.append(PipePair(Config.SCREENWIDTH + 10, self.assets))
                
                if len(self.pipes) > 0 and self.pipes[0].x < -self.pipes[0].width:
                    self.pipes.pop(0)

                bird_mid = self.bird.x + self.bird.width / 2
                for pipe in self.pipes:
                    pipe_mid = pipe.x + pipe.width / 2
                    if pipe_mid <= bird_mid < pipe_mid + 4:
                        self.score += 1
                        self.assets.sounds['point'].play()

                did_crash, self.ground_crash = self.check_crash()
                if did_crash:
                    return
                accum -= step

            self.screen.blit(self.assets.images['background'], (0, 0))
            for pipe in self.pipes:
                pipe.draw(self.screen)
            self.ground.draw(self.screen)
            self.draw_score()
            self.bird.draw(self.screen, mode="play")

            pygame.display.update()

    def state_game_over(self):
        """Loop for the game over crash logic."""
        self.assets.sounds['hit'].play()
        if not self.ground_crash:
            self.assets.sounds['die'].play()
        accum = 0.0
        step = 1.0 / 30.0

        while True:
            if self.check_input():
                if self.bird.y + self.bird.height >= Config.BASEY - 1:
                    return 

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_crash(self.ground_crash)
                accum -= step

            self.screen.blit(self.assets.images['background'], (0, 0))
            for pipe in self.pipes:
                pipe.draw(self.screen)
            self.ground.draw(self.screen)
            self.draw_score()
            self.bird.draw(self.screen, mode="crash")
            self.screen.blit(self.assets.images['gameover'], (50, 180))

            pygame.display.update()

    def run(self):
        """Main lifecycle pipeline."""
        while True:
            self.assets.randomize_theme()
            self.state_welcome()
            self.state_play()
            self.state_game_over()
