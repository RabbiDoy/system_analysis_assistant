import streamlit as st
import streamlit.components.v1 as components
from typing import List, Dict, Any, Optional

from core import (
    get_history_list,
    get_status,
    auto_advise,
    user_advise,
    create_conversation,
    switch_conversation,
    delete_conversation,
)
from core.utils import load_config
from core.advisor import mock_auto_advise, mock_user_advise
def use_mock_mode() -> bool:
    # 检查API Key是否有效，否则用mock
    try:
        config = load_config("./config/settings.json")
        api_key = config.get("llm", {}).get("api_key", "")
        if not api_key or api_key == "your-api-key-here":
            return True
    except Exception:
        return True
    return False


def refresh_history() -> List[Dict[str, str]]:
    try:
        return get_history_list()
    except Exception as e:
        st.error(f"无法获取历史列表: {e}")
        return []


def refresh_status() -> Dict[str, Any]:
    try:
        return get_status()
    except Exception as e:
        st.error(f"无法获取系统状态: {e}")
        return {}


def display_status(status: Dict[str, Any]):
    
    if not status:
        st.info("📭 没有可用的状态信息")
        return

    # Display metrics with custom styling
    cpu = status.get('cpu', 0)
    memory = status.get('memory', 0)
    disk = status.get('disk', 0)
    network_recv = status.get('network_recv', 0)
    network_sent = status.get('network_sent', 0)
    
    # Color coding based on usage levels
    def get_color(value):
        if value >= 80:
            return ("#ef4444", "#3a1f1f")  # red
        elif value >= 60:
            return ("#f59e0b", "#3a2f1f")  # orange
        else:
            return ("#10a37f", "#1f3a2f")  # green
    
    # Network cards use a consistent blue theme
    def get_network_color():
        return ("#3b82f6", "#1f2937")  # blue theme for network stats
    
    cpu_color, cpu_bg = get_color(cpu)
    mem_color, mem_bg = get_color(memory)
    disk_color, disk_bg = get_color(disk)
    net_color, net_bg = get_network_color()

    # Helper to coerce and clamp percentages to [0,100]
    def bar_width(v):
        try:
            v_num = float(v)
        except Exception:
            v_num = 0.0
        # clamp to valid percent range
        v_num = max(0.0, min(100.0, v_num))
        return v_num

    mem_bar = bar_width(memory)
    disk_bar = bar_width(disk)
    
    # Format numbers for display
    def fmt(v):
        try:
            v_num = float(v)
        except Exception:
            return "0"
        # show as integer when close to integer, otherwise one decimal
        if abs(v_num - round(v_num)) < 0.05:
            return f"{int(round(v_num))}"
        return f"{v_num:.1f}"

    # Format bytes for network display
    def fmt_bytes(bytes_value):
        try:
            bytes_num = float(bytes_value)
        except Exception:
            return "0 B"
        
        if bytes_num >= 1024**3:  # GB
            return f"{bytes_num / (1024**3):.1f} GB"
        elif bytes_num >= 1024**2:  # MB
            return f"{bytes_num / (1024**2):.1f} MB"
        elif bytes_num >= 1024:  # KB
            return f"{bytes_num / 1024:.1f} KB"
        else:
            return f"{int(bytes_num)} B"

    cpu_display = fmt(cpu)
    mem_display = fmt(memory)
    disk_display = fmt(disk)
    net_recv_display = fmt_bytes(network_recv)
    net_sent_display = fmt_bytes(network_sent)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            html, body {{
                margin: 0;
                padding: 0;
                width: 100%;
                height: 100%;
                overflow-x: hidden;
                background: transparent;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            }}
            .status-container {{
                display: flex;
                flex-direction: column;
                gap: 12px;
                width: 100%;
                padding: 0;
                margin: 0;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            }}
            .status-card {{
                width: 100%;
                padding: 16px;
                border-radius: 12px;
                box-sizing: border-box;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            }}
        </style>
    </head>
    <body>
    <div class='status-container'>
        <div class='status-card' style='background: {cpu_bg}; border: 1px solid {cpu_color}40;'>
            <div style='color: #ffffff; font-size: 15px; font-weight: 400; margin-bottom: 8px; text-align: left;'>CPU 使用率</div>
            <div style='display:flex; align-items:center; justify-content:flex-start; gap:12px; margin-bottom:10px;'>
                <div style="font-size: 22px; font-weight: 400; color: {cpu_color};">{cpu_display}%</div>
            </div>
            <div style='background: rgba(255, 255, 255, 0.06); height: 10px; border-radius: 6px; overflow: hidden;'>
                <div style='background: linear-gradient(90deg, {cpu_color} 0%, {cpu_color}cc 100%); height: 100%; width: {cpu}%; transition: width 0.35s ease; border-radius:6px; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.02);'></div>
            </div>
        </div>

        <div class='status-card' style='background: {mem_bg}; border: 1px solid {mem_color}40;'>
            <div style='color: #ffffff; font-size: 15px; font-weight: 400; margin-bottom: 8px; text-align: left;'>内存使用率</div>
            <div style='display:flex; align-items:center; justify-content:flex-start; gap:12px; margin-bottom:10px;'>
                <div style="font-size: 22px; font-weight: 400; color: {mem_color};">{mem_display}%</div>
            </div>
            <div style='display:flex; align-items:center; gap:10px;'>
                <div style='flex:1; background: rgba(255, 255, 255, 0.06); height: 10px; border-radius: 6px; overflow: hidden;'>
                    <div style='background: linear-gradient(90deg, {mem_color} 0%, {mem_color}cc 100%); height: 100%; width: {mem_bar}%; min-width: 20px; border-radius:6px; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.02); transition: width 0.35s ease;'></div>
                </div>
            </div>
        </div>

        <div class='status-card' style='background: {disk_bg}; border: 1px solid {disk_color}40;'>
            <div style='color: #ffffff; font-size: 15px; font-weight: 400; margin-bottom: 8px; text-align: left;'>磁盘使用率</div>
            <div style='display:flex; align-items:center; justify-content:flex-start; gap:12px; margin-bottom:10px;'>
                <div style="font-size: 22px; font-weight: 400; color: {disk_color};">{disk_display}%</div>
            </div>
            <div style='display:flex; align-items:center; gap:10px;'>
                <div style='flex:1; background: rgba(255, 255, 255, 0.06); height: 10px; border-radius: 6px; overflow: hidden;'>
                    <div style='background: linear-gradient(90deg, {disk_color} 0%, {disk_color}cc 100%); height: 100%; width: {disk_bar}%; min-width: 20px; border-radius:6px; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.02); transition: width 0.35s ease;'></div>
                </div>
            </div>
        </div>

        <div class='status-card' style='background: {net_bg}; border: 1px solid {net_color}40;'>
            <div style='color: #ffffff; font-size: 15px; font-weight: 400; margin-bottom: 8px; text-align: left;'>网络接收</div>
            <div style='display:flex; align-items:center; justify-content:flex-start; gap:12px;'>
                <div style="font-size: 22px; font-weight: 400; color: {net_color};">{net_recv_display}</div>
            </div>
        </div>

        <div class='status-card' style='background: {net_bg}; border: 1px solid {net_color}40;'>
            <div style='color: #ffffff; font-size: 15px; font-weight: 400; margin-bottom: 8px; text-align: left;'>网络发送</div>
            <div style='display:flex; align-items:center; justify-content:flex-start; gap:12px;'>
                <div style="font-size: 22px; font-weight: 400; color: {net_color};">{net_sent_display}</div>
            </div>
        </div>
    </div>
    </body>
    </html>
    """

    # Render via components.html to avoid Streamlit escaping complex HTML/CSS
    try:
        # Set height to 600px to ensure all cards are fully visible with adequate spacing
        components.html(html, height=600)
    except Exception:
        # Fallback: use st.markdown if components fails for any reason
        st.markdown(html, unsafe_allow_html=True)



    # Details section
    if details := status.get("details"):
        with st.expander("🔍 查看详细信息"):
            # Convert JSON to HTML table with custom styling
            def flatten_dict(d, parent_key='', sep=' > '):
                """Flatten nested dictionary into rows for table display"""
                items = []
                for k, v in d.items():
                    new_key = f"{parent_key}{sep}{k}" if parent_key else k
                    if isinstance(v, dict):
                        items.extend(flatten_dict(v, new_key, sep=sep).items())
                    elif isinstance(v, list):
                        items.append((new_key, ', '.join(str(i) for i in v)))
                    else:
                        items.append((new_key, v))
                return dict(items)
            
            # Flatten the details
            flattened = flatten_dict(details)
            
            # Create table rows
            rows_html = ""
            for key, value in flattened.items():
                rows_html += f"""
                    <tr>
                        <td>{key}</td>
                        <td>{value}</td>
                    </tr>
                """
            
            # Create complete HTML with inline styles
            table_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <style>
                    body {{
                        margin: 0;
                        padding: 0;
                        background: #000000;
                        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                    }}
                    .detail-table {{
                        width: 100%;
                        border-collapse: collapse;
                        background: #000000;
                        color: #ffffff;
                        font-size: 14px;
                        margin: 0;
                        table-layout: fixed;
                    }}
                    .detail-table thead {{
                        background: #1a1a1a;
                    }}
                    .detail-table th {{
                        padding: 12px;
                        text-align: left;
                        font-weight: 600;
                        border-bottom: 2px solid #333333;
                        color: #ffffff;
                    }}
                    .detail-table td {{
                        padding: 10px 12px;
                        border-bottom: 1px solid #222222;
                        color: #ffffff;
                        vertical-align: top;
                    }}
                    .detail-table tbody tr:hover {{
                        background: #1a1a1a;
                    }}
                    .detail-table td:first-child {{
                        font-weight: 500;
                        color: #b0b0b0;
                        width: 50%;
                        word-wrap: break-word;
                    }}
                    .detail-table td:last-child {{
                        color: #ffffff;
                        width: 50%;
                        white-space: nowrap;
                        overflow: hidden;
                        text-overflow: ellipsis;
                    }}
                </style>
            </head>
            <body>
                <table class="detail-table">
                    <thead>
                        <tr>
                            <th>字段</th>
                            <th>值</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </body>
            </html>
            """
            
            # Use components.html to render the table
            components.html(table_html, height=min(400, len(flattened) * 45 + 60), scrolling=True)


def render_messages(messages: Optional[List[Dict[str, str]]]):
    if not messages:
        st.markdown("""
        <div style='text-align: center; padding: 100px 40px; color: #666666;'>
            <div style='font-size: 64px; margin-bottom: 20px;'>💬</div>
            <div style='font-size: 18px; font-weight: 600; margin-bottom: 8px; color: #ffffff;'>开始新对话</div>
            <div style='font-size: 14px;'>在下方输入关于系统的消息开始与助手交流</div>
        </div>
        """, unsafe_allow_html=True)
        return

    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        timestamp = msg.get("timestamp", "")
        
        # Use native Streamlit chat message component
        with st.chat_message(role, avatar="🤖" if role == "assistant" else "👤"):
            st.markdown(f"<div style='font-size: 12px; color: #666666; margin-bottom: 8px;'>🕐 {timestamp}</div>", unsafe_allow_html=True)
            st.markdown(content)



def main():
    st.set_page_config(
        page_title="System Analysis AI Assistant",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Add comprehensive page styling - ChatGPT Dark Mode inspired
    st.markdown("""
    <style>
    /* === 顶部菜单栏背景固定为黑色 === */
    header, [data-testid="stHeader"], .stHeader {
        background: #000 !important;
        background-color: #000 !important;
        box-shadow: none !important;
    }
    
    /* === Hide specific Streamlit UI elements, but keep header for sidebar toggle === */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Keep header visible for sidebar toggle button */
    header {
        visibility: visible !important;
    }
    
    /* Hide only the Streamlit logo, not the toggle button */
    [data-testid="stAppViewContainer"] header {
        display: block !important;
    }
    
    /* Hide the small sidebar collapsed control to avoid an empty floating box over main content.
       Include multiple likely selectors to cover different Streamlit versions / DOM shapes. */
    [data-testid="stSidebarCollapsedControl"],
    [data-testid$="CollapsedControl"],
    [data-testid*="SidebarCollapsed"],
    [data-testid="stSidebarCollapsedButton"],
    [data-testid="stSidebarToggleButton"],
    button[aria-label="Toggle sidebar"],
    button[aria-label="Toggle navigation"],
    [role="button"][data-testid*="collapsed"],
    .css-1o6z7z {
        display: none !important;
        visibility: hidden !important;
        pointer-events: none !important;
    }
    
    /* === Global font and base styling === */
    * {
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    }
    
    /* === Main app background - Dark === */
    .stApp {
        background: linear-gradient(180deg, #0d0d0d 0%, #1a1a1a 100%);
    }
    
    .main {
        background: linear-gradient(180deg, #0d0d0d 0%, #1a1a1a 100%);
    }
    
    /* === Remove default padding === */
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 100%;
    }
    
    /* === Sidebar styling - Dark === */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #111111 0%, #1a1a1a 100%);
        box-shadow: 2px 0 12px rgba(0, 0, 0, 0.5);
        width: 320px !important;
        min-width: 320px !important;
        max-width: 320px !important;
        flex: none !important;
    }
    
    /* Add comprehensive right margin to all sidebar content */
    [data-testid="stSidebar"] > div {
        padding-right: 20px !important;
        box-sizing: border-box !important;
    }
    
    /* Ensure all sidebar elements have right spacing */
    [data-testid="stSidebar"] * {
        margin-right: 0 !important;
        box-sizing: border-box !important;
    }
    
    /* Specific right spacing for sidebar content container */
    [data-testid="stSidebarUserContent"] {
        padding-right: 16px !important;
        margin-right: 0 !important;
    }
    
    /* Disable sidebar resizer */
    [data-testid="stSidebar"] > div:first-child {
        width: 320px !important;
        min-width: 320px !important;
        max-width: 320px !important;
    }
    
    /* Hide the sidebar resize handle and disable all resize functionality */
    [data-testid="stSidebar"] .css-1d391kg,
    [data-testid="stSidebar"] .css-1lcbmhc,
    [data-testid="stSidebar"] .css-17eq0hr,
    section[data-testid="stSidebar"] .css-1d391kg,
    section[data-testid="stSidebar"] .css-1lcbmhc,
    section[data-testid="stSidebar"] .css-17eq0hr,
    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] + div,
    [data-testid="stSidebar"] .st-emotion-cache-1d391kg,
    [data-testid="stSidebar"] .st-emotion-cache-1lcbmhc,
    [data-testid="stSidebar"] .st-emotion-cache-17eq0hr,
    /* Target any potential resize handles */
    [data-testid="stSidebar"] *[style*="cursor: col-resize"],
    [data-testid="stSidebar"] *[style*="cursor:col-resize"],
    section[data-testid="stSidebar"] *[style*="cursor: col-resize"],
    section[data-testid="stSidebar"] *[style*="cursor:col-resize"] {
        display: none !important;
        pointer-events: none !important;
        width: 0 !important;
        cursor: default !important;
    }
    
    /* Force default cursor on entire sidebar to override any resize cursors */
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] *,
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] * {
        cursor: default !important;
        resize: none !important;
    }
    
    /* Specifically target the sidebar container and prevent any resize styling */
    .main .block-container {
        resize: none !important;
    }
    
    section[data-testid="stSidebar"] {
        resize: none !important;
        cursor: default !important;
    }
    
    [data-testid="stSidebarNav"] {
        /* Keep this visible so users can toggle sidebar */
        display: block !important;
    }
    
    /* === Info/Warning/Error box styling === */
    .stAlert {
        border-radius: 12px !important;
        border: none !important;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
    }
    
    .stAlert > div:first-child {
        padding: 1rem !important;
    }
    
    /* === Tab styling === */
    .stTabs {
        border-bottom: 1px solid #333333;
    }
    
    /* === Expander styling === */
    .streamlit-expanderHeader {
        border-radius: 10px;
        padding: 12px !important;
        background: #222222 !important;
        border: 1px solid #333333 !important;
        transition: all 0.2s ease;
        color: #e0e0e0 !important;
    }
    
    .streamlit-expanderHeader:hover {
        background: #434242 !important;
        border-color: #434242 !important;
    }
    
    /* Keep expander header color same when expanded - no color change */
    .streamlit-expanderHeader[aria-expanded="true"] {
        background: #222222 !important;
        border-color: #333333 !important;
    }
    
    /* Also prevent hover effect when expanded */
    .streamlit-expanderHeader[aria-expanded="true"]:hover {
        background: #222222 !important;
        border-color: #333333 !important;
    }
    
    /* Target details element which Streamlit uses for expander */
    details[open] summary.streamlit-expanderHeader {
        background: #222222 !important;
        border-color: #333333 !important;
    }
    
    details[open] > summary {
        background: #222222 !important;
        border-color: #333333 !important;
    }
    
    /* Override any Streamlit default styles */
    div[data-testid="stExpander"] details[open] > summary {
        background: #222222 !important;
        border-color: #333333 !important;
    }
    
    div[data-testid="stExpander"] summary {
        background: #222222 !important;
        border-color: #333333 !important;
    }
    
    /* Expander content area - dark background */
    .streamlit-expanderContent {
        background: #1a1a1a !important;
        border: 1px solid #333333 !important;
        border-top: none !important;
        border-radius: 0 0 10px 10px !important;
        padding: 16px !important;
    }
    
    /* DataFrame/Table styling - black background, white text */
    [data-testid="stDataFrame"] {
        background: #000000 !important;
    }
    
    [data-testid="stDataFrame"] table {
        background: #000000 !important;
        color: #ffffff !important;
    }
    
    [data-testid="stDataFrame"] thead {
        background: #1a1a1a !important;
    }
    
    [data-testid="stDataFrame"] thead th {
        background: #1a1a1a !important;
        color: #ffffff !important;
        border-bottom: 1px solid #333333 !important;
    }
    
    [data-testid="stDataFrame"] tbody td {
        background: #000000 !important;
        color: #ffffff !important;
        border-bottom: 1px solid #222222 !important;
    }
    
    [data-testid="stDataFrame"] tbody tr:hover td {
        background: #1a1a1a !important;
    }
    
    /* === Text color fixes === */
    p, span, div {
        color: #e0e0e0 !important;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
    }
    
    /* === Input fields === */
    input, textarea, select {
        background: #222222 !important;
        color: #e0e0e0 !important;
        border: 1px solid #333333 !important;
    }
    
    input:focus, textarea:focus, select:focus {
        background: #2a2a2a !important;
        /* keep standard inputs subtle but visible when focused */
        border-color: rgba(255,255,255,0.08) !important;
        box-shadow: 0 6px 18px rgba(255,255,255,0.02) !important;
        outline: none !important;
    }
    /* Target the Streamlit chat_input textarea specifically by its placeholder to avoid clashes
       and ensure it reserves space for the send button */
    textarea[placeholder^="输入消息"] {
        width: calc(100% - 80px) !important;
        box-sizing: border-box !important;
        background: transparent !important;
        border: none !important;
        outline: none !important;
        padding: 10px 14px !important;
        /* Reduce the inner textarea height for a sleeker look */
        min-height: 48px !important;
        line-height: 1.4 !important;
        display: inline-block !important;
        vertical-align: middle !important;
    }
    @media (max-width: 640px) {
        textarea[placeholder^="💭 输入消息"] { width: calc(100% - 64px) !important; }
    }
    </style>
    """, unsafe_allow_html=True)

    mock_mode = use_mock_mode()
    if mock_mode:
        st.markdown("""
        <div style='background: linear-gradient(135deg, #7c2d12 0%, #92400e 100%); 
                    padding: 14px 16px; 
                    border-radius: 12px; 
                    margin-bottom: 24px;
                    margin-top: 0;
                    border-left: 4px solid #f59e0b; 
                    box-shadow: 0 4px 12px rgba(245, 158, 11, 0.2);
                    display: flex;
                    align-items: center;
                    gap: 12px;'>
            <span style='font-size: 20px;'>⚠️</span>
            <div>
                <div style='color: #fcd34d; font-weight: 600; font-size: 14px;'>测试模式</div>
                <div style='color: #fed7aa; font-size: 13px; margin-top: 2px;'>
                    未检测到有效的 OpenAI API Key，所有建议和回复均为模拟数据
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Initialize session state
    if "history" not in st.session_state:
        st.session_state.history = refresh_history()
    if "status" not in st.session_state:
        st.session_state.status = refresh_status()
    if "current_conv" not in st.session_state:
        st.session_state.current_conv = st.session_state.history[0]["id"] if st.session_state.history else None
    if "messages" not in st.session_state:
        st.session_state.messages = None

    if "sidebar_open" not in st.session_state:
        st.session_state.sidebar_open = True  # Track sidebar state

    # Sidebar: history list and controls (调整：提升常态可读性)
    with st.sidebar:
        st.markdown("""
        <style>
        /* Sidebar base adjustments */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg,#0b0f12 0%,#0f1416 100%);
            padding: 12px 0px 18px 14px;
        }
        /* Header */
        .sidebar-header { padding:18px 0 12px 0; margin-bottom:14px; border-bottom:1px solid rgba(255,255,255,0.03); }
        .sidebar-title { font-size:20px; font-weight:700; color:#f1f7f8; margin:0 0 4px 0; }
        .sidebar-subtitle { font-size:12px; color:#9aa4ad; margin:0; }

        /* Action buttons container - single column layout */
        .action-buttons-container { margin-bottom:20px; }
        .action-buttons-container .stButton {
            margin-bottom:12px !important;
        }
        .action-buttons-container .stButton>button {
            width:100% !important; 
            padding:14px 16px !important; 
            border-radius:12px !important;
            border:2px solid #ffffff !important; 
            background:transparent !important;
            color:#ffffff !important; 
            font-weight:700 !important; 
            font-size:16px !important; 
            min-height:56px !important;
            display:flex !important; 
            align-items:center !important; 
            justify-content:center !important; 
            text-align:center !important;
            transition:all 0.2s ease !important;
            box-shadow:0 2px 8px rgba(0,0,0,0.1) !important;
        }
        .action-buttons-container .stButton>button:hover {
            background:#434242 !important;
            color:#ffffff !important;
            border-color:#434242 !important;
            transform:translateY(-2px) !important;
            box-shadow:0 4px 16px rgba(67, 66, 66, 0.3) !important;
        }

        /* Conversation list header */
        .conv-list-header { display:flex; align-items:center; justify-content:space-between; padding:8px 0 6px 0; margin-bottom:8px; }
        .conv-list-label { font-size:16px; font-weight:600; color:#9aa4ad; }

        /* Selected conversation - unified style with buttons */
    .conv-selected { 
        background:linear-gradient(90deg,#213547 0%,#16485a 100%); 
        border-radius:10px; 
        padding:12px 14px; 
        margin-bottom:8px; 
        box-shadow:0 6px 18px rgba(10,30,40,0.12);
        min-height:44px;
        display:flex;
        align-items:center;
        transition:all 0.12s ease;
    }
    .conv-selected:hover { 
        transform:translateX(2px); 
        box-shadow:0 8px 22px rgba(10,30,40,0.16); 
    }
    .conv-title { 
        font-weight:600 !important; 
        font-size:15px !important; 
        color:#ffffff; 
        margin:0; 
        white-space:nowrap !important; 
        overflow:hidden !important; 
        text-overflow:ellipsis !important; 
        width:100% !important;
        display:block !important;
        line-height:1.35 !important;
    }
    .conv-ts { color:rgba(255,255,255,0.78); font-size:13px; margin:0; }

        /* Unified conversation item styles */
        .conv-item {
            width:100%;
            padding:12px 14px;
            border-radius:10px;
            margin-bottom:8px;
            min-height:44px;
            max-height:44px;
            display:flex;
            align-items:center;
            transition:all 0.12s ease;
            font-size:15px;
            line-height:1.35;
            font-weight:600;
            white-space:nowrap;
            overflow:hidden;
            text-overflow:ellipsis;
        }
        
        .selected-conv {
            background:linear-gradient(90deg,#213547 0%,#16485a 100%);
            color:#ffffff;
            box-shadow:0 6px 18px rgba(10,30,40,0.12);
        }
        
        .selected-conv:hover {
            transform:translateX(2px);
            box-shadow:0 8px 22px rgba(10,30,40,0.16);
        }
        
        .conv-icon {
            margin-right:8px;
            flex-shrink:0;
        }
        
        .conv-text {
            flex:1;
            overflow:hidden;
            text-overflow:ellipsis;
            white-space:nowrap;
        }

        /* Regular conversation items - unified with selected style */
        .stButton>button {
            width:100% !important; text-align:left !important; white-space:nowrap !important;
            padding:12px 14px !important; border-radius:10px !important; border:1px solid #0b1113 !important;
            /* Use a solid, non-transparent background for better contrast */
            background-color: #0f1416 !important; color:#f3fbfc !important; transition:all 0.12s ease !important;
            font-size:15px !important; line-height:1.35 !important; font-weight:600 !important;
            display:flex !important; align-items:center !important; justify-content:flex-start !important;
            overflow:hidden !important; text-overflow:ellipsis !important;
            min-height:44px !important; max-height:44px !important;
        }
        .stButton>button:hover {
            background-color:#434242 !important;
            transform:translateX(2px) !important;
            box-shadow:0 6px 14px rgba(67, 66, 66, 0.5) !important;
            color:#ffffff !important;
        }
        .stButton>button:active { transform:translateX(1px) !important; background-color:#2a2d30 !important; }
    .stButton>button p, .stButton>button div { color:#f3fbfc !important; text-align:left !important; }
    /* Keep same font size for selected and unselected; selected uses .conv-title to appear bold */
    .stButton>button div { font-size:15px !important; font-weight:400 !important; }

        /* Dividers & caption */
        hr { margin:12px 0 !important; border:none !important; border-top:1px solid rgba(255,255,255,0.03) !important; opacity:0.6; }
        .stCaption { color:#9aa4ad !important; font-size:12px !important; }

        /* Delete button: 常态为可见图标，悬停高亮为琥珀色 */
        .stButton button[kind="secondary"] {
            padding:6px 8px !important; font-size:14px !important; background-color:transparent !important;
            color:#9aa4ad !important; border:none !important; opacity:1 !important; transition:all 0.12s ease !important; min-width:32px !important; min-height:32px !important;
        }
        .stButton button[kind="secondary"]:hover {
            background-color:#434242 !important; color:#ffffff !important; opacity:1 !important; transform:scale(1.06); box-shadow:0 6px 18px rgba(67, 66, 66, 0.3) !important;
        }
        .stColumns:hover button[kind="secondary"] { opacity:0.85; }
        
        /* Delete button column - remove right padding and margin */
        [data-testid="stSidebar"] .stColumns > div:last-child {
            padding-right: 0 !important;
            margin-right: 0 !important;
        }
        
        /* Ensure delete button itself has no right margin */
        [data-testid="stSidebar"] .stColumns > div:last-child .stButton {
            margin-right: 0 !important;
        }
        
        [data-testid="stSidebar"] .stColumns > div:last-child button {
            margin-right: 0 !important;
        }

        /* Bottom action buttons */
        .action-buttons { margin-top:18px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.03); }
        .action-buttons .stButton:first-child button { background:linear-gradient(135deg,#0ea5a4 0%,#0b8b86 100%) !important; color:#021010 !important; box-shadow:0 6px 18px rgba(11,139,134,0.08) !important; }
        .action-buttons .stButton:last-child button { background:#121416 !important; color:#cbd5df !important; border:1px solid rgba(255,255,255,0.02) !important; }
        </style>
        """, unsafe_allow_html=True)
        
        
        # Custom header with icon
        st.markdown("""
        <div class="sidebar-header">
            <div class="sidebar-title">System Analysis Assistant</div>
        </div>
        """, unsafe_allow_html=True)

        # Action buttons in single column layout
        st.markdown('<div class="action-buttons-container">', unsafe_allow_html=True)
        
        # New chat button
        if st.button("✨ 新的聊天", use_container_width=True, key="new_chat"):
            conv_id = create_conversation()
            st.session_state.history = refresh_history()
            st.session_state.current_conv = conv_id
            st.session_state.messages = []
            st.rerun()
        
        # Get advice button
        if st.button("💡 获取建议", use_container_width=True, key="get_advice"):
            status = st.session_state.status or refresh_status()
            with st.spinner("🤖 正在分析系统状态生成建议"):
                if mock_mode:
                    conv_id, advice = mock_auto_advise(status)
                else:
                    conv_id, advice = auto_advise(status)
                st.session_state.history = refresh_history()
                st.session_state.current_conv = conv_id
                st.session_state.messages = switch_conversation(conv_id)
            st.rerun()
        
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown("---")

        history = st.session_state.history or []
        
        # Conversation list header
        if history:
            st.markdown('<div class="conv-list-header"><span class="conv-list-label"> 聊天 (' + str(len(history)) + ')</span></div>', unsafe_allow_html=True)
        
        # Display conversations
        for h in history:
            cid = h.get("id")
            title = h.get("title", "未命名对话")
            ts = h.get("timestamp", "")

            # Take only first line and truncate for single line display
            first_line = title.split('\n')[0].strip()
            display_title = first_line if len(first_line) <= 25 else first_line[:22] + "..."

            # Unified conversation item display
            col_conv, col_del = st.columns([8, 1], gap="small")
            with col_conv:
                is_selected = cid == st.session_state.current_conv
                if is_selected:
                    # Selected conversation - use custom styled div with unified height
                    st.markdown(f"""
                    <div class='conv-item selected-conv'>
                        <span class='conv-text'>{display_title}</span>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    # Unselected conversation - use button with consistent styling
                    label = f"{display_title}"
                    if st.button(label, key=f"conv_{cid}", use_container_width=True):
                        st.session_state.current_conv = cid
                        st.session_state.messages = switch_conversation(cid)
                        st.rerun()
                        st.rerun()
            
            with col_del:
                if st.button("X", key=f"del_{cid}", help="删除对话", type="secondary"):
                    delete_conversation(cid)
                    if st.session_state.current_conv == cid:
                        st.session_state.current_conv = None
                        st.session_state.messages = None
                    st.session_state.history = refresh_history()
                    st.rerun()



        st.markdown("---")
        
        # Bottom action buttons (reserved for future actions)
        st.markdown('<div class="action-buttons">', unsafe_allow_html=True)
        col1, col2 = st.columns(2, gap="small")
        with col1:
            st.markdown("", unsafe_allow_html=True)
        with col2:
            st.markdown("", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)


    # Main area: status + conversation
    st.markdown("""
    <style>
    /* === Main content area === */
    .main .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    
    /* === Sidebar toggle button === */
    .sidebar-toggle-btn {
        position: fixed;
        top: 20px;
        left: 20px;
        z-index: 100;
        background: linear-gradient(135deg, #10a37f 0%, #0d8968 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 12px 16px;
        font-size: 18px;
        font-weight: 600;
        cursor: pointer;
        box-shadow: 0 4px 12px rgba(16, 163, 127, 0.3);
        transition: all 0.2s ease;
        display: none;
    }
    
    .sidebar-toggle-btn:hover {
        box-shadow: 0 6px 16px rgba(16, 163, 127, 0.4);
        transform: translateY(-2px);
    }
    
    .sidebar-toggle-btn:active {
        transform: translateY(0);
    }
    
    /* Show button when sidebar is closed */
    @media (max-width: 920px) {
        .sidebar-toggle-btn {
            display: block !important;
        }
    }
    
    /* === Chat window header === */
    .chat-header {
        padding: 8px 0 16px 0;
        border-bottom: 1px solid #333333;
        margin-bottom: 24px;
    }
    
    .chat-header h2 {
        margin: 0;
        font-size: 24px;
        font-weight: 600;
        color: #ffffff;
        letter-spacing: -0.5px;
    }
    
    /* === Status card - modern card design === */
    .status-card {
        background: linear-gradient(135deg, #1a3a3a 0%, #0f2f3f 100%);
        border-radius: 14px;
        padding: 24px;
        margin: 0;
        box-shadow: 0 4px 12px rgba(0, 127, 179, 0.2);
        border: 1px solid rgba(16, 163, 127, 0.2);
    }
    
    .status-card h3 {
        margin: 0 0 20px 0;
        font-size: 18px;
        font-weight: 600;
        color: #10a37f;
        letter-spacing: -0.3px;
    }
    
    /* === Message styling - Modern === */
    .stChatMessage {
        padding: 16px !important;
        border-radius: 12px !important;
        margin-bottom: 12px !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3) !important;
    }
    
    /* === Code block styling in chat messages === */
    .stChatMessage code {
        background-color: #1a1a1a !important;
        color: #e0e0e0 !important;
        padding: 2px 6px !important;
        border-radius: 4px !important;
        font-family: 'Monaco', 'Menlo', 'Consolas', monospace !important;
        font-size: 0.9em !important;
    }
    
    .stChatMessage pre {
        background-color: #1a1a1a !important;
        border: 1px solid #333333 !important;
        border-radius: 8px !important;
        padding: 12px !important;
        overflow-x: auto !important;
        margin: 8px 0 !important;
    }
    
    .stChatMessage pre code {
        background-color: transparent !important;
        color: #e0e0e0 !important;
        padding: 0 !important;
        border-radius: 0 !important;
        display: block !important;
        white-space: pre !important;
        line-height: 1.5 !important;
    }
    
    .stChatMessage[data-testid="user-message"] {

    background-color: #434242 !important;
    border: 1px solid #333333 !important;
    }
    
    /* Additional selectors for user messages */
    [data-testid="user-message"],
    .stChatMessage:has([aria-label*="user"]),
    .stChatMessage:has(div[data-testid="stChatMessageAvatarContainer"]:first-child) {
        background-color: #434242 !important;
        border: 1px solid #333333 !important;
    }
    
    /* Target user message by role attribute */
    .stChatMessage[data-message-author="user"],
    div[data-baseweb="chat-message"][data-message-author="user"] {
        background-color: #434242 !important;
        border: 1px solid #333333 !important;
    }
    
    /* Catch-all for any chat message containers with specific positioning (user messages typically on right) */
    section.main .stChatMessage:nth-child(odd) {
        background-color: #434242 !important;
    }
    
    .stChatMessage[data-testid="assistant-message"] {
        background-color: #1f1f1f !important;
        border: 1px solid #333333 !important;
    }
    
    /* Make avatar icon backgrounds transparent */
    .stChatMessage .stAvatar,
    .stChatMessage [data-testid="chatAvatarIcon"],
    .stChatMessage > div:first-child,
    [data-testid="stChatMessageAvatarContainer"],
    [data-testid="chatAvatarIcon"] {
        background-color: transparent !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    
    /* Target the specific avatar containers */
    .stChatMessage .stMarkdown + div,
    .stChatMessage div[style*="background"] {
        background-color: transparent !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }
    
    /* Remove border from all avatar-related elements */
    .stChatMessage img,
    .stChatMessage [class*="avatar"],
    .stChatMessage [class*="Avatar"] {
        border: none !important;
        box-shadow: none !important;
    }
    
    /* === Chat input (beautified) === */
    /* Complete removal of all input container backgrounds */
    .stChatInputContainer,
    [data-testid="stChatInputContainer"],
    .stChatInput,
    [data-testid="stChatInput"],
    .stChatInputContainer > div,
    [data-testid="stChatInputContainer"] > div,
    .stChatInput > div,
    [data-testid="stChatInput"] > div,
    .stChatInputContainer div,
    [data-testid="stChatInputContainer"] div,
    .stChatInput div,
    [data-testid="stChatInput"] div {
        border-top: none !important;
        padding-top: 0 !important;
        margin-top: 0 !important;
        background: transparent !important;
        background-color: transparent !important;
        border-radius: 0 !important;
        padding: 0 !important;
        border: none !important;
        box-shadow: none !important;
        display: block !important;
        align-items: stretch !important;
        gap: 0 !important;
    }
    .stChatInputContainer textarea,
    .stChatInputContainer textarea:focus,
    .stChatInputContainer textarea:active {
        background: #000 !important;
        background-color: #000 !important;
        color: #e6eef0 !important;
        border: 1px solid #ffffff !important;
        outline: none !important;
        box-shadow: none !important;
    }

    /* Visual focus is applied to the container; the textarea itself is borderless/transparent */
    .stChatInputContainer:focus-within,
    .stChatInputContainer:focus,
    .stChatInputContainer:focus-visible {
        border-color: #ffffff !important;
        box-shadow: 0 10px 36px rgba(255,255,255,0.04) !important;
        outline: none !important;
    }

    /* Inner controls should not draw their own focus rings — container handles focus visuals */
    .stChatInputContainer *:focus {
        outline: none !important;
        box-shadow: none !important;
        border-color: transparent !important;
        -webkit-box-shadow: none !important;
    }



    .stChatInput textarea::placeholder {
        color: #7b8b8b !important;
    }

    /* Send button inside chat input */
    .stChatInput > div > button, .stChatInput button {
        background: linear-gradient(90deg,#0ea5a4 0%,#0b8b86 100%) !important;
        color: #021010 !important;
        border-radius: 12px !important;
        padding: 0 6px !important;
        font-weight: 700 !important;
        border: none !important;
        box-shadow: 0 8px 20px rgba(11,139,134,0.12) !important;
        transition: transform 0.12s ease !important;
        width: 56px !important;
        height: 56px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        vertical-align: middle !important;
    }
    .stChatInput > div > button:hover, .stChatInput button:hover {
        transform: translateY(-2px) !important;
    }
    
    /* === Metrics in status card === */
    [data-testid="stMetric"] {
        background: #222222 !important;
        padding: 16px !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.3) !important;
        margin-bottom: 12px !important;
        border: 1px solid #333333 !important;
    }
    
    [data-testid="stMetricLabel"] {
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #888888 !important;
        margin-bottom: 8px !important;
    }
    
    [data-testid="stMetricValue"] {
        font-size: 28px !important;
        font-weight: 700 !important;
        color: #ffffff !important;
    }
    
    /* === Info/Alert box === */
    .stAlert {
        border-radius: 12px !important;
        border: 1px solid rgba(16, 163, 127, 0.2) !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3) !important;
        padding: 16px !important;
        background: #1f1f1f !important;
    }
    
    /* === Spinner text === */
    .stSpinner {
        color: #10a37f !important;
    }
    /* Status refresh button styling - compact icon button */
    .status-refresh .stButton>button {
        width: 100% !important;
        padding: 12px 14px !important;
        border-radius: 12px !important;
        background: linear-gradient(90deg, #0ea5a4 0%, #0b8b86 100%) !important;
        color: #021010 !important;
        font-weight: 700 !important;
        box-shadow: 0 6px 18px rgba(11,139,134,0.08) !important;
    }
    
    /* Compact refresh button next to title */
    button[key="refresh_btn"] {
        min-width: 40px !important;
        width: 40px !important;
        height: 40px !important;
        padding: 8px !important;
        border-radius: 50% !important;
        background-color: #1a1d21 !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        font-size: 18px !important;
        transition: all 0.2s ease !important;
    }
    
    button[key="refresh_btn"]:hover {
        background-color: #0ea5a4 !important;
        border-color: #0ea5a4 !important;
        transform: rotate(90deg) !important;
        box-shadow: 0 4px 12px rgba(14,165,164,0.3) !important;
    }

    /* ------------------------------------------------------------------
       Aggressive cleanup of all input container backgrounds and wrappers
    ------------------------------------------------------------------ */
    .stChatInputContainer,
    .stChatInputContainer:focus,
    .stChatInputContainer:focus-within,
    .stChatInputContainer:focus-visible,
    [data-testid="stChatInputContainer"],
    [data-testid="stChatInputContainer"]:focus,
    [data-testid="stChatInputContainer"]:focus-within,
    [data-testid="stChatInputContainer"]:focus-visible,
    .stChatInput,
    .stChatInput:focus,
    .stChatInput:focus-within,
    .stChatInput:focus-visible,
    [data-testid="stChatInput"],
    [data-testid="stChatInput"]:focus,
    [data-testid="stChatInput"]:focus-within,
    [data-testid="stChatInput"]:focus-visible {
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        outline: none !important;
        margin: 0 !important;
        padding: 12px 0 !important;
        min-height: 76px !important;
        max-height: none !important;
        height: auto !important;
        display: flex !important;
        align-items: center !important;
    }
    
    .stChatInputContainer *,
    [data-testid="stChatInputContainer"] *,
    .stChatInput *,
    [data-testid="stChatInput"] *,
    .stChatInputContainer > div,
    [data-testid="stChatInputContainer"] > div,
    .stChatInput > div,
    [data-testid="stChatInput"] > div {
        background: transparent !important;
        background-color: transparent !important;
        border: none !important;
        box-shadow: none !important;
        outline: none !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    
    /* Exception: keep textarea styling with consistent height in all states */
    .stChatInput textarea,
    [data-testid="stChatInput"] textarea,
    .stChatInput textarea[data-testid],
    [data-testid="stChatInput"] textarea[data-testid] {
        background: #2a2a2a !important;
        border: 1px solid #444444 !important;
        border-radius: 12px !important;
        color: #e6eef0 !important;
        padding: 12px 14px !important;
        font-size: 15px !important;
        min-height: 52px !important;
        height: 52px !important;
        resize: vertical !important;
        box-sizing: border-box !important;
        width: 100% !important;
        line-height: 1.45 !important;
        margin: 0 !important;
        display: block !important;
    }
    
    /* Ensure textarea maintains height in all states including after submit */
    .stChatInput textarea:focus,
    .stChatInput textarea:active,
    .stChatInput textarea:hover,
    .stChatInput textarea[value=""],
    .stChatInput textarea:empty,
    [data-testid="stChatInput"] textarea:focus,
    [data-testid="stChatInput"] textarea:active,
    [data-testid="stChatInput"] textarea:hover,
    [data-testid="stChatInput"] textarea[value=""],
    [data-testid="stChatInput"] textarea:empty {
        background: #2a2a2a !important;
        border: 1px solid #ffffff !important;
        box-shadow: 0 0 0 2px rgba(255,255,255,0.1) !important;
        outline: none !important;
        min-height: 52px !important;
        height: 52px !important;
    }
    
    /* Force consistent height for empty textarea after form submission */
    .stChatInput textarea:not(:focus):empty,
    [data-testid="stChatInput"] textarea:not(:focus):empty {
        height: 52px !important;
        min-height: 52px !important;
        border: 1px solid #444444 !important;
        box-shadow: none !important;
    }

    /* Remove any focus styles coming from nested elements (textarea, buttons) */
    .stChatInputContainer *:focus {
        outline: none !important;
        box-shadow: none !important;
        border-color: transparent !important;
        -webkit-box-shadow: none !important;
    }
    
    /* Force consistent height using animation frames to handle post-render state */
    @keyframes maintainHeight {
        0%, 100% { min-height: 52px !important; height: 52px !important; }
    }
    
    .stChatInput textarea {
        animation: maintainHeight 0.1s ease-in-out !important;
    }
    
    /* Ensure input area maintains size after Streamlit reruns */
    .stChatInputContainer[data-stale="true"] textarea,
    .stChatInputContainer[data-stale="false"] textarea,
    [data-testid="stChatInputContainer"][data-stale="true"] textarea,
    [data-testid="stChatInputContainer"][data-stale="false"] textarea {
        min-height: 52px !important;
        height: 52px !important;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Give the chat area noticeably more room than the status column
    col1, col2 = st.columns([1.2, 3.8], gap="large")

    with col1:
        # Get summary for display in header
        summary = st.session_state.status.get("summary", "") if st.session_state.status else ""
        
        # Display title with refresh button on the right
        col_title, col_refresh = st.columns([5, 1], gap="small")
        
        with col_title:
            st.markdown(f'''
            <div style="padding: 0;">
                <h3 style="color: #fff; font-size: 22px; font-weight: 700; margin: 0 0 8px 0; letter-spacing: -0.3px; text-align: left;">
                    系统状态
                </h3>
                {f'<div style="color: #d0d0d0; font-size: 15px; line-height: 1.6; margin: 0; text-align: left;">{summary}</div>' if summary else ""}
            </div>
            ''', unsafe_allow_html=True)
        
        with col_refresh:
            # Add padding to align button with summary text
            st.markdown('<div style="padding-top: 55px;">', unsafe_allow_html=True)
            if st.button("🔄", key="refresh_btn"):
                st.session_state.status = refresh_status()
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown('<div style="margin-bottom: 0px;"></div>', unsafe_allow_html=True)
        
        display_status(st.session_state.status)

    with col2:
        conv_id = st.session_state.current_conv
        if not conv_id:
            st.markdown("""
            <div style='text-align: center; padding: 120px 40px; color: #6e6e80;'>
                <div style='font-size: 72px; margin-bottom: 20px; opacity: 0.6;'>👈</div>
                <div style='font-size: 20px; font-weight: 600; margin-bottom: 12px; color: #ffffff;'>没有选择对话</div>
                <div style='font-size: 16px; line-height: 1.5;'>在左侧创建或选择一个对话开始</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            if st.session_state.messages is None:
                st.session_state.messages = switch_conversation(conv_id)
            render_messages(st.session_state.messages)
            
            # Auto-scroll to bottom script
            st.markdown("""
            <script>
            // Scroll to bottom after page load
            window.addEventListener('load', function() {
                window.scrollTo(0, document.body.scrollHeight);
            });
            // Scroll to bottom on any DOM mutation (new messages)
            const observer = new MutationObserver(function() {
                window.scrollTo(0, document.body.scrollHeight);
            });
            observer.observe(document.body, { childList: true, subtree: true });
            </script>
            """, unsafe_allow_html=True)
            
            user_input = st.chat_input("💭 输入消息，按 Enter 发送...")
            if user_input:
                with st.spinner("🤔 AI 思考中..."):
                    if use_mock_mode():
                        resp = mock_user_advise(conv_id, user_input)
                    else:
                        resp = user_advise(conv_id, user_input)
                    st.session_state.messages = switch_conversation(conv_id)
                    st.session_state.history = refresh_history()
                    st.rerun()


if __name__ == "__main__":
    main()
