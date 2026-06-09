"""
Module Niveau — chargement des fichiers de niveaux au format XSB.

Format XSB :
    '#' = mur       ' ' = sol vide   '@' = joueur
    '+' = joueur sur goal            '$' = caisse
    '*' = caisse sur goal            '.' = goal

Auteur : G. Choimet
"""

import os
from .config import WALL, GOAL, PLAYER, BOX, BOX_ON_GOAL, PLAYER_ON_GOAL


class Niveau:
    """
    Représente un niveau Sokoban chargé depuis un fichier XSB.

    Stocke les données statiques du niveau (murs, goals, positions
    initiales) séparément de l'état dynamique du jeu géré par SokobanEngine.

    Composition : un SokobanEngine contient un Niveau.

    Attributs :
        filepath             (str)   : chemin du fichier XSB
        walls                (set)   : positions des murs {(r, c), ...}
        goals                (set)   : positions des goals {(r, c), ...}
        boxes_initiales      (list)  : positions initiales des caisses [(r, c), ...]
        pos_initiale_joueur  (tuple) : position initiale du joueur (r, c)
        rows                 (int)   : nombre de lignes du niveau
        cols                 (int)   : nombre de colonnes du niveau

    Auteur : G. Choimet
    """

    def __init__(self, filepath):
        """
        Initialise un niveau avec le chemin du fichier XSB.
        Le fichier n'est pas encore lu — appeler charger() ensuite.

        Auteur : M. Huet
        """
        self.filepath            = filepath
        self.walls               = set()
        self.goals               = set()
        self.boxes_initiales     = []
        self.pos_initiale_joueur = None
        self.rows                = 0
        self.cols                = 0

    def charger(self):
        """
        Lit et parse le fichier XSB. Remplit walls, goals, boxes_initiales
        et pos_initiale_joueur.

        Retourne True si le chargement est valide (joueur présent),
        False sinon (fichier absent ou niveau sans joueur).

        Auteur : M. Huet
        """
        if not os.path.exists(self.filepath):
            return False

        self.walls.clear()
        self.goals.clear()
        self.boxes_initiales     = []
        self.pos_initiale_joueur = None
        max_c = 0

        with open(self.filepath, 'r', encoding='utf-8') as f:
            for r, line in enumerate(f):
                self.rows = r + 1
                for c, char in enumerate(line.strip('\n')):
                    max_c = max(max_c, c + 1)
                    if char == WALL:
                        self.walls.add((r, c))
                    elif char == GOAL:
                        self.goals.add((r, c))
                    elif char == PLAYER:
                        self.pos_initiale_joueur = (r, c)
                    elif char == BOX:
                        self.boxes_initiales.append((r, c))
                    elif char == BOX_ON_GOAL:
                        self.goals.add((r, c))
                        self.boxes_initiales.append((r, c))
                    elif char == PLAYER_ON_GOAL:
                        self.goals.add((r, c))
                        self.pos_initiale_joueur = (r, c)

        self.cols = max_c
        return self.pos_initiale_joueur is not None

    def est_valide(self):
        """
        Vérifie la cohérence du niveau : joueur présent et autant de caisses
        que de goals.

        Auteur : G. Choimet
        """
        return (
            self.pos_initiale_joueur is not None
            and len(self.boxes_initiales) == len(self.goals)
        )
