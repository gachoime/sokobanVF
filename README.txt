===================================================
  SOKOBAN — ENSTA Bretagne 1A
  Auteurs : M. Huet et G. Choimet
===================================================

PRÉREQUIS
---------
  Python 3.6 ou supérieur
  PyQt5   : pip install PyQt5
  pygame  : pip install pygame   (optionnel — effets sonores)

LANCEMENT DU JEU
----------------
  python main.py

  Au démarrage, un menu de sélection de niveau s'affiche.
  Cliquer sur une carte pour charger le niveau directement.
  Placer vos propres fichiers .xsb dans le dossier niveaux/
  pour les voir apparaître dans le menu.

LANCEMENT DES TESTS
-------------------
  python main.py test
  # ou directement :
  python -m unittest discover tests -v

TOUCHES
-------
  Flèches directionnelles : déplacer le joueur
  Clic gauche             : déplacer le joueur vers la case cliquée (BFS)
  R : redémarrer le niveau (Restart)
  U : annuler le dernier coup (Undo)
  Y : rétablir le dernier coup annulé (Redo)
  M : ouvrir le menu de sélection de niveaux

BOUTON "RÉSOUDRE"
-----------------
  Lance un solveur A* (timeout 5 s) qui anime la solution
  depuis l'état courant de la partie.

RÈGLES DU JEU
-------------
  - Poussez toutes les caisses ($) sur les cases objectif (.)
  - Le joueur (@) peut pousser, mais jamais tirer, une caisse
  - La poussée est valide uniquement si la case derrière est libre
  - Le niveau est réussi quand toutes les caisses sont sur des goals
  - Un encadré rouge DEADLOCK signale une situation sans issue

STRUCTURE DU PROJET
-------------------
  main.py
  README.txt
  modules/
    __init__.py
    config.py       — constantes du format XSB
    models.py       — classes Element, MovableElement, Player, Box
    historique.py   — pattern Memento (undo / redo)
    niveau.py       — chargement des fichiers XSB (classe Niveau)
    engine.py       — logique de jeu, BFS, deadlock, solveur A*
    gui.py          — interface graphique PyQt5
    selecteur.py    — menu de sélection de niveaux
    audio.py        — effets sonores (pygame.mixer)
    theme.py        — palette de couleurs et constantes visuelles
  tests/
    __init__.py
    test_sokoban.py — 34 tests unitaires (unittest)
  niveaux/
    level1.xsb … level15.xsb   — 15 niveaux fournis
  assets/
    sprites/        — sprites PNG du plateau
    sounds/         — effets sonores WAV

FIGURES IMPOSÉES IMPLÉMENTÉES
------------------------------
  1. ≥ 4 classes avec plusieurs attributs :
       Element, Player, Box, Niveau, Historique,
       SokobanEngine, SokobanApp, GameCanvas
  2. Code structuré en 9 modules (voir structure ci-dessus)
  3. Héritage : Element → MovableElement → Player / Box
     Composition : SokobanEngine ← {Niveau, Historique, Player, Box[]}
  4. Docstrings avec champ Auteur sur chaque classe et méthode
  5. Tests unitaires : 7 classes de test, 34 cas au total
  6. Lecture de fichiers XSB (7 symboles gérés)
  7. Pattern Memento — undo ET redo (classe Historique)
  8. Fonction récursive — détection freeze-deadlock (engine.is_deadlock)
  9. BFS — chemin le plus court joueur (engine.bfs_chemin_joueur)

FIGURE SUPPLÉMENTAIRE : SOLVEUR A*
------------------------------------
  engine.resoudre() implémente un A* avec :
    - Heuristique : somme des distances de Manhattan caisses → goals
    - Élagage 1 : cases mortes statiques (BFS inverse depuis les goals)
    - Élagage 2 : freeze-deadlock dynamique sur états hypothétiques
    - Normalisation de zone (réduction ×10-50 du nombre d'états)
