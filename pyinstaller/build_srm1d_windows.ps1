<#
Builds dist\openMotor-srm1d\: openMotor with the srm_1d transient solver
bundled. Then compile installers\windows_srm1d.iss with Inno Setup 6 to get
the installer.

  powershell -ExecutionPolicy Bypass -File pyinstaller\build_srm1d_windows.ps1 -Srm1d <source>

-Srm1d   What pip installs as srm_1d: a local checkout folder, or a git URL
         pinned to a tag, e.g. "git+https://github.com/eJar0k/srm_1d@v0.9.0".
         Use a tag for a release, so the build can be repeated exactly.
-Python  A Python 3.10 interpreter, used to create the build venv.
-Venv    The build venv folder. Default: build\venv-srm1d (git ignores build\).

Needs the MSVC build tools for openMotor's Cython module.
#>
param(
    [Parameter(Mandatory = $true)][string]$Srm1d,
    [string]$Python = 'python',
    [string]$Venv = ''
)

$root = Split-Path -Parent $PSScriptRoot
if (-not $Venv) { $Venv = Join-Path $root 'build\venv-srm1d' }
$py = Join-Path $Venv 'Scripts\python.exe'

# Native tools report failure through their exit code. (Windows PowerShell 5.1
# turns their stderr into errors when output is redirected, so don't use
# $ErrorActionPreference = 'Stop' for them.)
function Invoke-Native([string]$exe, [string[]]$arguments) {
    Write-Host ">> $exe $($arguments -join ' ')"
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "failed with exit code ${LASTEXITCODE}: $exe" }
}

if (-not (Test-Path $py)) { Invoke-Native $Python @('-m', 'venv', $Venv) }

Push-Location $root
try {
    Invoke-Native $py @('-m', 'pip', 'install', '--upgrade', 'pip')
    Invoke-Native $py @('-m', 'pip', 'install', '-r', 'requirements-srm1d.txt')
    # srm_1d's dependencies are pinned above; --no-deps keeps those pins.
    Invoke-Native $py @('-m', 'pip', 'install', '--no-deps', '--force-reinstall', $Srm1d)

    # Generated sources, as `python setup.py build_ui` and `build_ext` make them.
    foreach ($form in Get-ChildItem 'uilib\views\forms\*.ui') {
        $target = Join-Path 'uilib\views' ($form.BaseName + '_ui.py')
        Invoke-Native $py @('-m', 'PyQt6.uic.pyuic', '-o', $target, $form.FullName)
    }
    Invoke-Native $py @('setup.py', 'build_ext', '--inplace')

    Invoke-Native $py @('-m', 'PyInstaller', '--noconfirm', '--clean', 'pyinstaller\winMultiFile_srm1d.spec')
    Write-Host "Built $(Join-Path $root 'dist\openMotor-srm1d\openMotor-srm1d.exe')"
}
finally {
    Pop-Location
}
