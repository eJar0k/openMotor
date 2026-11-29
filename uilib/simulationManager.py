from threading import Thread

from PyQt6.QtCore import QObject
from PyQt6.QtCore import pyqtSignal

from motorlib import solvers
from motorlib.simResult import (
    SimulationResult, SimAlert, SimAlertLevel, SimAlertType,
)

from .widgets.simulationAlertsDialog import SimulationAlertsDialog
from .widgets.simulationProgressDialog import SimulationProgressDialog
from .logger import logger

class SimulationManager(QObject):

    simulationDone = pyqtSignal(object)
    newSimulationResult = pyqtSignal(object)
    simProgress = pyqtSignal(float)
    simStatus = pyqtSignal(str)
    simCanceled = pyqtSignal()

    def __init__(self):
        super().__init__()

        self.progDialog = SimulationProgressDialog()
        self.simProgress.connect(self.progDialog.progressUpdate)
        self.simStatus.connect(self.progDialog.statusUpdate)
        self.simulationDone.connect(self.progDialog.hide)
        self.progDialog.simulationCanceled.connect(self.cancelSim)

        self.alertsDialog = SimulationAlertsDialog()
        self.simulationDone.connect(self.alertsDialog.displayAlerts)

        self.motor = None
        self.preferences = None

        self.currentSimThread = None
        self.threadStopped = False # Set to true to stop simulation thread after it finishes the iteration it is on

    def setPreferences(self, preferences):
        self.preferences = preferences

    def activeSolverName(self):
        """The active solver name (single source of truth: Preferences).
        Falls back to the quasi-steady solver when unset / unregistered."""
        name = (self.preferences.activeSolver
                if self.preferences is not None else solvers.QUASI_STEADY)
        if solvers.get_solver(name) is None:
            name = solvers.QUASI_STEADY
        return name

    def runSimulation(self, motor, show=True): # Show sets if the results will be reported on newSimulationResult and shown in UI
        logger.log('Running simulation')
        self.motor = motor
        self.threadStopped = False
        self.progDialog.show()
        self.currentSimThread = Thread(target=self._simThread, args=[show])
        self.currentSimThread.start()

    def _simThread(self, show):
        name = self.activeSolverName()
        solver = solvers.get_solver(name)
        # Run-config precedence: a per-motor override (the motor's own config,
        # edited via the grain-table Config row) wins over the global default
        # (Preferences -> the solver's config page). Empty for the quasi-steady
        # solver, which reads the shared global MotorConfig instead.
        config = None
        perMotor = getattr(self.motor, 'solverConfigs', None) or {}
        if perMotor.get(name):
            config = perMotor[name]
        elif self.preferences is not None:
            config = self.preferences.getSolverConfig(name) or None
        try:
            if solver is None:
                simRes = self.motor.runSimulation(self.updateProgressBar)
            else:
                simRes = solver.simulate(
                    self.motor, config=config, callback=self.updateProgressBar)
        except Exception as exc:
            # A solver (e.g. the srm_1d transient backend) may raise — surface
            # it as a failed result with an alert rather than hanging the
            # progress dialog, which only hides on simulationDone.
            logger.error('Solver "{}" failed: {}'.format(name, exc))
            simRes = SimulationResult(self.motor)
            simRes.addAlert(SimAlert(
                SimAlertLevel.ERROR, SimAlertType.VALUE,
                'Solver "{}" failed: {}'.format(name, exc), 'Solver'))
        self.simulationDone.emit(simRes)
        if simRes.success and show:
            logger.log('Simulation succeeded')
            self.newSimulationResult.emit(simRes)

    def updateProgressBar(self, prog, status=None):
        """Solver progress callback. A solver may also pass a ``status`` line,
        e.g. that it is still starting up, to show above the progress bar."""
        self.simProgress.emit(prog)
        if status is not None:
            self.simStatus.emit(status)
        return self.threadStopped

    def cancelSim(self):
        logger.log('Canceling simulation')
        self.threadStopped = True
        self.simCanceled.emit()
