"""
Module Engine — logique de jeu Sokoban.

Contient SokobanEngine qui orchestre :
    - les règles de déplacement et de poussée
    - le pattern Memento via Historique (undo / redo)
    - la détection de deadlock par algorithme récursif (freeze-deadlock)
    - le BFS de déplacement du joueur (intégré au clic dans l'interface)

Auteur : M. Huet
"""

from collections import deque

from .models     import Player, Box
from .historique import Historique
from .niveau     import Niveau


class SokobanEngine:
    """
    Moteur de jeu Sokoban — gère l'état dynamique d'une partie.

    Applique les règles du jeu (déplacement, poussée, victoire) et
    délègue la gestion des états au pattern Memento (classe Historique).

    Composition :
        niveau      (Niveau)     : données statiques du niveau chargé
        historique  (Historique) : gestionnaire Memento pour undo/redo
        player      (Player)     : position courante du joueur
        boxes       (list[Box])  : liste des caisses actives

    Attributs :
        niveau      (Niveau)     : niveau courant
        walls       (set)        : positions des murs {(r, c)}
        goals       (set)        : positions des goals {(r, c)}
        boxes       (list[Box])  : caisses actives
        player      (Player)     : joueur actif
        historique  (Historique) : pile undo / pile redo
        moves       (int)        : nombre de déplacements effectués
        pushes      (int)        : nombre de poussées effectuées

    Auteur : M. Huet
    """

    def __init__(self):
        """
        Initialise un moteur vide (aucun niveau chargé).

        Auteur : G. Choimet
        """
        self.niveau       = None
        self.walls        = set()
        self.goals        = set()
        self.boxes        = []
        self.player       = None
        self.historique   = Historique()
        self.moves        = 0
        self.pushes       = 0
        self.dead_squares = set()   # cases mortes statiques (calculées au chargement)

    # ------------------------------------------------------------------
    # Chargement
    # ------------------------------------------------------------------

    def charger_niveau(self, filepath):
        """
        Charge un niveau depuis un fichier XSB via la classe Niveau.
        Réinitialise entièrement l'état de la partie.
        Retourne True si le chargement réussit, False sinon.

        Auteur : M. Huet
        """
        self.niveau = Niveau(filepath)
        if not self.niveau.charger():
            return False

        self.walls  = self.niveau.walls
        self.goals  = self.niveau.goals
        self.boxes  = [Box(r, c, i)
                       for i, (r, c) in enumerate(self.niveau.boxes_initiales)]
        pr, pc      = self.niveau.pos_initiale_joueur
        self.player = Player(pr, pc)
        self.historique.reinitialiser()
        self.moves  = 0
        self.pushes = 0
        self._mettre_a_jour_on_goal()
        self._calculer_cases_mortes()
        return True

    # ------------------------------------------------------------------
    # Helpers internes
    # ------------------------------------------------------------------

    def _box_at(self, r, c):
        """
        Retourne la caisse présente en (r, c), ou None si aucune.

        Auteur : G. Choimet
        """
        return next((b for b in self.boxes if b.r == r and b.c == c), None)

    def _mettre_a_jour_on_goal(self):
        """
        Met à jour l'attribut on_goal de chaque caisse et du joueur
        en fonction de leur position courante par rapport aux goals.

        Auteur : M. Huet
        """
        for b in self.boxes:
            b.on_goal = (b.r, b.c) in self.goals
        if self.player:
            self.player.on_goal = (self.player.r, self.player.c) in self.goals

    def _etat_courant(self):
        """
        Capture l'état courant du jeu dans un dictionnaire (snapshot Memento).
        Ce snapshot sera stocké dans Historique avant chaque mouvement.

        Auteur : G. Choimet
        """
        return {
            'player': (self.player.r, self.player.c),
            'boxes' : [(b.r, b.c) for b in self.boxes],
            'moves' : self.moves,
            'pushes': self.pushes,
        }

    def _restaurer_etat(self, etat):
        """
        Restaure le jeu depuis un snapshot Memento (positions + compteurs).

        Auteur : M. Huet
        """
        self.player.move_to(*etat['player'])
        for i, pos in enumerate(etat['boxes']):
            self.boxes[i].move_to(*pos)
        self.moves  = etat['moves']
        self.pushes = etat['pushes']
        self._mettre_a_jour_on_goal()

    def _calculer_cases_mortes(self):
        """
        Pré-calcule les cases mortes statiques du niveau courant.

        Une case est VIVANTE si une caisse placée là peut atteindre un goal
        par une séquence de poussées valides (en considérant uniquement les
        murs, sans tenir compte des autres caisses ni du joueur).

        Algorithme : BFS inverse depuis les goals.
        Pour chaque case vivante (r, c) et direction (dr, dc), la case
        (r-dr, c-dc) est aussi vivante si :
            - elle n'est pas un mur (case d'arrivée valide pour la caisse)
            - (r-2*dr, c-2*dc) n'est pas un mur (position du joueur avant la poussée)

        Toutes les cases non-mur non vivantes deviennent dead_squares.
        Poussée d'une caisse vers une dead_square → deadlock garanti.

        Auteur : M. Huet
        """
        vivantes = set(self.goals)
        queue = deque(self.goals)

        while queue:
            r, c = queue.popleft()
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                prev_box    = (r - dr,      c - dc)       # d'où venait la caisse
                player_from = (r - 2*dr,   c - 2*dc)     # position du joueur avant la poussée
                if prev_box    in self.walls:
                    continue
                if player_from in self.walls:
                    continue
                if prev_box not in vivantes:
                    vivantes.add(prev_box)
                    queue.append(prev_box)

        # Dead squares = cases libres non vivantes (dans les limites du niveau)
        self.dead_squares = {
            (r, c)
            for r in range(self.niveau.rows)
            for c in range(self.niveau.cols)
            if (r, c) not in self.walls and (r, c) not in vivantes
        }

    # ------------------------------------------------------------------
    # Déplacements
    # ------------------------------------------------------------------

    def try_move(self, dr, dc):
        """
        Tente de déplacer le joueur d'un pas dans la direction (dr, dc).

        Règles appliquées :
            - Mouvement bloqué si la case cible est un mur.
            - Si la case cible contient une caisse, tentative de poussée :
              la case derrière la caisse doit être libre (ni mur ni caisse).
            - L'état est sauvegardé dans Historique avant chaque mouvement
              valide (pattern Memento).

        Retourne True si le déplacement est effectué, False sinon.

        Auteur : M. Huet
        """
        if self.player is None:
            return False

        nr, nc = self.player.r + dr, self.player.c + dc

        if (nr, nc) in self.walls:
            return False

        target_box = self._box_at(nr, nc)
        if target_box:
            # Vérification que la poussée est possible
            nnr, nnc = nr + dr, nc + dc
            if (nnr, nnc) in self.walls or self._box_at(nnr, nnc):
                return False
            self.historique.sauvegarder(self._etat_courant())
            target_box.move_to(nnr, nnc)
            self.pushes += 1
        else:
            self.historique.sauvegarder(self._etat_courant())

        self.player.move_to(nr, nc)
        self.moves += 1
        self._mettre_a_jour_on_goal()
        return True

    def undo(self):
        """
        Annule le dernier mouvement via Historique (undo).
        Sans effet si l'historique est vide.

        Auteur : G. Choimet
        """
        if self.player is None:
            return
        etat = self.historique.annuler(self._etat_courant())
        if etat:
            self._restaurer_etat(etat)

    def redo(self):
        """
        Rétablit le dernier coup annulé via Historique (redo).
        Sans effet si la pile de rétablissement est vide.

        Auteur : M. Huet
        """
        if self.player is None:
            return
        etat = self.historique.retablir(self._etat_courant())
        if etat:
            self._restaurer_etat(etat)

    def is_finished(self):
        """
        Retourne True si toutes les caisses recouvrent tous les goals.

        Auteur : G. Choimet
        """
        box_positions = {(b.r, b.c) for b in self.boxes}
        return self.goals.issubset(box_positions)

    # ------------------------------------------------------------------
    # Détection de deadlock — figure imposée : fonction récursive
    # ------------------------------------------------------------------

    def is_deadlock(self, r, c, visited=None):
        """
        Détecte récursivement si une caisse en (r, c) est en situation de
        deadlock (algorithme de freeze-deadlock).

        Principe : une caisse est "gelée" si elle est bloquée à la fois
        horizontalement et verticalement. Le blocage peut être causé par
        un mur ou par une autre caisse elle-même gelée (détection récursive).
        Un ensemble de caisses mutuellement gelées forme un cycle détecté
        par le paramètre visited.

        Cas de base :
            - (r, c) déjà visité → True  (cycle = blocage mutuel confirmé)
            - (r, c) est un goal → False (caisse correctement placée)

        Cas récursifs :
            - Si bloqué verticalement par murs ou caisse gelée, vérifier
              l'axe horizontal de la même façon.
            - Deadlock ↔ bloqué dans les deux axes simultanément.

        Paramètres :
            r, c    (int)      : position de la caisse à tester
            visited (set|None) : cases déjà testées dans l'appel courant

        Retourne True si deadlock, False sinon.

        Auteur : M. Huet
        """
        if visited is None:
            visited = set()

        if (r, c) in visited:
            return True        # cycle → blocage mutuel confirmé
        visited.add((r, c))

        if (r, c) in self.goals:
            return False       # caisse sur goal → pas de deadlock

        # --- Axe vertical ---
        bloque_v = (r - 1, c) in self.walls or (r + 1, c) in self.walls
        if not bloque_v:
            for vr in (r - 1, r + 1):
                if self._box_at(vr, c) and self.is_deadlock(vr, c, visited):
                    bloque_v = True
                    break

        if not bloque_v:
            return False       # peut bouger verticalement → pas de deadlock

        # --- Axe horizontal (testé uniquement si bloqué verticalement) ---
        bloque_h = (r, c - 1) in self.walls or (r, c + 1) in self.walls
        if not bloque_h:
            for hc in (c - 1, c + 1):
                if self._box_at(r, hc) and self.is_deadlock(r, hc, visited):
                    bloque_h = True
                    break

        return bloque_h        # True ↔ bloqué dans les deux axes

    def has_deadlock(self):
        """
        Retourne True si au moins une caisse non placée sur un goal
        est en situation de deadlock.

        Auteur : G. Choimet
        """
        return any(
            self.is_deadlock(b.r, b.c)
            for b in self.boxes
            if not b.on_goal
        )

    def _is_deadlock_on(self, r, c, box_set, visited=None):
        """
        Variante de is_deadlock() opérant sur un ensemble de caisses
        arbitraire (frozenset) plutôt que sur self.boxes.

        Utilisée par le solveur A* pour tester des états hypothétiques
        sans modifier l'état courant du jeu.

        Paramètres :
            r, c    (int)       : position de la caisse à tester
            box_set (frozenset) : positions de toutes les caisses de l'état
            visited (set|None)  : cases déjà testées (anti-cycle)

        Auteur : M. Huet
        """
        if visited is None:
            visited = set()
        if (r, c) in visited:
            return True
        visited.add((r, c))
        if (r, c) in self.goals:
            return False

        bloque_v = (r - 1, c) in self.walls or (r + 1, c) in self.walls
        if not bloque_v:
            for vr in (r - 1, r + 1):
                if (vr, c) in box_set and self._is_deadlock_on(vr, c, box_set, visited):
                    bloque_v = True
                    break

        if not bloque_v:
            return False

        bloque_h = (r, c - 1) in self.walls or (r, c + 1) in self.walls
        if not bloque_h:
            for hc in (c - 1, c + 1):
                if (r, hc) in box_set and self._is_deadlock_on(r, hc, box_set, visited):
                    bloque_h = True
                    break

        return bloque_h

    # ------------------------------------------------------------------
    # BFS — chemin le plus court du joueur (prévu interface V2)
    # ------------------------------------------------------------------

    def bfs_chemin_joueur(self, cible_r, cible_c):
        """
        Calcule le chemin le plus court pour que le joueur atteigne
        (cible_r, cible_c) sans déplacer de caisses, via un parcours
        en largeur (BFS — Breadth-First Search).

        Les caisses sont traitées comme des obstacles infranchissables.
        Cette méthode est destinée à l'aide au joueur (V2).

        Retourne :
            list[(dr, dc)] : suite de pas menant à la cible
            []             : si le joueur est déjà sur la cible
            None           : si la cible est inaccessible

        Auteur : M. Huet
        """
        if self.player is None:
            return None

        start  = (self.player.r, self.player.c)
        target = (cible_r, cible_c)

        if start == target:
            return []

        box_positions = {(b.r, b.c) for b in self.boxes}
        queue   = deque([(start, [])])
        visited = {start}

        while queue:
            (r, c), chemin = queue.popleft()
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if (nr, nc) in visited:
                    continue
                if (nr, nc) in self.walls or (nr, nc) in box_positions:
                    continue
                nouveau_chemin = chemin + [(dr, dc)]
                if (nr, nc) == target:
                    return nouveau_chemin
                visited.add((nr, nc))
                queue.append(((nr, nc), nouveau_chemin))

        return None

    # ------------------------------------------------------------------
    # Solveur A* — résolution automatique du niveau
    # ------------------------------------------------------------------

    def _accessibles(self, player_pos, box_set):
        """
        Retourne l'ensemble des cases atteignables par le joueur depuis
        player_pos sans déplacer les caisses (BFS interne au solveur).

        Paramètres :
            player_pos (tuple)     : position de départ (r, c)
            box_set    (frozenset) : positions des caisses (obstacles)

        Auteur : M. Huet
        """
        reachable = set()
        queue = deque([player_pos])
        reachable.add(player_pos)
        while queue:
            r, c = queue.popleft()
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if (nr, nc) not in reachable and (nr, nc) not in self.walls \
                        and (nr, nc) not in box_set:
                    reachable.add((nr, nc))
                    queue.append((nr, nc))
        return reachable

    def _bfs_path_entre(self, start, end, box_set):
        """
        Calcule un chemin BFS de start à end en évitant murs et box_set.
        Retourne list[(dr, dc)] ou None si inaccessible.

        Paramètres :
            start   (tuple)     : position de départ (r, c)
            end     (tuple)     : position cible (r, c)
            box_set (frozenset) : positions des caisses (obstacles)

        Auteur : M. Huet
        """
        if start == end:
            return []
        queue = deque([(start, [])])
        visited = {start}
        while queue:
            (r, c), path = queue.popleft()
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = r + dr, c + dc
                if (nr, nc) in visited or (nr, nc) in self.walls \
                        or (nr, nc) in box_set:
                    continue
                new_path = path + [(dr, dc)]
                if (nr, nc) == end:
                    return new_path
                visited.add((nr, nc))
                queue.append(((nr, nc), new_path))
        return None

    def resoudre(self, timeout=5.0):
        """
        Résout le niveau courant par A* (A-star search) avec trois niveaux
        d'élagage :

        1. Cases mortes statiques (dead_squares) : pré-calculées au chargement,
           O(1) par push candidat.
        2. Freeze-deadlock dynamique (_is_deadlock_on) : détecte les blocages
           mutuels entre caisses dans l'état hypothétique, après la poussée.
        3. Normalisation par zone accessible : deux configurations où les
           caisses sont identiques et le joueur est dans la même zone connexe
           sont fusionnées en un seul état (clé = position canonique + caisses).
           Réduit le nombre d'états d'un facteur ≈ cases libres.

        Le chemin est reconstruit en utilisant la position réelle du joueur
        (pas la canonique), garantissant que chaque move est rejouable
        directement via try_move().

        Retourne :
            list[(dr, dc)] : suite de mouvements (marche + poussées)
                             applicables via try_move() depuis l'état courant
            None           : si aucune solution n'est trouvée dans le délai

        Paramètres :
            timeout (float) : durée maximale de recherche en secondes

        Auteur : M. Huet
        """
        import heapq
        import time

        if self.player is None or not self.goals:
            return None

        t0 = time.time()
        goals_fs = frozenset(self.goals)

        def heuristique(boxes):
            return sum(
                min(abs(br - gr) + abs(bc - gc) for gr, gc in self.goals)
                for br, bc in boxes
                if (br, bc) not in self.goals
            )

        boxes0  = frozenset((b.r, b.c) for b in self.boxes)
        player0 = (self.player.r, self.player.c)
        acc0    = self._accessibles(player0, boxes0)
        if not acc0:
            return None
        canon0  = min(acc0)

        # Clé de visite : (position_canonique, caisses).
        # La position canonique = min de la zone accessible du joueur.
        # Deux états avec les mêmes caisses et le joueur dans la même zone
        # sont équivalents → on ne visite chaque clé qu'une fois.
        # Le tas stocke aussi la position RÉELLE du joueur pour construire
        # les chemins de marche corrects.
        visited = {(canon0, boxes0): 0}
        ctr = 0
        heap = [(heuristique(boxes0), 0, ctr, (canon0, boxes0), player0, [])]

        while heap:
            if time.time() - t0 > timeout:
                return None

            _, g, _, (canon, boxes), pp, path = heapq.heappop(heap)

            if visited.get((canon, boxes), float('inf')) < g:
                continue

            if boxes == goals_fs:
                return path

            acc = self._accessibles(pp, boxes)

            for br, bc in boxes:
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    push_from = (br - dr, bc - dc)
                    push_to   = (br + dr, bc + dc)
                    r2, c2    = push_to

                    if push_from not in acc:
                        continue
                    if push_to in self.walls or push_to in boxes:
                        continue

                    # Élagage 1 : case morte statique
                    if push_to in self.dead_squares:
                        continue

                    new_boxes = (boxes - {(br, bc)}) | {push_to}

                    # Élagage 2 : freeze-deadlock dynamique
                    if (r2, c2) not in self.goals \
                            and self._is_deadlock_on(r2, c2, new_boxes):
                        continue

                    # Chemin de marche depuis la position RÉELLE du joueur
                    walk = self._bfs_path_entre(pp, push_from, boxes)
                    if walk is None:
                        continue

                    new_player = (br, bc)
                    new_acc    = self._accessibles(new_player, new_boxes)
                    if not new_acc:
                        continue
                    new_canon  = min(new_acc)
                    new_key    = (new_canon, new_boxes)
                    new_g      = g + 1  # coût = nombre de poussées uniquement

                    if new_g >= visited.get(new_key, float('inf')):
                        continue

                    visited[new_key] = new_g
                    ctr += 1
                    heapq.heappush(heap, (
                        new_g + heuristique(new_boxes),
                        new_g, ctr,
                        new_key,
                        new_player,
                        path + walk + [(dr, dc)],
                    ))

        return None
