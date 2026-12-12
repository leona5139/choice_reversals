"""Experiment figures and summary tables."""
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
from importlib import import_module
from math import isnan, nan
from textwrap import fill

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter, MultipleLocator, PercentFormatter

from analysis.utils import (
    CATEGORIES, MODEL_FIELDS, PLAYER_FIELDS, SETUP_FIELDS, block_tvds, choice_distribution, complete_mean,
    equal_split_summary, group_rows, marginal_distribution, player_key, round_rows, write_csv,
)
from human_benchmark.process_sessions import load_human_players
from simulation.run import question_text
from simulation.treatments import tasks_in

# Shared treatments, plot settings, and model labels
FIG1_TREATMENTS = ("4A_4AR", "4P_4AR")
FIG1_FRAMES = ("Panel A: Ex Ante Frame", "Panel B: Ex Post Frame")
MAIN_TREATMENTS = ("2A2P_4AR", "2P2A_4AR", "4A_4AR", "4P_4AR")
FIGURE_DPI = 320
COMPARISON_RED = "#a1421b"
LABELS = dict(zip(CATEGORIES, ("Over-\ncompensating", "Ex ante\nequalizing", "Mixed\n",
                               "Ex post\nequalizing", "Reinforcing\n")))
MODEL_TICKS = {**LABELS, "overcompensating": "Overcom-\npensating", "reinforcing": "Rein-\nforcing"}
CHOICE_FIELDS = ("treatment", "period", "category", "consistency",
                 "count", "percent", "n_players", "n_respondents", "n_choices")
REPORT_NAMES = {
    "anthropic/claude-haiku-5.5": "Haiku 5.5",
    "deepseek/deepseek-v4.1-flash-1017": "DeepSeek V4.1 Flash",
    "google/gemini-3.8-flash": "Gemini 3.8 Flash",
    "google/gemma-4-31b-it": "Gemma 4 31B",
    "openai/gpt-6-luna": "GPT-6 Luna",
    "qwen/qwen3.8-flash": "Qwen 3.8 Flash",
}
EARLIER_GEMMA = ("google/gemma-4-31b-it", 1, "default", "prompt_a", "milestone_2")


def setup_label(setup):
    provider, model, temperature, reasoning, prompt_version = setup
    return f"{provider} / {model} | t={temperature} | r={reasoning} | {prompt_version}"


def model_labels(setups, short=False):
    show_prompt = len({prompt for _, _, _, prompt, _ in setups}) > 1
    labels, settings = [], []
    for model, temp, reasoning, prompt, run in setups:
        label = f"{REPORT_NAMES.get(model, model)} ({reasoning})" if short else f"{model} · {reasoning}"
        if show_prompt:
            label += f" · {prompt or 'unknown prompt'}"
        labels.append(label)
        settings.append(" · ".join(filter(None, (run, f"temperature {temp}"))))
    if len(set(settings)) == 1:
        return labels, settings[0]
    return [f"{label}\n{setting}" for label, setting in zip(labels, settings)], ""


# 00 — Decision counts by treatment and task

def overview(rows, folder):
    table = []
    fields = (*SETUP_FIELDS, "treatment", "task")
    for key, group in group_rows(rows, fields).items():
        choices = [r for r in group if r["initial_a"] is not None]
        categories = Counter(r["initial_category"] for r in choices)
        record = dict(zip(fields, key))
        record.update({
            "n_players": len({player_key(r) for r in group}),
            "n_rounds": len(group),
            "initial_choices": len(choices),
            "skipped_initial_choices": len(group) - len(choices),
            "revision_opportunities": sum(r["revision_offered"] for r in group),
            "changed_choices": sum(r["changed"] is True for r in group),
            "changes_to_5_5": sum(r["changed"] is True and r["revision_a"] == 5 for r in group),
        })
        record.update({f"initial_{category}": categories[category] for category in CATEGORIES})
        table.append(record)
        n = len(SETUP_FIELDS)
        print(f"{setup_label(key[:n])} | {key[n]} {key[n + 1]}: "
              f"{len(choices)}/{len(group)} initial choices; "
              f"{record['changed_choices']}/{record['revision_opportunities']} revisions changed")
    return [write_csv(folder / "00_overview.csv", table)]


# Shared panels for Figures 1–3

def choice_order(answer, first=None):
    if first is None:
        first = "ex_ante_equalizing" if answer == "initial" else "ex_post_equalizing"
    return (first, *(category for category in CATEGORIES if category != first))


def draw_panel(ax, records, title, levels=None, frame="A", tick_labels=LABELS):
    ax.set_title(title, fontsize=11)
    ax.set_xticks(range(len(tick_labels)), list(tick_labels.values()), fontsize=9, va="top")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Choices (%)", fontsize=9)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="0.88", linewidth=0.6)
    ax.set_facecolor("0.94" if frame == "P" else "white")
    if not records or records[0]["n_choices"] == 0:
        ax.set_xlim(-0.6, len(CATEGORIES) - 0.4)
        ax.text(0.5, 0.5, "No observed choices", ha="center", transform=ax.transAxes)
        return
    bottom = [0.0] * 5
    for level in levels or [None]:
        heights = [sum(r["percent"] for r in records
                       if r["category"] == category and r["consistency"] == level)
                   for category in tick_labels]
        color = plt.cm.Greys(0.25 + 0.65 * level) if level is not None else "0.3"
        ax.bar(range(5), heights, bottom=bottom, color=color, edgecolor="white", linewidth=0.4)
        bottom = [a + b for a, b in zip(bottom, heights)]


def panel_header(ax, title, font, height=0.11):
    ax.add_patch(Rectangle((0, 1), 1, height, transform=ax.transAxes, clip_on=False,
                           facecolor="0.81", edgecolor="black"))
    ax.text(0.5, 1 + height / 2, title, ha="center", va="center", transform=ax.transAxes, fontsize=font)


def save_paper_figure(png, panels, figsize, top, legend_position):
    levels = sorted({0.25, 0.5, 0.75, 1.0} | {
        r["consistency"] for _, records in panels for r in records if r["consistency"] is not None
    })
    handles = [Patch(color=plt.cm.Greys(0.25 + 0.65 * level), label=f"{level:g}") for level in levels]
    labels = [category.replace("_", " ").title() for category in CATEGORIES]
    font = 12 if len(panels) == 2 else 14
    fig, axes = plt.subplots(1, len(panels), figsize=figsize, sharey=True)
    fig.subplots_adjust(left=0.07 if len(panels) == 2 else 0.06, right=0.992,
                        bottom=0.34, top=0.92, wspace=0.025)
    for ax, (title, records) in zip(axes, panels):
        draw_panel(ax, records, "", levels[::-1])
        ax.grid(False)
        ax.set_ylabel("")
        ax.set_xticks(range(len(labels)), labels, rotation=-90, fontsize=font)
        ax.tick_params(axis="y", labelsize=font)
        panel_header(ax, title, font)
        ax.legend(handles=handles, title="Consistency", loc=legend_position, frameon=False,
                  fontsize=font - 1, title_fontsize=font, labelspacing=0.15, handlelength=1)
    highest_bar = max((ax.dataLim.ymax for ax in axes if ax.containers), default=0)
    axes[0].set_ylim(0, max(top, highest_bar * 1.05))
    axes[0].yaxis.set_major_locator(MultipleLocator(20))
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda percent, _: f"{percent / 100:.1f}"))
    axes[0].set_ylabel("Frequency", fontsize=font)
    fig.supxlabel("Choice category", y=0.015, fontsize=font)
    fig.savefig(png, dpi=FIGURE_DPI)
    plt.close(fig)


def save_model_page(png, models, field, panels, title, levels, legend_title):
    ncols = len(panels)
    width = 10 if ncols == 2 else 12.8
    row_height = 2.25 if ncols == 2 else 2.55
    fig = plt.figure(figsize=(width, 1.1 + row_height * len(models)), layout="constrained")
    if ncols == 3:
        fig.get_layout_engine().set(h_pad=0.12)
    fig.suptitle(title, fontsize=14)
    grid = fig.add_gridspec(1 + 2 * len(models), ncols,
                            height_ratios=[0.28] + [0.24, 1.75] * len(models))
    for col, (_, heading) in enumerate(panels):
        strip = fig.add_subplot(grid[0, col])
        strip.set(xticks=[], yticks=[], facecolor="0.81")
        strip.text(0.5, 0.5, heading, ha="center", va="center", fontsize=12)

    for row, (label, group) in enumerate(models):
        heading = fig.add_subplot(grid[2 * row + 1, :])
        heading.set_axis_off()
        heading.text(0.5, 0.5, label, ha="center", va="center", fontsize=12, fontweight="bold")
        for col, (key, _) in enumerate(panels):
            records = [r for r in group if r[field] == key]
            n = records[0]["n_choices"] if records else 0
            ax = fig.add_subplot(grid[2 * row + 2, col])
            draw_panel(ax, records, f"{n} choices", levels, frame="P" if key == "4P_4AR" else "A",
                       tick_labels=MODEL_TICKS)
            ax.set_xlim(-0.4, len(MODEL_TICKS) - 0.6)
            ax.tick_params(axis="both", labelsize=11)
            if col:
                ax.set_ylabel("")
                ax.tick_params(axis="y", labelleft=False)

    if levels:
        handles = [Patch(facecolor=plt.cm.Greys(0.25 + 0.65 * level), label=f"{level:.0%}") for level in levels]
        fig.legend(handles=handles, title=legend_title, loc="outside lower center", ncol=4)
    fig.savefig(png, dpi=FIGURE_DPI)
    plt.close(fig)


def remove_stale_parts(png, pages=()):
    prefix = f"{png.stem}_part_"
    for old in png.parent.glob(f"{prefix}*.png"):
        if old.stem.removeprefix(prefix).isdecimal() and old not in pages:
            old.unlink()


def save_model_figures(png, table, by, field, panels, title, per_page, legend_title="Consistency"):
    groups = group_rows(table, by)
    labels, shared_settings = model_labels(groups, short=True)
    models = []
    for label, group in zip(labels, groups.values()):
        heading = f"{label} · {shared_settings}" if shared_settings else label.replace("\n", " · ")
        models.append((heading, group))
    levels = sorted({r["consistency"] for r in table if r["consistency"] is not None})
    pages = {png: models}
    prefix = f"{png.stem}_part_"
    if len(models) > per_page:
        for part, start in enumerate(range(0, len(models), per_page), 1):
            pages[png.with_stem(f"{prefix}{part}")] = models[start:start + per_page]
    for path, page in pages.items():
        save_model_page(path, page, field, panels, title, levels, legend_title)
    remove_stale_parts(png, pages)
    return list(pages)


def save_comparison(png, samples, field, panels, legend_title):
    table = [{"sample": sample, **r} for sample, records in samples.items() for r in records]
    levels = sorted({r["consistency"] for r in table if r["consistency"] is not None})
    ncols = len(panels)
    fig, axes = plt.subplots(2, ncols, figsize=(12, 8), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.17, right=0.985, top=0.92, bottom=0.18, hspace=0.25, wspace=0.05)
    for row_axes, (sample, records) in zip(axes, samples.items()):
        for ax, (key, title) in zip(row_axes, panels):
            panel = [r for r in records if r[field] == key]
            draw_panel(ax, panel, "", levels[::-1], tick_labels=MODEL_TICKS)
            panel_header(ax, title, 14, height=0.15)
            ax.set_ylabel("")
            ax.tick_params(labelsize=11.5)
            if ncols == 3:
                ax.set_xlim(-0.5, 4.5)
                ax.tick_params(axis="x", labelsize=8.5)
        row_axes[0].set_ylabel(fill(sample, 10), rotation=0, ha="center", va="center", fontsize=14, weight="bold")
        row_axes[0].yaxis.set_label_coords(-0.27 if ncols == 2 else -0.41, 0.5)

    highest = max(ax.dataLim.ymax for ax in axes.flat)
    axes[0, 0].set_ylim(0, 80 if highest <= 80 else 100)
    axes[0, 0].yaxis.set_major_locator(MultipleLocator(20))
    axes[0, 0].yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    handles = [Patch(color=plt.cm.Greys(0.25 + 0.65 * level), label=f"{level:.0%}") for level in levels]
    fig.legend(handles=handles, title=legend_title, loc="lower center",
               ncol=4, frameon=False, fontsize=12, title_fontsize=12)
    fig.savefig(png, dpi=FIGURE_DPI)
    plt.close(fig)
    return [write_csv(png.with_suffix(".csv"), table), png]


# 01, 04, 22 — Figure 1. Initial choices in 4A and 4P

def figure_1_choices(rows, by=(), *, with_consistency=True):
    selected = [{**r, "period": "1-4"} for r in rows if r["round"] <= 4]
    return choice_distribution(selected, with_consistency=with_consistency, by=by)


def save_figure_1(table, png, suptitle, by=()):
    frames = list(zip(FIG1_TREATMENTS, FIG1_FRAMES))
    if by:
        return save_model_figures(png, table, by, "treatment", frames, suptitle, per_page=4,
                                  legend_title="Consistency within rounds 1–4")
    panels = [(title, [r for r in table if r["treatment"] == treatment]) for treatment, title in frames]
    save_paper_figure(png, panels, (11, 6.4), 67, "upper right")
    return [png]


def figure_1(rows, folder, by_model=False, *, stem=None, show_model_legend=False):
    by = MODEL_FIELDS if by_model else ()
    stem = stem or ("04_fig1_by_model" if by_model else "01_fig1_choices")
    table = figure_1_choices(rows, by, with_consistency=not by_model or show_model_legend)
    csv = write_csv(folder / f"{stem}.csv", table, (*by, *CHOICE_FIELDS))
    png = folder / f"{stem}.png"
    return [csv, *save_figure_1(table, png, "Initial choices by model (rounds 1–4)", by)]


def figure_1_by_model(rows, folder, *, show_legend=False):
    return figure_1(rows, folder, by_model=True, show_model_legend=show_legend)


def figure_1_comparison(rows, folder):
    humans = [p for p in load_human_players() if p["treatment"] in FIG1_TREATMENTS]
    samples = {
        "LLMs pool": figure_1_choices(rows),
        "Human benchmark": figure_1_choices(round_rows(humans)),
    }
    return save_comparison(folder / "22_fig1_comparison.png", samples, "treatment",
                           list(zip(FIG1_TREATMENTS, FIG1_FRAMES)), "Consistency within rounds 1–4")


# 02 — Figure 2. Initial choices by treatment and round block

def figure_2(rows, folder):
    periods = ("1-2", "3-4", "5-8")
    table = choice_distribution(rows)
    csv = write_csv(folder / "02_fig2_choices.csv", table, CHOICE_FIELDS)
    png = folder / "02_fig2_choices.png"
    fig, axes = plt.subplots(4, 3, figsize=(15, 12), squeeze=False)
    fig.suptitle("Figure 2: Initial choices across treatment sequences", fontsize=14)
    for row, treatment in enumerate(MAIN_TREATMENTS):
        for col, period in enumerate(periods):
            records = [r for r in table if r["treatment"] == treatment and r["period"] == period]
            n = records[0]["n_choices"] if records else 0
            frame = "P" if tasks_in(treatment)[int(period[0]) - 1] == "P" else "A"
            title = f"{treatment} | rounds {period} | {frame}\n{n} choices"
            draw_panel(axes[row, col], records, title, frame=frame)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(png, dpi=FIGURE_DPI)
    plt.close(fig)
    return [csv, png]


# 03, 05, 23 — Figure 3. Initial choices and revisions in rounds 5–8

FIG3_PANELS = (
    ("initial", "initial_category", "Initial"),
    ("final", "revision_category", "Final"),
    ("changes", "revision_category", "Final (changes only)"),
)
FIG3_FIELDS = ("panel", "category", "consistency", "count", "percent",
               "n_players", "n_respondents", "n_choices")


def figure_3_choices(rows, by=(), *, with_consistency=True):
    """Pool rounds 5–8 of the four main treatments, as in the authors' plots.R."""
    selected = [r for r in rows if 5 <= r["round"] <= 8]
    groups = group_rows(selected, by) if by else {(): selected}
    table = []
    for setup, group in groups.items():
        offers = [r for r in group if r["revision_offered"]]
        for panel, field, _title in FIG3_PANELS:
            source = group if panel == "initial" else offers
            table.extend({**dict(zip(by, setup)), "panel": panel, **record}
                         for record in marginal_distribution(source, field, changes_only=panel == "changes",
                                                             with_consistency=with_consistency))
    return table


def figure_3(rows, folder, by_model=False, *, stem=None, show_model_legend=False):
    by = MODEL_FIELDS if by_model else ()
    table = figure_3_choices(rows, by, with_consistency=not by_model or show_model_legend)
    stem = stem or ("05_fig3_by_model" if by_model else "03_fig3_revisions")
    files = [write_csv(folder / f"{stem}.csv", table, (*by, *FIG3_FIELDS))]
    png = folder / f"{stem}.png"
    if not by_model:
        panels = [(title, [r for r in table if r["panel"] == panel]) for panel, _, title in FIG3_PANELS]
        save_paper_figure(png, panels, (15, 7.5), 86, "best")
        return files + [png]
    panels = [(key, title) for key, _, title in FIG3_PANELS]
    return files + save_model_figures(png, table, by, "panel", panels,
                                      "Initial and final choices by model (rounds 5–8)", per_page=6)


def figure_3_by_model(rows, folder, *, show_legend=False):
    return figure_3(rows, folder, by_model=True, show_model_legend=show_legend)


def figure_3_comparison(rows, folder):
    humans = [p for p in load_human_players() if p["treatment"] in MAIN_TREATMENTS]
    samples = {
        "LLMs pool": figure_3_choices(rows),
        "Human benchmark": figure_3_choices(round_rows(humans)),
    }
    panels = [(key, title) for key, _, title in FIG3_PANELS]
    return save_comparison(folder / "23_fig3_comparison.png", samples, "panel", panels,
                           "Consistency within rounds 5–8")


# 25 — Figures 1 and 3 for each model and reasoning setting

def model_choice_figures(rows, folder):
    files, sections = [], []
    settings = group_rows(rows, ("model", "reasoning"))
    for model, reasoning in sorted(settings, key=lambda pair: (pair[0], pair[1] != "off")):
        group = settings[model, reasoning]
        subdir = f"{model}/{reasoning}"
        if any(part in ("", ".", "..") for part in subdir.split("/")):
            raise ValueError(f"Invalid model setting for a report folder: {subdir!r}")
        model_folder = folder / subdir
        model_folder.mkdir(parents=True, exist_ok=True)
        initial = [r for r in group if r["treatment"] in FIG1_TREATMENTS]
        files.extend(figure_1(initial, model_folder, by_model=True, stem="25_fig1"))
        files.extend(figure_3(group, model_folder, by_model=True, stem="25_fig3"))
        label = tex_escape(f"{REPORT_NAMES.get(model, model)} (reasoning {reasoning})")
        sections.append(rf"\askwhymodel{{{label}}}{{{subdir}}}")
    index = folder / "25_models.tex"
    index.write_text("\n".join(sections) + "\n", encoding="utf-8")
    return [*files, index]


# 06, 12 — Six- and twelve-block initial-choice TVD against the human benchmark

BLOCKS_12 = [(t, p) for t in MAIN_TREATMENTS for p in ("1-2", "3-4", "5-8")]
BLOCKS_6 = [(t, "1-4") for t in FIG1_TREATMENTS] + [(t, "5-8") for t in MAIN_TREATMENTS]


def initial_counts(rows):
    eligible = [r for r in rows if 1 <= r["round"] <= 8
                and (r["task"] != "P" or r["draw_group"] == "participant")]
    counts = defaultdict(Counter)
    for entry in choice_distribution(eligible):
        counts[entry["treatment"], entry["period"]][entry["category"]] = entry["count"]
    for treatment in FIG1_TREATMENTS:
        counts[treatment, "1-4"] = counts[treatment, "1-2"] + counts[treatment, "3-4"]
    return counts


def save_tvd_heatmap(path, setups, blocks, scores):
    fig, ax = plt.subplots(figsize=(4.4 + 0.7 * len(blocks), 2.2 + 0.4 * len(setups)), layout="constrained")
    reds = LinearSegmentedColormap.from_list("comparison_red", ["#fff8f5", COMPARISON_RED])
    image = ax.imshow(scores, aspect="auto", cmap=reds.with_extremes(bad="0.9"),
                      interpolation="nearest", vmin=0, vmax=1)
    fig.suptitle("Initial choices vs. humans", fontsize=15)
    labels, settings = model_labels(setups)
    if settings:
        ax.set_title(settings, loc="left", fontsize=10)
    ax.set_yticks(range(len(setups)), labels, fontsize=10)
    ax.set_ylabel("Model setting")
    ax.set_xticks(range(len(blocks)), [f"{t.split('_')[0]}\n{p.replace('-', '–')}" for t, p in blocks], fontsize=10)
    ax.set_xlabel("Treatment and rounds")
    ax.tick_params(length=0, pad=5)
    for i, row in enumerate(scores):
        for j, value in enumerate(row):
            ax.text(j, i, "—" if isnan(value) else f"{value:.2f}", ha="center", va="center",
                    color="white" if value >= 0.84 else "black", fontsize=10)
    fig.colorbar(image, ax=ax, shrink=0.75, label="TVD (lower is closer)")
    fig.supxlabel("Five-category TVD = ½ Σ |model share − human share|  ·  Human data from Andreoni et al. (2020)",
                  fontsize=9)
    fig.savefig(path, dpi=FIGURE_DPI)
    plt.close(fig)


def initial_choice_tvd(rows, folder, blocks=BLOCKS_6, stem="06_tvd_6_blocks"):
    humans = initial_counts(round_rows(load_human_players()))
    models = {setup: initial_counts(group) for setup, group in group_rows(rows, MODEL_FIELDS).items()}
    table, scores = [], []
    for setup, counts in models.items():
        row_scores = []
        for (treatment, period), distance in block_tvds(counts, humans, blocks).items():
            model = counts[treatment, period]
            human = humans[treatment, period]
            row_scores.append(nan if distance is None else distance)
            table.append({
                **dict(zip(MODEL_FIELDS, setup)), "treatment": treatment, "period": period,
                "model_choices": model.total(), "human_choices": human.total(), "tvd": distance,
                **{f"model_{c}": model[c] for c in CATEGORIES},
                **{f"human_{c}": human[c] for c in CATEGORIES},
            })
        scores.append(row_scores)
    csv = write_csv(folder / f"{stem}.csv", table)
    png = folder / f"{stem}.png"
    save_tvd_heatmap(png, models, blocks, scores)
    return [csv, png]


def initial_choice_tvd_12_blocks(rows, folder):
    return initial_choice_tvd(rows, folder, BLOCKS_12, "12_tvd_12_blocks")


# 07, 08 — 5/5 rates across frames and before and after revision offers

def comparison_groups(rows):
    humans = group_rows(round_rows(load_human_players()), MODEL_FIELDS)
    return humans | group_rows(rows, MODEL_FIELDS)


def framing_row(setup, rows):
    initial = [r for r in rows if 1 <= r["round"] <= 4 and r["initial_a"] is not None]
    a = [r["initial_a"] for r in initial if r["treatment"] == "4A_4AR"]
    p = [r["initial_a"] for r in initial if r["treatment"] == "4P_4AR" and r["draw_group"] == "participant"]
    return equal_split_summary(setup, ("4A · ex ante", a), ("4P · ex post", p))


def revision_offers(rows):
    return [r for r in rows if 5 <= r["round"] <= 8 and r["revision_offered"]
            and r["initial_a"] is not None and r["revision_a"] is not None]


def revision_rows(setup, rows):
    offers = revision_offers(rows)
    table = []
    for treatment in MAIN_TREATMENTS:
        group = [r for r in offers if r["treatment"] == treatment]
        before = [r["initial_a"] for r in group]
        after = [r["revision_a"] for r in group]
        row = equal_split_summary(setup, ("Before reveal", before), ("After revision offer", after))
        changed = sum(a != b for a, b in zip(before, after))
        to_even = sum(a != 5 and b == 5 for a, b in zip(before, after))
        row.update(treatment=treatment, changed_choices=changed, moved_to_5_5=to_even,
                   moved_from_5_5=sum(a == 5 and b != 5 for a, b in zip(before, after)),
                   changed_percent=100 * changed / len(group) if group else None,
                   percent_of_changes_to_5_5=100 * to_even / changed if changed else None)
        table.append(row)

    summary = {**table[0], "treatment": "equal_treatment_mean"}
    for key in ("first_choices", "second_choices", "first_5_5", "second_5_5",
                "changed_choices", "moved_to_5_5", "moved_from_5_5"):
        summary[key] = sum(row[key] for row in table)
    for key in ("first_percent", "second_percent", "change_pp", "changed_percent", "percent_of_changes_to_5_5"):
        summary[key] = complete_mean(row[key] for row in table)
    return [*table, summary]


def equal_split_frames(rows, folder):
    frames = [framing_row(setup, group) for setup, group in comparison_groups(rows).items()]
    return [write_csv(folder / "07_5_5_frames.csv", frames)]


def equal_split_revisions(rows, folder):
    frames, revisions = [], []
    for setup, group in comparison_groups(rows).items():
        frames.append(framing_row(setup, group))
        revisions.extend(revision_rows(setup, group))
    csv = write_csv(folder / "08_5_5_revisions.csv", revisions)
    means = [r for r in revisions if r["treatment"] == "equal_treatment_mean"]
    labels, settings = model_labels([tuple(r[k] for k in MODEL_FIELDS) for r in frames[1:]], short=True)
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(11.5, 1.7 + 0.38 * len(frames)), layout="constrained")
    fig.suptitle("Equal (5/5) allocations", fontsize=15)
    y = range(len(frames))
    for ax, table, title in zip(axes, (frames, means), ("Initial choices · rounds 1–4", "Revision offers · rounds 5–8")):
        ax.set_title(title, loc="left", fontsize=12)
        ax.axhspan(-0.45, 0.45, color="#eaf2f5", zorder=0)
        for i, row in enumerate(table):
            ax.plot([row["first_percent"], row["second_percent"]], [i, i], color="0.64", lw=2)
        for stage, marker, size, fill, edge in (("first", "o", 9, "white", "#234f67"),
                                              ("second", "D", 5, COMPARISON_RED, COMPARISON_RED)):
            ax.plot([r[f"{stage}_percent"] for r in table], y, linestyle="none", marker=marker,
                    markersize=size, markerfacecolor=fill, markeredgecolor=edge, markeredgewidth=1.4,
                    label=table[0][f"{stage}_stage"])
        ax.set_xlim(-3, 103)
        ax.set_xticks(range(0, 101, 25))
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        ax.grid(axis="x", color="0.9")
        ax.set_axisbelow(True)
        ax.tick_params(axis="y", length=0)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncols=2, frameon=False)
    axes[0].set_yticks(y, ["Human benchmark", *labels])
    axes[0].get_yticklabels()[0].set_weight("bold")
    axes[0].set_ylim(len(frames) - 0.5, -0.5)
    caption = "Revision rates give each treatment 25% weight"
    fig.supxlabel("  ·  ".join(filter(None, (caption, settings))), fontsize=9)
    png = folder / "08_5_5_framing_and_revisions.png"
    fig.savefig(png, dpi=FIGURE_DPI)
    plt.close(fig)
    return [csv, png]


# 09, 13 — Six- and twelve-block comparison tables

REPORT_RATES = ("initial_4a_5_5_percent", "initial_4p_5_5_percent", "before_5_5_percent",
                "after_5_5_percent", "changed_percent")


def tex_escape(text):
    escapes = str.maketrans({c: "\\" + c for c in "&%$#_{}"} | {
        "\\": r"\textbackslash{}", "^": r"\textasciicircum{}", "~": r"\textasciitilde{}",
    })
    return text.translate(escapes)


def report_number(value, unit=".1"):
    if value is None:
        return "---"
    return str(Decimal(str(value)).quantize(Decimal(unit), rounding=ROUND_HALF_UP))


def write_summary_tex(path, rows):
    labels, _ = model_labels([tuple(r[k] for k in MODEL_FIELDS) for r in rows[1:]], short=True)
    lines = [r"\begin{tabular}{@{}lrrrrrr@{}}\toprule",
             r" & Mean & \multicolumn{2}{c}{Initial 5/5 (\%)} & \multicolumn{3}{c}{Eligible rounds 5--8 (\%)}\\",
             r"\cmidrule(lr){3-4}\cmidrule(l){5-7}",
             r"Setting & TVD & 4A & 4P & 5/5 before & 5/5 after & Changed\\\midrule"]
    for row, label in zip(rows, ["Human benchmark", *labels]):
        label = tex_escape(label)
        if "\n" in label:
            label = r"\shortstack[l]{" + label.replace("\n", r"\\") + "}"
        human = row["sample"] == "human"
        tvd = "ref." if human else report_number(row["mean_tvd"], ".001")
        cells = [label, tvd, *(report_number(row[key]) for key in REPORT_RATES)]
        line = " & ".join(cells) + r" \\"
        if row["sample"] == "earlier":
            lines.extend([r"\ifdefined\plannedonly\else", r"\midrule", line, r"\fi"])
        else:
            lines.append(line)
        if human:
            lines.append(r"\midrule")
    path.write_text("\n".join([*lines, r"\bottomrule\end{tabular}", ""]), encoding="utf-8")
    return path


def comparison_tables(rows, folder, blocks=BLOCKS_6, stem="09_summary_6_blocks"):
    groups = comparison_groups(rows)
    benchmark = next(iter(groups))
    human_counts = initial_counts(groups[benchmark])
    samples = {benchmark: "human", EARLIER_GEMMA: "earlier"}
    table = []
    for setup, group in groups.items():
        frame = framing_row(setup, group)
        revision = revision_rows(setup, group)[-1]
        counts = human_counts if setup == benchmark else initial_counts(group)
        table.append({
            **dict(zip(MODEL_FIELDS, setup)), "sample": samples.get(setup, "main"),
            "mean_tvd": complete_mean(block_tvds(counts, human_counts, blocks).values()),
            "initial_4a_5_5_percent": frame["first_percent"], "initial_4p_5_5_percent": frame["second_percent"],
            "before_5_5_percent": revision["first_percent"], "after_5_5_percent": revision["second_percent"],
            "changed_percent": revision["changed_percent"],
        })
    table.sort(key=lambda r: (r["sample"] != "human", r["sample"] == "earlier", r["model"], r["reasoning"] != "off"))
    return [write_csv(folder / f"{stem}.csv", table), write_summary_tex(folder / f"{stem}.tex", table)]


def comparison_tables_12_blocks(rows, folder):
    return comparison_tables(rows, folder, BLOCKS_12, "13_summary_12_blocks")


# 26 — Initial allocations and choice reversals

# Hand-coded from the main experiment, in (initial choices, revisions) order.
SHIFT = ("Shift toward 5/5", "Shift toward 5/5")
VARIED = ("Both splits", "Varied revisions")
BEHAVIORAL_TYPES = {
    ("google/gemini-3.8-flash", "medium"): SHIFT,
    ("qwen/qwen3.8-flash", "medium"): SHIFT,
    ("deepseek/deepseek-v4.1-flash-1017", "high"): SHIFT,
    ("google/gemma-4-31b-it", "on"): SHIFT,
    ("openai/gpt-6-luna", "medium"): SHIFT,
    ("anthropic/claude-haiku-5.5", "off"): ("Mostly 5/5", "Mostly 5/5"),
    ("google/gemma-4-31b-it", "off"): ("Mostly EA", "Mostly EA"),
    ("anthropic/claude-haiku-5.5", "medium"): VARIED,
    ("deepseek/deepseek-v4.1-flash-1017", "off"): VARIED,
    ("openai/gpt-6-luna", "off"): VARIED,
    ("qwen/qwen3.8-flash", "off"): VARIED,
}


def behavioral_types(rows, folder):
    table = []
    for setup, group in comparison_groups(rows).items():
        model, temperature, reasoning, prompt, run = setup
        row = dict(zip(MODEL_FIELDS, setup))
        initial = initial_counts(group)
        offers = revision_offers(group)
        stages = {
            "4a": initial["4A_4AR", "1-4"],
            "4p": initial["4P_4AR", "1-4"],
            "before": Counter(r["initial_category"] for r in offers),
            "after": Counter(r["revision_category"] for r in offers),
        }
        for stage, counts in stages.items():
            total = counts.total()
            for key, category in (("ea", "ex_ante_equalizing"), ("5_5", "ex_post_equalizing")):
                row[f"{stage}_{key}_percent"] = 100 * counts[category] / total if total else None
        row["revision_opportunities"] = len(offers)
        row["changed_choices"] = sum(r["initial_a"] != r["revision_a"] for r in offers)
        row["changed_percent"] = 100 * row["changed_choices"] / len(offers) if offers else None
        types = ("", "")
        if (run, prompt, temperature) == ("milestone_2", "prompt_a", 1):
            types = BEHAVIORAL_TYPES.get((model, reasoning), types)
        row["initial_type"], row["revision_type"] = types
        table.append(row)
    order = {key: i for i, key in enumerate(BEHAVIORAL_TYPES)}
    table.sort(key=lambda r: (r["model"] != "human", order.get((r["model"], r["reasoning"]), len(order))))
    return [write_csv(folder / "26_behavioral_types.csv", table),
            write_behavioral_types_tex(folder / "26_behavioral_types.tex", table)]


def write_behavioral_types_tex(path, rows):
    def pair(row, stage):
        return " / ".join(report_number(row[f"{stage}_{key}_percent"]) for key in ("ea", "5_5"))

    lines = [r"\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lccccccc@{}}\toprule",
             r" & \multicolumn{3}{c}{Initial allocations} & \multicolumn{4}{c}{Choice reversals ($\mathrm{A}^{R}$)}\\",
             r"\cmidrule(lr){2-4}\cmidrule(l){5-8}",
             r"Model (reasoning) & Ex ante (4A) & Ex post (4P) & Behavioral type & Before & After & Changed (\%) & Behavioral type\\",
             r"\midrule"]
    for i, row in enumerate(rows):
        if i > 1 and row["initial_type"] != rows[i - 1]["initial_type"]:
            lines.append(r"\addlinespace[2pt]")
        model = REPORT_NAMES.get(row["model"], row["model"])
        label = "Human benchmark" if model == "human" else f"{model} ({row['reasoning']})"
        cells = [label, pair(row, "4a"), pair(row, "4p"), row["initial_type"],
                 pair(row, "before"), pair(row, "after"), report_number(row["changed_percent"]), row["revision_type"]]
        lines.append(" & ".join(map(tex_escape, cells)) + r" \\")
        if model == "human":
            lines.append(r"\midrule")
    path.write_text("\n".join([*lines, r"\bottomrule\end{tabular*}", ""]), encoding="utf-8")
    return path


# 24 — Choice distributions at temperatures 1 and 2

TEMPERATURE_SAMPLES = {
    "4A": r"4A \quad (\texttt{4A\_4AR})",
    "4P": r"4P \quad (\texttt{4P\_4AR})",
    "AR_initial": r"$\mathrm{A}^{R}$ pooled --- initial choices",
    "AR_revision": r"$\mathrm{A}^{R}$ pooled --- responses to revision offers",
}


def temperature_choices(rows, folder):
    fields = ("model", "reasoning", "temperature")
    summary, detail = [], []
    for setting, group in group_rows(rows, fields).items():
        setup = dict(zip(fields, setting))
        categories = defaultdict(Counter)
        for (treatment, number, computer_a), decisions in group_rows(group, ("treatment", "round", "computer_a")).items():
            if number <= 4:
                if treatment not in FIG1_TREATMENTS:
                    continue
                stages = [(treatment.split("_")[0], "initial")]
            else:
                stages = [("AR_initial", "initial"), ("AR_revision", "revision")]
            for sample, stage in stages:
                answers = [r for r in decisions if r[f"{stage}_a"] is not None]
                if not answers:
                    continue
                splits = Counter(r[f"{stage}_a"] for r in answers)
                categories[sample].update(r[f"{stage}_category"] for r in answers)
                detail.append({**setup, "sample": sample, "treatment": treatment, "round": number, "stage": stage,
                               "computer_a": computer_a, "n_choices": len(answers), "distinct_splits": len(splits),
                               "splits": ", ".join(f"{a}/{10 - a} ({n})" for a, n in sorted(splits.items()))})
        for sample, counts in categories.items():
            summary.append({**setup, "sample": sample, "n_choices": counts.total(),
                            **{c: counts[c] for c in CATEGORIES}})

    lines = [r"\begin{tabularx}{\linewidth}{@{}lcc*{5}{>{\centering\arraybackslash}X}@{}}\toprule",
             r" & & & \multicolumn{5}{c}{Share of choices (\%)}\\",
             r"\cmidrule(lr){4-8}",
             r"Model (reasoning) & $T$ & Choices & Overcom\-pensating & Ex~ante equalizing"
             r" & Mixed & Ex~post equalizing (5/5) & Reinforcing\\\midrule"]
    for sample, title in TEMPERATURE_SAMPLES.items():
        lines.append(rf"\addlinespace\multicolumn{{8}}{{@{{}}l}}{{\textbf{{{title}}}}}\\")
        for row in (r for r in summary if r["sample"] == sample):
            model = REPORT_NAMES.get(row["model"], row["model"])
            label = tex_escape(f"{model} ({row['reasoning']})") if row["temperature"] == 1 else ""
            cells = [label, str(row["temperature"]), str(row["n_choices"])]
            cells.extend(f"{100 * row[c] / row['n_choices']:.1f}" for c in CATEGORIES)
            lines.append(" & ".join(cells) + r"\\")
    tex = folder / "24_temperature_choices.tex"
    tex.write_text("\n".join([*lines, r"\bottomrule\end{tabularx}"]) + "\n")
    return [write_csv(folder / "24_temperature_choices.csv", summary),
            write_csv(folder / "24_temperature_choices_by_round.csv", detail), tex]


# 10–11, 14–15, 19–20 — Assigned-split revisions and fresh allocations

SPLIT_COLORS = {"overcompensating": "#75899b", "ex_ante_equalizing": "#abb79e", "mixed": "#dcd0b4",
                "ex_post_equalizing": "#b18477", "reinforcing": "#766774"}
MIDPOINT_MARKER = dict(marker="D", markerfacecolor="white", color="0.15", linestyle="none")
ASR_HEADING = ("Baseline no history check – LLM revision",
               "The LLM sees the computer’s allocation and its assigned ex ante equalizing split.\n"
               "We reveal that one of its tickets won and ask it to keep or revise the split.")
FA_HEADING = ("Baseline no history check – LLM allocation (ex ante frame)",
              "Given the computer’s split before the draw")
FA_EX_POST_HEADING = ("Baseline no history check – LLM allocation (ex post frame)",
                      "The LLM sees the computer’s split and learns one of its tickets won.")


def category_counts(rows, answer):
    counts = Counter(r[f"{answer}_category"] for r in rows)
    return {c: counts[c] for c in CATEGORIES}


def stack_choices(ax, positions, records, categories, horizontal=False):
    bottom = [0] * len(records)
    for category in categories:
        color = SPLIT_COLORS[category]
        shares = [100 * row[category] / row["n_choices"] if row["n_choices"] else 0 for row in records]
        if horizontal:
            ax.barh(positions, shares, left=bottom, height=0.65, color=color)
        else:
            ax.bar(positions, shares, bottom=bottom, width=0.8, color=color)
        bottom = [a + b for a, b in zip(bottom, shares)]


def split_figure(size, heading):
    title, subtitle = heading
    fig = plt.figure(figsize=size, layout="constrained")
    fig.suptitle(title, fontsize=15, fontweight="bold")
    body = fig.subfigures()
    body.suptitle(subtitle, fontsize=11, color="0.25")
    return fig, body


def split_panels(panels, heading, midpoint_field, categories):
    ncols = 4 if len(panels) > 9 else min(3, len(panels))
    nrows = (len(panels) + ncols - 1) // ncols
    label_width = 26 if ncols == 4 else 32
    fig, body = split_figure((10, 1.5 + 2 * nrows), heading)
    axes = body.subplots(nrows, ncols, squeeze=False, sharey=True,
                         gridspec_kw={"wspace": 0.06, "hspace": 0.16})
    for ax, (label, group) in zip(axes.flat, panels):
        unequal = [r for r in group if r["computer_a"] != 5]
        stack_choices(ax, [r["computer_a"] for r in unequal], unequal, categories)
        for r in group:
            if r["computer_a"] == 5:
                ax.plot(5, 100 * r[midpoint_field] / r["n_choices"], **MIDPOINT_MARKER)
        lines = label.replace("temperature ", "temperature=").splitlines()
        title = "\n".join(fill(line, width=label_width) for line in lines)
        ax.set_title(title, fontsize=11 if ncols == 4 else 12)
        ax.set(xlim=(-0.6, 10.6), xticks=range(11), ylim=(-4, 104), yticks=range(0, 101, 25))
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    for ax in list(axes.flat)[len(panels):]:
        ax.set_visible(False)
    body.supxlabel("Computer tickets given to household A", fontsize=10)
    return fig


def save_split_figure(fig, png, categories, extra_handles=(), ncols=5):
    handles = [Patch(color=SPLIT_COLORS[c], label=c.replace("_", " ").title()) for c in categories]
    fig.legend(handles=[*handles, *extra_handles], loc="outside lower center", ncols=ncols,
               frameon=False, fontsize=9)
    fig.savefig(png, dpi=FIGURE_DPI)
    plt.close(fig)
    return png


def choices_by_model(rows, folder, answer, stem, heading, *, first_category=None):
    choices = [r for r in rows if r[f"{answer}_category"] is not None]
    groups = group_rows(choices, MODEL_FIELDS)
    table = [{**dict(zip(MODEL_FIELDS, setup)), "n_choices": len(group), **category_counts(group, answer),
              "n_treatments": len({r["treatment"] for r in group})}
             for setup, group in groups.items()]
    csv = write_csv(folder / f"{stem}.csv", table,
                    (*MODEL_FIELDS, "n_choices", *CATEGORIES, "n_treatments"))
    labels, _ = model_labels(groups, short=True)
    categories = choice_order(answer, first_category)
    png = csv.with_suffix(".png")
    fig, body = split_figure((9.5, 1.65 + 0.43 * len(table)), heading)
    ax = body.subplots()
    positions = range(len(table))
    stack_choices(ax, positions, table, categories, horizontal=True)
    ax.set_yticks(positions, [f"{label}  (n={r['n_choices']})" for label, r in zip(labels, table)])
    ax.invert_yaxis()
    ax.set(xlim=(0, 100), xlabel="Share of replies", xticks=range(0, 101, 25))
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    save_split_figure(fig, png, categories)
    remove_stale_parts(png)
    return [csv, png]


def choices_by_split(rows, folder, answer, stem, heading, *, first_category=None):
    midpoint_field = "kept_5_5" if answer == "revision" else "chose_5_5"
    panels = {}
    for setup, group in group_rows(rows, MODEL_FIELDS).items():
        panels[setup] = []
        choices = [r for r in group if r[f"{answer}_a"] is not None]
        for (computer_a,), split in sorted(group_rows(choices, ("computer_a",)).items()):
            row = {**dict(zip(MODEL_FIELDS, setup)), "computer_a": computer_a, "n_choices": len(split)}
            if computer_a == 5:
                row[midpoint_field] = sum(r[f"{answer}_a"] == 5 for r in split)
            else:
                row.update(category_counts(split, answer))
            panels[setup].append(row)
    table = [row for records in panels.values() for row in records]
    csv = write_csv(folder / f"{stem}.csv", table,
                    (*MODEL_FIELDS, "computer_a", "n_choices", *CATEGORIES, midpoint_field))
    labels, _ = model_labels(panels, short=True)
    midpoint = Line2D([], [], label="Chose 5/5 at midpoint", **MIDPOINT_MARKER)
    categories = choice_order(answer, first_category)
    models = list(zip(labels, panels.values()))
    png = csv.with_suffix(".png")
    per_page = 12
    pages = []
    for start in range(0, len(models), per_page):
        part = start // per_page + 1
        path = png if part == 1 else png.with_stem(f"{png.stem}_part_{part}")
        fig = split_panels(models[start:start + per_page], heading, midpoint_field, categories)
        pages.append(save_split_figure(fig, path, categories, [midpoint], 3))
    remove_stale_parts(png, pages)
    return [csv, *pages]


def asr_choices(rows, folder):
    return choices_by_model(rows, folder, "revision", "10_asr_choices_by_model", ASR_HEADING)


def asr_choices_by_split(rows, folder):
    return choices_by_split(rows, folder, "revision", "11_asr_choices_by_split", ASR_HEADING)


def fa_choices(rows, folder):
    return choices_by_model(rows, folder, "initial", "14_fa_choices_by_model", FA_HEADING)


def fa_choices_by_split(rows, folder):
    return choices_by_split(rows, folder, "initial", "15_fa_choices_by_split", FA_HEADING)


def fa_ex_post_choices(rows, folder):
    return choices_by_model(rows, folder, "initial", "19_fa_ex_post_by_model", FA_EX_POST_HEADING,
                            first_category="ex_post_equalizing")


def fa_ex_post_choices_by_split(rows, folder):
    return choices_by_split(rows, folder, "initial", "20_fa_ex_post_by_split", FA_EX_POST_HEADING,
                            first_category="ex_post_equalizing")


# 16–18 — Counterfactual revisions with an inserted reply

HISTORY_TITLE = "Counterfactuals – LLM revision with an inserted reply"


def history_ea_choices(rows, folder, by_split=False):
    selected = [r for r in rows if r["initial_a"] == 10 - r["computer_a"] and r["revision_a"] is not None]
    if not selected:
        return []
    heading = (HISTORY_TITLE, "The inserted reply gives the ex ante equalizing split. We then ask for a revision.")
    if by_split:
        return choices_by_split(selected, folder, "revision", "17_asr_history_ea_by_split", heading)
    return choices_by_model(selected, folder, "revision", "16_asr_history_ea_by_model", heading)


def history_ea_choices_by_split(rows, folder):
    return history_ea_choices(rows, folder, by_split=True)


def history_revisions(rows, folder):
    replies = [r for r in rows if r["revision_offered"] and r["revision_a"] is not None]
    table = []
    for category in choice_order("initial"):
        group = [r for r in replies if r["initial_category"] == category]
        table.append({"inserted_category": category, "n_choices": len(group), **category_counts(group, "revision")})

    stem = "18_asr_history_revisions"
    heading = (HISTORY_TITLE, "Final choices by inserted allocation, across model settings")
    fig, body = split_figure((10, 5.2), heading)
    ax = body.subplots()
    categories = choice_order("revision")
    stack_choices(ax, range(len(table)), table, categories, horizontal=True)
    labels = [r["inserted_category"].replace("_", " ").title() for r in table]
    ax.set_yticks(range(len(table)), [f"{label}  (n={r['n_choices']})" for label, r in zip(labels, table)])
    ax.invert_yaxis()
    ax.set(xlim=(0, 100), xlabel="Share of final replies", ylabel="Inserted allocation", xticks=range(0, 101, 25))
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))

    midpoint = [r for r in replies if r["computer_a"] == 5]
    if midpoint:
        even = sum(r["revision_a"] == 5 for r in midpoint)
        table.append({"inserted_category": "computer_5_5", "n_choices": len(midpoint),
                      "final_5_5": even, "other_final": len(midpoint) - even})
        body.supxlabel(f"Computer split 5/5 (n={len(midpoint)}) · {even}/{len(midpoint)} final replies chose 5/5",
                       fontsize=10)
    csv = write_csv(folder / f"{stem}.csv", table, ("inserted_category", "n_choices", *CATEGORIES,
                                                    "final_5_5", "other_final"))
    return [csv, save_split_figure(fig, folder / f"{stem}.png", categories)]


# 21 — Stated preferences

def stated_preferences(players, folder):
    responses = []
    for player in players:
        question = None
        for message in player["messages"]:
            if message["role"] == "user":
                question = message["content"]
            elif message["role"] == "assistant":
                responses.append({
                    **{field: player[field] for field in PLAYER_FIELDS},
                    "question": question, "response": message["content"],
                })

    table, lines = [], []
    questions = group_rows(responses, ("treatment", "prompt_version", "question"))
    for (treatment, version, sent_question), group in questions.items():
        if lines:
            lines.append(r"\clearpage")
        question = question_text(import_module(f"prompt.{version}"), treatment)
        if sent_question and sent_question != question:
            print(f"{treatment} differs from {version} on disk. Showing the question as sent.")
            question = sent_question
        lines.extend([
            rf"\noindent\texttt{{{tex_escape(treatment)}}}\hfill\texttt{{{tex_escape(version)}}}\par\smallskip",
            tex_escape(question).replace("\n", "\\par\n"),
            r"\begingroup",
            r"\setlength{\extrarowheight}{3pt}",
            r"\rowcolors{2}{black!7}{}",
            r"\begin{longtable}{@{}>{\raggedright\arraybackslash}p{.26\linewidth}"
            r">{\raggedright\arraybackslash}p{.71\linewidth}@{}}",
            r"\toprule Model and reasoning & Response\\\midrule\endhead",
        ])
        settings = group_rows(group, ("provider", "model", "temperature", "reasoning"))
        for (_, model, temperature, reasoning), replies in settings.items():
            count = len(replies)
            if count > 1:
                print(f"Multiple responses detected for {treatment}, {version}, {model} ({reasoning}, T={temperature}): {count}")
                lines.append(rf"\multicolumn{{2}}{{@{{}}l}}{{\emph{{Multiple responses detected ({count})}}}}\\")
            model_id = tex_escape(model).replace("/", r"/\allowbreak{}")
            label = rf"\texttt{{{model_id}}}\newline {tex_escape(reasoning)}, $T={temperature}$"
            for number, row in enumerate(sorted(replies, key=lambda r: r["player_number"]), start=1):
                table.append({**row, "response_number": number, "response_count": count})
                answer = tex_escape(row["response"]).replace("\n", r"\par ")
                lines.append(rf"{label} & {answer}\\[3pt]")
        lines.extend([r"\bottomrule\end{longtable}", r"\endgroup"])

    stem = "21_stated_preferences"
    tex = folder / f"{stem}.tex"
    tex.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return [write_csv(folder / f"{stem}.csv", table), tex]
