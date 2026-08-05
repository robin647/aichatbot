import os
import sys
import sqlite3
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import connection as pg_conn

sqlite_path = os.path.join(proj_root, 'db.sqlite3')
print('SQLite path:', sqlite_path)
print('Using Django DB (should be Postgres):', django.conf.settings.DATABASES['default'])

# connect to sqlite
if not os.path.exists(sqlite_path):
    print('SQLite file not found:', sqlite_path)
    sys.exit(1)

s_conn = sqlite3.connect(sqlite_path)
s_cur = s_conn.cursor()
# get user tables
s_cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
rows = s_cur.fetchall()
sqlite_tables = [r[0] for r in rows]

results = []
for t in sqlite_tables:
    try:
        s_cur.execute(f'SELECT COUNT(*) FROM "{t}"')
        s_count = s_cur.fetchone()[0]
    except Exception as e:
        s_count = f'error: {e}'
    # get count from Postgres via Django connection
    try:
        with pg_conn.cursor() as cur:
            cur.execute(f'SELECT COUNT(*) FROM "{t}"')
            p_count = cur.fetchone()[0]
    except Exception as e:
        p_count = f'error: {e}'
    results.append((t, s_count, p_count))

s_conn.close()

# print summary
print('\nTable comparison (table, sqlite_count, postgres_count)')
diff_found = False
for t, s_count, p_count in results:
    print(f'{t}: {s_count}  |  {p_count}')
    if isinstance(s_count, int) and isinstance(p_count, int) and s_count != p_count:
        diff_found = True
    if isinstance(p_count, str) and p_count.startswith('error'):
        diff_found = True

if not diff_found:
    print('\nAll compared tables have matching row counts.')
else:
    print('\nSome tables differ or could not be compared. Review the output above.')
