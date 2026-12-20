import streamlit as st
import streamlit.components.v1 as components
import json
import urllib.request
import urllib.error
from datetime import datetime

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="FOG MODE | Train Alert",
    page_icon="🚆",
    layout="wide"
)

API_URL = "http://127.0.0.1:3000/analyze"

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: white;
}

.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #38bdf8;
    text-align: center;
}

.subtitle {
    text-align: center;
    color: #94a3b8;
    font-size: 17px;
    margin-bottom: 25px;
}

.section-title {
    color: #38bdf8;
    font-size: 23px;
    font-weight: bold;
}

.metric-card {
    background: #172337;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #263850;
    text-align: center;
    min-height: 115px;
}

.metric-label {
    color: #94a3b8;
    font-size: 15px;
}

.metric-value {
    color: white;
    font-size: 27px;
    font-weight: bold;
    margin-top: 10px;
}

.stButton > button {
    background-color: #0284c7;
    color: white;
    border-radius: 10px;
    border: none;
    padding: 12px;
    font-weight: bold;
    width: 100%;
}

.stButton > button:hover {
    background-color: #0369a1;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ---------------- HEADER ----------------

st.markdown(
    '<div class="main-title">🚆 FOG MODE</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Smart Train Connection Alert System</div>',
    unsafe_allow_html=True
)

st.divider()

# ---------------- SIDEBAR ----------------

st.sidebar.title("⚙️ Journey Settings")

first_train = st.sidebar.text_input(
    "First Train Number", "12727"
)

first_train_name = st.sidebar.text_input(
    "First Train Name", "Godavari Express"
)

starting_station = st.sidebar.text_input(
    "Starting Station", "Hyderabad"
)

connecting_train = st.sidebar.text_input(
    "Connecting Train Number", "12805"
)

final_destination = st.sidebar.text_input(
    "Final Destination", "Visakhapatnam"
)

st.sidebar.divider()
st.sidebar.subheader("⏰ Train Timings")

arrival_time = st.sidebar.time_input(
    "Scheduled Arrival",
    value=datetime.strptime("10:30", "%H:%M").time()
)

departure_time = st.sidebar.time_input(
    "Connecting Train Departure",
    value=datetime.strptime("11:15", "%H:%M").time()
)

st.sidebar.divider()

delay = st.sidebar.slider(
    "Train Delay (minutes)",
    0, 180, 15, step=5
)

minimum_transfer = st.sidebar.slider(
    "Minimum Transfer Time (minutes)",
    5, 90, 30, step=5
)

# ---------------- JOURNEY OVERVIEW ----------------

st.markdown(
    '<div class="section-title">📊 Journey Overview</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🚆 First Train")
    st.info(
        f"Train: {first_train}\n\n"
        f"Name: {first_train_name}\n\n"
        f"Starting Station: {starting_station}"
    )

with col2:
    st.markdown("### 🏁 Connecting Train")
    st.info(
        f"Train: {connecting_train}\n\n"
        f"Final Destination: {final_destination}\n\n"
        f"Departure: {departure_time.strftime('%I:%M %p')}"
    )

st.info(
    "Demo mode: Delay values are entered manually. "
    "Live railway tracking is not connected."
)

st.divider()

# ---------------- CONNECTION ANALYSIS ----------------

st.markdown(
    '<div class="section-title">📈 Connection Risk Analysis</div>',
    unsafe_allow_html=True
)

check_button = st.button("🔍 CHECK MY CONNECTION")

if check_button:

    # ---------------- SEND DATA TO LAMBDA ----------------

    payload = {
        "first_train": first_train,
        "connecting_train": connecting_train,
        "starting_station": starting_station,
        "final_destination": final_destination,
        "scheduled_arrival": arrival_time.strftime("%H:%M"),
        "connecting_departure": departure_time.strftime("%H:%M"),
        "delay": delay,
        "minimum_transfer": minimum_transfer
    }

    try:
        request = urllib.request.Request(
            API_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with st.spinner("Analyzing your journey using AWS Lambda..."):
            with urllib.request.urlopen(request, timeout=30) as response:
                api_response = json.loads(
                    response.read().decode("utf-8")
                )

        # API Gateway wraps Lambda response inside body
        result = api_response

        if isinstance(api_response.get("body"), str):
            result = json.loads(api_response["body"])

        if api_response.get("statusCode", 200) != 200:
            st.error(result.get("error", "Backend analysis failed."))
            st.stop()

        if not result.get("success", False):
            st.error(result.get("error", "Journey analysis failed."))
            st.stop()

    except urllib.error.HTTPError as error:
        st.error(f"API HTTP Error: {error.code}")
        st.stop()

    except urllib.error.URLError:
        st.error(
            "Cannot connect to the Lambda backend. "
            "Make sure SAM local API is running."
        )
        st.stop()

    except (ValueError, KeyError, TypeError) as error:
        st.error(f"Invalid backend response: {error}")
        st.stop()

    except Exception as error:
        st.error(f"Something went wrong: {error}")
        st.stop()

    # ---------------- GET LAMBDA RESULTS ----------------

    expected_arrival = result["expected_arrival"]
    available_time = result["available_connection_minutes"]
    connection_status = result["connection_status"]
    message = result["message"]

    if connection_status == "MISSED":
        status = "🚨 MISSED CONNECTION"
        color = "#ef4444"

    elif connection_status == "AT RISK":
        status = "⚠️ AT RISK"
        color = "#f59e0b"

    else:
        status = "✅ SAFE"
        color = "#22c55e"

    # ---------------- RESULTS ----------------

    st.markdown(
        '<div id="result-section"></div>',
        unsafe_allow_html=True
    )

    st.markdown("## 📊 Journey Analysis")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Train Delay</div>
            <div class="metric-value">{delay} min</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Expected Arrival</div>
            <div class="metric-value">{expected_arrival}</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Available Connection</div>
            <div class="metric-value">{available_time} min</div>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    st.markdown(f"""
    <div style="
        background-color:#172337;
        border-left:8px solid {color};
        padding:25px;
        border-radius:14px;
        text-align:center;
    ">
        <h2 style="color:{color};">{status}</h2>
        <p style="font-size:18px;color:white;">{message}</p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.markdown("### 🧾 Journey Summary")

    s1, s2 = st.columns(2)

    with s1:
        st.write(f"**First Train:** {first_train}")
        st.write(f"**Train Name:** {first_train_name}")
        st.write(f"**Starting Station:** {starting_station}")

    with s2:
        st.write(f"**Connecting Train:** {connecting_train}")
        st.write(f"**Final Destination:** {final_destination}")
        st.write(f"**Minimum Transfer:** {minimum_transfer} min")

    st.success("Journey analysis completed by FOG MODE Lambda backend.")

    # ---------------- AUTOMATIC SCROLL ----------------

    components.html("""
    <script>
    const scrollToResult = () => {
        const doc = window.parent.document;
        const result = doc.getElementById("result-section");

        if (result) {
            result.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
        }
    };

    setTimeout(scrollToResult, 300);
    </script>
    """, height=0)

# ---------------- FOOTER ----------------

st.divider()

st.markdown("""
<center style="color:#64748b;">
FOG MODE | Smart Train Connection Alert System
<br>
Academic Project | Demo Version
</center>
""", unsafe_allow_html=True)