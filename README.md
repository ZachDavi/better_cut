# Better Cut Tool

Outil Maya (PySide6) qui étend le Multi-Cut : sépare le mesh, bouche le trou,
supprime un morceau et écarte les morceaux avec un offset en direct.

## Installation

1. Copie `main.py`, `ui.py` et `cut.py` dans le même dossier
   (par exemple `Documents/maya/scripts`).
2. Dans Maya, ouvre le Script Editor (onglet Python).
3. Lance :

   import sys
   sys.path.append(r"C:/chemin/vers/le/dossier")
   import main

## Utilisation

1. Sélectionne un mesh (ou choisis-le dans la liste).
2. Clique sur **Toggle Super Cut** et fais ta coupe (slice ou edge loop).
3. Choisis les options : Fill Hole, Poke, Delete, Offset.
4. Utilise le slider pour écarter les morceaux.

## Prérequis

Maya 2025 ou plus récent (PySide6).