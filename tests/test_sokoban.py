"""
Tests unitaires du jeu Sokoban.

Méthodes testées (≥ 2 cas chacune) :
    try_move         — collisions, poussée, compteurs
    undo / redo      — restauration positions et compteurs, pile vide
    is_finished      — victoire, état initial
    charger_niveau   — fichier valide/invalide, symboles XSB
    is_deadlock      — coin mur, caisse sur goal, espace ouvert
    bfs_chemin_joueur — longueur, obstacle caisse, cible inaccessible

Auteur : M. Huet et G. Choimet
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.engine import SokobanEngine


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_engine(level_str):
    """
    Crée un SokobanEngine chargé depuis une chaîne de niveau (fichier temporaire).

    Auteur : M. Huet et G. Choimet
    """
    engine = SokobanEngine()
    with tempfile.NamedTemporaryFile(
            mode='w', suffix='.xsb', delete=False, encoding='utf-8') as f:
        f.write(level_str)
        path = f.name
    engine.charger_niveau(path)
    os.unlink(path)
    return engine


# ---------------------------------------------------------------------------
# Collisions et déplacements (try_move)
# ---------------------------------------------------------------------------

class TestCollisions(unittest.TestCase):
    """
    Tests des règles de collision : murs, caisses, chaînes de caisses.

    Auteur : M. Huet et G. Choimet
    """

    def setUp(self):
        """
        Niveau de base : #####  /  #@$.#  /  #####

        Auteur : M. Huet et G. Choimet
        """
        self.engine = make_engine("#####\n#@$.#\n#####")

    def test_wall_collision(self):
        """
        Le joueur ne traverse pas les murs — position inchangée.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(-1, 0)
        self.assertEqual(self.engine.player.r, 1)

    def test_box_blocked_by_wall(self):
        """
        Une caisse ne peut pas être poussée contre un mur — mouvement refusé.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)           # joueur pousse la caisse → col 3
        result = self.engine.try_move(0, 1)  # tente de pousser contre le mur
        self.assertFalse(result)
        self.assertEqual(self.engine.boxes[0].c, 3)

    def test_box_blocked_by_box(self):
        """
        Une caisse ne peut pas être poussée contre une autre caisse.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@$$#\n#####")
        result = engine.try_move(0, 1)
        self.assertFalse(result)

    def test_box_pushing_moves_box(self):
        """
        Pousser une caisse la déplace d'une case dans la direction.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.assertEqual(self.engine.boxes[0].c, 3)

    def test_player_moves_without_push(self):
        """
        Le joueur se déplace normalement sur une case vide.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@  #\n#####")
        engine.try_move(0, 1)
        self.assertEqual(engine.player.c, 2)

    def test_failed_move_returns_false(self):
        """
        Un mouvement bloqué retourne False.

        Auteur : M. Huet et G. Choimet
        """
        result = self.engine.try_move(-1, 0)  # mur au-dessus
        self.assertFalse(result)


# ---------------------------------------------------------------------------
# Compteurs (try_move)
# ---------------------------------------------------------------------------

class TestCompteurs(unittest.TestCase):
    """
    Tests des compteurs de mouvements et de poussées.

    Auteur : M. Huet et G. Choimet
    """

    def setUp(self):
        """
        Auteur : M. Huet et G. Choimet
        """
        self.engine = make_engine("#####\n#@$.#\n#####")

    def test_move_counter_increments(self):
        """
        Le compteur de mouvements s'incrémente à chaque déplacement valide.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.assertEqual(self.engine.moves, 1)

    def test_push_counter_increments(self):
        """
        Le compteur de poussées s'incrémente uniquement lors d'une poussée.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.assertEqual(self.engine.pushes, 1)

    def test_move_without_push_no_push_count(self):
        """
        Un déplacement sans poussée n'incrémente pas les poussées.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@  #\n#####")
        engine.try_move(0, 1)
        self.assertEqual(engine.moves, 1)
        self.assertEqual(engine.pushes, 0)

    def test_failed_move_no_counter_increment(self):
        """
        Un mouvement bloqué n'incrémente aucun compteur.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(-1, 0)
        self.assertEqual(self.engine.moves, 0)
        self.assertEqual(self.engine.pushes, 0)


# ---------------------------------------------------------------------------
# Undo / Redo (pattern Memento)
# ---------------------------------------------------------------------------

class TestUndoRedo(unittest.TestCase):
    """
    Tests du mécanisme d'annulation et de rétablissement (pattern Memento).

    Auteur : M. Huet et G. Choimet
    """

    def setUp(self):
        """
        Auteur : M. Huet et G. Choimet
        """
        self.engine = make_engine("#####\n#@$.#\n#####")

    def test_undo_restores_positions(self):
        """
        Le undo restaure la position du joueur et des caisses.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.engine.undo()
        self.assertEqual(self.engine.player.c, 1)
        self.assertEqual(self.engine.boxes[0].c, 2)

    def test_undo_restores_counters(self):
        """
        Le undo restaure les compteurs de mouvements et poussées.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.engine.undo()
        self.assertEqual(self.engine.moves, 0)
        self.assertEqual(self.engine.pushes, 0)

    def test_undo_empty_history_no_exception(self):
        """
        Le undo sur historique vide ne lève pas d'exception.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.undo()
        self.assertEqual(self.engine.player.c, 1)

    def test_redo_restores_after_undo(self):
        """
        Le redo rétablit l'état annulé par undo.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.engine.undo()
        self.engine.redo()
        self.assertEqual(self.engine.player.c, 2)
        self.assertEqual(self.engine.boxes[0].c, 3)

    def test_redo_empty_no_exception(self):
        """
        Le redo sans état redo disponible ne lève pas d'exception.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.engine.redo()           # pile redo vide → rien
        self.assertEqual(self.engine.player.c, 2)

    def test_new_move_clears_redo_stack(self):
        """
        Un nouveau coup après undo efface la pile de rétablissement.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("######\n#@$  #\n######")
        engine.try_move(0, 1)
        engine.undo()
        engine.try_move(0, 1)        # nouveau coup → redo effacé
        self.assertFalse(engine.historique.peut_retablir())

    def test_multiple_undo_redo(self):
        """
        Plusieurs undo/redo consécutifs restent cohérents.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#######\n#@$   #\n#######")
        engine.try_move(0, 1)  # move 1
        engine.try_move(0, 1)  # move 2
        engine.undo()
        engine.undo()
        self.assertEqual(engine.player.c, 1)
        engine.redo()
        self.assertEqual(engine.player.c, 2)


# ---------------------------------------------------------------------------
# Condition de victoire (is_finished)
# ---------------------------------------------------------------------------

class TestVictoire(unittest.TestCase):
    """
    Tests de la détection de la condition de victoire.

    Auteur : M. Huet et G. Choimet
    """

    def setUp(self):
        """
        Auteur : M. Huet et G. Choimet
        """
        self.engine = make_engine("#####\n#@$.#\n#####")

    def test_win_when_all_boxes_on_goals(self):
        """
        La victoire est détectée quand toutes les caisses sont sur des goals.

        Auteur : M. Huet et G. Choimet
        """
        self.engine.try_move(0, 1)
        self.assertTrue(self.engine.is_finished())

    def test_not_finished_at_start(self):
        """
        Le jeu n'est pas terminé à l'état initial.

        Auteur : M. Huet et G. Choimet
        """
        self.assertFalse(self.engine.is_finished())


# ---------------------------------------------------------------------------
# Chargement de niveaux XSB (charger_niveau)
# ---------------------------------------------------------------------------

class TestChargement(unittest.TestCase):
    """
    Tests du chargement des fichiers XSB et de la gestion des erreurs.

    Auteur : M. Huet et G. Choimet
    """

    def test_invalid_level_no_player(self):
        """
        Un niveau sans joueur retourne False au chargement.

        Auteur : M. Huet et G. Choimet
        """
        with tempfile.NamedTemporaryFile(
                mode='w', suffix='.xsb', delete=False, encoding='utf-8') as f:
            f.write("#####\n#$.  #\n#####")
            path = f.name
        try:
            engine = SokobanEngine()
            self.assertFalse(engine.charger_niveau(path))
        finally:
            os.unlink(path)

    def test_missing_file_returns_false(self):
        """
        Un fichier inexistant retourne False.

        Auteur : M. Huet et G. Choimet
        """
        engine = SokobanEngine()
        self.assertFalse(engine.charger_niveau("fichier_inexistant.xsb"))

    def test_load_resets_counters(self):
        """
        Le rechargement d'un niveau remet les compteurs à zéro.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@$.#\n#####")
        engine.try_move(0, 1)
        with tempfile.NamedTemporaryFile(
                mode='w', suffix='.xsb', delete=False, encoding='utf-8') as f:
            f.write("#####\n#@$.#\n#####")
            path = f.name
        try:
            engine.charger_niveau(path)
        finally:
            os.unlink(path)
        self.assertEqual(engine.moves, 0)
        self.assertEqual(engine.pushes, 0)

    def test_box_on_goal_symbol(self):
        """
        Le symbole '*' (caisse sur goal) est correctement parsé.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@* #\n#####")
        self.assertEqual(len(engine.boxes), 1)
        self.assertIn((1, 2), engine.goals)

    def test_player_on_goal_symbol(self):
        """
        Le symbole '+' (joueur sur goal) est correctement parsé.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#+$ #\n#####")
        self.assertIn((1, 1), engine.goals)
        self.assertEqual(engine.player.r, 1)
        self.assertEqual(engine.player.c, 1)


# ---------------------------------------------------------------------------
# Détection de deadlock — figure imposée 8 (récursif)
# ---------------------------------------------------------------------------

class TestDeadlock(unittest.TestCase):
    """
    Tests de la détection récursive de deadlock (freeze-deadlock).

    Auteur : M. Huet et G. Choimet
    """

    def test_corner_deadlock_detected(self):
        """
        Une caisse coincée dans un coin mur (sans goal) est en deadlock.

        Auteur : M. Huet et G. Choimet
        """
        # Caisse en (1,1) : mur en (0,1) et en (1,0) → coin
        engine = make_engine("#####\n#$@ #\n#   #\n# . #\n#####")
        self.assertTrue(engine.is_deadlock(1, 1))

    def test_no_deadlock_on_goal(self):
        """
        Une caisse placée sur un goal n'est pas en deadlock.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#*@ #\n#   #\n#####")
        self.assertFalse(engine.is_deadlock(1, 1))

    def test_no_deadlock_open_space(self):
        """
        Une caisse en espace ouvert (déplaçable horizontalement) n'est pas en deadlock.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#######\n#@$   #\n#     #\n# .   #\n#######")
        self.assertFalse(engine.is_deadlock(1, 2))

    def test_has_deadlock_global(self):
        """
        has_deadlock détecte un deadlock sur l'état global du jeu.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#$@ #\n#   #\n# . #\n#####")
        self.assertTrue(engine.has_deadlock())

    def test_no_has_deadlock_clean_state(self):
        """
        has_deadlock retourne False quand aucune caisse n'est bloquée.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#######\n#@$   #\n#     #\n# .   #\n#######")
        self.assertFalse(engine.has_deadlock())


# ---------------------------------------------------------------------------
# BFS — chemin le plus court du joueur — figure imposée 9
# ---------------------------------------------------------------------------

class TestBFS(unittest.TestCase):
    """
    Tests du BFS de recherche de chemin pour le joueur.

    Auteur : M. Huet et G. Choimet
    """

    def test_shortest_path_length(self):
        """
        Le BFS retourne le chemin minimal en nombre de pas.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#######\n#@    #\n#     #\n# .   #\n#######")
        path = engine.bfs_chemin_joueur(1, 5)
        self.assertIsNotNone(path)
        self.assertEqual(len(path), 4)  # 4 cases vers la droite

    def test_path_goes_around_box(self):
        """
        Le BFS contourne les caisses (traitées comme obstacles).

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#######\n#@$   #\n#     #\n# .   #\n#######")
        # Caisse en (1,2) bloque le chemin direct vers (1,3) → détour par ligne 2
        path = engine.bfs_chemin_joueur(1, 3)
        self.assertIsNotNone(path)
        self.assertGreater(len(path), 2)  # chemin plus long que direct

    def test_no_path_when_blocked(self):
        """
        Le BFS retourne None si la cible est inaccessible.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@# #\n#####")
        # Mur en (1,2) sépare (1,1) de (1,3), pas d'autre passage
        path = engine.bfs_chemin_joueur(1, 3)
        self.assertIsNone(path)

    def test_already_at_target_returns_empty(self):
        """
        Le BFS retourne une liste vide si le joueur est déjà à la cible.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#####\n#@  #\n#####")
        path = engine.bfs_chemin_joueur(1, 1)
        self.assertEqual(path, [])

    def test_path_reaches_target(self):
        """
        Le chemin BFS mène effectivement à la case cible.

        Auteur : M. Huet et G. Choimet
        """
        engine = make_engine("#######\n#@    #\n#     #\n# .   #\n#######")
        path = engine.bfs_chemin_joueur(2, 4)
        self.assertIsNotNone(path)
        # Simuler le chemin
        r, c = engine.player.r, engine.player.c
        for dr, dc in path:
            r, c = r + dr, c + dc
        self.assertEqual((r, c), (2, 4))


if __name__ == '__main__':
    unittest.main(verbosity=2)
