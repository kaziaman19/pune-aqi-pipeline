"""README figures. Every number drawn comes from the warehouse."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from pipeline.config import ROOT

OUT = ROOT / "docs" / "figures"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b5b5b5"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True,
    "axes.grid.axis": "y", "grid.color": GRID, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "xtick.major.size": 0, "ytick.major.size": 0,
})


def _chart(title, subtitle, size=(9, 4.4)):
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    ax.set_title(f"{title}\n", loc="left", fontsize=13, fontweight="bold")
    ax.text(0, 1.03, subtitle, transform=ax.transAxes, color=MUTED)
    return fig, ax


def _save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=150, metadata={"Software": None})
    plt.close(fig)


def draw(con, result) -> None:
    ev = con.sql("select * from analysis.study_event order by event_day").df()
    fig, ax = _chart("Pune's AQI relative to Kerala around Diwali",
                     "Average difference from baseline (days -14 to -4), with 95% intervals")
    ax.axvspan(-0.5, 3.5, color=ORANGE, alpha=0.10, lw=0)
    ax.axhline(0, color=MUTED, lw=1)
    err = [ev.effect_pct - ev.ci_low_pct, ev.ci_high_pct - ev.effect_pct]
    inside = ev.event_day.between(0, 3)
    for mask, colour in ((~inside, GREY), (inside, ORANGE)):
        ax.errorbar(ev.event_day[mask], ev.effect_pct[mask], yerr=[e[mask] for e in err],
                    fmt="o", ms=7, color=colour, elinewidth=2)
    ax.set_ylim(top=ev.ci_high_pct.max() + 18)
    ax.text(1.5, 0.97, "Diwali window", transform=ax.get_xaxis_transform(), ha="center", va="top", color=MUTED)
    ax.set_xlabel("Days from Lakshmi Puja")
    ax.yaxis.set_major_formatter("{x:+.0f}%")
    _save(fig, "event_study")

    yr = con.sql("select * from analysis.study_yearly order by year").df()
    fig, ax = _chart("Estimated Diwali effect on Pune's AQI, by year",
                     "Difference-in-differences against Kerala. 2026 uses station data and is held out")
    labels = yr.year.astype(str)
    bars = ax.bar(labels, yr.effect_pct, width=0.55, color=[BLUE if s == "Primary" else ORANGE for s in yr["sample"]])
    ax.bar_label(bars, fmt="%+.0f%%", padding=3, color=INK)
    ax.axhline(0, color=MUTED, lw=1)
    ax.margins(y=0.15)
    ax.yaxis.set_major_formatter("{x:+.0f}%")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, ORANGE)]
    ax.legend(handles, ["In the primary estimate", "Out of sample"], frameon=False, loc="best", labelcolor=MUTED)
    _save(fig, "effect_by_year")

    pl = con.sql("select * from analysis.study_placebo order by shift_days").df()
    fig, ax = _chart("The real festival against fake festival dates",
                     "The same calculation run on placebo dates in the same season")
    ax.axhline(0, color=MUTED, lw=1)
    ax.scatter(pl.shift_days, pl.effect_pct, s=55, color=GREY, label="Placebo dates")
    ax.scatter([0], [result["primary"]["effect_pct"]], s=90, color=ORANGE, label="Real Diwali")
    ax.set_xlabel("Days the festival was shifted")
    ax.yaxis.set_major_formatter("{x:+.0f}%")
    ax.legend(frameon=False, labelcolor=MUTED, loc="upper center")
    _save(fig, "placebo")

    ng = con.sql("select * from analysis.study_night order by year, hours_after_noon").df()
    years = sorted(ng.year.unique())
    fig, axes = plt.subplots(1, len(years), figsize=(9, 4.2), sharey=True, layout="constrained", squeeze=False)
    fig.suptitle("Diwali night in Pune, hour by hour", x=0.01, ha="left", fontsize=13, fontweight="bold")
    for ax, year in zip(axes[0], years):
        g = ng[ng.year == year]
        ax.plot(g.hours_after_noon, g.usual_night, color=GREY, lw=2, label="Median of the 7 nights before")
        ax.plot(g.hours_after_noon, g.diwali_night, color=ORANGE, lw=2, label="Diwali night")
        ax.set_title(f"{year}", loc="left", color=MUTED, fontsize=10)
        ax.set_xticks([0, 6, 12, 18], ["noon", "6 pm", "midnight", "6 am"])
    axes[0][0].set_ylim(0, ng[["diwali_night", "usual_night"]].max().max() * 1.1)
    axes[0][0].set_ylabel("PM2.5 (µg/m³), median of stations")
    axes[0][0].legend(frameon=False, labelcolor=MUTED, loc="upper left")
    _save(fig, "diwali_night")

    d = con.sql("""select date, aqi, aqi_30d_avg from marts.mart_city_day
                   where city = 'Pune' order by date""").df()
    fig, ax = _chart("Pune daily AQI", "Dots are days, the line is a 30-day average")
    ax.scatter(d.date, d.aqi, s=3, color=GREY, lw=0, label="Daily AQI")
    # Break the line where data is missing instead of drawing across the gap.
    line = d.set_index("date").aqi_30d_avg.resample("D").asfreq().ffill(limit=10)
    ax.plot(line.index, line, color=BLUE, lw=2, label="30-day average")
    ax.set_ylim(0, 570)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.legend(frameon=False, labelcolor=MUTED, loc="upper right", ncols=2, markerscale=3)
    _save(fig, "pune_aqi")
