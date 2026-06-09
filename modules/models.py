"""
Module des entités du jeu Sokoban.

Hiérarchie de classes :
    Element (position)
    └── MovableElement (déplacement)
        ├── Player  (pousseur)
        └── Box     (caisse)

Auteur : M. Huet
"""


class Element:
    """
    Classe de base pour tout élément positionné sur le plateau de jeu.

    Attributs :
        r (int) : indice de ligne (row)
        c (int) : indice de colonne (column)

    Auteur : M. Huet
    """

    def __init__(self, r, c):
        """
        Initialise l'élément à la position (r, c).

        Auteur : M. Huet
        """
        self.r = r
        self.c = c

    def position(self):
        """
        Retourne la position de l'élément sous forme de tuple (r, c).

        Auteur : M. Huet
        """
        return (self.r, self.c)

    def __repr__(self):
        """
        Représentation lisible de l'élément.

        Auteur : G. Choimet
        """
        return f"{self.__class__.__name__}({self.r}, {self.c})"


class MovableElement(Element):
    """
    Élément du plateau pouvant être déplacé vers une nouvelle case.

    Hérite de Element et ajoute la méthode de déplacement.

    Auteur : M. Huet
    """

    def move_to(self, nr, nc):
        """
        Déplace l'élément vers la position (nr, nc).

        Paramètres :
            nr (int) : nouvelle ligne
            nc (int) : nouvelle colonne

        Auteur : G. Choimet
        """
        self.r, self.c = nr, nc


class Player(MovableElement):
    """
    Le pousseur contrôlé par le joueur.

    Hérite de MovableElement. Mémorise si le joueur se trouve sur
    une case goal (utile pour l'affichage et la logique de jeu).

    Attributs :
        r       (int)  : ligne courante
        c       (int)  : colonne courante
        on_goal (bool) : True si le joueur est sur une case goal

    Auteur : G. Choimet
    """

    def __init__(self, r, c):
        """
        Initialise le joueur à la position (r, c), pas sur un goal.

        Auteur : G. Choimet
        """
        super().__init__(r, c)
        self.on_goal = False


class Box(MovableElement):
    """
    Caisse que le joueur doit pousser vers les cases objectif (goals).

    Hérite de MovableElement. Chaque caisse possède un identifiant
    unique et un état indiquant si elle est placée sur un goal.

    Attributs :
        r       (int)  : ligne courante
        c       (int)  : colonne courante
        box_id  (int)  : identifiant unique parmi les caisses du niveau
        on_goal (bool) : True si la caisse est sur une case goal

    Auteur : G. Choimet
    """

    def __init__(self, r, c, box_id=0):
        """
        Initialise la caisse à la position (r, c) avec l'identifiant box_id.

        Auteur : M. Huet
        """
        super().__init__(r, c)
        self.box_id  = box_id
        self.on_goal = False
