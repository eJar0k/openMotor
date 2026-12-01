openMotor + srm_1d 0.9.0-alpha.1 (preview)
==========================================

An early test build of openMotor with the srm_1d transient solver. It is not
an official openMotor release, and its results are preliminary: do not rely
on them for flight or safety decisions.

What it adds
------------
- A transient solver, "srm_1d-transient", beside openMotor's quasi-steady
  solver. It follows the motor through time along its length, including the
  ignition transient and erosive burning. Choose it from the Solver menu or
  the "Solver:" box above the motor editor.
- Three propellants the transient solver can run: Hairless Balless,
  Risky Batman V3 and Stormtrooper 2.1.

Before you install
------------------
- Windows: Windows may say "Windows protected your PC", because the installer
  is not signed. Click "More info", then "Run anyway". Some antivirus
  programs also flag apps built this way.
- macOS: the app needs an Apple Silicon Mac (M1 or later) with macOS 12 or
  later; there is no Intel version. Drag it to Applications. It is not
  notarized by Apple, so macOS blocks it the first time you open it. Then
  open System Settings > Privacy & Security, scroll down, click "Open
  Anyway" next to openMotor-srm1d, and confirm. (On macOS 12 to 14 you can
  instead Control-click the app, choose Open, then Open again.)
- It installs beside the official openMotor and does not change it. It keeps
  its own preferences and propellants. On its first start it copies your
  propellants and preferences from the official openMotor, if you have it.
- Motor files you save with this version can't be opened by the official
  openMotor 0.6.1.

Using the transient solver
--------------------------
- The propellant needs gas transport data: viscosity, conductivity and
  specific heat, from RPA or CEA at 1000 psi. The three propellants above
  have it. With any other propellant the solver stops and names the fields
  to fill in.
- The first transient run after installing compiles the solver, which takes
  a minute or two; the progress window says so. Later runs start in seconds.
- A run can use 3 GB of memory or more. On a computer with 8 GB, close other
  programs first.
- Known limitation: on the reference motors the startup pressure spike is
  over-predicted (one reaches 1.36 times its plateau where the measured
  motor reached 1.03). The model's calibration has not been re-fitted since
  the solver changes in this version.

Reporting problems
------------------
Open an issue at https://github.com/eJar0k/srm_1d/issues and attach:
- the log file:
  - Windows: %LOCALAPPDATA%\openMotor\openMotor-srm1d\Logs\openMotor.log
    (paste that path into File Explorer's address bar);
  - macOS: ~/Library/Logs/openMotor-srm1d/openMotor.log
    (in Finder, choose Go > Go to Folder and paste that path);
- the motor file (.ric);
- what you did and what you expected.

Source code and licences
------------------------
- openMotor fork (GPL-3.0):
  https://github.com/eJar0k/openMotor/tree/srm1d-v0.9.0-alpha.1
- srm_1d (MIT): https://github.com/eJar0k/srm_1d/tree/v0.9.0-alpha.1
The licence texts for these and for the bundled third-party components
(LICENSE-openMotor.txt, LICENSE-srm_1d.txt and the third_party_licenses
folder) are in the install folder on Windows. On macOS they are inside the
app: Control-click it, choose Show Package Contents, then open
Contents/Resources.
