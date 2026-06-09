"""
Point d'entrée principal du jeu Sokoban.

Usage :
    python main.py          — lancer le jeu (affiche le sélecteur de niveaux)
    python main.py test     — lancer les tests unitaires

Auteur : G. Choimet
"""

import os
import sys
import unittest

from PyQt5.QtWidgets import QApplication
from modules.gui       import SokobanApp
from modules.selecteur import SelecteurNiveau

DOSSIER_NIVEAUX = "niveaux"
NIVEAU_DEFAUT   = os.path.join(DOSSIER_NIVEAUX, "level1.xsb")


def creer_niveau_defaut():
    """
    Crée le fichier de niveau par défaut si le dossier ou le fichier est absent.

    Auteur : M. Huet
    """
    os.makedirs(DOSSIER_NIVEAUX, exist_ok=True)
    if not os.path.exists(NIVEAU_DEFAUT):
        with open(NIVEAU_DEFAUT, "w", encoding="utf-8") as f:
            f.write(
                "  #####\n"
                "###   #\n"
                "#.@$  #\n"
                "### $.#\n"
                "#.##$ #\n"
                "# # . ##\n"
                "#$ *$$.#\n"
                "#   .  #\n"
                "########"
            )


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        loader = unittest.TestLoader()
        suite  = loader.discover("tests")
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        sys.exit(0 if result.wasSuccessful() else 1)

    creer_niveau_defaut()
    app = QApplication(sys.argv)

    selecteur = SelecteurNiveau(DOSSIER_NIVEAUX)
    selecteur.exec_()
    if not selecteur.niveau_choisi:
        sys.exit(0)

    game = SokobanApp(selecteur.niveau_choisi)
    sys.exit(app.exec_())
