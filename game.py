import json
import os
import sys
import pygame
from pygame.locals import *

from config import Config
from assets import Assets
from entities import Bird, PipePair, Ground
from android_lifecycle import LifecycleManager, is_back_event, is_edge_touch, open_url


class Game:
    """Main Game Loop and State Manager with unique retro pixel-sky menus."""

    def __init__(self):
        pygame.init()
        self.clock = pygame.time.Clock()
        # Never pass pygame.RESIZABLE with SCALED|FULLSCREEN — prevents Android
        # from shrinking the viewport into 4 black bezels after lock/unlock!
        _info = pygame.display.Info()
        _pw = _info.current_w if _info.current_w > 0 else 1080
        _ph = _info.current_h if _info.current_h > 0 else 2340
        self.full_w = Config.SCREENWIDTH
        self.full_h = max(Config.SCREENHEIGHT, int(round(Config.SCREENWIDTH * (_ph / float(_pw))))) if _ph > _pw else Config.SCREENHEIGHT
        self.view_ox = (self.full_w - Config.SCREENWIDTH) // 2
        self.view_oy = (self.full_h - Config.SCREENHEIGHT) // 2
        self._window = pygame.display.set_mode((self.full_w, self.full_h), pygame.SCALED | pygame.FULLSCREEN)
        self.screen = self._window.subsurface((self.view_ox, self.view_oy, Config.SCREENWIDTH, Config.SCREENHEIGHT))
        self._paint_outer_wings()
        pygame.display.set_caption('Flappy Box')

        self.assets = Assets()
        self.assets.load_statics()

        self.settings_path = os.path.join(os.path.expanduser("~"), ".flappy_settings.json")
        self.settings = self._load_settings()

        self.bird = None
        self.ground = None
        self.pipes = []
        self.score = 0
        self.ground_crash = False
        self._buttons = {}
        self._pressed_pos = None
        self._title_font = pygame.font.Font(None, 48)
        self._btn_font = pygame.font.Font(None, 28)
        self._small_font = pygame.font.Font(None, 22)
        self._social_icons = {}
        _base = os.path.dirname(os.path.abspath(__file__))
        for _k in ('itch', 'github'):
            try:
                _s = pygame.image.load(os.path.join(_base, 'assets', 'social', f'{_k}.png')).convert_alpha()
                self._social_icons[_k] = pygame.transform.scale(_s, (34, 34))
            except Exception:
                pass

        self.lifecycle = LifecycleManager(
            has_audio=True,
            on_pause=self._save_settings,
            on_resume=self._rebind_display,
            on_volume_scale=lambda _s: self._apply_audio(),
        )
        self._apply_audio()

    def _rebind_display(self):
        self._window = pygame.display.set_mode((self.full_w, self.full_h), pygame.SCALED | pygame.FULLSCREEN)
        self.screen = self._window.subsurface((self.view_ox, self.view_oy, Config.SCREENWIDTH, Config.SCREENHEIGHT))
        self._paint_outer_wings()

    def _load_settings(self):
        defaults = {'sound': True, 'mode': 'CLASSIC', 'best': 0}
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if 'sound' in data: defaults['sound'] = bool(data['sound'])
                    if data.get('mode') in ('CLASSIC', 'EASY'): defaults['mode'] = data['mode']
                    if isinstance(data.get('best'), int): defaults['best'] = data['best']
        except Exception:
            pass
        return defaults

    def _save_settings(self):
        try:
            with open(self.settings_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f)
        except Exception:
            pass

    def _apply_audio(self):
        base = 1.0 if self.settings.get('sound', True) else 0.0
        duck = self.lifecycle.volume_scale if hasattr(self, 'lifecycle') else 1.0
        vol = max(0.0, min(1.0, base * duck))
        for snd in self.assets.sounds.values():
            try:
                snd.set_volume(vol)
            except Exception:
                pass

    def _paint_outer_wings(self):
        # Seamless sky blue top extension & sandy ground bottom extension (zero black bars or seams!)
        self._window.fill((78, 192, 202))
        if self.view_oy > 0:
            bottom_y = self.view_oy + Config.SCREENHEIGHT
            pygame.draw.rect(self._window, (222, 216, 149), (0, bottom_y, self.full_w, self.full_h - bottom_y))

    def _to_game_xy(self, event):
        if hasattr(event, 'x') and hasattr(event, 'y'):
            return (event.x * self.full_w - self.view_ox, event.y * self.full_h - self.view_oy)
        return (event.pos[0] - self.view_ox, event.pos[1] - self.view_oy)

    def _is_valid_game_touch(self, event):
        """Accept only touches inside the active playfield (above nav bar gesture zone)."""
        if is_edge_touch(event, bottom_margin=0.09, top_margin=0.03):
            return False
        _, py = self._to_game_xy(event)
        return 0 <= py <= Config.BASEY

    def _draw_pixel_btn(self, label, rect, bg=(72, 174, 218), border=(255, 255, 255), text_col=(255, 255, 255)):
        pressed = bool(self._pressed_pos and rect.collidepoint(self._pressed_pos))
        elev = 3
        lip = tuple(max(0, c - 36) for c in bg)
        if pressed:
            face = rect.move(0, elev)
            bg_c = tuple(min(255, c + 18) for c in bg)
        else:
            pygame.draw.rect(self.screen, lip, rect.move(0, elev), 0, 7)
            face = rect
            bg_c = bg
        pygame.draw.rect(self.screen, bg_c, face, 0, 7)
        sheen = pygame.Rect(face.left + 4, face.top + 3, max(1, face.width - 8), max(3, face.height // 3))
        pygame.draw.rect(self.screen, tuple(min(255, c + 24) for c in bg_c), sheen, 0, 4)
        pygame.draw.rect(self.screen, border, face, 2, 7)
        txt = self._btn_font.render(label, True, text_col)
        self.screen.blit(txt, txt.get_rect(center=face.center))
        self._buttons[label] = rect

    def _play_click(self):
        snd = self.assets.sounds.get('click')
        if snd and self.settings.get('sound', True):
            try:
                snd.play()
            except Exception:
                pass

    def _quit(self):
        self._save_settings()
        self.lifecycle.shutdown()
        pygame.quit()
        sys.exit()

    def _tap_button(self, px, py):
        for label, rect in list(self._buttons.items()):
            if rect.inflate(10, 10).collidepoint(px, py):
                return label
        return None

    def state_main_menu(self):
        """Retro pixel-sky Main Menu with PLAY, SETTINGS, and QUIT."""
        self.bird = Bird(self.assets)
        self.ground = Ground(self.assets)
        self.score = 0
        accum = 0.0
        step = 1.0 / 30.0
        in_settings = False

        def draw():
            self.screen.blit(self.assets.images['background'], (0, 0))
            self.ground.draw(self.screen)
            cx = Config.SCREENWIDTH // 2
            self._buttons.clear()

            if in_settings:
                card = pygame.Rect(cx - 122, 92, 244, 290)
                pygame.draw.rect(self.screen, (186, 178, 122), card.move(0, 4), 0, 12)
                pygame.draw.rect(self.screen, (250, 246, 224), card, 0, 12)
                pygame.draw.rect(self.screen, (112, 162, 134), card, 3, 12)
                t = self._title_font.render("SETTINGS", True, (46, 98, 114))
                self.screen.blit(t, t.get_rect(center=(cx, 128)))
                self._draw_pixel_btn(f"SOUND: {'ON' if self.settings['sound'] else 'OFF'}", pygame.Rect(cx - 102, 162, 204, 42), bg=(72, 174, 218))
                self._draw_pixel_btn(f"MODE: {self.settings['mode']}", pygame.Rect(cx - 102, 216, 204, 42), bg=(96, 186, 86))
                self._draw_pixel_btn(f"RESET BEST ({self.settings['best']})", pygame.Rect(cx - 102, 270, 204, 42), bg=(232, 108, 92))
                self._draw_pixel_btn("BACK", pygame.Rect(cx - 72, 326, 144, 40), bg=(236, 234, 214), border=(112, 142, 124), text_col=(48, 74, 62))
            else:
                sh = self._title_font.render("FLAPPY BOX", True, (56, 146, 162))
                fg = self._title_font.render("FLAPPY BOX", True, (255, 255, 255))
                tr = fg.get_rect(center=(cx, 92))
                self.screen.blit(sh, tr.move(3, 3))
                self.screen.blit(fg, tr)
                best_s = self._small_font.render(f"BEST: {self.settings['best']}", True, (255, 255, 255))
                self.screen.blit(best_s, best_s.get_rect(center=(cx, 128)))
                self._draw_pixel_btn("PLAY", pygame.Rect(cx - 92, 196, 184, 46), bg=(96, 186, 86))
                self._draw_pixel_btn("SETTINGS", pygame.Rect(cx - 92, 256, 184, 46), bg=(72, 174, 218))
                self._draw_pixel_btn("QUIT", pygame.Rect(cx - 92, 316, 184, 46), bg=(232, 98, 86))
                # Bespoke pixel-art itch.io & GitHub badges cleanly below QUIT (above ground bar)
                if 'itch' in self._social_icons:
                    _ir = self._social_icons['itch'].get_rect(center=(cx - 32, 384))
                    self.screen.blit(self._social_icons['itch'], _ir)
                    self._buttons['__ITCH__'] = _ir.inflate(10, 10)
                if 'github' in self._social_icons:
                    _gr = self._social_icons['github'].get_rect(center=(cx + 32, 384))
                    self.screen.blit(self._social_icons['github'], _gr)
                    self._buttons['__GITHUB__'] = _gr.inflate(10, 10)

        while True:
            res = self.lifecycle.wait_if_paused(self.screen, self.clock, redraw_fn=draw)
            if res == 'quit':
                self._quit()
            if res == 'resumed':
                self._rebind_display()
                accum = 0.0

            for event in pygame.event.get():
                if self.lifecycle.handle_event(event):
                    continue
                if event.type == QUIT:
                    self._quit()
                if is_back_event(event):
                    if in_settings:
                        in_settings = False
                    else:
                        self._quit()
                if event.type == FINGERDOWN and not is_edge_touch(event, bottom_margin=0.06, top_margin=0.02):
                    self._pressed_pos = self._to_game_xy(event)
                elif event.type == MOUSEBUTTONDOWN and not getattr(event, 'touch', False):
                    self._pressed_pos = self._to_game_xy(event)
                tap_pos = None
                if event.type == FINGERUP and not is_edge_touch(event, bottom_margin=0.06, top_margin=0.02):
                    self._pressed_pos = None
                    tap_pos = self._to_game_xy(event)
                elif event.type == MOUSEBUTTONUP and not getattr(event, 'touch', False):
                    self._pressed_pos = None
                    tap_pos = self._to_game_xy(event)
                if tap_pos:
                    hit = self._tap_button(*tap_pos)
                    if hit:
                        self._play_click()
                    if in_settings:
                        if hit and hit.startswith("SOUND:"):
                            self.settings['sound'] = not self.settings['sound']
                            self._apply_audio()
                            self._save_settings()
                        elif hit and hit.startswith("MODE:"):
                            self.settings['mode'] = 'EASY' if self.settings['mode'] == 'CLASSIC' else 'CLASSIC'
                            self._save_settings()
                        elif hit and hit.startswith("RESET BEST"):
                            self.settings['best'] = 0
                            self._save_settings()
                        elif hit == "BACK":
                            in_settings = False
                    else:
                        if hit == "PLAY":
                            self.assets.sounds['wing'].play()
                            return
                        elif hit == "SETTINGS":
                            in_settings = True
                        elif hit == "QUIT":
                            self._quit()
                        elif hit == "__ITCH__":
                            open_url('https://shivamkr12.itch.io/')
                        elif hit == "__GITHUB__":
                            open_url('https://github.com/ShivamKR12/FlapPyBird-Android')

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_menu()
                self.ground.update(speed=4)
                accum -= step

            draw()
            pygame.display.update()

    def check_input(self):
        """Checks for lifecycle, pause, quit, or valid in-game jump events."""
        for event in pygame.event.get():
            if self.lifecycle.handle_event(event):
                continue
            if event.type == QUIT:
                self._quit()
            if is_back_event(event):
                return 'back'
            if event.type == KEYDOWN and event.key in (K_SPACE, K_UP):
                return 'flap'
            if event.type == MOUSEBUTTONDOWN and not getattr(event, 'touch', False):
                mx, my = self._to_game_xy(event)
                if self._buttons.get('II') and self._buttons['II'].inflate(10, 10).collidepoint((mx, my)):
                    return 'pause'
                if 0 <= my <= Config.BASEY:
                    return 'flap'
            if event.type == FINGERDOWN:
                px, py = self._to_game_xy(event)
                if self._buttons.get('II') and self._buttons['II'].inflate(14, 14).collidepoint(px, py):
                    return 'pause'
                if self._is_valid_game_touch(event):
                    return 'flap'
        return None

    @staticmethod
    def pixel_collision(rect1, rect2, mask1, mask2):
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
        if self.bird.y + self.bird.height >= Config.BASEY - 1:
            return True, True
        bird_rect = pygame.Rect(self.bird.x, self.bird.y, self.bird.width, self.bird.height)
        bird_mask = self.assets.hitmasks['player'][self.bird.index]
        for pipe in self.pipes:
            u_rect = pygame.Rect(pipe.x, pipe.top_y, pipe.width, pipe.height)
            l_rect = pygame.Rect(pipe.x, pipe.bottom_y, pipe.width, pipe.height)
            if (self.pixel_collision(bird_rect, u_rect, bird_mask, self.assets.hitmasks['pipe'][0]) or
                self.pixel_collision(bird_rect, l_rect, bird_mask, self.assets.hitmasks['pipe'][1])):
                return True, False
        return False, False

    def draw_score(self):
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
        self._buttons.clear()
        self._draw_pixel_btn("II", pygame.Rect(10, 10, 38, 30), bg=(248, 252, 244), border=(92, 148, 128), text_col=(48, 92, 86))

    def _draw_play(self):
        self.screen.blit(self.assets.images['background'], (0, 0))
        for pipe in self.pipes:
            pipe.draw(self.screen)
        self.ground.draw(self.screen)
        self.draw_score()
        self.bird.draw(self.screen, mode="play")
        self._buttons.clear()
        self._draw_pixel_btn("II", pygame.Rect(10, 10, 38, 30), bg=(248, 252, 244), border=(92, 148, 128), text_col=(48, 92, 86))

    def _draw_gameover(self):
        self.screen.blit(self.assets.images['background'], (0, 0))
        for pipe in self.pipes:
            pipe.draw(self.screen)
        self.ground.draw(self.screen)
        self.draw_score()
        self.bird.draw(self.screen, mode="crash")
        cx = Config.SCREENWIDTH // 2
        self.screen.blit(self.assets.images['gameover'], (cx - self.assets.images['gameover'].get_width() // 2, 165))
        self._buttons.clear()
        if self.bird.y + self.bird.height >= Config.BASEY - 1:
            best_s = self._small_font.render(f"BEST: {self.settings['best']}", True, (255, 255, 255))
            self.screen.blit(best_s, best_s.get_rect(center=(cx, 232)))
            self._draw_pixel_btn("RETRY", pygame.Rect(cx - 102, 260, 96, 42), bg=(96, 186, 86))
            self._draw_pixel_btn("MENU", pygame.Rect(cx + 6, 260, 96, 42), bg=(72, 174, 218))

    def state_welcome(self):
        self.bird = Bird(self.assets)
        self.ground = Ground(self.assets)
        self.score = 0
        msg_x = int((Config.SCREENWIDTH - self.assets.images['message'].get_width()) / 2)
        msg_y = int(Config.SCREENHEIGHT * 0.12)
        accum = 0.0
        step = 1.0 / 30.0

        while True:
            res = self.lifecycle.wait_if_paused(self.screen, self.clock, redraw_fn=lambda: self._draw_welcome(msg_x, msg_y))
            if res == 'quit': self._quit()
            if res == 'resumed':
                self._rebind_display()
                accum = 0.0

            act = self.check_input()
            if act in ('back', 'pause'):
                return 'menu'
            if act == 'flap':
                self.assets.sounds['wing'].play()
                self.bird.y += self.bird.shm_val
                return 'play'

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_menu()
                self.ground.update(speed=4)
                accum -= step

            self._draw_welcome(msg_x, msg_y)
            pygame.display.update()

    def state_play(self):
        self.pipes = [
            PipePair(Config.SCREENWIDTH + 200, self.assets),
            PipePair(Config.SCREENWIDTH + 200 + (Config.SCREENWIDTH / 2), self.assets)
        ]
        accum = 0.0
        step = 1.0 / (24.0 if self.settings['mode'] == 'EASY' else 30.0)

        while True:
            res = self.lifecycle.wait_if_paused(self.screen, self.clock, redraw_fn=self._draw_play)
            if res == 'quit': self._quit()
            if res == 'resumed':
                self._rebind_display()
                accum = 0.0

            act = self.check_input()
            if act in ('back', 'pause'):
                self.lifecycle.user_paused = True
                res = self.lifecycle.wait_if_paused(self.screen, self.clock, redraw_fn=self._draw_play, allow_tap_resume=True)
                if res == 'quit': self._quit()
                accum = 0.0
            elif act == 'flap':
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
                    if self.score > self.settings['best']:
                        self.settings['best'] = self.score
                        self._save_settings()
                    return 'gameover'
                accum -= step

            self._draw_play()
            pygame.display.update()

    def state_game_over(self):
        self.assets.sounds['hit'].play()
        if not self.ground_crash:
            self.assets.sounds['die'].play()
        accum = 0.0
        step = 1.0 / 30.0

        while True:
            res = self.lifecycle.wait_if_paused(self.screen, self.clock, redraw_fn=self._draw_gameover)
            if res == 'quit': self._quit()
            if res == 'resumed':
                self._rebind_display()
                accum = 0.0

            for event in pygame.event.get():
                if self.lifecycle.handle_event(event): continue
                if event.type == QUIT: self._quit()
                if is_back_event(event): return 'menu'
                tap_pos = None
                if event.type == FINGERUP and not is_edge_touch(event, bottom_margin=0.06, top_margin=0.02):
                    tap_pos = self._to_game_xy(event)
                elif event.type == MOUSEBUTTONUP and not getattr(event, 'touch', False):
                    tap_pos = self._to_game_xy(event)
                if tap_pos and self.bird.y + self.bird.height >= Config.BASEY - 1:
                    hit = self._tap_button(*tap_pos)
                    if hit == 'RETRY': return 'welcome'
                    if hit == 'MENU': return 'menu'

            accum += min(0.05, self.clock.tick(60) / 1000.0)
            while accum >= step:
                self.bird.update_crash(self.ground_crash)
                accum -= step

            self._draw_gameover()
            pygame.display.update()

    def run(self):
        """Main lifecycle pipeline: Main Menu -> Welcome -> Play -> Game Over -> Retry (Welcome) or Menu."""
        mode = 'menu'
        while True:
            if mode == 'menu':
                self.assets.randomize_theme()
                self.state_main_menu()
                mode = self.state_welcome()
            elif mode == 'welcome':
                mode = self.state_welcome()
            elif mode == 'play':
                self.bird = Bird(self.assets)
                self.ground = Ground(self.assets)
                self.score = 0
                mode = self.state_play()
            elif mode == 'gameover':
                mode = self.state_game_over()
            else:
                mode = 'menu'
