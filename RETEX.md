# Retour d’expérience – Projet Triangulator

## 1. Organisation et déroulement du développement

J’ai commencé le projet par les tests liés aux conversions binaires et numériques. Ces fonctionnalités étant au cœur des échanges de données entre les différents composants, il me semblait essentiel de vérifier en priorité que les informations étaient correctement encodées et décodées, sans perte ni modification.

Dans un premier temps, j’ai choisi d’utiliser les structures de données natives de Python, notamment les listes et les tuples. Mon idée était de privilégier la simplicité pour obtenir rapidement une première version fonctionnelle, puis d’envisager l’utilisation de classes dédiées si cela devenait nécessaire.

Une fois les fonctionnalités d’encodage et de décodage testées, je me suis concentré sur la triangulation. J’ai écrit des tests couvrant les différents cas prévus dans mon plan de test, ainsi qu’une fonction permettant de vérifier la validité des triangles générés. Cette vérification porte notamment sur la présence de trois sommets distincts, sur la validité des indices et sur le fait que les trois points ne soient pas colinéaires.

J’ai ensuite abordé les tests d’intégration, en commençant par vérifier les différents codes de retour du service `PointSetManager`. Cela m’a permis de prendre en compte les différents scénarios de communication entre les services, et pas uniquement le cas nominal.

## 2. Choix techniques et qualité du code

J’ai fait le choix de définir des exceptions spécifiques plutôt que de m’appuyer uniquement sur l’exception générique `Exception`. Par exemple, l’utilisation d’une exception comme `InvalidPointSetError` permet de distinguer clairement les erreurs et de vérifier qu’un test échoue ou réussit pour la bonne raison. Cela rend également le comportement du programme plus explicite et facilite la gestion des erreurs dans les différentes couches de l’application.

Concernant l’ordre d’implémentation, j’ai finalement suivi la progression suivante :

1. Définition des exceptions ;
2. Implémentation des encodeurs et décodeurs binaires ;
3. Implémentation de la géométrie et de la triangulation ;
4. Développement du client HTTP `PointSetManager` ;
5. Création de l’application Flask et de ses routes.

J’avais initialement essayé de commencer directement par la triangulation. Cependant, je me suis rapidement rendu compte que les fonctionnalités d’encodage et de décodage étaient nécessaires pour pouvoir tester correctement le traitement des données. J’ai donc réorganisé mon travail pour commencer par ces fonctionnalités fondamentales.

Avec le recul, cet ordre de développement était pertinent : il m’a permis de construire progressivement les différentes couches du service, en m’appuyant sur des fonctionnalités déjà testées.

## 3. Automatisation de la validation

J’ai également décidé d’automatiser une partie du processus de validation grâce à un workflow GitHub Actions, défini dans `.github/workflows/ci.yml`.

Ce workflow est exécuté à chaque `push` et à chaque `pull_request`. Il automatise plusieurs vérifications :

- Installation des dépendances du projet ;
- Exécution des tests ;
- Vérification du taux de couverture du code ;
- Analyse de la qualité du code avec Ruff ;
- Génération de la documentation.

Cette automatisation permet de détecter plus rapidement les régressions et les problèmes de qualité. Elle garantit également que les tests et la documentation sont vérifiés après chaque modification, avant l'intégration d'un changement dans le projet.

## 4. Utilisation des LLM

J’ai utilisé des LLM pour m’assister dans la génération d’une grande partie du code de base. Cela m’a permis d’accélérer l’implémentation des différentes fonctionnalités et de disposer rapidement d’une première structure du projet.

J’ai toutefois voulu conserver la maîtrise de la partie validation : je me suis imposé de ne pas modifier les tests que j’avais déjà écrits pour les faire correspondre à l’implémentation générée. Je souhaitais ainsi éviter d’adapter les tests au comportement du code plutôt que de vérifier que le code respectait les comportements attendus.

Cette approche m’a permis de conserver une séparation entre la définition des attentes, exprimée par les tests, et leur implémentation.

## 5. Bilan des tests et de la couverture

Après avoir terminé l'implémentation du code de base, le taux de couverture était de **83 %**. J’ai ensuite identifié les parties du code qui n’étaient pas encore couvertes et écrit les tests correspondants.

Cette démarche m’a permis d’atteindre une couverture de **100 %**.

Je considère que cette progression est positive, car elle montre l’intérêt d’utiliser la couverture comme un indicateur pour repérer les chemins d’exécution qui n’ont pas encore été testés. Elle m’a également poussé à réfléchir aux cas d’erreur et aux comportements moins fréquents, qui peuvent facilement être oubliés lorsqu’on se concentre uniquement sur le fonctionnement nominal.

Il faut néanmoins garder à l’esprit qu’une couverture de 100 % ne garantit pas à elle seule l’absence de bugs : la pertinence des scénarios et la qualité des assertions restent essentielles.

## 6. Bilan personnel et améliorations possibles

Globalement, je pense avoir bien organisé le développement en avançant progressivement des fonctionnalités les plus fondamentales vers les composants plus complexes. Le fait de commencer par les conversions binaires, puis de passer à la triangulation et enfin aux communications HTTP et à l’application Flask, m’a permis de mieux isoler les problèmes.

Je considère également comme un point positif le fait d’avoir écrit les tests avant ou pendant l’implémentation, et d’avoir conservé ces tests indépendants du code généré avec l’aide des LLM. La définition d’exceptions spécifiques et l’automatisation des vérifications avec GitHub Actions ont aussi contribué à rendre le projet plus fiable et plus facile à maintenir.

Avec le recul, plusieurs points pourraient cependant être améliorés :

- **Mieux anticiper les dépendances entre les fonctionnalités :** mon premier essai consistant à commencer par la triangulation m’a montré qu’il était important d'identifier plus tôt les fonctionnalités nécessaires pour pouvoir tester chaque composant.
- **Structurer les tests dès le début :** une organisation claire entre tests unitaires, tests d’intégration et tests de bout en bout permet de mieux identifier l’origine des erreurs et de faciliter leur correction.
- **Définir plus précisément les contrats entre composants :** les formats binaires, les exceptions et les codes de retour doivent être clairement établis avant l'implémentation afin d'éviter les incohérences entre les différents modules.
- **Vérifier plus systématiquement le code généré par les LLM :** même si la génération de code fait gagner du temps, chaque partie doit être comprise, relue et confrontée aux tests et aux spécifications.

Pour une prochaine expérience de ce type, je conserverais donc l’approche orientée tests, mais je consacrerais davantage de temps au début du projet à la définition des interfaces, des cas limites et de l’organisation des tests. Cela permettrait de réduire les réorganisations en cours de développement et de rendre le travail encore plus fluide.