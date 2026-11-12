# La Ratatouille

La Ratatouille is a Django cookbook and pantry application for finding recipes and tracking the ingredients you have.

## Run locally

Install Python and, from the repository root, create a virtual environment and install the project dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd la_ratatouille_project
python manage.py migrate
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Sign up for an account or log in with an existing one. To stop the server, press `Ctrl+C` in its terminal. Run `python manage.py migrate` again after pulling changes that include new migrations.

Ingredients, units, and tags must already exist before they can be selected in forms. To manage them, create an administrator with `python manage.py createsuperuser`, sign in at `/admin/`, and add them there.

## Using the application

- **Account and profile:** Sign up with a username, email, and password. From Profile, edit your username, email, and photo, log out, or delete your account.
- **Pantry:** Add an existing ingredient with an amount and optional unit. Adding it again updates its amount; entering zero removes it. You can also remove individual ingredients or clear the pantry.
- **Search:** Search by name, ingredients, tags, minimum rating, maximum ingredient count, or maximum preparation time. Results can be sorted and paginated. Signed-in users see a count of ingredients missing from their pantry; dietary restrictions stored for the user also filter results.
- **Recipes:** Use Add recipe to enter details, tags, and at least one ingredient with a quantity. My Recipes lists your recipes. On a recipe page, its owner can edit it or delete it after confirmation.
- **Recipe details:** Change the serving count to see scaled ingredient amounts without changing the saved recipe. The page compares the required amounts with your pantry; a missing ingredient or a different unit is treated as missing.
- **Ratings, reviews, and favorites:** Signed-in users can rate a recipe from one to five stars, including fractional ratings with up to three decimal places, add or remove a favorite, and view Favorites. A recipe shows its average rating. Users can add a review comment and edit or remove their own comment; updating a rating preserves the comment.

Recipe and pantry ingredient amounts and calories per serving accept up to three decimal places. Search's missing-ingredient count checks ingredient presence, while the recipe detail comparison also checks amounts and units.

## Technical overview

- **Stack:** Python, Django, Django templates, and SQLite. Dependencies, including Pillow for image uploads, are pinned in [requirements.txt](requirements.txt).
- **Project configuration:** [settings.py](la_ratatouille_project/la_ratatouille/settings.py) configures the database, authentication, installed apps, and media storage. [urls.py](la_ratatouille_project/la_ratatouille/urls.py) connects the admin, Django authentication, and app routes.
- **Application:** [views.py](la_ratatouille_project/la_ratatouille_app/views.py) handles requests and permissions; [forms.py](la_ratatouille_project/la_ratatouille_app/forms.py) validates input; [templates](la_ratatouille_project/la_ratatouille_app/templates/) render HTML. [services.py](la_ratatouille_project/la_ratatouille_app/services.py) implements the user, recipe, and review service and operation classes. [pantry.py](la_ratatouille_project/la_ratatouille_app/pantry.py) provides pantry operations.
- **Data:** [models.py](la_ratatouille_project/la_ratatouille_app/models.py) defines recipes, ingredients, units, tags, profiles, reviews, favorites, and their relationships. Django's built-in user model handles accounts. The default database is [db.sqlite3](la_ratatouille_project/db.sqlite3); migrations under [migrations](la_ratatouille_project/la_ratatouille_app/migrations/) manage schema changes. Back up the database before applying migrations if it contains data you need.
- **Review fields:** `review_value` is a database-generated decimal copy of `rating`; both represent the same fractional score and cannot get out of sync. The diagram describes `reviewValue` as an integer, but it is decimal here to preserve fractional ratings.
- **Uploads and deployment:** Profile photos are saved under `la_ratatouille_project/media/` and served by Django in debug mode. Production requires separate media-serving configuration and secure settings; the included settings are for development.

## Tests

From `la_ratatouille_project`, run:

```powershell
python manage.py test la_ratatouille_app
```

The test suite includes recipe, account, pantry, and migration checks. Four existing search tests currently fail because search pagination receives an empty page-size value when one is not supplied.
