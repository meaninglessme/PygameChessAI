import math
from AIchess_game.evaluation import evaluate_board

class AIPlayer:
    def __init__(self, color, depth=3):
        self.color = color
        self.depth = depth

    def get_best_move(self, board):
        best_score = -math.inf
        best_move = None

        for move in board.get_all_moves(self.color):
            temp_board = board.clone()
            temp_board.make_move(*move)
            score = self._minimax(temp_board, self.depth - 1, -math.inf, math.inf, False)
            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def _minimax(self, board, depth, alpha, beta, maximizing_player):
        # 1. 現在の局面の手番（これから指す色）を判定
        opp_color = 'b' if self.color == 'w' else 'w'
        current_turn_color = self.color if maximizing_player else opp_color
        
        # 2. 正しい手番で終局判定
        result = board.get_game_result(current_turn_color)

        # 3. 終局（メイト/ドロー）の場合は、評価関数ではなく専用スコアを返す
        if result:
            if result.startswith('checkmate'):
                # チェックメイトされた側（current_turn_color）が負け
                # maximizing_player が「今の手番」なので、自分がメイトされたら -inf
                return -math.inf if maximizing_player else math.inf
            elif result == 'draw':
                return 0

        # 4. 探索深さが0（葉ノード）の場合
        if depth == 0:
            # evaluate_board は「白視点」のスコアを返す
            board_score = evaluate_board(board)
            # AI自身の視点（黒ならスコア反転）に変換して返す
            return board_score if self.color == 'w' else -board_score

        if maximizing_player:
            max_eval = -math.inf
            for move in board.get_all_moves(self.color):
                new_board = board.clone()
                new_board.make_move(*move)
                eval = self._minimax(new_board, depth - 1, alpha, beta, False)
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break
            return max_eval
        else:
            min_eval = math.inf
            opp_color = 'b' if self.color == 'w' else 'w'
            for move in board.get_all_moves(opp_color):
                new_board = board.clone()
                new_board.make_move(*move)
                eval = self._minimax(new_board, depth - 1, alpha, beta, True)
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha:
                    break
            return min_eval
