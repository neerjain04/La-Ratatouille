from .forms import SignUpForm
from django.contrib.auth.views import LoginView
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from .pantry import Pantry
from .services import RecipeService, ReviewService, UserService
from .models import Ingredient, Recipe, Review, Favorite, Profile
from .forms import (
    BatchSizeForm, PantryItemForm, SearchForm, ReviewForm,
    RatingForm, RecipeForm, RecipeIngredientFormSet,
)
from django.db.models import F, Q, Count, Avg
from django.core.paginator import Paginator
from django.contrib.auth.models import User
from django import forms


# Home page
def index(request):
    if not request.user.is_authenticated:
        return redirect("login")

    return render(request, "la_ratatouille_app/home.html")

# Add Comment
@login_required
def add_comment(request, recipe_id):

    if request.method != "POST":
        return HttpResponse("Invalid request.", status=405)

    recipe = get_object_or_404(Recipe, id=recipe_id)
    form = ReviewForm(request.POST)

    if form.is_valid():

        try:
            UserService.add_review(
                request.user, recipe, form.cleaned_data["rating"], form.cleaned_data["comment"]
            )
        except ValidationError as error:
            return HttpResponse(error.messages[0], status=400)

        return redirect("recipe_detail", recipe_id=recipe_id)

    return HttpResponse("Invalid rating or comment.", status=400)


# Remove Comment
@login_required
def remove_comment(request, review_id):

    if request.method != "POST":
        return HttpResponse("Invalid request.", status=405)

    # Find the review belonging to the logged-in user
    review = get_object_or_404(
        Review,
        id=review_id,
        user=request.user
    )

    # Remove only the comment, keeping the rating
    UserService.remove_review(review)

    return redirect("recipe_detail", recipe_id=review.recipe.id)


# Search Recipes
def search(request):
    '''Handle search requests'''
    form = SearchForm(request.GET)
    context = {"form": form, "recipe_page": None}
    if len(request.GET) > 0 and form.is_valid():
        # user entered search terms
        name = form.cleaned_data.get("name")
        ingredients = form.cleaned_data.get("ingredients")
        tags = form.cleaned_data.get("tags")
        min_rating = form.cleaned_data.get("min_rating")
        max_ingredient_count = form.cleaned_data.get("max_ingredient_count")
        max_prep_time = form.cleaned_data.get("max_prep_time")
        recipes = Recipe.objects

        if name is not None:
            recipes = recipes.filter(name__istartswith=name)
        if max_prep_time is not None:
            recipes = recipes.filter(prep_time__lte=max_prep_time) 
        if len(ingredients) > 0:
            for ingredient in ingredients:
                recipes = recipes.filter(ingredients=ingredient)
        if len(tags) > 0:
            for tag in tags:
                recipes = recipes.filter(tags=tag)

        recipes = Recipe.objects.filter(id__in=recipes.values_list("id"))

        # annotate with avg rating and ingredient count
        recipes = recipes.annotate(
            rating=Avg("reviews__rating"),
            ingredient_count=Count("ingredients", distinct=True))
        if min_rating is not None:
            recipes = recipes.filter(rating__gte=min_rating)
        if max_ingredient_count is not None:
            recipes = recipes.filter(ingredient_count__lte=max_ingredient_count)

        # logged in users
        if request.user.is_authenticated:
            # filter by dietary restrictions
            for restriction in request.user.dietary_restrictions.all():
                recipes = recipes.filter(tags=restriction)

            # annotate with missing ingredient count
            recipes = recipes.annotate(
                count_missing_ingredients=F("ingredient_count") - Count("ingredients", distinct=True,
                                            filter=Q(ingredients__users=request.user)))
  
        sort_criteria = form.cleaned_data.get("order_by")
        # sort by name if no sort order given
        if sort_criteria == "" or sort_criteria is None:
            sort_criteria = "name"
        if sort_criteria in ("name", "-name"):
            recipes = recipes.order_by(sort_criteria)
        else:              
            recipes = recipes.order_by(sort_criteria, "name")

        items_per_page = form.cleaned_data.get("items_per_page", 10)
        paginator = Paginator(recipes, items_per_page)
        page = request.GET.get("page", 1)
        recipe_page = paginator.get_page(page)
        context["recipe_page"] = recipe_page
    return render(request, "la_ratatouille_app/search.html", context)


# Edit Comment
@login_required
def edit_comment(request, review_id):

    # Find the review belonging to the logged-in user
    review = get_object_or_404(
        Review,
        id=review_id,
        user=request.user
    )

    # Only allow editing existing comments
    if not review.comment:
        return HttpResponse("No comment to edit.", status=400)

    if request.method == "POST":

        # Get the updated comment
        new_comment = request.POST.get("comment", "").strip()

        if not new_comment:
            return HttpResponse("Comment cannot be empty.", status=400)

        # Update only the comment
        UserService.edit_review(review, new_comment)

        # Return to the recipe page
        return redirect("recipe_detail", recipe_id=review.recipe.id)

    return render(request, "la_ratatouille_app/edit_comment.html", {
        "review": review
    })


# Favorite Recipe
@login_required
def favorite_recipe(request, recipe_id):

    # Only allow form submissions
    if request.method != "POST":
        return HttpResponse("Invalid request.", status=405)

    # Find the recipe
    recipe = get_object_or_404(Recipe, id=recipe_id)

    # Add the recipe to user's favorites
    UserService.favorite_recipe(request.user, recipe)

    # Return to the recipe page
    return redirect("recipe_detail", recipe_id=recipe_id)

# Unfavorite Recipe
@login_required
def unfavorite_recipe(request, recipe_id):

    # Only allow form submissions
    if request.method != "POST":
        return HttpResponse("Invalid request.", status=405)

    # Find the recipe
    recipe = get_object_or_404(Recipe, id=recipe_id)

    # Remove the recipe from user's favorites
    UserService.unfavorite_recipe(request.user, recipe)

    # Return to the recipe page
    return redirect("recipe_detail", recipe_id=recipe_id)


# ---------------------------------------------------------------- Pantry (UC 52, 54, 55)
@login_required
def pantry(request):
    """Show the user's pantry and handle the add/edit form (UC 52)."""
    my_pantry = Pantry(request.user)
    form = PantryItemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        item = UserService.add_ingredient_to_pantry(
            request.user, data["ingredient"], data["quantity"], data["unit"]
        )
        if item is None:
            messages.success(request, f"Removed {data['ingredient']}.")
        else:
            messages.success(request, f"Pantry now has {item.quantity} {item.unit or ''} {item.ingredient}.")
        return redirect("pantry")
    return render(request, "la_ratatouille_app/pantry.html", {"items": my_pantry.items(), "form": form})


@login_required
@require_POST
def pantry_remove_item(request, ingredient_id):
    """UC 52 alternate flow: remove one ingredient."""
    ingredient = get_object_or_404(Ingredient, pk=ingredient_id)
    if Pantry(request.user).remove_ingredient(ingredient):
        messages.success(request, f"Removed {ingredient} from your pantry.")
    return redirect("pantry")


@login_required
def pantry_delete(request):
    """UC 55: GET shows a confirmation page, POST empties the pantry."""
    if request.method == "POST":
        count = Pantry(request.user).delete()
        messages.success(request, f"Deleted your pantry ({count} ingredients).")
        return redirect("pantry")
    return render(request, "la_ratatouille_app/pantry_confirm_delete.html")


# ---------------------------------------------------------------- Recipe page (UC 51, 53)
@login_required
def recipe_detail(request, recipe_id):
    """UC 51: ?servings=N rescales the ingredients. UC 53: lists what the pantry is missing."""
    recipe = get_object_or_404(Recipe, pk=recipe_id)
    batch_form = BatchSizeForm(request.GET or None, initial={"servings": recipe.num_servings})
    servings = batch_form.cleaned_data["servings"] if batch_form.is_valid() else recipe.num_servings
    multiplier = recipe.multiplier_for(servings)
    user_review = Review.objects.filter(user=request.user, recipe=recipe).first()
    context = {
        "recipe": recipe, "batch_form": batch_form, "servings": servings,
        "lines": RecipeService.scale_batch(recipe, multiplier),
        "missing": RecipeService.get_missing_ingredients(recipe, Pantry(request.user), multiplier),
        "reviews": recipe.reviews.select_related("user"),
        "review_form": ReviewForm(),
        "rating_form": RatingForm(initial={"rating": user_review.rating} if user_review else None),
        "user_review": user_review,
        "average_rating": RecipeService.calculate_average_rating(recipe),
        "is_favorite": Favorite.objects.filter(user=request.user, recipe=recipe).exists(),
    }
    return render(request, "la_ratatouille_app/recipe_detail.html", context)

# User Authentication

class UserLoginView(LoginView):
    def form_valid(self, form):
        UserService.login_user(self.request, form.get_user())
        return redirect(self.get_success_url())


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            UserService.sign_up(request, form)
            return redirect("pantry")
    else:
        form = SignUpForm()

    return render(request, "la_ratatouille_app/signup.html", {"form": form})


def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = UserService.login(request, username, password)

        if user is not None:
            return redirect("index")
        else:
            return render(request, "la_ratatouille_app/login.html", {
                "error": "Invalid username or password."
            })

    return render(request, "la_ratatouille_app/login.html")


@require_POST
def user_logout(request):
    UserService.logout(request)
    return redirect("login")


@login_required
def my_recipes(request):
    recipes = Recipe.objects.filter(user=request.user).order_by("name", "id")
    return render(request, "la_ratatouille_app/recipe_list.html", {
        "recipes": recipes, "title": "My recipes",
    })


@login_required
def favorite_recipes(request):
    recipes = Recipe.objects.filter(favorites__user=request.user).order_by("name", "id")
    return render(request, "la_ratatouille_app/recipe_list.html", {
        "recipes": recipes, "title": "Favorite recipes",
    })


@login_required
def recipe_create(request):
    form = RecipeForm(request.POST or None)
    ingredient_formset = RecipeIngredientFormSet(request.POST or None)
    form_valid = form.is_valid() if request.method == "POST" else False
    ingredients_valid = ingredient_formset.is_valid() if request.method == "POST" else False
    if form_valid and ingredients_valid:
        recipe = UserService.add_recipe(request.user, form, ingredient_formset)
        messages.success(request, "Recipe added.")
        return redirect("recipe_detail", recipe_id=recipe.pk)
    return render(request, "la_ratatouille_app/recipe_form.html", {
        "form": form, "ingredient_formset": ingredient_formset, "title": "Add recipe",
    })


@login_required
def recipe_edit(request, recipe_id):
    # A user can only change a recipe that they created.
    recipe = get_object_or_404(Recipe, pk=recipe_id, user=request.user)
    form = RecipeForm(request.POST or None, instance=recipe)
    ingredient_formset = RecipeIngredientFormSet(request.POST or None, instance=recipe)
    form_valid = form.is_valid() if request.method == "POST" else False
    ingredients_valid = ingredient_formset.is_valid() if request.method == "POST" else False
    if form_valid and ingredients_valid:
        recipe = UserService.edit_recipe(form, ingredient_formset)
        messages.success(request, "Recipe updated.")
        return redirect("recipe_detail", recipe_id=recipe.pk)
    return render(request, "la_ratatouille_app/recipe_form.html", {
        "form": form, "ingredient_formset": ingredient_formset, "title": "Edit recipe",
    })


@login_required
def recipe_delete(request, recipe_id):
    recipe = get_object_or_404(Recipe, pk=recipe_id, user=request.user)
    if request.method == "POST":
        UserService.delete_recipe(recipe)
        messages.success(request, "Recipe deleted.")
        return redirect("my_recipes")
    return render(request, "la_ratatouille_app/recipe_confirm_delete.html", {"recipe": recipe})
class EditProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["username", "email"]


class EditProfilePhotoForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["photo"]


@login_required
def profile(request):
    user_profile = Profile.objects.filter(user=request.user).first()
    return render(request, "la_ratatouille_app/profile.html", {"user_profile": user_profile})


@login_required
def edit_profile(request):
    user_profile = Profile.objects.filter(user=request.user).first()
    if user_profile is None:
        user_profile = Profile(user=request.user)
    if request.method == "POST":
        form = EditProfileForm(request.POST, instance=request.user)
        photo_form = EditProfilePhotoForm(request.POST, request.FILES, instance=user_profile)
        form_valid = form.is_valid()
        photo_valid = photo_form.is_valid()
        if form_valid and photo_valid:
            UserService.update_profile(form, photo_form)
            return redirect("profile")
    else:
        form = EditProfileForm(instance=request.user)
        photo_form = EditProfilePhotoForm(instance=user_profile)

    return render(
        request,
        "la_ratatouille_app/edit_profile.html",
        {"form": form, "photo_form": photo_form},
    )


@login_required
@require_POST
def rate_recipe(request, recipe_id):
    recipe = get_object_or_404(Recipe, pk=recipe_id)
    form = RatingForm(request.POST)
    if form.is_valid():
        ReviewService.update_review(request.user, recipe, form.cleaned_data["rating"])
        messages.success(request, "Your rating was saved.")
    else:
        messages.error(request, "Choose a rating from 1 to 5 stars.")
    return redirect("recipe_detail", recipe_id=recipe.pk)


@login_required
@require_POST
def delete_account(request):
    UserService.delete_profile(request)
    return redirect("index")
