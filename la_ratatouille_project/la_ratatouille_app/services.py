"""Application operations corresponding to the class diagram."""

from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Favorite, Review
from .pantry import Pantry


class RecipeOperation:
    @staticmethod
    def edit_recipe(form, ingredient_formset):
        with transaction.atomic():
            recipe = form.save()
            recipe.tags.set(form.cleaned_data["tags"])
            ingredient_formset.save()
        return recipe

    @staticmethod
    def delete_recipe(recipe):
        recipe.delete()

    @staticmethod
    def scale_batch(recipe, multiplier):
        return recipe.scale_batch(multiplier)

    @staticmethod
    def get_missing_ingredients(recipe, pantry, multiplier=1):
        return recipe.get_missing_ingredients(pantry, multiplier)


class RecipeService(RecipeOperation):
    @staticmethod
    def calculate_average_rating(recipe):
        return recipe.calculate_average_rating()


class ReviewOperation:
    @staticmethod
    def save_review(user, recipe, rating):
        # Both review fields represent the same value; the database generates review_value.
        rating = Review._meta.get_field("rating").clean(rating, None)
        return Review.objects.update_or_create(
            user=user, recipe=recipe, defaults={"rating": rating},
        )[0]


class ReviewService(ReviewOperation):
    @staticmethod
    def update_review(user, recipe, rating):
        return ReviewOperation.save_review(user, recipe, rating)

    @staticmethod
    def edit_content(review, comment):
        review.comment = comment
        review.save(update_fields=["comment"])

    @staticmethod
    def add_comment(user, recipe, rating, comment):
        rating = Review._meta.get_field("rating").clean(rating, None)
        with transaction.atomic():
            review, created = Review.objects.get_or_create(
                user=user, recipe=recipe, defaults={"rating": rating, "comment": comment},
            )
            if not created:
                if review.comment:
                    raise ValidationError("You have already commented on this recipe.")
                ReviewService.edit_content(review, comment)
        return review


class UserOperation:
    @staticmethod
    def add_recipe(user, form, ingredient_formset):
        with transaction.atomic():
            recipe = form.save(commit=False)
            recipe.user = user
            recipe.save()
            recipe.tags.set(form.cleaned_data["tags"])
            ingredient_formset.instance = recipe
            ingredient_formset.save()
        return recipe

    edit_recipe = staticmethod(RecipeService.edit_recipe)
    delete_recipe = staticmethod(RecipeService.delete_recipe)
    add_review = staticmethod(ReviewService.add_comment)
    edit_review = staticmethod(ReviewService.edit_content)

    @staticmethod
    def remove_review(review):
        ReviewService.edit_content(review, "")

    @staticmethod
    def favorite_recipe(user, recipe):
        return Favorite.objects.get_or_create(user=user, recipe=recipe)[0]

    @staticmethod
    def unfavorite_recipe(user, recipe):
        Favorite.objects.filter(user=user, recipe=recipe).delete()

    @staticmethod
    def add_ingredient_to_pantry(user, ingredient, quantity, unit=None):
        return Pantry(user).add_ingredient(ingredient, quantity, unit)


class UserService(UserOperation):
    @staticmethod
    def sign_up(request, form):
        user = form.save()
        login(request, user)
        return user

    @staticmethod
    def login(request, username, password):
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
        return user

    @staticmethod
    def login_user(request, user):
        login(request, user)

    @staticmethod
    def logout(request):
        logout(request)

    @staticmethod
    def update_profile(form, photo_form):
        with transaction.atomic():
            form.save()
            photo_form.save()

    @staticmethod
    def delete_profile(request):
        user = request.user
        logout(request)
        user.delete()
