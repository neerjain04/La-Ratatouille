"""
Operation classes from the class diagram.
Each one does the work its service class asks for.
"""
from . import models   # whole module: models.py also imports this file


class RecipeOperation:
    """Works on recipes for RecipeService (class diagram: RecipeOperation)."""

    def scale_batch(self, recipe_id, multiplier):
        """
        3.1.31 Adjust Batch Size (class diagram: RecipeOperation.scaleBatch).
        Returns [(ingredient, unit, scaled quantity)] for multiplier x the recipe.
        Nothing is saved; the stored recipe stays the same.
        """
        recipe = models.Recipe.objects.get(pk=recipe_id)
        return [
            (ri.ingredient, ri.unit, ri.quantity * multiplier)
            for ri in recipe.recipe_ingredients.select_related("ingredient", "unit")
        ]
