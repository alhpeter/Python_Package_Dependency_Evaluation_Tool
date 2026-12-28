
import os
import textwrap
from math import pi, sqrt

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D


def save_graph_image(
    G: nx.DiGraph,
    output_dir: str,
    node_priority_scores: dict[str, float]
):
    """
    Generate a high-resolution Python package dependency graph.

    Features:
        - Blue monochromatic colour scheme.
        - Black-and-white print compatibility.
        - Circular nodes at every dependency level.
        - Larger nodes represent higher investigation priority.
        - All dependency arrows have equal width; the graph has no edge weights.
        - Large, bold package labels.
        - High-contrast dependency arrows.
        - Compact inline legend beside the main heading.
        - Minimal whitespace.
        - PNG and vector PDF exports.
    """

    os.makedirs(output_dir, exist_ok=True)

    ROOT = "ROOT_PROJECT"

    # ==================================================
    # 1. CONFIGURATION
    # ==================================================

    LABEL_FONT_SIZE = 18
    ROOT_FONT_SIZE = 17

    HORIZONTAL_GAP = 34
    LEVEL_GAP = 2.7

    DPI = 400

    # Blue monochromatic palette.

    DEPTH_COLORS = {
        1: "#245B85",
        2: "#6FA3C8",
    }

    ROOT_COLOR = "#102A43"
    DEEP_COLOR = "#C5DDED"

    EDGE_COLOR = "#263746"
    NODE_EDGE_COLOR = "#000000"
    TEXT_COLOR = "#000000"

    # ==================================================
    # 2. CALCULATE DEPENDENCY DEPTHS
    # ==================================================

    if ROOT not in G:
        raise ValueError(
            f"Root node '{ROOT}' does not exist in the graph."
        )

    depths = {}

    for node in G.nodes:
        try:
            depths[node] = nx.shortest_path_length(
                G,
                ROOT,
                node
            )
        except nx.NetworkXNoPath:
            depths[node] = 0

    levels = {}

    for node, depth in depths.items():
        levels.setdefault(depth, []).append(node)

    max_depth = max(depths.values(), default=0)

    # ==================================================
    # 3. NODE SIZING
    # ORIGINAL INVESTIGATION-PRIORITY WEIGHTING
    # ==================================================

    node_sizes = {}

    for node in G.nodes:

        if node == ROOT:
            node_sizes[node] = 1600

        else:
            score = max(
                0,
                min(
                    node_priority_scores.get(node, 0),
                    1
                )
            )

            # ORIGINAL FORMULA PRESERVED EXACTLY.

            node_sizes[node] = 350 + score * 2200

    node_diameters = {
        node: 2 * sqrt(size / pi)
        for node, size in node_sizes.items()
    }

    # ==================================================
    # 4. CALCULATE LABEL WIDTHS
    # ==================================================

    label_widths = {}

    for node in G.nodes:

        font_size = (
            ROOT_FONT_SIZE
            if node == ROOT
            else LABEL_FONT_SIZE
        )

        label_widths[node] = max(
            len(node) * font_size * 0.62,
            node_diameters[node]
        )

    # ==================================================
    # 5. DYNAMIC HIERARCHICAL LAYOUT
    # ==================================================

    slot_widths = {
        node: label_widths[node] + HORIZONTAL_GAP
        for node in G.nodes
    }

    level_widths = {
        depth: sum(
            slot_widths[node]
            for node in nodes
        )
        for depth, nodes in levels.items()
    }

    max_width = max(
        level_widths.values(),
        default=500
    )

    figure_width = max_width / 72 + 1.0

    figure_height = (
        max(1, max_depth) * LEVEL_GAP + 3.0
    )

    fig, ax = plt.subplots(
        figsize=(figure_width, figure_height),
        facecolor="white"
    )

    experiment_name = (
        os.path.basename(
            os.path.normpath(output_dir)
        )
        .replace("_", " ")
        .title()
    )

    # ==================================================
    # 6. POSITION NODES
    # ==================================================

    pos = {}

    for depth, nodes in levels.items():

        width = level_widths[depth]
        cursor = -width / 144

        for node in nodes:

            slot_inches = slot_widths[node] / 72

            x = cursor + slot_inches / 2
            y = -depth * LEVEL_GAP

            pos[node] = (x, y)

            cursor += slot_inches

    # ==================================================
    # 7. ASSIGN NODE COLOURS
    # ==================================================

    node_colors = []

    for node in G.nodes:

        if node == ROOT:
            node_colors.append(ROOT_COLOR)

        elif depths[node] == 1:
            node_colors.append(DEPTH_COLORS[1])

        elif depths[node] == 2:
            node_colors.append(DEPTH_COLORS[2])

        else:
            node_colors.append(DEEP_COLOR)

    # ==================================================
    # 8. DRAW DEPENDENCY EDGES
    # ==================================================

    nx.draw_networkx_edges(
        G,
        pos,
        ax=ax,

        edge_color=EDGE_COLOR,
        width=1.8,
        alpha=1.0,

        arrows=True,
        arrowsize=20,
        arrowstyle="-|>",

        min_source_margin=9,
        min_target_margin=14,

        connectionstyle="arc3,rad=0.0"
    )

    # ==================================================
    # 9. DRAW ALL NODES AS CIRCLES
    # ==================================================

    nx.draw_networkx_nodes(
        G,
        pos,
        ax=ax,

        nodelist=list(G.nodes),

        node_color=node_colors,

        node_size=[
            node_sizes[node]
            for node in G.nodes
        ],

        node_shape="o",

        edgecolors=NODE_EDGE_COLOR,
        linewidths=2.0,

        alpha=1.0
    )

    # ==================================================
    # 10. DRAW PACKAGE LABELS
    # ==================================================

    for node in G.nodes:

        x, y = pos[node]

        font_size = (
            ROOT_FONT_SIZE
            if node == ROOT
            else LABEL_FONT_SIZE
        )

        max_chars = max(
            8,
            int(
                label_widths[node]
                / (font_size * 0.62)
            )
        )

        label = "\n".join(
            textwrap.wrap(
                node,
                width=max_chars,
                break_long_words=True,
                break_on_hyphens=True
            )
        )

        ax.annotate(
            label,

            xy=(x, y),

            xytext=(
                0,
                -node_diameters[node] / 2 - 10
            ),

            textcoords="offset points",

            ha="center",
            va="top",

            fontsize=font_size,
            fontweight="bold",
            fontname="DejaVu Sans",

            color=TEXT_COLOR,

            annotation_clip=False
        )

    # ==================================================
    # 11. MAIN HEADING
    # ==================================================

    fig.text(
        0.5,
        0.975,

        f"Python Package Dependency Network: {experiment_name}",

        ha="center",
        va="top",

        fontsize=22,
        fontweight="bold",

        color="#000000"
    )

    # ==================================================
    # 12. COMPACT FOOTER LEGEND
    # ==================================================

    legend_handles = [
        Line2D([], [], marker="o", linestyle="", markerfacecolor=ROOT_COLOR,
               markeredgecolor="black", markeredgewidth=1.2, markersize=10,
               label="Project"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor=DEPTH_COLORS[1],
               markeredgecolor="black", markeredgewidth=1.2, markersize=10,
               label="Direct\ndependency (1 hop)"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor=DEPTH_COLORS[2],
               markeredgecolor="black", markeredgewidth=1.2, markersize=10,
               label="Transitive\ndependency (2 hops)"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor=DEEP_COLOR,
               markeredgecolor="black", markeredgewidth=1.2, markersize=10,
               label="Transitive\ndependency (3+ hops)"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor="white",
               markeredgecolor="black", markeredgewidth=1.2, markersize=8,
               label="Lower investigation\npriority"),
        Line2D([], [], marker="o", linestyle="", markerfacecolor="white",
               markeredgecolor="black", markeredgewidth=1.2, markersize=12,
               label="Higher investigation\npriority"),
    ]

    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.01, 0.008, 0.98, 0.06),
        ncol=6,
        mode="expand",
        frameon=False,
        fontsize=13,
        prop={"weight": "bold"},
        labelspacing=0.5,
        columnspacing=0.5,
        handletextpad=0.25,
        handlelength=0.65,
        borderaxespad=0,
    )

    # ==================================================
    # 13. REMOVE UNNECESSARY WHITESPACE
    # ==================================================

    ax.axis("off")

    ax.margins(0)

    min_x = min(
        x for x, y in pos.values()
    )

    max_x = max(
        x for x, y in pos.values()
    )

    ax.set_xlim(
        min_x - 0.6,
        max_x + 0.6
    )

    ax.set_ylim(
        -max_depth * LEVEL_GAP - 1.2,
        1.8
    )

    fig.subplots_adjust(
        left=0.01,
        right=0.99,
        top=0.91,
        bottom=0.10
    )

    # ==================================================
    # 14. EXPORT HIGH-RESOLUTION PNG
    # ==================================================

    png_path = os.path.join(
        output_dir,
        "dependency_graph.png"
    )

    fig.savefig(
        png_path,
        dpi=DPI,
        bbox_inches="tight",
        pad_inches=0.08,
        facecolor="white",
        edgecolor="none"
    )

    # ==================================================
    # 15. EXPORT VECTOR PDF
    # ==================================================

    pdf_path = os.path.join(
        output_dir,
        "dependency_graph.pdf"
    )

    fig.savefig(
        pdf_path,
        format="pdf",
        bbox_inches="tight",
        pad_inches=0.08,
        facecolor="white",
        edgecolor="none"
    )

    # ==================================================
    # 16. CLOSE FIGURE
    # ==================================================

    plt.close(fig)

    print("\nDependency graph generated successfully!")
    print(f"PNG: {png_path}")
    print(f"PDF: {pdf_path}")
