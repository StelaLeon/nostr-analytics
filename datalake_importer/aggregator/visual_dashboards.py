import pandas as pd  # Only for matplotlib compatibility
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots as sp


class PreviewPlot:
    """This is a collection of predefined visual dashboards, trying to standardize so we reuse and automatically test"""

    def __init__(self):
        self.kind_colors = {0: "#FF6B6B", 1: "#4ECDC4", 3: "#45B7D1", 7: "#FFA07A"}

    def daily_preview(self, df) -> go.Figure:
        fig = px.line(
            df,
            x="date",
            y="total_messages",
            color="pubkey_",
            title="Messages Posted Over Time by User",
            labels={"total_messages": "Daily Messages", "date": "Date"},
            hover_data=["pubkey_"],
        )

        fig.update_layout(hovermode="x unified", legend_title="Users (shortened pubkeys)")

        return fig


class OverviewVisualizationPlots:
    """This is a collection of demo plots for quick visualization"""

    def __init__(self):
        self.kind_colors = {0: "#FF6B6B", 1: "#4ECDC4", 3: "#45B7D1", 7: "#FFA07A"}

    def create_activity_timeline(self, stats_filtered, fig) -> go.Figure:
        for i, (_, row) in enumerate(stats_filtered.groupby("pubkey_").first().iterrows()):
            user_stats = stats_filtered[stats_filtered["pubkey_"] == row.name]

            fig.add_trace(
                go.Scatter(
                    x=[
                        user_stats["earliest_date"].min(),
                        user_stats["latest_date"].max(),
                    ],
                    y=[i, i],
                    mode="lines+markers",
                    name=f"{row.name[:8]}...",
                    line=dict(width=8),
                    showlegend=False,
                ),
                row=2,
                col=2,
            )
        fig.update_xaxes(title_text="Date", row=2, col=2)
        fig.update_yaxes(title_text="Users", row=2, col=2)

        return fig

    def create_total_message_by_user_and_kind(self, stats_filtered, fig) -> go.Figure:
        for kind in sorted(stats_filtered["kind"].unique()):
            kind_data = stats_filtered[stats_filtered["kind"] == kind]
            fig.add_trace(
                go.Bar(
                    x=[f"{pubkey[:8]}..." for pubkey in kind_data["pubkey_"]],
                    y=kind_data["total_messages"],
                    name=f"Kind {kind}",
                    marker_color=self.kind_colors.get(kind, "#666"),
                    legendgroup="kind2",
                ),
                row=2,
                col=1,
            )
        fig.update_xaxes(title_text="User", row=2, col=1)
        fig.update_yaxes(title_text="Total Messages", row=2, col=1)

        return fig

    def create_message_frequency_per_user_and_kind(self, stats_filtered, fig) -> go.Figure:
        fig.add_trace(
            go.Bar(
                x=[f"{row['pubkey_'][:8]}...\nKind {row['kind']}" for _, row in stats_filtered.iterrows()],
                y=stats_filtered["frequency"],
                marker_color=[self.kind_colors.get(kind, "#666") for kind in stats_filtered["kind"]],
                showlegend=False,
            ),
            row=1,
            col=2,
        )
        fig.update_xaxes(title_text="User + Kind", row=1, col=2)
        fig.update_yaxes(title_text="Messages/Day", row=1, col=2)
        return fig

    def create_daily_msg_by_kind(self, daily_filtered, fig) -> go.Figure:
        for kind in sorted(daily_filtered["kind"].unique()):
            kind_data = daily_filtered[daily_filtered["kind"] == kind]
            daily_totals = kind_data.groupby("latest_date")["total_messages"].sum().reset_index()

            fig.add_trace(
                go.Scatter(
                    x=daily_totals["latest_date"],
                    y=daily_totals["total_messages"],
                    mode="lines+markers",
                    name=f"Kind {kind}",
                    line=dict(color=self.kind_colors.get(kind, "#666")),
                    legendgroup="kind",
                ),
                row=1,
                col=1,
            )

        fig.update_xaxes(title_text="Date", row=1, col=1)
        fig.update_yaxes(title_text="Messages", row=1, col=1)

        return fig

    def create_dashboard(self, df) -> go.Figure:
        """
        Create a comprehensive dashboard with multiple subplots.
        This is meant to create a default visualization module in order to monitor data automatically
        """

        top_n_users = 500
        top_users = df.groupby("pubkey_")["total_messages"].sum().nlargest(top_n_users).index

        # Filter data for top users
        daily_filtered = df[df["pubkey_"].isin(top_users)]
        stats_filtered = daily_filtered[daily_filtered["pubkey_"].isin(top_users)]
        print(" \n while daily_filtered is: " + daily_filtered.columns)

        fig = sp(
            rows=2,
            cols=2,
            subplot_titles=[
                "Daily Messages Over Time by Kind",
                "Message Frequency by User and Kind",
                "Total Messages by User and Kind",
                "Activity Timeline by User",
            ],
            specs=[
                [{"secondary_y": False}, {"secondary_y": False}],
                [{"secondary_y": False}, {"secondary_y": False}],
            ],
        )

        fig.update_layout(
            height=800,
            title_text="Nostr Event Analysis Dashboard",
            title_x=0.5,
            showlegend=True,
        )

        print("Plot 1: Daily messages time series by kind")
        fig = self.create_daily_msg_by_kind(daily_filtered, fig)

        print("Plot 2: Message frequency heatmap-style bar chart")
        fig = self.create_message_frequency_per_user_and_kind(stats_filtered, fig)

        print("Plot 3: Total messages by user and kind")
        fig = self.create_total_message_by_user_and_kind(stats_filtered, fig)

        print("Plot 4: Activity timeline (earliest to latest per user)")
        fig = self.create_activity_timeline(stats_filtered, fig)

        return fig


class UserVisualizationPlots:
    def __init__(self):
        self.kind_colors = {0: "#FF6B6B", 1: "#4ECDC4", 3: "#45B7D1", 7: "#FFA07A"}

    def create_daily_messages_plot(self, user_data, fig) -> go.Figure:
        """This computes the daily messages by kind."""

        for kind in sorted(user_data["kind"].unique()):
            kind_data = user_data[user_data["kind"] == kind].sort_values("date")
            fig.add_trace(
                go.Scatter(
                    x=kind_data["date"],
                    y=kind_data["total_messages"],
                    mode="lines+markers",
                    name=f"Kind {kind}",
                    line=dict(color=self.kind_colors.get(kind, "#666")),
                ),
                row=1,
                col=1,
            )
        return fig

    def create_cumulative_message_plot(self, user_data, fig) -> go.Figure:
        for kind in sorted(user_data["kind"].unique()):
            kind_data = user_data[user_data["kind"] == kind].sort_values("date")
            cumulative = kind_data["total_messages"].cumsum()
            fig.add_trace(
                go.Scatter(
                    x=kind_data["date"],
                    y=cumulative,
                    mode="lines",
                    name=f"Kind {kind} (Cumulative)",
                    line=dict(color=self.kind_colors.get(kind, "#666"), dash="dash"),
                    showlegend=False,
                ),
                row=1,
                col=2,
            )
        return fig

    def create_per_week_day_plots(self, user_data, fig) -> go.Figure:
        user_data_with_dow = user_data.copy()
        user_data_with_dow["day_of_week"] = pd.to_datetime(user_data_with_dow["date"]).dt.day_name()

        dow_activity = user_data_with_dow.groupby(["day_of_week", "kind"])["total_messages"].sum().reset_index()

        for kind in sorted(dow_activity["kind"].unique()):
            kind_data = dow_activity[dow_activity["kind"] == kind]
            fig.add_trace(
                go.Bar(
                    x=kind_data["day_of_week"],
                    y=kind_data["total_messages"],
                    name=f"Kind {kind}",
                    marker_color=self.kind_colors.get(kind, "#666"),
                    showlegend=False,
                ),
                row=2,
                col=1,
            )
        return fig

    def create_event_distribution_pie(self, user_stats, fig):
        kind_totals = user_stats.groupby("kind")["total_messages"].sum()
        fig.add_trace(
            go.Pie(
                labels=[f"Kind {k}" for k in kind_totals.index],
                values=kind_totals.values,
                marker_colors=[self.kind_colors.get(k, "#666") for k in kind_totals.index],
                showlegend=False,
            ),
            row=2,
            col=2,
        )
        return fig

    # Step 4: Create individual focused plots
    def create_detailed_plots(self, daily_counts, overall_stats, selected_pubkey=None):
        """Create detailed plots for a specific user"""

        if selected_pubkey is None:
            print("computing top user")
            selected_pubkey = overall_stats.groupby("pubkey_")["total_messages"].sum().idxmax()

        user_data = daily_counts[daily_counts["pubkey_"] == selected_pubkey]
        title_suffix = f"for {selected_pubkey}"

        # Create individual plots
        fig = sp(
            rows=2,
            cols=2,
            specs=[
                [{"type": "xy"}, {"type": "xy"}],  # Row 1: both xy plots
                [{"type": "xy"}, {"type": "domain"}],  # Row 2: xy plot, then pie chart
            ],
            subplot_titles=[
                f"Daily Messages by Kind {title_suffix}",
                f"Cumulative Messages {title_suffix}",
                f"Activity Patterns {title_suffix}",
                f"Event Kind Distribution {title_suffix}",
            ],
        )

        fig.update_layout(height=800, title_text=f"Detailed Analysis {title_suffix}")

        # Daily messages by kind
        fig = self.create_daily_messages_plot(user_data, fig)

        # Cumulative messages
        fig = self.create_cumulative_message_plot(user_data, fig)

        # Activity heatmap by day of week and hour (if we had hour data)
        # For now, show activity by day of week
        fig = self.create_per_week_day_plots(user_data, fig)

        # Event kind distribution pie chart
        fig = self.create_event_distribution_pie(user_data, fig)

        return fig
