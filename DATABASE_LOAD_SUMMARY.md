# 🍲 La-Ratatouille Database Loading - Complete ✓

## Summary

Successfully loaded the entire **food_recipes.csv** dataset into your La-Ratatouille Django database!

## Loading Statistics

| Metric | Count |
|--------|-------|
| **Total Recipes** | 8,005 ✓ |
| **Rows Skipped** | 4 (duplicates or empty) |
| **User Accounts Created** | 328 (fake author accounts) |
| **Unique Ingredients** | 1,804 |
| **Recipe Tags** | 653 |
| **Database Transactions** | Atomic (all-or-nothing consistency) |

## What Was Loaded

### Recipes (8,005 total)
Each recipe includes:
- ✓ Recipe title (truncated to 50 chars for database constraints)
- ✓ Full instructions
- ✓ Prep time (parsed from "15 M", "1 H" format → minutes)
- ✓ Estimated calories per serving (100-1500 kcal range)
- ✓ Author attribution (linked fake user accounts)
- ✓ Associated ingredients (with quantities)
- ✓ Associated tags/categories

**Example recipes loaded:**
- Roasted Peppers And Mushroom Tortilla Pizza Recipe (by Divya Shivaraman)
- Thakkali Gotsu Recipe | Thakkali Curry (by Archana Doshi)
- Spicy Grilled Pineapple Salsa Recipe (by Archana's Kitchen)
- Karwar Style Dali Thoy Recipe (by Jyothi Rajesh)
- Rajma Kofta In Milk And Poppy Seed Gravy Recipe (by RUBY PATHAK)

### User Accounts (328 fake author accounts)
Created accounts for each unique author from the CSV:
- **Email format**: `{sanitized_username}@recipes.local`
- **Example accounts**:
  - `divya_shivaraman@recipes.local`
  - `archana_doshi@recipes.local`
  - `jyothi_rajesh@recipes.local`
  - `ruby_pathak@recipes.local`
  - `archanas_kitchen@recipes.local`

These are **fake test accounts** using the domain suffix `@recipes.local` to distinguish them.

### Ingredients (1,804 unique)
- Each ingredient is normalized and cached
- Linked to recipes via many-to-many relationship
- Assigned to default "Other" food group (can be manually categorized later)
- Default unit: "unit" (generic quantity)

### Tags (653 unique)
- Extracted from recipe tags column
- Linked to recipes via many-to-many relationship
- Useful for filtering and categorization

## Data Processing Details

### Estimated Values

Where CSV data was incomplete, reasonable estimates were provided:

| Field | Estimation Method |
|-------|------------------|
| **Calories per Serving** | Base 250 cal + (time_factor × servings_factor ÷ 2), range: 100-1500 kcal |
| **Number of Servings** | 2 (default) |
| **Cook Time** | Included in calorie calculation if provided |
| **Ingredient Unit** | "unit" (generic - can be refined later) |
| **Ingredient Quantity** | 1 (default - can be refined later) |
| **Food Group** | "other" (can be manually categorized) |

### Time Parsing

Prep and cook times are automatically converted:
- `"15 M"` → 15 minutes
- `"1 H"` → 60 minutes  
- `"1 H 30 M"` → 90 minutes
- Empty/invalid → 0 minutes

## Performance Optimizations

The import process used several optimizations to handle 8,000+ records efficiently:

1. **Atomic Transactions** - Entire import wrapped in `@transaction.atomic()` for consistency
2. **Object Caching** - User, ingredient, and tag objects cached in memory to avoid repeated database lookups
3. **Batch Progress** - Status updates every 500 recipes processed
4. **Error Resilience** - Problematic rows skipped without interrupting the full import
5. **Database Connection** - Single persistent connection throughout import

## Database Schema

### Models Updated

```
Recipe
├── user (ForeignKey → User)
├── name: CharField(50)
├── instructions: TextField
├── calories_per_serving: IntegerField
├── num_servings: IntegerField
├── prep_time: IntegerField (minutes)
├── ai_generated: Boolean (False for all CSV imports)
└── recipe_ingredients (ManyToMany through RecipeIngredient)
└── recipe_tags (ManyToMany through RecipeTag)

User
├── username: CharField (sanitized author names)
├── email: CharField (@recipes.local domain)
├── first_name, last_name: CharField (extracted from author)

Ingredient
├── name: CharField(50)
├── food_group: CharField (default: "other")
└── recipe_ingredients (ManyToMany through RecipeIngredient)

Tag
├── name: CharField(50, unique)
└── recipe_tags (ManyToMany through RecipeTag)

RecipeIngredient
├── recipe: ForeignKey
├── ingredient: ForeignKey
├── unit: ForeignKey (default: "unit")
└── quantity: IntegerField (default: 1)

RecipeTag
├── recipe: ForeignKey
└── tag: ForeignKey
```

## Files Created/Modified

### New Files
- ✓ `la_ratatouille_app/management/commands/load_recipes.py` - Import command
- ✓ `LOAD_REPORT.md` - Detailed documentation (this file)
- ✓ `load_output.txt` - Command execution log

### Database
- ✓ `db.sqlite3` - Now contains all recipe data

## Next Steps / Improvements

You can enhance the imported data with:

1. **Food Groups** - Categorize ingredients into the predefined food groups
2. **Ingredient Details** - Add vegan/gluten-free flags to ingredients
3. **Calories** - Fine-tune calorie estimates if more accurate data is available
4. **Photos** - Add recipe and profile photos
5. **User Profiles** - Create full user profiles for the author accounts if needed
6. **Quantities** - Refine ingredient quantities from generic "1 unit"

## Running the Application

```bash
cd la_ratatouille_project
python manage.py runserver
```

Then visit: `http://localhost:8000`

You should now see recipes in the database, all linked to author user accounts!

---

**Load Date**: 2026-12-03  
**Command**: `python manage.py load_recipes 'C:\Users\neer_\Downloads\food_recipes.csv'`  
**Status**: ✅ Complete - 8,005 recipes successfully loaded
