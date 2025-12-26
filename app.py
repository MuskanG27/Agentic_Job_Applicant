import sys, asyncio, os, time
import streamlit as st
from playwright.sync_api import sync_playwright
from main import full_resume_app

# Windows Async Fix
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

st.set_page_config(page_title="Agentic Job Applier", layout="wide")

if 'memory' not in st.session_state:
    st.session_state.memory = {"Work Authorization": "Yes", "Notice Period": "Immediate"}

st.title("🤖 Autonomous Job Application Agent")

with st.sidebar:
    st.header("🧠 Agent Memory")
    for q, a in st.session_state.memory.items():
        st.write(f"**{q}:** {a}")

col1, col2 = st.columns(2)
with col1:
    jd = st.text_area("Step 1: Paste Job Description", height=200)
    app_url = st.text_input("Step 3: Application Portal URL")
with col2:
    resume_text = st.text_area("Your Current Resume Text", height=275)

# --- STEP 1: ANALYZE ---
if st.button("🔍 Analyze Resume & Suggest Changes"):
    inputs = {"job_description": jd, "raw_resume": resume_text, "suggestions": "",
              "keywords": [], "common_questions": st.session_state.memory, "unresolved_questions": []}
    result = full_resume_app.invoke(inputs)
    st.markdown("### 💡 AI Recommendations")
    st.info(result['suggestions'])

# --- STEP 2: UPLOAD ---
st.divider()
st.subheader("📤 Step 2: Upload Your Modified PDF")
uploaded_file = st.file_uploader("Upload your final PDF", type="pdf")

if uploaded_file:
    with open("final_resume.pdf", "wb") as f:
        f.write(uploaded_file.getbuffer())
    st.success("PDF saved locally for automation.")

# --- STEP 3: APPLY ---
if st.button("🚀 Step 3: Launch Agent to Apply"):
    if not os.path.exists("final_resume.pdf"):
        st.error("Please upload your PDF first!")
    elif not app_url:
        st.error("Please provide an application URL.")
    else:
        st.info("Launching browser... The window will stay open until YOU close it.")
        with sync_playwright() as p:
            # Launch with automation bypass
            browser = p.chromium.launch(
                headless=False,
                slow_mo=500,
                args=["--disable-blink-features=AutomationControlled"]
            )

            # Create context normally (no_timeout removed here)
            context = browser.new_context()
            page = context.new_page()

            # NEW: Disable timeouts for the page so it never crashes while you are working
            page.set_default_timeout(0)

            page.goto(app_url)

            # HIGHLIGHTER LOGIC
            page.evaluate("""
                () => {
                    const elements = document.querySelectorAll('input, textarea, select');
                    elements.forEach(el => {
                        el.style.border = '3px solid yellow';
                        el.style.backgroundColor = '#ffffcc';
                    });
                }
            """)

            st.warning("Agent has highlighted fields. Please review and complete the form.")

            try:
                # Attempt to upload PDF
                page.set_input_files("input[type='file']", "final_resume.pdf")
                st.success("✅ Resume attached! Finish the form in the browser window.")
            except Exception as e:
                st.warning("Could not find an auto-upload field. Please upload manually.")

            # WAIT FOR USER: This keeps the window open until you click 'X'
            page.wait_for_event("close")
            st.info("Browser session ended.")