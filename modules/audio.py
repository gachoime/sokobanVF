"""
Module Audio — effets sonores du jeu Sokoban.

Charge les fichiers WAV depuis assets/sounds/ via pygame.mixer.
Si pygame n'est pas installé, tous les appels à play() sont silencieux.

Sons disponibles :
    step  — déplacement sans poussée
    push  — caisse poussée (pas sur goal)
    place — caisse posée sur un goal
    wall  — mouvement bloqué (mur ou caisse)
    win   — niveau réussi
    undo  — annulation ou rétablissement

Auteur : G. Choimet
"""

import os

try:
    import pygame
    _PYGAME_OK = True
except ImportError:
    _PYGAME_OK = False


class SFX:
    """
    Gestionnaire d'effets sonores pour Sokoban.

    Initialise pygame.mixer si disponible, charge les fichiers WAV
    du dossier passé en paramètre, et expose play() pour déclencher
    un son par nom.  Tous les appels sont silencieux si pygame est
    absent ou si le fichier est introuvable.

    Attributs :
        sounds (dict) : {nom: pygame.mixer.Sound} pour les sons chargés

    Auteur : M. Huet
    """

    NAMES = ("step", "push", "place", "wall", "win", "undo")

    def __init__(self, folder, volume=0.7):
        """
        Initialise le mixer et charge les sons depuis folder.

        Paramètres :
            folder (str)  : chemin absolu vers le dossier des .wav
            volume (float): volume initial entre 0.0 et 1.0

        Auteur : M. Huet
        """
        self.sounds = {}
        if not _PYGAME_OK:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.pre_init(44100, -16, 1, 512)
                pygame.mixer.init()
            for n in self.NAMES:
                path = os.path.join(folder, f"{n}.wav")
                if os.path.exists(path):
                    self.sounds[n] = pygame.mixer.Sound(path)
            self.set_volume(volume)
        except Exception:
            self.sounds = {}

    def set_volume(self, v):
        """
        Règle le volume de tous les sons chargés.

        Paramètres :
            v (float) : volume entre 0.0 et 1.0

        Auteur : G. Choimet
        """
        for s in self.sounds.values():
            s.set_volume(v)

    def play(self, name):
        """
        Déclenche le son identifié par name.
        Sans effet si le son n'est pas chargé.

        Paramètres :
            name (str) : identifiant du son (step, push, place, wall, win, undo)

        Auteur : M. Huet
        """
        s = self.sounds.get(name)
        if s:
            s.play()
