"""
Workshop 7 - Exercise 2: Transition Dynamics for General CRRA Preferences

This module extends the OLG model from exercise 1 to allow for arbitrary CRRA
preferences (gamma != 1). Because the savings rate no longer has a closed-form
solution, we use root-finding in each period to solve the household's Euler
equation.

Scenario B (persistent TFP shock) is studied at:
    - gamma = 1  (log preferences, should replicate exercise 1)
    - gamma = 5  (higher curvature / stronger desire for consumption smoothing)
"""

from pathlib import Path
import numpy as np
from scipy.optimize import brentq
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

# ---------------------------------------------------------------------------
# Import all shared definitions and functions from Exercise 1
# ---------------------------------------------------------------------------
from workshop07_ex01 import (
    Parameters,
    SteadyState,
    Simulation,
    compute_prices,
    compute_savings_rate,
    compute_steady_state,
    initialize_sim,
    plot_simulation,
)

# Output directory = same folder as this script
_OUT_DIR = Path(__file__).parent


# ---------------------------------------------------------------------------
# Task 1: Euler equation error function
# ---------------------------------------------------------------------------

def euler_err(s, w, z_next, par: Parameters) -> float:
    """
    Compute the euler equation error for a given savings rate.

    Parameters
    ----------
    s : float
        Guess for the savings rate
    w : float
        Current wage rate
    z_next : float
        Next period's TFP
    par : Parameters
        Parameters for the given problem

    Returns
    -------
    float
        Euler equation error
    """
    # Current period consumption when young
    c_y = (1 - s) * w

    # Next period's capital (asset market clearing: K_{t+1} = N * a_t = N * s * w_t)
    K_next = par.N * s * w

    # Next period's capital-labor ratio
    k_next = K_next / par.N

    # Next period's interest rate from firm FOCs
    r_next, _ = compute_prices(k_next, z_next, par)

    # Next period's consumption when old: c_{o,t+1} = (1 + r_{t+1}) * a_t
    c_o_next = (1 + r_next) * s * w

    # Euler equation: u'(c_y) - beta * (1 + r_next) * u'(c_o_next) = 0
    # For CRRA: u'(c) = c^{-gamma}
    lhs = c_y ** (-par.gamma)
    rhs = par.beta * (1 + r_next) * c_o_next ** (-par.gamma)

    return lhs - rhs


# ---------------------------------------------------------------------------
# Task 3: General CRRA simulation
# ---------------------------------------------------------------------------

def simulate_olg_crra(z_series: np.ndarray, eq: SteadyState) -> Simulation:
    """
    Simulate the transition dynamics of the OLG model for arbitrary RRA values.

    Parameters
    ----------
    z_series : np.ndarray
        A time series of TFP values for each period.
    eq : SteadyState
        The initial steady state of the economy.

    Returns
    -------
    Simulation
        A dataclass containing the simulated transition path of key variables.
    """
    par = eq.par

    # Number of shock periods
    T = len(z_series) - 1

    # Initialize simulation arrays and fill period-0 from steady state
    sim = initialize_sim(T, eq)

    # Store the full TFP path
    sim.z[:] = z_series

    for t in range(1, T + 1):
        # Capital is predetermined by young households' savings last period
        sim.K[t] = sim.a[t - 1] * par.N

        # Current-period wages from firm FOCs
        sim.r[t], sim.w[t] = compute_prices(sim.K[t] / par.N, sim.z[t], par)

        # TFP next period (hold last value constant if beyond the series)
        z_next = sim.z[t + 1] if t < T else sim.z[T]

        # Solve Euler equation for the optimal savings rate using Brent's method
        # f(s) = euler_err changes sign on (eps, 1-eps) for reasonable parameters
        s_opt = brentq(
            euler_err,
            1e-6,
            1 - 1e-6,
            args=(sim.w[t], z_next, par),
            xtol=1e-12,
        )

        sim.s[t] = s_opt
        sim.a[t] = s_opt * sim.w[t]
        sim.c_y[t] = (1 - s_opt) * sim.w[t]
        sim.c_o[t] = (1 + sim.r[t]) * sim.a[t - 1]
        sim.Y[t] = sim.z[t] * sim.K[t] ** par.alpha * par.N ** (1 - par.alpha)

    return sim


# ---------------------------------------------------------------------------
# Helper: build Scenario B TFP series (persistent shock)
# ---------------------------------------------------------------------------

def build_scenario_b(par: Parameters, T: int) -> np.ndarray:
    """Return the Scenario B TFP series (geometrically mean-reverting shock)."""
    z_ss = par.z
    drop = 0.10
    kappa = par.kappa

    z = np.empty(T + 1)
    z[0] = z_ss
    z[1] = (1 - drop) * z_ss
    for t in range(1, T):
        z[t + 1] = (1 - kappa) * z[t] + kappa * z_ss
    return z


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == '__main__':

    T = 20  # number of periods to simulate

    # ------------------------------------------------------------------
    # Initial steady state (gamma = 1, log utility)
    # ------------------------------------------------------------------
    par_log = Parameters(gamma=1.0)
    eq_log = compute_steady_state(par_log)

    print('Initial steady state (gamma=1):')
    print(f'  K = {eq_log.K:.6f}')
    print(f'  Y = {eq_log.Y:.6f}')
    print(f'  r = {eq_log.r:.6f}')
    print(f'  w = {eq_log.w:.6f}')
    print(f'  s = {eq_log.s:.6f}')

    # ------------------------------------------------------------------
    # Task 2: Visual check of euler_err at the initial steady state
    # ------------------------------------------------------------------
    w_ss = eq_log.w
    z_ss = par_log.z

    s_grid = np.linspace(0.1, 0.9, 300)
    errors = [euler_err(s, w_ss, z_ss, par_log) for s in s_grid]

    fig_check, ax_check = plt.subplots(figsize=(6, 4), constrained_layout=True)
    ax_check.plot(s_grid, errors, color='steelblue', label='Euler equation error $f(s)$')
    ax_check.axhline(0, color='black', linewidth=0.8, linestyle='--', label='$f(s) = 0$')
    ax_check.axvline(eq_log.s, color='red', linewidth=0.8, linestyle=':', label=f'SS savings rate $s^* \\approx {eq_log.s:.3f}$')
    ax_check.set_xlabel('Savings rate $s$')
    ax_check.set_ylabel('Euler equation error $f(s)$')
    ax_check.set_title('Task 2: Euler equation error ($\\gamma = 1$, SS wages)')
    ax_check.legend()

    fname_check = _OUT_DIR / 'workshop07_ex02_euler_err_check.pdf'
    fig_check.savefig(fname_check)
    print(f'\nFigure saved to {fname_check}')

    # ------------------------------------------------------------------
    # Task 4: gamma = 1 – verify against Exercise 1
    # ------------------------------------------------------------------
    z_B_log = build_scenario_b(par_log, T)
    sim_B_log = simulate_olg_crra(z_B_log, eq_log)

    fig_log = plot_simulation(
        eq_log, sim_B_log,
        title='Scenario B: Persistent shock, $\\gamma = 1$ (CRRA solver)',
        filename=_OUT_DIR / 'workshop07_ex02_scenario_b_gamma1.pdf',
    )
    print(f'Figure saved to {_OUT_DIR / "workshop07_ex02_scenario_b_gamma1.pdf"}')

    # ------------------------------------------------------------------
    # Task 5: gamma = 5
    # ------------------------------------------------------------------
    par_crra = Parameters(gamma=5.0)
    eq_crra = compute_steady_state(par_crra)

    print('\nInitial steady state (gamma=5):')
    print(f'  K = {eq_crra.K:.6f}')
    print(f'  Y = {eq_crra.Y:.6f}')
    print(f'  r = {eq_crra.r:.6f}')
    print(f'  w = {eq_crra.w:.6f}')
    print(f'  s = {eq_crra.s:.6f}')

    z_B_crra = build_scenario_b(par_crra, T)
    sim_B_crra = simulate_olg_crra(z_B_crra, eq_crra)

    fig_crra = plot_simulation(
        eq_crra, sim_B_crra,
        title='Scenario B: Persistent shock, $\\gamma = 5$',
        filename=_OUT_DIR / 'workshop07_ex02_scenario_b_gamma5.pdf',
    )
    print(f'Figure saved to {_OUT_DIR / "workshop07_ex02_scenario_b_gamma5.pdf"}')

    # ------------------------------------------------------------------
    # Comparison plot: gamma=1 vs gamma=5
    # ------------------------------------------------------------------
    fig_cmp, axes = plt.subplots(
        4, 2,
        figsize=(8, 10),
        sharex=True,
        constrained_layout=True,
    )
    fig_cmp.suptitle('Scenario B: Persistent TFP shock – $\\gamma=1$ vs $\\gamma=5$', fontsize=13)

    pct_fmt = PercentFormatter(xmax=1, decimals=1)

    vars_dev = [
        ('z',   eq_log.par.z, eq_crra.par.z, 'TFP $z$'),
        ('Y',   eq_log.Y,     eq_crra.Y,      'Output $Y$'),
        ('K',   eq_log.K,     eq_crra.K,      'Capital $K$'),
        ('c_y', eq_log.c_y,   eq_crra.c_y,    'Consumption young $c_y$'),
        ('c_o', eq_log.c_o,   eq_crra.c_o,    'Consumption old $c_o$'),
        ('w',   eq_log.w,     eq_crra.w,      'Wage $w$'),
    ]

    ax_flat = axes.flatten()

    for i, (attr, ss_log, ss_crra, title) in enumerate(vars_dev):
        ax = ax_flat[i]
        series_log  = getattr(sim_B_log,  attr)
        series_crra = getattr(sim_B_crra, attr)
        ax.plot(series_log  / ss_log  - 1, label='$\\gamma=1$', color='steelblue',  marker='o', markersize=3)
        ax.plot(series_crra / ss_crra - 1, label='$\\gamma=5$', color='darkorange', marker='s', markersize=3)
        ax.axhline(0, color='black', linewidth=0.8, linestyle='--')
        ax.yaxis.set_major_formatter(pct_fmt)
        ax.set_title(title)
        ax.set_ylabel('Dev. from SS')

    # Savings rate (levels)
    ax_s = ax_flat[6]
    ax_s.plot(sim_B_log.s,  label='$\\gamma=1$', color='steelblue',  marker='o', markersize=3)
    ax_s.plot(sim_B_crra.s, label='$\\gamma=5$', color='darkorange', marker='s', markersize=3)
    ax_s.axhline(eq_log.s,  color='steelblue',  linewidth=0.8, linestyle='--')
    ax_s.axhline(eq_crra.s, color='darkorange', linewidth=0.8, linestyle='--')
    ax_s.yaxis.set_major_formatter(pct_fmt)
    ax_s.set_title('Savings rate $s$')
    ax_s.set_ylabel('Level')

    # Interest rate (levels)
    ax_r = ax_flat[7]
    ax_r.plot(sim_B_log.r,  label='$\\gamma=1$', color='steelblue',  marker='o', markersize=3)
    ax_r.plot(sim_B_crra.r, label='$\\gamma=5$', color='darkorange', marker='s', markersize=3)
    ax_r.axhline(eq_log.r,  color='steelblue',  linewidth=0.8, linestyle='--')
    ax_r.axhline(eq_crra.r, color='darkorange', linewidth=0.8, linestyle='--')
    ax_r.yaxis.set_major_formatter(pct_fmt)
    ax_r.set_title('Interest rate $r$')

    for ax in axes[3, :]:
        ax.set_xlabel('Period')

    ax_flat[0].legend(fontsize=8)

    fname_cmp = _OUT_DIR / 'workshop07_ex02_comparison.pdf'
    fig_cmp.savefig(fname_cmp)
    print(f'Figure saved to {fname_cmp}')

    plt.show()
