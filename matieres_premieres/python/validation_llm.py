"""
Validation et enrichissement des données de matières premières avec un LLM local.
Utilise Ollama (gratuit, local, unlimited) pour classifier et valider les données.

Installation :
  pip install pydantic pydantic-ai ollama
  ollama pull qwen2.5:7b  (ou un autre modèle)
  ollama serve  (en arrière-plan)

Utilisation :
  python3 validation_llm.py --mode classify --fichier data/mp.json
  python3 validation_llm.py --mode validate --fichier data/mp.json
  python3 validation_llm.py --mode analyze --fichier data/mp.json
"""

import json
import sys
from pathlib import Path
from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field
import argparse


# ==================== Schémas de validation ====================

class Categorie(str, Enum):
    """Catégories de matières premières."""
    METAUX_PRECIEUX = "métaux précieux"
    METAUX_INDUSTRIELS = "métaux industriels"
    ENERGIE = "énergie"
    AGRICOLE = "agricole"
    CHIMIQUE = "chimique"
    CONSTRUCTION = "construction"
    AUTRE = "autre"


class ClassificationMP(BaseModel):
    """Schéma de classification d'une matière première."""
    nom: str = Field(..., description="Nom de la matière première")
    categorie: Categorie = Field(..., description="Catégorie principale")
    sous_categorie: Optional[str] = Field(None, description="Sous-catégorie (ex: 'acier', 'pétrole')")
    description: str = Field(..., description="Description courte de la matière première")
    risques_majeurs: list[str] = Field(..., description="Risques identifiés (volatilité, concentration, géopolitique)")
    confiance: float = Field(..., ge=0, le=1, description="Score de confiance (0-1)")


class AnalysePrixMP(BaseModel):
    """Schéma d'analyse de prix d'une matière première."""
    nom: str
    tendance: str = Field(..., description="Tendance globale: 'hausse', 'baisse', 'stable'")
    volatilite: str = Field(..., description="Volatilité: 'faible', 'modérée', 'élevée'")
    raisons: list[str] = Field(..., description="Raisons identifiées de la tendance")
    prediction: Optional[str] = Field(None, description="Prédiction court terme (si possible)")


class ValidationDonnees(BaseModel):
    """Schéma de validation de cohérence des données."""
    nom: str
    est_coherent: bool = Field(..., description="Les données sont-elles cohérentes ?")
    problemes: list[str] = Field(..., description="Problèmes identifiés (s'il y en a)")
    suggestions: list[str] = Field(..., description="Suggestions d'amélioration")


# ==================== Agent LLM ====================

try:
    from pydantic_ai import Agent
    from pydantic_ai.models.ollama import OllamaModel
    HAS_PYDANTIC_AI = True
except ImportError:
    HAS_PYDANTIC_AI = False
    print("⚠️  pydantic-ai non installé. Installer avec : pip install pydantic-ai")


def creer_agent_classification():
    """Crée un agent pour classifier les matières premières."""
    if not HAS_PYDANTIC_AI:
        return None

    model = OllamaModel(
        model_name="qwen2.5:7b",
        base_url="http://localhost:11434",
    )

    return Agent(
        model,
        result_type=ClassificationMP,
        retries=3,
        system_prompt=(
            "Tu es expert en matières premières. Classifie et enrichis les données de manière fiable. "
            "Recopie exactement le nom fourni. "
            "Choisis une catégorie appropriée parmi : métaux précieux, métaux industriels, énergie, agricole, chimique, construction. "
            "Fournis une description brève mais précise. "
            "Identifie les risques majeurs (volatilité des prix, concentration du marché, géopolitique, impact climatique). "
            "Donne un score de confiance basé sur la quantité de données disponibles (0 = très incertain, 1 = très certain)."
        ),
    )


def creer_agent_analyse_prix():
    """Crée un agent pour analyser les tendances de prix."""
    if not HAS_PYDANTIC_AI:
        return None

    model = OllamaModel(
        model_name="qwen2.5:7b",
        base_url="http://localhost:11434",
    )

    return Agent(
        model,
        result_type=AnalysePrixMP,
        retries=3,
        system_prompt=(
            "Tu es analyste économique spécialisé en matières premières. "
            "Analyse les tendances de prix sur la base des données historiques. "
            "Identifie la tendance générale : hausse, baisse ou stable. "
            "Évalue la volatilité : faible (< 10%), modérée (10-30%), élevée (> 30%). "
            "Fournis les raisons identifiées (demande croissante, production réduite, etc.). "
            "Si possible, propose une prédiction court terme basée sur les tendances."
        ),
    )


def creer_agent_validation():
    """Crée un agent pour valider la cohérence des données."""
    if not HAS_PYDANTIC_AI:
        return None

    model = OllamaModel(
        model_name="qwen2.5:7b",
        base_url="http://localhost:11434",
    )

    return Agent(
        model,
        result_type=ValidationDonnees,
        retries=3,
        system_prompt=(
            "Tu es validateur de données en matières premières. "
            "Vérifie la cohérence des données fournies. "
            "Identifie les incohérences (prix aberrants, données manquantes suspectes, etc.). "
            "Fournis des suggestions d'amélioration ou de corrections. "
            "Sois strict sur la cohérence mais juste dans les évaluations."
        ),
    )


# ==================== Traitement des fichiers ====================

def charger_donnees(fichier: str) -> dict:
    """Charge les données JSON."""
    path = Path(fichier)
    if not path.exists():
        print(f"❌ Fichier non trouvé : {fichier}")
        sys.exit(1)

    with open(path) as f:
        return json.load(f)


def sauvegarder_resultats(resultats: list, output: str):
    """Sauvegarde les résultats en JSON."""
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w') as f:
        json.dump(
            [r.model_dump() if hasattr(r, 'model_dump') else r for r in resultats],
            f,
            indent=2,
            default=str,
        )

    print(f"✅ Résultats sauvegardés : {output_path}")


# ==================== Modes de traitement ====================

def mode_classify(fichier: str):
    """Mode : classifier les matières premières."""
    if not HAS_PYDANTIC_AI:
        print("❌ pydantic-ai requis pour ce mode")
        return

    print("🔄 Classification des matières premières...")
    agent = creer_agent_classification()
    donnees = charger_donnees(fichier)

    resultats = []
    matieres = donnees.get("matieres", []) if isinstance(donnees, dict) else donnees[:10]  # Limite pour test

    for i, matiere in enumerate(matieres[:5], 1):  # Test sur 5 premières
        nom = matiere.get("nom") if isinstance(matiere, dict) else matiere
        print(f"  [{i}] Classification de {nom}...")

        try:
            resultat = agent.run_sync(f"Classifie la matière première : {nom}")
            resultats.append(resultat.data)
            print(f"       → {resultat.data.categorie}")
        except Exception as e:
            print(f"       ❌ Erreur : {e}")

    sauvegarder_resultats(resultats, "matieres_premieres/data/classifications.json")


def mode_validate(fichier: str):
    """Mode : valider la cohérence des données."""
    if not HAS_PYDANTIC_AI:
        print("❌ pydantic-ai requis pour ce mode")
        return

    print("🔄 Validation des données...")
    agent = creer_agent_validation()
    donnees = charger_donnees(fichier)

    resultats = []
    # À adapter selon la structure de vos données
    print("   Mode validation : À implémenter selon votre structure de données")


def mode_analyze(fichier: str):
    """Mode : analyser les prix."""
    if not HAS_PYDANTIC_AI:
        print("❌ pydantic-ai requis pour ce mode")
        return

    print("🔄 Analyse des prix...")
    agent = creer_agent_analyse_prix()
    donnees = charger_donnees(fichier)

    print("   Mode analyse : À implémenter selon votre structure de données")


def mode_demo():
    """Mode démo : montre la structure sans LLM."""
    print("\n📋 Schémas de validation disponibles :\n")

    print("1️⃣  ClassificationMP (Classification)")
    print(json.dumps(ClassificationMP.model_json_schema(), indent=2))

    print("\n2️⃣  AnalysePrixMP (Analyse de prix)")
    print(json.dumps(AnalysePrixMP.model_json_schema(), indent=2))

    print("\n3️⃣  ValidationDonnees (Validation)")
    print(json.dumps(ValidationDonnees.model_json_schema(), indent=2))

    print("\n✅ Installation requise :")
    print("   pip install pydantic pydantic-ai ollama")
    print("   ollama pull qwen2.5:7b")
    print("   ollama serve")


# ==================== Main ====================

def main():
    parser = argparse.ArgumentParser(
        description="Validation et enrichissement LLM des données de matières premières"
    )
    parser.add_argument(
        "--mode",
        choices=["classify", "validate", "analyze", "demo"],
        default="demo",
        help="Mode de traitement"
    )
    parser.add_argument(
        "--fichier",
        default="matieres_premieres/data/mp.json",
        help="Fichier de données à traiter"
    )

    args = parser.parse_args()

    if args.mode == "demo":
        mode_demo()
    elif args.mode == "classify":
        mode_classify(args.fichier)
    elif args.mode == "validate":
        mode_validate(args.fichier)
    elif args.mode == "analyze":
        mode_analyze(args.fichier)


if __name__ == "__main__":
    main()
