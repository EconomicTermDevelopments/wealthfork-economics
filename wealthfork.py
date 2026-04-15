"""
Wealthfork: computational implementation for wealth inequality / income distribution analysis.

Wealthfork refers to the bifurcation point where initially homogeneous populations split into distinct wealth classes through self-reinforcing dynamics. This module provides a reproducible calculator that validates the canonical channels, normalizes each series, computes a weighted index, and supports simple counterfactual policy simulation. The design is intentionally transparent so researchers can inspect how the concept moves from definition to code. Typical uses include comparative diagnostics, notebook-based scenario testing, and integration into empirical pipelines where consistent measurement matters as much as prediction.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

# Wealthfork channels track the observable anatomy of the canonical definition.
TERM_CHANNELS = [
    "return_dispersion",  # Return dispersion captures a distinct economic channel.
    "capital_access_gap",  # Capital access gap captures a distinct economic channel.
    "inheritance_flow",  # Inheritance flow captures a distinct economic channel.
    "savings_rate_gap",  # Savings rate gap captures a distinct economic channel.
    "asset_shock_exposure",  # Asset shock exposure captures a distinct economic channel.
    "mobility_barrier",  # Mobility barrier captures a distinct economic channel.
    "redistribution_intensity",  # Redistribution intensity mitigates exposure when it is high.
]

# Weighted channels preserve the repository's existing score logic.
WEIGHTED_CHANNELS = [
    "return_dispersion",
    "capital_access_gap",
    "inheritance_flow",
    "savings_rate_gap",
    "asset_shock_exposure",
    "mobility_barrier",
    "redistribution_intensity",
]

# Default weights encode the relative economic importance of each weighted channel.
DEFAULT_WEIGHTS: dict[str, float] = {
    "return_dispersion": 0.18,  # Return dispersion captures a distinct economic channel.
    "capital_access_gap": 0.18,  # Capital access gap captures a distinct economic channel.
    "inheritance_flow": 0.14,  # Inheritance flow captures a distinct economic channel.
    "savings_rate_gap": 0.12,  # Savings rate gap captures a distinct economic channel.
    "asset_shock_exposure": 0.12,  # Asset shock exposure captures a distinct economic channel.
    "mobility_barrier": 0.16,  # Mobility barrier captures a distinct economic channel.
    "redistribution_intensity": 0.1,  # Redistribution intensity mitigates exposure when it is high.
}


class WealthforkCalculator:
    """
    Compute Wealthfork index scores from tabular data.

    Parameters
    ----------
    weights : dict[str, float] | None
        Optional weights overriding DEFAULT_WEIGHTS. Keys must match
        WEIGHTED_CHANNELS and values must sum to 1.0.
    """

    def __init__(self, weights: Optional[dict[str, float]] = None) -> None:
        # Alternative weights are useful for robustness checks across specifications.
        self.weights = weights or DEFAULT_WEIGHTS.copy()

        # Exact key matching prevents silent omission of economically relevant channels.
        if set(self.weights) != set(WEIGHTED_CHANNELS):
            raise ValueError(f"Weights must include exactly these channels: {WEIGHTED_CHANNELS}")

        # Unit-sum weights keep the index interpretable across datasets.
        if abs(sum(self.weights.values()) - 1.0) >= 1e-6:
            raise ValueError("Weights must sum to 1.0")

    @staticmethod
    def _normalise(series: pd.Series) -> pd.Series:
        """
        Return min-max normalized values on the unit interval.
        """
        lo = float(series.min())
        hi = float(series.max())
        if hi == lo:
            # Degenerate channels should not create spurious variation.
            return pd.Series(np.zeros(len(series)), index=series.index)
        return (series - lo) / (hi - lo)

    def calculate_wealthfork(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute normalized channels, composite scores, and qualitative bands.
        """
        # Full channel validation keeps the score tied to the canonical definition.
        missing = [channel for channel in TERM_CHANNELS if channel not in df.columns]
        if missing:
            raise ValueError(f"Missing Wealthfork channels: {missing}")

        out = df.copy()
        for channel in TERM_CHANNELS:
            out[f"{channel}_norm"] = self._normalise(out[channel])

        # Positive channels intensify the mechanism while negative channels offset it.
        out["wealthfork_index"] = (
            + self.weights["return_dispersion"] * out["return_dispersion_norm"]
            + self.weights["capital_access_gap"] * out["capital_access_gap_norm"]
            + self.weights["inheritance_flow"] * out["inheritance_flow_norm"]
            + self.weights["savings_rate_gap"] * out["savings_rate_gap_norm"]
            + self.weights["asset_shock_exposure"] * out["asset_shock_exposure_norm"]
            + self.weights["mobility_barrier"] * out["mobility_barrier_norm"]
            + self.weights["redistribution_intensity"] * (1.0 - out["redistribution_intensity_norm"])
        )

        # Three bands keep the metric usable in audits, papers, and dashboards.
        out["wealthfork_band"] = pd.cut(
            out["wealthfork_index"],
            bins=[-np.inf, 0.33, 0.66, np.inf],
            labels=["low", "moderate", "high"],
        )
        return out

    def simulate_policy(self, df: pd.DataFrame, channel: str, reduction: float = 0.2) -> pd.DataFrame:
        """
        Simulate a policy shock that reduces one observed channel.
        """
        if channel not in TERM_CHANNELS:
            raise ValueError(f"Unknown Wealthfork channel: {channel}")
        if reduction < 0.0 or reduction > 1.0:
            raise ValueError("reduction must be between 0.0 and 1.0")

        # Counterfactual shocks translate reforms into score movements.
        df_policy = df.copy()
        df_policy[channel] = df_policy[channel] * (1 - reduction)
        return self.calculate_wealthfork(df_policy)


if __name__ == "__main__":
    sample = pd.read_csv("wealthfork_dataset.csv")
    calc = WealthforkCalculator()
    print(calc.calculate_wealthfork(sample)[["wealthfork_index", "wealthfork_band"]].head(10).to_string(index=False))

    scenario = calc.simulate_policy(sample, channel="return_dispersion", reduction=0.15)
    print("\nPolicy Scenario Mean Index:")
    print(float(scenario["wealthfork_index"].mean()))
