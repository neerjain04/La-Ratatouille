# Food Recipes Dataset Loading Report

## Overview
Loading food recipes from `food_recipes.csv` into La-Ratatouille Django database.

## Dataset Details
- **Total CSV rows**: ~8,009 recipes
- **File size**: 18.5 MB
- **Source columns**: recipe_title, url, record_health, vote_count, rating, description, cuisine, course, diet, prep_time, cook_time, ingredients, instructions, author, tags, category

## Loading Process

### Data Mapping

| CSV Column | Database Model | Notes |
|-----------|----------------|-------|
| recipe_title | Recipe.name | Truncated to 50 chars |
| author | User | Creates fake user accounts with @recipes.local email domain |
| instructions | Recipe.instructions | Full text preserved |
| prep_time | Recipe.prep_time | Parsed from "15 M", "1 H" format to minutes |
| ingredients | RecipeIngredient + Ingredient | Pipe-separated parsing with caching |
| tags | RecipeTag + Tag | Pipe-separated parsing with caching |
| cook_time | Included in calorie estimation | Converted to minutes |

### Estimated/Default Values

| Field | Estimation Logic |
|-------|------------------|
| calories_per_serving | Base 250 cal + (time_factor * servings_factor // 2), capped 100-1500 |
| num_servings | Default: 2 servings |
| unit (ingredients) | Default: "unit" (generic unit) |
| quantity (ingredients) | Default: 1 unit |
| food_group (ingredients) | Default: "other" |

### User Account Creation

- **Username format**: Lowercase sanitized author name, truncated to 30 chars
- **Email format**: `{username}@recipes.local`
- **Sample usernames created**:
  - Divya Shivaraman → `divya_shivaraman@recipes.local`
  - Archana Doshi → `archana_doshi@recipes.local`
  - Ruby Pathak → `ruby_pathak@recipes.local`
  - Anonymous Chef → `anonymous_chef@recipes.local` (for missing authors)

### Performance Optimizations

1. **Caching**: User, ingredient, and tag objects are cached during import to avoid repeated database lookups
2. **Batch Progress**: Status updates every 500 recipes
3. **Transaction**: Entire import wrapped in `@transaction.atomic()` for consistency
4. **Error Handling**: Skips problematic rows without interrupting the full import

## Expected Output

After successful load:
```
✓ Successfully loaded ~7,000-8,000 recipes
✓ Skipped [duplicates/empty rows]
✓ Total users created: [number of unique authors]
✓ Total ingredients: [number of unique ingredients]
✓ Total tags: [number of unique tags]
```

## Database Models Affected

- **Recipe**: Main recipe records
- **User**: Author accounts (Django auth user model)
- **Ingredient**: Individual ingredients referenced by recipes
- **Tag**: Recipe tags/categories
- **RecipeIngredient**: Many-to-many junction with quantity/unit
- **RecipeTag**: Many-to-many junction for recipe tags
- **Unit**: Pre-populated with cup, tbsp, tsp, g, ml, piece, unit

## Verification Commands

Check data after loading:
```bash
python check_data.py
```

## File Output
- Loading output saved to: `load_output.txt`
