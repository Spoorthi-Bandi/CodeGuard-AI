import copy
import html
import requests
import streamlit as st

# ==================================================
# CONFIGURATION
# ==================================================

API_URL = "https://codeguard-ai-backend.onrender.com"
MAX_REPAIR_ATTEMPTS = 5

st.set_page_config(
    page_title="CodeGuard AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# THEME
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: Inter, sans-serif;
    color-scheme: light;
}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background: #F2F8FC;
    color: #0F2A3D;
}
.block-container {
    max-width: 100%;
    padding: 2.6rem 2rem 1rem 2rem;
}
[data-testid="stSidebar"] {
    background: white;
    border-right: 1px solid #D5E6F0;
}
h1, h2, h3, h4 {
    color: #0F2A3D !important;
    font-weight: 800 !important;
}
h1 { font-size: 2.8rem !important; }
h2 { font-size: 2.3rem !important; }
h3 { font-size: 1.65rem !important; }
h4 { font-size: 1.3rem !important; }
p, li, label {
    color: #4A6478;
    font-size: 1.12rem;
}
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    font-size: 1rem;
}
.stButton > button {
    background: #0E7490;
    color: white;
    border: 1px solid #0E7490;
    border-radius: 12px;
    min-height: 46px;
    font-weight: 700;
}
.stButton > button:hover {
    background: #0A5C73;
    color: white;
    border-color: #0A5C73;
}
.stButton > button p {
    color: white !important;
    font-size: 1.12rem;
}
[data-testid="stFileUploaderDropzone"] {
    background: #EFF8FC;
    border: 2px dashed #8EC5DA;
    border-radius: 14px;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: white;
    border: 1px solid #D5E6F0;
    border-radius: 16px;
}
[data-testid="stExpander"] {
    background: white;
    border: 1px solid #D5E6F0;
    border-radius: 12px;
}
[data-testid="stExpander"] summary p {
    font-size: 1.12rem;
    font-weight: 700;
}
pre {
    background: #F2F8FC !important;
}
pre code, pre code span {
    color: #0F2A3D !important;
    font-size: 1rem;
}
.hero {
    background: #E1F2F8;
    border: 1px solid #BFDDEA;
    border-radius: 20px;
    padding: 18px 30px;
    margin-bottom: 14px;
}
.hero-badge {
    color: #0E7490;
    background: white;
    border-radius: 20px;
    padding: 6px 12px;
    font-size: 14px;
    font-weight: 800;
}
.hero-title {
    color: #0A4A5E;
    font-size: clamp(32px, 3.6vw, 46px);
    font-weight: 800;
    margin-top: 8px;
    line-height: 1.1;
}
.hero-subtitle {
    color: #2C5568;
    font-size: 18px;
    margin-top: 4px;
}
.metric-card {
    background: white;
    border: 1px solid #D5E6F0;
    border-radius: 14px;
    padding: 16px;
    min-height: 90px;
}
.metric-label {
    color: #4A6478;
    font-size: 14px;
    font-weight: 700;
}
.metric-value {
    color: #0F2A3D;
    font-size: 24px;
    font-weight: 800;
    overflow-wrap: anywhere;
    margin-top: 8px;
}
.failure-card {
    background: white;
    border: 1px solid #D5E6F0;
    border-radius: 12px;
    padding: 13px 16px;
    margin-bottom: 9px;
}
.failure-title {
    color: #0F2A3D;
    font-weight: 700;
    font-size: 1.15rem;
}
.small-muted {
    color: #4A6478;
    font-size: 16px;
}
.privacy {
    background: #E6F6EC;
    color: #0B5B36;
    padding: 12px;
    border-radius: 12px;
    font-size: 15px;
    font-weight: 700;
}
.badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 14px;
    font-weight: 800;
    margin-left: 8px;
    vertical-align: middle;
}
.badge-pending  { background:#FFF4D6; color:#8A5A00; }
.badge-applied  { background:#E6F6EC; color:#0B5B36; }
.badge-rejected { background:#FDE8E8; color:#9B1C1C; }
.badge-unavail  { background:#EAEFF3; color:#4A6478; }
.banner-pass {
    background: #E6F6EC;
    border: 1px solid #A8DCBE;
    border-radius: 16px;
    padding: 22px 26px;
    color: #0B5B36;
    font-size: 24px;
    font-weight: 800;
}
.banner-fail {
    background: #FDE8E8;
    border: 1px solid #F1B4B4;
    border-radius: 16px;
    padding: 18px 24px;
    color: #9B1C1C;
    font-size: 20px;
    font-weight: 800;
}
hr {
    border-color: #D5E6F0;
}

/* ---------- upload step ---------- */
.step-eyebrow { font-size:13px; font-weight:800; color:#0E7490; letter-spacing:0.1em; margin-top:4px; }
.how-row { display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:16px; margin:6px 0 14px 0; }
.how-card { display:flex; gap:12px; align-items:flex-start; background:white; border:1px solid #D5E6F0; border-radius:14px; padding:12px 14px; }
.how-num { width:30px; height:30px; border-radius:8px; background:#E1F2F8; color:#0E7490; font-weight:800; font-size:16px; display:flex; align-items:center; justify-content:center; flex:none; }
.how-title { font-size:17px; font-weight:800; color:#0F2A3D; line-height:1.2; }
.how-sub { font-size:15px; color:#4A6478; line-height:1.35; margin-top:2px; }
[data-testid="stFileUploaderDropzone"] { padding: 1rem; }

/* ---------- sidebar ---------- */
[data-testid="stSidebarHeader"] { padding: 0.6rem 1rem 0 1rem; height: auto; min-height: 0; }
[data-testid="stSidebarUserContent"] { padding: 0.4rem 1.2rem 1rem 1.2rem; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.8rem; }

.brand-row { display:flex; align-items:center; gap:12px; }
.brand-logo { width:44px; height:44px; border-radius:11px; background:#0E7490; color:white; display:flex; align-items:center; justify-content:center; font-size:22px; flex:none; }
.brand-name { font-size:21px; font-weight:800; color:#0F2A3D; line-height:1.1; }
.brand-sub  { font-size:12px; font-weight:700; color:#4A6478; letter-spacing:0.06em; }

.side-section { border-top:1px solid #E1EDF4; padding-top:14px; }
.side-label { font-size:13px; font-weight:800; color:#0E7490; letter-spacing:0.08em; margin-bottom:10px; }

.wf-bar { height:5px; background:#D5E6F0; border-radius:4px; margin-bottom:12px; overflow:hidden; }
.wf-bar-fill { height:100%; background:#0E7490; border-radius:4px; }
.wf-item { display:flex; align-items:center; gap:10px; padding:7px 10px; border-radius:8px; font-size:17px; color:#4A6478; border:1.5px solid transparent; margin-bottom:3px; }
.wf-item.done { color:#0F2A3D; }
.wf-item.current { background:#E1F2F8; border-color:#0E7490; color:#0F2A3D; font-weight:700; }
.wf-item.failed { color:#9B1C1C; font-weight:700; }
.wf-radio { width:14px; height:14px; border-radius:50%; border:2px solid #B8CCD8; flex:none; box-sizing:border-box; }
.wf-item.done .wf-radio { background:#0E7490; border-color:#0E7490; }
.wf-item.current .wf-radio { background:#0E7490; border-color:#0E7490; box-shadow: inset 0 0 0 2px #E1F2F8; }
.wf-item.failed .wf-radio { background:#C53030; border-color:#C53030; }

.info-box { background:#EFF8FC; border:1px solid #D5E6F0; border-radius:10px; padding:10px 12px; font-size:15px; color:#0F2A3D; line-height:1.4; overflow-wrap:anywhere; }
.info-box .muted { color:#4A6478; font-size:14px; }
.info-box .outcome { font-size:14px; font-weight:700; margin-top:4px; }
.outcome.ok { color:#0B5B36; } .outcome.bad { color:#9B1C1C; } .outcome.warn { color:#8A5A00; } .outcome.neutral { color:#4A6478; }

.recent-row { display:flex; align-items:center; gap:9px; font-size:16px; color:#0F2A3D; margin-bottom:8px; }
.recent-row .rname { font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:110px; }
.recent-row .rstat { color:#4A6478; }
.sdot { width:9px; height:9px; border-radius:50%; flex:none; display:inline-block; }
.sdot.green { background:#1F9D55; } .sdot.amber { background:#E0A800; } .sdot.red { background:#C53030; } .sdot.grey { background:#9AAEBB; }
.sys-row { display:flex; gap:16px; flex-wrap:wrap; font-size:15px; color:#0F2A3D; font-weight:600; }
.sys-row span.item { display:flex; align-items:center; gap:6px; }
.side-note { font-size:13px; color:#4A6478; margin-top:8px; }
</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE
# ==================================================

DEFAULTS = {
    "analysis_id": None,
    "analysis": None,
    "current_failures": [],
    "initial_failures": [],
    "patch_preview": None,
    "repair_history": [],
    "failure_tracker": [],
    "last_result": None,
    "repair_attempts": 0,
    "iteration": 1,
    "completed": False,
    "run_tests_pending": False,
    "project_name": None,
    "log_name": None
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = copy.deepcopy(value)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

@st.cache_data(ttl=5, show_spinner=False)
def fetch_history():
    try:
        response = requests.get(f"{API_URL}/history", timeout=2)
        if response.status_code == 200:
            return response.json().get("items", [])
    except requests.RequestException:
        pass
    return []


@st.cache_data(ttl=15, show_spinner=False)
def fetch_system_status():
    try:
        response = requests.get(f"{API_URL}/system-status", timeout=8)
        if response.status_code == 200:
            return response.json()
    except requests.RequestException:
        pass
    return {"api": False, "docker": None, "model": None}


def reset_session():
    # deepcopy so the shared DEFAULTS lists are never mutated
    for key, value in DEFAULTS.items():
        st.session_state[key] = copy.deepcopy(value)
    fetch_history.clear()


def post(path, payload=None, timeout=300):
    return requests.post(
        f"{API_URL}{path}",
        json=payload,
        timeout=timeout
    )


def show_metric(label, value):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{html.escape(str(label))}</div>
            <div class="metric-value">{html.escape(str(value))}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def api_error(response, message):
    st.error(message)
    try:
        st.code(response.json().get("detail", response.text))
    except Exception:
        st.code(response.text)


def get_failure_id(failure):
    return failure.get("failure_id") or "F01"


def get_failure_details(failure):
    return failure.get("failure_details") or {}


def get_ai_result(failure):
    return failure.get("ai_analysis") or {}


def get_failure_name(failure):
    details = get_failure_details(failure)
    return details.get("failed_test") or "Unknown test"


def is_noop(failure):
    """True when the AI's correction is identical to the current code."""
    ai = get_ai_result(failure)
    relevant = failure.get("relevant_code") or []

    if not ai or not relevant:
        return False

    def norm(text):
        return " ".join((text or "").split())

    return norm(ai.get("corrected_code")) == norm(relevant[0].get("code"))


def reanalyze():
    """Ask the backend to re-run the AI analysis. Returns True on success."""
    try:
        with st.spinner("Re-running AI analysis..."):
            response = post(f"/reanalyze/{st.session_state.analysis_id}")
    except requests.RequestException as error:
        st.error(f"Re-analysis error: {error}")
        return False

    if response.status_code != 200:
        api_error(response, "Re-analysis failed.")
        return False

    data = response.json()
    st.session_state.current_failures = data["current_failures"]
    st.session_state.analysis = data.get("analysis", st.session_state.analysis)
    st.session_state.patch_preview = None

    return True


# ---------- failure tracker ----------

def tracker_key(iteration, failure_id):
    return f"I{iteration}-{failure_id}"


def add_failures_to_tracker(failures, iteration, status="In Progress"):
    existing = {item["key"] for item in st.session_state.failure_tracker}

    for failure in failures:
        key = tracker_key(iteration, get_failure_id(failure))

        if key not in existing:
            st.session_state.failure_tracker.append({
                "key": key,
                "iteration": iteration,
                "failure_id": get_failure_id(failure),
                "name": get_failure_name(failure),
                "status": status
            })


def set_tracker_status(iteration, failure_id, status):
    key = tracker_key(iteration, failure_id)

    for item in st.session_state.failure_tracker:
        if item["key"] == key:
            item["status"] = status


def mark_iteration_tracker(iteration, status, only_status=None):
    for item in st.session_state.failure_tracker:
        if item["iteration"] == iteration:
            if only_status is None or item["status"] == only_status:
                item["status"] = status


STATUS_ICONS = {
    "Fixed": "✅",
    "In Progress": "🔄",
    "Patch Applied": "🛠️",
    "Rejected": "⛔",
    "Failed": "❌",
    "Pending": "🕒",
}


def show_failure_tracker():
    st.markdown("### Failure Tracker")

    tracker = st.session_state.failure_tracker

    if not tracker:
        st.info("No failures recorded.")
        return

    for item in tracker:
        status = item["status"]
        icon = STATUS_ICONS.get(status, "🕒")

        st.markdown(
            f"""
            <div class="failure-card">
                <div class="failure-title">
                    {icon} Iteration {item["iteration"]} ·
                    {html.escape(item["failure_id"])} ·
                    {html.escape(str(item["name"]))}
                </div>
                <div class="small-muted">
                    Status: {html.escape(status)}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )


# ---------- failure analysis ----------

def show_failure_analysis(failure, index):
    details = get_failure_details(failure)
    ai = get_ai_result(failure)

    failure_id = get_failure_id(failure)

    with st.expander(
        f"{failure_id} · {get_failure_name(failure)}",
        expanded=(index == 0)
    ):
        col1, col2, col3 = st.columns(3)

        with col1:
            show_metric("FAILURE ID", failure_id)

        with col2:
            show_metric(
                "ERROR TYPE",
                details.get("error_type") or "Unknown"
            )

        with col3:
            show_metric("FAILED TEST", get_failure_name(failure))

        left, right = st.columns(2)

        with left:
            st.markdown("**Error message**")
            st.write(details.get("error_message") or "Unavailable")

            st.markdown("**Source file**")
            st.code(details.get("file") or "Unavailable")

        with right:
            st.markdown("**Failed test**")
            st.write(get_failure_name(failure))

            st.markdown("**Line number**")
            st.write(details.get("line") or "Unavailable")

        st.markdown("**Relevant source code**")

        for item in failure.get("relevant_code") or []:
            st.markdown(
                f"**{item.get('file', 'Source file')} — "
                f"{item.get('function', 'Function')}**"
            )
            st.code(item.get("code", ""), language="python")

        with st.expander("Extracted Failed Test"):
            test_code = failure.get("test_code")
            if test_code:
                st.code(test_code, language="python")
            else:
                st.info("Test code unavailable.")

        with st.expander("Similar Failures Retrieved Using RAG"):
            rag_results = failure.get("rag_results") or []
            if rag_results:
                st.json(rag_results)
            else:
                st.info("No similar failures retrieved.")

        st.markdown("**AI Root Cause Analysis**")

        if ai:
            st.markdown("**Root cause**")
            st.write(ai.get("root_cause", "Unavailable"))

            st.markdown("**Explanation**")
            st.write(ai.get("explanation", "Unavailable"))

            st.markdown("**Proposed correction**")
            st.code(ai.get("corrected_code", ""), language="python")

            st.markdown("**Reason for correction**")
            st.write(ai.get("reason", "Unavailable"))

            validation = ai.get("validation") or {}

            if is_noop(failure):
                st.error(
                    "⚠️ The proposed correction is identical to the current "
                    "code, so it will not fix this failure. Use "
                    "'Re-run AI Analysis' in Step 03."
                )
            elif validation.get("valid") is True:
                st.success(validation.get("message", "Validation passed."))
            else:
                st.error(
                    validation.get(
                        "message",
                        "Correction did not pass validation."
                    )
                )
        else:
            st.warning("AI analysis is unavailable.")


# ---------- test results ----------

def show_last_test_result(result):
    if not result:
        return

    test_result = result.get("test_result") or {}
    status = result.get("status", "UNKNOWN")

    if status == "ALL_TESTS_PASSED":
        st.markdown(
            '<div class="banner-pass">🎉 All tests passed. '
            'Repair completed successfully.</div>',
            unsafe_allow_html=True
        )
    elif status == "NEXT_FAILURE_READY":
        st.markdown(
            '<div class="banner-fail">❌ Tests still fail after the applied '
            'patches. The new errors are analysed below.</div>',
            unsafe_allow_html=True
        )
    elif status == "MAX_REPAIR_ATTEMPTS_REACHED":
        st.error("Maximum repair iterations reached.")
    elif status in ("TEST_TIMEOUT", "TEST_EXECUTION_ERROR",
                    "FAILURES_NOT_IDENTIFIED"):
        st.error(result.get("message", status))
    elif status == "SESSION_FINISHED":
        st.info(result.get("message", "Session finished."))

    summary = result.get("test_summary") or {}

    if test_result and summary:
        st.markdown("### Verification Verdict")

        v1, v2, v3 = st.columns(3)

        passed_count = summary.get("passed")

        if not passed_count and status == "ALL_TESTS_PASSED":
            passed_count = "All"

        with v1:
            show_metric("TESTS PASSED", passed_count or 0)
        with v2:
            show_metric("TESTS FAILED", summary.get("failed", 0))
        with v3:
            show_metric("ERRORS", summary.get("errors", 0))

        if summary.get("summary_line"):
            st.caption(f"Test summary: {summary['summary_line']}")

        if summary.get("failed_tests"):
            st.markdown("**Still failing after the applied patches:**")
            for name in summary["failed_tests"]:
                st.markdown(f"- ❌ `{name}`")

    for check in result.get("patch_verification") or []:
        if not check.get("found_in_working_copy"):
            st.warning(
                f"Could not confirm that the patch for {check['failure_id']} "
                f"({check['function']} in {check['file']}) is present in "
                "the working copy. Compare it with the diff above."
            )

    if test_result:
        col1, col2, col3 = st.columns(3)

        with col1:
            show_metric("WORKFLOW STATUS", status)

        with col2:
            show_metric("TEST STATUS", test_result.get("status", "NOT RUN"))

        with col3:
            exit_code = test_result.get("exit_code")
            show_metric(
                "EXIT CODE",
                exit_code if exit_code is not None else "N/A"
            )

    if test_result.get("logs"):
        with st.expander(
            "🐳 Docker Test Logs",
            expanded=(status != "ALL_TESTS_PASSED")
        ):
            st.code(test_result["logs"], language="text")

    if result.get("working_copy"):
        st.markdown("**Patched working copy retained at:**")
        st.code(result["working_copy"])


# ---------- patch cards ----------

BADGES = {
    "PENDING":     ("badge-pending",  "AWAITING DECISION"),
    "APPLIED":     ("badge-applied",  "APPLIED"),
    "REJECTED":    ("badge-rejected", "REJECTED"),
    "UNAVAILABLE": ("badge-unavail",  "UNAVAILABLE"),
}


def decide_patch(patch, approve):
    """Send one approve/reject decision. Returns True when the UI should rerun."""
    try:
        with st.spinner(
            "Applying patch to the working copy..."
            if approve else "Recording rejection..."
        ):
            response = post(
                f"/patch-decision/{st.session_state.analysis_id}/"
                f"{patch['patch_number']}",
                {"approve": approve},
                timeout=120
            )
    except requests.RequestException as error:
        st.error(f"Patch decision error: {error}")
        return False

    if response.status_code != 200:
        api_error(response, "Patch decision failed.")
        return False

    data = response.json()

    patch["status"] = data["status"]
    patch["diff"] = data.get("diff", patch.get("diff"))

    iteration = st.session_state.iteration
    failure_id = patch.get("failure_id")

    set_tracker_status(
        iteration,
        failure_id,
        "Patch Applied" if data["status"] == "APPLIED" else "Rejected"
    )

    st.session_state.repair_history.append({
        "iteration": iteration,
        "failure_id": failure_id,
        "file": patch.get("file"),
        "function": patch.get("function"),
        "status": data["status"],
        "test_status": None
    })

    if data.get("ready_for_tests"):
        st.session_state.run_tests_pending = True

    return True


def show_patch_card(patch, iteration):
    status = patch.get("status", "PENDING")
    css, label = BADGES.get(status, BADGES["PENDING"])
    number = patch.get("patch_number")

    with st.container(border=True):
        st.markdown(
            f'### Patch {number} · {html.escape(str(patch.get("failure_id")))}'
            f'<span class="badge {css}">{label}</span>',
            unsafe_allow_html=True
        )

        col1, col2 = st.columns(2)

        with col1:
            show_metric("TARGET FILE", patch.get("file") or "Unknown")

        with col2:
            show_metric("FUNCTION", patch.get("function") or "Unknown")

        failure = patch.get("failure") or {}

        st.markdown("**Failure details**")

        if isinstance(failure, dict) and failure:
            st.write(
                f"**Test:** {failure.get('failed_test') or 'Unknown'}  \n"
                f"**Error:** {failure.get('error_type') or 'Unknown'} — "
                f"{failure.get('error_message') or 'Unavailable'}"
            )
        else:
            st.write("Unavailable")

        if status == "UNAVAILABLE":
            st.warning(patch.get("reason") or "No patch could be generated.")
            return

        st.markdown(
            "**Applied code difference**"
            if status == "APPLIED" else "**Proposed code difference**"
        )
        st.code(patch.get("diff", ""), language="diff")

        if status == "APPLIED":
            st.success("✓ Approved and applied to the working copy.")

        elif status == "REJECTED":
            st.info("Rejected. This patch was not applied.")

        else:
            left, right = st.columns(2)

            with left:
                approve_clicked = st.button(
                    "✓ Approve & Apply This Patch",
                    key=f"approve_{iteration}_{number}",
                    type="primary",
                    use_container_width=True
                )

            with right:
                reject_clicked = st.button(
                    "✕ Reject This Patch",
                    key=f"reject_{iteration}_{number}",
                    use_container_width=True
                )

            if approve_clicked and decide_patch(patch, True):
                st.rerun()

            if reject_clicked and decide_patch(patch, False):
                st.rerun()


def run_tests():
    """Run Docker tests on the patched working copy. Returns True to rerun."""
    st.session_state.run_tests_pending = False

    try:
        with st.spinner(
            "All patches decided. Running Docker tests on the patched "
            "working copy..."
        ):
            response = post(
                f"/run-tests/{st.session_state.analysis_id}",
                timeout=900
            )
    except requests.Timeout:
        st.error(
            "The test request timed out. The tests may still be running "
            "on the backend. Check the backend before retrying."
        )
        return False
    except requests.RequestException as error:
        st.error(f"Test run error: {error}")
        return False

    if response.status_code != 200:
        api_error(response, "Running tests failed.")
        return False

    result = response.json()
    status = result.get("status")
    iteration = st.session_state.iteration

    st.session_state.last_result = result
    st.session_state.repair_attempts = result.get(
        "repair_attempts",
        st.session_state.repair_attempts + 1
    )

    test_status = (result.get("test_result") or {}).get("status")
    still_failing = (result.get("test_summary") or {}).get("failed", 0)

    if test_status == "FAILED" and still_failing:
        test_status = f"FAILED ({still_failing} test(s) still failing)"
    elif test_status == "PASSED":
        test_status = "PASSED (all tests)"

    for item in st.session_state.repair_history:
        if item["iteration"] == iteration and item["status"] == "APPLIED":
            item["test_status"] = test_status

    st.session_state.patch_preview = None
    fetch_history.clear()

    if status == "NEXT_FAILURE_READY":
        next_failures = result.get("next_failures") or [
            result.get("next_failure")
        ]
        next_failures = [f for f in next_failures if f]

        st.session_state.iteration += 1
        st.session_state.current_failures = next_failures
        st.session_state.analysis = result.get(
            "analysis", st.session_state.analysis
        )

        add_failures_to_tracker(
            next_failures, st.session_state.iteration, "In Progress"
        )

    elif status == "ALL_TESTS_PASSED":
        mark_iteration_tracker(iteration, "Fixed", only_status="Patch Applied")
        st.session_state.completed = True

    else:
        mark_iteration_tracker(iteration, "Failed", only_status="Patch Applied")
        st.session_state.completed = True

    return True


# ==================================================
# SIDEBAR
# ==================================================

STEP_NAMES = ["Upload", "Analyze", "Generate Fix", "Review Patch", "Verify in Docker"]


def get_workflow_state():
    ss = st.session_state
    status = (ss.last_result or {}).get("status")

    patches = (ss.patch_preview or {}).get("patches") or []
    pending = sum(p.get("status") == "PENDING" for p in patches)
    applied_now = sum(p.get("status") == "APPLIED" for p in patches)

    all_done = False
    failed_last = False

    if not ss.analysis_id:
        current, done = 0, 0
    elif ss.completed and status == "ALL_TESTS_PASSED":
        current, done, all_done = 4, 5, True
    elif ss.completed:
        current, done = 4, 4
        failed_last = status != "SESSION_FINISHED"
    elif patches:
        done = 3
        current = 4 if (pending == 0 and applied_now > 0) else 3
    else:
        current, done = 2, 2
        failed_last = status == "NEXT_FAILURE_READY"

    states = ["done" if i < done else "pending" for i in range(5)]

    if not all_done:
        states[current] = "current"

    if failed_last:
        states[4] = "failed"

    return {
        "states": states,
        "step_text": "COMPLETED" if all_done else f"STEP {current + 1} OF 5",
        "percent": 100 if all_done else int((current + 1) / 5 * 100)
    }


def workflow_html(flow):
    items = "".join(
        f'<div class="wf-item {state}"><span class="wf-radio"></span>'
        f'{html.escape(name)}</div>'
        for name, state in zip(STEP_NAMES, flow["states"])
    )

    return (
        f'<div class="side-label">WORKFLOW · {flow["step_text"]}</div>'
        f'<div class="wf-bar"><div class="wf-bar-fill" '
        f'style="width:{flow["percent"]}%"></div></div>{items}'
    )


def last_session_html():
    ss = st.session_state

    if not ss.analysis_id:
        return '<div class="info-box"><span class="muted">No session yet</span></div>'

    last = ss.last_result or {}
    status = last.get("status")
    patches = (ss.patch_preview or {}).get("patches") or []
    pending = sum(p.get("status") == "PENDING" for p in patches)

    if ss.completed and status == "ALL_TESTS_PASSED":
        outcome, tone = "All tests passed", "ok"
    elif status == "NEXT_FAILURE_READY" and not patches:
        outcome, tone = "Tests still failing", "bad"
    elif ss.completed:
        outcome, tone = "Session ended", "neutral"
    elif pending:
        outcome, tone = "Awaiting your approval", "warn"
    else:
        outcome, tone = "Ready to generate patches", "neutral"

    first = (ss.current_failures or [None])[0]
    details = get_failure_details(first) if first else {}
    source = (details.get("file") or "").replace("\\", "/").split("/")[-1]
    error_line = " · ".join(x for x in (details.get("error_type"), source) if x)

    names = " · ".join(
        html.escape(x) for x in (ss.project_name, ss.log_name) if x
    )

    return (
        f'<div class="info-box"><b>{names or "Current analysis"}</b>'
        + (f'<div class="muted">{html.escape(error_line)}</div>' if error_line else "")
        + f'<div class="outcome {tone}">{outcome}</div></div>'
    )


def recent_html(items):
    if not items:
        return '<div class="info-box"><span class="muted">No analyses yet</span></div>'

    colours = {"FIXED": ("green", "Fixed"), "PENDING": ("amber", "Pending"),
               "FAILED": ("red", "Failed"), "ENDED": ("grey", "Ended")}

    rows = []

    for item in items[:3]:
        colour, label = colours.get(item.get("status"), ("grey", "Unknown"))
        name = html.escape(str(item.get("name") or "analysis"))
        rows.append(
            f'<div class="recent-row"><span class="sdot {colour}"></span>'
            f'<span class="rname" title="{name}">{name}</span>'
            f'<span class="rstat">· {label}</span></div>'
        )

    return "".join(rows)


def system_html(info):
    def dot(value):
        if value is True:
            return "green"
        if value is False:
            return "red"
        return "grey"

    return (
        '<div class="sys-row">'
        f'<span class="item"><span class="sdot {dot(info.get("model"))}"></span>Model</span>'
        f'<span class="item"><span class="sdot {dot(info.get("docker"))}"></span>Docker</span>'
        f'<span class="item"><span class="sdot {dot(info.get("api"))}"></span>API</span>'
        '</div>'
    )


with st.sidebar:
    flow = get_workflow_state()

    st.markdown(
        '<div class="brand-row"><div class="brand-logo">🛡️</div>'
        '<div><div class="brand-name">CodeGuard AI</div>'
        '<div class="brand-sub">LOCAL AI CODE REPAIR</div></div></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-section">' + workflow_html(flow) + '</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-section"><div class="side-label">LAST SESSION</div>'
        + last_session_html() + '</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-section"><div class="side-label">RECENT ANALYSES</div>'
        + recent_html(fetch_history()) + '</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="side-section"><div class="side-label">SYSTEM</div>'
        + system_html(fetch_system_status())
        + '<div class="side-note">FastAPI · Ollama · RAG · Docker</div></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="privacy">🔒 Local processing. Your code never leaves '
        'this machine.</div>',
        unsafe_allow_html=True
    )

    if st.button("Reset Current Session", use_container_width=True):
        reset_session()
        st.rerun()


# ==================================================
# HEADER
# ==================================================

st.markdown("""
<div class="hero">
    <span class="hero-badge">AI-POWERED DEVELOPER TOOL</span>
    <div class="hero-title">CodeGuard AI</div>
    <div class="hero-subtitle">
        Privacy-preserving CI/CD failure analysis,
        intelligent code repair and automated verification.
    </div>
</div>
""", unsafe_allow_html=True)


# ==================================================
# STEP 1: UPLOAD AND ANALYZE
# ==================================================

st.markdown('<div class="step-eyebrow">STEP 01</div>', unsafe_allow_html=True)
st.markdown("## Upload Project")
st.caption("Upload your Python project ZIP and its CI/CD failure log.")

col1, col2 = st.columns(2)

with col1:
    with st.container(border=True):
        st.markdown("### Source Project")
        project_zip = st.file_uploader(
            "Upload project ZIP",
            type=["zip"],
            key="project_zip"
        )
        st.caption("Maximum supported upload size: 50 MB")

with col2:
    with st.container(border=True):
        st.markdown("### Failure Log")
        log_file = st.file_uploader(
            "Upload CI/CD log",
            type=["log", "txt"],
            key="log_file"
        )
        st.caption("Upload the failed test execution log.")

st.markdown(
    '<div class="how-row">'
    '<div class="how-card"><div class="how-num">1</div><div>'
    '<div class="how-title">Analyze</div>'
    '<div class="how-sub">We read the log and find the failing test.</div></div></div>'
    '<div class="how-card"><div class="how-num">2</div><div>'
    '<div class="how-title">Generate fix</div>'
    '<div class="how-sub">The local model proposes a patch.</div></div></div>'
    '<div class="how-card"><div class="how-num">3</div><div>'
    '<div class="how-title">Verify</div>'
    '<div class="how-sub">Tests rerun in Docker before you accept it.</div></div></div>'
    '</div>',
    unsafe_allow_html=True
)

analyze_clicked = st.button(
    "Analyze Failure",
    type="primary",
    use_container_width=True
)

if analyze_clicked:
    rerun_after_analyze = False

    if project_zip is None:
        st.error("Please upload a project ZIP.")
    elif log_file is None:
        st.error("Please upload a failure log.")
    else:
        try:
            zip_bytes = project_zip.getvalue()
            log_bytes = log_file.getvalue()

            if not log_bytes.strip():
                st.error("The log file is empty.")

            elif len(zip_bytes) > 50 * 1024 * 1024:
                st.error("ZIP file exceeds the 50 MB limit.")

            else:
                with st.spinner("Analyzing project using local AI..."):
                    response = requests.post(
                        f"{API_URL}/analyze",
                        files={
                            "project_zip": (
                                project_zip.name,
                                zip_bytes,
                                "application/zip"
                            ),
                            "log_file": (
                                log_file.name,
                                log_bytes,
                                "text/plain"
                            )
                        },
                        timeout=300
                    )

                if response.status_code != 200:
                    api_error(response, "Project analysis failed.")

                else:
                    data = response.json()

                    reset_session()

                    st.session_state.analysis_id = data["analysis_id"]
                    st.session_state.project_name = project_zip.name
                    st.session_state.log_name = log_file.name
                    st.session_state.analysis = data.get("analysis") or {}

                    failures = (
                        data.get("current_failures")
                        or st.session_state.analysis.get("failures")
                        or [data.get("current_failure")]
                    )

                    failures = [f for f in failures if f]

                    st.session_state.current_failures = failures
                    st.session_state.initial_failures = failures

                    add_failures_to_tracker(failures, 1, "In Progress")

                    st.success(
                        f"Analysis complete. {len(failures)} failure(s) detected."
                    )
                    rerun_after_analyze = True

        except requests.RequestException as error:
            st.error(f"Backend connection error: {error}")

        except Exception as error:
            st.error(f"Unexpected error: {error}")

    if rerun_after_analyze:
        st.rerun()


# ==================================================
# ACTIVE ANALYSIS
# ==================================================

if st.session_state.analysis_id and st.session_state.current_failures:

    st.divider()

    iteration = st.session_state.iteration
    last = st.session_state.last_result

    # --------------------------------------------------
    # LATEST TEST RUN (shown first so new errors are obvious)
    # --------------------------------------------------

    if last:
        st.markdown("## 🧪 Latest Test Run")
        show_last_test_result(last)
        st.divider()

    # --------------------------------------------------
    # STEP 2: FAILURE ANALYSIS
    # --------------------------------------------------

    st.markdown("## STEP 02 · Failure Analysis")
    st.markdown(f"### Iteration {iteration}")
    st.markdown(
        f"**{len(st.session_state.current_failures)} failure(s) "
        "in this iteration**"
    )

    show_failure_tracker()

    st.divider()

    for index, failure in enumerate(st.session_state.current_failures):
        show_failure_analysis(failure, index)

    st.divider()

    # --------------------------------------------------
    # STEP 3: GENERATE PATCHES
    # --------------------------------------------------

    st.markdown("## STEP 03 · Generate Patches")

    if st.session_state.completed:
        if last and last.get("status") == "ALL_TESTS_PASSED":
            st.success("Repair workflow completed. All tests pass.")
        else:
            st.info("This repair session has ended.")

    elif st.session_state.repair_attempts >= MAX_REPAIR_ATTEMPTS:
        st.error("Maximum repair iterations reached.")

    elif st.session_state.patch_preview is None:

        all_valid = any(
            (get_ai_result(f).get("validation") or {}).get("valid") is True
            and not is_noop(f)
            for f in st.session_state.current_failures
        )

        if all_valid:
            button_label = (
                "🔎 Analyze New Failures & Generate Patches →"
                if iteration > 1
                else "Generate Patches →"
            )

            if st.button(
                button_label,
                type="primary",
                use_container_width=True
            ):
                preview_ok = False

                try:
                    with st.spinner(
                        "Generating one patch per detected failure..."
                    ):
                        response = post(
                            f"/patch-preview/{st.session_state.analysis_id}"
                        )

                    if response.status_code != 200:
                        api_error(response, "Patch generation failed.")
                    else:
                        st.session_state.patch_preview = response.json()
                        preview_ok = True

                except requests.RequestException as error:
                    st.error(f"Patch preview error: {error}")

                if preview_ok:
                    st.rerun()

        else:
            st.warning(
                "None of the failures has a usable correction: the AI "
                "proposal is missing, failed validation, or is identical to "
                "the current code."
            )

            if st.button(
                "🔄 Re-run AI Analysis",
                key="reanalyze_step3",
                type="primary",
                use_container_width=True
            ) and reanalyze():
                st.rerun()

    # --------------------------------------------------
    # STEP 4: REVIEW EACH PATCH
    # --------------------------------------------------

    if st.session_state.patch_preview:

        batch = st.session_state.patch_preview
        patches = batch.get("patches") or []

        counts = {
            s: sum(p.get("status") == s for p in patches)
            for s in ("PENDING", "APPLIED", "REJECTED", "UNAVAILABLE")
        }

        st.divider()
        st.markdown("## STEP 04 · Review Each Patch")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            show_metric("ITERATION", batch.get("iteration", iteration))
        with col2:
            show_metric("AWAITING DECISION", counts["PENDING"])
        with col3:
            show_metric("APPLIED", counts["APPLIED"])
        with col4:
            show_metric("REJECTED", counts["REJECTED"])

        st.info(
            "Each patch needs your own approval. An approved patch is applied "
            "to the working copy immediately. Once every patch has a "
            "decision, Docker tests run automatically."
        )

        for patch in patches:
            show_patch_card(patch, iteration)

        # ---- auto-run tests once all patches are decided ----------
        if (
            counts["PENDING"] == 0
            and counts["APPLIED"] > 0
            and st.session_state.run_tests_pending
        ):
            if run_tests():
                st.rerun()

        # ---- nothing was applied: nothing to test -----------------
        elif counts["PENDING"] == 0 and counts["APPLIED"] == 0:
            st.warning(
                "No patch was applied, so there is nothing to test. "
                "Re-run the AI analysis for new proposals, or end the "
                "session and keep the working copy as it is."
            )

            if st.button(
                "🔄 Re-run AI Analysis",
                key="reanalyze_step4",
                type="primary",
                use_container_width=True
            ) and reanalyze():
                st.rerun()

            if st.button(
                "End Session & Keep Working Copy",
                use_container_width=True
            ):
                finished = False

                try:
                    response = post(
                        f"/finish/{st.session_state.analysis_id}",
                        timeout=60
                    )

                    if response.status_code != 200:
                        api_error(response, "Could not end the session.")
                    else:
                        st.session_state.last_result = response.json()
                        st.session_state.patch_preview = None
                        st.session_state.completed = True
                        finished = True

                except requests.RequestException as error:
                    st.error(f"Finish error: {error}")

                if finished:
                    st.rerun()

        # ---- test run was interrupted: let the user retry ---------
        elif (
            counts["PENDING"] == 0
            and counts["APPLIED"] > 0
            and not st.session_state.run_tests_pending
        ):
            st.warning("All patches are decided but tests have not completed.")

            if st.button(
                "▶ Run Docker Tests Again",
                type="primary",
                use_container_width=True
            ):
                st.session_state.run_tests_pending = True
                st.rerun()

    # --------------------------------------------------
    # REPAIR HISTORY
    # --------------------------------------------------

    if st.session_state.repair_history:

        st.divider()
        st.markdown("### Repair History")

        for item in st.session_state.repair_history:
            icon = "🛠️" if item.get("status") == "APPLIED" else "⛔"

            st.markdown(
                f"{icon} **Iteration {item.get('iteration')}** · "
                f"**{item.get('failure_id')}** · "
                f"`{item.get('file')}` · `{item.get('function')}`  \n"
                f"Status: {item.get('status')} | "
                f"Docker: {item.get('test_status') or 'Not run yet'}"
            )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown("""
<div style="text-align:center;padding:15px;color:#4A6478;font-size:13px;">
    <strong style="color:#0F2A3D;font-size:15px;">CodeGuard AI</strong><br>
    Privacy-Preserving AI Code Repair<br>
    Local LLM · RAG · AST · FastAPI · Docker
</div>
""", unsafe_allow_html=True)