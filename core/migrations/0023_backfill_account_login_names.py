from collections import defaultdict

from django.conf import settings
from django.db import migrations


def backfill_names(apps, schema_editor):
    db = schema_editor.connection.alias
    User = apps.get_model(settings.AUTH_USER_MODEL)
    LoginName = apps.get_model("core", "AccountLoginName")
    logins = LoginName.objects.using(db)
    existing_users = set(logins.values_list("user_id", flat=True))
    existing_names = set(logins.values_list("normalized_name", flat=True))
    candidates = defaultdict(list)
    users = User.objects.using(db).filter(is_staff=False, is_superuser=False)
    for user in users.exclude(pk__in=existing_users).iterator():
        name = user.first_name.strip()
        if name and "@" not in name:
            candidates[name.casefold()].append(user.pk)
    logins.bulk_create([
        LoginName(user_id=ids[0], normalized_name=name)
        for name, ids in candidates.items()
        if len(ids) == 1 and name not in existing_names
    ])


class Migration(migrations.Migration):
    dependencies = [("core", "0022_account_login_name")]
    operations = [migrations.RunPython(backfill_names, migrations.RunPython.noop)]
