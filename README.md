# Etude d'optimisation du problème CRVP

Résolution du **Problème de Tournées de Véhicules avec Capacité** (CVRP) — projet académique réalisé en réponse à un appel à projets ADEME sur l'optimisation logistique et la réduction de l'empreinte carbone des transports.

Le CVRP consiste à planifier les tournées d'une flotte de véhicules depuis un dépôt pour livrer un ensemble de clients, en minimisant la distance totale tout en respectant les contraintes de capacité de chaque véhicule.

## Fonctionnalités

- Génération aléatoire d'instances paramétrables
- Résolution exacte par **Programmation Linéaire en Nombres Entiers** (PLNE) via PuLP / CBC
- Résolution approchée par **Recuit Simulé** (3 opérateurs : relocate, swap, 2-opt)
- Étude expérimentale comparative (calibration, performance, scalabilité)
- Interface web interactive pour visualiser et tester les solutions

## Structure

```
notebook/   # Notebooks Jupyter : modélisation (L1) et étude expérimentale (L2)
src/        # Application web Flask
docs/       # Contexte projet et consignes
```

## Installation

```bash
pip install -r requirements.txt
```

## Utilisation

### Notebooks

```bash
jupyter notebook
```

Ouvrir `notebook/01_livrable1.ipynb` (modélisation formelle) puis `notebook/02_livrable2.ipynb` (implémentation et étude expérimentale).

### Application web

```bash
python src/main.py
```

L'interface est accessible sur `http://localhost:5000`. Elle permet de configurer une instance, choisir l'algorithme (PLNE ou Recuit Simulé), et visualiser les tournées et courbes de convergence.

## Équipe

BOYER Guyllem · CARLIER Maxime · LAWRYNOWICZ Eliott
