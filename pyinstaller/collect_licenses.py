"""Collect the licence files of the third-party packages a PyInstaller build
bundles, from their installed metadata, so they match the shipped versions.

Used by winMultiFile_srm1d.spec. Output: third_party_licenses/<dist>-<version>/
beside the exe, plus third_party_licenses/README.txt, an index that also lists
any bundled package whose metadata has no licence file.
"""
import os
import sys
from importlib import metadata

OUT = 'third_party_licenses'
LICENSE_PREFIXES = ('LICEN', 'COPYING', 'NOTICE')
# Shipped separately as LICENSE-srm_1d.txt.
SKIP = {'srm-1d'}


def _norm(name):
    return name.lower().replace('_', '-')


def _owners():
    """Top-level name (package, module or ``<name>.libs`` folder) -> the
    distributions that install it. Built from each distribution's file list:
    Python 3.10's ``packages_distributions()`` reads only ``top_level.txt``,
    which many wheels (numpy, scipy, PyQt6, ...) don't have."""
    owners = {}
    for dist in metadata.distributions():
        tops = set((dist.read_text('top_level.txt') or '').split())
        for f in dist.files or ():
            first = f.parts[0] if f.parts else ''
            if not first or first == '..' or first.endswith(('.dist-info', '.egg-info', '.data')):
                continue
            tops.add(first.split('.')[0])
        for top in tops:
            owners.setdefault(top, set()).add(dist.metadata['Name'])
    return owners


def bundled_distributions(analysis):
    """Names of the installed distributions that own modules or files in the build."""
    tops = {name.split('.')[0] for name, *_ in analysis.pure}
    for dest, *_ in list(analysis.binaries) + list(analysis.datas):
        tops.add(dest.replace('\\', '/').split('/')[0].split('.')[0])
    owners = _owners()
    dists = set()
    for top in tops:
        dists.update(owners.get(top, ()))
    return sorted((d for d in dists if _norm(d) not in SKIP), key=str.lower)


def _declared_license(meta):
    """A one-line licence name: License-Expression, else the licence
    classifiers, else a short License field."""
    expression = (meta.get('License-Expression') or '').strip()
    if expression:
        return expression
    classifiers = [c.split('::')[-1].strip() for c in meta.get_all('Classifier') or ()
                   if c.startswith('License ::')]
    if classifiers:
        return ', '.join(classifiers)
    lines = [line.strip() for line in (meta.get('License') or '').splitlines() if line.strip()]
    if len(lines) == 1 and len(lines[0]) <= 80 and lines[0].upper() != 'UNKNOWN':
        return lines[0]
    return 'see the licence files'


def license_toc(analysis, workpath):
    """PyInstaller TOC entries (dest, src, 'DATA') for the licence files and the index."""
    toc, rows, missing = [], [], []
    for name in bundled_distributions(analysis):
        dist = metadata.distribution(name)
        version = dist.version
        folder = '{}/{}-{}'.format(OUT, dist.metadata['Name'], version)
        found = 0
        for f in dist.files or ():
            path = str(f).replace('\\', '/')
            if not os.path.basename(path).upper().startswith(LICENSE_PREFIXES):
                continue
            src = str(f.locate())
            if not os.path.isfile(src):
                continue
            parts = path.split('/')
            rel = '/'.join(parts[1:]) if parts[0].endswith('.dist-info') else path
            toc.append(('{}/{}'.format(folder, rel), src, 'DATA'))
            found += 1
        row = '{} {}: {}'.format(dist.metadata['Name'], version, _declared_license(dist.metadata))
        rows.append(row)
        if not found:
            missing.append(row)

    # Windows installs keep Python's licence at the top; macOS and Linux builds
    # keep it in the standard library folder.
    candidates = [os.path.join(sys.base_prefix, 'LICENSE.txt'),
                  os.path.join(sys.base_prefix, 'lib', 'python{}.{}'.format(*sys.version_info[:2]), 'LICENSE.txt')]
    python_license = next((path for path in candidates if os.path.isfile(path)), None)
    if python_license:
        version = '{}.{}.{}'.format(*sys.version_info[:3])
        toc.append(('{}/Python-{}/LICENSE.txt'.format(OUT, version), python_license, 'DATA'))
        rows.insert(0, 'Python {}: PSF License'.format(version))

    index = os.path.join(workpath, 'third_party_licenses_index.txt')
    with open(index, 'w', encoding='utf-8') as out:
        out.write('Third-party components bundled with openMotor + srm_1d, with their\n'
                  'declared licences. Each folder here holds the licence files from that\n'
                  "component's package metadata.\n\n")
        out.write('\n'.join(rows) + '\n')
        if missing:
            out.write('\nNo licence file in the package metadata (see the declared licence):\n')
            out.write('\n'.join(missing) + '\n')
    toc.append(('{}/README.txt'.format(OUT), index, 'DATA'))
    print('collect_licenses: {} components, {} licence files, {} without a licence file'.format(
        len(rows), len(toc) - 1, len(missing)))
    for row in missing:
        print('collect_licenses: no licence file: ' + row)
    return toc
