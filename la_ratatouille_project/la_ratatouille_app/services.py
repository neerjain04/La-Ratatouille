"""
Service classes from the class diagram. They work as controllers:
a view calls a service, and the service hands the work to its operation class.
"""
from .operations import RecipeOperation


class RecipeService:
    """Controller for the recipe use cases (class diagram: RecipeService)."""

    def __init__(self):
        self.recipe_operation = RecipeOperation()

    def scale_batch(self, recipe_id, multiplier):
        """
        3.1.31 Adjust Batch Size (class diagram: RecipeService.scaleBatch).
        Checks the multiplier, then gets the scaled ingredients from RecipeOperation.
        """
        if not isinstance(multiplier, int) or multiplier < 1:
            raise ValueError("The batch size must be a whole number of at least 1.")
        return self.recipe_operation.scale_batch(recipe_id, multiplier)
