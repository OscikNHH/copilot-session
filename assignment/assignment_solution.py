"""
Assignment Solution: Optimal Savings and Portfolio Choice
=========================================================
Two-period model with CARA utility, a risky asset, and a risk-free asset.
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Directory where this script lives – all figures are saved here
OUT_DIR = Path(__file__).parent

# ─────────────────────────────────────────────────────────────────────────────
# Default parameters
# ─────────────────────────────────────────────────────────────────────────────
BETA  = 0.9        # discount factor
GAMMA = 4.0        # absolute risk aversion
SIGMA = 0.16       # std. dev. of risky-return shock  (sigma² = 0.0256)
MU    = 0.04       # expected excess return
W     = 1.0        # initial wealth
RF    = 1.0        # risk-free gross return

# Discretised shocks  η ∈ {−√3, 0, √3}  with probabilities {1/6, 2/3, 1/6}
ETAS  = np.array([-np.sqrt(3), 0.0, np.sqrt(3)])
PROBS = np.array([1 / 6, 2 / 3, 1 / 6])


# ─────────────────────────────────────────────────────────────────────────────
# Task 1 – Verify the discretised return distribution
# ─────────────────────────────────────────────────────────────────────────────
print("=" * 62)
print("Task 1: Verify discretised return distribution")
print("=" * 62)

R_vals = RF + MU + SIGMA * ETAS           # gross risky return for each η
E_R    = float(np.dot(PROBS, R_vals))     # expected gross return
Var_R  = float(np.dot(PROBS, (R_vals - E_R) ** 2))
std_R  = np.sqrt(Var_R)
excess = E_R - RF                         # expected excess return (risk premium)
sharpe = excess / std_R                   # Sharpe ratio

print(f"  E[R]          = {E_R:.6f}   (target Rf + mu    = {RF + MU:.6f})")
print(f"  Var(R)        = {Var_R:.6f}   (target sigma²     = {SIGMA**2:.6f})")
print(f"  E[R] – Rf     = {excess:.6f}   (target mu         = {MU:.6f})")
print(f"  Sharpe ratio  = {sharpe:.6f}   (target mu/sigma   = {MU / SIGMA:.6f})")
print()
print("  Comment: The three-point discretisation perfectly replicates the")
print("  mean and variance of the underlying normal distribution. This is")
print("  guaranteed because E[η]=0 (symmetry) and Var(η)=E[η²]=1 by")
print("  construction, so E[R]=Rf+μ and Var(R)=σ² hold exactly.")
print()


# ─────────────────────────────────────────────────────────────────────────────
# Task 2 – Flow utility function
# ─────────────────────────────────────────────────────────────────────────────

def util(c, gamma):
    """
    Return the flow utility of consumption for a given risk aversion.

    CARA utility:  u(c) = −exp(−γ · c)

    Parameters
    ----------
    c     : float or np.ndarray  – consumption level(s)
    gamma : float                – absolute risk aversion coefficient

    Returns
    -------
    float or np.ndarray
    """
    return -np.exp(-gamma * c)


# Plot u(c) for γ ∈ {1, 4, 10}
c_grid = np.linspace(0, 2, 300)

fig, ax = plt.subplots(figsize=(7, 4))
for g, col, ls in zip([1, 4, 10],
                      ["steelblue", "darkorange", "seagreen"],
                      ["-", "--", "-."]):
    ax.plot(c_grid, util(c_grid, g), color=col, linestyle=ls,
            label=f"$\\gamma = {g}$")
ax.set_xlabel("Consumption $c$")
ax.set_ylabel("Utility $u(c)$")
ax.set_title("CARA Flow Utility Function")
ax.legend()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUT_DIR / "task2_flow_utility.pdf")
plt.show()
print("Task 2: Figure saved as 'task2_flow_utility.pdf'.\n")


# ─────────────────────────────────────────────────────────────────────────────
# Task 3 – Expected lifetime utility
# ─────────────────────────────────────────────────────────────────────────────

def expected_util(s, alpha, beta, gamma, sigma, mu, w, etas, probs, Rf=1.0):
    """
    Calculate the expected lifetime utility for given parameters.

    V(s, α) = u(c₁) + β · E[u(c₂)]
    where  c₁ = w − s
           c₂ = s · [α · R + (1 − α) · Rf]
           R  = Rf + μ + σ · η

    Parameters
    ----------
    s, alpha : scalar or 1-D array
        When both are 1-D arrays of lengths n_s and n_α the function
        evaluates V on the full (n_s × n_α) Cartesian grid and returns
        a 2-D array of shape (n_s, n_α).
    beta, gamma, sigma, mu, w : float  – model parameters
    etas, probs               : 1-D arrays – discretised shocks & weights
    Rf                        : float – risk-free gross return (default 1.0)

    Returns
    -------
    float or np.ndarray  (shape squeezed)
    """
    s_arr = np.atleast_1d(np.asarray(s,     dtype=float))
    a_arr = np.atleast_1d(np.asarray(alpha, dtype=float))
    n_s, n_a = s_arr.size, a_arr.size

    R = Rf + mu + sigma * etas           # gross risky returns  shape (3,)

    # Period-1 consumption: (n_s, 1)
    c1 = (w - s_arr).reshape(n_s, 1)

    # Portfolio gross return for each (α, η): (n_a, 3)
    R_port = a_arr[:, None] * R[None, :] + (1 - a_arr[:, None]) * Rf

    # Period-2 consumption: (n_s, n_a, 3)
    c2 = s_arr.reshape(n_s, 1, 1) * R_port.reshape(1, n_a, 3)

    # E[u(c₂)] over η dimension → (n_s, n_a)
    E_u_c2 = np.sum(probs[None, None, :] * util(c2, gamma), axis=-1)

    # Lifetime utility: (n_s, 1) + (n_s, n_a) → (n_s, n_a)
    eu = util(c1, gamma) + beta * E_u_c2

    return eu.squeeze()


print("Task 3: expected_util() defined.\n")


# ─────────────────────────────────────────────────────────────────────────────
# Task 4 – Visualise expected lifetime utility
# ─────────────────────────────────────────────────────────────────────────────

s_grid_4 = np.linspace(0.1, W - 0.1, 200)
alphas_4  = [0.0, 0.5, 1.0]

fig, ax = plt.subplots(figsize=(8, 5))
for alpha_val, col, ls in zip(alphas_4,
                               ["steelblue", "darkorange", "seagreen"],
                               ["-", "--", "-."]):
    eu_vals = expected_util(s_grid_4, alpha_val,
                            BETA, GAMMA, SIGMA, MU, W, ETAS, PROBS)
    ax.plot(s_grid_4, eu_vals, color=col, linestyle=ls,
            label=f"$\\alpha = {alpha_val}$")

ax.set_xlabel("Savings $s$")
ax.set_ylabel("Expected Lifetime Utility $V(s,\\alpha)$")
ax.set_title("Expected Lifetime Utility vs. Savings")
ax.legend()
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUT_DIR / "task4_expected_utility.pdf")
plt.show()

print("Task 4: Figure saved as 'task4_expected_utility.pdf'.")
print()
print("Intuition:")
print("  Each curve is single-peaked, reflecting the intertemporal trade-off:")
print("  saving too little (small s) yields low future consumption, while")
print("  saving too much (large s) sacrifices current consumption. The")
print("  interior optimum equates the marginal utility lost today with the")
print("  discounted expected marginal utility gained tomorrow.")
print()
print("  A higher α raises the expected portfolio return, making saving more")
print("  attractive: the α=1 curve peaks at a slightly higher s and achieves")
print("  higher maximum utility than α=0. Because SIGMA is small, the curves")
print("  for α=0.5 and α=1 lie close together. The concavity of CARA utility")
print("  (diminishing marginal utility) produces the hump shape.")
print()


# ─────────────────────────────────────────────────────────────────────────────
# Task 5 – Grid-search optimum
# ─────────────────────────────────────────────────────────────────────────────

def find_optimum(beta, gamma, sigma, mu, w, etas, probs, Rf=1.0):
    """
    Find the optimal savings level and risky share to maximise expected utility.

    Performs a vectorised grid search over
        s     : 1 000 points uniformly spaced on [1e-6, w − 1e-6]
        alpha : 1 000 points uniformly spaced on [0, 1]

    Parameters
    ----------
    beta, gamma, sigma, mu, w : float      – model parameters
    etas, probs               : 1-D arrays – discretised shocks & weights
    Rf                        : float      – risk-free gross return (default 1.0)

    Returns
    -------
    (s_opt, alpha_opt, U_max) : tuple of floats
    """
    s_grid     = np.linspace(1e-6, w - 1e-6, 1000)
    alpha_grid = np.linspace(0.0,  1.0,       1000)

    # Single vectorised call yields a (1000 × 1000) expected-utility matrix
    EU = expected_util(s_grid, alpha_grid,
                       beta, gamma, sigma, mu, w, etas, probs, Rf)

    idx       = np.unravel_index(np.argmax(EU), EU.shape)
    s_opt     = float(s_grid[idx[0]])
    alpha_opt = float(alpha_grid[idx[1]])
    U_max     = float(EU[idx])

    return s_opt, alpha_opt, U_max


print("Task 5: find_optimum() defined.\n")


# ─────────────────────────────────────────────────────────────────────────────
# Task 6 – Report optimal choices
# ─────────────────────────────────────────────────────────────────────────────

s_opt, alpha_opt, U_max = find_optimum(BETA, GAMMA, SIGMA, MU, W, ETAS, PROBS)

print("=" * 62)
print("Task 6: Optimal choices (baseline parameters)")
print("=" * 62)
print(f"  Optimal savings      s*  = {s_opt:.6f}")
print(f"  Optimal risky share  α*  = {alpha_opt:.6f}")
print(f"  Maximised exp. utility   = {U_max:.8f}")
print()


# ─────────────────────────────────────────────────────────────────────────────
# Task 7 – Optimal risky share vs. γ
# ─────────────────────────────────────────────────────────────────────────────

gamma_grid   = np.linspace(1.0, 10.0, 101)
alpha_opt_g  = np.array([
    find_optimum(BETA, g, SIGMA, MU, W, ETAS, PROBS)[1]
    for g in gamma_grid
])

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(gamma_grid, alpha_opt_g, color="steelblue")
ax.set_xlabel("Absolute Risk Aversion $\\gamma$")
ax.set_ylabel("Optimal Risky Share $\\alpha^*$")
ax.set_title("Optimal Risky Share vs. Risk Aversion")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUT_DIR / "task7_alpha_vs_gamma.pdf")
plt.show()

print("Task 7: Figure saved as 'task7_alpha_vs_gamma.pdf'.")
print()
print("Finding: α* decreases monotonically in γ.")
print("  A higher γ means stronger aversion to the variance of c₂. The")
print("  investor therefore reduces the risky share to lower the variance")
print("  of future consumption. This is the classic mean-variance result:")
print("  for CARA utility the optimal dollar amount in the risky asset is")
print("  proportional to μ / (γ σ²), so α* = (μ / (γ σ²)) / (s* · RF)")
print("  falls in γ. At sufficiently high γ the investor goes fully safe.")
print()


# ─────────────────────────────────────────────────────────────────────────────
# Task 8 – Optimal risky share vs. σ
# ─────────────────────────────────────────────────────────────────────────────

sigma_grid   = np.linspace(0.01, 0.5, 101)
alpha_opt_s  = np.array([
    find_optimum(BETA, GAMMA, sig, MU, W, ETAS, PROBS)[1]
    for sig in sigma_grid
])

fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(sigma_grid, alpha_opt_s, color="darkorange")
ax.set_xlabel("Return Volatility $\\sigma$")
ax.set_ylabel("Optimal Risky Share $\\alpha^*$")
ax.set_title("Optimal Risky Share vs. Return Volatility")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUT_DIR / "task8_alpha_vs_sigma.pdf")
plt.show()

print("Task 8: Figure saved as 'task8_alpha_vs_sigma.pdf'.")
print()
print("Finding: α* decreases (weakly monotonically) as σ rises.")
print("  Higher σ increases the variance of the risky return without")
print("  changing the expected excess return μ, so the Sharpe ratio μ/σ")
print("  falls. For a risk-averse investor the extra risk no longer justifies")
print("  the same allocation, and α* falls toward 0. This mirrors the CARA")
print("  result: optimal risky investment ∝ μ / (γ σ²), so doubling σ")
print("  quarters the optimal dollar allocation in risky assets.")
