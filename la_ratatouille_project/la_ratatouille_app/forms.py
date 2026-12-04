from django import forms
from django.forms import inlineformset_factory
from .models import Ingredient, Tag, Review, Unit, Recipe, RecipeIngredient
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

# Search Form
class SearchForm(forms.Form):
    order_by = forms.ChoiceField(
        label="Sort by",
        choices=(("name", "Alphabetical (A->Z)"),
            ("-name", "Alphabetical (Z->A)"),
            ("ingredient_count", "Ingredient count (lowest first)"),
            ("prep_time", "Preparation Time (lowest first)"),
            ("rating", "Rating (lowest first)"),
            ("-rating", "Rating (highest first)"),
            ("count_missing_ingredients", "Missing ingredient count")),
        required=False,
    )

    items_per_page = forms.TypedChoiceField(
        label="Recipes per page",
        choices=((i, i) for i in (10, 20, 50, 100)),
        required=False,
        initial=10,
        coerce=int,
    )

    name = forms.CharField(
        label="Name",
        required=False,
    )

    ingredients = forms.ModelMultipleChoiceField(
        label="Ingredients",
        queryset=Ingredient.objects.order_by("name"),
        widget=forms.SelectMultiple(attrs={"placeholder": "Select ingredients..."}),
        required=False,
    )

    tags = forms.ModelMultipleChoiceField(
        label="Tag",
        queryset=Tag.objects.order_by("name"),
        widget=forms.SelectMultiple(attrs={"placeholder": "Select tags..."}),
        required=False,
    )

    min_rating = forms.FloatField(
        label="Minimum rating",
        required=False,
        validators=[MinValueValidator(limit_value=1), MaxValueValidator(limit_value=5)],
    )

    max_ingredient_count = forms.IntegerField(
        label="Maximum ingredient count",
        required=False,
        validators=[MinValueValidator(limit_value=1),],
    )

    max_prep_time = forms.IntegerField(
        label="Maximum preparation time",
        required=False,
        validators=[MinValueValidator(limit_value=1),],
    )

    max_calories = forms.IntegerField(
        label="Maximum calories per serving",
        required=False,
        validators=[MinValueValidator(limit_value=1),],
    )

# Review Form
class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(
        choices=[
            (1, "1 Star"),
            (2, "2 Stars"),
            (3, "3 Stars"),
            (4, "4 Stars"),
            (5, "5 Stars")
        ],
        coerce=int,
        required=True
    )

    class Meta:
        model = Review
        fields = ["rating", "comment"]
        widgets = {
            "comment": forms.Textarea(
                attrs={"placeholder": "Write your comment here..."}
            )
        }
        required=False

def grouped_ingredient_choices(ingredients, empty_label="---------"):
    """Choices for an ingredient menu split into food groups: one <optgroup> per group, in FoodGroup order."""
    by_group = {code: [] for code in Ingredient.FoodGroup.values}
    for ingredient in ingredients:
        by_group.get(ingredient.food_group, by_group["other"]).append((ingredient.pk, ingredient.name))
    return [("", empty_label)] + [
        (label, by_group[code]) for code, label in Ingredient.FoodGroup.choices if by_group[code]
    ]


class PantryItemForm(forms.Form):
    """Add an ingredient or change its amount. Quantity 0 removes it."""
    ingredient = forms.ModelChoiceField(queryset=Ingredient.objects.order_by("name"))
    quantity = forms.IntegerField(min_value=0)
    unit = forms.ModelChoiceField(queryset=Unit.objects.order_by("name"), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ingredient"].choices = grouped_ingredient_choices(self.fields["ingredient"].queryset)


class AIRecipeForm(forms.Form):
    """Options for the recipe AI."""
    main_ingredient = forms.ModelChoiceField(queryset=Ingredient.objects.order_by("name"), required=False,
                                             help_text="Leave blank to let the AI pick from your pantry.")
    use_pantry = forms.BooleanField(required=False, initial=True, label="Prefer what's in my pantry")
    servings = forms.IntegerField(min_value=1, max_value=12, initial=4)
    size = forms.IntegerField(min_value=4, max_value=15, initial=10, label="Number of ingredients")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["main_ingredient"].choices = grouped_ingredient_choices(
            self.fields["main_ingredient"].queryset, empty_label="Let the AI choose")



class EditProfileForm(forms.ModelForm):
    photo = forms.ImageField(
        required=False,
        label="Profile photo",
        help_text="Choose a JPEG, PNG, or WebP image up to 5 MB.",
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
    )

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo is None:
            return None
        if photo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Choose an image no larger than 5 MB.")
        if photo.image.format not in {"JPEG", "PNG", "WEBP"}:
            raise forms.ValidationError("Choose a JPEG, PNG, or WebP image.")
        return photo

    class Meta:
        model = User
        fields = ["username", "email"]


class SignUpForm(UserCreationForm):
    # Add an email field to the signup form
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    # Make sure an email is not already registered
    def clean_email(self):
        email = self.cleaned_data["email"]

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("This email is already registered.")

        return email
class RecipeForm(forms.ModelForm):
    """Validate the details a user supplies when adding or editing a recipe."""
    calories_per_serving = forms.IntegerField(min_value=0)
    num_servings = forms.IntegerField(min_value=1, label="Servings")
    prep_time = forms.IntegerField(min_value=0, label="Preparation time (minutes)")
    tags = forms.ModelMultipleChoiceField(queryset=Tag.objects.all(), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["tags"].initial = self.instance.tags.all()

    class Meta:
        model = Recipe
        fields = ["name", "instructions", "calories_per_serving", "num_servings", "prep_time"]


class RecipeIngredientForm(forms.ModelForm):
    quantity = forms.IntegerField(min_value=1)

    class Meta:
        model = RecipeIngredient
        fields = ["ingredient", "quantity", "unit"]


RecipeIngredientFormSet = inlineformset_factory(
    Recipe, RecipeIngredient, form=RecipeIngredientForm,
    extra=3, min_num=1, validate_min=True, can_delete=True,
)


class RatingForm(forms.Form):
    rating = forms.TypedChoiceField(
        choices=[(value, f"{value} star{'s' if value != 1 else ''}") for value in range(1, 6)],
        coerce=int,
        label="Your rating",
    )
