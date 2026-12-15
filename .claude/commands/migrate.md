# Django Migration Workflow

Generate and apply Django database migrations.

## Steps

1. Generate migration files for any model changes:
   ```bash
   python manage.py makemigrations
   ```

2. Review the generated migration files — check that the operations match your intent.

3. Apply all pending migrations:
   ```bash
   python manage.py migrate
   ```

4. Verify the migration state is clean:
   ```bash
   python manage.py showmigrations --list | grep '\[ \]'
   ```
   This should produce no output if all migrations are applied.

## Notes

- Always review generated migrations before applying
- If a migration looks wrong, delete the file and adjust your model before regenerating
- For production, migrations run automatically during the DigitalOcean build step (`python manage.py migrate --noinput`)
