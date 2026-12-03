"""
La-Ratatouille Database Access Examples
========================================

After loading food_recipes.csv, here are useful Django ORM queries
to access and work with the imported data.
"""

from django.contrib.auth.models import User
from la_ratatouille_app.models import Recipe, Ingredient, Tag, RecipeIngredient

# ============================================================================
# RECIPE QUERIES
# ============================================================================

# Get all recipes
all_recipes = Recipe.objects.all()

# Get recipe count
recipe_count = Recipe.objects.count()  # 8005

# Get a specific recipe
recipe = Recipe.objects.get(name__startswith="Roasted Peppers")

# Get recipes by author
divya_recipes = Recipe.objects.filter(user__first_name="Divya")

# Get recipes with prep time less than 15 minutes
quick_recipes = Recipe.objects.filter(prep_time__lt=15)

# Get recipes sorted by calories (highest to lowest)
high_cal_recipes = Recipe.objects.order_by('-calories_per_serving')

# Get recipes with specific tag
pizza_recipes = Recipe.objects.filter(recipe_tags__tag__name="Pizza Recipes")

# Get recipes with specific ingredient
egg_recipes = Recipe.objects.filter(
    recipe_ingredients__ingredient__name__icontains="Egg"
).distinct()

# ============================================================================
# USER/AUTHOR QUERIES
# ============================================================================

# Get all authors (created from CSV)
authors = User.objects.filter(email__endswith="@recipes.local")

# Get author count
author_count = authors.count()  # 328

# Get recipes by specific author
author = User.objects.get(username="divya_shivaraman")
author_recipes = Recipe.objects.filter(user=author)

# Get authors with most recipes
from django.db.models import Count
top_authors = User.objects.filter(
    email__endswith="@recipes.local"
).annotate(
    recipe_count=Count('recipes')
).order_by('-recipe_count')[:10]

# ============================================================================
# INGREDIENT QUERIES
# ============================================================================

# Get all unique ingredients
all_ingredients = Ingredient.objects.all()

# Count ingredients
ingredient_count = Ingredient.objects.count()  # 1804

# Find recipes containing specific ingredient
oil_recipes = Recipe.objects.filter(
    recipe_ingredients__ingredient__name__icontains="oil"
).distinct()

# Get all ingredients for a recipe
recipe = Recipe.objects.first()
ingredients = recipe.recipe_ingredients.all()
for ri in ingredients:
    print(f"{ri.ingredient.name}: {ri.quantity} {ri.unit.abbr if ri.unit else ''}")

# Find ingredients without food group classification (default is "other")
unclassified = Ingredient.objects.filter(
    food_group=Ingredient.FoodGroup.OTHER
)

# ============================================================================
# TAG QUERIES
# ============================================================================

# Get all tags
all_tags = Tag.objects.all()

# Count tags
tag_count = Tag.objects.count()  # 653

# Find recipes with specific tag
vegetarian = Recipe.objects.filter(recipe_tags__tag__name="Vegetarian Recipes")

# Find recipes with multiple tags
spicy_vegetarian = Recipe.objects.filter(
    recipe_tags__tag__name__in=["Vegetarian Recipes", "Spicy Recipes"]
).distinct()

# Get tags for a recipe
recipe = Recipe.objects.first()
recipe_tags = recipe.recipe_tags.all()

# ============================================================================
# AGGREGATION QUERIES
# ============================================================================

# Get average calories per recipe
from django.db.models import Avg
avg_calories = Recipe.objects.aggregate(Avg('calories_per_serving'))

# Get recipes grouped by prep time
recipes_by_time = Recipe.objects.values('prep_time').annotate(
    count=Count('id')
).order_by('prep_time')

# Find most common ingredients
from django.db.models import Count
top_ingredients = Ingredient.objects.annotate(
    recipe_count=Count('recipe_ingredients')
).order_by('-recipe_count')[:20]

# ============================================================================
# FILTERING EXAMPLES
# ============================================================================

# Quick recipes (< 10 min prep)
quick = Recipe.objects.filter(prep_time__lt=10)

# Low calorie recipes (< 300 cal)
low_cal = Recipe.objects.filter(calories_per_serving__lt=300)

# Medium prep time (15-30 min)
medium_prep = Recipe.objects.filter(prep_time__gte=15, prep_time__lte=30)

# Recipes by calorie range
high_cal = Recipe.objects.filter(calories_per_serving__gte=600)

# ============================================================================
# CREATE/UPDATE OPERATIONS
# ============================================================================

# Create a new recipe
new_recipe = Recipe.objects.create(
    name="My Custom Recipe",
    instructions="Step 1: ... Step 2: ...",
    calories_per_serving=350,
    num_servings=4,
    prep_time=20,
    user=User.objects.first(),
    ai_generated=False
)

# Add ingredients to recipe
olive_oil = Ingredient.objects.get(name__icontains="Olive Oil")
unit = Unit.objects.get(abbr="tbsp")
RecipeIngredient.objects.create(
    recipe=new_recipe,
    ingredient=olive_oil,
    unit=unit,
    quantity=2
)

# Add tags to recipe
tag = Tag.objects.get(name="Vegetarian Recipes")
RecipeTag.objects.create(recipe=new_recipe, tag=tag)

# ============================================================================
# USAGE IN VIEWS
# ============================================================================

# Example Django view to display recipes
def recipe_list(request):
    recipes = Recipe.objects.all().order_by('-calories_per_serving')
    context = {'recipes': recipes}
    return render(request, 'recipe_list.html', context)

# Example to display recipe details
def recipe_detail(request, pk):
    recipe = Recipe.objects.get(pk=pk)
    ingredients = recipe.recipe_ingredients.select_related('ingredient', 'unit')
    tags = recipe.recipe_tags.select_related('tag')
    context = {
        'recipe': recipe,
        'ingredients': ingredients,
        'tags': tags
    }
    return render(request, 'recipe_detail.html', context)

# ============================================================================
# OPTIMIZATION TIPS
# ============================================================================

"""
1. Use select_related() for ForeignKey lookups:
   recipes = Recipe.objects.select_related('user').all()

2. Use prefetch_related() for ManyToMany:
   recipes = Recipe.objects.prefetch_related('recipe_ingredients').all()

3. Combine them for complex queries:
   recipes = Recipe.objects.select_related('user').prefetch_related(
       'recipe_ingredients__ingredient',
       'recipe_tags__tag'
   ).all()

4. Use only() to fetch specific fields:
   recipes = Recipe.objects.only('name', 'calories_per_serving')

5. Use values() to get dictionaries:
   recipe_data = Recipe.objects.values('name', 'calories_per_serving')
"""

# ============================================================================
# MANAGEMENT COMMANDS
# ============================================================================

"""
Run the data loading command:
    python manage.py load_recipes /path/to/food_recipes.csv

Check database stats:
    python manage.py shell
    >>> from la_ratatouille_app.models import Recipe
    >>> Recipe.objects.count()
    8005
"""
