# Projet planification automatique

## Rendus

Fichiers ajoutés/modifiés lors du projet :

- [ASP.java](./src/fr/uga/pddl4j/examples/asp/ASP.java) - Implémentation A*
- [MonteCarlo.java](./src/fr/uga/pddl4j/examples/asp/MonteCarlo.java) - Implémentation Monte Carlo Tree Search
- [Node.java](./src/fr/uga/pddl4j/examples/asp/Node.java) - Implémentation Node
- [compare_planners.py](./compare_planners.py) - Script de comparaison


Les résultats de la comparaison sont dans le fichier [Résultats.pdf](./Résultats.pdf) les graphiques de résultats sont
disponibles dans le dossier [plots/](./plots)

## Exécution du script de comparaison

Assurez-vous d'avoir python et pip d'installé sur votre machine.

Installez les dépendances avec :

````shell
pip install matplotlib numpy
````

Enfin, dans un terminal situé dans le répertoire racine du repository, lancez le script avec :

````shell
python compare_planners.py
````

Si vous souhaitez modifier le timeout (30s par défaut), lancez le script avec :

````shell
# Timeout à 60s
python compare_planners.py --timeout 60
````
