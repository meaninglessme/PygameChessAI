import pygame
import os
import sys
from AIchess_game.board import Board


def resource_path(relative_path):
    """exe でも正しく assets を参照できるようにする"""
    if hasattr(sys, "_MEIPASS"):  # PyInstaller が一時フォルダに展開した場合
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class UI:
    def __init__(self):
        # 盤面やUIのサイズを設定
        self.SQUARE_SIZE = 100
        self.BOARD_WIDTH = 8 * self.SQUARE_SIZE
        self.UI_WIDTH = 200
        self.WIDTH = self.BOARD_WIDTH + self.UI_WIDTH
        self.HEIGHT = 8 * self.SQUARE_SIZE

        # 画面初期化
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("Chess")
        self.font = pygame.font.SysFont(None, 40)

        # ボタン初期化
        self.restart_button = pygame.Rect(self.BOARD_WIDTH + 20, self.HEIGHT - 60, 160, 40)
        self.menu_button = pygame.Rect(self.WIDTH // 2 - 100, 400, 200, 60)
        self.result_button = None   # 終了時のリスタートボタン
        self.white_button = pygame.Rect(self.WIDTH // 2 - 120, 350, 240, 60)
        self.black_button = pygame.Rect(self.WIDTH // 2 - 120, 450, 240, 60)

        # 盤面画像と駒画像の読み込み
        self.board_image = pygame.image.load(resource_path("assets/board.png"))
        self.board_image = pygame.transform.scale(self.board_image, (self.BOARD_WIDTH, self.HEIGHT))
        self.pieces = self._load_pieces()

    def _load_pieces(self):
        """駒画像を読み込んで辞書に格納"""
        types = ['wp','bp','wr','br','wn','bn','wb','bb','wq','bq','wk','bk']
        pieces = {}
        for p in types:
            path = resource_path(f"assets/{p}.png")
            if os.path.exists(path):
                pieces[p] = pygame.transform.scale(pygame.image.load(path), (self.SQUARE_SIZE, self.SQUARE_SIZE))
            else:
                print(f"Missing piece image: {path}")  # デバッグ出力
        return pieces


    def draw_menu(self):
        """スタートメニュー画面を描画"""
        self.screen.fill((50, 50, 50))
        font_big = pygame.font.SysFont(None, 80)
        title = font_big.render("Pygame Chess", True, (255, 255, 255))
        self.screen.blit(title, (self.WIDTH // 2 - title.get_width() // 2, 200))

        # 白でプレイ
        pygame.draw.rect(self.screen, (100, 100, 100), self.white_button, border_radius=10)
        text_w = self.font.render("Play as White", True, (255, 255, 255))
        self.screen.blit(text_w, (self.white_button.centerx - text_w.get_width() // 2,
                                    self.white_button.centery - text_w.get_height() // 2))

        # 黒でプレイ
        pygame.draw.rect(self.screen, (100, 100, 100), self.black_button, border_radius=10)
        text_b = self.font.render("Play as Black", True, (255, 255, 255))
        self.screen.blit(text_b, (self.black_button.centerx - text_b.get_width() // 2,
                                    self.black_button.centery - text_b.get_height() // 2))

    def draw_game(self, board: Board, selected, valid_moves, turn, flipped, game_over, result):
        """ゲーム中の描画全体を統括"""
        self.screen.blit(self.board_image, (0, 0))
        pygame.draw.rect(self.screen, (150, 150, 150), (self.BOARD_WIDTH, 0, self.UI_WIDTH, self.HEIGHT))

        self.draw_pieces(board.board, flipped)
        self.highlight_squares(selected, valid_moves, flipped)
        self.draw_turn(turn)
        self.draw_check(board, turn)

        pygame.draw.rect(self.screen, (70, 70, 70), self.restart_button)
        txt = self.font.render("Restart", True, (255, 255, 255))
        self.screen.blit(txt, (self.BOARD_WIDTH + 40, self.HEIGHT - 50))

        if game_over:
            self.draw_game_result(result)

    def draw_pieces(self, board_data, flipped):
        """盤面上に駒を描画"""
        for r in range(8):
            for c in range(8):
                piece = board_data[r][c]
                if piece != "--":
                    draw_r, draw_c = (7 - r if flipped else r), (7 - c if flipped else c)
                    self.screen.blit(self.pieces[piece], (draw_c * self.SQUARE_SIZE, draw_r * self.SQUARE_SIZE))

    def highlight_squares(self, selected, moves, flipped):
        """選択されたマスと有効な移動先をハイライト"""
        if selected:
            r, c = self.adjust_position(*selected, flipped)
            s = pygame.Surface((self.SQUARE_SIZE, self.SQUARE_SIZE))
            s.set_alpha(100)
            s.fill((255, 255, 0))
            self.screen.blit(s, (c * self.SQUARE_SIZE, r * self.SQUARE_SIZE))
            
        for mr, mc in [self.adjust_position(r, c, flipped) for r, c in moves]:
            center = (mc * self.SQUARE_SIZE + self.SQUARE_SIZE // 2, mr * self.SQUARE_SIZE + self.SQUARE_SIZE // 2)
            pygame.draw.circle(self.screen, (0, 255, 0), center, 15)

    def draw_turn(self, turn):
        """現在のターンを表示"""
        color = (255, 255, 255) if turn == 'w' else (0, 0, 0)
        msg = "WHITE TURN" if turn == 'w' else "BLACK TURN"
        txt = pygame.font.SysFont(None, 35).render(msg, True, color)
        self.screen.blit(txt, (self.BOARD_WIDTH + 20, 20))

    def draw_check(self, board: Board, turn):
        """チェック状態を表示"""
        if board.is_in_check(turn):
            color = (250, 0, 0)
            msg = "Check!!"
            txt = pygame.font.SysFont(None, 30).render(msg, True, color)
            self.screen.blit(txt, (self.BOARD_WIDTH + 20 ,50))

    def draw_game_result(self, result):
        """ゲーム終了時の結果画面を表示"""
        overlay = pygame.Surface((self.WIDTH, self.HEIGHT))
        overlay.set_alpha(180)
        overlay.fill((255, 255, 255))
        self.screen.blit(overlay, (0, 0))

        font = pygame.font.SysFont(None, 80)
        if result == 'checkmate_w':
            msg = "White Wins!"
        elif result == 'checkmate_b':
            msg = "Black Wins!"
        else:
            msg = "Draw Game"
        text = font.render(msg, True, (0, 0, 0))
        self.screen.blit(text, (self.WIDTH // 2 - text.get_width() // 2, self.HEIGHT // 2 - 100))

        self.result_button = pygame.Rect(self.WIDTH // 2 - 100, self.HEIGHT // 2 + 20, 200, 60)
        pygame.draw.rect(self.screen, (100, 200, 100), self.result_button, border_radius=10)
        ft = pygame.font.SysFont(None, 40)
        txt = ft.render("Restart", True, (255, 255, 255))
        self.screen.blit(txt, (self.result_button.centerx - txt.get_width() // 2, self.result_button.centery - txt.get_height() // 2))

    def adjust_position(self, row, col, flipped):
        """盤面の反転状態に応じて座標を変換"""
        return (7 - row, 7 - col) if flipped else (row, col)

    def draw_promotion_menu(self, color):
        """プロモーション選択メニューを描画"""
        options = ['q', 'r', 'b', 'n']  # クイーン・ルーク・ビショップ・ナイト
        buttons = []
        for i, opt in enumerate(options):
            rect = pygame.Rect(self.BOARD_WIDTH // 2 - 150 + i*100, self.HEIGHT // 2 - 150, 100, 100)
            pygame.draw.rect(self.screen, (100, 100, 100), rect)
            img = self.pieces[color + opt]
            self.screen.blit(img, rect)
            buttons.append((rect, opt))
        return buttons
