import os
import sys
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)

# Django setup
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from django.core.management import call_command
import django
django.setup()

out_path = os.path.join(proj_root, 'data', 'backup_sqlite.json')
print('Writing dump to', out_path)

from io import StringIO
buf = StringIO()
# call dumpdata and capture output
call_command('dumpdata', '--natural-primary', '--natural-foreign', '--exclude', 'auth.permission', '--exclude', 'admin.logentry', '--exclude', 'sessions', '--indent', '2', stdout=buf)
text = buf.getvalue()
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(text)
print('Done')
