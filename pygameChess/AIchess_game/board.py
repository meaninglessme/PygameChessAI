import copy

class Board:
    def __init__(self):
        self.reset()
        self.move_history = []  # undo_move 用の履歴

    def reset(self):
        # 初期配置の盤面
        self.board = [
            ["br", "bn", "bb", "bq", "bk", "bb", "bn", "br"],
            ["bp", "bp", "bp", "bp", "bp", "bp", "bp", "bp"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["--", "--", "--", "--", "--", "--", "--", "--"],
            ["wp", "wp", "wp", "wp", "wp", "wp", "wp", "wp"],
            ["wr", "wn", "wb", "wq", "wk", "wb", "wn", "wr"]
        ]
        self.en_passant = None              # アンパッサン可能な位置
        self.pending_promotion = None       # 昇格待ちのポーン
        self.has_moved = {                  # キャスリング判定用
            'wk': False, 'bk': False,
            'wr_left': False, 'wr_right': False,
            'br_left': False, 'br_right': False,
        }

    def get_piece(self, row, col):
        return self.board[row][col]
    
    def move_piece(self, start, end):
        """駒を移動（プレイヤー操作用）"""
        sr, sc = start
        er, ec = end
        piece = self.board[sr][sc]

        # 移動処理
        self.board[er][ec] = piece
        self.board[sr][sc] = "--"

        # ログに保存
        self.move_history.append((start, end, piece))

        # 昇格判定
        if piece == "wp" and er == 0:
            self.pending_promotion = (er, ec, "w")
        elif piece == "bp" and er == 7:
            self.pending_promotion = (er, ec, "b")

    def promote(self, choice):
        """ポーン昇格処理"""
        if not self.pending_promotion:
            return
        r, c, color = self.pending_promotion
        self.board[r][c] = color + choice
        self.pending_promotion = None

    # ========= 攻撃判定（キャスリングを含めない低レベル版） =========
    def _square_attacked_by(self, r, c, attacker_color):
        """(r,c) が attacker_color に攻撃されているか（キャスリング除外の純粋な攻撃）"""
        # ポーン
        pr = -1 if attacker_color == 'w' else 1  # 攻撃方向（白は上へ-1、黒は下へ+1）
        for dc in (-1, 1):
            rr, cc = r - pr, c + dc  # 逆算（相手から見て攻撃先が現在の(r,c)）
            if 0 <= rr < 8 and 0 <= cc < 8:
                if self.board[rr][cc] == attacker_color + 'p':
                    return True

        # ナイト
        for dr, dc in [(-2,-1), (-2,1), (-1,-2), (-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            rr, cc = r + dr, c + dc
            if 0 <= rr < 8 and 0 <= cc < 8:
                if self.board[rr][cc] == attacker_color + 'n':
                    return True

        # ビショップ系（斜め）
        for dr, dc in [(-1,-1), (-1,1), (1,-1), (1,1)]:
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8:
                piece = self.board[rr][cc]
                if piece != '--':
                    if piece[0] == attacker_color and piece[1] in ('b','q'):
                        return True
                    break
                rr += dr; cc += dc

        # ルーク系（縦横）
        for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8:
                piece = self.board[rr][cc]
                if piece != '--':
                    if piece[0] == attacker_color and piece[1] in ('r','q'):
                        return True
                    break
                rr += dr; cc += dc

        # キング（1マスのみ。キャスリングは“攻撃”ではない）
        for dr in (-1,0,1):
            for dc in (-1,0,1):
                if dr == 0 and dc == 0:
                    continue
                rr, cc = r + dr, c + dc
                if 0 <= rr < 8 and 0 <= cc < 8:
                    if self.board[rr][cc] == attacker_color + 'k':
                        return True

        return False

    def is_in_check(self, color):
        """指定した色(color)がチェックされているかどうか"""
        # 自分のキングの位置を探す
        king_pos = None
        for r in range(8):
            for c in range(8):
                if self.board[r][c] == color + 'k':
                    king_pos = (r, c)
                    break
            if king_pos:
                break
        if not king_pos:
            return False  # 王がいないのは異常だが False 扱い

        # 相手の攻撃範囲をチェック（キャスリングは含めない）
        opp_color = 'b' if color == 'w' else 'w'
        return self._square_attacked_by(king_pos[0], king_pos[1], opp_color)

    # ========= 指し手生成 =========
    def get_valid_moves(self, row, col):
        """ 与えられた位置の駒の合法手を返す（チェックも考慮） """
        raw = self.get_raw_moves(row, col)
        legal = []
        color = self.board[row][col][0]
        for dest in raw:
            move_info = self.make_move((row, col), dest)
            # 自玉がチェックになっていないこと
            if not self.is_in_check(color):
                legal.append(dest)
            self.undo_move()
        return legal

    def get_raw_moves(self, row, col, include_castling=True):
        """ チェックを無視した、指定駒の全ての可能手（王はキャスリング候補も含む） """
        p = self.board[row][col]
        if p == "--":
            return []
        color, pt = p[0], p[1].lower()
        moves = []

        if pt == 'p':   # Pawn
            d = -1 if color == 'w' else 1
            start_row = 6 if color == 'w' else 1

            # 前進
            if 0 <= row + d < 8 and self.board[row + d][col] == "--":
                moves.append((row + d, col))
                if row == start_row and self.board[row + 2*d][col] == "--":
                    moves.append((row + 2*d, col))

            # 捕獲
            for dc in (-1, 1):
                r, c = row + d, col + dc
                if 0 <= r < 8 and 0 <= c < 8:
                    if self.board[r][c] != "--" and self.board[r][c][0] != color:
                        moves.append((r, c))

            # アンパッサン
            if self.en_passant:
                ep_r, ep_c = self.en_passant
                if row == (3 if color == 'w' else 4) and abs(col - ep_c) == 1 and ep_r == row + d:
                    moves.append((ep_r, ep_c))

        elif pt == 'n':  # Knight
            for dr, dc in [(-2,-1), (-2,1), (-1,-2), (-1,2),
                           (1,-2), (1,2), (2,-1), (2,1)]:
                r, c = row + dr, col + dc
                if 0 <= r < 8 and 0 <= c < 8:
                    t = self.board[r][c]
                    if t == "--" or t[0] != color:
                        moves.append((r, c))

        elif pt == 'k':  # King
            # 通常の1マス
            for dr in (-1,0,1):
                for dc in (-1,0,1):
                    if dr == 0 and dc == 0:
                        continue
                    r, c = row + dr, col + dc
                    if 0 <= r < 8 and 0 <= c < 8:
                        t = self.board[r][c]
                        if t == "--" or t[0] != color:
                            moves.append((r, c))
            # キャスリング候補
            if include_castling:
                moves += self._get_castling_moves(row, col, color)

        else:  # Rook, Bishop, Queen
            if pt == 'r':
                dirs = [(-1,0), (1,0), (0,-1), (0,1)]
            elif pt == 'b':
                dirs = [(-1,-1), (-1,1), (1,-1), (1,1)]
            else:  # 'q'
                dirs = [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]

            for dr, dc in dirs:
                r, c = row + dr, col + dc
                while 0 <= r < 8 and 0 <= c < 8:
                    t = self.board[r][c]
                    if t == "--":
                        moves.append((r, c))
                    elif t[0] != color:
                        moves.append((r, c))
                        break
                    else:
                        break
                    r += dr
                    c += dc
        return moves
    
    def get_all_moves(self, color):
        """指定色(color)の全合法手を返す"""
        moves = []
        for r in range(8):
            for c in range(8):
                if self.board[r][c] != "--" and self.board[r][c][0] == color:
                    for m in self.get_valid_moves(r, c):
                        moves.append(((r, c), m))
        return moves



    def _get_castling_moves(self, row, col, color):
        """キャスリング可能ならその候補手を返す"""
        moves = []
        if color == 'w':
            king_key, rook_left, rook_right, back_rank = 'wk', 'wr_left', 'wr_right', 7
        else:
            king_key, rook_left, rook_right, back_rank = 'bk', 'br_left', 'br_right', 0

        # すでにキングが動いた場合は不可
        if self.has_moved[king_key]:
            return moves

        # --- キングサイド ---
        if not self.has_moved[rook_right]:
            if (self.board[back_rank][5] == "--" and self.board[back_rank][6] == "--"):
                if not self.is_in_check(color) \
                and not self._square_under_attack(back_rank, 5, color) \
                and not self._square_under_attack(back_rank, 6, color):
                    moves.append((back_rank, 6))

        # --- クイーンサイド ---
        if not self.has_moved[rook_left]:
            if (self.board[back_rank][1] == "--" and self.board[back_rank][2] == "--" and self.board[back_rank][3] == "--"):
                if not self.is_in_check(color) \
                and not self._square_under_attack(back_rank, 2, color) \
                and not self._square_under_attack(back_rank, 3, color):
                    moves.append((back_rank, 2))

        return moves
    
    def _square_under_attack(self, row, col, color):
        """指定マスが敵の攻撃範囲にあるか判定（キャスリングは無視）"""
        opp_color = 'b' if color == 'w' else 'w'
        return self._square_attacked_by(row, col, opp_color)

    # ========= 着手/巻き戻し =========
    def make_move(self, start, end):
        """
        局面を進める（履歴保存あり）
        """
        sr, sc = start
        er, ec = end
        piece = self.board[sr][sc]
        captured = self.board[er][ec]

        move_info = {
            "start": start,
            "end": end,
            "piece": piece,
            "captured": captured,
            "en_passant": self.en_passant,
            "pending_promotion": self.pending_promotion,
            "has_moved": self.has_moved.copy()
        }

        color, pt = piece[0], piece[1].lower()

        # アンパッサン捕獲
        if pt == 'p' and sc != ec and captured == "--":
            if self.en_passant and (er, ec) == self.en_passant:
                move_info["captured"] = self.board[sr][ec]
                self.board[sr][ec] = "--"

        # 駒移動
        self.board[sr][sc] = "--"
        self.board[er][ec] = piece

        # 昇格（仮：常にクイーン）
        if pt == 'p' and (er == 0 or er == 7):
            self.pending_promotion = (er, ec, color)
            self.board[er][ec] = color + 'q'
        else:
            self.pending_promotion = None

        # アンパッサン更新
        if pt == 'p' and abs(er - sr) == 2:
            self.en_passant = ((sr + er)//2, sc)
        else:
            self.en_passant = None

        # キャスリング（ルークの移動）
        if pt == 'k' and abs(ec - sc) == 2:
            if ec == 6:  # キングサイド
                rook_start, rook_end = (er, 7), (er, 5)
            elif ec == 2:  # クイーンサイド
                rook_start, rook_end = (er, 0), (er, 3)
            else:
                rook_start, rook_end = None, None

            if rook_start is not None:
                move_info["castling_rook"] = (
                    rook_start,
                    rook_end,
                    self.board[rook_start[0]][rook_start[1]]
                )
                # ルーク移動
                self.board[rook_end[0]][rook_end[1]] = self.board[rook_start[0]][rook_start[1]]
                self.board[rook_start[0]][rook_start[1]] = "--"

                # ルーク移動後に該当フラグを更新
                rook_piece = move_info["castling_rook"][2]  # e.g. 'wr' or 'br'
                if rook_piece == 'wr':
                    if rook_start == (7,0):
                        self.has_moved['wr_left'] = True
                    elif rook_start == (7,7):
                        self.has_moved['wr_right'] = True
                elif rook_piece == 'br':
                    if rook_start == (0,0):
                        self.has_moved['br_left'] = True
                    elif rook_start == (0,7):
                        self.has_moved['br_right'] = True

        # 移動済み記録
        if piece == 'wk': self.has_moved['wk'] = True
        elif piece == 'bk': self.has_moved['bk'] = True
        elif piece == 'wr':
            if sr == 7 and sc == 0: self.has_moved['wr_left'] = True
            elif sr == 7 and sc == 7: self.has_moved['wr_right'] = True
        elif piece == 'br':
            if sr == 0 and sc == 0: self.has_moved['br_left'] = True
            elif sr == 0 and sc == 7: self.has_moved['br_right'] = True

        self.move_history.append(move_info)
        return move_info

    def undo_move(self):
        """最後の1手を取り消す"""
        if not self.move_history:
            return

        move_info = self.move_history.pop()
        sr, sc = move_info["start"]
        er, ec = move_info["end"]

        # 駒を元に戻す
        self.board[sr][sc] = move_info["piece"]
        self.board[er][ec] = move_info["captured"]

        # アンパッサン復元
        self.en_passant = move_info["en_passant"]

        # 昇格の復元
        self.pending_promotion = move_info["pending_promotion"]

        # 移動済みフラグを復元
        self.has_moved = move_info["has_moved"]

        # キャスリングの復元
        if "castling_rook" in move_info:
            rook_start, rook_end, rook_piece = move_info["castling_rook"]
            self.board[rook_start[0]][rook_start[1]] = rook_piece
            self.board[rook_end[0]][rook_end[1]] = "--"



    # ========= 終局判定 =========
    def _is_insufficient_material(self):
        """
        駒不足による引き分け（代表例のみ）
        King vs King / King+Bishop vs King / King+Knight vs King
        """
        pieces = []
        for row in self.board:
            for p in row:
                if p != '--':
                    pieces.append(p[0] + p[1].lower())

        # どちら側も重い駒・ポーン・2枚以上の軽駒がないかをまず簡易チェック
        heavy_or_pawn = any(x[1] in ('q','r','p') for x in pieces)
        if heavy_or_pawn:
            return False

        # ここからは B/N の枚数で軽量判定
        whites = [x[1] for x in pieces if x[0]=='w' and x[1] in ('k','b','n')]
        blacks = [x[1] for x in pieces if x[0]=='b' and x[1] in ('k','b','n')]

        legal_sets = [
            ['k'], ['k','b'], ['k','n']
        ]
        return sorted(whites) in legal_sets and sorted(blacks) in legal_sets

    def get_game_result(self, color):
        """
        指定色(color)のターンでゲーム状態を判定
        - チェックメイト → "checkmate_w" or "checkmate_b"
        - ステイルメイト → "draw"
        - チェック状態  → "check"
        - それ以外     → None
        """
        moves = self.get_all_moves(color)

        if not moves:
            if self.is_in_check(color):
                # チェックメイト → 勝者は相手
                return "checkmate_" + ('b' if color == 'w' else 'w')
            else:
                # 合法手なし & チェックされてない → ステイルメイト
                return "draw"

        if self.is_in_check(color):
            return "check"

        return None

    
    def clone(self):
        """現在の盤面の完全コピーを返す"""
        return copy.deepcopy(self)
