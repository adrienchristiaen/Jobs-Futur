"""Erreurs du domaine."""


class InvalidPanelError(ValueError):
    """Les données d'emploi sont incohérentes (valeur négative, doublon, vide...)."""


class InsufficientHistoryError(ValueError):
    """L'historique fourni est trop court pour le modèle demandé."""
