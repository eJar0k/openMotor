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


def bundled_distributions(analysis):
    """Names of the installed distributions that own modules or files in the build."""
    tops = {name.split('.')[0] for name, *_ in analysis.pure}
    for dest, *_ in list(analysis.binaries) + list(analysis.datas):
        tops.add(dest.replace('\\', '/').split('/')[0].split('.')[0])
    owners = metadata.packages_distributions()
    dists = set()
    for top in tops:
        dists.update(owners.get(top, ()))
    return sorted((d for d in dists if _norm(d) not in SKIP), key=str.lower)


def _declared_license(meta):
    for key in ('License-Expression', 'License'):
        value = (meta.get(key) or '').strip()
        if value and value.upper() != 'UNKNOWN':
            first = value.splitlines()[0].strip()
            return first if len(first) <= 80 else first[:77] + '...'
    classifiers = [c.split('::')[-1].strip() for c in meta.get_all('Classifier') or ()
                   if c.startswith('License ::')]
    return ', '.join(classifiers) or 'not declared'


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

    python_license = os.path.join(sys.base_prefix, 'LICENSE.txt')
    if os.path.isfile(python_license):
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
