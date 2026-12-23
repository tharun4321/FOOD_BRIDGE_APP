
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, date, time

# FastAPI backend URL
API_URL = "https://food-bridge-wmv9.onrender.com"

st.set_page_config(
    page_title="FoodBridge",
    page_icon="🍲",
    layout="wide"
)


# Helper function to display API responses
def get_message(response):
    try:
        result = response.json()

        if response.status_code >= 400:
            return False, result.get("detail", result)

        if isinstance(result, dict):
            message = result.get("message")

            if message:
                return True, message

        return True, result

    except requests.exceptions.JSONDecodeError:
        return False, "Invalid response from server"


# Application title
st.sidebar.title("🍲 FoodBridge")
st.sidebar.write("Share Food. Reduce Waste. Help People.")

menu = st.sidebar.selectbox(
    "Select Operation",
    [
        "Dashboard",
        "Donate Food",
        "Find Food",
        "Manage Requests"
    ]
)


# --------------------------------------------------
# 1. DASHBOARD
# --------------------------------------------------

if menu == "Dashboard":

    st.title("📊 FoodBridge Dashboard")
    st.write("Overview of food donations and requests.")

    try:
        response = requests.get(
            f"{API_URL}/dashboard",
            timeout=10
        )

        response.raise_for_status()
        data = response.json()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Donations",
            data.get("total_donations", 0)
        )

        col2.metric(
            "Available Donations",
            data.get("available_donations", 0)
        )

        col3.metric(
            "Total Requests",
            data.get("total_requests", 0)
        )

        col4.metric(
            "Approved Requests",
            data.get("approved_requests", 0)
        )

    except requests.exceptions.RequestException as e:
        st.error(f"Backend connection error: {e}")


# --------------------------------------------------
# 2. DONATE FOOD
# --------------------------------------------------

elif menu == "Donate Food":

    st.title("🍱 Donate Food")
    st.write("Enter the food donation details below.")

    with st.form("donate_food_form"):

        donor_name = st.text_input("Donor Name")

        food_name = st.text_input("Food Name")

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            step=1
        )

        location = st.text_input("Location")

        pickup_date = st.date_input(
            "Pickup Date",
            value=date.today()
        )

        pickup_time = st.time_input(
            "Pickup Time",
            value=time(18, 0)
        )

        notes = st.text_area("Additional Information")

        submit = st.form_submit_button("Donate Food")

        if submit:

            if not donor_name or not food_name or not location:
                st.warning("Please fill in all required fields.")

            else:

                pickup_deadline = datetime.combine(
                    pickup_date,
                    pickup_time
                ).strftime("%Y-%m-%d %H:%M")

                payload = {
                    "donor_name": donor_name,
                    "food_name": food_name,
                    "quantity": quantity,
                    "location": location,
                    "pickup_deadline": pickup_deadline,
                    "notes": notes
                }

                try:
                    # Sending individual parameters to FastAPI
                    response = requests.post(
                        f"{API_URL}/food",
                        params=payload,
                        timeout=10
                    )

                    success, result = get_message(response)

                    if success:
                        st.success(result)
                    else:
                        st.error(result)

                except requests.exceptions.RequestException as e:
                    st.error(f"Backend connection error: {e}")


# --------------------------------------------------
# 3. FIND FOOD
# --------------------------------------------------

elif menu == "Find Food":

    st.title("🔍 Find Available Food")
    st.write("Browse available food donations and request food.")

    try:
        response = requests.get(
            f"{API_URL}/food",
            timeout=10
        )

        response.raise_for_status()

        food_data = response.json()

        if not food_data:
            st.info("No food donations available.")

        else:

            available_food = False

            for food_id, food in food_data.items():

                if food.get("status") == "Available":

                    available_food = True

                    st.subheader(food["food_name"])

                    col1, col2 = st.columns(2)

                    col1.write(
                        f"**Donor:** {food['donor_name']}"
                    )

                    col1.write(
                        f"**Quantity:** {food['quantity']}"
                    )

                    col1.write(
                        f"**Location:** {food['location']}"
                    )

                    col2.write(
                        f"**Pickup Deadline:** {food['pickup_deadline']}"
                    )

                    col2.write(
                        f"**Notes:** {food['notes']}"
                    )

                    with st.form(f"request_form_{food_id}"):

                        st.write("Request this food")

                        organization_name = st.text_input(
                            "Organization Name",
                            key=f"org_{food_id}"
                        )

                        contact = st.text_input(
                            "Contact Number",
                            key=f"contact_{food_id}"
                        )

                        requested_quantity = st.number_input(
                            "Required Quantity",
                            min_value=1,
                            max_value=int(food["quantity"]),
                            step=1,
                            key=f"quantity_{food_id}"
                        )

                        request_submit = st.form_submit_button(
                            "Request Food"
                        )

                        if request_submit:

                            if not organization_name or not contact:
                                st.warning(
                                    "Please enter organization name and contact."
                                )

                            else:

                                payload = {
                                    "organization_name": organization_name,
                                    "contact": contact,
                                    "requested_quantity": requested_quantity
                                }

                                try:
                                    # Sending individual parameters
                                    response = requests.post(
                                        f"{API_URL}/food/{food_id}/request",
                                        params=payload,
                                        timeout=10
                                    )

                                    success, result = get_message(response)

                                    if success:
                                        st.success(result)
                                    else:
                                        st.error(result)

                                except requests.exceptions.RequestException as e:
                                    st.error(
                                        f"Backend connection error: {e}"
                                    )

                    st.divider()

            if not available_food:
                st.info("No available food donations at the moment.")

    except requests.exceptions.RequestException as e:
        st.error(f"Backend connection error: {e}")


# --------------------------------------------------
# 4. MANAGE REQUESTS
# --------------------------------------------------

elif menu == "Manage Requests":

    st.title("📋 Manage Food Requests")
    st.write("Approve, reject, or mark food requests as collected.")

    try:
        response = requests.get(
            f"{API_URL}/requests",
            timeout=10
        )

        response.raise_for_status()

        requests_data = response.json()

        if not requests_data:

            st.info("No food requests received yet.")

        else:

            # Convert dictionary into a list for displaying
            rows = []

            for request_id, request in requests_data.items():

                rows.append({
                    "Request ID": request_id,
                    "Food ID": request["food_id"],
                    "Food Name": request["food_name"],
                    "Organization": request["organization_name"],
                    "Contact": request["contact"],
                    "Quantity": request["requested_quantity"],
                    "Status": request["status"]
                })

            df = pd.DataFrame(rows)

            st.subheader("All Food Requests")
            st.dataframe(df, use_container_width=True)

            st.divider()

            for request_id, request in requests_data.items():

                st.subheader(
                    f"Request #{request_id} - {request['food_name']}"
                )

                st.write(
                    f"**Organization:** {request['organization_name']}"
                )

                st.write(
                    f"**Contact:** {request['contact']}"
                )

                st.write(
                    f"**Quantity:** {request['requested_quantity']}"
                )

                st.write(
                    f"**Status:** {request['status']}"
                )

                # Approve or Reject pending requests
                if request["status"] == "Pending":

                    col1, col2 = st.columns(2)

                    with col1:

                        if st.button(
                            "Approve",
                            key=f"approve_{request_id}"
                        ):

                            try:
                                response = requests.put(
                                    f"{API_URL}/requests/{request_id}",
                                    params={"status": "Approved"},
                                    timeout=10
                                )

                                success, result = get_message(response)

                                if success:
                                    st.success(result)
                                    st.rerun()
                                else:
                                    st.error(result)

                            except requests.exceptions.RequestException as e:
                                st.error(f"Backend connection error: {e}")

                    with col2:

                        if st.button(
                            "Reject",
                            key=f"reject_{request_id}"
                        ):

                            try:
                                response = requests.put(
                                    f"{API_URL}/requests/{request_id}",
                                    params={"status": "Rejected"},
                                    timeout=10
                                )

                                success, result = get_message(response)

                                if success:
                                    st.success(result)
                                    st.rerun()
                                else:
                                    st.error(result)

                            except requests.exceptions.RequestException as e:
                                st.error(f"Backend connection error: {e}")

                # Mark approved requests as collected
                elif request["status"] == "Approved":

                    if st.button(
                        "Mark as Collected",
                        key=f"collect_{request_id}"
                    ):

                        try:
                            response = requests.put(
                                f"{API_URL}/requests/{request_id}/collect",
                                timeout=10
                            )

                            success, result = get_message(response)

                            if success:
                                st.success(result)
                                st.rerun()
                            else:
                                st.error(result)

                        except requests.exceptions.RequestException as e:
                            st.error(f"Backend connection error: {e}")

                st.divider()

    except requests.exceptions.RequestException as e:
        st.error(f"Backend connection error: {e}")
