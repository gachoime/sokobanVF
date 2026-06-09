# CLAUDE.md — Projet Sokoban (Python)
# Référence complète pour la rédaction du rapport

---

## Index

1. [Contexte du projet](#1-contexte-du-projet)
2. [Règles du jeu et format XSB](#2-règles-du-jeu-et-format-xsb)
3. [Architecture — modules et responsabilités](#3-architecture--modules-et-responsabilités)
4. [Hiérarchie des classes](#4-hiérarchie-des-classes)
5. [Figures imposées — statut](#5-figures-imposées--statut)
6. [Algorithmes et structures de données](#6-algorithmes-et-structures-de-données)
   - 6.1 [Pattern Memento — undo / redo](#61-pattern-memento--undo--redo)
   - 6.2 [BFS — chemin le plus court du joueur](#62-bfs--chemin-le-plus-court-du-joueur)
   - 6.3 [Détection de deadlock — algorithme récursif](#63-détection-de-deadlock--algorithme-récursif)
   - 6.4 [Cases mortes statiques — BFS inverse](#64-cases-mortes-statiques--bfs-inverse)
   - 6.5 [Solveur A* — résolution automatique](#65-solveur-a--résolution-automatique)
7. [Description détaillée des classes et méthodes](#7-description-détaillée-des-classes-et-méthodes)
8. [Interface graphique](#8-interface-graphique)
9. [Tests unitaires](#9-tests-unitaires)
10. [Génération de la documentation HTML](#10-génération-de-la-documentation-html)
11. [Instructions pour la rédaction du rapport](#11-instructions-pour-la-rédaction-du-rapport)

---

## 1. Contexte du projet

**Titre :** Implémentation du jeu Sokoban en Python 3.6+ avec interface graphique PyQt5.

**Auteurs :** M. Huet et G. Choimet — ENSTA Bretagne, Projet Informatique 1ère année.

**Objectif :** Développer une version jouable du jeu de réflexion Sokoban, incluant une interface graphique complète, un système d'annulation/rétablissement de coups, une détection de situations sans issue, et un solveur automatique par intelligence artificielle.

**Domaines d'application des techniques utilisées :**
- Le BFS (parcours en largeur) est un algorithme fondamental en théorie des graphes, utilisé en navigation GPS, en réseaux informatiques et en robotique.
- L'algorithme A* est employé dans les jeux vidéo pour le pathfinding, en robotique autonome et en planification de tâches.
- Le pattern Memento est un patron de conception classique (Gang of Four), utilisé dans les éditeurs de texte, les outils de dessin et tout logiciel nécessitant un historique.
- La détection de deadlock est un problème central en systèmes d'exploitation et en bases de données.

---

## 2. Règles du jeu et format XSB

### Règles

- Le joueur (pousseur) se déplace dans 4 directions orthogonales : haut, bas, gauche, droite.
- Il peut **pousser** une caisse (jamais la tirer) : la caisse se déplace d'une case dans la direction du mouvement.
- Une poussée n'est valide que si la case derrière la caisse est libre (ni mur, ni autre caisse).
- Les murs délimitent l'aire de jeu et sont infranchissables.
- Le niveau est réussi quand **toutes les caisses** recouvrent toutes les cases objectif (goals).
- Deux métriques de score : nombre de **mouvements** (tous déplacements) et nombre de **poussées** (uniquement les déplacements de caisses).

### Format de fichier XSB

Les niveaux sont stockés dans des fichiers texte au format XSB (`.xsb`), standard de la communauté Sokoban.

| Symbole | Signification           |
|---------|-------------------------|
| `#`     | Mur                     |
| ` `     | Case vide (sol)         |
| `@`     | Pousseur                |
| `+`     | Pousseur sur goal       |
| `$`     | Caisse                  |
| `*`     | Caisse sur goal         |
| `.`     | Goal (case objectif)    |

Le projet fournit 15 niveaux (`niveaux/level1.xsb` … `niveaux/level15.xsb`), de difficulté croissante. Ils ont tous été vérifiés solubles par le solveur A* (de 16 à 131 mouvements optimaux en poussées).

---

## 3. Architecture — modules et responsabilités

Le projet est découpé en 9 modules, chacun ayant une responsabilité unique (principe de responsabilité unique — SRP).

```
projetinfosokoban2/
├── main.py                 # Point d'entrée
├── README.txt
├── CLAUDE.md               # Ce fichier
├── modules/
│   ├── __init__.py
│   ├── config.py           # Constantes du format XSB
│   ├── models.py           # Hiérarchie d'entités (héritage)
│   ├── historique.py       # Pattern Memento (undo/redo)
│   ├── niveau.py           # Lecture et validation des fichiers XSB
│   ├── engine.py           # Logique de jeu, BFS, deadlock, solveur A*
│   ├── gui.py              # Interface PyQt5 (rendu, fenêtre, interactions)
│   ├── selecteur.py        # Menu de sélection de niveaux
│   ├── audio.py            # Effets sonores via pygame.mixer
│   └── theme.py            # Palette de couleurs et constantes visuelles
├── tests/
│   ├── __init__.py
│   └── test_sokoban.py     # 34 tests unitaires (unittest)
├── assets/
│   ├── sprites/            # 10 fichiers PNG (64×64 px)
│   └── sounds/             # 6 effets WAV
└── niveaux/
    └── level1.xsb … level15.xsb
```

| Module          | Rôle                                                                          | Raison de changer indépendante                     |
|-----------------|-------------------------------------------------------------------------------|----------------------------------------------------|
| `config.py`     | Constantes du format XSB — évite les chaînes magiques dans le code           | Changement du format de fichier                    |
| `models.py`     | Hiérarchie d'entités du jeu (Element, MovableElement, Player, Box)            | Ajout d'attributs aux entités                      |
| `historique.py` | Pattern Memento — deux piles pour l'annulation et le rétablissement           | Évolution de la stratégie d'historique             |
| `niveau.py`     | Lecture et validation des fichiers XSB                                        | Changement de format de niveau                     |
| `engine.py`     | Cœur logique pur : règles, BFS, deadlock, solveur A*                          | Évolution des règles ou des algorithmes            |
| `gui.py`        | Couche d'affichage PyQt5 : rendu plateau, HUD, fenêtre principale             | Changement de l'interface graphique                |
| `selecteur.py`  | Dialogue de sélection de niveaux — indépendant de la partie en cours          | Évolution du menu de navigation                    |
| `audio.py`      | Effets sonores via `pygame.mixer`, silencieux si pygame absent                | Changement des sons ou de la librairie audio       |
| `theme.py`      | Constantes visuelles : palette, rayons, tailles de police                     | Changement de la charte graphique                  |

**Justification du découpage :** `engine.py` est délibérément sans dépendance à PyQt5 — il peut être testé unitairement sans interface graphique. `gui.py` ne contient aucune logique de jeu : il ne fait qu'afficher l'état fourni par `engine.py`. Cette séparation *modèle–vue* facilite les tests et l'évolution indépendante des deux couches.

---

## 4. Hiérarchie des classes

### Héritage

```
object
  └── Element                      (r, c)  [models.py]
        └── MovableElement         (+move_to)
              ├── Player           (+on_goal: bool)
              └── Box              (+box_id: int, +on_goal: bool)

QDialog
  ├── WinModal                     (boîte de victoire)  [gui.py]
  └── SelecteurNiveau              (menu de niveaux)    [selecteur.py]

QWidget
  ├── GameCanvas                   (rendu du plateau)   [gui.py]
  └── SokobanApp                   (fenêtre principale) [gui.py]

QFrame
  └── CarteNiveau                  (carte cliquable)    [selecteur.py]
```

### Composition

```
SokobanEngine  [engine.py]
  ├── Niveau          (données statiques du niveau)
  ├── Historique      (gestionnaire Memento)
  ├── Player          (position courante du joueur)
  └── list[Box]       (caisses actives)

SokobanApp  [gui.py]
  ├── SokobanEngine
  ├── GameCanvas
  └── SFX

SelecteurNiveau  [selecteur.py]
  └── grille de CarteNiveau
```

**Héritage impliqué :** `Player < MovableElement < Element`, `Box < MovableElement < Element`, `GameCanvas < QWidget`, `SokobanApp < QWidget`, `WinModal < QDialog`, `SelecteurNiveau < QDialog`, `CarteNiveau < QFrame`.

**Composition impliquée :** `SokobanEngine` agrège `Niveau`, `Historique`, `Player`, `Box[]` — il en est propriétaire. `SokobanApp` agrège `SokobanEngine`, `GameCanvas`, `SFX`.

---

## 5. Figures imposées — statut

### Figures communes (obligatoires)

| # | Figure                              | Statut | Localisation                                               |
|---|-------------------------------------|--------|------------------------------------------------------------|
| 1 | ≥ 4 classes avec plusieurs attributs | ✓     | `Element`, `Box`, `Niveau`, `Historique`, `SokobanEngine`, `SokobanApp`, `GameCanvas` |
| 2 | Code structuré en plusieurs modules | ✓      | 9 modules dans `modules/` (voir section 3)                 |
| 3 | Héritage ET composition             | ✓      | Héritage : `models.py` ; Composition : `engine.py`, `gui.py` |
| 4 | Docstrings + champ `Auteur`         | ✓      | Chaque classe et méthode dans tous les modules             |
| 5 | Tests unitaires (≥ 4 × ≥ 2)        | ✓      | `tests/test_sokoban.py` — 7 classes, 34 tests              |
| 6 | Lecture de fichiers XSB             | ✓      | `niveau.py` — 7 symboles gérés, pas de `pickle`            |

### Figures supplémentaires choisies

| # | Figure                                    | Statut | Localisation                                          |
|---|-------------------------------------------|--------|-------------------------------------------------------|
| 7 | Design pattern **Memento** (undo/redo)    | ✓      | `historique.py` + `engine.py`                         |
| 8 | **Fonction récursive** (freeze-deadlock)  | ✓      | `engine.is_deadlock()` + `engine._is_deadlock_on()`   |
| 9 | **Algorithme d'optimisation — BFS**       | ✓      | `engine.bfs_chemin_joueur()` + `gui.py` (clic souris) |

---

## 6. Algorithmes et structures de données

### 6.1 Pattern Memento — undo / redo

**Problème :** permettre à l'utilisateur d'annuler ou de rétablir n'importe quel coup, sans exposer l'état interne du moteur.

**Solution — pattern Memento (GoF) :** la classe `Historique` maintient deux piles LIFO (Last In, First Out) :

```
_annulations     [état_0, état_1, état_2]   ← sommet = dernier coup joué
_retablissements [état_3]                    ← peuplé par undo, vidé par nouveau coup
```

Un **état** (snapshot) est un dictionnaire Python :
```python
{'player': (r, c), 'boxes': [(r0,c0), …], 'moves': int, 'pushes': int}
```

**Cycle de vie :**
1. **Coup normal :** `sauvegarder(état_courant)` → push dans `_annulations`, **vide** `_retablissements` (le redo devient invalide après un nouveau coup).
2. **Undo :** `annuler(état_courant)` → push état courant dans `_retablissements`, pop et retourner le sommet de `_annulations`.
3. **Redo :** `retablir(état_courant)` → push état courant dans `_annulations`, pop et retourner le sommet de `_retablissements`.
4. **Reinitialisation :** `reinitialiser()` vide les deux piles (chargement de niveau).

**Propriété :** ni `GameCanvas` ni aucun autre module ne connaît la structure interne d'un état — seul `SokobanEngine` crée et restaure des snapshots, via `_etat_courant()` et `_restaurer_etat()`. C'est l'encapsulation du pattern Memento.

---

### 6.2 BFS — chemin le plus court du joueur

#### Qu'est-ce que le BFS ?

Le **BFS (Breadth-First Search — parcours en largeur)** est un algorithme classique d'exploration de graphes. Il explore tous les nœuds à distance 1, puis tous à distance 2, etc., en utilisant une **file FIFO** (First In, First Out).

**Propriété fondamentale :** le premier chemin trouvé vers un nœud cible est le plus court en nombre d'arêtes.

**Complexité :** O(V + E) où V = nombre de sommets, E = nombre d'arêtes. Dans notre plateau de jeu (V ≤ rows × cols ≤ ~200 cases, E ≤ 4V), cela revient à une complexité O(200) — **instantané en pratique**.

#### Application dans le projet

Le plateau est modélisé comme un graphe non orienté :
- **Nœuds** = cases non-mur
- **Arêtes** = adjacences orthogonales (4 directions)
- **Obstacles** = murs + caisses (le joueur ne peut pas les traverser)

**Méthode `engine.bfs_chemin_joueur(cible_r, cible_c)` :**
- Cherche le chemin le plus court de la position du joueur à `(cible_r, cible_c)` **sans déplacer de caisses** (les caisses sont des obstacles infranchissables).
- Retourne `list[(dr, dc)]` (suite de directions), `[]` si déjà sur place, `None` si inaccessible.
- Utilisée lors d'un **clic gauche** : le joueur est animé pas à pas (80 ms/pas via `QTimer`), toute touche annule l'animation immédiatement.

**Pourquoi pas un BFS global (résolution complète) ?**
Un BFS sur l'espace d'états complet `(position joueur, positions des caisses)` permettrait de résoudre le niveau, mais l'espace explose combinatoirement — c'est pour cela qu'on utilise A* avec heuristique (voir §6.5).

**Autres usages du BFS dans le projet :**
- `_accessibles(player_pos, box_set)` → calcul de la zone atteignable par le joueur (utilisé par le solveur A*).
- `_bfs_path_entre(start, end, box_set)` → chemin de marche entre deux cases (chemin joueur dans A*).
- `_calculer_cases_mortes()` → **BFS inverse** depuis les goals pour identifier les cases mortes (voir §6.4).

---

### 6.3 Détection de deadlock — algorithme récursif

#### Qu'est-ce qu'un freeze-deadlock ?

Un **freeze-deadlock** est une configuration où une ou plusieurs caisses sont définitivement bloquées, rendant la résolution impossible, **sans** qu'elles soient sur un mur de manière triviale.

**Principe :** une caisse est "gelée" si elle est bloquée simultanément dans les **deux axes** (horizontal ET vertical). Un blocage sur un axe peut être causé par :
- Un **mur** directement adjacent.
- Une **autre caisse** elle-même gelée (détection récursive inter-caisses).

Un groupe de caisses mutuellement gelées forme un cycle détecté par l'ensemble `visited` (anti-cycle).

#### Algorithme `is_deadlock(r, c, visited)`

```
Entrée : position d'une caisse (r, c), ensemble visited (anti-cycle)
Sortie : True si la caisse est en deadlock, False sinon

1. Si (r, c) ∈ visited  →  True   (cycle détecté → blocage mutuel)
2. Ajouter (r, c) à visited
3. Si (r, c) ∈ goals    →  False  (caisse correctement placée)

4. --- Axe vertical ---
   bloqué_v = (r-1, c) ∈ murs  OU  (r+1, c) ∈ murs
   Si non bloqué_v :
     Pour vr ∈ {r-1, r+1} :
       Si caisse en (vr, c) ET is_deadlock(vr, c, visited) :
         bloqué_v = True ; break

5. Si NON bloqué_v  →  False   (peut bouger verticalement)

6. --- Axe horizontal (testé seulement si bloqué verticalement) ---
   bloqué_h = (r, c-1) ∈ murs  OU  (r, c+1) ∈ murs
   Si non bloqué_h :
     Pour hc ∈ {c-1, c+1} :
       Si caisse en (r, hc) ET is_deadlock(r, hc, visited) :
         bloqué_h = True ; break

7. Retourner bloqué_h   ← True ssi bloqué dans les deux axes
```

**`has_deadlock()` :** itère sur toutes les caisses non placées et appelle `is_deadlock()` avec un `visited` frais à chaque fois (les appels de caisses différentes sont indépendants).

**Deux variantes dans le code :**
- `is_deadlock(r, c, visited)` : opère sur `self.boxes` (état courant de la partie, affiché au joueur).
- `_is_deadlock_on(r, c, box_set, visited)` : opère sur un `frozenset` de positions arbitraire — utilisée par le solveur A* pour tester des états hypothétiques sans modifier la partie en cours.

**Retour visuel :** quand `has_deadlock()` retourne `True`, une bordure rouge s'affiche autour du plateau et le label `⚠ DEADLOCK !` apparaît dans le HUD.

---

### 6.4 Cases mortes statiques — BFS inverse

#### Intuition

Une **case morte (dead square)** est une case telle que toute caisse qui y atterrit ne peut **jamais** atteindre un goal par une séquence de poussées valides — quelle que soit la configuration des autres caisses ou du joueur.

Pousser une caisse sur une dead square garantit un deadlock → on peut élaguer cette branche de recherche **immédiatement** (élagage O(1) par push).

Les dead squares sont **pré-calculées une fois au chargement du niveau** et ne changent pas pendant la partie.

#### Algorithme — BFS inverse depuis les goals

Plutôt que de simuler des poussées en avant, on simule en **arrière** :

```
Initialiser : vivantes = {tous les goals}
              file = deque(goals)

Tant que file non vide :
  (r, c) = dépiler

  Pour chaque direction (dr, dc) ∈ {N, S, E, O} :
    prev_box    = (r - dr,    c - dc)    ← d'où venait la caisse
    player_from = (r - 2*dr, c - 2*dc)  ← position du joueur avant la poussée

    Si prev_box    ∈ murs → ignorer (case invalide pour la caisse)
    Si player_from ∈ murs → ignorer (joueur ne peut pas être là)
    Si prev_box non encore vivante :
      Ajouter prev_box dans vivantes
      Enqueuer prev_box

Dead squares = {(r,c) non-mur | (r,c) ∉ vivantes}
```

**Correction de l'algorithme :** la clé est de vérifier `player_from = (r - 2*dr, c - 2*dc)` (position du joueur **avant** la poussée qui a amené la caisse en `(r, c)`), et non la case devant la destination — une erreur sur ce point supprimerait des cases vivantes légitimes.

---

### 6.5 Solveur A* — résolution automatique

#### Pourquoi Sokoban est difficile à résoudre — PSPACE-complétude

**Théorème (Culberson, 1997) :** Sokoban est **PSPACE-complet**.

**PSPACE** est la classe des problèmes de décision résolubles avec un espace mémoire polynomial en la taille de l'entrée (indépendamment du temps). PSPACE contient P et NP, et est conjecturée strictement plus grande.

**PSPACE-complet** signifie que Sokoban est parmi les problèmes les plus difficiles de PSPACE : tout problème de PSPACE se réduit polynomialement à Sokoban. Sauf si P = PSPACE (non prouvé), il n'existe **pas d'algorithme polynomial en temps** pour résoudre Sokoban en général.

**Conséquence pratique — explosion combinatoire :**
- Pour *n* caisses sur *k* cases libres, le nombre de configurations de caisses est de l'ordre de k^n.
- Exemple : 5 caisses sur 50 cases libres → ~50^5 ≈ 3 × 10^8 configurations de caisses, multipliées par le nombre de positions du joueur.
- Notre solveur A* intègre un **timeout de 5 secondes** : il peut ne pas trouver de solution sur des niveaux très complexes.

#### Algorithme A* (A-star)

L'algorithme A* est une généralisation de l'algorithme de Dijkstra qui intègre une **heuristique** pour guider la recherche vers le but.

**Principe :** chaque état `n` du problème est évalué par la fonction :

```
f(n) = g(n) + h(n)

où :
  g(n) = coût réel depuis l'état initial jusqu'à n
         (ici : nombre de poussées effectuées)
  h(n) = estimation heuristique du coût restant jusqu'au but
         (ici : somme des distances de Manhattan des caisses aux goals)
  f(n) = coût total estimé en passant par n
```

Les états sont stockés dans un **tas min (priority queue)** ordonné par `f(n)`. À chaque itération, l'état de plus petit `f` est expansé.

**Heuristique de Manhattan :**

```
h(état) = Σ_{caisse b non placée} min_{goal g} (|b_r - g_r| + |b_c - g_c|)
```

Cette heuristique est **admissible** : elle ne surestime jamais le coût réel (une caisse nécessite au minimum autant de poussées que sa distance Manhattan au goal le plus proche, en ligne droite sans obstacles). L'admissibilité garantit que A* retourne la solution **optimale**.

**Optimalité de notre A* :** le coût `g` ne compte que les poussées (`g += 1` par push, la marche ne compte pas). La solution retournée est optimale en nombre de **poussées** — le critère standard en Sokoban compétitif.

#### Trois niveaux d'élagage

Sans élagage, A* serait inutilisable sur des niveaux réels. Trois techniques réduisent drastiquement l'espace de recherche :

**Élagage 1 — cases mortes statiques (O(1) par push candidat) :**
Si la case d'arrivée du push est une dead square (pré-calculée, §6.4), la branche est rejetée immédiatement. Ce test est le plus rapide et rejette la majorité des mauvaises poussées.

**Élagage 2 — freeze-deadlock dynamique :**
Après chaque push hypothétique, on vérifie si la caisse déplacée forme un freeze-deadlock dans l'état résultant (via `_is_deadlock_on`). Cette vérification est plus coûteuse que l'élagage 1 mais détecte des deadlocks que les dead squares statiques ne voient pas.

**Élagage 3 — normalisation par zone accessible :**

Deux configurations sont **équivalentes** si :
1. Les positions des caisses sont identiques.
2. Le joueur se trouve dans la même **zone connexe** (même ensemble de cases atteignables sans pousser de caisse).

En effet, la capacité à effectuer les prochaines poussées ne dépend que de la zone connexe du joueur, pas de sa position exacte dans cette zone.

**Implémentation :**
- `_accessibles(player_pos, box_set)` calcule par BFS la zone connexe depuis `player_pos`.
- La **position canonique** est le minimum lexicographique de la zone (case la plus en haut-à-gauche).
- La **clé de visite** est `(position_canonique, frozenset_caisses)`.
- Deux états avec la même clé sont fusionnés — seul le moins coûteux est conservé.

**Gain :** réduction du nombre d'états d'un facteur de l'ordre de la taille moyenne de la zone (typiquement ×10 à ×50 selon le niveau).

**Reconstruction du chemin :** le tas stocke à la fois la position canonique (pour la déduplication) et la position **réelle** du joueur (pour calculer les chemins de marche BFS corrects). La solution retournée est une liste `[(dr, dc)]` mêlant pas de marche et poussées, directement rejouable via `try_move()`.

#### Pré-calcul en arrière-plan (threading)

Dès qu'un niveau est chargé, un thread Python (daemon) lance le solveur sur une instance fraîche de `SokobanEngine` pour pré-calculer le nombre optimal de poussées. Ce résultat est affiché dans la boîte de victoire (section "Meilleure solution") si le joueur a résolu le niveau manuellement.

Un **jeton entier** (`_solve_token`) évite qu'un résultat obsolète (calcul d'un ancien niveau toujours en cours) écrase le résultat du niveau courant si le joueur change de niveau rapidement.

---

## 7. Description détaillée des classes et méthodes

### `config.py`

Constantes du format XSB :
```python
WALL   = '#'  ;  EMPTY = ' '  ;  PLAYER = '@'
PLAYER_ON_GOAL = '+'           ;  BOX    = '$'
BOX_ON_GOAL    = '*'           ;  GOAL   = '.'
```

---

### `models.py`

#### Classe `Element`

Classe de base de toute entité du jeu.

| Attribut | Type | Description |
|----------|------|-------------|
| `r`      | int  | Ligne (row) |
| `c`      | int  | Colonne (col) |

| Méthode | Signature | Description |
|---------|-----------|-------------|
| `position` | `() → (int, int)` | Retourne `(r, c)` |
| `__repr__` | `() → str` | Représentation lisible (pour le débogage) |

#### Classe `MovableElement(Element)`

Ajoute la capacité de se déplacer.

| Méthode | Signature | Description |
|---------|-----------|-------------|
| `move_to` | `(nr: int, nc: int) → None` | Met à jour `r` et `c` |

#### Classe `Player(MovableElement)`

Représente le joueur.

| Attribut | Type | Description |
|----------|------|-------------|
| `on_goal` | bool | True si le joueur est sur un goal |

#### Classe `Box(MovableElement)`

Représente une caisse.

| Attribut | Type | Description |
|----------|------|-------------|
| `box_id` | int  | Identifiant unique (index dans `engine.boxes`) |
| `on_goal` | bool | True si la caisse est sur un goal |

---

### `historique.py`

#### Classe `Historique`

Implémentation du pattern Memento. Gère deux piles (listes Python utilisées en mode LIFO).

| Attribut | Type | Description |
|----------|------|-------------|
| `_annulations` | list | Pile des états avant chaque coup |
| `_retablissements` | list | Pile des états annulés (pour redo) |

| Méthode | Signature | Description |
|---------|-----------|-------------|
| `sauvegarder` | `(etat: dict) → None` | Push dans `_annulations`, vide `_retablissements` |
| `annuler` | `(etat_courant: dict) → dict \| None` | Push courant dans `_retablissements`, pop de `_annulations` |
| `retablir` | `(etat_courant: dict) → dict \| None` | Push courant dans `_annulations`, pop de `_retablissements` |
| `peut_annuler` | `() → bool` | True si `_annulations` non vide |
| `peut_retablir` | `() → bool` | True si `_retablissements` non vide |
| `reinitialiser` | `() → None` | Vide les deux piles |

---

### `niveau.py`

#### Classe `Niveau`

Parse et valide un fichier XSB.

| Attribut | Type | Description |
|----------|------|-------------|
| `filepath` | str | Chemin absolu du fichier |
| `walls` | set | Positions des murs `{(r, c)}` |
| `goals` | set | Positions des goals `{(r, c)}` |
| `boxes_initiales` | list | Positions initiales des caisses `[(r, c)]` |
| `pos_initiale_joueur` | tuple | Position initiale `(r, c)` du joueur |
| `rows` | int | Nombre de lignes |
| `cols` | int | Nombre de colonnes |

| Méthode | Signature | Description |
|---------|-----------|-------------|
| `charger` | `() → bool` | Lit le fichier, remplit les attributs. Retourne False si invalide ou absent |
| `est_valide` | `() → bool` | Vérifie : exactement 1 joueur, ≥ 1 caisse, autant de caisses que de goals |

---

### `engine.py`

#### Classe `SokobanEngine`

Cœur logique pur de la partie. Aucune dépendance à PyQt5.

| Attribut | Type | Description |
|----------|------|-------------|
| `niveau` | Niveau | Données statiques du niveau chargé |
| `walls` | set | Alias vers `niveau.walls` |
| `goals` | set | Alias vers `niveau.goals` |
| `boxes` | list[Box] | Caisses actives |
| `player` | Player | Joueur actif |
| `historique` | Historique | Gestionnaire Memento |
| `moves` | int | Nombre de déplacements |
| `pushes` | int | Nombre de poussées |
| `dead_squares` | set | Cases mortes statiques pré-calculées |

**Méthodes publiques :**

| Méthode | Signature | Description |
|---------|-----------|-------------|
| `charger_niveau` | `(filepath: str) → bool` | Charge un niveau, réinitialise l'état |
| `try_move` | `(dr: int, dc: int) → bool` | Tente un déplacement. Sauvegarde dans Historique si succès. Retourne True si le déplacement a eu lieu |
| `undo` | `() → None` | Annule le dernier coup |
| `redo` | `() → None` | Rétablit le dernier coup annulé |
| `is_finished` | `() → bool` | True si toutes les caisses sont sur des goals |
| `is_deadlock` | `(r, c, visited=None) → bool` | Freeze-deadlock récursif (état courant) |
| `has_deadlock` | `() → bool` | True si au moins une caisse non placée est en deadlock |
| `bfs_chemin_joueur` | `(cible_r, cible_c) → list \| None` | Chemin BFS le plus court du joueur jusqu'à la cible (caisses = obstacles) |
| `resoudre` | `(timeout=5.0) → list \| None` | Solveur A* ; retourne `list[(dr, dc)]` ou None si timeout |

**Méthodes internes :**

| Méthode | Description |
|---------|-------------|
| `_box_at(r, c)` | Retourne la caisse en (r,c) ou None |
| `_mettre_a_jour_on_goal()` | Met à jour les flags `on_goal` de toutes les entités |
| `_etat_courant()` | Capture l'état courant (snapshot Memento) |
| `_restaurer_etat(etat)` | Restaure un snapshot |
| `_calculer_cases_mortes()` | BFS inverse depuis les goals pour identifier les dead squares |
| `_accessibles(player_pos, box_set)` | BFS — zone atteignable du joueur |
| `_bfs_path_entre(start, end, box_set)` | BFS — chemin entre deux cases |
| `_is_deadlock_on(r, c, box_set, visited)` | Freeze-deadlock sur un état hypothétique (frozenset) |

---

### `audio.py`

#### Classe `SFX`

Gère les effets sonores via `pygame.mixer`. Si pygame est absent, toutes les méthodes sont silencieuses (aucune exception levée).

| Attribut | Type | Description |
|----------|------|-------------|
| `sounds` | dict | `{nom: pygame.mixer.Sound}` |

| Méthode | Description |
|---------|-------------|
| `play(name)` | Joue l'effet sonore associé au nom |
| `set_volume(v)` | Règle le volume (0.0 à 1.0) de tous les sons |

**Mapping événement → son :**

| Événement | Son |
|-----------|-----|
| Déplacement libre | `step.wav` |
| Caisse poussée (hors goal) | `push.wav` |
| Caisse posée sur goal | `place.wav` |
| Mouvement bloqué | `wall.wav` |
| Niveau réussi | `win.wav` |
| Undo ou Redo | `undo.wav` |

---

### `theme.py`

Palette sombre professionnelle (bleu ardoise). Toutes les constantes sont importées par `gui.py` et `selecteur.py`.

| Constante | Hex | Usage |
|-----------|-----|-------|
| `BG_DEEP` | `#1A2035` | Fond application |
| `BG` | `#1E2840` | Aire de jeu |
| `SURFACE` | `#273350` | Cartes, panneaux |
| `BORDER` | `#405075` | Bordures |
| `TEXT` | `#C5D4EE` | Texte principal |
| `TEXT_MUTED` | `#6E85A8` | Texte secondaire |
| `TEXT_DIM` | `#364860` | Texte désactivé |
| `PRIMARY` | `#5AABD4` | Bleu acier — accents, titres, bouton principal |
| `PRIMARY_DARK` | `#3D8EBC` | Survol PRIMARY |
| `SECONDARY` | `#35485E` | Gris-bleu — boutons secondaires |
| `DANGER` | `#C85060` | Rouge-brique — deadlock |
| `PROC_CRATE_OK` | `#4A906A` | Vert sage — caisse sur goal, optimal |

Constantes typographiques : `FS_H1=18`, `FS_H2=14`, `FS_BODY=10`, `FS_LABEL=9` (en points). Rayons de coins : `RADIUS_MD=12` px.

---

### `gui.py`

#### Fonction `_charger_sprites()`

Charge les 10 sprites PNG depuis `assets/sprites/` et les redimensionne à `TILE × TILE` pixels (TILE = 64). Retourne un dictionnaire `{clé: QPixmap}`. Les clés manquantes sont absentes du dictionnaire (le rendu procédural prend le relais).

| Clé | Fichier | Élément |
|-----|---------|---------|
| `floor_0` / `floor_1` | `floor_0.png` / `floor_1.png` | Sol damier (cases pair/impair) |
| `wall` | `wall.png` | Mur |
| `target` | `target.png` | Case objectif vide |
| `crate` | `crate.png` | Caisse non placée |
| `crate_ok` | `crate_ok.png` | Caisse sur goal |
| `player_down/up/left/right` | `player_*.png` | Joueur orienté |

#### Classe `WinModal(QDialog)`

Boîte de dialogue affichée à la victoire.

| Attribut | Type | Description |
|----------|------|-------------|
| `result_code` | int | `RESTART=1` ou `NEXT=2` selon le choix |

Constructeur `__init__(level_name, moves, pushes, best_pushes=None, parent=None)` :
- `level_name` : nom du niveau (ex. "Niveau 3")
- `moves`, `pushes` : score du joueur
- `best_pushes` : nombre optimal de poussées selon A*. Si `None` (niveau résolu par le solveur ou calcul non terminé), la section "Meilleure solution" n'est pas affichée. Si le joueur a égalé ou battu la solution optimale (`pushes ≤ best_pushes`), le texte `✓ Optimal !` s'affiche en vert.

#### Classe `GameCanvas(QWidget)`

Widget de rendu du plateau.

| Attribut | Type | Description |
|----------|------|-------------|
| `engine` | SokobanEngine | Référence vers le moteur |
| `deadlock_warning` | bool | Affiche bordure rouge si True |
| `_sprites` | dict (classe) | Cache partagé des QPixmap |
| `_bfs_chemin` | list | File de directions BFS en cours |
| `_bfs_timer` | QTimer | 80 ms/pas — anime le BFS |
| `_player_dir` | str | Dernière direction ('down'/'up'/'left'/'right') |

Méthodes clés :
- `paintEvent` : redessine intégralement le plateau (sol damier → murs → goals → caisses → joueur → bordure).
- `mousePressEvent` : clic gauche → BFS vers la case cliquée.
- `_step_bfs` : exécute un pas BFS, émet `mouvement_effectue`.
- `annuler_bfs` : arrête le timer et vide la file.

#### Classe `SokobanApp(QWidget)`

Fenêtre principale. Gère clavier, HUD, navigation entre niveaux.

| Attribut | Type | Description |
|----------|------|-------------|
| `filename` | str | Chemin du niveau courant |
| `engine` | SokobanEngine | Moteur de jeu |
| `canvas` | GameCanvas | Widget de rendu |
| `sfx` | SFX | Effets sonores |
| `_all_levels` | list[str] | Liste triée (ordre naturel) des .xsb du dossier |
| `_level_idx` | int | Index du niveau courant dans `_all_levels` |
| `_best_pushes` | int \| None | Solution optimale pré-calculée en arrière-plan |
| `_solved_by_algo` | bool | True si le niveau a été résolu par le solveur |
| `_solve_token` | int | Jeton anti-collision pour le thread de pré-calcul |

Méthodes clés :
- `_update_hud()` : met à jour compteurs, label niveau, avertissement deadlock.
- `_montrer_victoire()` : affiche `WinModal` avec `level_name` et `best_pushes` (None si résolu par algo).
- `_precomputer_solution()` : lance un thread daemon qui exécute `resoudre()` sur un moteur frais et stocke le nombre de poussées optimal dans `_best_pushes`.
- `_lancer_resolution()` : lance le solveur A*, anime la solution, positionne `_solved_by_algo = True`.
- `keyPressEvent()` : dispatch des touches (Flèches / R / U / Y / M). Positionne `_solved_by_algo = False` à chaque appui (retour au contrôle manuel).

---

### `selecteur.py`

#### Classe `CarteNiveau(QFrame)`

Carte cliquable représentant un niveau dans le menu.

| Attribut | Description |
|----------|-------------|
| `filepath` | Chemin absolu du fichier .xsb |
| `_selected` | True si la carte est sélectionnée visuellement |
| `_hovered` | True pendant le survol souris |

Signal `cliquee(str filepath)` émis au clic gauche → charge le niveau immédiatement.

Contenu affiché : numéro extrait par regex (ex. "3"), nom complet du fichier, dimensions et nombre de caisses.

#### Classe `SelecteurNiveau(QDialog)`

Dialogue modal affichant une grille de `CarteNiveau`. **Un simple clic charge le niveau immédiatement** (pas de double-clic, pas de bouton "Charger"). Les fichiers sont triés par **ordre naturel** (level1 < level2 < … < level10 < level11) grâce à une clé de tri par découpage numérique (regex `r'(\d+)'`).

---

## 8. Interface graphique

### Interactions clavier / souris

| Action | Effet |
|--------|-------|
| Clic gauche sur une case | BFS animé vers la case (80 ms/pas) — figure imposée #9 |
| Flèches directionnelles | Déplacement d'un pas + orientation sprite |
| Toute touche pendant BFS | Annule le BFS, rend le contrôle immédiat |
| **R** | Redémarre le niveau |
| **U** | Undo — annule le dernier coup |
| **Y** | Redo — rétablit le coup annulé |
| **M** | Ouvre le sélecteur de niveaux |
| Bouton "Résoudre" | Lance le solveur A* (timeout 5 s), anime la solution |

### Retour visuel

- **Damier** : le sol alterne `floor_0` / `floor_1` selon la parité de `(r + c)`.
- **Sprite joueur** : change de direction selon la dernière touche directionnelle.
- **Bordure rouge + label `⚠ DEADLOCK !`** : quand `has_deadlock()` est vrai.
- **Boîte de victoire** : affiche le numéro du niveau, le score du joueur, et la "Meilleure solution" (nombre de poussées A*) si le joueur a joué manuellement. Si le joueur a atteint l'optimal, `✓ Optimal !` s'affiche en vert.
- **Rendu procédural** : si un sprite PNG est absent, chaque élément est dessiné géométriquement (rectangles, polygones, biseaux) — le jeu reste jouable sans assets.

---

## 9. Tests unitaires

Fichier : `tests/test_sokoban.py` — **34 tests, tous passants**.

Lancer les tests :
```bash
python -m unittest discover tests -v
# ou
python main.py test
```

| Classe de test | Méthode(s) testée(s) | Nb cas | Ce qui est vérifié |
|----------------|----------------------|--------|---------------------|
| `TestCollisions` | `try_move` | 6 | Mur, caisse→mur, caisse→caisse, poussée valide, case vide, retour False |
| `TestCompteurs` | `try_move` | 4 | Incréments `moves`/`pushes`, sans poussée, bloqué |
| `TestUndoRedo` | `undo`, `redo` | 7 | Positions, compteurs, piles vides, redo après undo, effacement redo |
| `TestVictoire` | `is_finished` | 2 | Victoire détectée, état initial non fini |
| `TestChargement` | `charger_niveau` | 5 | Fichier invalide/absent, reset compteurs, symboles `*` et `+` |
| `TestDeadlock` | `is_deadlock`, `has_deadlock` | 5 | Coin mur, caisse sur goal, espace ouvert, détection globale |
| `TestBFS` | `bfs_chemin_joueur` | 5 | Longueur minimale, contournement caisse, inaccessible, déjà sur place |

---

## 10. Génération de la documentation HTML

```bash
# Depuis la racine du projet
python -m pydoc -w modules.config
python -m pydoc -w modules.models
python -m pydoc -w modules.historique
python -m pydoc -w modules.niveau
python -m pydoc -w modules.engine
python -m pydoc -w modules.audio
python -m pydoc -w modules.theme
python -m pydoc -w modules.gui
python -m pydoc -w modules.selecteur
```

Les fichiers `.html` sont générés dans le répertoire courant.

---

## 11. Instructions pour la rédaction du rapport (LaTeX/PDF)

> **Cette section est destinée à Claude Web.**
> **Tâche : produire un fichier `.tex` complet et compilable** (via `pdflatex`) qui constitue le rapport du projet Sokoban. Tout le contenu nécessaire se trouve dans les sections 1 à 10 de ce document. Ne rien inventer ; ne pas reproduire de code source Python.

---

### Contexte du projet

- **Auteurs :** M. Huet et G. Choimet — ENSTA Bretagne, Projet Informatique 1ère année.
- **Sujet :** Implémentation du jeu Sokoban en Python 3 / PyQt5.
- **Destinataire :** le professeur encadrant, expert Python, non familier du projet.

---

### Préambule LaTeX à utiliser

Copier **exactement** ce préambule en tête du fichier `.tex` :

```latex
\documentclass[11pt, a4paper]{article}

\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[french]{babel}
\usepackage{ebgaramond}          % EB Garamond — conforme à la contrainte Garamond 11pt
\usepackage[
  top=2.5cm, bottom=2.5cm,
  inner=2.5cm, outer=3.5cm      % marge extérieure ≥ 3,5 cm
]{geometry}
\usepackage{microtype}           % justification fine
\usepackage{parskip}             % paragraphes séparés par espace, sans alinéa
\usepackage{setspace}
\singlespacing

\usepackage{booktabs}            % tableaux propres (\toprule, \midrule, \bottomrule)
\usepackage{array}
\usepackage{xcolor}
\usepackage{hyperref}
\hypersetup{
  colorlinks=true,
  linkcolor=black,
  urlcolor=black,
  pdftitle={Rapport Sokoban},
  pdfauthor={M. Huet et G. Choimet},
}

\usepackage{listings}
\lstset{
  language=Python,
  basicstyle=\small\ttfamily,    % courier, taille réduite
  keywordstyle=\bfseries,
  commentstyle=\itshape\color{gray},
  stringstyle=\color{black},
  frame=single,
  breaklines=true,
  showstringspaces=false,
  numbers=left,
  numberstyle=\tiny\color{gray},
  xleftmargin=1.5em,
}

\usepackage{graphicx}
\usepackage{float}
\usepackage{enumitem}

% Pas de souligné — gras pour titres, italique pour variables/méthodes
\newcommand{\methode}[1]{\textit{#1}}   % \methode{try\_move}
\newcommand{\classe}[1]{\textit{#1}}    % \classe{SokobanEngine}
\newcommand{\module}[1]{\texttt{#1}}    % \module{engine.py}
```

---

### Page de titre

```latex
\begin{document}

\begin{titlepage}
  \centering
  \vspace*{3cm}
  {\LARGE\bfseries Projet Informatique --- Sokoban\par}
  \vspace{1cm}
  {\large Implémentation en Python 3 / PyQt5\par}
  \vspace{2cm}
  {\large M. Huet \quad \& \quad G. Choimet\par}
  \vspace{0.5cm}
  {\normalsize ENSTA Bretagne --- 1\textsuperscript{ère} année\par}
  \vspace{0.5cm}
  {\normalsize Juin 2026\par}
  \vfill
\end{titlepage}

\tableofcontents
\newpage
```

---

### Structure du rapport — 5 sections imposées

Produire **exactement** ces 5 sections (`\section`), dans cet ordre, sans en ajouter d'autres au niveau supérieur.

#### Section 1 — Analyse du problème

`\section{Analyse du problème}`

Contenu à rédiger à partir des sections 1, 2 et 6.5 (PSPACE) de ce document :

- Définition du jeu Sokoban : règles, métriques (mouvements / poussées), format XSB.
- Objectifs du projet : jouabilité, undo/redo, détection de blocage, résolution automatique.
- Domaines d'application des techniques : BFS (navigation, robotique), A* (pathfinding, IA), Memento (éditeurs de texte), détection de deadlock (systèmes d'exploitation).
- **Limites** : mentionner explicitement la PSPACE-complétude de Sokoban (Culberson, 1997). Expliquer ce que PSPACE signifie, pourquoi cela interdit une résolution exacte en temps raisonnable, et comment le timeout de 5 secondes du solveur A* en découle. Mentionner aussi que la détection de deadlock (freeze + cases mortes) est heuristique et ne couvre pas tous les cas.

#### Section 2 — Description des classes

`\section{Description des classes}`

Contenu à rédiger à partir des sections 3, 4 et 7 de ce document :

- Présenter le **diagramme de classes** sous forme textuelle ou en `verbatim` (reproduire la hiérarchie de la section 4).
- Pour chaque module (dans l'ordre : `config`, `models`, `historique`, `niveau`, `engine`, `audio`, `theme`, `gui`, `selecteur`), décrire en 2 à 5 phrases : son rôle, ses classes, ses attributs principaux.
- Souligner les relations : **héritage** (`Player < MovableElement < Element`, etc.) et **composition** (`SokobanEngine` agrège `Niveau`, `Historique`, `Player`, `Box[]`).
- Justifier le découpage en modules (principe de responsabilité unique — SRP).

#### Section 3 — Description des méthodes importantes

`\section{Description des méthodes importantes}`

Contenu à rédiger à partir de la section 6 (algorithmes) et section 7 (méthodes) de ce document.

Traiter dans l'ordre, avec un `\subsection` par algorithme/thème :

1. **Pattern Memento — \methode{sauvegarder}, \methode{annuler}, \methode{retablir}** : expliquer les deux piles, le cycle de vie d'un état (snapshot dict), l'invariant undo/redo. Source : section 6.1.

2. **BFS joueur — \methode{bfs\_chemin\_joueur}** : expliquer le BFS (file FIFO, distance croissante, O(V+E)), son application au déplacement animé au clic, et ses autres usages dans le projet (`_accessibles`, `_bfs_path_entre`, BFS inverse). Source : section 6.2.

3. **Détection de freeze-deadlock — \methode{is\_deadlock}** : expliquer la notion de deadlock en Sokoban, l'algorithme récursif (deux axes, anti-cycle `visited`), et la variante `_is_deadlock_on` pour le solveur. Reproduire le pseudo-code de la section 6.3.

4. **Cases mortes statiques — \methode{\_calculer\_cases\_mortes}** : expliquer l'intuition (BFS inverse depuis les goals), l'algorithme (section 6.4), et son intérêt (élagage O(1) dans A*).

5. **Solveur A* — \methode{resoudre}** : expliquer f(n) = g(n) + h(n), l'heuristique de Manhattan (formule, admissibilité, optimalité garantie), les trois élagages (cases mortes, freeze dynamique, normalisation par zone), et le pré-calcul en arrière-plan (threading). Source : section 6.5.

6. **Règles de déplacement — \methode{try\_move}** : expliquer la logique (mur, poussée, Memento). Mentionner le retour booléen et son rôle dans la détection sonore et la mise à jour du HUD.

#### Section 4 — Description des tests

`\section{Tests unitaires}`

Contenu à rédiger à partir de la section 9 de ce document :

- Rappeler le cadre : `unittest`, fichier `tests/test_sokoban.py`, 34 tests, tous passants.
- Reproduire le tableau des 7 classes de test (section 9) dans un environnement `table` LaTeX avec `booktabs`.
- Commenter pour chaque classe ce qui est vérifié et pourquoi ce cas est important (ex. : `TestDeadlock` vérifie le corner-case "caisse sur goal → pas de deadlock", car sans cette vérification le jeu serait injouable).
- Conclure : résultat global, couverture des cas limites.

#### Section 5 — Diagramme de classes

`\section{Diagramme de classes}`

Reproduire le diagramme de la section 4 de ce document dans un environnement `verbatim` ou `lstlisting` (avec `language=` vide pour éviter la coloration) :

```
Element  ──────────────────────── (r, c, position, __repr__)
  └── MovableElement  ──────────  (+move_to)
        ├── Player  ─────────────  (+on_goal : bool)
        └── Box  ────────────────  (+box_id : int, +on_goal : bool)

Historique  ─────────────────────  (_annulations[], _retablissements[])

Niveau  ─────────────────────────  (walls, goals, boxes_initiales, rows, cols)

SokobanEngine  ──────────────────  composition
  ├── Niveau
  ├── Historique
  ├── Player
  └── list[Box]

SFX  ────────────────────────────  (sounds : dict)

WinModal(QDialog)  ──────────────  (result_code)
GameCanvas(QWidget)  ────────────  (engine, deadlock_warning, _sprites)
SokobanApp(QWidget)  ────────────  (engine, canvas, sfx, _best_pushes)
SelecteurNiveau(QDialog)  ───────
  └── grille de CarteNiveau(QFrame)
```

Compléter avec une phrase expliquant les deux types de relations (héritage et composition) et leur rôle dans la conception.

---

### Clôture du fichier LaTeX

```latex
\end{document}
```

---

### Règles typographiques strictes

| Règle | Application LaTeX |
|-------|------------------|
| Gras uniquement pour les titres de sections | `\section{}`, `\subsection{}` — ne pas utiliser `\textbf` dans le corps |
| Italique pour variables, noms de méthodes et classes | `\methode{nom}` ou `\textit{nom}` |
| Monospace pour les noms de fichiers et modules | `\module{engine.py}` ou `\texttt{nom}` |
| Code source : environnement `lstlisting` | Seulement pour les pseudo-codes et snippets courts (≤ 10 lignes) |
| Pas de souligné | Ne jamais utiliser `\underline` |
| Tables : style `booktabs` | `\toprule`, `\midrule`, `\bottomrule` — pas de `\hline` |
| Langue française | Guillemets : `\og ... \fg{}` ; tirets : `---` |

---

### Longueur cible

**≤ 10 pages** de texte rédigé (hors page de titre et table des matières). Les tableaux et pseudo-codes comptent dans la limite. Calibrer la densité des descriptions en conséquence : être concis sur les classes simples (`Element`, `SFX`), développer davantage sur les algorithmes (`is_deadlock`, A*).
