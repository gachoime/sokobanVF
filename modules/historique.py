"""
Module Historique — implémentation du design pattern Memento.

Permet d'annuler (undo) et de rétablir (redo) des coups dans le jeu
en sauvegardant des snapshots de l'état complet avant chaque mouvement.

Auteur : G. Choimet
"""


class Historique:
    """
    Gestionnaire d'états du jeu Sokoban (pattern Memento).

    Chaque état (snapshot) est un dictionnaire contenant les positions
    du joueur, des caisses, et les compteurs au moment de la sauvegarde.

    Principe :
        - Avant chaque coup : sauvegarder() → empile dans _annulations
        - Undo            : annuler()      → dépile de _annulations,
                                             empile dans _retablissements
        - Redo            : retablir()     → dépile de _retablissements,
                                             empile dans _annulations
        - Nouveau coup    : efface _retablissements (redo invalide)

    Attributs :
        _annulations     (list) : pile des états pour l'annulation (undo)
        _retablissements (list) : pile des états pour le rétablissement (redo)

    Auteur : G. Choimet
    """

    def __init__(self):
        """
        Initialise les deux piles d'états vides.

        Auteur : G. Choimet
        """
        self._annulations     = []
        self._retablissements = []

    def sauvegarder(self, etat):
        """
        Sauvegarde l'état courant avant un mouvement.
        Efface la pile de rétablissement (tout redo devient invalide
        après un nouveau coup).

        Paramètres :
            etat (dict) : snapshot de l'état courant du jeu

        Auteur : M. Huet
        """
        self._annulations.append(etat)
        self._retablissements.clear()

    def annuler(self, etat_courant):
        """
        Retourne l'état précédent pour annuler le dernier coup (undo).
        Sauvegarde l'état courant dans la pile de rétablissement.
        Retourne None si aucun état n'est disponible.

        Paramètres :
            etat_courant (dict) : snapshot de l'état actuel du jeu

        Auteur : M. Huet
        """
        if not self._annulations:
            return None
        self._retablissements.append(etat_courant)
        return self._annulations.pop()

    def retablir(self, etat_courant):
        """
        Retourne l'état suivant pour rétablir le dernier coup annulé (redo).
        Sauvegarde l'état courant dans la pile d'annulation.
        Retourne None si aucun état n'est disponible.

        Paramètres :
            etat_courant (dict) : snapshot de l'état actuel du jeu

        Auteur : G. Choimet
        """
        if not self._retablissements:
            return None
        self._annulations.append(etat_courant)
        return self._retablissements.pop()

    def peut_annuler(self):
        """
        Indique si une annulation est possible (pile non vide).

        Auteur : G. Choimet
        """
        return bool(self._annulations)

    def peut_retablir(self):
        """
        Indique si un rétablissement est possible (pile non vide).

        Auteur : M. Huet
        """
        return bool(self._retablissements)

    def reinitialiser(self):
        """
        Vide les deux piles d'états (utilisé au chargement d'un nouveau niveau).

        Auteur : M. Huet
        """
        self._annulations.clear()
        self._retablissements.clear()
