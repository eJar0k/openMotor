import sys
import os
import matplotlib.pyplot as plt
import matplotlib as mpl

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt

import motorlib
from motorlib import simResult, solvers
from uilib import preferencesManager, propellantManager, pyrogenManager, simulationManager, fileManager, toolManager
from uilib import importExportManager, appPaths
import uilib.widgets.mainWindow
from uilib.logger import logger
from uilib.fileIO import appVersionStr
from uilib.defaults import SRM1D_PROPELLANTS

class App(QApplication):
    def __init__(self, args):
        super().__init__(args)

        self.icon = QIcon(os.path.join(os.path.dirname(sys.argv[0]), 'resources/oMIconCyclesSmall.png'))

        self.headless = '-h' in args

        if not self.headless and self.isDarkMode():
            # Change these settings before any graph widgets are built, so they apply everywhere
            plt.style.use('dark_background')
            mpl.rcParams['axes.facecolor'] = '1e1e1e'
            mpl.rcParams['figure.facecolor'] = '1e1e1e'

        # v0.8.0 (D1/D6): discover external solver plugins (srm_1d transient)
        # so they appear in the registry / solver picker. Best-effort — the
        # app runs with only the built-in quasi-steady solver if absent. Must
        # run BEFORE the PreferencesManager and PyrogenManager are built: they
        # upgrade saved solver config / the igniter library via the plugin.
        solvers.discover_external_solvers()
        logger.log('Registered solvers: {}'.format(', '.join(solvers.list_solvers())))

        # This fork keeps its own data folder (uilib.appPaths). On the first
        # run, bring over the user's propellants and preferences from vanilla.
        seeded = appPaths.seedFromVanilla()
        if seeded:
            logger.log('First run: copied {} from vanilla openMotor ("{}")'.format(
                ', '.join(seeded), appPaths.vanillaDataDir()))

        self.preferencesManager = uilib.preferencesManager.PreferencesManager()

        self.propellantManager = uilib.propellantManager.PropellantManager()
        self.preferencesManager.preferencesChanged.connect(self.propellantManager.setPreferences)
        if 'propellants.yaml' in seeded:
            # Vanilla's library has none of the propellants the transient
            # solver can run; add them as a fresh library would have them.
            added = self.propellantManager.addMissing(SRM1D_PROPELLANTS)
            if added:
                logger.log('Added srm_1d-ready propellants: {}'.format(', '.join(added)))

        self.pyrogenManager = uilib.pyrogenManager.PyrogenManager()
        self.preferencesManager.preferencesChanged.connect(self.pyrogenManager.setPreferences)

        self.simulationManager = uilib.simulationManager.SimulationManager()
        self.preferencesManager.preferencesChanged.connect(self.simulationManager.setPreferences)

        self.fileManager = uilib.fileManager.FileManager(self)
        startupFileLoaded = False
        if len(args) > 1 and args[-1][0] != '-':
            startupFileLoaded = self.fileManager.load(args[-1])
        self.propellantManager.updated.connect(self.fileManager.updatePropellant)

        self.toolManager = uilib.toolManager.ToolManager(self)
        self.preferencesManager.preferencesChanged.connect(self.toolManager.setPreferences)

        self.importExportManager = uilib.importExportManager.ImportExportManager(self)
        self.preferencesManager.preferencesChanged.connect(self.importExportManager.setPreferences)
        self.simulationManager.newSimulationResult.connect(self.importExportManager.acceptSimRes)
        self.fileManager.newMotor.connect(self.importExportManager.acceptNewMotor)

        if self.headless:
            if len(args) < 3:
                print('Not enough arguments. Headless mode requires an input file.')
            elif not startupFileLoaded:
                print('Could not load motor file')
                sys.exit(1)
            else:
                motor = self.fileManager.getCurrentMotor()
                simulationResult = self.runHeadlessSimulation(motor, args)
                for alert in simulationResult.alerts:
                    print('{} ({}, {}): {}'.format(motorlib.simResult.alertLevelNames[alert.level],
                        motorlib.simResult.alertTypeNames[alert.type],
                        alert.location,
                        alert.description))
                print()
                if '-o' in args:
                    with open(args[args.index('-o') + 1], 'w') as outputFile:
                        outputFile.write(simulationResult.getCSV(self.preferencesManager.preferences))
                else:
                    print(simulationResult.getCSV(self.preferencesManager.preferences))
            sys.exit(0)

        else:
            usingDarkMode = self.isDarkMode()
            currentTheme = self.style().objectName()
            logger.log('openMotor version "{}"'.format(appVersionStr))
            logger.log('Opening window (dark mode: {}, default theme: "{}")'.format(usingDarkMode, currentTheme))
            if startupFileLoaded:
                logger.log('Loaded startup file from "{}"'.format(args[-1]))
            # Windows 10 and before don't have dark mode versions of their themes, so if the user wants dark mode, we have to switch to fusion
            if usingDarkMode and currentTheme in ['windows', 'windowsvista']:
                logger.log('Overriding theme to fusion to get dark mode')
                self.setStyle('fusion')
            self.window = uilib.widgets.mainWindow.Window(self)
            self.preferencesManager.publishPreferences()
            if startupFileLoaded:
                self.fileManager.sendTitleUpdate()
                self.window.getQuickResults(self.fileManager.getCurrentMotor())
                self.window.ui.resultsWidget.setupGrainChecks(len(self.fileManager.getCurrentMotor().grains), False)
            self.window.show()
            logger.log('Window opened')

    def runHeadlessSimulation(self, motor, args):
        """Run the motor with the built-in solver, or with the solver named by
        ``--solver NAME``. Config precedence matches the GUI: the motor's own
        solver config, else the one saved in preferences."""
        if '--solver' not in args:
            return motor.runSimulation()
        name = args[args.index('--solver') + 1]
        solver = solvers.get_solver(name)
        if solver is None:
            print('Unknown solver "{}". Registered solvers: {}'.format(
                name, ', '.join(solvers.list_solvers())))
            sys.exit(1)
        logger.log('Running headless simulation with solver "{}"'.format(name))
        config = (getattr(motor, 'solverConfigs', None) or {}).get(name)
        if not config:
            config = self.preferencesManager.preferences.getSolverConfig(name) or None
        return solver.simulate(motor, config=config)

    def isDarkMode(self):
        if self.headless:
            return False

        return self.styleHints().colorScheme() == Qt.ColorScheme.Dark

    def outputMessage(self, content, title='openMotor'):
        if self.headless:
            print(content)
        else:
            logger.log(content)
            msg = QMessageBox()
            msg.setWindowIcon(self.icon)
            msg.setText(content)
            msg.setWindowTitle(title)
            msg.exec()

    def promptYesNo(self, content, title='openMotor'):
        if self.headless:
            return input('{} (y/n): '.format(content)) == 'y'
        else:
            logger.log(content)
            msg = QMessageBox()
            msg.setWindowIcon(self.icon)
            msg.setText(content)
            msg.setWindowTitle(title)
            msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            return msg.exec() == QMessageBox.StandardButton.Yes

    def outputException(self, exception, text, title='openMotor - Error'):
        if self.headless:
            print(text + " " + str(exception))
        else:
            logger.error(text)
            logger.error(exception)
            msg = QMessageBox()
            msg.setWindowIcon(self.icon)
            msg.setText(text)
            msg.setInformativeText(str(exception))
            msg.setWindowTitle(title)
            msg.exec()
