# PROJECT CONTEXT — Optimisation de Tournées (VRP)

## Cadre
CesiCDP répond à un appel à manifestation d'intérêt de l'ADEME sur les nouvelles solutions de mobilité. L'enjeu : décrocher de nouveaux marchés et financements en proposant une solution d'optimisation logistique à impact environnemental.

## Objectif
Résoudre un problème de **tournée de véhicules (VRP)** sur un réseau routier : visiter un sous-ensemble de villes et revenir au point de départ en **minimisant la durée totale**. Contexte : réduire les déplacements et la consommation de carburant pour des livraisons.

---

## Contraintes obligatoires
Ajouter **au minimum 2 contraintes** parmi :
- **Fenêtres temporelles** : chaque ville a un intervalle de disponibilité (ex. 8h–10h)
- **Coût/restriction d'arêtes** : certaines routes sont plus coûteuses ou interdites
- **Dépendances entre visites** : une ville ne peut être visitée qu'après une autre
- **Routes dynamiques** : coûts ou disponibilités qui changent pendant la résolution
- **Plusieurs véhicules** : plusieurs sous-tournées simultanées
- **Capacités véhicule** : chaque véhicule a une capacité de charge limite (si multi-véhicules)
- **Équilibrage de charge** : répartition équitable des villes entre véhicules (si multi-véhicules)
- Contrainte personnalisée validée par le tuteur

---

## Exigences du code Python (3 axes obligatoires)
1. **Génération d'instances aléatoires** — paramètres à choisir et justifier (graphes complets ou non, taille des liens, nombre de villes…)
2. **≥ 2 méthodes de résolution** différentes implémentées
3. **Étude statistique** du comportement expérimental des algorithmes

---

## Livrables

### Livrable 1 — Modélisation (check, non évalué)
Format : **Notebook Jupyter**
Validation : **réunion avec le tuteur** (pas un simple dépôt — échange oral pour valider la modélisation)
Contenu :
- Contexte + reformulation formelle du problème
- Représentation formelle des données, du problème, et de la fonction objectif
- Démonstration de la **complexité théorique**
- Prise en compte d'**au moins une contrainte supplémentaire** dès ce stade (conseil : intégrer les contraintes tôt pour gagner du temps sur le livrable final)
- Références bibliographiques
- ⚠️ Pas de méthodes de résolution ici

### Livrable 2 — Final (évalué)
Format : **Notebook Jupyter** (storytelling, code lisible, commenté, PEP)

**Partie 1 — Modélisation :**
- Modélisation formelle mise à jour (depuis livrable 1)
- Description des algorithmes de résolution choisis

**Partie 2 — Implémentation & Exploitation :**
- Implémentation d'**au moins 2 méthodes de résolution**
- Génération d'instances aléatoires (paramètres justifiés : graphes complets ou non, taille des liens…)
- Démonstration sur différents cas de test
- **Étude expérimentale complète** :
  - Plan d'expérience
  - Analyse des performances et limitations
  - Propositions d'amélioration justifiées

### Soutenance (évaluée)
- Présentation orientée résultats
- Démonstration du code en live (cas petits pour fluidité)
- Rappel contexte + objectifs → réalisations → résultats
- Transparence sur défis, étapes achevées/en cours/à venir
- **Planning/échéancier apprécié**

---

## Grille d'évaluation
| Note | Critère |
|------|---------|
| A | Programme fonctionnel + étude théorique de complexité + étude statistique |
| B | Programme fonctionnel + étude statistique (sans théorique) |
| C | Programme fonctionnel sans études |
| D | Programme non fonctionnel |

---

## Planning
| Échéance | Étape | Dans le scope du bloc ? |
|----------|-------|------------------------|
| Fin juin | Point d'avancement — présentation équipe | ✅ Oui |
| Fin juillet | Finalisation + dépôt dossier ADEME | ❌ Hors scope bloc |
| 1er septembre | Deadline finale ADEME | ❌ Hors scope bloc |

> Le bloc couvre uniquement : modélisation → conception algorithmique → implémentation → étude expérimentale → point fin juin.

---

## Contraintes techniques
- Langage : **Python**
- Format livrables : **Notebook Jupyter**
- Style : PEP 8, code lisible et commenté
- Chaque étudiant est individuellement responsable d'une solution complète
