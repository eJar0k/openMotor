"""The fork's data folder: its own location, the OPENMOTOR_DATA_DIR override,
and the first-run copy from vanilla openMotor's folder, which must only ever
read vanilla's files."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

import platformdirs

import uilib.appPaths as paths


class _TempDirs(unittest.TestCase):
    """Points platformdirs at a temp tree, one sub-folder per app name, and
    clears OPENMOTOR_DATA_DIR for the duration of each test."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='om_apppaths_')
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop(paths.DATA_DIR_ENV, None)
        for func, sub in (('user_data_dir', 'data'), ('user_log_dir', 'log')):
            patcher = mock.patch.object(
                platformdirs, func,
                side_effect=lambda name, author, sub=sub: os.path.join(self.root, sub, author, name))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.vanilla = os.path.join(self.root, 'data', 'openMotor', paths.VANILLA_DATA_DIR_NAME)
        self.fork = os.path.join(self.root, 'data', 'openMotor', paths.DATA_DIR_NAME)

    def writeVanilla(self, name, text):
        os.makedirs(self.vanilla, exist_ok=True)
        with open(os.path.join(self.vanilla, name), 'w') as out:
            out.write(text)

    def snapshot(self, folder):
        state = {}
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            with open(path) as src:
                state[name] = (src.read(), os.stat(path).st_mtime_ns)
        return state


class TestDataDir(_TempDirs):

    def test_default_is_not_vanilla_folder(self):
        self.assertNotEqual(paths.DATA_DIR_NAME, paths.VANILLA_DATA_DIR_NAME)
        path = paths.dataDir()
        self.assertEqual(path, self.fork)
        self.assertTrue(os.path.isdir(path))
        self.assertFalse(os.path.exists(self.vanilla))

    def test_override_creates_nested_folder(self):
        target = os.path.join(self.root, 'a', 'b', 'c')
        os.environ[paths.DATA_DIR_ENV] = target
        self.assertEqual(paths.dataDir(), target)
        self.assertTrue(os.path.isdir(target))
        self.assertEqual(paths.logDir(), os.path.join(target, 'Logs'))
        self.assertTrue(os.path.isdir(os.path.join(target, 'Logs')))

    def test_default_log_folder_uses_fork_name(self):
        path = paths.logDir()
        self.assertEqual(path, os.path.join(self.root, 'log', 'openMotor', paths.DATA_DIR_NAME))
        self.assertTrue(os.path.isdir(path))

    def test_config_path_follows_data_dir(self):
        import uilib.fileIO as fileIO
        self.assertEqual(fileIO.getConfigPath(), self.fork + '/')


class TestSeedFromVanilla(_TempDirs):

    def test_first_run_copies_library_and_leaves_vanilla_untouched(self):
        self.writeVanilla('propellants.yaml', 'props')
        self.writeVanilla('preferences.yaml', 'prefs')
        self.writeVanilla('recent_files.yaml', 'recent')
        before = self.snapshot(self.vanilla)
        copied = paths.seedFromVanilla()
        self.assertEqual(sorted(copied), ['preferences.yaml', 'propellants.yaml'])
        with open(os.path.join(self.fork, 'propellants.yaml')) as src:
            self.assertEqual(src.read(), 'props')
        self.assertFalse(os.path.exists(os.path.join(self.fork, 'recent_files.yaml')))
        self.assertEqual(self.snapshot(self.vanilla), before)

    def test_only_on_first_run(self):
        self.writeVanilla('propellants.yaml', 'props')
        self.writeVanilla('preferences.yaml', 'prefs')
        os.makedirs(self.fork)
        with open(os.path.join(self.fork, 'pyrogens.yaml'), 'w') as out:
            out.write('mine')
        self.assertEqual(paths.seedFromVanilla(), [])
        self.assertEqual(sorted(os.listdir(self.fork)), ['pyrogens.yaml'])

    def test_second_call_copies_nothing(self):
        self.writeVanilla('propellants.yaml', 'props')
        self.assertEqual(paths.seedFromVanilla(), ['propellants.yaml'])
        self.assertEqual(paths.seedFromVanilla(), [])

    def test_no_vanilla_folder(self):
        self.assertEqual(paths.seedFromVanilla(), [])
        self.assertFalse(os.path.exists(self.vanilla))

    def test_skipped_with_override(self):
        self.writeVanilla('propellants.yaml', 'props')
        os.environ[paths.DATA_DIR_ENV] = os.path.join(self.root, 'sandbox')
        self.assertEqual(paths.seedFromVanilla(), [])
        self.assertFalse(os.path.exists(os.path.join(self.root, 'sandbox', 'propellants.yaml')))

    def test_noop_when_names_match(self):
        self.writeVanilla('propellants.yaml', 'props')
        before = self.snapshot(self.vanilla)
        with mock.patch.object(paths, 'DATA_DIR_NAME', paths.VANILLA_DATA_DIR_NAME):
            self.assertEqual(paths.seedFromVanilla(), [])
        self.assertEqual(self.snapshot(self.vanilla), before)
