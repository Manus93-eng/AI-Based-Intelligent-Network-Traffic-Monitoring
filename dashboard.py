
import streamlit as st
import pandas as pd
import time

st.set_page_config(
    page_title="AI IoT Network Monitor",
    page_icon="📡",
    layout="wide"
)

st.title("📡 AI-Based Network Traffic Monitoring")

st.caption(
    "Next-Generation IoT Networks | "
    "Real-Time Anomaly Detection System"
)

ICONS = {
    "NORMAL": "🟢",
    "SUSPICIOUS": "🟡",
    "ANOMALY": "🔴",
    "WAITING": "⚪"
}

NAMES = {
    "ESP32_01": "Node 1 — Sensor",
    "ESP32_02": "Node 2 — Heartbeat",
    "ESP32_03": "Node 3 — Traffic Generator"
}


@st.fragment(run_every="2s")
def show():

    try:

        df = pd.read_csv("live_results.csv")

        df = df.dropna(
            subset=["device_id", "status", "timestamp"]
        )

    except (
        FileNotFoundError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError
    ):

        st.info("Start live_detection.py first.")
        return

    if df.empty:
        st.info("Waiting for incoming network traffic...")
        return

    df["time"] = pd.to_datetime(
        df["timestamp"], unit="s"
    )

    latest = (
        df.groupby("device_id")
        .tail(1)
        .sort_values("device_id")
    )

    # Overall network status
    if "ANOMALY" in latest["status"].values:

        overall = "ANOMALY"

    elif any(latest["status"] != "NORMAL"):

        overall = "SUSPICIOUS"

    else:

        overall = "NORMAL"

    # Check if monitoring program is still running
    data_age = time.time() - df["timestamp"].max()

    if data_age > 5:

        st.warning(
            "Monitoring data is outdated. "
            "Check live_detection.py."
        )

        st.subheader("⚪ LIVE MONITORING OFFLINE")

    else:

        st.subheader(
            f"{ICONS[overall]} NETWORK STATUS: {overall}"
        )

    st.divider()

    # Individual node status
    cols = st.columns(len(latest))

    for col, (_, r) in zip(cols, latest.iterrows()):

        with col:

            st.subheader(
                NAMES.get(r.device_id, r.device_id)
            )

            st.metric(
                "Last reported status",
                f"{ICONS.get(r.status, '⚪')} {r.status}"
            )

            st.metric(
                "Packet rate",
                f"{r.packet_rate:.2f} pkt/s"
                if pd.notna(r.packet_rate)
                else "Waiting"
            )

            st.metric(
                "Packet size",
                f"{r.packet_size:.0f} bytes"
                if pd.notna(r.packet_size)
                else "Waiting"
            )

            st.caption(
                f"Last packet at log time: "
                f"{r.seconds_since_packet:.1f}s ago"
            )

    st.divider()

    # Display the most recent 120 seconds
    recent = df[
        df["timestamp"] >= df["timestamp"].max() - 120
    ]

    left, right = st.columns(2)

    with left:

        st.subheader("Live Packet Rate")

        st.line_chart(
            recent,
            x="time",
            y="packet_rate",
            color="device_id"
        )

        st.caption(
            "Instantaneous estimate: 1 / interarrival time"
        )

    with right:

        st.subheader("Live Packet Size")

        st.line_chart(
            recent,
            x="time",
            y="packet_size",
            color="device_id"
        )

    st.divider()

    st.subheader("AI Anomaly Scores and Thresholds")

    for col, device in zip(
        st.columns(len(latest)),
        latest["device_id"]
    ):

        node_data = recent[
            recent["device_id"] == device
        ]

        with col:

            st.markdown(f"**{device}**")

            st.line_chart(
                node_data.set_index("time")[
                    ["anomaly_score", "threshold"]
                ]
            )

    st.divider()

    st.subheader("Recent Network Alerts")

    alerts = df[
        df["status"].isin(["ANOMALY", "SUSPICIOUS"])
    ].tail(30)

    if alerts.empty:

        st.success("No suspicious or anomalous records.")

    else:

        st.dataframe(
            alerts[[
                "time",
                "device_id",
                "packet_rate",
                "packet_size",
                "anomaly_score",
                "status"
            ]].iloc[::-1],
            use_container_width=True,
            hide_index=True
        )

    st.caption(
        "Automatic refresh: 2 seconds | "
        "Device-specific Isolation Forest models"
    )


show()
