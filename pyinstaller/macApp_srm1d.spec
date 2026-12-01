# -*- mode: python -*-
# macOS (Apple Silicon) build of openMotor with the srm_1d transient solver
# bundled. Built by pyinstaller/build_srm1d_macos.sh from the repo root.
# Output: dist/openMotor-srm1d.app

import os
import re
import sys
from importlib.metadata import distribution

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

version = os.environ.get('SRM1D_APP_VERSION', '0.0.0')
# macOS wants a plain x.y.z version; the full one (e.g. 0.9.0-alpha.1) is in
# the disk image's name.
bundle_version = re.match(r'\d+(\.\d+)*', version).group(0)

# motorlib.solvers.discover_external_solvers() imports the plugin by name, so
# PyInstaller can't find srm_1d on its own.
srm1d_imports = ['srm_1d.srm1d_plugin'] + collect_submodules('srm_1d')

# The pyrogen material library is runtime data.
srm1d_datas = collect_data_files('srm_1d', includes=['pyrogens/*.yaml'])

a = Analysis(['../main.py'],
             pathex=['../'],
             binaries=[],
             # The .ric document icon must sit at the root of Contents/Resources.
             datas=[('../resources', 'resources'), ('../resources/oMFile256.icns', '.')] + srm1d_datas,
             hiddenimports=srm1d_imports,
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             noarchive=False)

# Licences: openMotor's GPLv3 and srm_1d's MIT (taken from the installed srm_1d,
# so the build fails rather than ship without it), and the third-party ones.
srm1d_license = [f for f in (distribution('srm_1d').files or [])
                 if f.name.upper().startswith(('LICENSE', 'LICENCE'))]
if not srm1d_license:
    raise SystemExit('srm_1d is installed without its LICENSE file')
a.datas += [('LICENSE-openMotor.txt', os.path.join(SPECPATH, '..', 'LICENSE'), 'DATA'),
            ('LICENSE-srm_1d.txt', str(srm1d_license[0].locate()), 'DATA')]
sys.path.insert(0, SPECPATH)
from collect_licenses import license_toc
a.datas += license_toc(a, workpath)

pyz = PYZ(a.pure)
exe = EXE(pyz,
          a.scripts,
          [],
          exclude_binaries=True,
          name='openMotor-srm1d',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=False,
          console=False,
          argv_emulation=True,       # Finder passes .ric files as Apple events
          target_arch=None,          # the build machine's (arm64)
          codesign_identity=None,    # ad-hoc signed; not notarized
          entitlements_file=None)
coll = COLLECT(exe,
               a.binaries,
               a.datas,
               strip=False,
               upx=False,
               name='openMotor-srm1d')
app = BUNDLE(coll,
             name='openMotor-srm1d.app',
             icon='../resources/oMIconCycles.icns',
             bundle_identifier='io.github.ejar0k.openmotor-srm1d',
             version=bundle_version,
             info_plist={
                 'NSHighResolutionCapable': True,
                 'LSMinimumSystemVersion': os.environ.get('MACOSX_DEPLOYMENT_TARGET', '12.0'),
                 'CFBundleDocumentTypes': [{
                     'CFBundleTypeName': 'openMotor Motor File',
                     'CFBundleTypeExtensions': ['ric'],
                     'CFBundleTypeRole': 'Editor',
                     'CFBundleTypeIconFile': 'oMFile256',
                     # An alternative handler: vanilla openMotor keeps .ric
                     # files unless the user picks this app.
                     'LSHandlerRank': 'Alternate',
                 }],
             })
