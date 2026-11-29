# -*- mode: python -*-
# Windows build of openMotor with the srm_1d transient solver bundled.
# Built by pyinstaller/build_srm1d_windows.ps1, which runs this spec from the
# repo root. Output: dist/openMotor-srm1d/ (installer: installers/windows_srm1d.iss).

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# motorlib.solvers.discover_external_solvers() imports the plugin by name, so
# PyInstaller can't find srm_1d on its own.
srm1d_imports = ['srm_1d.srm1d_plugin'] + collect_submodules('srm_1d')

# The pyrogen material library is runtime data.
srm1d_datas = collect_data_files('srm_1d', includes=['pyrogens/*.yaml'])

a = Analysis(['../main.py'],
             pathex=['../'],
             binaries=[],
             datas=[('../resources', 'resources')] + srm1d_datas,
             hiddenimports=srm1d_imports,
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)

# Licences beside the exe: openMotor's GPLv3 and srm_1d's MIT, taken from the
# installed srm_1d so the build fails rather than ship without it.
import os
from importlib.metadata import distribution
srm1d_license = [f for f in (distribution('srm_1d').files or [])
                 if f.name.upper().startswith(('LICENSE', 'LICENCE'))]
if not srm1d_license:
    raise SystemExit('srm_1d is installed without its LICENSE file')
a.datas += [('LICENSE-openMotor.txt', os.path.join(SPECPATH, '..', 'LICENSE'), 'DATA'),
            ('LICENSE-srm_1d.txt', str(srm1d_license[0].locate()), 'DATA')]

# Third-party licences, from the installed metadata of what was bundled.
import sys
sys.path.insert(0, SPECPATH)
from collect_licenses import license_toc
a.datas += license_toc(a, workpath)

pyz = PYZ(a.pure, a.zipped_data,
             cipher=block_cipher)
exe = EXE(pyz,
          a.scripts,
          [],
          exclude_binaries=True,
          name='openMotor-srm1d',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          console=False,
          # Keep everything beside the exe, as vanilla's build does: app.py
          # and the installer look for resources/ next to the exe.
          contents_directory='.',
          icon='../resources/oMIconCycles.ico')
coll = COLLECT(exe,
               a.binaries,
               a.zipfiles,
               a.datas,
               strip=False,
               upx=True,
               name='openMotor-srm1d')
