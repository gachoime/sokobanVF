"""
Module Selecteur — interface graphique de sélection de niveau.

Scanne le dossier niveaux/ à la recherche de fichiers .xsb et affiche
une carte cliquable par niveau (numéro + nom + métadonnées).

Classes :
    CarteNiveau     : carte cliquable représentant un niveau
    SelecteurNiveau : dialogue modal de sélection de niveau

Auteur : M. Huet
"""

import os
import re
import glob

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QScrollArea, QWidget, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui  import QFont

from .theme import (
    BG_DEEP, BG, SURFACE, BORDER,
    TEXT, TEXT_MUTED,
    PRIMARY, PRIMARY_DARK, SECONDARY, SECONDARY_HVR,
    FS_H2, FS_BODY, FS_LABEL,
)

from .niveau import Niveau


# ---------------------------------------------------------------------------
# Carte de niveau
# ---------------------------------------------------------------------------

class CarteNiveau(QFrame):
    """
    Carte cliquable représentant un niveau Sokoban dans le sélecteur.

    Affiche le numéro du niveau, son nom et ses métadonnées.
    Un clic charge le niveau immédiatement.

    Attributs :
        filepath  (str)  : chemin absolu du fichier .xsb
        _selected (bool) : True si la carte est sélectionnée

    Auteur : M. Huet
    """

    cliquee = pyqtSignal(str)

    _W = 195  # largeur fixe de la carte
    _H = 110  # hauteur fixe de la carte

    def __init__(self, filepath, parent=None):
        """
        Construit la carte : numéro centré + nom + métadonnées.

        Auteur : M. Huet
        """
        super().__init__(parent)
        self.filepath  = filepath
        self._selected = False
        self._hovered  = False

        self.setFixedSize(self._W, self._H)
        self.setCursor(Qt.PointingHandCursor)
        self._set_style(False)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(2)
        layout.setContentsMargins(12, 14, 12, 10)

        n      = Niveau(filepath)
        valide = n.charger()
        nom    = os.path.splitext(os.path.basename(filepath))[0]

        # Grand numéro central extrait du nom (ex. "level3" → "3")
        m_num = re.search(r'(\d+)', nom)
        if m_num:
            lbl_num = QLabel(m_num.group(1))
            lbl_num.setAlignment(Qt.AlignCenter)
            lbl_num.setFont(QFont("Monospace", 22, QFont.Bold))
            lbl_num.setStyleSheet(f"color: {PRIMARY}; border: none;")
            layout.addWidget(lbl_num)

        # Nom complet du fichier
        lbl_nom = QLabel(nom)
        lbl_nom.setAlignment(Qt.AlignCenter)
        lbl_nom.setFont(QFont("Monospace", 8, QFont.Bold))
        lbl_nom.setStyleSheet(f"color: {TEXT}; border: none;")
        lbl_nom.setWordWrap(False)
        layout.addWidget(lbl_nom)

        # Métadonnées
        if valide:
            meta = f"{n.rows}×{n.cols}  │  {len(n.boxes_initiales)} caisse(s)"
        else:
            meta = "Fichier invalide"
        lbl_meta = QLabel(meta)
        lbl_meta.setAlignment(Qt.AlignCenter)
        lbl_meta.setFont(QFont("Monospace", FS_LABEL - 1))
        lbl_meta.setStyleSheet(f"color: {TEXT_MUTED}; border: none;")
        layout.addWidget(lbl_meta)

    def _set_style(self, selected):
        """
        Applique le style CSS selon l'état de sélection et de survol.

        Trois états :
            sélectionné  → bordure PRIMARY (bleu acier), fond BG_DEEP (bleu nuit)
            survolé      → bordure PRIMARY_DARK (bleu acier foncé), fond SURFACE
            neutre       → bordure BORDER (ardoise), fond SURFACE

        Auteur : G. Choimet
        """
        if selected:
            border, bg, bw = PRIMARY, BG_DEEP, "3px"
        elif self._hovered:
            border, bg, bw = PRIMARY_DARK, SURFACE, "2px"
        else:
            border, bg, bw = BORDER, SURFACE, "2px"
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg};
                border: {bw} solid {border};
                border-radius: 12px;
            }}
        """)

    def set_selected(self, valeur):
        """
        Sélectionne ou désélectionne visuellement la carte.

        Auteur : M. Huet
        """
        self._selected = valeur
        self._set_style(valeur)

    def enterEvent(self, event):
        """
        Allume l'état de survol et met à jour le style de la carte.

        Auteur : G. Choimet
        """
        self._hovered = True
        self._set_style(self._selected)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """
        Éteint l'état de survol et restaure le style de la carte.

        Auteur : M. Huet
        """
        self._hovered = False
        self._set_style(self._selected)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        """
        Émet cliquee au clic gauche.

        Auteur : G. Choimet
        """
        if event.button() == Qt.LeftButton:
            self.cliquee.emit(self.filepath)
        super().mousePressEvent(event)


# ---------------------------------------------------------------------------
# Dialogue de sélection
# ---------------------------------------------------------------------------

class SelecteurNiveau(QDialog):
    """
    Dialogue modal affichant tous les niveaux .xsb d'un dossier.

    Chaque niveau est représenté par une CarteNiveau cliquable.
    Un simple clic charge le niveau immédiatement (sans confirmation).

    Attributs :
        dossier       (str)           : dossier scanné pour les .xsb
        niveau_choisi (str | None)    : chemin du niveau sélectionné
        _carte_active (CarteNiveau)   : carte actuellement sélectionnée
        _grid         (QGridLayout)   : grille des cartes

    Auteur : G. Choimet
    """

    COLS = 4  # nombre de colonnes dans la grille

    def __init__(self, dossier_niveaux, parent=None):
        """
        Initialise le dialogue et remplit la grille avec les niveaux trouvés.

        Auteur : G. Choimet
        """
        super().__init__(parent)
        self.dossier       = dossier_niveaux
        self.niveau_choisi = None
        self._carte_active = None
        self._init_ui()

    def _init_ui(self):
        """
        Construit l'interface : titre, zone scrollable, boutons.

        Auteur : M. Huet
        """
        self.setWindowTitle("Sokoban — Choisir un niveau")
        self.setModal(True)
        self.setMinimumSize(870, 420)
        self.setStyleSheet(f"background-color: {BG_DEEP}; color: {TEXT}; font-family: monospace; font-weight: bold;")

        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        # Titre
        titre = QLabel("CHOISIR UN NIVEAU")
        titre.setAlignment(Qt.AlignCenter)
        titre.setFont(QFont("Monospace", FS_H2, QFont.Bold))
        titre.setStyleSheet(f"color: {TEXT}; padding: 4px;")
        root.addWidget(titre)

        # Sous-titre
        hint = QLabel("Cliquer sur un niveau pour le charger")
        hint.setAlignment(Qt.AlignCenter)
        hint.setFont(QFont("Monospace", FS_LABEL - 1))
        hint.setStyleSheet(f"color: {TEXT}; opacity: 0.7;")
        root.addWidget(hint)

        hint2 = QLabel("Importez vos fichiers XSB dans le dossier /niveaux")
        hint2.setAlignment(Qt.AlignCenter)
        hint2.setFont(QFont("Monospace", FS_LABEL - 1))
        hint2.setStyleSheet(f"color: {TEXT_MUTED};")
        root.addWidget(hint2)

        # Zone scrollable
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea          {{ border: none; background: transparent; }}
            QScrollBar:vertical  {{ background: {SURFACE}; width: 8px; border-radius: 4px; }}
            QScrollBar::handle:vertical {{ background: {PRIMARY_DARK}; border-radius: 4px; }}
        """)

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self._grid = QGridLayout(container)
        self._grid.setSpacing(10)
        self._grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        scroll.setWidget(container)
        root.addWidget(scroll, stretch=1)

        self._remplir_grille()

        # Bouton Annuler uniquement (clic = chargement immédiat)
        btn_bar = QHBoxLayout()
        btn_bar.addStretch()

        btn_annuler = QPushButton("Annuler")
        btn_annuler.setFocusPolicy(Qt.NoFocus)
        btn_annuler.clicked.connect(self.reject)
        btn_annuler.setFont(QFont("Monospace", FS_BODY, QFont.Bold))
        btn_annuler.setStyleSheet(f"""
            QPushButton {{
                background: {SECONDARY}; color: {TEXT};
                border: 2px solid {BORDER}; border-radius: 10px;
                padding: 8px 24px;
            }}
            QPushButton:hover {{ background: {SECONDARY_HVR}; }}
        """)

        btn_bar.addWidget(btn_annuler)
        root.addLayout(btn_bar)

    def _remplir_grille(self):
        """
        Scanne le dossier et crée une CarteNiveau par fichier .xsb trouvé.

        Auteur : G. Choimet
        """
        def _cle_naturelle(chemin):
            return [int(t) if t.isdigit() else t.lower()
                    for t in re.split(r'(\d+)', os.path.basename(chemin))]

        fichiers = sorted(glob.glob(os.path.join(self.dossier, "*.xsb")),
                          key=_cle_naturelle)

        if not fichiers:
            lbl = QLabel(f"Aucun fichier .xsb trouvé dans {self.dossier}")
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(f"color: {TEXT_MUTED}; padding: 30px;")
            self._grid.addWidget(lbl, 0, 0)
            return

        for i, filepath in enumerate(fichiers):
            carte = CarteNiveau(filepath)
            carte.cliquee.connect(self._charger_direct)
            self._grid.addWidget(carte, i // self.COLS, i % self.COLS)

    def _charger_direct(self, filepath):
        """
        Charge immédiatement un niveau sans passer par le bouton (double-clic).

        Auteur : G. Choimet
        """
        self.niveau_choisi = filepath
        self.accept()
