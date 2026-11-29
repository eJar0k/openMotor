"""The default propellants that the srm_1d transient solver can run, and how
they reach a library copied from vanilla openMotor."""
import os
import tempfile
import unittest
from unittest import mock

import motorlib.propellant
from uilib.defaults import DEFAULT_PROPELLANTS, SRM1D_PROPELLANTS

# Keep the real data and log folders out of it if this module imports uilib first.
with mock.patch.dict(os.environ, {'OPENMOTOR_DATA_DIR': tempfile.mkdtemp(prefix='om_srm1d_defaults_')}):
    import PyQt6.QtWidgets  # noqa: F401  (before uilib, as in app.py)
    from uilib.propellantManager import missingPropellants


class TestSrm1dDefaultPropellants(unittest.TestCase):

    def test_names(self):
        self.assertEqual([prop['name'] for prop in SRM1D_PROPELLANTS],
                         ['Hairless Balless', 'Risky Batman V3', 'Stormtrooper 2.1'])

    def test_in_default_library(self):
        names = [prop['name'] for prop in DEFAULT_PROPELLANTS]
        for prop in SRM1D_PROPELLANTS:
            self.assertIn(prop['name'], names)
        self.assertEqual(len(names), len(set(names)))

    def test_frozen_transport_is_provided(self):
        for prop in SRM1D_PROPELLANTS:
            loaded = motorlib.propellant.Propellant(prop)
            self.assertEqual(loaded.getProperty('transportVariant'), 'frozen')
            for tab in loaded.getProperty('tabs'):
                for key in ('mu', 'kThermalFrozen', 'cpFrozen'):
                    self.assertGreater(tab[key], 0, (prop['name'], key))

    def test_missing_propellants(self):
        library = ['Nakka - KNSB', 'Risky Batman V3']
        missing = missingPropellants(library, SRM1D_PROPELLANTS)
        self.assertEqual([prop['name'] for prop in missing], ['Hairless Balless', 'Stormtrooper 2.1'])
        self.assertEqual(missingPropellants([p['name'] for p in SRM1D_PROPELLANTS], SRM1D_PROPELLANTS), [])
