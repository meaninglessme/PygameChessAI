import pygame
import threading
import os
from AIchess_game.board import Board
from AIchess_game.ui import UI
from AIchess_game.aiMinMax import AIPlayer

class ChessGame:
    def __init__(self):
        pygame.init()
        self.ui = UI()
        self.board = Board()
        # 状態フラグとゲームステータス
        self.running = True
        self.in_menu = True
        self.flipped = False    # 盤面を反転表示するかどうか
        self.selected = None    # 選択中のマス（row, col）
        self.valid_moves = []   # 選択中の駒の合法手
        self.turn = 'w'         # 現在の手番（'w': 白, 'b': 黒）
        self.result = None      # ゲーム結果 ("checkmate_w", "checkmate_b", "draw", None)
        self.game_over = False
        self.promotion_buttons = []     # 昇格選択時のボタン（UI用）
        self.checking = False
        self.ai = None
        self.ai_thinking = False
        self.player_color = None
        self.ai_color = None
        self.game_id = 0

    def run(self):
        """メインループ"""
        while self.running:
            self._handle_events()
            if not self.in_menu and not self.game_over and self.turn == self.ai.color and not self.board.pending_promotion:
                self._trigger_ai_move()
            self._render()
        pygame.quit()

    def _trigger_ai_move(self):
        if not self.ai_thinking:
            self.ai_thinking = True
            current_game_id = self.game_id # 現在のゲームIDをキャプチャ
            threading.Thread(target=self._ai_move, args=(current_game_id,)).start()

    def _handle_events(self):
        """イベント処理（クリック、キー入力など）"""
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False

            # 'f'キーで盤面の反転
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_f:
                self.flipped = not self.flipped

            # 昇格処理が待機中の場合、ボタン選択を処理
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if self.board.pending_promotion:
                    for rect, opt in self.promotion_buttons:
                        if rect.collidepoint(e.pos):
                            self.board.promote(opt)
                            self._update_game_state()
                            return
                else:
                    self._handle_mouse(e.pos)

    def _handle_mouse(self, pos):
        """マウスクリック時の処理"""
        # マスの位置を計算（ピクセル座標→行列座標）
        row, col = pos[1] // self.ui.SQUARE_SIZE, pos[0] // self.ui.SQUARE_SIZE
        row, col = self.ui.adjust_position(row, col, self.flipped)

        # メニュー中
        if self.in_menu:
            if self.ui.white_button.collidepoint(pos):
                self.player_color, self.ai_color = 'w', 'b'
                self.ai = AIPlayer(self.ai_color)
                self.turn = 'w'
                self.in_menu = False
            elif self.ui.black_button.collidepoint(pos):
                self.player_color, self.ai_color = 'b', 'w'
                self.ai = AIPlayer(self.ai_color)
                self.turn = 'w'
                self.in_menu = False
                # 黒を選んだのでAIが先手
                self._trigger_ai_move()
            return

        # ゲーム終了後のリスタート
        elif self.game_over:
            if self.ui.result_button and self.ui.result_button.collidepoint(pos):
                self._reset_game()

        # ゲーム中の処理
        else:
            if self.ui.restart_button.collidepoint(pos):
                self._reset_game()
            else:
                # AI思考中、またはプレイヤーの手番でない場合は、盤面操作を無視
                if self.ai_thinking or self.turn != self.player_color:
                    return
                self._select_or_move(row, col)

    def _select_or_move(self, row, col):
        """駒の選択または移動の処理"""
        if self.board.pending_promotion:
            return  # 昇格中は選択不可

        # 盤面外クリック
        if not (0 <= row < 8 and 0 <= col < 8):
            return

        # 駒が未選択 → 選択処理
        if self.selected is None:
            piece = self.board.get_piece(row, col)
            if piece and piece[0] == self.turn:
                self.selected = (row, col)
                self.valid_moves = self.board.get_valid_moves(row, col)
            return

        # 選択済 → 移動処理 or 再選択
        if (row, col) in self.valid_moves:
            move_info = self.board.make_move(self.selected, (row, col))
            self.selected, self.valid_moves = None, []
            if self.board.pending_promotion:
                # 昇格メニューはrenderタイミングで表示されるのでここはそのまま戻す
                pass
            else:
                self._update_game_state()

        else:
            # 再選択処理
            piece = self.board.get_piece(row, col)
            if piece and piece[0] == self.turn:
                self.selected = (row, col)
                self.valid_moves = self.board.get_valid_moves(row, col)
            else:
                self.selected = None

    def _update_game_state(self):
        """手番交代・勝敗・チェック状態の更新"""
        next_turn = 'b' if self.turn == 'w' else 'w'
        result = self.board.get_game_result(next_turn)

        if result and result.startswith('checkmate'):
            self.result = result
            self.game_over = True
        elif result == 'draw':
            self.result = 'draw'
            self.game_over = True
        elif result == 'check':
            self.checking = True
            self.result = None
        else:
            self.checking = False
            self.result = None

        # 手番交代
        self.turn = next_turn
        self.ai_thinking = False

    def _ai_move(self, thread_game_id):
        move = self.ai.get_best_move(self.board)
        if thread_game_id != self.game_id:
            return  # このスレッドは無効
        if move:
            self.board.make_move(*move)
            if self.board.pending_promotion:
                self.board.promote('q')
        self._update_game_state()

    def _render(self):
        """画面描画"""
        if self.in_menu:
            self.ui.draw_menu()
        else:
            self.ui.draw_game(
                self.board, self.selected, self.valid_moves,
                self.turn, self.flipped, self.game_over, self.result
            )
            # 昇格メニューの表示
            if self.board.pending_promotion:
                self.promotion_buttons = self.ui.draw_promotion_menu(self.board.pending_promotion[2])
        pygame.display.flip()

    def _reset_game(self):
        """ゲームの状態を初期化"""
        self.board.reset()
        self.selected = None
        self.valid_moves = []
        self.turn = 'w'
        self.result = None
        self.game_over = False
        self.promotion_buttons = []
        self.checking = False
        self.ai_thinking = False
        self.game_id += 1