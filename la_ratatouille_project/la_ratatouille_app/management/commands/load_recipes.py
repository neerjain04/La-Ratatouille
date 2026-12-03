import csv
import re
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from la_ratatouille_app.models import Recipe, Ingredient, Tag, RecipeIngredient, RecipeTag, Unit


class Command(BaseCommand):
    help = 'Load recipes from CSV file into the database'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='Path to the CSV file')

    def parse_time(self, time_str):
        """Convert time strings like '15 M' or '1 H' to minutes"""
        if not time_str:
            return 0
        time_str = time_str.strip().upper()
        
        # Handle hours
        if 'H' in time_str:
            match = re.search(r'(\d+)\s*H', time_str)
            if match:
                return int(match.group(1)) * 60
        
        # Handle minutes
        if 'M' in time_str:
            match = re.search(r'(\d+)\s*M', time_str)
            if match:
                return int(match.group(1))
        
        return 0

    def estimate_calories(self, prep_time, cook_time, num_servings):
        """Estimate calories per serving based on prep and cook time"""
        # Simple estimation: longer cooking times and more servings generally mean more calories
        total_time = self.parse_time(prep_time) + self.parse_time(cook_time)
        
        # Base calories + time factor + servings factor
        base_calories = 250
        time_factor = max(10, min(total_time // 5, 100))  # 10-100 based on time
        servings_factor = max(1, num_servings // 2)
        
        estimated = base_calories + (time_factor * servings_factor // 2)
        return max(100, min(estimated, 1500))  # Cap between 100-1500

    def get_or_create_user(self, author_name):
        """Get or create a user from author name"""
        if not author_name or author_name.strip() == '':
            # Create a default author if none provided
            return User.objects.get_or_create(
                username='anonymous_chef',
                defaults={'first_name': 'Anonymous', 'last_name': 'Chef', 'email': 'anonymous@recipes.local'}
            )[0]
        
        author_name = author_name.strip()
        # Create username from author name (lowercase, replace spaces with underscores)
        username = re.sub(r'[^a-z0-9_]', '', author_name.lower().replace(' ', '_'))[:30]
        
        # If username is empty after sanitization, use a generic one
        if not username:
            username = 'author_' + str(hash(author_name) % 10000)
        
        # Ensure uniqueness
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{counter}"
            counter += 1
        
        # Extract first and last name
        name_parts = author_name.split()
        first_name = name_parts[0] if len(name_parts) > 0 else 'Chef'
        last_name = ' '.join(name_parts[1:]) if len(name_parts) > 1 else ''
        
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': first_name[:30],
                'last_name': last_name[:30],
                'email': f'{username}@recipes.local'
            }
        )
        return user

    def parse_ingredients(self, ingredients_str):
        """Parse pipe-separated ingredients into a list"""
        if not ingredients_str:
            return []
        return [ing.strip() for ing in ingredients_str.split('|') if ing.strip()]

    def parse_tags(self, tags_str):
        """Parse pipe-separated tags into a list"""
        if not tags_str:
            return []
        return [tag.strip() for tag in tags_str.split('|') if tag.strip()]

    @transaction.atomic
    def handle(self, *args, **options):
        csv_file = options['csv_file']
        
        # Ensure common units exist
        units_to_create = {
            'cup': 'cup',
            'tbsp': 'tbsp',
            'tsp': 'tsp',
            'g': 'g',
            'ml': 'ml',
            'piece': 'piece',
            'unit': 'unit',
        }
        
        for abbr, name in units_to_create.items():
            Unit.objects.get_or_create(abbr=abbr, defaults={'name': name})

        created_count = 0
        skipped_count = 0
        user_cache = {}  # Cache users to avoid repeated lookups
        ingredient_cache = {}  # Cache ingredients
        tag_cache = {}  # Cache tags
        default_unit = Unit.objects.get(abbr='unit')
        
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row_num, row in enumerate(reader, start=2):  # start=2 because header is row 1
                    try:
                        recipe_title = row.get('recipe_title', '').strip()
                        if not recipe_title:
                            skipped_count += 1
                            continue
                        
                        # Truncate title to 50 chars for model constraint
                        recipe_title_short = recipe_title[:50]
                        
                        # Check if recipe already exists
                        if Recipe.objects.filter(name=recipe_title_short).exists():
                            skipped_count += 1
                            continue

                        # Get or create author (with caching)
                        author_name = row.get('author', '').strip()
                        if author_name not in user_cache:
                            user_cache[author_name] = self.get_or_create_user(author_name)
                        user = user_cache[author_name]
                        
                        # Parse times
                        prep_time = self.parse_time(row.get('prep_time', '0'))
                        cook_time = self.parse_time(row.get('cook_time', '0'))
                        
                        # Estimate servings
                        num_servings = 2  # Default servings
                        
                        # Estimate calories
                        calories = self.estimate_calories(
                            row.get('prep_time', '0'),
                            row.get('cook_time', '0'),
                            num_servings
                        )
                        
                        # Get instructions
                        instructions = row.get('instructions', '').strip()
                        if not instructions:
                            instructions = "See original recipe online"
                        
                        # Create recipe
                        recipe = Recipe.objects.create(
                            name=recipe_title_short,
                            instructions=instructions,
                            calories_per_serving=calories,
                            num_servings=num_servings,
                            prep_time=prep_time,
                            user=user,
                            ai_generated=False
                        )
                        
                        # Add ingredients
                        ingredients_list = self.parse_ingredients(row.get('ingredients', ''))
                        
                        for ing_name in ingredients_list:
                            if ing_name:
                                ing_name_short = ing_name[:50]
                                # Use cache
                                if ing_name_short not in ingredient_cache:
                                    ingredient, _ = Ingredient.objects.get_or_create(
                                        name=ing_name_short,
                                        defaults={'food_group': Ingredient.FoodGroup.OTHER}
                                    )
                                    ingredient_cache[ing_name_short] = ingredient
                                else:
                                    ingredient = ingredient_cache[ing_name_short]
                                
                                RecipeIngredient.objects.get_or_create(
                                    recipe=recipe,
                                    ingredient=ingredient,
                                    defaults={
                                        'unit': default_unit,
                                        'quantity': 1
                                    }
                                )
                        
                        # Add tags
                        tags_list = self.parse_tags(row.get('tags', ''))
                        for tag_name in tags_list:
                            if tag_name:
                                tag_name_short = tag_name[:50]
                                # Use cache
                                if tag_name_short not in tag_cache:
                                    tag, _ = Tag.objects.get_or_create(name=tag_name_short)
                                    tag_cache[tag_name_short] = tag
                                else:
                                    tag = tag_cache[tag_name_short]
                                
                                RecipeTag.objects.get_or_create(recipe=recipe, tag=tag)
                        
                        created_count += 1
                        
                        if created_count % 500 == 0:
                            self.stdout.write(f'✓ Processed {created_count} recipes...')
                    
                    except Exception as e:
                        skipped_count += 1
                        if row_num % 1000 == 0:
                            self.stdout.write(f'Row {row_num}: Error - {str(e)[:50]}')
                        continue
        
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f'File not found: {csv_file}'))
            return
        
        self.stdout.write(self.style.SUCCESS(
            f'\n✓ Successfully loaded {created_count} recipes\n'
            f'✓ Skipped {skipped_count} rows\n'
            f'✓ Total users created: {User.objects.filter(email__endswith="@recipes.local").count()}\n'
            f'✓ Total ingredients: {Ingredient.objects.count()}\n'
            f'✓ Total tags: {Tag.objects.count()}'
        ))
