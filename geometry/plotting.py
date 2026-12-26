import matplotlib.pyplot as plt

def plot_polygon_with_bars(vertices, inner_polygon=None, h_bars_bottom=None, v_bars_bottom=None, h_bars_top=None, v_bars_top=None, title="Pile Cap Preview"):
    """
    Plots the pile cap shape, inner polygon (if any), and reinforcement bars.
    Returns the matplotlib Figure object.
    """
    fig, ax = plt.subplots(figsize=(8, 6), facecolor="#1a1a2e")
    ax.set_facecolor("#0f0f23")

    # Plot outer boundary
    x_coords = [v[0] for v in vertices] + [vertices[0][0]]
    y_coords = [v[1] for v in vertices] + [vertices[0][1]]
    ax.plot(x_coords, y_coords, "w-", linewidth=2.5, label="Outer Boundary")
    
    # Plot vertices
    for i, (x, y) in enumerate(vertices):
        ax.plot(x, y, "wo", markersize=6)
        ax.text(x, y, f" P{i+1}", color="#00d4ff", fontsize=10, fontweight="bold",
                verticalalignment="bottom", horizontalalignment="left")

    # Plot inner boundary
    if inner_polygon is not None:
        try:
            if inner_polygon.geom_type == 'Polygon':
                x_inner, y_inner = inner_polygon.exterior.xy
                ax.plot(x_inner, y_inner, color="#ffaa00", linestyle="--", linewidth=1.5, label="Inner Boundary (Cover)")
        except Exception:
            pass

    # Helper to plot bars
    def plot_bars(bars, color, linestyle, label_prefix, is_horizontal):
        if not bars: return
        labeled = False
        for bar in bars:
            label = f"{label_prefix} (T{bar['diameter_mm']}@{bar['spacing_mm']}c/c)" if not labeled else ""
            if is_horizontal:
                ax.plot([bar['start'], bar['end']], [bar['coord'], bar['coord']], color=color, linestyle=linestyle, linewidth=1.5, alpha=0.8, label=label)
            else:
                ax.plot([bar['coord'], bar['coord']], [bar['start'], bar['end']], color=color, linestyle=linestyle, linewidth=1.5, alpha=0.8, label=label)
            labeled = True

    plot_bars(h_bars_bottom, "#00d4ff", "-", "Bottom X", True)
    plot_bars(v_bars_bottom, "#7b2ff7", "-", "Bottom Y", False)
    plot_bars(h_bars_top, "#ff6b6b", "-.", "Top X", True)
    plot_bars(v_bars_top, "#81c784", "-.", "Top Y", False)

    ax.set_aspect('equal', adjustable='datalim')
    ax.set_title(title, color="#ffffff", fontsize=12, pad=15)
    ax.set_xlabel("X (mm)", color="#aaaacc", fontsize=10)
    ax.set_ylabel("Y (mm)", color="#aaaacc", fontsize=10)
    
    ax.tick_params(colors="#aaaacc", labelsize=9)
    for spine in ax.spines.values():
        spine.set_edgecolor("#333366")
    
    ax.grid(True, color="#333366", linestyle=":", alpha=0.5)
    
    # Legend handling
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    if by_label:
        ax.legend(by_label.values(), by_label.keys(), loc='upper right', 
                  bbox_to_anchor=(1.25, 1), facecolor="#0f0f23", edgecolor="#333366", labelcolor="#e0eaff")
        
    plt.tight_layout()
    return fig
