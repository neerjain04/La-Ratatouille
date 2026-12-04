from django.shortcuts import render
from .models import  Recipe
from .forms import SearchForm
from django.db.models import F, Q, Count, Avg
from django.core.paginator import Paginator
from django.views import View


class SearchView(View):
    '''Handle search request'''

    def get(self, request):
        '''receive request and return response'''
        self.form = SearchForm(request.GET)
        self.request = request
        return render(
            request,
            "la_ratatouille_app/search.html",
            {
                "form": self.form,
                "recipe_page": self.handle_request()
            }
        )
    
    def handle_request(self):
        '''Validate form and run search'''
        recipe_page = None
        if len(self.request.GET) > 0 and self.form.is_valid():
            recipe_page = self.run_search()
        return recipe_page

    def run_search(self):
        '''Execute the search'''
        recipes = self.annotate(Recipe.objects)
        search_names = (s for s in dir(self.__class__) if s.startswith("search_by"))
        searches = (getattr(self.__class__, s) for s in search_names)
        for search in searches:
            recipes = search(self, recipes)
        recipes = self.sort_results(recipes)
        return self.paginate(recipes)

    def search_by_name(self, recipes):
        '''Search by recipe name'''
        name = self.form.cleaned_data.get("name")
        if name is not None:
            recipes = recipes.filter(name__istartswith=name)
        return recipes

    def search_by_max_prep_time(self, recipes):
        '''Search by max prep time'''
        max_prep_time = self.form.cleaned_data.get("max_prep_time")
        if max_prep_time is not None:
            recipes = recipes.filter(prep_time__lte=max_prep_time) 
        return recipes

    def search_by_tag(self, recipes):
        '''Search by tag'''
        tags = self.form.cleaned_data.get("tags")
        if len(tags) > 0:
            for tag in tags:
                recipes = recipes.filter(tags=tag)
        return recipes

    def search_by_rating(self, recipes):
        '''Search by min average rating'''
        min_rating = self.form.cleaned_data.get("min_rating")
        if min_rating is not None:
            recipes = recipes.filter(rating__gte=min_rating)
        return recipes

    def search_by_ingredient_count(self, recipes):
        '''Search by max ingredient count'''
        max_ingredient_count = self.form.cleaned_data.get("max_ingredient_count")
        if max_ingredient_count is not None:
            recipes = recipes.filter(ingredient_count__lte=max_ingredient_count)
        return recipes

    def search_by_dietary_restriction(self, recipes):
        '''Filter by dietary restriction for logged in users'''
        if self.request.user.is_authenticated:
            for restriction in self.request.user.dietary_restrictions.all():
                recipes = recipes.filter(tags=restriction)
        return recipes

    def search_by_ingredient(self, recipes):
        '''Search by ingredient'''
        ingredients = self.form.cleaned_data.get("ingredients")
        if len(ingredients) > 0:
                    for ingredient in ingredients:
                        recipes = recipes.filter(ingredients=ingredient)
        return recipes

    def search_by_calorie_count(self, recipes):
        '''Search by calorie count'''
        max_calories = self.form.cleaned_data.get("max_calories")
        if max_calories is not None:
            recipes = recipes.filter(calories_per_serving__lte=max_calories)
        return recipes
    
    def annotate(self, recipes):
        '''annotate with rating, ingredient count, and missing ingredient count'''
        recipes = recipes.annotate(rating=Avg("reviews__rating"))
        recipes = recipes.annotate(ingredient_count=Count("ingredients", distinct=True))
        # logged in users
        if self.request.user.is_authenticated:
            recipes = recipes.annotate(
                count_missing_ingredients=F("ingredient_count") - Count("ingredients", distinct=True,
                                            filter=Q(ingredients__users=self.request.user)))
        return recipes

    def sort_results(self, recipes):
        '''Sort the search results'''
        sort_criteria = self.form.cleaned_data.get("order_by")
        # only sort by missing ingredients for logged in users
        if not self.request.user.is_authenticated and sort_criteria == "count_missing_ingredients":
            sort_criteria = None
        # sort by name if no sort order given
        if sort_criteria == "" or sort_criteria is None:
            sort_criteria = "name"
        if sort_criteria in ("name", "-name"):
            recipes = recipes.order_by(sort_criteria)
        else:              
            recipes = recipes.order_by(sort_criteria, "name")
        return recipes

    def paginate(self, recipes):
        '''Get a page of results'''
        try:
            items_per_page = int(self.form.cleaned_data["items_per_page"])
        except (ValueError, KeyError):
            items_per_page = 10
        paginator = Paginator(recipes, items_per_page)
        try:
            page = int(self.request.GET["page"])
        except (ValueError, KeyError):
            page = 1
        return paginator.get_page(page)
       