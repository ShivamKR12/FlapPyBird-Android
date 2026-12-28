import sys
import pygame
from pygame.locals import *

from config import Config
from assets import Assets
from entities import Bird, PipePair, Ground
from android_lifecycle import LifecycleManager, is_back_event, is_edge_touch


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
        self.lifecycle = LifecycleManager(has_audio=True)

    def _is_valid_game_touch(self, event):
        """
        Accept only touches inside the active playfield (above the ground/bottom
        Android navigation-bar gesture zone and below the top status bar zone).
        """
        if is_edge_touch(event, bottom_margin=0.13, top_margin=0.04):
            return False
        # Also keep taps strictly inside the logical sky/pipe game area (above BASEY)
        py = event.y * Config.SCREENHEIGHT
        if py < 0 or py > Config.BASEY:
            return False
        return True

    def check_input(self):
        """Checks for lifecycle, quit, or valid in-game jump events."""
        for event in pygame.event.get():
            if self.lifecycle.handle_event(event):
                continue
            if event.type == QUIT or is_back_event(event):
                self.lifecycle.shutdown()
                pygame.quit()
                sys.exit()
            if event.type == KEYDOWN and event.key in (K_SPACE, K_UP):
                return True
            if event.type == MOUSEBUTTONDOWN and not getattr(event, 'touch', False):
                if 0 <= event.pos[1] <= Config.BASEY:
                    return True
            if event.type == FINGERDOWN:
                if self._is_valid_game_touch(event):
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

    def _draw_welcome(self, msg_x, msg_y):
        self.screen.blit(self.assets.images['background'], (0, 0))
        self.bird.draw(self.screen, mode="menu")
        self.screen.blit(self.assets.images['message'], (msg_x, msg_y))
        self.ground.draw(self.screen)

    def _draw_play(self):
        self.screen.blit(self.assets.images['background'], (0, 0))
        for pipe in self.pipes:
            pipe.draw(self.screen)
        self.ground.draw(self.screen)
        self.draw_score()
        self.bird.draw(self.screen, mode="play")

    def _draw_gameover(self):
        self.screen.blit(self.assets.images['background'], (0, 0))
        for pipe in self.pipes:
            pipe.draw(self.screen)
        self.ground.draw(self.screen)
        self.draw_score()
        self.bird.draw(self.screen, mode="crash")
        self.screen.blit(self.assets.images['gameover'], (50, 180))

    def _quit(self):
        self.lifecycle.shutdown()
        pygame.quit()
        sys.exit()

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
            res = self.lifecycle.wait_if_paused(
                self.screen, self.clock, redraw_fn=lambda: self._draw_welcome(msg_x, msg_y)
            )
            if res == 'quit':
                self._quit()
            if res == 'resumed':
                accum = 0.0

            if self.check_input():
                self.assets.sounds['wing'].play()
                self.bird.y += self.bird.shm_val
                return

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_menu()
                self.ground.update(speed=4)
                accum -= step

            self._draw_welcome(msg_x, msg_y)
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
            res = self.lifecycle.wait_if_paused(
                self.screen, self.clock, redraw_fn=self._draw_play
            )
            if res == 'quit':
                self._quit()
            if res == 'resumed':
                accum = 0.0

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

            self._draw_play()
            pygame.display.update()

    def state_game_over(self):
        """Loop for the game over crash logic."""
        self.assets.sounds['hit'].play()
        if not self.ground_crash:
            self.assets.sounds['die'].play()
        accum = 0.0
        step = 1.0 / 30.0

        while True:
            res = self.lifecycle.wait_if_paused(
                self.screen, self.clock, redraw_fn=self._draw_gameover
            )
            if res == 'quit':
                self._quit()
            if res == 'resumed':
                accum = 0.0

            if self.check_input():
                if self.bird.y + self.bird.height >= Config.BASEY - 1:
                    return

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_crash(self.ground_crash)
                accum -= step

            self._draw_gameover()
            pygame.display.update()

    def run(self):
        """Main lifecycle pipeline."""
        while True:
            self.assets.randomize_theme()
            self.state_welcome()
            self.state_play()
            self.state_game_over()
