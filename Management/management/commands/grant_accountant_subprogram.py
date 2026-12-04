"""Grant only the existing accountant group's subprogram creation permission."""
import json
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import Group, Permission
from django.db import transaction


class Command(BaseCommand):
    help = 'Inspect or grant accountant add_subprogram; preserves every other permission.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true')

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            group = Group.objects.select_for_update().get(name='accountant')
            permission = Permission.objects.get(content_type__app_label='Management', content_type__model='subprogram', codename='add_subprogram')
        except (Group.DoesNotExist, Permission.DoesNotExist) as exc:
            raise CommandError('Expected group or permission missing; no changes made.') from exc
        before = set(group.permissions.values_list('pk', flat=True))
        if options['apply']:
            group.permissions.add(permission)
        after = set(group.permissions.values_list('pk', flat=True))
        expected = before | {permission.pk} if options['apply'] else before
        if after != expected:
            raise CommandError('Unexpected permission change; transaction cancelled.')
        self.stdout.write(json.dumps({'group':'accountant', 'permission':'Management.add_subprogram', 'applied':options['apply'], 'added':permission.pk not in before and permission.pk in after, 'enabled':permission.pk in after, 'other_permissions_unchanged':True}))
