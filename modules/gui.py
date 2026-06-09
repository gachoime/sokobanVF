"""
Module GUI — interface graphique PyQt5 du jeu Sokoban.

Fournit deux widgets :
    GameCanvas  : rendu du plateau via sprites PNG (Kenney Sokoban Pack)
    SokobanApp  : fenêtre principale, saisie clavier, mise à jour HUD

Sprites attendus dans assets/sprites/ :
    floor_0.png    — case de sol (damier pair)
    floor_1.png    — case de sol (damier impair)
    wall.png       — mur
    target.png     — case objectif (goal)
    crate.png      — caisse (non placée)
    crate_ok.png   — caisse sur goal
    player_down/up/left/right.png — joueur orienté selon sa direction

Touches / interactions :
    Clic gauche : déplacer le joueur vers la case cliquée (BFS)
    Flèches     : déplacer le joueur d'un pas
    R           : redémarrer le niveau
    U           : annuler le dernier coup (undo)
    Y           : rétablir le dernier coup annulé (redo)
    M           : ouvrir le sélecteur de niveaux

Auteur : G. Choimet
"""

import os
import re
import sys
import glob
import threading

from PyQt5.QtWidgets import (
    QWidget, QLabel, QDialog, QFrame,
    QVBoxLayout, QHBoxLayout, QPushButton, QMessageBox
)
from PyQt5.QtCore import Qt, QPoint, QTimer, pyqtSignal
from PyQt5.QtGui  import QColor, QPainter, QPen, QPolygon, QFont, QPixmap

from .engine import SokobanEngine
from .audio  import SFX
from .theme  import (
    BG_DEEP, BG, SURFACE, BORDER,
    TEXT, TEXT_MUTED,
    PRIMARY, PRIMARY_DARK, SECONDARY, SECONDARY_HVR,
    DANGER, DANGER_HUD,
    BTN_PRIMARY_BG, BTN_PRIMARY_FG, BTN_PRIMARY_HVR,
    BTN_DISABLED_BG, BTN_DISABLED_FG,
    PROC_FLOOR, PROC_WALL, PROC_CRATE, PROC_CRATE_OK, PROC_PLAYER,
    FS_H1, FS_H2, FS_BODY, FS_LABEL,
    RADIUS_MD,
)

_SOUNDS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "sounds"
)

TILE = 64  # taille d'une case en pixels (sprites Kenney 64×64)

DIRECTIONS = {
    Qt.Key_Up   : (-1,  0),
    Qt.Key_Down : ( 1,  0),
    Qt.Key_Left : ( 0, -1),
    Qt.Key_Right: ( 0,  1),
}

# Mapping (dr, dc) → suffixe du sprite joueur directionnel
_DIR_NAME = {
    (-1,  0): 'up',
    ( 1,  0): 'down',
    ( 0, -1): 'left',
    ( 0,  1): 'right',
}

# Chemin vers le dossier sprites (relatif à la racine du projet)
_SPRITE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "sprites"
)


# ---------------------------------------------------------------------------
# Chargement des sprites
# ---------------------------------------------------------------------------

def _charger_sprites():
    """
    Charge les sprites PNG depuis assets/sprites/ et les met à l'échelle TILE×TILE.
    Retourne un dictionnaire {clé: QPixmap}. Les clés manquantes sont absentes.

    Clés chargées :
        floor_0 / floor_1  — deux variantes de sol pour le damier
        wall               — mur
        target             — case objectif (goal)
        crate              — caisse non placée
        crate_ok           — caisse sur goal (avec ✓)
        player_down/up/left/right — joueur orienté selon sa direction

    Auteur : G. Choimet
    """
    fichiers = {
        'floor_0'     : 'floor_0.png',
        'floor_1'     : 'floor_1.png',
        'wall'        : 'wall.png',
        'target'      : 'target.png',
        'crate'       : 'crate.png',
        'crate_ok'    : 'crate_ok.png',
        'player_down' : 'player_down.png',
        'player_up'   : 'player_up.png',
        'player_left' : 'player_left.png',
        'player_right': 'player_right.png',
    }
    sprites = {}
    for cle, nom in fichiers.items():
        chemin = os.path.join(_SPRITE_DIR, nom)
        if os.path.exists(chemin):
            px = QPixmap(chemin)
            if not px.isNull():
                sprites[cle] = px.scaled(
                    TILE, TILE,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
    return sprites


# ---------------------------------------------------------------------------
# Rendu procédural (fallback si un sprite est absent)
# ---------------------------------------------------------------------------

def _draw_floor_proc(p, x, y):
    """
    Dessine une case de sol (rendu procédural, fallback).

    Auteur : M. Huet
    """
    p.fillRect(x, y, TILE, TILE, QColor(PROC_FLOOR))
    p.setPen(QColor(BORDER))
    p.drawRect(x + 1, y + 1, TILE - 2, TILE - 2)


def _draw_wall_proc(p, x, y):
    """
    Dessine un mur avec effet de relief (rendu procédural, fallback).

    Auteur : G. Choimet
    """
    p.fillRect(x, y, TILE, TILE, QColor(PROC_WALL))
    p.fillRect(x, y, TILE, 3, QColor(PRIMARY))
    p.fillRect(x, y, 3, TILE, QColor(PRIMARY))
    p.fillRect(x, y + TILE - 3, TILE, 3, QColor(BG_DEEP))
    p.fillRect(x + TILE - 3, y, 3, TILE, QColor(BG_DEEP))
    p.setPen(QPen(QColor(BG_DEEP), 1))
    h = TILE // 2
    p.drawLine(x + 4, y + h, x + TILE - 4, y + h)
    p.drawLine(x + TILE // 2, y + 4, x + TILE // 2, y + h - 1)
    p.drawLine(x + TILE // 4, y + h + 1, x + TILE // 4, y + TILE - 4)
    p.drawLine(x + 3 * TILE // 4, y + h + 1, x + 3 * TILE // 4, y + TILE - 4)


def _draw_goal_proc(p, x, y):
    """
    Dessine une case objectif (rendu procédural, fallback).

    Auteur : M. Huet
    """
    _draw_floor_proc(p, x, y)
    cx, cy = x + TILE // 2, y + TILE // 2
    r = TILE // 5
    pts = QPolygon([
        QPoint(cx,     cy - r),
        QPoint(cx + r, cy),
        QPoint(cx,     cy + r),
        QPoint(cx - r, cy),
    ])
    p.setBrush(QColor(DANGER))
    p.setPen(QPen(QColor(DANGER), 1))
    p.drawPolygon(pts)


def _draw_box_proc(p, x, y, on_goal=False):
    """
    Dessine une caisse (rendu procédural, fallback).
    Jaune (SECONDARY) par défaut, vert menthe (PRIMARY) si posée sur un goal.

    Auteur : G. Choimet
    """
    main  = QColor(PROC_CRATE_OK) if on_goal else QColor(PROC_CRATE)
    light = main.lighter(130)
    dark  = main.darker(140)
    m = 2
    p.fillRect(x + m, y + m, TILE - 2*m, TILE - 2*m, main)
    p.fillRect(x + m, y + m, TILE - 2*m, 5, light)
    p.fillRect(x + m, y + m, 5, TILE - 2*m, light)
    p.fillRect(x + m, y + TILE - m - 5, TILE - 2*m, 5, dark)
    p.fillRect(x + TILE - m - 5, y + m, 5, TILE - 2*m, dark)
    p.setPen(QPen(dark, 2))
    p.drawLine(x + 10, y + 10, x + TILE - 10, y + TILE - 10)
    p.drawLine(x + TILE - 10, y + 10, x + 10, y + TILE - 10)
    c = TILE // 2
    p.fillRect(x + c - 4, y + c - 4, 8, 8, light)


def _draw_player_proc(p, x, y):
    """
    Dessine le joueur (rendu procédural, fallback).
    Cyan (PRIMARY) pour le chapeau/corps, teintes neutres pour visage/membres.

    Auteur : M. Huet
    """
    cx = x + TILE // 2
    p.fillRect(cx - 9, y + 30, 8,  13, QColor(BORDER))
    p.fillRect(cx + 1, y + 30, 8,  13, QColor(BORDER))
    p.fillRect(cx - 10, y + 18, 20, 14, QColor(TEXT_MUTED))
    p.setPen(QPen(QColor(BORDER), 1))
    p.drawRect(cx - 10, y + 18, 20, 14)
    p.fillRect(cx - 7, y + 8,  14, 12, QColor('#F5C080'))
    p.setPen(QPen(QColor('#C89050'), 1))
    p.drawRect(cx - 7, y + 8,  14, 12)
    p.fillRect(cx - 9, y + 3,  18,  8, QColor(PROC_PLAYER))
    p.fillRect(cx - 12, y + 8, 24,  3, QColor(PRIMARY_DARK))
    p.fillRect(cx - 5, y + 12,  3,  3, QColor(BG_DEEP))
    p.fillRect(cx + 2, y + 12,  3,  3, QColor(BG_DEEP))


# ---------------------------------------------------------------------------
# Boîte de dialogue de victoire
# ---------------------------------------------------------------------------

class WinModal(QDialog):
    """
    Boîte de dialogue de victoire affichée à la fin d'un niveau.

    Affiche le numéro du niveau complété, le score du joueur et,
    si le niveau a été résolu manuellement, la meilleure solution
    trouvée par le solveur A* (pour comparaison).

    Attributs :
        RESTART     (int) : code retourné si l'utilisateur choisit Rejouer
        NEXT        (int) : code retourné si l'utilisateur choisit Niveau suivant
        result_code (int) : action choisie (RESTART ou NEXT)

    Auteur : G. Choimet
    """

    RESTART = 1
    NEXT    = 2

    def __init__(self, level_name, moves, pushes, best_pushes=None, parent=None):
        """
        Construit la boîte de dialogue avec le score de la partie.

        Paramètres :
            level_name  (str)      : nom ou numéro du niveau complété
            moves       (int)      : nombre de mouvements effectués
            pushes      (int)      : nombre de poussées effectuées
            best_pushes (int|None) : meilleure solution A* en poussées,
                                     None si non disponible ou résolu par algo

        Auteur : G. Choimet
        """
        super().__init__(parent)
        self.result_code = self.RESTART
        self.setModal(True)
        self.setWindowTitle("SOKOBAN")
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_DEEP};
                border: 3px solid {BORDER};
                border-radius: {RADIUS_MD}px;
            }}
        """)
        self.setMinimumWidth(320)

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(6)

        # Badge "BRAVO !"
        badge = QLabel("BRAVO !")
        badge.setAlignment(Qt.AlignCenter)
        badge.setFont(QFont("Monospace", FS_H1, QFont.Bold))
        badge.setStyleSheet(f"""
            color: {BTN_PRIMARY_FG};
            background: {PRIMARY};
            border: 2px solid {BORDER};
            border-radius: {RADIUS_MD}px;
            padding: 8px 20px;
        """)
        root.addWidget(badge)

        root.addSpacing(4)

        # Numéro du niveau complété
        lbl_niveau = QLabel(level_name)
        lbl_niveau.setAlignment(Qt.AlignCenter)
        lbl_niveau.setFont(QFont("Monospace", FS_H2, QFont.Bold))
        lbl_niveau.setStyleSheet(f"color: {PRIMARY};")
        root.addWidget(lbl_niveau)

        lbl_complete = QLabel("complété !")
        lbl_complete.setAlignment(Qt.AlignCenter)
        lbl_complete.setFont(QFont("Monospace", FS_BODY))
        lbl_complete.setStyleSheet(f"color: {TEXT_MUTED};")
        root.addWidget(lbl_complete)

        root.addSpacing(8)

        # Score du joueur
        for text in (f"Mouvements : {moves}", f"Poussées   : {pushes}"):
            lbl = QLabel(text)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setFont(QFont("Monospace", FS_BODY, QFont.Bold))
            lbl.setStyleSheet(f"color: {TEXT};")
            root.addWidget(lbl)

        # Meilleure solution — affichée uniquement si le niveau a été résolu manuellement
        if best_pushes is not None:
            root.addSpacing(8)

            sep = QFrame()
            sep.setFrameShape(QFrame.HLine)
            sep.setStyleSheet(f"background: {BORDER};")
            sep.setFixedHeight(1)
            root.addWidget(sep)

            root.addSpacing(4)

            lbl_best_title = QLabel("Meilleure solution")
            lbl_best_title.setAlignment(Qt.AlignCenter)
            lbl_best_title.setFont(QFont("Monospace", FS_LABEL))
            lbl_best_title.setStyleSheet(f"color: {TEXT_MUTED};")
            root.addWidget(lbl_best_title)

            if pushes <= best_pushes:
                # Le joueur a atteint ou battu la solution optimale
                best_color = PROC_CRATE_OK
                best_text  = f"Poussées   : {best_pushes}  ✓ Optimal !"
            else:
                best_color = PRIMARY
                best_text  = f"Poussées   : {best_pushes}"

            lbl_best = QLabel(best_text)
            lbl_best.setAlignment(Qt.AlignCenter)
            lbl_best.setFont(QFont("Monospace", FS_BODY, QFont.Bold))
            lbl_best.setStyleSheet(f"color: {best_color};")
            root.addWidget(lbl_best)

        root.addSpacing(14)

        # Boutons
        btns = QHBoxLayout()
        btns.setSpacing(8)

        btn_rejouer = QPushButton("Rejouer")
        btn_rejouer.setFont(QFont("Monospace", FS_BODY, QFont.Bold))
        btn_rejouer.setStyleSheet(f"""
            QPushButton {{
                background: {SECONDARY}; color: {TEXT};
                border: 3px solid {BORDER}; border-radius: {RADIUS_MD}px;
                padding: 10px 20px;
            }}
            QPushButton:hover {{ background: {SECONDARY_HVR}; }}
        """)
        btn_rejouer.clicked.connect(self._rejouer)

        btn_suivant = QPushButton("Niveau suivant")
        btn_suivant.setFont(QFont("Monospace", FS_BODY, QFont.Bold))
        btn_suivant.setDefault(True)
        btn_suivant.setStyleSheet(f"""
            QPushButton {{
                background: {BTN_PRIMARY_BG}; color: {BTN_PRIMARY_FG};
                border: 3px solid {BORDER}; border-radius: {RADIUS_MD}px;
                padding: 10px 20px;
            }}
            QPushButton:hover {{ background: {BTN_PRIMARY_HVR}; }}
        """)
        btn_suivant.clicked.connect(self._suivant)

        btns.addStretch()
        btns.addWidget(btn_rejouer)
        btns.addWidget(btn_suivant)
        btns.addStretch()
        root.addLayout(btns)

    def _rejouer(self):
        """
        Sélectionne l'action Rejouer et ferme le dialogue.

        Auteur : M. Huet
        """
        self.result_code = self.RESTART
        self.accept()

    def _suivant(self):
        """
        Sélectionne l'action Niveau suivant et ferme le dialogue.

        Auteur : G. Choimet
        """
        self.result_code = self.NEXT
        self.accept()


# ---------------------------------------------------------------------------
# Canvas de jeu
# ---------------------------------------------------------------------------

class GameCanvas(QWidget):
    """
    Widget PyQt5 responsable du rendu graphique du plateau Sokoban.

    Utilise les sprites PNG du Kenney Sokoban Pack pour dessiner chaque
    élément du jeu. Si un sprite est absent, bascule sur le rendu procédural.
    Affiche un contour rouge quand un deadlock est détecté.

    Un clic gauche sur une case accessible lance un déplacement animé par BFS :
    le joueur parcourt pas-à-pas le chemin le plus court jusqu'à la cible,
    sans déplacer de caisses.

    Attributs :
        engine           (SokobanEngine) : référence vers le moteur de jeu
        deadlock_warning (bool)          : True → bordure d'avertissement rouge
        _sprites         (dict)          : cache de classe des QPixmap chargés
        _bfs_chemin      (list)          : file de directions (dr, dc) en cours
        _bfs_timer       (QTimer)        : minuterie animant le déplacement BFS

    Auteur : M. Huet
    """

    _sprites: dict = {}  # cache partagé entre toutes les instances

    mouvement_effectue = pyqtSignal()  # émis après chaque pas BFS

    def __init__(self, engine):
        """
        Initialise le canvas, charge les sprites et calcule la taille du widget.

        Auteur : M. Huet
        """
        super().__init__()
        self.engine           = engine
        self.deadlock_warning = False
        if not GameCanvas._sprites:
            GameCanvas._sprites = _charger_sprites()
        self._bfs_chemin  = []
        self._bfs_timer   = QTimer(self)
        self._bfs_timer.setInterval(80)
        self._bfs_timer.timeout.connect(self._step_bfs)
        self._player_dir  = 'down'   # orientation courante du sprite joueur
        self._update_size()

    def _px(self, key):
        """
        Retourne le QPixmap associé à la clé, ou None si absent.

        Auteur : G. Choimet
        """
        return GameCanvas._sprites.get(key)

    def _update_size(self):
        """
        Recalcule et applique la taille du widget en pixels selon le niveau.

        Auteur : M. Huet
        """
        if not self.engine.walls and not self.engine.boxes:
            return
        all_r = [r for r, _ in self.engine.walls | self.engine.goals]
        all_r += [b.r for b in self.engine.boxes]
        all_c = [c for _, c in self.engine.walls | self.engine.goals]
        all_c += [b.c for b in self.engine.boxes]
        if self.engine.player:
            all_r.append(self.engine.player.r)
            all_c.append(self.engine.player.c)
        self.setFixedSize((max(all_c) + 1) * TILE, (max(all_r) + 1) * TILE)

    def _draw_tile(self, p, key, x, y, fallback):
        """
        Dessine le sprite identifié par key en (x, y).
        Si le sprite est absent, appelle la fonction fallback(p, x, y).

        Auteur : G. Choimet
        """
        px = self._px(key)
        if px:
            p.drawPixmap(x, y, px)
        else:
            fallback(p, x, y)

    # ------------------------------------------------------------------
    # Déplacement BFS au clic
    # ------------------------------------------------------------------

    def mousePressEvent(self, event):
        """
        Convertit un clic gauche en déplacement BFS vers la case visée.

        Calcule la case (r, c) correspondant au pixel cliqué, demande
        au moteur le chemin BFS, puis démarre le timer d'animation.
        Sans effet si la case est inaccessible ou si aucun niveau n'est chargé.

        Auteur : M. Huet
        """
        if event.button() != Qt.LeftButton or self.engine.player is None:
            return
        c = event.x() // TILE
        r = event.y() // TILE
        chemin = self.engine.bfs_chemin_joueur(r, c)
        if chemin:
            self._bfs_chemin = chemin
            self._bfs_timer.start()

    def _step_bfs(self):
        """
        Exécute un pas du chemin BFS puis émet mouvement_effectue.

        Appelé automatiquement par _bfs_timer toutes les 80 ms.
        Arrête le timer dès que le chemin est épuisé.

        Auteur : G. Choimet
        """
        if not self._bfs_chemin:
            self._bfs_timer.stop()
            return
        dr, dc = self._bfs_chemin.pop(0)
        self._player_dir = _DIR_NAME.get((dr, dc), self._player_dir)
        self.engine.try_move(dr, dc)
        self.update()
        self.mouvement_effectue.emit()
        if not self._bfs_chemin:
            self._bfs_timer.stop()

    def annuler_bfs(self):
        """
        Interrompt un déplacement BFS en cours.

        Appelé lors d'un appui sur une touche pour redonner le contrôle
        immédiat au joueur.

        Auteur : M. Huet
        """
        self._bfs_timer.stop()
        self._bfs_chemin = []

    def paintEvent(self, _):
        """
        Redessine l'intégralité du plateau à chaque rafraîchissement.

        Auteur : G. Choimet
        """
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.fillRect(self.rect(), QColor(BG))

        all_pos = (set(self.engine.walls) | self.engine.goals
                   | {(b.r, b.c) for b in self.engine.boxes})
        if self.engine.player:
            all_pos.add((self.engine.player.r, self.engine.player.c))

        max_r = max(r for r, _ in all_pos) + 1
        max_c = max(c for _, c in all_pos) + 1

        # Sol en damier : floor_0 si (r+c) pair, floor_1 sinon
        for r in range(max_r):
            for c in range(max_c):
                if (r, c) not in self.engine.walls:
                    key = 'floor_0' if (r + c) % 2 == 0 else 'floor_1'
                    self._draw_tile(p, key, c * TILE, r * TILE, _draw_floor_proc)

        # Murs
        for r, c in self.engine.walls:
            self._draw_tile(p, 'wall', c * TILE, r * TILE, _draw_wall_proc)

        # Goals sans caisse dessus
        box_pos = {(b.r, b.c) for b in self.engine.boxes}
        for r, c in self.engine.goals:
            if (r, c) not in box_pos:
                self._draw_tile(p, 'target', c * TILE, r * TILE, _draw_goal_proc)

        # Caisses
        for b in self.engine.boxes:
            on_goal = (b.r, b.c) in self.engine.goals
            key = 'crate_ok' if on_goal else 'crate'
            fallback = lambda p, x, y, og=on_goal: _draw_box_proc(p, x, y, og)
            self._draw_tile(p, key, b.c * TILE, b.r * TILE, fallback)

        # Joueur — sprite orienté selon la dernière direction de déplacement
        if self.engine.player:
            pr, pc = self.engine.player.r, self.engine.player.c
            player_key = f'player_{self._player_dir}'
            self._draw_tile(p, player_key, pc * TILE, pr * TILE, _draw_player_proc)

        # Bordure épaisse toujours visible : rouge en deadlock, noire sinon
        border_col = DANGER if self.deadlock_warning else BORDER
        border_w   = 4      if self.deadlock_warning else 3
        p.setPen(QPen(QColor(border_col), border_w))
        p.drawRect(1, 1, self.width() - 2, self.height() - 2)

        p.end()


# ---------------------------------------------------------------------------
# Fenêtre principale
# ---------------------------------------------------------------------------

class SokobanApp(QWidget):
    """
    Fenêtre principale de l'application Sokoban.

    Gère l'interface utilisateur (en-tête logo, HUD, canvas), la saisie
    clavier et les interactions avec SokobanEngine.
    Connaît la liste de tous les niveaux du dossier pour permettre la
    navigation "Niveau suivant" depuis la boîte de victoire.

    Attributs :
        filename     (str)           : chemin du fichier de niveau courant
        engine       (SokobanEngine) : moteur de jeu
        canvas       (GameCanvas)    : widget de dessin du plateau
        label_moves  (QLabel)        : compteur de mouvements affiché
        label_pushes (QLabel)        : compteur de poussées affiché
        label_status (QLabel)        : statut (ex. avertissement deadlock)
        _all_levels  (list[str])     : liste triée des fichiers .xsb du dossier
        _level_idx   (int)           : index du niveau courant dans _all_levels

    Auteur : M. Huet
    """

    def __init__(self, filename):
        """
        Initialise l'application, charge le niveau et construit l'interface.
        Calcule également la liste de tous les niveaux du même dossier.

        Auteur : M. Huet
        """
        super().__init__()
        self.filename = filename
        self.engine   = SokobanEngine()
        if not self.engine.charger_niveau(filename):
            print(f"Erreur : impossible de charger {filename}")
            sys.exit(1)

        dossier = os.path.dirname(os.path.abspath(filename))
        self._all_levels = sorted(
            glob.glob(os.path.join(dossier, '*.xsb')),
            key=lambda p: [int(t) if t.isdigit() else t.lower()
                           for t in re.split(r'(\d+)', os.path.basename(p))]
        )
        abs_fn = os.path.abspath(filename)
        self._level_idx = next(
            (i for i, p in enumerate(self._all_levels)
             if os.path.abspath(p) == abs_fn),
            0
        )

        self.sfx = SFX(_SOUNDS_DIR)
        self._best_pushes    = None   # optimal push count pré-calculé par A*
        self._solved_by_algo = False  # True si la solution courante a été jouée par le solveur
        self._solve_token    = 0      # jeton anti-collision pour le thread de pré-calcul
        self._init_ui()
        self._precomputer_solution()

    def _init_ui(self):
        """
        Construit tous les éléments de l'interface graphique.

        Le canvas est créé en premier pour déclencher le chargement des
        sprites (nécessaire avant de construire l'en-tête qui les affiche).
        Ordre vertical : en-tête logo → barre HUD → canvas.

        Auteur : G. Choimet
        """
        root = QVBoxLayout()
        root.setContentsMargins(0, 4, 0, 4)
        root.setSpacing(4)
        self.setLayout(root)

        # Canvas créé en premier pour charger les sprites
        self.canvas = GameCanvas(self.engine)
        self.canvas.mouvement_effectue.connect(self._after_bfs_step)

        # En-tête : logo joueur + titre + sous-titre
        root.addLayout(self._entete())

        # Barre HUD
        bar = QHBoxLayout()
        self.label_niveau = QLabel("Niveau —")
        self.label_moves  = QLabel("Mouvements : 0")
        self.label_pushes = QLabel("Poussées : 0")
        self.label_status = QLabel("")
        hint = QLabel("Clic=Aller  R=Restart  U=Undo  Y=Redo  M=Menu")
        hint.setAlignment(Qt.AlignRight)

        font = QFont("Monospace", FS_BODY, QFont.Bold)
        for lbl in (self.label_niveau, self.label_moves, self.label_pushes, hint):
            lbl.setFont(font)
            lbl.setStyleSheet(f"color: {TEXT}; padding: 0 8px;")
        self.label_niveau.setStyleSheet(
            f"color: {PRIMARY}; padding: 0 8px; font-weight: bold;"
        )

        self._btn_resoudre = QPushButton("Résoudre")
        self._btn_resoudre.setFont(QFont("Monospace", FS_BODY, QFont.Bold))
        self._btn_resoudre.setFocusPolicy(Qt.NoFocus)
        self._btn_resoudre.setStyleSheet(f"""
            QPushButton {{
                background: {SECONDARY}; color: {TEXT};
                border: 3px solid {BORDER}; border-radius: 8px;
                padding: 4px 14px;
            }}
            QPushButton:hover {{ background: {SECONDARY_HVR}; }}
            QPushButton:disabled {{
                background: {BTN_DISABLED_BG}; color: {BTN_DISABLED_FG};
                border-color: {BTN_DISABLED_FG};
            }}
        """)
        self._btn_resoudre.clicked.connect(self._lancer_resolution)

        bar.addWidget(self.label_niveau)
        bar.addWidget(self.label_moves)
        bar.addWidget(self.label_pushes)
        bar.addWidget(self.label_status)
        bar.addStretch()
        bar.addWidget(self._btn_resoudre)
        bar.addWidget(hint)
        root.addLayout(bar)

        # Canvas centré horizontalement
        canvas_row = QHBoxLayout()
        canvas_row.addStretch()
        canvas_row.addWidget(self.canvas)
        canvas_row.addStretch()
        root.addLayout(canvas_row)

        self.setStyleSheet(f"background-color: {BG_DEEP}; font-family: monospace;")
        self.setWindowTitle("SOKOBAN")
        self.setFocusPolicy(Qt.StrongFocus)
        self._update_hud()
        self.adjustSize()
        self.show()
        self.setFocus()

    def _entete(self):
        """
        Construit la barre d'en-tête : titre "SOKOBAN" centré.

        Auteur : M. Huet
        """
        bar = QHBoxLayout()
        bar.setAlignment(Qt.AlignCenter)
        bar.setContentsMargins(0, 8, 0, 2)

        lbl_nom = QLabel("SOKOBAN")
        lbl_nom.setAlignment(Qt.AlignCenter)
        lbl_nom.setFont(QFont("Monospace", FS_H1 + 6, QFont.Bold))
        lbl_nom.setStyleSheet(f"color: {PRIMARY}; letter-spacing: 4px;")
        bar.addWidget(lbl_nom)

        return bar

    def _update_hud(self):
        """
        Met à jour les labels d'information et l'avertissement de deadlock.

        Auteur : G. Choimet
        """
        m = re.search(r'\d+', os.path.basename(self.filename))
        self.label_niveau.setText(f"Niveau {m.group()}" if m else
                                  os.path.splitext(os.path.basename(self.filename))[0])
        self.label_moves.setText(f"Mouvements : {self.engine.moves}")
        self.label_pushes.setText(f"Poussées : {self.engine.pushes}")

        deadlock = self.engine.has_deadlock()
        self.canvas.deadlock_warning = deadlock
        if deadlock:
            self.label_status.setText("⚠ DEADLOCK !")
            self.label_status.setStyleSheet(f"""
                color: white; background: {DANGER_HUD};
                border: 3px solid {BORDER}; border-radius: 8px;
                padding: 4px 10px; font-weight: bold;
            """)
        else:
            self.label_status.setText("")
            self.label_status.setStyleSheet("background: transparent; border: none; padding: 0 8px;")

    def _montrer_victoire(self):
        """
        Affiche WinModal à la fin d'un niveau et traite le choix du joueur.

        Si le joueur choisit "Rejouer" : recharge le niveau courant.
        Si le joueur choisit "Niveau suivant" : charge le niveau suivant
        dans la liste alphabétique, en bouclant sur le premier si nécessaire.

        Auteur : M. Huet
        """
        self.canvas.annuler_bfs()
        m = re.search(r'\d+', os.path.basename(self.filename))
        level_name = (f"Niveau {m.group()}" if m
                      else os.path.splitext(os.path.basename(self.filename))[0])
        best = None if self._solved_by_algo else self._best_pushes
        modal = WinModal(level_name, self.engine.moves, self.engine.pushes,
                         best_pushes=best, parent=self)
        modal.exec_()
        if modal.result_code == WinModal.NEXT:
            self._charger_suivant()
        else:
            self.engine.charger_niveau(self.filename)
            self._solved_by_algo = False
            self.canvas._update_size()
            self.canvas.update()
            self._update_hud()

    def _charger_suivant(self):
        """
        Charge le niveau suivant dans la liste alphabétique des .xsb.
        Boucle sur le premier niveau si le dernier est atteint.

        Auteur : G. Choimet
        """
        if not self._all_levels:
            return
        self._charger_niveau_a((self._level_idx + 1) % len(self._all_levels))

    def _charger_niveau_a(self, idx):
        """
        Charge le niveau à l'index donné dans _all_levels.

        Paramètres :
            idx (int) : index dans la liste _all_levels

        Auteur : M. Huet
        """
        filepath = self._all_levels[idx]
        if self.engine.charger_niveau(filepath):
            self.filename        = filepath
            self._level_idx      = idx
            self._solved_by_algo = False
            self._precomputer_solution()
            self.canvas._update_size()
            self.canvas.update()
            self._update_hud()

    def _precomputer_solution(self):
        """
        Lance le solveur A* en tâche de fond pour pré-calculer le nombre
        optimal de poussées du niveau courant.

        Le résultat est stocké dans self._best_pushes dès que le calcul se
        termine. Un jeton (_solve_token) garantit qu'un résultat obsolète
        (changement de niveau avant la fin du calcul) n'écrase pas le
        résultat du niveau courant.

        Auteur : M. Huet
        """
        self._best_pushes  = None
        self._solve_token += 1
        token    = self._solve_token
        filename = self.filename

        def _worker():
            fresh = SokobanEngine()
            if not fresh.charger_niveau(filename):
                return
            solution = fresh.resoudre(timeout=5.0)
            if solution is None or token != self._solve_token:
                return
            fresh2 = SokobanEngine()
            fresh2.charger_niveau(filename)
            for dr, dc in solution:
                fresh2.try_move(dr, dc)
            if token == self._solve_token:
                self._best_pushes = fresh2.pushes

        threading.Thread(target=_worker, daemon=True).start()

    def _jouer_son(self, moved, pushes_avant):
        """
        Déclenche le bon effet sonore selon le résultat d'un déplacement.

        Règles :
            mouvement bloqué           → wall
            niveau réussi              → win
            caisse poussée sur goal    → place
            caisse poussée hors goal   → push
            déplacement simple         → step

        Paramètres :
            moved       (bool) : True si le déplacement a été accepté
            pushes_avant (int) : compteur de poussées avant le mouvement

        Auteur : G. Choimet
        """
        if not moved:
            self.sfx.play('wall')
        elif self.engine.is_finished():
            self.sfx.play('win')
        elif self.engine.pushes > pushes_avant:
            if any(b.on_goal for b in self.engine.boxes):
                self.sfx.play('place')
            else:
                self.sfx.play('push')
        else:
            self.sfx.play('step')

    def _after_bfs_step(self):
        """
        Met à jour le HUD après chaque pas BFS et détecte la victoire.

        Le BFS ne pousse jamais de caisse (les caisses sont des obstacles
        infranchissables dans bfs_chemin_joueur), donc le son est toujours
        'step', sauf à la victoire.

        Connecté au signal mouvement_effectue du canvas.

        Auteur : M. Huet
        """
        self._update_hud()
        if self.engine.is_finished():
            self.sfx.play('win')
            self._montrer_victoire()
        else:
            self.sfx.play('step')

    def _lancer_resolution(self):
        """
        Lance le solveur A* sur le niveau courant et anime la solution.

        Désactive le bouton et affiche "Calcul…" pendant la recherche
        (≤ 5 secondes). Si une solution est trouvée, la rejoue pas à pas
        via le timer BFS existant (80 ms/pas). Si aucune solution n'est
        trouvée dans le délai, affiche "Trop complexe" puis réactive le bouton.

        Auteur : G. Choimet
        """
        from PyQt5.QtWidgets import QApplication

        self.canvas.annuler_bfs()
        self._btn_resoudre.setEnabled(False)
        self._btn_resoudre.setText("Calcul…")
        QApplication.processEvents()

        solution = self.engine.resoudre(timeout=5.0)

        if solution is None:
            self._btn_resoudre.setText("Trop complexe")
            QTimer.singleShot(2500, self._reinit_btn_resoudre)
        else:
            self._solved_by_algo     = True
            self.canvas._bfs_chemin  = solution
            self.canvas._bfs_timer.start()
            self._btn_resoudre.setText("Résoudre")
            self._btn_resoudre.setEnabled(True)

    def _reinit_btn_resoudre(self):
        """
        Réinitialise le bouton Résoudre après l'affichage d'un message d'échec.

        Auteur : G. Choimet
        """
        self._btn_resoudre.setText("Résoudre")
        self._btn_resoudre.setEnabled(True)

    def keyPressEvent(self, event):
        """
        Gère les événements clavier :
            Flèches → déplacement du joueur (annule le BFS en cours)
            R       → redémarrage du niveau
            U       → annulation (undo)
            Y       → rétablissement (redo)
            M       → sélecteur de niveaux

        Auteur : G. Choimet
        """
        self.canvas.annuler_bfs()
        self._solved_by_algo = False  # toute action manuelle annule le flag solveur
        key = event.key()

        if key == Qt.Key_M:
            from .selecteur import SelecteurNiveau
            dossier = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "niveaux"
            )
            selecteur = SelecteurNiveau(dossier, parent=self)
            selecteur.exec_()
            if selecteur.niveau_choisi:
                if self.engine.charger_niveau(selecteur.niveau_choisi):
                    self.filename = selecteur.niveau_choisi
                    self._precomputer_solution()
                    self.canvas._update_size()
                    self.canvas.update()
                    self._update_hud()
                else:
                    QMessageBox.warning(self, "Erreur",
                                        f"Impossible de charger :\n{selecteur.niveau_choisi}")
            return

        if key == Qt.Key_R:
            self.engine.charger_niveau(self.filename)
            self.canvas._update_size()
            self.canvas.update()
            self._update_hud()
            return

        if key == Qt.Key_U:
            self.engine.undo()
            self.canvas.update()
            self._update_hud()
            self.sfx.play('undo')
            return

        if key == Qt.Key_Y:
            self.engine.redo()
            self.canvas.update()
            self._update_hud()
            self.sfx.play('undo')
            return

        if key in DIRECTIONS:
            dr, dc = DIRECTIONS[key]
            self.canvas._player_dir = _DIR_NAME.get((dr, dc), self.canvas._player_dir)
            pushes_avant = self.engine.pushes
            moved = self.engine.try_move(dr, dc)
            self._jouer_son(moved, pushes_avant)
            if moved:
                self.canvas.update()
                self._update_hud()
                if self.engine.is_finished():
                    self._montrer_victoire()
