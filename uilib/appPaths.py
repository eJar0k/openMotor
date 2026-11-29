"""Where openMotor keeps its preferences, propellant library, igniter library,
recent-files list and log.

This fork writes these files in a newer format than vanilla openMotor can
read, so it keeps them in its own folder instead of sharing vanilla's. Set the
``OPENMOTOR_DATA_DIR`` environment variable to use another folder, for example
a sandbox for a development copy or a test run.

Kept free of Qt and of the other ``uilib`` modules so the logger can use it.
"""
import os
import shutil

import platformdirs

APP_AUTHOR = 'openMotor'

# This fork's folder: %LOCALAPPDATA%\openMotor\openMotor-srm1d on Windows.
# Upstream openMotor would set this to VANILLA_DATA_DIR_NAME.
DATA_DIR_NAME = 'openMotor-srm1d'

# Vanilla openMotor's folder. The fork reads it once, on its first run, and
# never writes to it.
VANILLA_DATA_DIR_NAME = 'openMotor'

DATA_DIR_ENV = 'OPENMOTOR_DATA_DIR'

# Files in the data folder. If none of them exists yet, this is the first run.
DATA_FILES = ('preferences.yaml', 'propellants.yaml', 'pyrogens.yaml', 'recent_files.yaml')

# Files copied from vanilla's folder on the first run.
SEED_FILES = ('propellants.yaml', 'preferences.yaml')


def _override():
    return os.environ.get(DATA_DIR_ENV) or None


def dataDir():
    """The folder that holds the preferences and libraries. Created if missing."""
    path = _override() or platformdirs.user_data_dir(DATA_DIR_NAME, APP_AUTHOR)
    os.makedirs(path, exist_ok=True)
    return path


def logDir():
    """The folder that holds openMotor.log. Created if missing."""
    override = _override()
    if override:
        path = os.path.join(override, 'Logs')
    else:
        path = platformdirs.user_log_dir(DATA_DIR_NAME, APP_AUTHOR)
    os.makedirs(path, exist_ok=True)
    return path


def vanillaDataDir():
    """Vanilla openMotor's data folder. Never created or written."""
    return platformdirs.user_data_dir(VANILLA_DATA_DIR_NAME, APP_AUTHOR)


def _samePath(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def seedFromVanilla():
    """On the first run, copy the propellant library and preferences from
    vanilla openMotor's folder so the user keeps them.

    It only reads vanilla's folder. It does nothing when ``OPENMOTOR_DATA_DIR``
    is set, since that folder is a deliberate sandbox, and nothing once any
    data file exists. The fork upgrades the copied files from vanilla's format
    when it loads them. Returns the names of the files it copied."""
    if _override():
        return []
    source = vanillaDataDir()
    dest = dataDir()
    if _samePath(source, dest) or not os.path.isdir(source):
        return []
    if any(os.path.exists(os.path.join(dest, name)) for name in DATA_FILES):
        return []
    copied = []
    for name in SEED_FILES:
        src = os.path.join(source, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(dest, name))
            copied.append(name)
    return copied
