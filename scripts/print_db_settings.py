import os
import sys
import importlib
# ensure project root is on sys.path
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
print('proj_root=', proj_root)
print('env DB_ENGINE=', os.environ.get('DB_ENGINE'))
print('env DB_NAME=', os.environ.get('DB_NAME'))
settings = importlib.import_module('config.settings')
print('resolved DATABASES:', settings.DATABASES)
