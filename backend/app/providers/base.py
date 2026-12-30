from abc import ABC, abstractmethod
from typing import Dict, List

from app.models.schemas import Ingredient, MealCombo


class BaseProvider(ABC):
    """Where the engine gets one region's data: JSON today, a store API later."""

    @abstractmethod
    def get_config(self) -> dict: ...

    @abstractmethod
    def get_ingredients(self) -> Dict[str, Ingredient]: ...

    @abstractmethod
    def get_meals(self) -> List[MealCombo]: ...
