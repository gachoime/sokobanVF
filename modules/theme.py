"""
Module Theme — constantes visuelles du jeu Sokoban.

Palette sombre / ardoise professionnelle :
    bleu-nuit profond, bordures fines, accents bleu acier.

Auteur : G. Choimet
"""

# ------------------------------------------------------------------
# Fonds & surfaces
# ------------------------------------------------------------------
BG_DEEP     = "#1A2035"   # fond application (bleu-nuit profond)
BG          = "#1E2840"   # aire de jeu
SURFACE     = "#273350"   # cartes, panneaux, boîtes de dialogue
SURFACE_ALT = "#1A2035"   # carte sélectionnée
SURFACE_HVR = "#2E3E60"   # carte survolée
BORDER      = "#405075"   # bordure principale (ardoise)

# ------------------------------------------------------------------
# Texte
# ------------------------------------------------------------------
TEXT        = "#C5D4EE"   # texte principal (blanc bleuté)
TEXT_MUTED  = "#6E85A8"   # texte secondaire / métadonnées
TEXT_DIM    = "#364860"   # désactivé

# ------------------------------------------------------------------
# Accents
# ------------------------------------------------------------------
PRIMARY      = "#5AABD4"  # bleu acier — bouton primaire, badge victoire
PRIMARY_DARK = "#3D8EBC"  # survol primaire
SECONDARY    = "#35485E"  # gris-bleu — bouton secondaire
SECONDARY_HVR = "#435870" # survol secondaire

# ------------------------------------------------------------------
# Statuts
# ------------------------------------------------------------------
DANGER      = "#C85060"   # rouge-brique (deadlock)
DANGER_HUD  = "#A03848"   # HUD deadlock

# ------------------------------------------------------------------
# Boutons
# ------------------------------------------------------------------
BTN_PRIMARY_BG  = PRIMARY
BTN_PRIMARY_FG  = "#0E1828"   # texte sombre sur bouton clair
BTN_PRIMARY_HVR = PRIMARY_DARK
BTN_DISABLED_BG = "#283050"
BTN_DISABLED_FG = TEXT_DIM

# ------------------------------------------------------------------
# Rayons de coin (px)
# ------------------------------------------------------------------
RADIUS_SM =  8
RADIUS_MD = 12
RADIUS_LG = 16

# ------------------------------------------------------------------
# Tailles de police en points
# ------------------------------------------------------------------
FS_H1    = 18   # titre principal
FS_H2    = 14   # sous-titre / dialogue
FS_H3    = 11   # titre de panneau / carte
FS_BODY  = 10   # texte courant / bouton
FS_LABEL =  9   # label HUD, hint, métadonnées
FS_HUD   = 11   # compteurs HUD

# ------------------------------------------------------------------
# Couleurs board — fallback procédural (sprites absents)
# ------------------------------------------------------------------
PROC_FLOOR    = BG           # sol
PROC_WALL     = "#3A4860"    # mur (ardoise)
PROC_CRATE    = "#8B7040"    # caisse (brun chaud)
PROC_CRATE_OK = "#4A906A"    # caisse sur goal (vert sage)
PROC_PLAYER   = PRIMARY      # joueur (bleu acier)
