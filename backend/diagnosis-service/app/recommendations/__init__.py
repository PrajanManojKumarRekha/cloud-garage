"""Ranked recommendations: ask the model for five fixes and check what it returns."""

from app.recommendations.context import Component, ProjectContext, SourceFile
from app.recommendations.generation import RecommendationResult, RecommendationsFailed, generate_recommendations
from app.recommendations.prompting import BadComponents, BuiltPrompt, build_prompt, build_retry_prompt
from app.recommendations.validation import validate_recommendation_list

__all__ = [
    "BadComponents",
    "BuiltPrompt",
    "Component",
    "ProjectContext",
    "RecommendationResult",
    "RecommendationsFailed",
    "SourceFile",
    "build_prompt",
    "build_retry_prompt",
    "generate_recommendations",
    "validate_recommendation_list",
]
