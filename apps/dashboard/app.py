# apps/dashboard/app.py
import streamlit as st
import requests
import os

st.set_page_config(page_title="Sentinal OpsCenter", layout="centered")
st.title(" Sentinal OpsCenter – Live Status")

backend_url = os.getenv("BACKEND_URL", "http://localhost:8000")

st.markdown(f"**Backend target:** `{backend_url}`")

if st.button("Check Backend Health"):
    try:
        resp = requests.get(f"{backend_url}/health", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            st.success(f" Backend alive: {data}")
        else:
            st.error(f" Backend returned {resp.status_code}")
    except Exception as e:
        st.error(f"Cannot reach backend: {e}")

st.divider()
st.markdown("### Webhook Test (manual)")
event_type = st.text_input("Event type", "test.event")
payload_data = st.text_area("Payload (JSON)", '{"example": true}')
if st.button("Send test webhook"):
    try:
        import json
        payload = {"event": event_type, "data": json.loads(payload_data)}
        resp = requests.post(f"{backend_url}/webhook", json=payload, timeout=5)
        st.write("Response:", resp.json())
    except Exception as e:
        st.error(f"Webhook failed: {e}")