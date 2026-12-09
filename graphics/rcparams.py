"""Nocturne chart styling — Matplotlib rcParams and Plotly layout template.

Reads tokens.json at import time, so charts stay in sync with web/theme.css
without hardcoding colors.

Usage (matplotlib):
    import sys; sys.path.insert(0, "<design-system>/graphics")
    import rcparams
    rcparams.apply()            # dark (default) or rcparams.apply("light")
    ...plot as usual...

Usage (plotly):
    import rcparams
    fig.update_layout(**rcparams.plotly_template())
"""
from __future__ import annotations

import json
from pathlib import Path

_TOKENS_PATH = Path(__file__).resolve().parent.parent / "tokens.json"
_TOKENS = json.loads(_TOKENS_PATH.read_text(encoding="utf-8"))

_COLOR_ORDER = [
    "accent-primary",
    "accent-secondary",
    "status-ok",
    "status-warn",
    "status-err",
    "text-muted",
]


def tokens(theme: str = "dark") -> dict:
    if theme not in _TOKENS["themes"]:
        raise KeyError("unknown Nocturne theme %r (have: %s)" % (theme, sorted(_TOKENS["themes"])))
    return _TOKENS["themes"][theme]


def colorway(theme: str = "dark") -> list[str]:
    t = tokens(theme)
    return [t[name] for name in _COLOR_ORDER]


def matplotlib_rcparams(theme: str = "dark") -> dict:
    """Return a dict suitable for matplotlib.rcParams.update()."""
    t = tokens(theme)
    from cycler import cycler  # ships with matplotlib

    sans = ", ".join(_TOKENS["typography"]["sans"])
    mono = ", ".join(_TOKENS["typography"]["mono"])
    return {
        "font.family": "sans-serif",
        "font.sans-serif": _TOKENS["typography"]["sans"],
        "font.monospace": _TOKENS["typography"]["mono"],
        "text.color": t["text-primary"],
        "axes.labelcolor": t["text-primary"],
        "xtick.color": t["text-muted"],
        "ytick.color": t["text-muted"],
        "axes.edgecolor": t["border-subtle"],
        "axes.facecolor": t["bg-surface"],
        "figure.facecolor": t["bg-canvas"],
        "savefig.facecolor": t["bg-canvas"],
        "grid.color": t["border-subtle"],
        "grid.linewidth": 0.6,
        "legend.facecolor": t["bg-elevated"],
        "legend.edgecolor": t["border-subtle"],
        "axes.prop_cycle": cycler(color=colorway(theme)),
        # font.family fallback string kept for docs; real stacks above.
        "_nocturne_sans": sans,
        "_nocturne_mono": mono,
    }


def apply(theme: str = "dark") -> None:
    """Apply Nocturne rcParams to the global matplotlib state."""
    import matplotlib

    params = matplotlib_rcparams(theme)
    params.pop("_nocturne_sans", None)
    params.pop("_nocturne_mono", None)
    matplotlib.rcParams.update(params)


def plotly_template(theme: str = "dark") -> dict:
    """Return kwargs for fig.update_layout(**...)."""
    t = tokens(theme)
    sans = ", ".join(_TOKENS["typography"]["sans"])
    return {
        "paper_bgcolor": t["bg-canvas"],
        "plot_bgcolor": t["bg-surface"],
        "font": {"color": t["text-primary"], "family": sans},
        "colorway": colorway(theme),
        "xaxis": {"gridcolor": t["border-subtle"], "zerolinecolor": t["border-subtle"]},
        "yaxis": {"gridcolor": t["border-subtle"], "zerolinecolor": t["border-subtle"]},
    }
