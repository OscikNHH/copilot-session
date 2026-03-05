"""
Workshop 7 - Exercise 1: Transitory vs Persistent TFP Changes

This module implements transition dynamics of the OLG model under two TFP shock
scenarios:
    - Scenario A (Transitory): a one-time 10% drop in TFP at t=1, returning to
      steady state immediately after.
    - Scenario B (Persistent): a 10% drop at t=1 that decays geometrically back
      to the steady state at rate kappa.

Assumes log utility (gamma = 1) throughout.
"""

from pathlib import Path
import numpy as np
from dataclasses import dataclass, field
from scipy.optimize import root_scalar
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class Parameters:
    """
    Parameters for the overlapping generations model.
    """
    alpha: float = 0.36       # Capital share in production function
    delta: float = 1.0        # Depreciation rate
    z: float = 1.0            # TFP
    beta: float = 0.96 ** 30  # Discount factor (0.96 per year, 30-year periods)
    gamma: float = 1.0        # Coefficient of relative risk aversion
    N: int = 1                # Number of households per cohort
    kappa: float = 0.1        # Mean-reversion speed for persistent shock (Scenario B)


@dataclass
class SteadyState:
    """
    Steady-state equilibrium of the OLG model.
    """
    par: Parameters = None  # Parameters used to compute equilibrium
    c_y: float = None       # Consumption when young
    c_o: float = None       # Consumption when old
    a: float = None         # Savings when young
    s: float = None         # Savings rate when young
    r: float = None         # Interest rate (return on capital)
    w: float = None         # Wage rate
    K: float = None         # Aggregate capital stock
    L: float = None         # Aggregate labor demand
    I: float = None         # Aggregate investment
    Y: float = None         # Aggregate output


@dataclass
class Simulation:
    """
    Container to store simulation results.
    """
    c_y: np.ndarray = None  # Consumption when young
    c_o: np.ndarray = None  # Consumption when old
    a: np.ndarray = None    # Savings when young
    s: np.ndarray = None    # Savings rate when young
    r: np.ndarray = None    # Interest rate (return on capital)
    w: np.ndarray = None    # Wage rate
    K: np.ndarray = None    # Aggregate capital stock
    Y: np.ndarray = None    # Aggregate output
    z: np.ndarray = None    # TFP


# ---------------------------------------------------------------------------
# Model functions (copied from lecture07_olg.py)
# ---------------------------------------------------------------------------

def compute_prices(k, z, par: Parameters):
    """
    Return factor prices for a given capital-labor ratio, TFP, and parameters.

    Parameters
    ----------
    k : float
        Capital-labor ratio
    z : float
        Total factor productivity (TFP)
    par : Parameters
        Parameters for the given problem

    Returns
    -------
    r : float
        Return on capital after depreciation (interest rate)
    w : float
        Wage rate
    """
    r = par.alpha * z * k ** (par.alpha - 1) - par.delta
    w = (1 - par.alpha) * z * k ** par.alpha
    return r, w


def compute_savings_rate(r, par: Parameters):
    """
    Compute the savings rate using the analytical solution to the household
    problem.

    Parameters
    ----------
    r : float
        Return on capital after depreciation (interest rate)
    par : Parameters
        Parameters for the given problem

    Returns
    -------
    s : float
        Savings rate
    """
    s = 1 / (1 + par.beta ** (-1 / par.gamma) * (1 + r) ** (1 - 1 / par.gamma))
    return s


def compute_capital_ex_demand(k, par: Parameters):
    """
    Compute the excess demand for capital.

    Parameters
    ----------
    k : float
        Capital-labor ratio
    par : Parameters
        Parameters for the given problem

    Returns
    -------
    ex_demand : float
        Excess demand for capital
    """
    r, w = compute_prices(k, par.z, par)
    srate = compute_savings_rate(r, par)
    A = srate * w * par.N
    L = par.N
    K = k * L
    ex_demand = K - A
    return ex_demand


def compute_steady_state(par: Parameters):
    """
    Compute the steady-state equilibrium for the OLG model.

    Parameters
    ----------
    par : Parameters
        Parameters for the given problem

    Returns
    -------
    eq : SteadyState
        Steady-state equilibrium of the OLG model
    """
    res = root_scalar(compute_capital_ex_demand, bracket=(1.0e-3, 10), args=(par,))

    if not res.converged:
        print('Equilibrium root finder did not terminate successfully')

    K = res.root * par.N
    eq = SteadyState(par=par, K=K, L=par.N)

    eq.r, eq.w = compute_prices(eq.K / eq.L, par.z, par)
    eq.I = eq.K * par.delta
    eq.s = compute_savings_rate(eq.r, par)
    eq.a = eq.s * eq.w
    eq.c_y = eq.w - eq.a
    eq.c_o = (1 + eq.r) * eq.a
    eq.Y = par.z * eq.K ** par.alpha * eq.L ** (1 - par.alpha)

    C = par.N * (eq.c_y + eq.c_o)
    assert abs(eq.Y - C - eq.I) < 1.0e-8

    return eq


def initialize_sim(T, eq: SteadyState = None):
    """
    Initialize simulation instance (allocate arrays for time series).

    Parameters
    ----------
    T : int
        Number of periods to simulate
    eq : SteadyState, optional
        Steady-state equilibrium to use for initial period
    """
    sim = Simulation()

    sim.c_y = np.empty(T + 1)
    sim.c_o = np.empty(T + 1)
    sim.a = np.empty(T + 1)
    sim.s = np.empty(T + 1)
    sim.r = np.empty(T + 1)
    sim.w = np.empty(T + 1)
    sim.K = np.empty(T + 1)
    sim.Y = np.empty(T + 1)
    sim.z = np.empty(T + 1)

    if eq is not None:
        sim.c_y[0] = eq.c_y
        sim.c_o[0] = eq.c_o
        sim.a[0] = eq.a
        sim.s[0] = eq.s
        sim.r[0] = eq.r
        sim.w[0] = eq.w
        sim.K[0] = eq.K
        sim.Y[0] = eq.Y
        sim.z[0] = eq.par.z

    return sim


# ---------------------------------------------------------------------------
# Exercise 1: simulate_olg with full TFP time series
# ---------------------------------------------------------------------------

def simulate_olg(z_series: np.ndarray, eq: SteadyState):
    """
    Simulate the transition dynamics of the OLG model for a given TFP series.
    This implementation assumes log utility (gamma=1).

    Parameters
    ----------
    z_series : np.ndarray
        Time series of TFP values. Must have length T+1, where index 0 is the
        initial steady-state period and indices 1..T are the shock periods.
    eq : SteadyState
        Initial steady-state equilibrium

    Returns
    -------
    sim : Simulation
        Simulation of the OLG model
    """
    par = eq.par

    if par.gamma != 1:
        raise ValueError('Simulation only implemented for log utility (gamma=1)')

    # Infer number of shock periods from the supplied TFP series
    T = len(z_series) - 1

    # Initialize simulation and fill period-0 values from the steady state
    sim = initialize_sim(T, eq)

    # Store the full TFP path
    sim.z[:] = z_series

    # Savings rate is constant for log utility (independent of r)
    s = par.beta / (1 + par.beta)
    sim.s[:] = s

    for t in range(1, T + 1):
        # Capital is predetermined by young households' savings last period
        sim.K[t] = sim.a[t - 1] * par.N

        # Factor prices given current capital and TFP
        sim.r[t], sim.w[t] = compute_prices(sim.K[t] / par.N, sim.z[t], par)

        # Household choices
        sim.a[t] = s * sim.w[t]
        sim.c_y[t] = (1 - s) * sim.w[t]
        sim.c_o[t] = (1 + sim.r[t]) * sim.a[t - 1]

        # Aggregate output
        sim.Y[t] = sim.z[t] * sim.K[t] ** par.alpha * par.N ** (1 - par.alpha)

        # Verify goods market clearing
        demand = par.N * (sim.c_y[t] + sim.c_o[t] + sim.a[t])
        supply = sim.Y[t] + (1 - par.delta) * sim.K[t]
        assert abs(demand - supply) < 1.0e-8

    return sim


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------

def plot_simulation(eq: SteadyState, sim: Simulation, title: str = '', filename=None):
    """
    Plot the transition path of key OLG model variables as deviations from the
    initial steady state.  Produces a 4-by-2 grid of subplots showing:
    TFP (z), Output (Y), Capital (K), Savings rate (s),
    Consumption young (c_y), Consumption old (c_o),
    Interest rate (r), Wage (w).

    Parameters
    ----------
    eq : SteadyState
        Initial steady-state equilibrium (used as reference for deviations).
    sim : Simulation
        Simulation containing the transition-path time series.
    title : str, optional
        Overall figure title.
    filename : str or Path, optional
        If provided, save the figure to this path.
    """

    fig, axes = plt.subplots(
        4, 2,
        figsize=(8, 10),
        sharex=True,
        constrained_layout=True,
    )

    if title:
        fig.suptitle(title, fontsize=13)

    # Common plot styling
    ts_kwargs = {
        'marker': 'o' if len(sim.K) <= 30 else None,
        'markersize': 4,
        'color': 'steelblue',
    }
    ss_kwargs = {
        'color': 'black',
        'linewidth': 0.8,
        'linestyle': '--',
        'label': 'Steady state',
    }

    pct_fmt = PercentFormatter(xmax=1, decimals=1)
    dev_label = 'Deviation from SS'

    def _plot_dev(ax, series, ss_val, subplot_title):
        """Plot percentage deviation from steady state."""
        ax.plot(series / ss_val - 1, **ts_kwargs)
        ax.axhline(0, **ss_kwargs)
        ax.yaxis.set_major_formatter(pct_fmt)
        ax.set_title(subplot_title)
        ax.set_ylabel(dev_label)

    def _plot_level(ax, series, ss_val, subplot_title):
        """Plot level series with steady-state reference line."""
        ax.plot(series, **ts_kwargs)
        ax.axhline(ss_val, **ss_kwargs)
        ax.yaxis.set_major_formatter(pct_fmt)
        ax.set_title(subplot_title)

    # Row 0: TFP and Output
    _plot_dev(axes[0, 0], sim.z,  eq.par.z, 'TFP $z$')
    _plot_dev(axes[0, 1], sim.Y,  eq.Y,     'Output $Y$')

    # Row 1: Capital and Savings rate
    _plot_dev(axes[1, 0], sim.K,  eq.K,     'Capital $K$')
    # Savings rate: show level (it is constant for gamma=1, but useful for general case)
    _plot_level(axes[1, 1], sim.s, eq.s,    'Savings rate $s$')

    # Row 2: Consumption young and old
    _plot_dev(axes[2, 0], sim.c_y, eq.c_y,  'Consumption young $c_y$')
    _plot_dev(axes[2, 1], sim.c_o, eq.c_o,  'Consumption old $c_o$')

    # Row 3: Interest rate and Wage  (bottom row gets x-axis label)
    _plot_level(axes[3, 0], sim.r, eq.r,    'Interest rate $r$')
    _plot_dev(axes[3, 1], sim.w,  eq.w,     'Wage $w$')

    for ax in axes[3, :]:
        ax.set_xlabel('Period')

    # Add legend to first panel only
    axes[0, 0].legend(fontsize=8)

    if filename:
        fig.savefig(filename)
        print(f'Figure saved to {filename}')

    return fig


# ---------------------------------------------------------------------------
# Main: run both scenarios
# ---------------------------------------------------------------------------

if __name__ == '__main__':

    # Output directory = same folder as this script
    out_dir = Path(__file__).parent

    # ------------------------------------------------------------------
    # Initial steady state (gamma = 1, original parameters)
    # ------------------------------------------------------------------
    par = Parameters()          # gamma=1 is default
    eq = compute_steady_state(par)

    print('Initial steady state:')
    print(f'  K = {eq.K:.6f}')
    print(f'  Y = {eq.Y:.6f}')
    print(f'  r = {eq.r:.6f}')
    print(f'  w = {eq.w:.6f}')
    print(f'  s = {eq.s:.6f}')

    T = 20                       # number of periods to simulate
    z_ss = par.z                 # steady-state TFP level
    drop = 0.10                  # 10% drop

    # ------------------------------------------------------------------
    # Scenario A – Transitory shock
    # ------------------------------------------------------------------
    # z[0] = z_ss (initial SS, period 0 stored by initialize_sim)
    # z[1] = 0.9 * z_ss  (shock at t=1)
    # z[2:] = z_ss       (immediate return)
    z_A = np.full(T + 1, z_ss)
    z_A[1] = (1 - drop) * z_ss

    sim_A = simulate_olg(z_A, eq)

    fig_A = plot_simulation(
        eq, sim_A,
        title='Scenario A: Transitory TFP shock',
        filename=out_dir / 'workshop07_ex01_scenario_a.pdf',
    )

    # ------------------------------------------------------------------
    # Scenario B – Persistent shock
    # ------------------------------------------------------------------
    # z[1] = 0.9 * z_ss, then z_{t+1} = (1-kappa)*z_t + kappa*z_ss
    kappa = par.kappa
    z_B = np.empty(T + 1)
    z_B[0] = z_ss
    z_B[1] = (1 - drop) * z_ss
    for t in range(1, T):
        z_B[t + 1] = (1 - kappa) * z_B[t] + kappa * z_ss

    sim_B = simulate_olg(z_B, eq)

    fig_B = plot_simulation(
        eq, sim_B,
        title='Scenario B: Persistent TFP shock',
        filename=out_dir / 'workshop07_ex01_scenario_b.pdf',
    )

    plt.show()
