import streamlit as st
import pandas as pd
import copy

# ---------------- TASK DEFINITIONS ----------------
def easy_task():
    return {
        "available_seats": 2,
        "total_seats": 2,
        "users": [
            {"id": "U1", "requested_seats": 1, "payment_status": "success", "priority": "low"},
            {"id": "U2", "requested_seats": 1, "payment_status": "success", "priority": "medium"}
        ],
        "waitlist": [],
        "history": []
    }


def medium_task():
    return {
        "available_seats": 1,
        "total_seats": 1,
        "users": [
            {"id": "U1", "requested_seats": 1, "payment_status": "deducted_failed", "priority": "high"},
            {"id": "U2", "requested_seats": 1, "payment_status": "success", "priority": "medium"}
        ],
        "waitlist": [],
        "history": []
    }


def hard_task():
    return {
        "available_seats": 2,
        "total_seats": 2,
        "users": [
            {"id": "U1", "requested_seats": 2, "payment_status": "failed", "priority": "high"},
            {"id": "U2", "requested_seats": 1, "payment_status": "success", "priority": "medium"},
            {"id": "U3", "requested_seats": 1, "payment_status": "success", "priority": "low"}
        ],
        "waitlist": [],
        "history": []
    }


# ---------------- ENVIRONMENT ----------------
class TicketEnv:
    def __init__(self):
        self.state = {}

    def reset(self, task):
        self.state = copy.deepcopy(task)
        return self.state

    def step(self, action):
        reward = 0
        reason = ""

        user = next((u for u in self.state["users"] if u["id"] == action["user_id"]), None)

        if not user:
            return 0, "Invalid User"

        if action["action_type"] == "allocate":
            if user["payment_status"] == "success":
                if action["seats"] <= self.state["available_seats"]:
                    self.state["available_seats"] -= action["seats"]
                    reward = 10
                    reason = "Seats Allocated Successfully"
                else:
                    reason = "Not Enough Seats"

        elif action["action_type"] == "waitlist":
            self.state["waitlist"].append(user["id"])
            reward = 5
            reason = "Added to Waitlist"

        elif action["action_type"] == "retry_payment":
            if user["payment_status"] in ["failed", "deducted_failed"]:
                user["payment_status"] = "success"
                reward = 8
                reason = "Payment Retried Successfully"

        elif action["action_type"] == "refund":
            if user["payment_status"] == "deducted_failed":
                user["payment_status"] = "refunded"
                reward = 7
                reason = "Refund Processed"

        self.state["history"].append({
            "User": action["user_id"],
            "Action": action["action_type"],
            "Reward": reward,
            "Reason": reason
        })

        return reward, reason


# ---------------- STREAMLIT UI ----------------
st.set_page_config(page_title="Smart Ticket Booking Dashboard", layout="wide")

st.title("🎟 Smart Ticket Booking Dashboard")

env = TicketEnv()

# Session State Init
if "state" not in st.session_state:
    st.session_state.state = easy_task()

# ---------------- SIDEBAR ----------------
st.sidebar.header("⚙ Controls")

# Task Selector
task_choice = st.sidebar.selectbox("Select Task Difficulty", ["Easy", "Medium", "Hard"])

# Reset Button
if st.sidebar.button("Load Task"):
    if task_choice == "Easy":
        st.session_state.state = env.reset(easy_task())

    elif task_choice == "Medium":
        st.session_state.state = env.reset(medium_task())

    else:
        st.session_state.state = env.reset(hard_task())

env.state = st.session_state.state


# User Action Inputs
user_ids = [u["id"] for u in env.state["users"]]

selected_user = st.sidebar.selectbox("Choose User", user_ids)

selected_action = st.sidebar.selectbox(
    "Choose Action",
    ["allocate", "waitlist", "retry_payment", "refund"]
)

selected_seats = st.sidebar.number_input("Seats", 1, 5, 1)

# Submit Action
if st.sidebar.button("Submit Action"):
    reward, reason = env.step({
        "action_type": selected_action,
        "user_id": selected_user,
        "seats": selected_seats
    })

    st.session_state.state = env.state

    st.sidebar.success(reason)


# ---------------- DASHBOARD METRICS ----------------
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Available Seats", env.state["available_seats"])

with col2:
    st.metric("Waitlist Count", len(env.state["waitlist"]))

with col3:
    total_reward = sum(h["Reward"] for h in env.state["history"]) if env.state["history"] else 0
    st.metric("Total Reward", total_reward)


# ---------------- USERS TABLE ----------------
st.subheader("👥 User Information")
users_df = pd.DataFrame(env.state["users"])
st.dataframe(users_df, use_container_width=True)


# ---------------- EFFICIENCY ----------------
st.subheader("📈 Efficiency Score")

used_seats = env.state["total_seats"] - env.state["available_seats"]
efficiency = (used_seats / env.state["total_seats"]) * 100

st.progress(int(efficiency))
st.write(f"Efficiency: **{efficiency:.2f}%**")


# ---------------- GRAPHS ----------------
if env.state["history"]:
    history_df = pd.DataFrame(env.state["history"])

    st.subheader("📊 Reward Trend")
    st.line_chart(history_df["Reward"])

    st.subheader("📉 Seat Utilization")
    seat_chart = pd.DataFrame({
        "Seats": [used_seats, env.state["available_seats"]]
    }, index=["Used", "Remaining"])

    st.bar_chart(seat_chart)


# ---------------- HISTORY ----------------
st.subheader("📜 Action History")

if env.state["history"]:
    st.dataframe(pd.DataFrame(env.state["history"]), use_container_width=True)
else:
    st.info("No actions taken yet.")